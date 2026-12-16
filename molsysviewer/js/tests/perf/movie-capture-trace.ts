/** Diagnose the first Movie ZIP on SwiftShader without changing the registered test. */
import assert from "node:assert/strict";
import { mkdir } from "node:fs/promises";
import { resolve } from "node:path";
import { setTimeout as delay } from "node:timers/promises";
import { chromium } from "../e2e/e2e-browser";
import { mountCanvasPopupFixture, captureCanvasPopupControllers } from "../e2e/canvas-popup-fixture";
import { PythonFixtureBridge } from "../e2e/python-fixture-bridge";
import { fixtureEnvironment } from "../e2e/fixture-workspace";

// Compile from molsysviewer/js. Give each trial its own fresh workspace.
const [, , mode, destination] = process.argv;
assert.ok(["loaded", "fence", "steady"].includes(mode) && destination, "Expected loaded|fence|steady and directory");
const directory = resolve(destination);
await mkdir(directory);
const bridge = new PythonFixtureBridge(resolve("tests/e2e/movie-export-bridge.py"), resolve("../.."), 60000,
    { env: fixtureEnvironment(directory) });
const browser = await chromium.launch();
let release: (() => Promise<void>) | undefined;
try {
    const page = await browser.newPage({ viewport: { width: 1000, height: 800 } });
    page.on("console", message => { if (message.text().startsWith("TRACE")) console.log(message.text()); });
    const send = (data: unknown) => page.evaluate(v => (window as any).__popupWidgetModel.send(v), data);
    release = await mountCanvasPopupFixture(page, bridge);
    await captureCanvasPopupControllers(page);
    await send({ movie_composition_setup: true });
    await page.waitForSelector('[data-molsysviewer-plot-navigation="control"]');
    await page.locator('[data-molsysviewer-datacard="control"]').evaluate((el: HTMLElement) => {
        el.style.left = "20px";
        el.style.top = Math.max(12, el.parentElement!.clientHeight - el.getBoundingClientRect().height - 20) + "px";
    });
    await page.evaluate(() => {
        const w = window as any, c = w.__mirrorController, gl = c.plugin.canvas3d.webgl.gl;
        const trace = w.trace = (...args: unknown[]) =>
            console.log("TRACE", performance.now().toFixed(1), ...args.map(x => JSON.stringify(x)));
        const renderer = gl.getParameter(gl.getExtension("WEBGL_debug_renderer_info").UNMASKED_RENDERER_WEBGL);
        trace("renderer", renderer);
        if (!/SwiftShader/i.test(renderer)) throw Error("Expected SwiftShader");
        // Preserve synchronous methods and the calling object on this disposable page.
        function timed(obj: any, key: string, label: string, meta?: (args: any[]) => unknown) {
            const original = obj[key];
            obj[key] = function(...args: any[]) {
                trace(label + " begin", meta?.(args));
                const out = original.apply(this, args);
                if (out?.then) return out.finally(() => trace(label + " end"));
                trace(label + " end");
                return out;
            };
        }
        timed(c, "getImageDataUri", "image", ([o]) => [o.width, o.height, o.sampleLevel]);
        // Inspect only on first access so the probe doesn't warm the image pass.
        const helper = c.plugin.helpers.viewportScreenshot;
        const get = Object.getOwnPropertyDescriptor(Object.getPrototypeOf(helper), "imagePass")!.get!;
        const seen = new WeakSet();
        Object.defineProperty(helper, "imagePass", { configurable: true, get() {
            const pass = get.call(this);
            if (!seen.has(pass)) {
                seen.add(pass);
                timed(pass, "getImageData", "native", () => [pass.props.multiSample,
                    pass.props.postprocessing.antialiasing.name, pass.props.postprocessing.occlusion.name,
                    pass.props.postprocessing.outline.name]);
                timed(pass, "render", "render");
                timed(pass.drawPass, "render", "sample");
            }
            return pass;
        } });
        timed(c.plugin.canvas3d.webgl, "readPixels", "read", args => args.slice(0, 4));
        timed(HTMLCanvasElement.prototype, "toDataURL", "encode");
        const original = w.__popupWidgetModel.send;
        w.__popupWidgetModel.send = function(event: any, ...args: unknown[]) {
            const value = event.payload ?? event;
            if (value.movie_frame) trace("delivery", value.movie_frame.frame_index);
            return original.call(this, event, ...args);
        };
        trace("mounted", { atoms: c.getStructureData()?.elementCount,
            frame: c.trajectory.getTrajectoryState().currentFrame, representations: c.plugin.canvas3d.reprCount.value });
    });
    if (mode !== "loaded") {
        await page.waitForFunction(() => {
            const c = (window as any).__mirrorController, canvas = c.plugin.canvas3d;
            return !c.plugin.isBusy && !c.plugin.state.data.behaviors.isUpdating.value &&
                canvas.commitQueueSize.value === 0 && !canvas.camera.transition.inTransition && canvas.didDraw.value > 0;
        });
    }
    await page.evaluate(async mode => {
        const w = window as any, canvas = w.__mirrorController.plugin.canvas3d;
        if (mode === "fence") await canvas.webgl.waitForGpuCommandsComplete();
        if (mode === "steady") {
            const deadline = performance.now() + 12000;
            for (;;) {
                const previous = canvas.didDraw.value;
                await canvas.webgl.waitForGpuCommandsComplete();
                await new Promise(done => requestAnimationFrame(done));
                w.trace("draw", previous, canvas.didDraw.value);
                if (previous === canvas.didDraw.value) break;
                if (performance.now() > deadline) throw Error("No stable draw");
            }
        }
        w.trace("start");
    }, mode);
    // Diagnostic only. Finish the slow image to locate the wait beyond the original 15 s deadline.
    await send({ movie_export: { path: resolve(directory, "trace.zip"), width: 1280, height: 720, timeout: 55 } });
    const deadline = performance.now() + 120000;
    for (;;) {
        const result = (await send({ movie_export_status: true })).movie_export_result;
        if (result) {
            assert.equal(result.ok, true, result.traceback);
            break;
        }
        if (performance.now() > deadline) throw Error("Movie trace did not finish");
        await delay(100);
    }
} finally {
    await release?.();
    await bridge.close();
    await browser.close();
}
