import assert from "node:assert";
import process from "node:process";
import type { Page } from "playwright";
import { captureCanvasPopupControllers, mountCanvasPopupFixture } from "./canvas-popup-fixture";
import { PythonFixtureBridge } from "./python-fixture-bridge";
import { chromium } from "./e2e-browser";
import { fileURLToPath } from "node:url";
import { dirname, resolve } from "node:path";

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

async function drag(page: Page, start: number, end: number, cancel?: "escape" | "outside") {
    const rows = page.locator('[data-molsysviewer-group-item]');
    await rows.nth(end).scrollIntoViewIfNeeded();
    await rows.nth(start).scrollIntoViewIfNeeded();
    const center = async (index: number) => {
        return rows.nth(index).evaluate(el => {
            const rect = el.getBoundingClientRect();
            const x = rect.x + rect.width / 2, y = rect.y + rect.height / 2;
            const hit = document.elementFromPoint(x, y);
            if (!el.contains(hit)) throw new Error(JSON.stringify({ row: el.textContent, x, y,
                covering: hit?.outerHTML.slice(0, 120), bounds: el.closest("[data-molsysviewer-group-strip-row]")?.getBoundingClientRect() }));
            return { x, y };
        });
    };
    const from = await center(start), to = await center(end);
    await page.mouse.move(from.x, from.y);
    await page.mouse.down();
    try {
        await page.mouse.move(to.x, to.y, { steps: 6 });
        assert.equal(await page.locator("[data-molsysviewer-group-drag]").count(), 1, "the pressed row must keep the pointer");
        assert.equal(await rows.evaluateAll(nodes => nodes.filter(node => (node as HTMLElement).style.outline).length),
            Math.abs(end - start) + 1);
        if (cancel === "escape") await page.keyboard.press("Escape");
        if (cancel === "outside") await page.mouse.move(1, 1);
    } finally { await page.mouse.up(); }
    assert.equal(await page.locator("[data-molsysviewer-group-drag]").count(), 0);
}

async function checkLiveStrip(page: Page) {
    const bridge = new PythonFixtureBridge(resolve(__dirname, "canvas-popup-bridge.py"), resolve(__dirname, "../../../.."));
    let release: (() => Promise<void>) | undefined;
    const action = (name: string) => page.evaluate(mirror_fixture =>
        (window as any).__popupWidgetModel.send({ mirror_fixture }), name);
    try {
        release = await mountCanvasPopupFixture(page, bridge);
        await captureCanvasPopupControllers(page);
        await page.evaluate(() => {
            const c = (window as any).__mirrorController;
            c.setPanelMode("navigate", true);
            c.groupPanel.openSection("system");
        });
        const { groups }: { groups: number[] } = await action("strip-marks");
        const order = [...new Set(groups)];
        const atoms = (start: number, end: number) => groups.flatMap((id, index) =>
            order.slice(start, end + 1).includes(id) ? [index] : []);
        const checkMarks = async (owner: Page) => {
            const rows = owner.locator("[data-molsysviewer-group-item]");
            await rows.first().locator("[data-molsysviewer-group-measurements]").waitFor();
            assert.equal(await rows.count(), order.length);
            assert.deepEqual(await rows.locator("[data-molsysviewer-group-regions]").allTextContents(), ["2R"]);
            assert.deepEqual(await rows.locator("[data-molsysviewer-group-measurements]").allTextContents(), ["M", "M"]);
            assert.match(await rows.first().getAttribute("title") ?? "", /overlap, partial\nMeasurements: span/);
            assert.ok(await rows.last().locator("[data-molsysviewer-group-measurements]").isVisible());
        };
        await checkMarks(page);
        await drag(page, 1, 3);
        assert.deepEqual((await action("strip-selection")).atoms, atoms(1, 3));
        const opened = page.waitForEvent("popup");
        await page.getByTitle("Popout panel to external window", { exact: true }).click();
        const popup = await opened;
        try {
            await popup.locator('[data-molsysviewer-group-panel-tab="system"]').click();
            await checkMarks(popup);
            await drag(popup, 2, 0);
            await page.waitForFunction(async expected => {
                const response = await (window as any).__popupWidgetModel.send({ mirror_fixture: "strip-selection" });
                return JSON.stringify(response.atoms) === JSON.stringify(expected);
            }, atoms(0, 2), { timeout: 10000, polling: 100 });
            await action("strip-hide");
            for (const owner of [page, popup]) {
                await owner.waitForFunction(() => document.querySelectorAll("[data-molsysviewer-group-item]").length > 0 &&
                    !document.querySelector("[data-molsysviewer-group-regions],[data-molsysviewer-group-measurements]"));
            }
            assert.deepEqual((await action("strip-selection")).atoms, atoms(0, 2));
            assert.deepEqual(await page.evaluate(() => (window as any).__popupFixtureErrors), []);
            console.log("[E2E] Pentalanine ranges reached Python from the widget and detached Studio, with matching marks");
        } finally { await popup.close(); }
    } finally {
        await page.evaluate(() => (window as any).__popupWidgetDispose?.());
        await release?.();
        await bridge.close();
    }
}

async function run() {
    const envBin = process.env.PW_CHROMIUM_BIN || "/usr/bin/google-chrome";
    const baseOpts = { headless: true };
    const launchOptions = { ...baseOpts, executablePath: envBin };

    const browser = await chromium.launch(launchOptions as any);
    
    const page = await browser.newPage();
    const errors: string[] = [];
    page.on("pageerror", err => errors.push(String(err)));
    page.on("console", msg => console.log(`[Browser] ${msg.text()}`));
    
    const harnessPath = resolve(__dirname, "harness.bundle.js");
    const html = `<!doctype html><html><body><div id="root" style="width: 800px; height: 600px;"></div></body></html>`;

    await page.goto("about:blank");
    await page.setContent(html);
    await page.addScriptTag({ path: harnessPath });
    await page.waitForFunction(() => typeof (window as any).Harness !== "undefined");

    try {
        console.log("[E2E] Scenario: Range Selection with Shift + Alt");
        
        await page.evaluate(async () => {
            const controller = await (window as any).Harness.createController("root");
            (window as any).__controller = controller;
            
            // Mock a MolSysPayload with 10 atoms in one chain
            const atom_ids = Array.from({length: 10}, (_, i) => i + 1);
            const payload = {
                atoms: {
                    atom_id: atom_ids,
                    atom_name: atom_ids.map(i => `A${i}`),
                    element_symbol: atom_ids.map(_ => "C"),
                    residue_id: atom_ids,
                    residue_name: atom_ids.map(_ => "GLY"),
                    chain_id: atom_ids.map(_ => "A"),
                    entity_id: atom_ids.map(_ => "1"),
                    molecule_id: atom_ids.map(_ => 0),
                    molecule_name: atom_ids.map(_ => "Prot"),
                    component_id: atom_ids.map(_ => 0),
                    component_name: atom_ids.map(_ => "Comp")
                },
                structures: [{
                    coordinates: atom_ids.map((_, i) => [i, i, i]),
                    time: 0
                }]
            };

            await controller.handleMessage({
                op: "load_molsys_payload",
                payload: payload,
                label: "test-range",
            });
        });

        // 1. Open GroupPanel
        const toggle = page.locator('[data-molsysviewer-group-panel-toggle="true"]');
        await toggle.click();
        
        const items = page.locator('[data-molsysviewer-group-item="true"]');
        await items.first().waitFor({ state: "visible", timeout: 10000 });

        // 2. Click on Residue 2 (index 1) to set anchor
        console.log("[E2E] Setting anchor on Residue 2...");
        await items.nth(1).click();

        // 3. Shift + Alt + Click on Residue 5 (index 4)
        console.log("[E2E] Performing Range Selection (Residue 2 to 5)...");
        // Clear messages to capture the specific event
        await page.evaluate(() => { (window as any).__messages = []; });
        await items.nth(4).click({ modifiers: ["Alt", "Shift"] });

        // 4. Verify selection contains residues 2, 3, 4, 5 (atom indices 1, 2, 3, 4)
        console.log("[E2E] Verifying range selection...");
        await page.waitForFunction(() => {
            const msgs = (window as any).__messages || [];
            return msgs.some((m: any) => m.event === "interaction_active_selection_changed" && m.atom_indices.length > 1);
        }, { timeout: 5000 });

        const selection = await page.evaluate(() => {
            const msgs = (window as any).__messages || [];
            return msgs.reverse().find((m: any) => m.event === "interaction_active_selection_changed");
        });

        // Atoms are 0-indexed in JS. Range [1, 4] means atoms at index 1, 2, 3, 4
        const expected = [1, 2, 3, 4];
        for (const idx of expected) {
            assert.ok(selection.atom_indices.includes(idx), `Should include atom index ${idx}`);
        }
        assert.strictEqual(selection.atom_indices.length, 4, "Should have exactly 4 atoms selected");

        const events = () => page.evaluate(() => (window as any).__messages
            .filter((event: any) => event.event === "interaction_active_selection_changed")
            .map((event: any) => event.atom_indices));
        await page.evaluate(() => { (window as any).__messages = []; });
        await drag(page, 4, 2, "escape");
        assert.deepStrictEqual(await events(), [], "Escape must cancel without changing history");
        await drag(page, 1, 3, "outside");
        assert.deepStrictEqual(await events(), [], "release outside the strip must cancel the preview");
        await drag(page, 4, 2);
        assert.deepStrictEqual(await events(), [[2, 3, 4]], "a drag emits one replacement");
        await page.keyboard.down("Shift");
        try { await drag(page, 3, 5); } finally { await page.keyboard.up("Shift"); }
        assert.deepStrictEqual(await events(), [[2, 3, 4], [2, 3, 4, 5]]);
        await items.nth(4).click({ modifiers: ["Shift"] });
        assert.deepStrictEqual((await events()).at(-1), [2, 3, 5]);
        const marks = await items.evaluateAll(buttons => buttons.map((button, index) => ({
            index, pressed: button.getAttribute("aria-pressed"), marked: button.hasAttribute("data-group-item-selected"),
        })));
        for (const { index, pressed, marked } of marks) {
            assert.equal(marked, [2, 3, 5].includes(index));
            assert.equal(pressed, String(marked));
        }
        await checkLiveStrip(page);
        assert.deepStrictEqual(errors, []);
        console.log("[E2E] Range selection interaction test passed");
    } finally {
        await browser.close();
    }
}

run().catch(err => {
    console.error(err);
    process.exit(1);
});
