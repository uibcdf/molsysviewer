import assert from "node:assert";
import process from "node:process";
import { chromium } from "./e2e-browser";
import { fileURLToPath } from "node:url";
import { dirname, resolve } from "node:path";
import type { Page } from "playwright";
import { PythonFixtureBridge } from "./python-fixture-bridge";

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

async function checkHierarchyPicking(page: Page) {
    const bridge = new PythonFixtureBridge(resolve(__dirname, "studio-usability-bridge.py"), resolve(__dirname, "../../../.."));
    const request = (events: unknown[]) => bridge.request(events, "hierarchy-picking");
    const apply = (messages: unknown[]) => page.evaluate(async messages => {
        for (const message of messages) await (window as any).__controller.handleMessage(message, { throwOnError: true });
    }, messages);
    const markedAtoms = () => page.evaluate(() => {
        const w = window as any, c = w.__controller, ordered = w.Harness.OrderedSet;
        const loci = c.plugin.managers.structure.selection.getLoci(c.getStructureData());
        const atoms: number[] = [];
        for (const { unit, indices } of loci.elements ?? []) {
            for (let i = 0; i < ordered.size(indices); i++) {
                const atom = unit.elements[ordered.getAt(indices, i)];
                atoms.push(unit.model.atomicHierarchy.atomSourceIndex.value(atom));
            }
        }
        return atoms.sort((a, b) => a - b);
    });
    try {
        const lysozyme = await bridge.request([], "hierarchy-labels");
        await apply([{ op: "clear_all" }, ...lysozyme.messages]);
        await page.evaluate(() => {
            const c = (window as any).__controller;
            c.setPanelMode("navigate", true);
            c.groupPanel.openSection("system");
        });
        const title = (axis: number) => page.locator(`[data-molsysviewer-group-strip-title="${axis}"]`);
        const benzene = await page.evaluate(() => (window as any).__controller.getHierarchyItems()
            .find((item: any) => item.group_name === "BNZ 400"));
        assert.equal(benzene.chain_id, "E");
        assert.deepStrictEqual(benzene.chain_indices, [4]);
        assert.equal(await title(4).textContent(), "Chain E · index 4");
        assert.equal(await page.getByRole("group", { name: "Chain E · index 4", exact: true }).count(), 1);
        const fixture = await request([]);
        await apply([{ op: "clear_all" }, ...fixture.messages]);
        for (const [index, id] of ["A", "B", "C", "D"].entries()) {
            assert.equal(await title(index).textContent(), `Chain ${id} · index ${index}`);
        }
        await page.evaluate(() => (window as any).__controller.setPanelMode("navigate", false));
        const context = page.locator('[data-molsysviewer-context-menu="true"]');
        const axes: Record<string, number[]> = { chain: fixture.chain_index, entity: fixture.entity_index };
        let previous = "group";
        for (const level of ["chain", "entity"]) {
            await page.locator("#root canvas").first().click({ button: "right", position: { x: 40, y: 40 } });
            await context.locator(`[data-molsysviewer-context-submenu="Picking level (${previous})"]`).press("ArrowRight");
            const options = context.getByRole("menuitemradio");
            assert.deepStrictEqual(await options.allTextContents(), ["Group", "Atom", "Chain", "Entity"]);
            assert.deepStrictEqual(await context.getByRole("menuitemradio", { checked: true }).allTextContents(),
                [previous === "group" ? "Group" : "Chain"]);
            await page.keyboard.press("End");
            if (level === "chain") await page.keyboard.press("ArrowUp");
            await page.keyboard.press("Enter");
            const action = await page.evaluate(() => (window as any).__messages
                .filter((m: any) => m.action === "set_picking_level").at(-1));
            assert.equal(action?.level, level);
            await apply((await request([action])).messages);
            // Ask the rendered canvas for a protein atom. Its owner is read
            // independently from the original MolSysMT columns.
            const hit = await page.waitForFunction(entities => {
                const w = window as any, c = w.__controller;
                for (const unit of c.getStructureData().units) {
                    const xyz = unit.conformation.position(unit.elements[0], [0, 0, 0]);
                    const { point, target } = w.Harness.pickScenePosition(c, xyz);
                    if (entities[target.atom_index] === 0 && document.elementFromPoint(point.x, point.y)?.tagName === "CANVAS") {
                        return { point, atom: target.atom_index, start: w.__messages.length };
                    }
                }
                return false;
            }, axes.entity, { timeout: 10000 });
            const pick = await hit.jsonValue();
            await hit.dispose();
            assert.ok(pick);
            await page.mouse.click(pick.point.x, pick.point.y);
            const selection = await page.evaluate(start => (window as any).__messages.slice(start)
                .find((m: any) => m.event === "interaction_active_selection_changed"), pick.start);
            const axis = axes[level];
            const expected = axis.flatMap((owner, i) => owner === axis[pick.atom] ? [i] : []);
            assert.equal(selection?.element_level, level);
            assert.equal(selection.items.length, 1);
            assert.deepStrictEqual(selection.atom_indices, expected);
            assert.deepStrictEqual(await markedAtoms(), expected);
            assert.deepStrictEqual(selection.entity_indices, [0]);
            assert.deepStrictEqual(selection.chain_indices, level === "chain" ? [axes.chain[pick.atom]] : [0, 1]);
            const restored = await request([action, selection]);
            assert.equal(restored.level, level);
            assert.deepStrictEqual(restored.selection.items, selection.items);
            assert.deepStrictEqual(restored.selection.atom_indices, expected);
            await apply(restored.messages);
            await apply([{ op: "set_active_selection", atom_indices: [0, 1] }]);
            assert.deepStrictEqual(await markedAtoms(), [0, 1], "Mol* must mark exactly the atoms requested by Python");
            console.log(`[E2E] TcTIM ${level} pick and MSV recovery: ${expected.length} atoms`);
            previous = level;
        }
    } finally { await bridge.close(); }
}

// PDB with two molecules in chain A (MET 1-4 and ALA 5-6)
// We'll simulate the MolSysMT hierarchy in the test if needed, 
// but since we're using load_structure_from_string, the Python backend 
// (which we don't have here) would normally provide the indices.
// To test this E2E, we need to mock the payload correctly.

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
        console.log("[E2E] Scenario: Hierarchical GroupPanel Selection");
        
        await page.evaluate(async () => {
            const controller = await (window as any).Harness.createController("root");
            (window as any).__controller = controller;
            
            // Mock a MolSysPayload with 2 molecules and 2 components
            const payload = {
                atoms: {
                    atom_id: [1, 2, 3, 4],
                    atom_name: ["N", "CA", "C", "O"],
                    element_symbol: ["N", "C", "C", "O"],
                    residue_id: [1, 1, 2, 2],
                    residue_name: ["MET", "MET", "ALA", "ALA"],
                    chain_id: ["A", "A", "A", "A"],
                    entity_id: ["1", "1", "1", "1"],
                    molecule_id: [0, 0, 1, 1],
                    molecule_name: ["ProtA", "ProtA", "LigB", "LigB"],
                    component_id: [0, 0, 1, 1],
                    component_name: ["Comp1", "Comp1", "Comp2", "Comp2"]
                },
                structures: [{
                    coordinates: [[0,0,0], [1,1,1], [2,2,2], [3,3,3]],
                    time: 0
                }]
            };

            await controller.handleMessage({
                op: "load_molsys_payload",
                payload: payload,
                label: "test-hierarchy",
            });
        });

        // 1. Open GroupPanel
        const toggle = page.locator('[data-molsysviewer-group-panel-toggle="true"]');
        await toggle.click();
        
        console.log("[E2E] Waiting for hierarchy boxes...");
        const molBoxes = page.locator('div[title^="Molecule:"]');
        await assert.doesNotReject(molBoxes.first().waitFor({ state: "visible", timeout: 10000 }));
        const countMols = await molBoxes.count();
        assert.strictEqual(countMols, 2, `Should have 2 molecule boxes, found ${countMols}`);

        // 2. Click Molecule 2 Handle (the second one, which has molId = 1)
        console.log("[E2E] Clicking Molecule handle...");
        const molHandle = page.locator('[data-molsysviewer-group-strip-molecule-handle="1"]');
        await molHandle.click();

        // 3. Verify selection contains atoms from Molecule 2 (indices 2, 3)
        console.log("[E2E] Verifying selection...");
        await page.waitForFunction(() => {
            const msgs = (window as any).__messages || [];
            return msgs.some((m: any) => m.event === "interaction_active_selection_changed" && m.atom_indices.length > 0);
        }, { timeout: 5000 });

        const selection = await page.evaluate(() => {
            const msgs = (window as any).__messages || [];
            return msgs.reverse().find((m: any) => m.event === "interaction_active_selection_changed");
        });

        assert.ok(selection.atom_indices.includes(2));
        assert.ok(selection.atom_indices.includes(3));
        assert.strictEqual(selection.atom_indices.length, 2);

        await page.evaluate(() => (window as any).__controller.setPanelMode("navigate", false));
        await checkHierarchyPicking(page);
        assert.deepStrictEqual(errors, []);
        console.log("[E2E] Hierarchy interaction test passed");
    } finally {
        await browser.close();
    }
}

run().catch(err => {
    console.error(err);
    process.exit(1);
});
