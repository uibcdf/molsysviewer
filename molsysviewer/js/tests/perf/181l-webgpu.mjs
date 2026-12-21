/** Read back the same frozen 181L wall from a physical browser WebGL2 context. */
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFile, writeFile } from "node:fs/promises";
import { createServer } from "node:http";
import { join } from "node:path";
import { chromium } from "playwright";

const directory = process.argv[2];
const fixture = JSON.parse(await readFile(join(directory, "comparison-input.json"), "utf8"));
const server = createServer((_request, response) => response.end("<title>181L GPU receiving</title>"));
await new Promise(resolve => server.listen(0, "127.0.0.1", resolve));
const address = `http://127.0.0.1:${server.address().port}`;
const executablePath = process.env.PW_CHROMIUM_BIN || "/usr/bin/google-chrome";
const open = args => chromium.launch({ headless: true, executablePath, args });
let browser;
try {
    browser = await open(["--enable-gpu", "--use-angle=vulkan", "--enable-features=Vulkan",
        "--disable-vulkan-surface", "--enable-unsafe-webgpu"]);
    const gpuPage = await browser.newPage();
    await gpuPage.goto(address);
    const browserAdapter = await gpuPage.evaluate(async () => {
        const adapter = await navigator.gpu?.requestAdapter({ powerPreference: "high-performance" });
        return { secureContext: isSecureContext, apiExposed: Boolean(navigator.gpu), adapter: adapter ? {
            vendor: adapter.info.vendor, device: adapter.info.device, fallback: adapter.info.isFallbackAdapter,
        } : null };
    });
    await browser.close();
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
    const cases = await Promise.all(observed.results.map(async ({ bytes, milliseconds }, index) => {
        const raw = Buffer.from(bytes, "base64");
        const expected = await readFile(join(directory, `${index}.rgba`));
        let differentPixels = 0;
        let differentSampledPicks = 0;
        for (let i = 0; i < raw.length; i += 4) {
            if (raw.readUInt32LE(i) === expected.readUInt32LE(i)) continue;
            differentPixels++;
            const x = i / 4 % fixture.size;
            const y = Math.floor(i / 4 / fixture.size);
            if (x % 3 === 1 && y % 3 === 1) differentSampledPicks++;
        }
        assert.equal(differentSampledPicks, 0);
        assert.ok(differentPixels <= 4);
        return { milliseconds, differentPixels, differentSampledPicks,
            sha256: createHash("sha256").update(raw).digest("hex") };
    }));
    await writeFile(join(directory, "browser.json"), JSON.stringify({
        chromium: browser.version(), browserAdapter, fallback: "explicit-webgl2", renderer: observed.renderer, cases,
    }, null, 2) + "\n");
} finally {
    if (browser) await browser.close();
    server.close();
}
