/** Browser-only probe for trusted input followed by a matching Mol* draw. */
import assert from "node:assert/strict";

// Relative CSS pixels for the fixed 181L startup camera. Verify the source
// indices again on every click, independently of the pixel calibration.
const picks = {
    group: [[516, 313, 154, 1223, 1230], [596, 230, 12, 100, 108]],
    atom: [[476, 209, 163, 1290, 1291], [442, 287, 165, 1299, 1300]],
};
// The first two protein regions and the contact surface are now in
// front of the cartoon at the first pixel and the ring at the last.
const layered = {
    group: [[516, 313, 2, 16, 24], picks.group[1]],
    atom: [picks.atom[0], [442, 287, 77, 606, 607]],
};
const count = 100;

function install(withLayers) {
    const c = window.inputController.deref();
    const { plugin } = c, canvas = plugin.canvas3d, surface = plugin.canvas3dContext.canvas;
    const camera = () => canvas.camera.getSnapshot();
    const now = () => performance.now();
    const distance = snap => Math.hypot(...snap.position.map((x, i) => x - snap.target[i]));
    let armed, pending, structure, timer, finish;
    const input = event => {
        if (!armed || event.type !== armed.event || armed.input !== undefined) return;
        if (!event.isTrusted || event.target !== surface) return;
        armed.input = now();
        armed.stamp = event.timeStamp;
        if (event.type === "wheel") armed.delta = event.deltaY;
        armed.xy = [event.clientX, event.clientY];
        armed.initial = camera();
    };
    for (const event of ["pointerdown", "pointermove", "wheel"]) document.addEventListener(event, input, true);
    const click = plugin.behaviors.interaction.click.subscribe(({ current }) => {
        if (armed?.event !== "pointerdown" || !armed.input) return;
        armed.picked = now();
        armed.kind = current.loci.kind;
        armed.representation = current.repr?.label;
        if (withLayers && current.loci.kind === "element-loci") {
            armed.sources = current.loci.elements.flatMap(({ unit, indices }) =>
                Array.from(window.localIndices(indices), i => unit.model.atomicHierarchy.atomSourceIndex.value(unit.elements[i])));
        }
    });
    const projection = pane => ({
        camera: pane.camera.getSnapshot(), near: pane.camera.near, far: pane.camera.far,
        viewport: [pane.camera.viewport.x, pane.camera.viewport.width, pane.camera.viewport.height],
        width: pane.webgl.gl.drawingBufferWidth, draw: performance.now(),
    });
    const partner = c.comparison.pane;
    let reference;
    const referenceDraw = partner?.didDraw.subscribe(() => { reference = projection(partner); });
    const drawn = canvas.didDraw.subscribe(() => {
        if (!armed?.input) return;
        const t = now(), { initial, event } = armed;
        const current = camera();
        if (event === "pointerdown") {
            if (!armed.picked) return;
            const item = c.currentActiveSelection?.items?.[0];
            const selected = plugin.managers.structure.selection.getStructure(c.getStructureData());
            armed.selection = { level: item?.element_level, groups: item?.group_indices,
                atoms: item?.atom_indices, n: c.currentActiveSelection?.items?.length,
                marked: selected?.units.flatMap(u => Array.from(u.elements,
                    i => u.model.atomicHierarchy.atomSourceIndex.value(i))) };
        } else if (event === "wheel") {
            if (Math.abs(distance(current) - distance(initial)) < 0.001) return;
        } else if (current.position.every((x,i) => Math.abs(x - initial.position[i]) < 0.001)) return;
        armed.draw = t;
        armed.current = current;
        if (withLayers) armed.main = projection(canvas);
        armed.frame = c.readMovingVisualState()?.structure_index;
        armed.active = surface.isConnected && !canvas.webgl.gl.isContextLost() && c.getStructureData() === structure
            && !canvas.camera.transition.inTransition && !c.groupPanel.isExpanded();
        const record = armed;
        armed = undefined;
        requestAnimationFrame(function complete() {
            record.next ??= now();
            if (withLayers) record.bytes = Object.values(canvas.webgl.resources.getByteCounts()).reduce((a, b) => a + b, 0);
            if (partner && event !== "pointerdown") {
                if (reference.draw < record.input || JSON.stringify(reference.camera) !== JSON.stringify(current)) {
                    if (now() - record.input < 9000) return requestAnimationFrame(complete);
                    record.active = false;
                }
                record.reference = reference;
            }
            clearTimeout(timer);
            finish(record);
        });
    });
    window.probe = {
        init() {
            structure = c.getStructureData();
            return {
                camera: camera(), runtime: c.model.get("runtime_bundle_digest"), view: c.model.get("runtime_viewer_id"),
                resources: canvas.webgl.resources.getByteCounts(), samples: canvas.props.multiSample.mode,
            };
        },
        arm(event) {
            pending = new Promise(resolve => {
                finish = resolve;
                armed = { event };
                timer = setTimeout(() => finish({ timeout: true, event, input: armed?.input, picked: armed?.picked }), 10000);
            });
        },
        result: () => pending,
        atom: () => c.activeSelection.pickingLevel === "atom",
        stop() {
            clearTimeout(timer);
            click.unsubscribe();
            drawn.unsubscribe();
            referenceDraw?.unsubscribe();
            for (const event of ["pointerdown", "pointermove", "wheel"]) document.removeEventListener(event, input, true);
            delete window.probe;
            return canvas.webgl.resources.getByteCounts();
        },
    };
}

export async function exercise(page, run, report, config) {
    const comparison = config.profile === "interaction-comparison";
    const layers = config.profile === "interaction" ? null : await import("./_jupyter_studio_layers.mjs");
    let cell = 1;
    if (layers) {
        report.stage = "canvas layers";
        await run(cell++);
        await layers.ready(page, config.viewer_root, comparison, { readPicks: true });
        report.beforeLayers = await page.evaluate(layers.snapshot);
        assert.equal(!!report.beforeLayers.partner, comparison);
    }
    await page.evaluate(install, !!layers);
    const { cold } = report;
    assert.deepEqual(cold.buffer, [1008, 480]);
    const [left, top] = cold.bounds.map(Math.floor);
    const scene = report.scene = await page.evaluate(() => window.probe.init());
    assert.equal(scene.view, cold.view);
    assert.deepEqual(scene.camera, cold.camera);
    const actions = report.actions = {};
    async function trial(op, event, send) {
        report.stage = op;
        await page.evaluate(e => window.probe.arm(e), event);
        await send();
        const row = await page.evaluate(() => window.probe.result());
        const rows = actions[op] ??= [];
        rows.push(row);
        assert.ok(row.active && row.frame === 0, JSON.stringify(row));
        if ((rows.length - 2) % 25 === 0) console.log(op, rows.length - 2, Math.round(row.next - row.input));
        return row;
    }
    for (const op of ["group", "atom"]) {
        if (op === "atom") {
            await run(cell++);
            await page.waitForFunction(() => window.probe.atom());
        }
        for (let i = 0; i < count + 2; i++) {
            const [x, y, group, first, end] = (layers ? layered : picks)[op][i % 2];
            const px = left + x - (comparison ? 252 : 0);
            const row = await trial(op, "pointerdown", () => page.mouse.click(px, y + top));
            const expected = Array.from({ length: end - first }, (_, j) => first + j);
            assert.deepEqual(row.selection, { level: op, groups: [group], atoms: expected, n: 1, marked: expected });
            assert.equal(row.kind, "element-loci");
            assert.deepEqual(row.current, scene.camera);
            if (layers) {
                row.partner = await page.evaluate(layers.markers);
                assert.deepEqual(row.partner.atoms, comparison ? expected : []);
            }
        }
    }
    await run(cell);
    const x = left + 220, y = top + 240;
    // Keep the trackball arc constant across both viewport widths.
    const dx = comparison ? 3 : 6;
    await page.mouse.move(x - dx, y);
    await page.mouse.down();
    try {
        // Mol* uses the first drag to establish its trackball origin.
        await page.mouse.move(x, y);
        for (let i = 0; i < count + 2; i++) {
            await trial("orbit", "pointermove", () => page.mouse.move(x + (i % 2 ? 0 : dx), y));
        }
    } finally { await page.mouse.up(); }
    const distance = snap => Math.hypot(...snap.position.map((x, i) => x - snap.target[i]));
    let current = scene.camera;
    for (let i = 0; i < count + 2; i++) {
        const direction = distance(current) < distance(scene.camera) ? 1 : -1;
        const row = await trial("zoom", "wheel", () => page.mouse.wheel(0, direction * 12));
        current = row.current;
    }
    if (layers) report.afterLayers = await page.evaluate(layers.snapshot);
    report.after = await page.evaluate(() => window.probe.stop());
}
