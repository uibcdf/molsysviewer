/** Standalone WGSL validation controls. It loads no Mol* or MolSysViewer code. */
import assert from "node:assert/strict";
import { createServer } from "node:http";
import { writeFile } from "node:fs/promises";
import { chromium } from "playwright";

const output = process.argv[2];
assert.ok(output);
const server = createServer((_, response) => response.end("<title>WebGPU compatibility validation</title>"));
await new Promise(resolve => server.listen(0, "127.0.0.1", resolve));
let browser;
try {
    browser = await chromium.launch({
        executablePath: process.env.PW_CHROMIUM_BIN || "/usr/bin/google-chrome",
        args: ["--enable-unsafe-webgpu", "--enable-gpu", "--use-gl=angle", "--use-angle=gl-egl",
            "--use-webgpu-adapter=opengles", "--disable-features=Vulkan", "--disable-software-rasterizer"],
    });
    const page = await browser.newPage();
    await page.goto("http://127.0.0.1:" + server.address().port);
    const result = await page.evaluate(async () => {
        const adapter = await navigator.gpu.requestAdapter({ featureLevel: "compatibility" });
        if (!adapter || adapter.info.isFallbackAdapter || adapter.features.has("core-features-and-limits")) {
            throw Error("Select a hardware compatibility adapter");
        }
        const device = await adapter.requestDevice();
        const shaders = {};
        const base = `
            @vertex fn vs(@builtin(vertex_index) i: u32) -> @builtin(position) vec4f {
                let points = array(vec2f(-1,-1), vec2f(3,-1), vec2f(-1,3));
                return vec4f(points[i], 0.5, 1);
            }`;
        const interpolation = annotation => `
            struct Output {
                @builtin(position) position: vec4f,
                @location(0) ${annotation} id: u32,
            };
            @vertex fn vs(@builtin(vertex_index) i: u32) -> Output {
                let points = array(vec2f(-1,-1), vec2f(3,-1), vec2f(-1,3));
                return Output(vec4f(points[i],0,1), 83);
            }
            @fragment fn fs(x: Output) -> @location(0) vec4f { return vec4f(f32(x.id)/255.,0,0,1); }`;
        const load = `${base}
            @group(0) @binding(0) var depth: texture_depth_2d;
            @fragment fn fs() -> @location(0) vec4f {
                return vec4f(textureLoad(depth, vec2i(0), 0),0,0,1);
            }`;
        const compare = `${base}
            @group(0) @binding(0) var depth: texture_depth_2d;
            @group(0) @binding(1) var samplerDepth: sampler_comparison;
            @fragment fn fs(@builtin(position) pos: vec4f) -> @location(0) vec4f {
                let fragmentDepth = select(0.25, 0.75, pos.x > 1.0);
                let keep = textureSampleCompareLevel(depth, samplerDepth, vec2f(0.5), fragmentDepth);
                return vec4f(keep, 0, 0, 1);
            }`;
        async function compile(label, code) {
            const module = device.createShaderModule({ label, code });
            shaders[label] = code.trim();
            try {
                return { pipeline: await device.createRenderPipelineAsync({
                    label, layout: "auto", vertex: { module, entryPoint: "vs" },
                    fragment: { module, entryPoint: "fs", targets: [{ format: "rgba8unorm" }] },
                }), error: null };
            } catch (error) {
                return { error: error.message };
            }
        }
        const original = await compile("flat", interpolation("@interpolate(flat)"));
        const either = await compile("either", interpolation("@interpolate(flat, either)"));
        const depthLoad = await compile("depth-load", load);
        const depthCompare = await compile("depth-compare", compare);
        async function pixels(pipeline, width, configure) {
            const texture = device.createTexture({
                size: [width, 1], format: "rgba8unorm", usage: GPUTextureUsage.RENDER_ATTACHMENT | GPUTextureUsage.COPY_SRC,
            });
            const buffer = device.createBuffer({ size: 256, usage: GPUBufferUsage.MAP_READ | GPUBufferUsage.COPY_DST });
            const encoder = device.createCommandEncoder();
            const bind = configure?.(encoder);
            const pass = encoder.beginRenderPass({
                colorAttachments: [{ view: texture.createView(), loadOp: "clear", storeOp: "store",
                    clearValue: [0, 0, 0, 0] }],
            });
            pass.setPipeline(pipeline);
            if (bind) pass.setBindGroup(0, bind.group);
            pass.draw(3);
            pass.end();
            encoder.copyTextureToBuffer({ texture }, { buffer, bytesPerRow: 256 }, [width, 1]);
            device.queue.submit([encoder.finish()]);
            await buffer.mapAsync(GPUMapMode.READ);
            const result = Array.from(new Uint8Array(buffer.getMappedRange(), 0, width * 4));
            buffer.unmap();
            buffer.destroy();
            texture.destroy();
            bind?.depth.destroy();
            return result;
        }
        const pixel = either.pipeline ? await pixels(either.pipeline, 1) : null;
        const depthPixels = depthCompare.pipeline ? await pixels(depthCompare.pipeline, 2, (encoder) => {
            const depth = device.createTexture({ size: [1, 1], format: "depth32float",
                usage: GPUTextureUsage.RENDER_ATTACHMENT | GPUTextureUsage.TEXTURE_BINDING });
            const view = depth.createView();
            const clear = encoder.beginRenderPass({ colorAttachments: [], depthStencilAttachment: {
                view, depthClearValue: 0.5, depthLoadOp: "clear", depthStoreOp: "store",
            } });
            clear.end();
            const group = device.createBindGroup({ layout: depthCompare.pipeline.getBindGroupLayout(0), entries: [
                { binding: 0, resource: view },
                { binding: 1, resource: device.createSampler({ compare: "greater-equal" }) },
            ] });
            return { group, depth };
        }) : null;
        device.destroy();
        return { vendor: adapter.info.vendor, architecture: adapter.info.architecture,
            flat: original.error, either: either.error, pixel,
            depthLoad: depthLoad.error, depthCompare: depthCompare.error, depthPixels, shaders };
    });
    const receipt = { chrome: browser.version(), ...result };
    await writeFile(output, JSON.stringify(receipt, null, 2) + "\n");
    assert.match(result.flat, /interpolation sampling \(First\)/);
    assert.equal(result.either, null);
    assert.deepEqual(result.pixel, [83, 0, 0, 255]);
    assert.match(result.depthLoad, /textureLoad.*depth textures.*compatibility mode/);
    assert.equal(result.depthCompare, null);
    assert.deepEqual(result.depthPixels, [0, 0, 0, 255, 255, 0, 0, 255]);
} finally {
    await browser?.close();
    await new Promise(resolve => server.close(resolve));
}
