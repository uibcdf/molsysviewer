import assert from "node:assert";
import process from "node:process";
import { chromium } from "./e2e-browser";
import { checkDockResize } from "./dock-resize";
import { fileURLToPath } from "node:url";
import { dirname, resolve } from "node:path";

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

const PDB_TEXT = `
ATOM      1  N   MET A   1      11.104  13.207   8.551  1.00 20.00           N
ATOM      2  CA  MET A   1      12.560  13.329   8.276  1.00 20.00           C
ATOM      3  C   MET A   1      13.189  11.956   8.001  1.00 20.00           C
ATOM      4  O   MET A   1      12.589  10.935   8.353  1.00 20.00           O
ATOM      5  N   ALA B   2      14.000  14.000  14.000  1.00 20.00           N
ATOM      6  CA  ALA B   2      15.000  15.000  15.000  1.00 20.00           C
END
`;

async function run() {
    const envBin = process.env.PW_CHROMIUM_BIN || "/usr/bin/google-chrome";
    const baseOpts = { headless: true };
    const launchOptions = { ...baseOpts, executablePath: envBin };

    const browser = await chromium.launch(launchOptions as any);
    
    const page = await browser.newPage({ deviceScaleFactor: 1.25 });
    const errors: string[] = [];
    page.on("pageerror", err => errors.push(String(err)));
    
    const harnessPath = resolve(__dirname, "harness.bundle.js");
    const html = `<!doctype html><html><body><div id="root" style="width: 1003px; height: 600px;"></div></body></html>`;

    await page.goto("about:blank");
    await page.setContent(html);
    
    console.log("[E2E] Injecting harness...");
    await page.addScriptTag({ path: harnessPath });
    
    console.log("[E2E] Waiting for Harness to be ready...");
    await page.waitForFunction(() => typeof (window as any).Harness !== "undefined", { timeout: 30000 });

    console.log("[E2E] Scenario: Loading structure...");
    
    await page.evaluate(async pdb => {
        console.log("[Browser] Creating controller...");
        const controller = await (window as any).Harness.createController("root");
        (window as any).__controller = controller;
        console.log("[Browser] Loading structure...");
        await controller.handleMessage({
            op: "load_structure_from_string",
            data: pdb,
            format: "pdb",
            label: "test-group-panel",
        });
        
        // Wait for Mol* to process the structure
        let attempts = 0;
        while (attempts < 50) {
            const structure = (controller as any).plugin.managers.structure.hierarchy.current.structures[0]?.cell.obj?.data;
            if (structure && structure.elementCount > 0) {
                console.log(`[Browser] Structure ready with ${structure.elementCount} atoms and ${structure.units.length} units.`);
                break;
            }
            await new Promise(resolve => setTimeout(resolve, 100));
            attempts++;
        }
    }, PDB_TEXT);

    console.log("[E2E] Waiting for GroupPanel to be visible...");
    const panel = page.locator('[data-molsysviewer-group-panel="true"]');
    await panel.waitFor({ state: "visible", timeout: 30000 });
    assert.equal(await panel.locator("[data-molsysviewer-group-strip]").count(), 0,
        "A collapsed Studio should have no mounted chain strips after load");

    // Observe the real Mol* link requests during expansion, without forcing
    // a draw, making a selection or relying on driver-specific timings.
    const preparation = await page.evaluate(async () => {
        const controller = (window as any).__controller;
        const canvas = controller.plugin.canvas3d;
        const { resources, extensions } = canvas.webgl;
        const link = resources.linkPrograms;
        const program = resources.program;
        const pass = controller.plugin.canvas3dContext.passes.draw;
        const enabled = canvas.props.marking.enabled;
        const occlusion = canvas.props.postprocessing.occlusion;
        const settle = async () => {
            const start = performance.now();
            while (controller.canvasInsetAnimFrame !== null) {
                if (performance.now() - start > 5000) throw Error("Dock did not settle");
                await new Promise(requestAnimationFrame);
            }
        };
        const expand = async () => {
            const calls: boolean[] = [];
            const overlay: number[] = [];
            resources.program = (defines: any, code: any, schema: any) => {
                const result = program.call(resources, defines, code, schema);
                if (code.name === "overlay" && defines.dMarkingShading.ref.value === "ssao") {
                    overlay.push(result.id);
                }
                return result;
            };
            resources.linkPrograms = (variants?: string[]) => {
                if (variants?.length === 1 && variants[0] === "marking") {
                    calls.push(controller.canvasInsetAnimFrame === null && controller.groupPanel.isExpanded());
                }
                return link.call(resources, variants);
            };
            try {
                controller.groupPanel.setExpanded(true);
                await settle();
                controller.groupPanel.setExpanded(false);
                await settle();
            } finally {
                resources.linkPrograms = link;
                resources.program = program;
            }
            return { calls, overlay, shading: pass.marking.overlay.values.dMarkingShading.ref.value };
        };
        const initial = await expand();
        const repeat = await expand();
        canvas.setProps({ marking: { enabled: false } });
        const disabled = await expand();
        canvas.setProps({ marking: { enabled } });
        canvas.setProps({ postprocessing: { occlusion: { name: "off", params: {} } } });
        const unshaded = await expand();
        canvas.setProps({ postprocessing: { occlusion } });
        return { initial, repeat, disabled, unshaded, supported: enabled && !!extensions.parallelShaderCompile,
            selected: controller.activeSelection.getCurrentItems().length };
    });
    assert.deepEqual(preparation.initial.calls, preparation.supported ? [true] : []);
    assert.equal(preparation.initial.overlay.length, preparation.supported ? 1 : 0);
    assert.equal(preparation.initial.shading, "off");
    assert.deepEqual(preparation.repeat, preparation.initial);
    assert.deepEqual(preparation.disabled.calls, []);
    assert.deepEqual(preparation.disabled.overlay, []);
    assert.deepEqual(preparation.unshaded.overlay, []);
    assert.equal(preparation.selected, 0);

    // A full native restoration used to retain one depth pyramid per cycle.
    const resources = await page.evaluate(async () => {
        const controller = (window as any).__controller;
        const cv = controller.plugin.canvas3d;
        const { gl, stats } = cv.webgl;
        const draw = () => (window as any).Harness.readCanvasDraw(cv, () => performance.now(), 10000);
        const snapshot = () => [stats.resourceCounts.texture, stats.resourceCounts.framebuffer];
        await draw();
        const counts = [snapshot()];
        for (let cycle = 0; cycle < 2; cycle++) {
            const ext = gl.getExtension("WEBGL_lose_context");
            if (!ext) throw Error("Expected WEBGL_lose_context");
            const waitFor = (type: string) => new Promise<void>((resolve, reject) => {
                const timer = setTimeout(() => reject(Error("Timeout waiting for " + type)), 10000);
                gl.canvas.addEventListener(type, () => { clearTimeout(timer); resolve(); }, { once: true });
            });
            const lost = waitFor("webglcontextlost");
            ext.loseContext();
            await lost;
            if (!controller.webglContextLost) throw Error("Missing context loss");
            const restored = waitFor("webglcontextrestored");
            // The browser must finish dispatching the cancelled loss event
            // before restoration is legal. A promise continuation can run inside it.
            setTimeout(() => ext.restoreContext(), 0);
            await restored;
            if (controller.webglContextLost) throw Error("Missing context recovery");
            await draw();
            counts.push(snapshot());
        }
        return counts;
    });
    assert.deepEqual(resources[1], resources[0]);
    assert.deepEqual(resources[2], resources[0]);
    await checkDockResize(page);

    // An embedded host gives the molecular canvas its full width back on close.
    // Click the actual drawer handles, including a direct switch in both directions.
    const changes = await page.evaluate(() => {
        const controller = (window as any).__controller;
        const messages = (window as any).__messages as any[];
        const studio = controller.groupPanel.toggleButton as HTMLButtonElement;
        const addons = controller.addonsPanel.toggleButton as HTMLButtonElement;
        return [studio, studio, addons, addons, addons, addons, studio, addons, studio, studio, "n", "w", "w"].map(action => {
            const before = messages.length;
            if (typeof action === "string") {
                studio.dispatchEvent(new KeyboardEvent("keydown", { key: action, bubbles: true }));
            } else action.click();
            return {
                active: controller.getActivePanel(),
                events: messages.slice(before).filter(m => m.event === "panel_mode_state")
                    .map(({ panel, expanded }) => ({ panel, expanded })),
            };
        });
    });
    const active = ["navigate", null, "addons", null, "addons", null, "navigate", "addons", "navigate", null,
        "navigate", "addons", null];
    assert.deepEqual(changes.map(change => change.active), active);
    assert.deepEqual(changes.map(change => change.events), active.map(panel => [{ panel, expanded: panel !== null }]));
    
    console.log("[E2E] GroupPanel is visible. Opening...");
    const toggle = page.locator('[data-molsysviewer-group-panel-toggle="true"]');
    await toggle.click();
    
    console.log("[E2E] Waiting for Chain A strip...");
    await page.waitForSelector('[data-molsysviewer-group-strip-title="A"]', { timeout: 30000 });
    await page.waitForSelector('[data-molsysviewer-group-strip-title="B"]');
    
    console.log("[E2E] Clicking on an item in Chain A...");
    // Clear previous messages to avoid race conditions with initial empty selections
    await page.evaluate(() => { (window as any).__messages = []; });
    
    const itemA = page.locator('[data-molsysviewer-group-item="true"]').first();
    const body = page.locator("[data-molsysviewer-group-panel-body]");
    const selectionCount = page.locator('[data-molsysviewer-group-panel-tab="selection"] span');
    const strip = page.locator("[data-molsysviewer-group-strip]").first();
    const dimensions = () => strip.evaluate(node => [node.clientWidth, node.clientHeight]);
    const before = await dimensions();
    assert.ok(before.every(size => size > 0));
    // A changed count used to invalidate layout and paint across all chains.
    // Guard the boundaries without a machine-dependent timing assertion.
    assert.equal(await body.evaluate(node => getComputedStyle(node).flexBasis), "0px");
    assert.equal(await strip.evaluate(node => getComputedStyle(node).contain), "paint");
    assert.equal(await strip.evaluate(node => getComputedStyle(node).transform), "matrix(1, 0, 0, 1, 0, 0)");
    const original = await itemA.elementHandle();
    assert.ok(original);
    await itemA.click();
    
    console.log("[E2E] Waiting for interaction_active_selection_changed event...");
    await page.waitForFunction(() => {
        const msgs = (window as any).__messages || [];
        return msgs.some((m: any) => m.event === "interaction_active_selection_changed" && m.items.length > 0);
    }, { timeout: 5000 });
    
    const selection = await page.evaluate(() => {
        const msgs = (window as any).__messages || [];
        // Get the latest one that has items
        return msgs.reverse().find((m: any) => m.event === "interaction_active_selection_changed" && m.items.length > 0);
    });
    
    assert.ok(selection, "Should have found a selection event with items");
    assert.strictEqual(selection.items.length, 1, "Should have exactly 1 item selected");
    assert.ok(selection.atom_indices.length > 0, "Atom indices should not be empty");
    assert.equal(await selectionCount.textContent(), "4 atoms active · 0 saved");
    assert.deepEqual(await dimensions(), before, "An updated count must leave the chain viewport stable");
    await page.locator("#root").evaluate(node => { node.style.height = "480px"; });
    const compact = await dimensions();
    assert.ok(compact[1] > 0 && compact[1] < before[1], "The chain must fit a shorter host");
    await page.locator("#root").evaluate(node => { node.style.height = "600px"; });
    assert.deepEqual(await dimensions(), before);
    assert.equal(await original.evaluate(node => node.isConnected &&
        node === document.activeElement && node.getAttribute("aria-pressed") === "true"), true,
        "Selecting a residue must preserve its button and keyboard focus");
    
    // 6. Right click on an item and check context menu
    await itemA.click({ button: "right" });
    await page.waitForSelector('[data-molsysviewer-context-menu="true"]');
    assert.equal(await original.evaluate(node => node.isConnected && getComputedStyle(node).boxShadow !== "none"), true,
        "Context highlighting must stay on the selected residue button");
    await original.dispose();
    
    // 7. Verify "Annotation from Selection…" action in context menu and click it
    await page.locator('[data-molsysviewer-context-submenu^="Active selection"]').click();
    const addLabelAction = page.locator('button:has-text("Annotation from Selection…")');
    await addLabelAction.click();
    
    // 8. Fill the label composer
    const labelInput = page.locator('input[placeholder="Annotation text"]');
    await labelInput.fill("My Test Label");
    await page.keyboard.press("Enter");
    
    // 9. SIMULATE PYTHON BACKEND: 
    // Wait for the action message, then send back the add_label command
    console.log("[E2E] Simulating Python response for add_label_from_selection...");
    await page.waitForFunction(() => {
        const msgs = (window as any).__messages || [];
        return msgs.some((m: any) => m.event === "interaction_context_action" && m.action === "add_label_from_selection");
    }, { timeout: 5000 });
    
    const lastAction = await page.evaluate(() => {
        const msgs = (window as any).__messages || [];
        return msgs.reverse().find((m: any) => m.event === "interaction_context_action" && m.action === "add_label_from_selection");
    });
    
    await page.evaluate(async (action) => {
        const controller = (window as any).__controller;
        await controller.handleMessage({
            op: "add_label",
            tag: "e2e-label",
            options: {
                text: action.text,
                atom_indices: action.context.atom_indices,
                tag: "e2e-label"
            }
        });
    }, lastAction);

    // 10. Verify the label was added and the badge appears in the strip
    console.log("[E2E] Waiting for label badge to appear...");
    const badge = page.locator('[data-molsysviewer-group-item="true"]').first().locator('span:has-text("L")');
    await badge.waitFor({ state: "visible", timeout: 10000 });
    assert.equal((await badge.textContent())?.trim(), "L", "One label must create one strip badge");
    assert.equal(await itemA.getAttribute("title"), "My Test Label");
    
    assert.strictEqual(lastAction.text, "My Test Label");

    // Adding a label rebuilds the row. Switching chains must update the
    // current buttons, including the previously selected, labelled group.
    const itemB = page.locator('[data-molsysviewer-group-item][data-chain-name="B"]').first();
    await itemB.click();
    await page.locator('[data-group-item-selected][data-chain-name="B"]').waitFor({ timeout: 5000 });
    assert.equal(await itemB.getAttribute("aria-pressed"), "true");
    assert.equal(await itemA.getAttribute("aria-pressed"), "false");
    assert.equal(await itemA.getAttribute("data-group-item-selected"), null);
    assert.equal(await selectionCount.textContent(), "2 atoms active · 0 saved");
    assert.ok(await badge.isVisible());

    // Exercise descendants of a rebuilt button. The label owns its click,
    // while the button text and keyboard activation address the residue.
    const label = strip.locator("[data-molsysviewer-group-label]").first();
    const latest = () => page.evaluate(() => (window as any).__messages
        .filter((m: any) => m.event === "interaction_active_selection_changed").at(-1));
    await label.click();
    assert.equal((await latest()).items[0].source_kind, "annotation");
    await itemA.locator("span").first().click();
    assert.deepEqual((await latest()).atom_indices, selection.atom_indices);
    assert.equal((await latest()).items[0].source_kind, "element");
    const caption = strip.locator("[data-molsysviewer-group-strip-component-caption]").first();
    await caption.click();
    assert.equal(await caption.getAttribute("aria-expanded"), "false");
    await caption.press("Enter");
    assert.equal(await caption.getAttribute("aria-expanded"), "true");
    await itemB.press("Enter");
    assert.equal(await selectionCount.textContent(), "2 atoms active · 0 saved");
    await itemA.press("Enter");
    assert.deepEqual((await latest()).atom_indices, selection.atom_indices);

    await browser.close();
    
    assert.strictEqual(errors.length, 0, `Console errors: ${errors.join("; ")}`);
    console.log("[E2E] GroupPanel interaction test passed");
}

run().catch(err => {
    console.error(err);
    process.exit(1);
});
