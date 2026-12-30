/** Check an actual OpenCASTp result, a cancelled caller and the live scene. */
import assert from "node:assert/strict";
import {writeFile} from "node:fs/promises";
import {join} from "node:path";
import {observeSelection} from "./_jupyter_selection_clock.mjs";

export async function measureAddon(page, kernel, output) {
    const canvas = page.locator('[data-molsysviewer-canvas-output] canvas').first();
    const failure = page.locator('.jp-OutputArea-output[data-mime-type="application/vnd.jupyter.stderr"]').filter({hasText: "Traceback"});
    await canvas.or(failure).first().waitFor();
    if (await failure.count()) throw Error(await failure.first().innerText());
    const read = code => kernel("print('MSV_CAPTURE_JSON '+json.dumps(" + code + "))");
    const source = await read("source()");
    await page.waitForFunction(id => window.__captureControllers.some(c =>
        c.model.get("runtime_viewer_id") === id && c.getStructureData()?.elementCount === 1441 &&
        c.plugin.canvas3d.didDraw.value > 0), source.id);
    const scene = await page.evaluate(id => {
        const c = window.__captureControllers.find(c => c.model.get("runtime_viewer_id") === id);
        const canvas = c.plugin.canvas3d, gl = canvas.webgl.gl;
        window.addonScene = (tags = {}) => {
            const selected = c.plugin.managers.structure.selection.getStructure(c.getStructureData());
            const atoms = s => s?.units.flatMap(u => Array.from(u.elements, i => u.model.atomicHierarchy.atomSourceIndex.value(i))) ?? [];
            const region = c.state.regionIndex.get(tags.tag);
            const cells = c.plugin.state.data.cells;
            const component = region && cells.get(region.component?.ref ?? region.component)?.obj?.data;
            const refs = c.state.tagIndex.get("shape\u0000" + tags.shape) ?? [];
            const shapes = Array.from(refs, ref => cells.get(ref)).filter(cell => cell?.obj?.data?.repr && !cell.state.isHidden);
            return {active: !c.disposed && !gl.isContextLost() && c.plugin.canvas3dContext.canvas.isConnected,
                camera: c.getCameraSnapshot(),
                frame: c.readMovingVisualState()?.structure_index, atoms: atoms(component), marked: atoms(selected),
                shapes: shapes.map(cell => cell.obj.data.repr.renderObjects.map(obj =>
                    [obj.type, obj.values.drawCount.ref.value, obj.state.visible]))};
        };
        return {runtime: c.model.get("runtime_bundle_digest"), renderer: gl.getParameter(
            gl.getExtension("WEBGL_debug_renderer_info").UNMASKED_RENDERER_WEBGL)};
    }, source.id);
    assert.equal(scene.runtime, source.runtime);
    if (process.env.MOLSYSVIEWER_ADDON_VULKAN === '1') {
        assert.match(scene.renderer, /Vulkan.*NVIDIA.*RTX 2080 Ti/);
    }
    const warm = process.env.MOLSYSVIEWER_ADDON_WARM === '1';
    const reverse = process.env.MOLSYSVIEWER_ADDON_REVERSE === '1';
    if (warm) await kernel("await draw()\nprint('MSV_CAPTURE_JSON true')");
    scene.camera = await page.evaluate(() => window.addonScene().camera);
    await page.evaluate(observeSelection,source.id);
    const runs = [];
    for (const cancel of reverse ? ["False", "True"] : ["True", "False"]) {
        const row = await read("await calculate(" + cancel + ")").catch(async error => {
            const diagnostic = await page.evaluate(() => window.selectionClock.diagnostic());
            throw Error(JSON.stringify({diagnostic, error: error.message}), {cause: error});
        });
        row.clock = await page.evaluate(() => window.selectionClock.read());
        assert.deepEqual(row.clock.atoms, row.selected);
        row.native = await page.evaluate(() => window.addonScene());
        assert.ok(row.native.active && row.native.frame === 0);
        assert.deepEqual(row.native.marked, row.selected);
        runs.push(row);
    }
    await page.evaluate(() => window.selectionClock.stop());
    const start = await page.evaluate(() => performance.now());
    const projection = await read("await project()");
    const elapsed = await page.evaluate(() => performance.now()) - start;
    const native = await page.evaluate(windowTags => window.addonScene(windowTags), projection);
    assert.deepEqual(native.atoms, projection.atoms);
    assert.ok(native.shapes.flat().some(([, count, visible]) => count > 0 && visible));
    await read("retire()");
    // Let the renderer acknowledge both removals before freezing a new scene.
    await page.waitForFunction(tags => {
        const scene = window.addonScene(tags);
        return scene.active && !scene.atoms.length && !scene.shapes.length;
    }, projection);
    const subscriptions = await read("await reactivate()");
    const removed = await page.evaluate(tags => window.addonScene(tags), projection);
    assert.deepEqual(removed.atoms, []);
    assert.deepEqual(removed.shapes, []);
    const closed = await kernel("origins()\nview.viewer.close()\nview.close()\nprint('MSV_CAPTURE_JSON '+json.dumps([view.closed,subscriptions()]))");
    assert.deepEqual(closed,[true,[0,0]]);
    await page.waitForFunction(() => window.__captureControllers.every(c => c.disposed));
    await writeFile(join(output,"addon-timing.json"), JSON.stringify({source,scene,warm,reverse,runs,projection,elapsed,native,subscriptions,removed,closed}));
}
