/** Exercise the public controls, Python projection and both real download owners. */
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { readFile, writeFile } from "node:fs/promises";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import type { Page } from "playwright";
import { chromium } from "./e2e-browser";
import { withFixtureWorkspace } from "./fixture-workspace";
import { PythonFixtureBridge } from "./python-fixture-bridge";
import { captureCanvasPopupControllers, mountCanvasPopupFixture } from "./canvas-popup-fixture";
import { decode, detach, nativeState, openExport, pngButton, status } from "./studio-image-tools";

const dir = dirname(fileURLToPath(import.meta.url));
const evidence = process.env.E2E_MOVING_CAPTURE_ARTIFACT_DIR;
const lighting = (iterations: number, denoise = false) => ({ mode: "ssgi", iterations, denoise });
const selected = (page: Page, name: string) => page.getByLabel(name, { exact: true });

async function projected(page: Page, iterations: number | null, denoise = false) {
    await page.waitForFunction(({ iterations, denoise }) => {
        const figure = (window as any).__mirrorController.addonsScene;
        if (!figure) return false;
        return iterations === null ? figure.figureIllumination === undefined
            : figure.figureIllumination?.iterations === iterations && figure.figureIllumination.denoise === denoise;
    }, { iterations, denoise });
    assert.equal(await selected(page, "Lighting").inputValue(), iterations === null ? "standard" : "ssgi");
    if (iterations !== null) {
        assert.equal(await selected(page, "Iterations").inputValue(), String(iterations));
        assert.equal(await selected(page, "Denoise").isChecked(), denoise);
    }
}

async function download(panel: Page, canvas: Page, workspace: string, name: string, iterations?: number, denoise = false) {
    const before = await nativeState(canvas);
    const ready = panel.waitForEvent("download", { timeout: 185000 });
    const start = performance.now();
    await pngButton(panel).click();
    const file = await ready;
    const ms = performance.now() - start;
    const path = resolve(workspace, name + ".png");
    await file.saveAs(path);
    const report = JSON.parse(execFileSync(process.env.PYTHON || "python", ["-B", "-c", `
from PIL import Image
import json, sys
with Image.open(sys.argv[1]) as image:
    print(image.info.get("MolSysViewer illumination", "null"))
    image.verify()
`, path], { encoding: "utf-8" }));
    if (iterations) {
        assert.deepEqual(report.requested, lighting(iterations, denoise));
        assert.deepEqual(report.actual, { ...lighting(iterations, denoise), schedule: "ssgi-ramp-v1", sample_level: 4 });
    } else assert.equal(report, null);
    const bytes = await readFile(path);
    const pixels = await decode(panel, "data:image/png;base64," + bytes.toString("base64"));
    assert.deepEqual([pixels.width, pixels.height], before.size);
    assert.ok(pixels.visible > 100);
    const after = await nativeState(canvas);
    assert.deepEqual(after, before);
    assert.equal(await status(panel).innerText(), "PNG download started.");
    if (panel !== canvas) {
        const hidden = await nativeState(panel);
        assert.equal(hidden.animating, false);
        assert.equal(hidden.atoms, 0);
    }
    if (evidence) {
        await writeFile(resolve(evidence, name + ".png"), bytes);
        await writeFile(resolve(evidence, name + ".json"), JSON.stringify({ before, after, pixels, report, ms }, null, 2));
    }
    console.log("[Studio lighting]", name, pixels.sha256, ms.toFixed(1));
    return pixels;
}

async function cancelTracing(panel: Page, canvas: Page) {
    const before = await nativeState(canvas);
    await selected(panel, "Iterations").selectOption("256");
    await projected(panel, 256);
    assert.equal(await status(panel).textContent(), "");
    await pngButton(panel).click();
    await panel.waitForFunction(() => /[1-9]\d* \/ 256 iterations/.test(
        document.querySelector("[data-molsysviewer-export-image-status]")?.textContent || ""));
    if (evidence && panel !== canvas) {
        await selected(panel, "Lighting").locator("xpath=../..").screenshot({ path: resolve(evidence, "progress.png") });
    }
    await panel.getByRole("button", { name: "Cancel PNG", exact: true }).click();
    await panel.waitForFunction(() => document.querySelector("[data-molsysviewer-export-image-status]")
        ?.textContent?.includes("cancelled"));
    await canvas.waitForFunction(() => !(window as any).__mirrorController.imageRenderer.pending);
    assert.deepEqual(await nativeState(canvas), before);
    await selected(panel, "Iterations").selectOption("4");
    await projected(panel, 4);
}

async function exercise(page: Page, bridge: PythonFixtureBridge, workspace: string) {
    const local: string[] = [];
    page.on("download", file => local.push(file.suggestedFilename()));
    await openExport(page);
    await projected(page, null);
    if (await selected(page, "Resolution Scale").inputValue() !== "1") {
        await selected(page, "Resolution Scale").selectOption("1");
        await page.waitForFunction(() => (window as any).__mirrorController.addonsScene.figureScale === 1);
    }
    const initial = (await bridge.request([{ studio_inspect: true }])).authority_state;
    const ordinary = await download(page, page, workspace, "ordinary");
    await selected(page, "Lighting").selectOption("ssgi");
    await projected(page, 64, true);
    assert.equal(await status(page).textContent(), "");
    if (process.env.E2E_STUDIO_181L) {
        const denoised = await download(page, page, workspace, "denoised", 64, true);
        assert.notEqual(denoised.sha256, ordinary.sha256);
    }
    await selected(page, "Iterations").selectOption("4");
    await projected(page, 4, true);
    await selected(page, "Denoise").uncheck();
    await projected(page, 4);
    const authority = await bridge.request([{ studio_inspect: true }]);
    assert.deepEqual(authority.authority_state.figure, { ...initial.figure, illumination: lighting(4) });
    const oversized = await page.evaluate(async illumination => {
        const ctrl = (window as any).__mirrorController;
        return (await ctrl.getImageDataUri({ width: 2 ** 24, height: 256, illumination })).error_type;
    }, lighting(4));
    assert.equal(oversized, "GPU_LIMIT_EXCEEDED");
    await cancelTracing(page, page);
    const lit = await download(page, page, workspace, "local-lit", 4);
    assert.notEqual(lit.sha256, ordinary.sha256);
    const panel = await detach(page);
    const remote: string[] = [];
    panel.on("download", file => remote.push(file.suggestedFilename()));
    await projected(panel, 4);
    // Start with an unsupported request. Restore the capability before retry.
    await page.evaluate(() => {
        const w = window as any, ext = w.__mirrorController.plugin.canvas3d.webgl.extensions;
        w.__restoreFloat = ext.colorBufferFloat;
        ext.colorBufferFloat = null;
    });
    try {
        await pngButton(panel).click();
        await panel.waitForFunction(() => document.querySelector("[data-molsysviewer-export-image-status]")
            ?.textContent?.includes("does not support SSGI"));
    } finally {
        await page.evaluate(() => {
            const w = window as any;
            w.__mirrorController.plugin.canvas3d.webgl.extensions.colorBufferFloat = w.__restoreFloat;
        });
    }
    await cancelTracing(panel, page);
    assert.equal(remote.length, 0);
    const detached = await download(panel, page, workspace, "detached-lit", 4);
    assert.deepEqual(detached, lit);
    await selected(panel, "Lighting").selectOption("standard");
    await projected(panel, null);
    await projected(page, null);
    const restored = await download(panel, page, workspace, "restored");
    assert.deepEqual(restored, ordinary);
    const recovered = (await bridge.request([{ studio_inspect: true }])).authority_state;
    for (const key of ["figure", "structure", "whole", "regions", "layers", "shapes", "sections", "annotations"]) {
        assert.deepEqual(recovered[key], initial[key], key);
    }
    assert.equal(local.length, process.env.E2E_STUDIO_181L ? 3 : 2);
    assert.equal(remote.length, 2);
    assert.deepEqual(await page.evaluate(() => (window as any).__popupFixtureErrors), []);
    await panel.close();
}

async function run() {
    const source = process.env.E2E_STUDIO_181L;
    await withFixtureWorkspace("studio-illumination", async workspace => {
        const browser = await chromium.launch();
        const bridge = new PythonFixtureBridge(resolve(dir, "studio-live-capture-bridge.py"), resolve(dir, "../../../.."),
            90000, { args: source ? ["--lighting-181l", source] : [] });
        let release: (() => Promise<void>) | undefined;
        try {
            const page = await browser.newPage({ viewport: { width: 1200, height: 900 }, acceptDownloads: true });
            const errors: string[] = [];
            const observe = (p: Page) => p.on("pageerror", error => errors.push(String(error)));
            observe(page);
            page.context().on("page", observe);
            release = await mountCanvasPopupFixture(page, bridge, {
                trajectoryLabel: source ? null : "1 / 3",
                beforeRender: p => p.evaluate(() => {
                    Object.assign(document.getElementById("notebook")!.style, { width: "520px", height: "400px" });
                }),
            });
            await captureCanvasPopupControllers(page);
            await page.waitForFunction(atoms => {
                const c = (window as any).__mirrorController, cv = c.plugin.canvas3d;
                return c.getStructureData()?.elementCount === atoms && cv.reprCount.value >= 1 && cv.commitQueueSize.value === 0
                    && !cv.camera.transition.inTransition && !c.plugin.isBusy && !c.plugin.state.data.behaviors.isUpdating.value;
            }, source ? 1441 : 62);
            await exercise(page, bridge, workspace);
            assert.deepEqual(errors, []);
        } finally {
            await release?.();
            await Promise.all([browser.close(), bridge.close()]);
        }
    });
}

run().catch(error => { console.error(error); process.exit(1); });
