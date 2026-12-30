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
    const interaction = config.profile.startsWith("studio-") ? await import("./_jupyter_studio_interaction.mjs")
        : config.profile.startsWith("interaction") ? await import("./_jupyter_interaction.mjs") : null;
    await page.addInitScript(interactive => {
        let runtime;
        if (interactive) window.mounts = [];
        Object.defineProperty(window, "__molsysviewer_anywidget_runtime__", {
            configurable: true, get: () => runtime, set(value) {
                runtime = value;
                const Controller = value?.module?.MolSysViewerController;
                if (!Controller) return;
                const create = Controller.create;
                Controller.create = async function (...args) {
                    const trace = window.startup;
                    const start = performance.now();
                    const mount = interactive && { start, cell: window.jupyterapp.shell.currentWidget.content.activeCellIndex };
                    if (mount) window.mounts.push(mount);
                    const c = await create.apply(this, args);
                    if (mount) {
                        mount.sameView = !trace.view || c.model.get("runtime_viewer_id") === trace.view;
                        mount.hasView = !!c.model.get("runtime_viewer_id");
                        const cells = window.jupyterapp.shell.currentWidget.content.widgets;
                        mount.output = cells.findIndex(cell => cell.node.contains(c.canvasHost));
                        mount.sameModel = !window.inputController || c.model === window.inputController.deref()?.model;
                        mount.connected = c.canvasHost.isConnected;
                        const dispose = c.dispose;
                        c.dispose = function (...args) {
                            mount.disposed = performance.now();
                            return dispose.apply(this, args);
                        };
                        if (window.mounts[0] !== mount) return c;
                        window.inputController = new WeakRef(c);
                    }
                    trace.ms.create = start;
                    trace.ms.created = performance.now();
                    trace.view = c.model.get("runtime_viewer_id");
                    window.watchStartup(c, trace);
                    const cell = window.jupyterapp.shell.currentWidget.content.widgets[trace.index].node;
                    if (!cell.contains(c.canvasHost)) trace.error = "Controller outside target cell";
                    return c;
                };
            },
        });
    }, !!interaction);
    await page.goto("http://127.0.0.1:" + config.port + "/lab/tree/capture.ipynb?token=" + config.token,
        { waitUntil: "domcontentloaded" });
    await page.locator(".jp-NotebookPanel:visible .jp-Cell .cm-content").first().waitFor();
    const no = page.getByRole("button", { name: "No", exact: true });
    if (await no.isVisible()) await no.click();
    await page.waitForFunction(() => window.jupyterapp?.shell.currentWidget?.sessionContext.session?.kernel);

    async function run(index) {
        const error = await page.evaluate(async index => {
            const app = window.jupyterapp, notebook = app.shell.currentWidget.content;
            notebook.deselectAll();
            notebook.activeCellIndex = index;
            if (index === 0) window.startup = { index, ms: { dispatch: performance.now() } };
            await app.commands.execute("notebook:run-cell");
            const failure = notebook.widgets[index].model.outputs.toJSON().find(row => row.output_type === "error");
            return failure && failure.ename + " " + failure.evalue;
        }, index);
        assert.ok(!error, error);
    }
    for (const phase of interaction ? ["cold"] : ["cold", "warm"]) {
        report.stage = phase + " mount";
        await run(0);
        await page.waitForFunction(() => window.startup.done || window.startup.error);
        report[phase] = await page.evaluate(() => window.startup);
        assert.ok(report[phase].done, report[phase].error);
        if (interaction) await interaction.exercise(page, run, report, config);
        report.stage = phase + " close";
        await run(config.profile.startsWith("interaction-") ? 4 : interaction ? 3 : 1);
        const source = JSON.parse(await readFile(join(config.output, phase + "-python.json"), "utf8"));
        assert.equal(report[phase].view, source.view);
        await page.evaluate(() => window.jupyterapp.shell.currentWidget.content.widgets[0].model.outputs.clear());
        if (interaction) {
            await page.waitForFunction(() => window.mounts.every(m => m.disposed) && !document.querySelector("[data-molsysviewer-canvas-output]"));
            report.mounts = await page.evaluate(() => window.mounts);
            console.log("controllers", JSON.stringify(report.mounts));
        }
    }
    if (!interaction) assert.notEqual(report.cold.view, report.warm.view);
    assert.deepEqual(report.page_errors, []);
    report.outcome = "passed";
} finally {
    await browser.close();
    await writeFile(join(config.output, "observations.json"), JSON.stringify(report) + "\n");
}
