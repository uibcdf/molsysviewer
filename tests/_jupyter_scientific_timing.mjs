/** Measure a live scientific edit at the matching Mol* draw, with its own capture barrier. */
import assert from "node:assert/strict";
import { writeFile } from "node:fs/promises";
import { join } from "node:path";

function observe(source) {
    const c = window.__captureControllers.find(v => !v.disposed && v.model.get("runtime_viewer_id") === source.view);
    const canvas = c.plugin.canvas3d, surface = c.plugin.canvas3dContext.canvas, gl = canvas.webgl.gl;
    const model = c.model;
    let pending, last;
    const captures = [];
    const incoming = event => {
        const msg = event?.payload ?? event;
        if (msg.op === "request_visual_state") pending = { id: msg.request_id, request: performance.now() };
    };
    model.on("msg:custom", incoming);
    const draw = canvas.didDraw.subscribe(() => {
        if (pending) last = { at: performance.now(), frame: c.trajectory.getTrajectoryState().currentFrame };
    });
    const send = model.send;
    model.send = function(event, ...args) {
        const msg = event?.payload ?? event;
        if (msg.event === "visual_state_snapshot") {
            if (!msg.ok || msg.request_id !== pending?.id || !last || last.at < pending.request) throw Error("Wrong draw");
            captures.push({request: pending.request, draw: last.at, frame: last.frame, reply: performance.now()});
            pending = undefined;
        }
        return send.call(this, event, ...args);
    };
    const atoms = s => s?.units.flatMap(u => Array.from(u.elements, i => u.model.atomicHierarchy.atomSourceIndex.value(i))) ?? [];
    window.science = {
        read() {
            const data = c.getStructureData();
            const xyz = [];
            for (const u of data.units) for (const i of u.elements)
                xyz[u.model.atomicHierarchy.atomSourceIndex.value(i)] = u.conformation.position(i,[0,0,0]);
            const summary = c.interactions.summaries.find(row => row.tag === "near");
            const ref = c.interactions.refs.get("near");
            const repr = ref && c.plugin.state.data.cells.get(ref)?.obj?.data?.repr;
            const shape = repr?.getAllLoci().find(l => l.shape)?.shape;
            return { active: !c.disposed && surface.isConnected && !gl.isContextLost(),
                frame: c.readMovingVisualState()?.structure_index, xyz, marked: atoms(c.plugin.managers.structure.selection.getStructure(data)),
                status: summary?.status, count: summary?.n_observations, links: shape?.sourceData.links ?? [],
                visible: !!repr?.renderObjects.some(obj => obj.state.visible), captures: captures.splice(0) };
        },
        stop() { model.off("msg:custom",incoming); model.send = send; draw.unsubscribe(); delete window.science; },
    };
    return {runtime: model.get("runtime_bundle_digest"), size: [surface.width, surface.height],
        renderer: gl.getParameter(gl.getExtension("WEBGL_debug_renderer_info").UNMASKED_RENDERER_WEBGL)};
}

export async function measureScience(page, kernel, output) {
    await page.locator('[data-molsysviewer-canvas-output] canvas').first().waitFor();
    await page.waitForFunction(() => window.__captureControllers?.some(c => c.getStructureData()?.elementCount === 62));
    const source = await kernel("print('MSV_CAPTURE_JSON '+json.dumps(source))");
    const scene = await page.evaluate(observe, source);
    assert.equal(scene.runtime, source.runtime);
    const rows = [];
    for (const op of ["calculate","attach","show","select","query","undo","redo","edit","next"]) {
        const start = await page.evaluate(() => performance.now());
        const result = await kernel("print('MSV_CAPTURE_JSON '+json.dumps(await step('" + op + "')))");
        const end = await page.evaluate(() => performance.now());
        const row = {start, end, result};
        if (op !== "calculate" && op !== "query") {
            row.native = await page.evaluate(() => window.science.read());
            assert.ok(row.native.active && row.native.frame === result.frame);
            assert.equal(row.native.captures.length,1);
            assert.deepEqual(row.native.marked, result.selected);
            if (result.status) {
                assert.equal(row.native.status, result.status);
                assert.equal(row.native.links.length, result.count);
                assert.equal(row.native.visible, result.count > 0);
            }
        }
        rows.push(row);
        console.log(op, Math.round(end-start));
    }
    await page.evaluate(() => window.science.stop());
    const closed = await kernel("origins()\nview.viewer.close()\nview.close()\nprint('MSV_CAPTURE_JSON '+json.dumps(view.closed))");
    assert.ok(closed);
    await page.waitForFunction(() => window.__captureControllers.every(c => c.disposed));
    await writeFile(join(output,"scientific-timing.json"), JSON.stringify({scene,source,rows,closed}));
}
