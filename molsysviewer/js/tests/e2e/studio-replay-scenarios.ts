import assert from "node:assert/strict";
import { resolve } from "node:path";
import type { Page } from "playwright";
import { captureCanvasPopupControllers, mountCanvasPopupFixture } from "./canvas-popup-fixture";
import { PythonFixtureBridge } from "./python-fixture-bridge";

/** Check the selected source on an actual widget with clipboard access unavailable. */
export async function checkStudioReplay(page: Page, dir: string) {
    const bridge = new PythonFixtureBridge(resolve(dir, "studio-live-capture-bridge.py"), resolve(dir, "../../../.."),
        90000, { args: ["--studio-replay"] });
    let release: (() => Promise<void>) | undefined;
    const errors: string[] = [];
    page.on("pageerror", error => errors.push(String(error)));
    try {
        release = await mountCanvasPopupFixture(page, bridge);
        await captureCanvasPopupControllers(page);
        const copy = async (section: string, name: string, label: string) => {
            await page.evaluate(key => {
                const c = (window as any).__mirrorController;
                c.setPanelMode("navigate", true);
                c.groupPanel.openSection(key);
            }, section);
            const root = page.locator(`[data-molsysviewer-group-panel-section="${section}"]`);
            const button = root.getByRole("button", { name, exact: true });
            await button.click();
            const control = button.locator("..");
            const status = control.getByRole("status");
            await status.filter({ hasText: /^(?!Preparing).+/ }).waitFor();
            assert.equal(await status.textContent(), "Select and copy the Python code.", section);
            const code = await control.getByLabel(label, { exact: true }).inputValue();
            assert.ok(code.includes("view.export_state()") && code.includes("runtime_sha256"));
            assert.ok(!code.includes("reference': '/") && !code.includes("source_id"));
            console.log(`[Studio replay] ${section} received ${code.length} characters`);
            return code;
        };
        const comparison = await copy("viewport", "Copy Python for comparison", "Python comparison");
        assert.match(comparison, /'atom_pairs': \[\[4, 0\], \[0, 3\]\]/);
        assert.match(comparison, /'reference_camera':/);
        assert.equal(await page.getByRole("button", { name: "Copy Python for camera" }).count(), 0);
        const figure = await copy("export", "Copy Python", "Python figure recipe");
        assert.ok(figure.includes("FigureSpec(") && figure.includes("'reference_camera':"));
        const filter = await copy("interactions", "Copy Python for filter live-hbonds", "Python interaction filter live-hbonds");
        assert.match(filter, /'structure_indices': \[2, 0\]/);
        const movie = await copy("movie", "Copy Python for saved Movie plan", "Python Movie timeline");
        assert.ok(movie.includes("view.movie.from_dict(movie)") && movie.includes("'sweep'"));
        assert.deepEqual(await page.evaluate(() => (window as any).__popupFixtureErrors), []);
        assert.deepEqual(errors, []);
    } finally {
        await release?.();
        await bridge.close();
    }
}
