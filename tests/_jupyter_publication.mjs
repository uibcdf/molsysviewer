/** Drive the installed Studio controls through the real notebook comm. */
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { readFile, writeFile } from "node:fs/promises";
import { dirname, join } from "node:path";

const settings = process.env.MOLSYSVIEWER_JUPYTER_CAPTURE_SETTINGS;
const out = dirname(settings);
const config = JSON.parse(await readFile(settings, "utf8"));
const { chromium } = createRequire(join(config.viewer_root, "molsysviewer/js/package.json"))("playwright");
const browser = await chromium.launch({
    executablePath: process.env.PW_CHROMIUM_BIN || "/usr/bin/google-chrome",
    args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"],
});
let stage = "publication launch";
let page;
try {
    page = await browser.newPage({ acceptDownloads: true, viewport: { width: 1440, height: 1100 } });
    page.setDefaultTimeout(30_000);
    page.on("pageerror", error => console.error("Publication page:", error.message));
    await page.addInitScript(() => {
        let runtime;
        window.publicationControllers = [];
        Object.defineProperty(window, "__molsysviewer_anywidget_runtime__", {
            configurable: true, get: () => runtime, set(value) {
                runtime = value;
                const Controller = value?.module?.MolSysViewerController;
                if (!Controller) return;
                const create = Controller.create;
                Controller.create = async function (...args) {
                    const controller = await create.apply(this, args);
                    window.publicationControllers.push(controller);
                    return controller;
                };
            },
        });
    });
    await page.goto(`http://127.0.0.1:${config.port}/lab/tree/capture.ipynb?token=${config.token}`,
        { waitUntil: "domcontentloaded" });
    const cell = index => page.locator(".jp-NotebookPanel:visible .jp-Cell").nth(index);
    await cell(0).locator(".cm-content").waitFor();
    const no = page.getByRole("button", { name: "No", exact: true });
    if (await no.isVisible()) await no.click();

    async function runCell(index) {
        const source = cell(index);
        await page.getByText(/MolSysViewer capture receiving\s*\|\s*Idle/).waitFor();
        await page.evaluate(async index => {
            const app = window.jupyterapp;
            app.shell.currentWidget.content.activeCellIndex = index;
            await app.commands.execute("notebook:run-cell");
        }, index);
        const error = await page.evaluate(index => {
            const model = window.jupyterapp.shell.currentWidget.content.widgets[index].model;
            return model.outputs.toJSON().filter(output => output.output_type === "error")
                .map(output => [output.ename, output.evalue, output.traceback.slice(-2)]);
        }, index);
        assert.equal(error.length, 0, JSON.stringify(error));
        return source;
    }

    async function execute(index, atoms) {
        const source = await runCell(index);
        // Jupyter can defer drawing a mounted output below the viewport.
        await source.locator("[data-molsysviewer-canvas-output]").first().scrollIntoViewIfNeeded();
        await page.waitForFunction(({ index, atoms }) => {
            const host = window.jupyterapp.shell.currentWidget.content.widgets[index].node;
            return window.publicationControllers.some(c => host?.contains(c.canvasHost)
                && c.getStructureData()?.elementCount === atoms);
        }, { index, atoms }, { timeout: 45_000 });
        return source;
    }

    const state = source => source.evaluate(host => {
        const controller = window.publicationControllers.find(c => host.contains(c.canvasHost));
        const camera = controller.getCameraSnapshot();
        return { atoms: controller.getStructureData().elementCount,
            frame: controller.trajectory.getTrajectoryState().currentFrame,
            camera: { position: camera.position, target: camera.target, up: camera.up } };
    });

    async function configure(source, choices) {
        // The saved figure can open on an add-on workspace or with a compact dock.
        // Select Export on the exact receiving canvas before using its ordinary UI.
        await source.evaluate(host => {
            const controller = window.publicationControllers.find(c => host.contains(c.canvasHost));
            controller.selectWorkspace("core");
            controller.setPanelMode("navigate", true);
            if (!controller.groupPanel.openSection("export")) throw Error("Studio Export could not be selected.");
        });
        const panel = source.locator("[data-molsysviewer-publication-proof]");
        if (!await panel.evaluate(details => details.open)) {
            await panel.locator("summary").click();
        }
        for (const [label, file] of choices.files) await panel.getByLabel(label, { exact: true }).setInputFiles(file);
        await panel.getByLabel("Paper", { exact: true }).selectOption(choices.paper);
        await panel.getByLabel("Layout", { exact: true }).selectOption(choices.layout);
        await panel.getByRole("button", { name: "Preview publication" }).click();
        const preview = panel.getByRole("img", { name: "Publication proof preview" });
        await preview.waitFor();
        assert.ok(await preview.evaluate(image => image.decode().then(() => image.naturalWidth > 0)));
        return panel;
    }

    async function download(panel, filename, format) {
        await panel.getByLabel("Download format", { exact: true }).selectOption(format);
        const ready = page.waitForEvent("download");
        await panel.getByRole("button", { name: "Download proof" }).click();
        await (await ready).saveAs(join(out, filename));
    }

    stage = "publication 181L";
    const wall = await execute(0, 1441);
    const files = JSON.parse(await readFile(join(out, "publication-inputs.json"), "utf8"));
    const first = await state(wall);
    const wallPanel = await configure(wall, {
        files: [["Molecular PNG", files["181L-film.png"]], ["Annotations (PNG or SVG)", files["181L-overlay.png"]]],
        paper: "dark", layout: "scene",
    });
    await download(wallPanel, "181L-dark.png", "png");
    assert.deepEqual(await state(wall), first);

    stage = "publication TcTIM";
    const tctim = await execute(1, 3983);
    const second = await state(tctim);
    const settings = { files: [["Molecular PNG", files["TcTIM-film.png"]], ["Plot (PNG or SVG)", files["TcTIM-plot.svg"]]],
        paper: "white", layout: "stacked" };
    const panel = await configure(tctim, settings);
    for (const format of ["png", "pdf", "json"]) await download(panel, `TcTIM-stacked.${format}`, format);
    assert.deepEqual(await state(tctim), second);

    stage = "publication recovery";
    const recovered = await runCell(2);
    await recovered.getByText("PUBLICATION RECOVERED", { exact: true }).waitFor();
    assert.deepEqual(await readFile(join(out, "TcTIM-reopened.pdf")), await readFile(join(out, "TcTIM-stacked.pdf")));
    await recovered.locator("[data-molsysviewer-canvas-output]").first().scrollIntoViewIfNeeded();
    await page.waitForFunction(() => window.publicationControllers.some(c => c.canvasHost.isConnected
        && window.jupyterapp.shell.currentWidget.content.widgets[2].node.contains(c.canvasHost)
        && c.getStructureData()?.elementCount === 3983), undefined, { timeout: 20_000 });
    const restoredPanel = await configure(recovered, settings);
    await download(restoredPanel, "TcTIM-reattached.pdf", "pdf");
    assert.deepEqual(await readFile(join(out, "TcTIM-reattached.pdf")), await readFile(join(out, "TcTIM-stacked.pdf")));
    await writeFile(join(out, "observations.json"), JSON.stringify({ outcome: "passed", chrome: browser.version(),
        publication_cases: 3, wall: first, tctim: second, recoveredPdf: true, reattachedPdf: true, reattachedAtoms: 3983 }, null, 2) + "\n");
} catch (error) {
    await writeFile(join(out, "observations.json"), JSON.stringify({ outcome: "failed", stage, error_type: error.name }, null, 2) + "\n");
    console.error(stage, error.message);
    if (page) console.error("Publication notebook view:", await page.evaluate(() => ({
        controllers: window.publicationControllers?.map(c => ({ atoms: c.getStructureData()?.elementCount,
            workspace: c.currentWorkspace, expanded: c.groupPanel.isExpanded(), dock: c.sharedShell?.mode })),
        cells: window.jupyterapp?.shell.currentWidget?.content.widgets.map(cell => ({
            executed: cell.model.executionCount, live: cell.node.isConnected,
            outputs: cell.model.outputs.toJSON().map(output => output.output_type),
        })),
    })).catch(() => null));
    process.exitCode = 1;
} finally {
    await browser.close();
}
