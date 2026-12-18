/** Reopen an actual 181L session, keeping both Copy Python owners independent. */
import assert from "node:assert/strict";
import { readFile, writeFile } from "node:fs/promises";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { chromium, type Page } from "playwright";
import { PythonFixtureBridge } from "./python-fixture-bridge";
import { mountCanvasPopupFixture, captureCanvasPopupControllers } from "./canvas-popup-fixture";
import { nativeState, openExport, pngButton, decode } from "./studio-image-tools";

const dir = dirname(fileURLToPath(import.meta.url));
const [source, output, mode, receipt] = process.argv.slice(2);
const origin = "http://localhost";
const uniform = "[data-molsysviewer-whole-uniform-color]";
const theme = "[data-molsysviewer-whole-color-scheme]";
const preset = "[data-molsysviewer-whole-preset]";

async function settle(page: Page) {
    await page.evaluate(() => (window as any).__popupFixtureDrain());
    await page.waitForFunction(() => {
        const c = (window as any).__mirrorController, cv = c.plugin.canvas3d;
        return c.getStructureData()?.elementCount === 1441 && cv.reprCount.value > 0 && cv.commitQueueSize.value === 0
            && !cv.camera.transition.inTransition && !c.plugin.isBusy && !c.plugin.state.data.behaviors.isUpdating.value;
    });
}

async function run() {
    assert.ok(["create", "reopen", "python"].includes(mode));
    if (mode === "python") assert.ok(receipt);
    const browser = await chromium.launch({
        headless: true, executablePath: process.env.PW_CHROMIUM_BIN,
        args: ["--use-gl=angle", "--use-angle=gl-egl", "--disable-software-rasterizer"],
    });
    const bridge = new PythonFixtureBridge(resolve(dir, "studio-live-capture-bridge.py"), resolve(dir, "../../../.."),
        90000, { args: ["--style-181l", source, ...(mode === "python" ? ["--style-copy", receipt] : [])] });
    let release: (() => Promise<void>) | undefined;
    try {
        const page = await browser.newPage({ viewport: { width: 1240, height: 940 }, acceptDownloads: true });
        const errors: string[] = [];
        page.on("pageerror", error => errors.push(error.message));
        await page.context().grantPermissions(["clipboard-read", "clipboard-write"], { origin });
        const route = origin + "/studio-style";
        await page.route(route, request => request.fulfill({ contentType: "text/html",
            body: '<div id="notebook" style="width:1200px;height:900px"></div>' }));
        release = await mountCanvasPopupFixture(page, bridge, {
            trajectoryLabel: null, beforeRender: async p => { await p.goto(route); },
        });
        await captureCanvasPopupControllers(page);
        await settle(page);
        const renderer = await page.evaluate(() => {
            const c = (window as any).__mirrorController, gl = c.plugin.canvas3d.webgl.gl;
            const ext = gl.getExtension("WEBGL_debug_renderer_info");
            if (!(gl instanceof WebGL2RenderingContext) || !ext) throw new Error("No WebGL2 identity");
            c.setPanelMode("navigate", true);
            c.groupPanel.openSection("whole");
            return gl.getParameter(ext.UNMASKED_RENDERER_WEBGL);
        });
        assert.match(renderer, /RTX 2080 Ti/);
        const picker = page.locator(uniform);
        const inspect = async () => (await bridge.request([{ studio_inspect: true }])).authority_state;
        await picker.waitFor();
        const initial = await inspect();
        const region = initial.regions[0];
        assert.equal(region.atom_indices.length, 53);
        const sample = async (name: string) => {
            await settle(page);
            const native = await page.evaluate(tag => {
                const c = (window as any).__mirrorController;
                const refs = [...c.state.globalReprs, ...c.state.regionIndex.get(tag).representations];
                const clips = refs.flatMap(ref => c.plugin.state.data.cells.get(ref).obj.data.repr.renderObjects
                    .filter((o: any) => o.state.visible && o.values.drawCount.ref.value)
                    .map(({ values: v }: any) => [v.dClipObjectCount.ref.value, ...v.uClipObjectPosition.ref.value,
                        ...v.uClipObjectRotation.ref.value, ...v.uClipObjectInvert.ref.value]));
                return { clips, camera: c.getCameraSnapshot() };
            }, region.tag);
            assert.equal(native.clips.length, 10);
            for (const clip of native.clips) assert.deepEqual(clip, [
                1, 36.00469811320755, 18.18890566037735, 9.343471698113209,
                0.7132500907522087, 0, -0.1957941425594298, 0.6730074009855939, false,
            ]);
            assert.deepEqual(native.camera.position, [32, -5, 60]);
            assert.deepEqual(native.camera.target, [34, 12, 9]);
            assert.deepEqual(native.camera.up, [-0.24, 1, 0]);
            assert.equal(native.camera.fov, Math.PI / 4);
            assert.equal(native.camera.mode, "perspective");
            console.log(name, native.clips.length, native.camera.position);
            return { name, ...native };
        };
        const records = [await sample("initial")];
        if (mode === "create") {
            assert.equal(initial.figure, undefined);
            assert.equal(initial.whole.preset, null);
            await page.locator(theme).selectOption("chain_default");
            await page.waitForFunction(selector => document.querySelector<HTMLSelectElement>(selector)?.value === "auto", preset);
            assert.deepEqual((await inspect()).whole.params, { color_scheme: "chain_default" });
            records.push(await sample("chain"));
            await picker.fill("#9da9b8");
            await page.waitForFunction(selector => document.querySelector<HTMLSelectElement>(selector)?.value === "", theme);
            records.push(await sample("uniform"));
        }
        const whole = (await inspect()).whole;
        assert.equal(whole.preset, "auto");
        assert.deepEqual(whole.params, { molstar_color_theme: { name: "uniform", params: { value: 0x9da9b8 } } });
        assert.equal(await picker.inputValue(), "#9da9b8");
        assert.equal(await page.locator(preset).inputValue(), "auto");
        const copy = async () => {
            await page.getByRole("button", { name: "Copy Python", exact: true }).click();
            await page.getByRole("status").filter({ hasText: "Python copied." }).waitFor();
            return page.evaluate(() => navigator.clipboard.readText());
        };
        const representation = await copy();
        console.log("whole", representation);
        await openExport(page);
        const control = (name: string) => page.getByLabel(name, { exact: true });
        if (mode === "create") {
            await control("Resolution Scale").selectOption("1");
            await page.waitForFunction(() => (window as any).__mirrorController.addonsScene.figureScale === 1);
            await control("Transparent Background").uncheck();
            await page.waitForFunction(() => (window as any).__mirrorController.addonsScene.figureBackground === "white");
            await control("Lighting").selectOption("ssgi");
            await page.waitForFunction(() => (window as any).__mirrorController.addonsScene.figureIllumination?.iterations === 64);
        }
        assert.equal(await control("Resolution Scale").inputValue(), "1");
        assert.equal(await control("Transparent Background").isChecked(), false);
        assert.equal(await control("Lighting").inputValue(), "ssgi");
        assert.equal(await control("Iterations").inputValue(), "64");
        assert.ok(await control("Denoise").isChecked());
        const figure = (await inspect()).figure;
        assert.deepEqual(figure, { preset: "publication-light", scale: 1, background: "white",
            illumination: { mode: "ssgi", iterations: 64, denoise: true } });
        const recipe = await copy();
        console.log("recipe", recipe);
        const before = await nativeState(page);
        assert.match(recipe, /view\.set_camera_snapshot\(spec\.camera_snapshot\)/);
        const ready = page.waitForEvent("download", { timeout: 185000 });
        const start = performance.now();
        await pngButton(page).click();
        const file = await ready;
        const ms = performance.now() - start;
        const path = resolve(output, "studio.png");
        await file.saveAs(path);
        const png = await decode(page, "data:image/png;base64," + (await readFile(path)).toString("base64"));
        assert.deepEqual([png.width, png.height], [1200, 900]);
        console.log("image", ms, JSON.stringify(png));
        assert.deepEqual(await nativeState(page), before);
        records.push(await sample("after export"));
        for (const record of records) assert.deepEqual(record.camera, before.camera);
        if (mode === "create") {
            const work = page.locator("[data-molsysviewer-work-files]");
            await work.getByLabel("Work file format", { exact: true }).selectOption("session");
            const path = resolve(output, "work.msv");
            await work.getByLabel("Path in Python session", { exact: true }).fill(path);
            await work.getByRole("button", { name: "Save file", exact: true }).click();
            const status = work.locator("[data-molsysviewer-work-file-status]");
            await status.filter({ hasText: /Saved experimental session/ }).or(work.getByRole("alert")).waitFor();
            assert.match(await status.innerText(), /Saved experimental session/);
            const { saved_state } = await bridge.request([{ studio_artifact: path, file_kind: "session" }]);
            assert.deepEqual(saved_state.view.camera, before.camera);
            assert.deepEqual(saved_state.whole, whole);
            assert.deepEqual(saved_state.figure, figure);
        }
        // The public download contains the interactive graphics. Compare the separate
        // benchmark print layout on the very same controller after the Studio actions.
        const { wall } = await bridge.request([{ style_wall: true }]);
        await page.addScriptTag({ path: resolve(dir, "harness.bundle.js") });
        // Only the print benchmark reapplies the pose to resolve Mol* scene bounds.
        // Studio and the saved work file above use the original live capture.
        await page.evaluate(async () => {
            const c = (window as any).__mirrorController, cv = c.plugin.canvas3d;
            await c.setCameraSnapshot(c.getCameraSnapshot(), 0);
            cv.commit(true);
        });
        const settled = await sample("before publication");
        records.push(settled);
        const { uri, composition, renderMs, totalMs } = await page.evaluate(async ({ wall, figure }) => {
            const w = window as any, c = w.__mirrorController;
            return w.Harness.captureWallPublication(c, { ...wall, camera: c.getCameraSnapshot() }, {
                width: 2400, height: 1800, scale: figure.scale, preset: figure.preset,
                transparent: figure.background === "transparent", illumination: figure.illumination,
            });
        }, { wall, figure });
        await writeFile(resolve(output, "publication.png"), Buffer.from(uri.split(",")[1], "base64"));
        records.push(await sample("after publication"));
        assert.deepEqual(await nativeState(page), { ...before, camera: settled.camera });
        assert.deepEqual(await page.evaluate(() => (window as any).__popupFixtureErrors), []);
        assert.deepEqual(errors, []);
        await writeFile(resolve(output, "studio.json"), JSON.stringify({
            renderer, mode, records, whole, figure, representation, recipe, ms, png,
            publication: { composition, renderMs, totalMs },
        }, null, 2) + "\n");
    } finally {
        await release?.();
        await Promise.all([browser.close(), bridge.close()]);
    }
}
run().catch(error => { console.error(error); process.exit(1); });
