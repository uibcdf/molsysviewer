/** Read back the same frozen 181L wall from a physical browser WebGL2 context. */
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFile, writeFile } from "node:fs/promises";
import { createServer } from "node:http";
import { join } from "node:path";
import { chromium } from "playwright";

const directory = process.argv[2];
const fixture = JSON.parse(await readFile(join(directory, "comparison-input.json"), "utf8"));
const scaleRoot = process.argv[3];
const trajectories = new Map();
if (scaleRoot) {
    for (const key of ["large", "xlarge"]) {
        const folder = join(scaleRoot, key);
        const manifest = JSON.parse(await readFile(join(folder, "manifest.json"), "utf8"));
        const checksums = new Map((await readFile(join(folder, "SHA256SUMS"), "utf8")).trim().split("\n")
            .map(line => line.trim().split(/\s+/).reverse()));
        const source = await readFile(join(folder, manifest.arrays[0]));
        const sha256 = createHash("sha256").update(source).digest("hex");
        assert.equal(sha256, checksums.get(manifest.arrays[0]));
        assert.equal(source.length, manifest.structures * manifest.atoms * 3 * 4);
        trajectories.set(key, { source, atoms: manifest.atoms, sha256 });
    }
}
const server = createServer((request, response) => {
    if (request.url === "/") return response.end("<title>181L GPU receiving</title>");
    const match = /^\/trajectory\/(large|xlarge)\/(0|5|9)$/.exec(request.url);
    const dataset = match && trajectories.get(match[1]);
    if (!dataset) { response.writeHead(404); return response.end(); }
    const stride = dataset.atoms * 12;
    const start = stride * Number(match[2]);
    return response.end(dataset.source.subarray(start, start + stride));
});
await new Promise(resolve => server.listen(0, "127.0.0.1", resolve));
const address = `http://127.0.0.1:${server.address().port}`;
const executablePath = process.env.PW_CHROMIUM_BIN || "/usr/bin/google-chrome";
const open = args => chromium.launch({ headless: true, executablePath, args });
async function browserWebGPU(page, compatibility) {
    return await page.evaluate(async ({ vertices, matrix, planes, size, cases, wgsl, compatibility, datasets }) => {
        const adapter = await navigator.gpu?.requestAdapter({
            powerPreference: "high-performance", featureLevel: compatibility ? "compatibility" : "core",
        });
        if (!adapter) return { secureContext: isSecureContext, apiExposed: Boolean(navigator.gpu), adapter: null };
        const info = { vendor: adapter.info.vendor, architecture: adapter.info.architecture,
            device: adapter.info.device, fallback: adapter.info.isFallbackAdapter };
        const device = await adapter.requestDevice();
        const byteSize = size * size * 4;
        if (size * 4 % 256) throw Error("WebGPU copy requires an aligned row.");
        const source = Uint8Array.from(atob(vertices), char => char.charCodeAt(0));
        const vertex = device.createBuffer({ size: source.length, usage: GPUBufferUsage.VERTEX | GPUBufferUsage.COPY_DST });
        device.queue.writeBuffer(vertex, 0, source);
        const constants = device.createBuffer({ size: 112, usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST });
        // All three vertices carry the same primitive identifier, so the
        // compatible flat interpolation can select either provoking vertex.
        const shader = device.createShaderModule({
            code: compatibility ? wgsl.replaceAll("@interpolate(flat)", "@interpolate(flat, either)") : wgsl,
        });
        const pipeline = await device.createRenderPipelineAsync({
            layout: "auto",
            vertex: { module: shader, entryPoint: "vertex", buffers: [{ arrayStride: 12,
                attributes: [{ shaderLocation: 0, offset: 0, format: "float32x3" }] }] },
            fragment: { module: shader, entryPoint: "fragment", targets: [{ format: "rgba8unorm" }] },
            depthStencil: { format: "depth24plus", depthWriteEnabled: true, depthCompare: "less" },
        });
        const group = device.createBindGroup({ layout: pipeline.getBindGroupLayout(0),
            entries: [{ binding: 0, resource: { buffer: constants } }] });
        const colour = device.createTexture({ size: [size, size], format: "rgba8unorm",
            usage: GPUTextureUsage.RENDER_ATTACHMENT | GPUTextureUsage.COPY_SRC });
        const depth = device.createTexture({ size: [size, size], format: "depth24plus", usage: GPUTextureUsage.RENDER_ATTACHMENT });
        const readback = device.createBuffer({ size: byteSize, usage: GPUBufferUsage.COPY_DST | GPUBufferUsage.MAP_READ });
        const draws = [];
        for (const [shift, clipped, alpha] of cases) {
            const start = performance.now();
            device.queue.writeBuffer(constants, 0, new Float32Array([...matrix, ...planes, shift, Number(clipped), alpha, 0]));
            const encoder = device.createCommandEncoder();
            const render = encoder.beginRenderPass({
                colorAttachments: [{ view: colour.createView(), clearValue: [0, 0, 0, 0], loadOp: "clear", storeOp: "store" }],
                depthStencilAttachment: { view: depth.createView(), depthClearValue: 1, depthLoadOp: "clear", depthStoreOp: "discard" },
            });
            render.setPipeline(pipeline);
            render.setBindGroup(0, group);
            render.setVertexBuffer(0, vertex);
            render.draw(source.length / 12);
            render.end();
            encoder.copyTextureToBuffer({ texture: colour }, { buffer: readback, bytesPerRow: size * 4 }, [size, size]);
            device.queue.submit([encoder.finish()]);
            await readback.mapAsync(GPUMapMode.READ);
            const sample = new Uint8Array(readback.getMappedRange());
            const chunks = [];
            for (let at = 0; at < sample.length; at += 8192) chunks.push(String.fromCharCode(...sample.subarray(at, at + 8192)));
            draws.push({ bytes: btoa(chunks.join("")), milliseconds: performance.now() - start });
            readback.unmap();
        }
        const trajectory = [];
        for (const dataset of datasets) {
            const length = dataset.atoms * 12;
            const source = device.createBuffer({ size: length, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_DST });
            const target = device.createBuffer({ size: length, usage: GPUBufferUsage.STORAGE | GPUBufferUsage.COPY_SRC });
            const mapped = device.createBuffer({ size: length, usage: GPUBufferUsage.COPY_DST | GPUBufferUsage.MAP_READ });
            const shader = device.createShaderModule({ code: `
                @group(0) @binding(0) var<storage,read> coordinates: array<u32>;
                @group(0) @binding(1) var<storage,read_write> unpacked: array<u32>;
                @compute @workgroup_size(128) fn unpack(@builtin(global_invocation_id) id: vec3u) {
                    let n = arrayLength(&coordinates) / 3u;
                    let i = id.x;
                    if (i >= n) { return; }
                    unpacked[3u * i] = coordinates[i];
                    unpacked[3u * i + 1u] = coordinates[n + i];
                    unpacked[3u * i + 2u] = coordinates[2u * n + i];
                }
            ` });
            const pipeline = await device.createComputePipelineAsync({ layout: "auto", compute: { module: shader, entryPoint: "unpack" } });
            const bind = device.createBindGroup({ layout: pipeline.getBindGroupLayout(0), entries: [
                { binding: 0, resource: { buffer: source } }, { binding: 1, resource: { buffer: target } },
            ] });
            const steps = [];
            for (const frame of [0, 5, 9, 5, 0]) {
                const response = await fetch(`/trajectory/${dataset.key}/${frame}`);
                if (!response.ok) throw Error("The frozen trajectory frame could not be fetched.");
                const input = new Uint32Array(await response.arrayBuffer());
                if (input.byteLength !== length) throw Error("Wrong frozen trajectory frame size.");
                const started = performance.now();
                device.queue.writeBuffer(source, 0, input);
                const encoder = device.createCommandEncoder();
                const work = encoder.beginComputePass();
                work.setPipeline(pipeline);
                work.setBindGroup(0, bind);
                work.dispatchWorkgroups(Math.ceil(dataset.atoms / 128));
                work.end();
                encoder.copyBufferToBuffer(target, 0, mapped, 0, length);
                device.queue.submit([encoder.finish()]);
                await mapped.mapAsync(GPUMapMode.READ);
                const result = new Uint32Array(mapped.getMappedRange());
                const milliseconds = performance.now() - started;
                for (let atom = 0; atom < dataset.atoms; atom++) {
                    for (let axis = 0; axis < 3; axis++) {
                        if (result[3 * atom + axis] !== input[axis * dataset.atoms + atom])
                            throw Error(`WebGPU changed atom ${atom}, axis ${axis} in frame ${frame}.`);
                    }
                }
                mapped.unmap();
                steps.push({ frame, milliseconds });
            }
            for (const buffer of [source, target, mapped]) buffer.destroy();
            trajectory.push({ ...dataset, reusedBuffers: true, steps });
        }
        device.destroy();
        const loss = (await device.lost).reason;
        return { secureContext: isSecureContext, apiExposed: true, adapter: info, draws, trajectory, loss };
    }, { ...fixture, compatibility,
        datasets: [...trajectories].map(([key, { atoms, sha256 }]) => ({ key, atoms, sha256 })) });
}

async function comparison(results, limits) {
    return await Promise.all(results.map(async ({ bytes, milliseconds }, index) => {
        const raw = Buffer.from(bytes, "base64");
        const expected = await readFile(join(directory, `${index}.rgba`));
        assert.equal(raw.length, expected.length);
        let differentPixels = 0;
        let differentSampledPicks = 0;
        for (let i = 0; i < raw.length; i += 4) {
            if (raw.readUInt32LE(i) === expected.readUInt32LE(i)) continue;
            differentPixels++;
            const x = i / 4 % fixture.size;
            const y = Math.floor(i / 4 / fixture.size);
            if (x % 3 === 1 && y % 3 === 1) differentSampledPicks++;
        }
        if (limits) {
            assert.ok(differentSampledPicks <= limits.picks, `Case ${index} has ${differentSampledPicks} changed picks`);
            assert.ok(differentPixels <= limits.pixels, `Case ${index} has ${differentPixels} changed pixels`);
        }
        return { milliseconds, differentPixels, differentSampledPicks,
            sha256: createHash("sha256").update(raw).digest("hex") };
    }));
}

let browser;
try {
    browser = await open(["--enable-gpu", "--use-angle=vulkan", "--enable-features=Vulkan",
        "--disable-vulkan-surface", "--enable-unsafe-webgpu"]);
    const gpuPage = await browser.newPage();
    await gpuPage.goto(address);
    const browserAdapter = await browserWebGPU(gpuPage, false);
    await browser.close();
    let browserWebGPURoute = "dawn-vulkan";
    let browserDraw = browserAdapter;
    if (!browserDraw.draws) {
        browser = await open(["--enable-unsafe-webgpu", "--enable-gpu", "--use-gl=angle", "--use-angle=gl-egl",
            "--use-webgpu-adapter=opengles", "--disable-features=Vulkan", "--disable-software-rasterizer"]);
        const gles = await browser.newPage();
        await gles.goto(address);
        browserDraw = await browserWebGPU(gles, true);
        browserWebGPURoute = "dawn-opengles-compatibility";
        await browser.close();
    }
    const { draws, ...webgpu } = browserDraw;
    if (draws) {
        assert.equal(webgpu.loss, "destroyed");
        webgpu.route = browserWebGPURoute;
        webgpu.physical = !webgpu.adapter.fallback && /nvidia/i.test(webgpu.adapter.vendor);
        webgpu.cases = await comparison(draws, webgpu.physical ? { picks: 4, pixels: 32 } : null);
    }
    browser = await open(["--use-gl=angle", "--use-angle=gl-egl", "--disable-software-rasterizer"]);
    const page = await browser.newPage();
    await page.goto(address);
    const observed = await page.evaluate(({ vertices, matrix, planes, size, cases }) => {
        const canvas = document.createElement("canvas");
        canvas.width = canvas.height = size;
        document.body.appendChild(canvas);
        const gl = canvas.getContext("webgl2", { antialias: false, alpha: true, premultipliedAlpha: false });
        if (!gl) throw Error("Physical browser WebGL2 context unavailable.");
        const renderer = gl.getParameter(gl.getExtension("WEBGL_debug_renderer_info").UNMASKED_RENDERER_WEBGL);
        const shader = (kind, source) => {
            const object = gl.createShader(kind);
            gl.shaderSource(object, source);
            gl.compileShader(object);
            if (!gl.getShaderParameter(object, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(object));
            return object;
        };
        const program = gl.createProgram();
        gl.attachShader(program, shader(gl.VERTEX_SHADER, `#version 300 es
            precision highp float; precision highp int;
            in vec3 position;
            out vec3 world;
            flat out uint triangle;
            uniform mat4 projection;
            uniform vec3 controls;
            void main() {
                world = position + vec3(controls.x, 0, 0);
                gl_Position = projection * vec4(world, 1);
                triangle = uint(gl_VertexID / 3 + 1);
            }`));
        gl.attachShader(program, shader(gl.FRAGMENT_SHADER, `#version 300 es
            precision highp float; precision highp int;
            in vec3 world;
            flat in uint triangle;
            out vec4 color;
            uniform vec3 controls;
            uniform vec4 planes[2];
            void main() {
                if (controls.y > 0. && (dot(vec4(world, 1), planes[0]) > 0. ||
                      dot(vec4(world, 1), planes[1]) > 0.)) discard;
                color = vec4(float(triangle & 255u) / 255., float(triangle >> 8) / 255., 0, controls.z);
            }`));
        gl.linkProgram(program);
        if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(program));
        gl.useProgram(program);
        const source = new Float32Array(Uint8Array.from(atob(vertices), char => char.charCodeAt(0)).buffer);
        const buffer = gl.createBuffer();
        gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
        gl.bufferData(gl.ARRAY_BUFFER, source, gl.STATIC_DRAW);
        const location = gl.getAttribLocation(program, "position");
        gl.enableVertexAttribArray(location);
        gl.vertexAttribPointer(location, 3, gl.FLOAT, false, 0, 0);
        gl.uniformMatrix4fv(gl.getUniformLocation(program, "projection"), false, matrix);
        gl.uniform4fv(gl.getUniformLocation(program, "planes[0]"), planes);
        gl.enable(gl.DEPTH_TEST);
        gl.disable(gl.DITHER);
        const pixels = new Uint8Array(size * size * 4);
        const normalized = new Uint8Array(pixels.length);
        const results = cases.map(([shift, clipped, alpha]) => {
            const start = performance.now();
            gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
            gl.uniform3f(gl.getUniformLocation(program, "controls"), shift, Number(clipped), alpha);
            gl.drawArrays(gl.TRIANGLES, 0, source.length / 3);
            gl.readPixels(0, 0, size, size, gl.RGBA, gl.UNSIGNED_BYTE, pixels);
            if (gl.getError() !== gl.NO_ERROR) throw Error("Physical WebGL2 draw or readback failed.");
            const milliseconds = performance.now() - start;
            const stride = size * 4;
            for (let y = 0; y < size; y++) {
                normalized.set(pixels.subarray(y * stride, (y + 1) * stride), (size - y - 1) * stride);
            }
            const chunks = [];
            for (let at = 0; at < normalized.length; at += 8192) {
                chunks.push(String.fromCharCode(...normalized.subarray(at, at + 8192)));
            }
            return { bytes: btoa(chunks.join("")), milliseconds };
        });
        return { renderer, results };
    }, fixture);
    assert.match(observed.renderer, /RTX 2080 Ti/);
    const cases = await comparison(observed.results, { picks: 0, pixels: 4 });
    await writeFile(join(directory, "browser.json"), JSON.stringify({
        chromium: browser.version(), vulkanAdapter: browserAdapter.adapter, webgpu,
        fallback: "explicit-webgl2", renderer: observed.renderer, cases,
    }, null, 2) + "\n");
} finally {
    if (browser) await browser.close();
    server.close();
}
