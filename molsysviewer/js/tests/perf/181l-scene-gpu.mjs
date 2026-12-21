/** Compare all native 181L renderables on browser WebGPU and WebGL2. */
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFile, writeFile } from "node:fs/promises";
import { createServer } from "node:http";
import { join } from "node:path";
import { chromium } from "playwright";

const root = process.argv[2];
const fixture = JSON.parse(await readFile(join(root, "fixture.json"), "utf8"));
const payload = await readFile(join(root, "vertices.bin"));
const sha256 = bytes => createHash("sha256").update(bytes).digest("hex");
assert.equal(sha256(payload), fixture.binary_sha256);
const server = createServer((request, response) => {
    if (request.url === "/vertices") return response.end(payload);
    response.setHeader("Content-Type", "text/html");
    response.end("<title>181L scene</title><style>body{margin:0}</style>");
});
await new Promise(resolve => server.listen(0, "127.0.0.1", resolve));
const address = "http://127.0.0.1:" + server.address().port;
const args = ["--enable-unsafe-webgpu", "--enable-gpu", "--use-gl=angle", "--use-angle=gl-egl",
    "--use-webgpu-adapter=opengles", "--disable-features=Vulkan", "--disable-software-rasterizer"];
let browser;
try {
    browser = await chromium.launch({
        headless: true, executablePath: process.env.PW_CHROMIUM_BIN || "/usr/bin/google-chrome", args,
    });
    const page = await browser.newPage();
    await page.goto(address);
    const evidence = await page.evaluate(async ({ size, batches, matrix, anchor }) => {
        const [width, height] = size;
        const byteSize = width * height * 4;
        const source = await (await fetch("/vertices")).arrayBuffer();
        const plan = [
            { key: "cut", clipping: true },
            { key: "uncut", clipping: false },
            { key: "picks", clipping: true, picking: true },
            { key: "noWall", clipping: true, omit: row => row.scope === "channel-wall" },
            { key: "opaque", clipping: true, omit: row => row.transparent },
            { key: "noSolvent", clipping: true, omit: row => row.transparent && row.scope === "structure" },
        ];
        const encode = bytes => {
            const parts = [];
            for (let offset = 0; offset < bytes.length; offset += 8192)
                parts.push(String.fromCharCode(...bytes.subarray(offset, offset + 8192)));
            return btoa(parts.join(""));
        };
        const canvas = document.createElement("canvas");
        canvas.width = width;
        canvas.height = height;
        canvas.style.display = "block";
        document.body.append(canvas);
        const gl = canvas.getContext("webgl2", { alpha: true, antialias: false, premultipliedAlpha: false });
        if (!gl) throw Error("Physical WebGL2 is unavailable.");
        const renderer = gl.getParameter(gl.getExtension("WEBGL_debug_renderer_info").UNMASKED_RENDERER_WEBGL);
        const program = gl.createProgram();
        for (const [kind, code] of [[gl.VERTEX_SHADER, "#version 300 es\n" + [
            "precision highp float; precision highp int;",
            "in vec3 position; in vec4 paint; uniform mat4 projection;",
            "out vec3 world; out vec4 rgba; flat out uint triangle;",
            "void main(){ world=position; rgba=paint; triangle=uint(gl_VertexID/3+1);",
            "gl_Position=projection*vec4(world,1.); }",
        ].join("\n")], [gl.FRAGMENT_SHADER, "#version 300 es\n" + [
            "precision highp float; precision highp int;",
            "in vec3 world; in vec4 rgba; flat in uint triangle; out vec4 color;",
            "uniform vec4 planes[2]; uniform bool clipOn; uniform bool picking;",
            "void main(){ if(clipOn && (dot(vec4(world,1),planes[0])>0. || dot(vec4(world,1),planes[1])>0.)) discard;",
            "color=picking ? vec4(float(triangle & 255u),float((triangle>>8)&255u),float(triangle>>16),255.)/255. : rgba; }",
        ].join("\n")]]) {
            const shader = gl.createShader(kind);
            gl.shaderSource(shader, code);
            gl.compileShader(shader);
            if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(shader));
            gl.attachShader(program, shader);
        }
        gl.linkProgram(program);
        if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(program));
        gl.useProgram(program);
        const vbo = gl.createBuffer();
        gl.bindBuffer(gl.ARRAY_BUFFER, vbo);
        gl.bufferData(gl.ARRAY_BUFFER, source, gl.STATIC_DRAW);
        for (const [name, n, type, offset] of [["position", 3, gl.FLOAT, 0], ["paint", 4, gl.UNSIGNED_BYTE, 12]]) {
            const at = gl.getAttribLocation(program, name);
            gl.enableVertexAttribArray(at);
            gl.vertexAttribPointer(at, n, type, type === gl.UNSIGNED_BYTE, 16, offset);
        }
        gl.uniformMatrix4fv(gl.getUniformLocation(program, "projection"), false, matrix);
        gl.enable(gl.DEPTH_TEST);
        gl.disable(gl.DITHER);
        gl.blendFuncSeparate(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA, gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
        const glImages = [];
        for (const item of plan) {
            const start = performance.now();
            gl.depthMask(true);
            gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
            gl.uniform1i(gl.getUniformLocation(program, "clipOn"), Number(item.clipping));
            gl.uniform1i(gl.getUniformLocation(program, "picking"), Number(Boolean(item.picking)));
            for (const transparent of [false, true]) {
                const blend = transparent && !item.picking;
                if (blend) gl.enable(gl.BLEND); else gl.disable(gl.BLEND);
                gl.depthMask(!blend);
                for (const batch of batches.filter(row => row.transparent === transparent && !item.omit?.(row))) {
                    gl.uniform4fv(gl.getUniformLocation(program, "planes[0]"), batch.planes.flat());
                    gl.drawArrays(gl.TRIANGLES, batch.start, batch.count);
                }
            }
            const pixels = new Uint8Array(byteSize), normal = new Uint8Array(byteSize);
            gl.readPixels(0, 0, width, height, gl.RGBA, gl.UNSIGNED_BYTE, pixels);
            if (gl.getError() !== gl.NO_ERROR) throw Error("WebGL2 case failed: " + item.key);
            for (let y = 0; y < height; y++)
                normal.set(pixels.subarray(y * width * 4, (y + 1) * width * 4), (height - y - 1) * width * 4);
            glImages.push({ key: item.key, bytes: encode(normal), ms: performance.now() - start });
        }

        const adapter = await navigator.gpu.requestAdapter({ featureLevel: "compatibility", powerPreference: "high-performance" });
        if (!adapter || adapter.info.isFallbackAdapter || adapter.info.vendor !== "nvidia")
            throw Error("Physical NVIDIA WebGPU is unavailable for this comparison.");
        const device = await adapter.requestDevice();
        const vertex = device.createBuffer({ size: source.byteLength, usage: GPUBufferUsage.VERTEX | GPUBufferUsage.COPY_DST });
        device.queue.writeBuffer(vertex, 0, source);
        const shader = device.createShaderModule({ code: [
            "struct Settings { matrix:mat4x4f, planes:array<vec4f,2>, flags:vec4u };",
            "@group(0) @binding(0) var<uniform> settings: Settings;",
            "struct V { @builtin(position) position:vec4f, @location(0) world:vec3f, @location(1) rgba:vec4f, ",
            "@location(2) @interpolate(flat,either) triangle:u32 };",
            "@vertex fn vert(@location(0) world:vec3f, @location(1) rgba:vec4f, @builtin(vertex_index) i:u32)->V{",
            "var p=settings.matrix*vec4f(world,1.); p.z=0.5*(p.z+p.w); return V(p,world,rgba,i/3u+1u); }",
            "@fragment fn frag(v:V)->@location(0) vec4f{",
            "if(settings.flags.x!=0u && (dot(vec4f(v.world,1),settings.planes[0])>0 ||",
            "dot(vec4f(v.world,1),settings.planes[1])>0)){discard;}",
            "if(settings.flags.y!=0u){let id=v.triangle;return vec4f(f32(id&255u),f32((id>>8)&255u),f32(id>>16),255)/255;}",
            "return v.rgba;}",
        ].join("\n") });
        const bindLayout = device.createBindGroupLayout({ entries: [{ binding: 0, visibility: GPUShaderStage.VERTEX | GPUShaderStage.FRAGMENT,
            buffer: { type: "uniform" } }] });
        const layout = device.createPipelineLayout({ bindGroupLayouts: [bindLayout] });
        const pipelines = await Promise.all([false, true].map(blend => device.createRenderPipelineAsync({
            layout, vertex: { module: shader, entryPoint: "vert", buffers: [{ arrayStride: 16,
                attributes: [{ shaderLocation: 0, offset: 0, format: "float32x3" },
                    { shaderLocation: 1, offset: 12, format: "unorm8x4" }] }] },
            fragment: { module: shader, entryPoint: "frag", targets: [{ format: "rgba8unorm", ...(blend ? { blend: {
                color: { srcFactor: "src-alpha", dstFactor: "one-minus-src-alpha" },
                alpha: { srcFactor: "one", dstFactor: "one-minus-src-alpha" },
            } } : {}) }] },
            depthStencil: { format: "depth24plus", depthWriteEnabled: !blend, depthCompare: "less" },
        })));
        const color = device.createTexture({ size, format: "rgba8unorm", usage: GPUTextureUsage.RENDER_ATTACHMENT | GPUTextureUsage.COPY_SRC });
        const depth = device.createTexture({ size, format: "depth24plus", usage: GPUTextureUsage.RENDER_ATTACHMENT });
        const mapped = device.createBuffer({ size: byteSize, usage: GPUBufferUsage.COPY_DST | GPUBufferUsage.MAP_READ });
        const gpuImages = [];
        for (const item of plan) {
            const start = performance.now();
            const encoder = device.createCommandEncoder();
            const pass = encoder.beginRenderPass({
                colorAttachments: [{ view: color.createView(), clearValue: [0, 0, 0, 0], loadOp: "clear", storeOp: "store" }],
                depthStencilAttachment: { view: depth.createView(), depthClearValue: 1, depthLoadOp: "clear", depthStoreOp: "discard" },
            });
            pass.setVertexBuffer(0, vertex);
            const transient = [];
            for (const transparent of [false, true]) {
                pass.setPipeline(pipelines[Number(transparent && !item.picking)]);
                for (const batch of batches.filter(row => row.transparent === transparent && !item.omit?.(row))) {
                    const bytes = new ArrayBuffer(112);
                    new Float32Array(bytes).set([...matrix, ...batch.planes.flat()]);
                    new Uint32Array(bytes, 96, 4).set([Number(item.clipping), Number(Boolean(item.picking)), 0, 0]);
                    const uniform = device.createBuffer({ size: 112, usage: GPUBufferUsage.UNIFORM | GPUBufferUsage.COPY_DST });
                    transient.push(uniform);
                    device.queue.writeBuffer(uniform, 0, bytes);
                    pass.setBindGroup(0, device.createBindGroup({ layout: bindLayout,
                        entries: [{ binding: 0, resource: { buffer: uniform } }] }));
                    pass.draw(batch.count, 1, batch.start);
                }
            }
            pass.end();
            encoder.copyTextureToBuffer({ texture: color }, { buffer: mapped, bytesPerRow: width * 4 }, size);
            device.queue.submit([encoder.finish()]);
            await mapped.mapAsync(GPUMapMode.READ);
            const pixels = new Uint8Array(mapped.getMappedRange());
            gpuImages.push({ key: item.key, bytes: encode(pixels), ms: performance.now() - start });
            mapped.unmap();
            for (const buffer of transient) buffer.destroy();
        }
        device.destroy();

        const world = [...anchor, 1];
        const projected = Array.from({ length: 4 }, (_, i) =>
            world.reduce((sum, value, j) => sum + matrix[j * 4 + i] * value, 0));
        // The annotation uses the same DOM overlay convention for both panels.
        const label = document.createElement("span");
        label.textContent = "Asp10 O";
        label.style.cssText = "position:absolute;left:" + (projected[0] / projected[3] + 1) * width / 2 +
            "px;top:" + (1 - projected[1] / projected[3]) * height / 2 + "px";
        document.body.append(label);
        const rect = label.getBoundingClientRect();
        return { renderer, adapter: adapter.info.vendor, glImages, gpuImages, annotation: { text: label.textContent, anchor: [rect.x, rect.y] } };
    }, fixture);

    assert.match(evidence.renderer, /NVIDIA/);
    assert.deepEqual(evidence.annotation.text, "Asp10 O");
    const labelError = Math.max(...evidence.annotation.anchor.map((pixel, i) =>
        Math.abs(pixel - fixture.expected_label_anchor[i] * fixture.size[i])));
    assert.ok(labelError < 0.5, "The label drifted from the saved Mol* projection.");
    const reports = [], images = {};
    for (const [webgl, webgpu] of evidence.glImages.map((gl, i) => [gl, evidence.gpuImages[i]])) {
        assert.equal(webgl.key, webgpu.key);
        const left = Buffer.from(webgl.bytes, "base64"), right = Buffer.from(webgpu.bytes, "base64");
        images[webgl.key] = left;
        let changed = 0, total = 0, maximum = 0;
        for (let at = 0; at < left.length; at += 4) {
            let different = false;
            for (let c = 0; c < 4; c++) {
                const delta = Math.abs(left[at + c] - right[at + c]);
                different ||= delta > 0;
                total += delta;
                maximum = Math.max(maximum, delta);
            }
            changed += Number(different);
        }
        reports.push({ case: webgl.key, changed, rgbaMae: total / left.length, maximum,
            webglMs: webgl.ms, webgpuMs: webgpu.ms, webglSha256: sha256(left), webgpuSha256: sha256(right) });
        await writeFile(join(root, webgl.key + "-webgl.rgba"), left);
        await writeFile(join(root, webgl.key + "-webgpu.rgba"), right);
    }
    const owners = {};
    let visibleBlendingOverlap = 0, clippedPixels = 0;
    for (let at = 0; at < images.cut.length; at += 4) {
        const hit = images.picks.readUIntLE(at, 3);
        if (hit) {
            const vertex = (hit - 1) * 3;
            const batch = fixture.batches.find(row => vertex >= row.start && vertex < row.start + row.count);
            assert.ok(batch);
            const key = batch.scope + "/" + batch.owner;
            owners[key] = (owners[key] || 0) + 1;
        }
        const color = images.cut.readUInt32LE(at);
        visibleBlendingOverlap += Number(color !== images.noWall.readUInt32LE(at) && color !== images.noSolvent.readUInt32LE(at));
        clippedPixels += Number(color !== images.uncut.readUInt32LE(at));
    }
    await writeFile(join(root, "scene-comparison.json"), JSON.stringify({
        renderer: evidence.renderer, adapter: evidence.adapter, chromium: browser.version(), triangles: fixture.triangles,
        label: { ...evidence.annotation, errorPixels: labelError }, visibleBlendingOverlap, clippedPixels, owners, cases: reports,
    }, null, 2) + "\n");
    assert.ok(Object.keys(owners).length >= 3 && visibleBlendingOverlap >= 30 && clippedPixels > 1000,
        "Expected separate ownership and a visible wall/solvent overlap in the frozen cut.");
    assert.ok(reports.every(row => row.changed < 0.01 * fixture.size[0] * fixture.size[1] && row.rgbaMae < 0.35));
} finally {
    if (browser) await browser.close();
    server.close();
}
