/** Cold widget and a new widget in the same real kernel, after closing the first. */
import assert from "node:assert/strict";
import { readFile, writeFile } from "node:fs/promises";
import { createRequire } from "node:module";
import { join } from "node:path";

const config = JSON.parse(await readFile(process.env.MOLSYSVIEWER_JUPYTER_CAPTURE_SETTINGS, "utf8"));
const { chromium } = createRequire(join(config.viewer_root, "molsysviewer/js/package.json"))("playwright");
const browser = await chromium.launch({
    executablePath: process.env.PW_CHROMIUM_BIN || "/usr/bin/google-chrome",
    args: process.env.MOLSYSVIEWER_STARTUP_GPU === "1"
        ? ["--enable-gpu", "--use-gl=angle", "--use-angle=gl-egl", "--disable-software-rasterizer"]
        : ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"],
});
const report = { outcome: "failed", chrome: browser.version(), page_errors: [] };
try {
    const page = await browser.newPage({ viewport: { width: 1440, height: 1100 } });
    page.setDefaultTimeout(40_000);
    page.on("pageerror", error => report.page_errors.push(error.message));
    await page.addInitScript({ path: join(config.viewer_root, "devtools/e2e/startup-pick.js") });
    await page.addInitScript(() => {
        let runtime;
        Object.defineProperty(window, "__molsysviewer_anywidget_runtime__", {
            configurable: true, get: () => runtime, set(value) {
                runtime = value;
                const Controller = value?.module?.MolSysViewerController;
                if (!Controller) return;
                const create = Controller.create;
                Controller.create = async function (...args) {
                    const trace = window.startup;
                    trace.ms.create = performance.now();
                    const c = await create.apply(this, args);
                    trace.ms.created = performance.now();
                    trace.view = c.model.get("runtime_viewer_id");
                    window.watchStartup(c, trace);
                    const cell = window.jupyterapp.shell.currentWidget.content.widgets[trace.index].node;
                    if (!cell.contains(c.canvasHost)) trace.error = "Controller outside target cell";
                    return c;
                };
            },
        });
    });
    await page.goto("http://127.0.0.1:" + config.port + "/lab/tree/capture.ipynb?token=" + config.token,
        { waitUntil: "domcontentloaded" });
    await page.locator(".jp-NotebookPanel:visible .jp-Cell .cm-content").first().waitFor();
    const no = page.getByRole("button", { name: "No", exact: true });
    if (await no.isVisible()) await no.click();
    await page.waitForFunction(() => window.jupyterapp?.shell.currentWidget?.sessionContext.session?.kernel);

    async function run(index) {
        const error = await page.evaluate(async index => {
            const app = window.jupyterapp, notebook = app.shell.currentWidget.content;
            notebook.activeCellIndex = index;
            if (index % 2 === 0) window.startup = { index, ms: { dispatch: performance.now() } };
            await app.commands.execute("notebook:run-cell");
            const failure = notebook.widgets[index].model.outputs.toJSON().find(row => row.output_type === "error");
            return failure && failure.ename + " " + failure.evalue;
        }, index);
        assert.ok(!error, error);
    }
    for (const phase of ["cold", "warm"]) {
        report.stage = phase + " mount";
        await run(0);
        await page.waitForFunction(() => window.startup.done || window.startup.error);
        report[phase] = await page.evaluate(() => window.startup);
        assert.ok(report[phase].done, report[phase].error);
        report.stage = phase + " close";
        await run(1);
        const source = JSON.parse(await readFile(join(config.output, phase + "-python.json"), "utf8"));
        assert.equal(report[phase].view, source.view);
        await page.evaluate(() => window.jupyterapp.shell.currentWidget.content.widgets[0].model.outputs.clear());
    }
    assert.notEqual(report.cold.view, report.warm.view);
    assert.deepEqual(report.page_errors, []);
    report.outcome = "passed";
} finally {
    await browser.close();
    await writeFile(join(config.output, "observations.json"), JSON.stringify(report) + "\n");
}
