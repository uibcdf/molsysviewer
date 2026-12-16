/** The shared launcher selects SwiftShader. Only an explicit device opts into ANGLE/EGL. */
import assert from "node:assert/strict";
import { readFileSync, writeFileSync } from "node:fs";
import { resolve } from "node:path";
import { chromium as localChromium, type Page } from "playwright";
import { chromium } from "../e2e/e2e-browser";

async function capture(page: Page, scene: any, expectedGpu?: string) {
    return page.evaluate(async ({ scene, expectedGpu }) => {
        const camera = scene.camera;
        const w = window as any, c = w.c, canvas = c.plugin.canvas3d;
        const gl = canvas.webgl.gl, ext = gl.getExtension("WEBGL_debug_renderer_info");
        const renderer = ext && gl.getParameter(ext.UNMASKED_RENDERER_WEBGL);
        if (!(gl instanceof WebGL2RenderingContext) || !renderer) throw new Error("WebGL2 renderer unavailable");
        if (expectedGpu) {
            if (!renderer.includes(expectedGpu) || /swiftshader|llvmpipe|softpipe|lavapipe|software/i.test(renderer)) {
                throw new Error("Expected " + expectedGpu + ", received " + renderer);
            }
        } else if (!/SwiftShader/i.test(renderer)) throw new Error("Expected the software reference renderer");
        console.info("181L renderer " + renderer);
        const frame = () => c.trajectory.getTrajectoryState().currentFrame;
        const ready = () => !c.plugin.state.data.behaviors.isUpdating.value && canvas.commitQueueSize.value === 0;
        const draw = () => w.Harness.readCanvasDraw(canvas, () => performance.now(), 30000, undefined, ready);
        await draw();
        const source = c.getStructureData();
        if (frame() !== 0 || source?.elementCount !== 1441) throw new Error("Unexpected 181L frame or atom count");
        const size = [gl.drawingBufferWidth, gl.drawingBufferHeight];
        const before = canvas.webgl.resources.getByteCounts();
        const options = { width: 800, height: 600, scale: 1, preset: "current", transparent: false };
        const start = performance.now();
        const result = scene.section
            ? await w.Harness.captureWallPublication(c, scene, options)
            : { uri: await c.getImageDataUri({ ...options, cameraSnapshot: camera, signal: new AbortController().signal }),
                renderMs: performance.now() - start };
        const afterCapture = canvas.webgl.resources.getByteCounts();
        await w.sampleBrowserMemory("afterCapture");
        console.info("181L image pass finished");
        const { uri } = result;
        if (typeof uri !== "string" || !uri.startsWith("data:image/png;base64,")) {
            throw new Error("The ordinary image pass returned no PNG");
        }
        const pass = c.plugin.helpers.viewportScreenshot.imagePass;
        const props = pass.props;
        const settings = { ...options, multiSample: props.multiSample, illumination: props.illumination.enabled,
            antialiasing: props.postprocessing.antialiasing.name, background: canvas.props.renderer.backgroundColor };
        if (settings.illumination || pass.width !== options.width || pass.height !== options.height) {
            throw new Error("Unexpected ordinary image pass");
        }
        const restored = c.getCameraSnapshot();
        for (const key of ["position", "up", "target"]) {
            if (JSON.stringify(camera[key]) !== JSON.stringify(restored[key])) throw new Error("Capture changed " + key);
        }

        // Rotate position and up around the world Y axis. Keep the orbit in
        // the page so Playwright round trips never enter the interval series.
        const rotate = ([x, y, z]: number[], a: number) =>
            [x * Math.cos(a) + z * Math.sin(a), y, z * Math.cos(a) - x * Math.sin(a)];
        const offset = camera.position.map((x: number, i: number) => x - camera.target[i]);
        const intervals: number[] = [];
        let previous = await draw();
        for (let i = -9; i <= 100; i++) {
            const angle = 2 * Math.PI * i / 100;
            const position = rotate(offset, angle).map((x, j) => x + camera.target[j]);
            const up = rotate(camera.up, angle);
            canvas.camera.setState({ position, up }, 0);
            const at = await draw();
            const actual = c.getCameraSnapshot();
            for (const [key, expected] of Object.entries({ position, up, target: camera.target })) {
                if ((expected as number[]).some((v, j) => !Number.isFinite(actual[key][j]) || Math.abs(actual[key][j] - v) > 1e-5)) {
                    throw new Error("Orbit lost its requested " + key + " at step " + i);
                }
            }
            if (frame() !== 0 || c.getStructureData() !== source) throw new Error("Orbit changed the source model");
            if (i > 0) intervals.push(at - previous);
            previous = at;
        }
        const webglBytes = { before, afterCapture, afterOrbit: canvas.webgl.resources.getByteCounts() };
        return { renderer, size, dpr: devicePixelRatio, settings, ...result, intervals, webglBytes };
    }, { scene, expectedGpu });
}

export async function runWallBaseline(
    directory: string,
    mount: (page: Page, scene: any, width: number, height: number) => Promise<void>,
    pocket: (page: Page, mode: string, scene: any) => Promise<unknown>,
    expectedGpu?: string,
) {
    if (process.env.E2E_WS_ENDPOINT || process.env.E2E_ALLOW_SKIP === "1") {
        throw new Error("The benchmark needs independent local launches and mandatory WebGL2");
    }
    const { wall } = JSON.parse(readFileSync(resolve(directory, "scenes.json"), "utf8"));
    const viewport = expectedGpu ? { width: 1920, height: 1080 } : { width: 800, height: 600 };
    for (let run = 1; run <= 3; run++) {
        const browser = expectedGpu ? await localChromium.launch({
            headless: true,
            executablePath: process.env.PW_CHROMIUM_BIN ?? "/usr/bin/google-chrome",
            args: ["--use-gl=angle", "--use-angle=gl-egl", "--disable-software-rasterizer"],
        }) : await chromium.launch();
        try {
            const page = await browser.newPage({ viewport, deviceScaleFactor: 1 });
            const browserRssKiB: Record<string, number | null> = {};
            // The software launcher exposes an isolated context, not the raw browser.
            const launched = page.context().browser();
            assert.ok(launched);
            const session = await launched.newBrowserCDPSession();
            // CDP identifies only this launch. Summed RSS includes shared pages.
            // Never poll the browser in the timed orbit or inside the image pass.
            const sampleMemory = async (stage: string) => {
                browserRssKiB[stage] = null;
                if (process.platform !== "linux") return;
                const { processInfo } = await session.send("SystemInfo.getProcessInfo");
                let total = 0;
                for (const { id } of processInfo) {
                    try {
                        const row = /^VmRSS:\s+(\d+) kB$/m.exec(readFileSync("/proc/" + id + "/status", "utf8"));
                        if (!row) return;
                        total += Number(row[1]);
                    } catch (error: any) {
                        if (error.code === "ENOENT" || error.code === "EACCES") return;
                        throw error;
                    }
                }
                browserRssKiB[stage] = total || null;
            };
            await page.exposeFunction("sampleBrowserMemory", sampleMemory);
            await sampleMemory("idle");
            const errors: string[] = [];
            page.on("pageerror", error => errors.push(error.message));
            page.on("console", message => {
                if (message.type() === "error") errors.push(message.text());
                if (message.text().startsWith("181L ")) console.log(message.text());
            });
            const start = performance.now();
            await mount(page, wall, viewport.width, viewport.height);
            const mountMs = performance.now() - start;
            await sampleMemory("mounted");
            console.log("Mounted 181L launch", run);
            const { uri, withoutLegend, ...sample } = await capture(page, wall, expectedGpu);
            await sampleMemory("afterOrbit");
            if (wall.section) writeFileSync(resolve(directory, "no-legend-" + run + ".png"),
                Buffer.from(withoutLegend.split(",")[1], "base64"));
            assert.deepEqual(sample.size, [viewport.width, viewport.height]);
            assert.equal(sample.dpr, 1);
            const stem = resolve(directory, "launch-" + run);
            writeFileSync(stem + ".png", Buffer.from(uri.split(",")[1], "base64"));
            if (run === 1) await page.screenshot({ path: resolve(directory, "interactive.png") });
            // The existing scientific guard verifies both mouth clips, the cut,
            // the Asp10 O label and all 53 indices returned by a real click.
            const layers = await pocket(page, "wall", wall);
            const pickMs = await page.evaluate(() => (window as any).pickMs);
            assert.ok(Number.isFinite(pickMs) && pickMs >= 0);
            await page.evaluate(() => (window as any).c.dispose());
            await sampleMemory("disposed");
            assert.deepEqual(errors, []);
            writeFileSync(stem + ".json", JSON.stringify({
                run, browser: browser.version(), expectedGpu, mountMs, pickMs, ...sample, layers, browserRssKiB,
            }));
            console.log("Completed 181L launch", run);
        } finally {
            await browser.close();
        }
    }
}
