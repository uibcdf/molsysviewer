import assert from "node:assert";
import { execFile } from "node:child_process";
import process from "node:process";
import { chromium } from "./e2e-browser";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import type { Page } from "playwright";

const __dirname = dirname(fileURLToPath(import.meta.url));
const bridge = resolve(__dirname, "shapes-subpanel-bridge.py");
const PDB_TEXT = `
ATOM      1  N   MET A   1       0.000   0.000   0.000  1.00 20.00           N
ATOM      2  CA  MET A   1       1.500   0.000   0.000  1.00 20.00           C
END
`;

function runBridge(input?: unknown): Promise<any> {
    return new Promise((resolveBridge, rejectBridge) => {
        const child = execFile(
            process.env.PYTHON || "python",
            [bridge],
            { encoding: "utf8", cwd: resolve(__dirname, "../../../.."), maxBuffer: 8 * 1024 * 1024 },
            (error, stdout, stderr) => {
                if (error) return rejectBridge(new Error(stderr || stdout || String(error)));
                resolveBridge(JSON.parse(stdout));
            },
        );
        child.stdin?.end(input === undefined ? "" : JSON.stringify(input));
    });
}

async function applyMessages(page: Page, messages: unknown[]) {
    await page.evaluate(async payload => {
        const controller = (window as any).__controller;
        for (const message of payload) await controller.handleMessage(message);
    }, messages);
}

async function renderedShape(page: Page, tag: string) {
    return page.evaluate(shapeTag => {
        const controller = (window as any).__controller;
        return (window as any).Harness.inspectTaggedRefs(controller, "shape", shapeTag).map((item: any) => {
            const cell = controller.plugin.state.data.cells.get(item.ref);
            const repr = cell?.obj?.data?.repr;
            const shape = repr?.getAllLoci().find((loci: any) => loci.shape)?.shape;
            return { ...item, color: cell?.transform?.params?.color, shapeColor: shape?.getColor(0), alpha: repr?.state?.alphaFactor,
                geometry: shape?.geometry.kind, size: shape?.getSize(0), spacing: shape?.geometry.meta?.resolution };
        });
    }, tag);
}

async function run() {
    console.log("[E2E shapes-subpanel] preparing Python fixture");
    const initial = await runBridge();
    const browser = await chromium.launch({
        headless: true,
        executablePath: process.env.PW_CHROMIUM_BIN || "/usr/bin/google-chrome",
        chromiumSandbox: false,
        args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--no-sandbox"],
    } as any);
    const page = await browser.newPage({ viewport: { width: 1100, height: 800 } });
    try {
        await page.setContent('<div id="root" style="width:1000px;height:760px"></div>');
        await page.addScriptTag({ path: resolve(__dirname, "harness.bundle.js") });
        await page.evaluate(async pdb => {
            const controller = await (window as any).Harness.createController("root");
            (window as any).__controller = controller;
            await controller.handleMessage({ op: "load_structure_from_string", data: pdb, format: "pdb", label: "shapes-panel" });
        }, PDB_TEXT);
        await applyMessages(page, initial.initial_messages);

        await page.locator('[data-molsysviewer-group-panel-toggle="true"]').click();
        await page.locator('[data-molsysviewer-group-panel-tab="shapes"]').click();
        await page.locator('[data-molsysviewer-shape-more="alpha-set"]').click();
        assert.strictEqual(await page.locator('[data-molsysviewer-shape-color="alpha-set"]').inputValue(), "#00ff00");
        assert.strictEqual(await page.locator('[data-molsysviewer-shape-alpha="alpha-set"]').inputValue(), "0.3");

        await page.locator('[data-molsysviewer-shape-more="pocket-multi"]').click();
        const inner = page.locator('[data-molsysviewer-shape-iso-color="pocket-multi:1"]');
        const outer = page.locator('[data-molsysviewer-shape-iso-alpha="pocket-multi:0"]');
        assert.equal(await inner.inputValue(), "#f6bd60");
        assert.equal(await outer.inputValue(), "0.3");
        await inner.fill("#8844ff");
        await outer.fill("0.27");
        await outer.blur();
        const edits = await page.evaluate(() => (window as any).__messages.filter((event: any) =>
            event.tag === "pocket-multi" && ["set_shape_color", "set_shape_alpha"].includes(event.action)));
        assert.deepEqual(edits.map((event: any) => [event.action, event.iso_index, event.iso_level]),
            [["set_shape_color", 1, 0.4], ["set_shape_alpha", 0, 0.1]]);
        const levels = await runBridge(edits);
        for (const batch of levels.message_batches) await applyMessages(page, batch);
        const layers = (await renderedShape(page, "pocket-multi")).filter((item: any) => item.exists);
        assert.deepEqual(layers.map((item: any) => [item.shapeColor, item.alpha]), [[0x18a999, 0.27], [0x8844ff, 0.3]]);
        assert.equal(await inner.inputValue(), "#8844ff");
        assert.equal(await outer.inputValue(), "0.27");

        const mode = page.locator('[data-molsysviewer-pocket-mode="pocket-multi"]');
        const width = page.locator('[data-molsysviewer-pocket-wireframe-size="pocket-multi"]');
        const grid = page.locator('[data-molsysviewer-pocket-grid-spacing="pocket-multi"]');
        assert.equal(await mode.inputValue(), "Solid");
        assert.equal(await width.count(), 0);
        await grid.fill("0.01");
        await grid.blur();
        assert.equal(await grid.inputValue(), "1");
        await grid.fill("0.75");
        await grid.blur();
        await mode.selectOption("Wireframe");
        const settings = () => page.evaluate(() => (window as any).__messages.filter((e: any) =>
            e.action === "set_shape_pocket_display"));
        const first = await settings();
        assert.deepEqual(first.map((e: any) => [e.field, e.value]), [
            ["grid_spacing", { magnitude: 0.75, unit: "angstrom" }], ["wireframe", true],
        ]);
        const rewired = await runBridge([...edits, ...first]);
        for (const batch of rewired.message_batches.slice(edits.length)) await applyMessages(page, batch);
        assert.equal(await width.inputValue(), "1");
        await width.fill("1.5");
        await width.blur();
        await page.locator('[data-molsysviewer-shape-more="lining"]').click();
        assert.equal(await page.locator('[data-molsysviewer-pocket-mode="lining"]').count(), 0);
        assert.equal(await page.locator('[data-molsysviewer-pocket-smoothing="lining"]').inputValue(), "1.4");
        const wallGrid = page.locator('[data-molsysviewer-pocket-grid-spacing="lining"]');
        await wallGrid.fill("0.5");
        await wallGrid.blur();
        const all = await settings();
        assert.deepEqual(all.slice(2).map((e: any) => [e.tag, e.field]), [
            ["pocket-multi", "wireframe_size"], ["lining", "grid_spacing"],
        ]);
        const updated = await runBridge([...edits, ...all]);
        for (const batch of updated.message_batches.slice(edits.length + first.length)) await applyMessages(page, batch);
        const lines = (await renderedShape(page, "pocket-multi")).filter((v: any) => v.exists);
        assert.deepEqual(lines.map((v: any) => [v.geometry, v.size, v.shapeColor, v.alpha]),
            [["lines", 1.5, 0x18a999, 0.27], ["lines", 1.5, 0x8844ff, 0.3]]);
        assert.equal((await renderedShape(page, "lining")).find((v: any) => v.exists)?.spacing, 0.5);
        assert.equal(await wallGrid.inputValue(), "0.5");
        await page.locator('[data-molsysviewer-shape-more="site"]').click();
        await page.evaluate(() => { (window as any).__messages.length = 0; });
        const color = page.locator('[data-molsysviewer-shape-color="site"]');
        await color.fill("#336699");
        await page.locator('[data-molsysviewer-shape-visibility="site"]').click();
        await page.locator('[data-molsysviewer-shape-delete="site"]').click();
        await page.locator('[data-molsysviewer-group-panel-tab="whole"]').click();
        await page.getByTitle("Undo last action", { exact: true }).click();

        const events = await page.evaluate(() => ((window as any).__messages || []).filter((message: any) =>
            message.event === "scene_history_coalescing_begin"
            || message.event === "scene_history_coalescing_end"
            || message.event === "scene_history_undo"
            || (message.event === "interaction_context_action"
                && ["set_shape_color", "toggle_shape_visibility", "delete_shape"].includes(message.action))
        ));
        assert.deepStrictEqual(events.map((event: any) => event.action || event.event), [
            "scene_history_coalescing_begin", "set_shape_color", "scene_history_coalescing_end",
            "toggle_shape_visibility", "delete_shape", "scene_history_undo",
        ]);

        const lifecycle = await runBridge(events);
        assert.strictEqual(lifecycle.states[1].color, "#336699", "Python did not receive the colour");
        assert.strictEqual(lifecycle.states[3].visible, false, "Python visibility stayed true");
        assert.strictEqual(lifecycle.states[4].exists, false, "Python did not delete the shape");
        assert.strictEqual(lifecycle.states[4].original_resolves, false, "a deleted shape still resolves");
        assert.strictEqual(lifecycle.states[5].exists, true, "undo did not restore the shape");
        assert.strictEqual(lifecycle.states[5].original_resolves, true, "undo lost the original logical reference");
        assert.strictEqual(lifecycle.states[5].restored_handle, true, "undo did not renew the runtime handle");
        assert.strictEqual(lifecycle.states[5].witness_restored, true, "undo lost the untouched witness reference");

        await applyMessages(page, lifecycle.message_batches[1]);
        const recolored = await renderedShape(page, "site");
        assert.ok(recolored.some((item: any) => item.exists && item.color === 0x336699), "Mol* kept the old sphere colour");

        await applyMessages(page, lifecycle.message_batches[3]);
        const hidden = await renderedShape(page, "site");
        assert.ok(hidden.length > 0 && hidden.every((item: any) => !item.exists || item.hidden), "Mol* shape stayed renderable");

        await applyMessages(page, lifecycle.message_batches[4]);
        assert.ok((await renderedShape(page, "site")).every((item: any) => !item.exists), "delete left a Mol* node");
        await applyMessages(page, lifecycle.message_batches[5]);
        assert.ok((await renderedShape(page, "site")).some((item: any) => item.exists), "undo did not restore the Mol* node");

        for (const [tag, surfaceCount] of [["pocket", 1], ["pocket-multi", 2], ["alpha-set", 1]] as const) {
            const changes = await runBridge([
                { event: "interaction_context_action", action: "set_shape_color", tag, color: "#aaccee" },
                { event: "interaction_context_action", action: "set_shape_alpha", tag, alpha: 0.75 },
            ]);
            for (const batch of changes.message_batches) await applyMessages(page, batch);
            const rendered = (await renderedShape(page, tag)).filter((item: any) => item.exists);
            const styled = rendered.filter((item: any) => item.shapeColor === 0xaaccee && item.alpha === 0.75);
            assert.strictEqual(styled.length, surfaceCount, `${tag} did not apply color and opacity in Mol*`);
            assert.strictEqual(rendered.length, surfaceCount + (tag === "alpha-set" ? 1 : 0));
            if (tag === "alpha-set") {
                assert.ok(rendered.some((item: any) => item.shapeColor === 0x556677 && item.alpha === 0.6),
                    "supporting sphere edits changed the contact atoms");
            }
        }
        await page.locator('[data-molsysviewer-group-panel-tab="shapes"]').click();
        await page.locator('[data-molsysviewer-shape-more="pocket-multi"]').click();
        const cut = page.locator('[data-molsysviewer-pocket-section="pocket-multi"]');
        await cut.click();
        const { events: cuts, direction } = await page.evaluate(() => {
            const w = window as any;
            const { target, position } = w.__controller.getCameraSnapshot();
            const delta = position.map((v: number, i: number) => v - target[i]);
            return {
                events: w.__messages.filter((e: any) => e.action === "create_section_from_pocket"),
                direction: delta.map((v: number) => v / Math.hypot(...delta)),
            };
        });
        assert.equal(cuts.length, 1);
        const opened = await runBridge([...cuts, { event: "scene_history_undo" }]);
        const section = opened.message_batches[0].find((m: any) => m.op === "set_sections").sections[0];
        section.normal.forEach((v: number, i: number) => assert.ok(Math.abs(v - direction[i]) < 1e-6));
        await applyMessages(page, opened.message_batches[0]);
        const planes = () => page.evaluate(() =>
            (window as any).__controller.plugin.managers.structure.component.state.options.clipObjects.objects);
        assert.deepEqual((await planes()).map((p: any) => [p.type, p.position, p.invert]), [["plane", [0, 0, 0], false]]);
        const handles = page.locator('[title^="Section: "][title*="drag to"]');
        assert.equal(await handles.count(), 2);
        await applyMessages(page, opened.message_batches[1]);
        assert.deepEqual(await planes(), []);
        assert.equal(await handles.count(), 0);
        console.log("[E2E shapes-subpanel] passed");
    } finally {
        await browser.close();
    }
}

run().catch(error => {
    console.error(error);
    process.exit(1);
});
