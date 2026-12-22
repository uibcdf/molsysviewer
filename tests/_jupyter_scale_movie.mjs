/** Receive the installed HP35 Movie on a mounted Jupyter canvas. */
import assert from "node:assert/strict";
import { readFile, writeFile } from "node:fs/promises";
import { createRequire } from "node:module";
import { join } from "node:path";
import { assertHp35Sample, readHp35Inputs, readHp35Native } from "../molsysviewer/js/tests/perf/hp35-section-oracle.mjs";

const config = JSON.parse(await readFile(process.env.MOLSYSVIEWER_JUPYTER_CAPTURE_SETTINGS, "utf8"));
const inputs = await readHp35Inputs(process.env.MOLSYSVIEWER_HP35_STUDY, process.env.MOLSYSVIEWER_HP35_FIXTURE);
const { plan } = inputs;
const { chromium } = createRequire(join(config.viewer_root, "molsysviewer/js/package.json"))("playwright");
const browser = await chromium.launch({
    executablePath: process.env.PW_CHROMIUM_BIN || "/usr/bin/google-chrome",
    args: ["--enable-gpu", "--use-gl=angle", "--use-angle=gl-egl", "--disable-software-rasterizer"],
});
const report = { outcome: "failed", stage: "scale Movie open", chrome: browser.version(), seeks: [], page_errors: [] };
let page;
try {
    page = await browser.newPage({ viewport: { width: 1440, height: 1100 } });
    page.setDefaultTimeout(30_000);
    page.on("pageerror", error => report.page_errors.push(error.message));
    await page.addInitScript(() => {
        let runtime;
        window.hp35Controllers = [];
        Object.defineProperty(window, "__molsysviewer_anywidget_runtime__", {
            configurable: true, get: () => runtime, set(value) {
                runtime = value;
                const Controller = value?.module?.MolSysViewerController;
                if (!Controller) return;
                const create = Controller.create;
                Controller.create = async function (...args) {
                    const controller = await create.apply(this, args);
                    window.hp35Controllers.push(controller);
                    return controller;
                };
            },
        });
    });
    await page.addInitScript({ content: `window.readHp35Native = ${readHp35Native.toString()}` });
    const cdp = await browser.newBrowserCDPSession();
    report.gpu_pid = (await cdp.send("SystemInfo.getProcessInfo")).processInfo.find(row => row.type === "GPU")?.id;
    console.log(`Chromium GPU PID ${report.gpu_pid}`);
    await page.goto(`http://127.0.0.1:${config.port}/lab/tree/capture.ipynb?token=${config.token}`,
        { waitUntil: "domcontentloaded" });
    const cell = index => page.locator(".jp-NotebookPanel:visible .jp-Cell").nth(index);
    await cell(0).locator(".cm-content").waitFor();
    const no = page.getByRole("button", { name: "No", exact: true });
    if (await no.isVisible()) await no.click();
    await page.waitForFunction(() => window.jupyterapp?.shell.currentWidget?.sessionContext.session?.kernel);

    function witness(viewerId) {
        return page.evaluate(readHp35Native, { indices: plan.atom_indices, viewerId });
    }

    async function mount(index) {
        const started = performance.now();
        await page.evaluate(async index => {
            const app = window.jupyterapp;
            app.shell.currentWidget.content.activeCellIndex = index;
            await app.commands.execute("notebook:run-cell");
        }, index);
        const result = await page.evaluate(index => {
            const output = window.jupyterapp.shell.currentWidget.content.widgets[index].model.outputs.toJSON();
            const error = output.find(row => row.output_type === "error");
            const stdout = output.filter(row => row.output_type === "stream").map(row =>
                Array.isArray(row.text) ? row.text.join("") : row.text).join("");
            return { viewerId: stdout.match(/MSV_OPEN (\S+)/)?.[1], error: error?.traceback };
        }, index);
        assert.ok(result.viewerId, JSON.stringify(result.error));
        await cell(index).locator("[data-molsysviewer-canvas-output]").first().scrollIntoViewIfNeeded();
        const { viewerId } = result;
        await page.waitForFunction(({ index, viewerId, atoms }) => {
            const host = window.jupyterapp.shell.currentWidget.content.widgets[index].node;
            return window.hp35Controllers.some(c => host.contains(c.canvasHost) && c.canvasHost.isConnected
                && c.model.get("runtime_viewer_id") === viewerId && c.getStructureData()?.elementCount === atoms
                && c.scene._activeSections.length === 1 && c.readMovingVisualState()?.structure_index === 0);
        }, { index, viewerId, atoms: inputs.atomCount }, { timeout: 60_000 });
        const native = await witness(viewerId);
        assertHp35Sample(inputs, native, 0);
        return { viewerId, ms: performance.now() - started, native };
    }

    async function kernel(code) {
        const result = await page.evaluate(async code => {
            const kernel = window.jupyterapp.shell.currentWidget.sessionContext.session.kernel;
            const query = kernel.requestExecute({ code, stop_on_error: true });
            let stdout = "", failure;
            query.onIOPub = message => {
                if (message.header.msg_type === "stream") stdout += message.content.text;
                if (message.header.msg_type === "error") failure = message.content;
            };
            const reply = await query.done;
            return { line: stdout.split("\n").findLast(line => line.startsWith("MSV_HP35 ")),
                failure: failure ?? (reply.content.status === "ok" ? undefined : reply.content) };
        }, code);
        assert.ok(!result.failure && result.line, JSON.stringify(result.failure));
        return JSON.parse(result.line.slice("MSV_HP35 ".length));
    }

    async function seek(owner, time) {
        const result = await kernel(`from time import monotonic
started = monotonic()
sample = await ${owner}.movie.seek_async(${time})
report(dict(sample=sample, seconds=monotonic() - started))`);
        const viewerId = owner === "view" ? report.open.viewerId : report.recovered.viewerId;
        const native = await witness(viewerId);
        assert.equal(result.sample.time_ms, time);
        assert.equal(result.sample.structure_index, native.frame);
        const maximumError = assertHp35Sample(inputs, native, time);
        report.seeks.push({ owner, time_ms: time, seek_ms: 1000 * result.seconds, native,
            max_coordinate_error_angstrom: maximumError });
    }

    report.open = await mount(0);
    const { viewerId } = report.open;
    report.stage = "scale Movie seek";
    for (const time of [0, 1699, 1700, 3400, 5100, 2990]) await seek("view", time);

    report.stage = "scale Movie preview";
    await kernel("await view.movie.seek_async(0)\npreview = asyncio.create_task(view.movie.play_async())\nreport(True)");
    await page.waitForFunction(viewerId => window.hp35Controllers.some(c => c.model.get("runtime_viewer_id") === viewerId
        && c.trajectory.getTrajectoryState().currentFrame === 5), viewerId);
    const paused = await kernel("paused = await view.movie.pause_async()\nawait preview\nreport(paused)");
    const pausedNative = await witness(viewerId);
    report.preview = { paused, pausedNative };
    assert.ok(paused.time_ms >= 1700 && paused.time_ms < 5100);
    assertHp35Sample(inputs, pausedNative, paused.time_ms);
    const played = await kernel("started = monotonic()\nplayed = await view.movie.play_async(start_time_ms=paused['time_ms'])\nreport(dict(sample=played, seconds=monotonic()-started))");
    const endNative = await witness(viewerId);
    assert.equal(played.sample.time_ms, plan.duration_ms);
    assertHp35Sample(inputs, endNative, played.sample.time_ms);
    Object.assign(report.preview, { played, endNative });

    report.stage = "scale Movie export";
    await page.evaluate(({ viewerId, indices }) => {
        const c = window.hp35Controllers.find(c => c.model.get("runtime_viewer_id") === viewerId);
        const render = c.getImageDataUri;
        const captures = [];
        c.getImageDataUri = async function (options) {
            const native = window.readHp35Native({ indices, viewerId });
            const started = performance.now();
            const png = await render.call(this, options);
            const pngBytes = Uint8Array.from(atob(png.split(",")[1]), letter => letter.charCodeAt(0));
            const hash = await crypto.subtle.digest("SHA-256", pngBytes);
            const checksum = Array.from(new Uint8Array(hash), byte => byte.toString(16).padStart(2, "0")).join("");
            captures.push({ native, png_sha256: checksum, capture_ms: performance.now() - started,
                width: options.width, height: options.height });
            return png;
        };
        window.finishHp35Captures = () => {
            c.getImageDataUri = render;
            return captures;
        };
    }, { viewerId, indices: plan.atom_indices });
    report.archive = await kernel("report(await capture())");
    report.captures = await page.evaluate(() => window.finishHp35Captures());
    assert.equal(report.captures.length, 14);
    for (const [index, capture] of report.captures.entries()) {
        assert.equal(report.archive.progress[index].frame_index, index);
        assert.equal(report.archive.progress[index].time_ms, 500 * index);
        assert.deepEqual([capture.width, capture.height], [640, 480]);
        assert.equal(capture.png_sha256, report.archive.frames[index].png_sha256);
        assertHp35Sample(inputs, capture.native, 500 * index);
    }

    report.stage = "scale Movie recovery";
    report.recovered = await mount(1);
    assert.notEqual(report.recovered.viewerId, viewerId);
    for (const time of [6800, 3400, 0]) await seek("restored", time);
    report.close = await kernel(`confirm_source(restored)
restored.close()
end = observe('end', baseline=_baseline)
report(dict(closed=view.closed and restored.closed, pid=os.getpid(), loaded=len(end['loaded_modules'])))`);
    assert.equal(report.close.closed, true);
    assert.deepEqual(report.page_errors, []);
    report.outcome = "passed";
    console.log("HP35 Movie: nine seeks, pause/resume, fourteen PNG captures and independent recovery passed.");
} catch (error) {
    report.error_type = error.name;
    console.error(report.stage, error.message);
    process.exitCode = 1;
} finally {
    await writeFile(join(config.output, "observations.json"), JSON.stringify(report, null, 2) + "\n");
    await browser.close();
}
