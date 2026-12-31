/** Follow trusted plot navigation to a settled molecular draw in the same notebook. */
import assert from "node:assert/strict";
import { writeFile } from "node:fs/promises";
import { join } from "node:path";

function install(source) {
    const match = window.__captureControllers.filter(c => !c.disposed && c.model.get("runtime_viewer_id") === source.id);
    if (match.length !== 1) throw Error("Wrong notebook controller");
    const c = match[0], canvas = c.plugin.canvas3d, surface = c.plugin.canvas3dContext.canvas;
    const plot = document.querySelector('[data-molsysviewer-plot-navigation="distance"] input');
    const gl = canvas.webgl.gl;
    const coordinates = structure => {
        const xyz = [];
        for (const unit of structure.units) for (const i of unit.elements) {
            const index = unit.model.atomicHierarchy.atomSourceIndex.value(i);
            xyz[index] = unit.conformation.position(i, [0, 0, 0]);
        }
        return xyz;
    };
    let pending, row, inputs, count;
    const input = event => {
        if (!pending || event.target !== plot || !event.isTrusted) return;
        inputs.push(Number(plot.value));
        if (inputs.length < count) return;
        if (row) throw Error("Repeated input");
        row = { inputs, stamp: event.timeStamp, input: performance.now(), target: Number(plot.value) };
    };
    document.addEventListener("input", input, true);
    const applied = c.onTrajectoryState(state => {
        if (row && state.currentFrame === row.target) row.applied ??= performance.now();
    }, {immediate: false});
    const draw = canvas.didDraw.subscribe(() => {
        if (!row || !pending || row.target !== c.readMovingVisualState()?.structure_index) return;
        const observed = row;
        row = undefined;
        const finish = pending;
        pending = undefined;
        observed.draw = performance.now();
        const region = c.state.regionIndex.get("near");
        const component = c.plugin.state.data.cells.get(region.component?.ref ?? region.component).obj.data;
        const partner = c.comparison;
        const other = partner.pane;
        Object.assign(observed, {
            active: surface.isConnected && !gl.isContextLost() && !c.disposed && c.model.get("runtime_viewer_id") === source.id,
            frame: c.trajectory.getTrajectoryState().currentFrame, reference: partner.frame,
            xyz: coordinates(c.getStructureData()), other: coordinates(partner.structure),
            atoms: region.atomIndices, component: component.units.flatMap(u =>
                Array.from(u.elements, i => u.model.atomicHierarchy.atomSourceIndex.value(i))),
            readout: plot.getAttribute("aria-valuetext"), plot: Number(plot.value),
            camera: canvas.camera.getSnapshot(), partnerCamera: other.camera.getSnapshot(),
            bytes: Object.values(canvas.webgl.resources.getByteCounts()).reduce((a, b) => a+b, 0),
        });
        requestAnimationFrame(() => {
            observed.next = performance.now();
            finish(observed);
        });
    });
    window.frameProbe = {
        arm(expected = 1) {
            inputs = [];
            count = expected;
            this.result = new Promise(resolve => { pending = resolve; });
        },
        ready: () => c.readMovingVisualState()?.structure_index === 0 && c.comparison.pane?.didDraw.value > 0,
        stop() {
            draw.unsubscribe();
            applied();
            document.removeEventListener("input", input, true);
            delete window.frameProbe;
        },
    };
    return {runtime: c.model.get("runtime_bundle_digest"), size: [surface.width, surface.height],
        viewport: [innerWidth, innerHeight, devicePixelRatio], samples: canvas.props.multiSample.mode,
        renderer: gl.getParameter(gl.getExtension("WEBGL_debug_renderer_info").UNMASKED_RENDERER_WEBGL)};
}

export async function measureTrajectory(page, kernel, output) {
    const slider = page.locator('[data-molsysviewer-plot-navigation="distance"] input');
    await slider.waitFor();
    await page.locator('[data-molsysviewer-canvas-output] canvas').first().evaluate(canvas =>
        canvas.scrollIntoView({block: "center"}));
    const source = await kernel("print('MSV_CAPTURE_JSON '+json.dumps(evidence()))");
    const scene = await page.evaluate(install, source);
    assert.equal(scene.runtime, source.runtime);
    if (process.env.MOLSYSVIEWER_TIMING_VULKAN === "1") assert.match(scene.renderer, /Vulkan.*NVIDIA.*RTX 2080 Ti/);
    await page.waitForFunction(() => window.frameProbe.ready());
    const settled = async inputs => {
        const row = await page.evaluate(() => Promise.race([window.frameProbe.result, new Promise(resolve =>
            setTimeout(() => resolve({timeout: true}), 12000))]));
        assert.ok(row.active && row.frame === row.target && row.plot === row.frame && row.reference === 2, JSON.stringify(row));
        assert.deepEqual(row.inputs, inputs);
        assert.equal(row.target, inputs.at(-1));
        row.kernel = await kernel("print('MSV_CAPTURE_JSON '+json.dumps(witness()))");
        assert.equal(row.kernel.index, row.frame);
        assert.equal(row.kernel.mode, "dynamic", JSON.stringify(row.kernel));
        assert.deepEqual(row.atoms, row.kernel.atoms);
        assert.deepEqual(row.component, row.kernel.atoms);
        return row;
    };
    const rows = [];
    const sequence = [1, 2, 1, 9, 8, 0];
    for (let i=0; i<102; i++) {
        const target = sequence[i % sequence.length];
        const box = await slider.boundingBox();
        const x = box.x + 8 + (box.width - 16) * target / 9;
        await page.evaluate(() => window.frameProbe.arm());
        await page.mouse.click(x, box.y + box.height / 2);
        const row = await settled([target]);
        rows.push(row);
        if (i % 20 === 0) console.log("plot", i, row.frame, Math.round(row.next-row.stamp));
    }
    // #439. Leave the original timing population intact and verify both
    // directions without waiting for intermediate evaluations or draws.
    const rapid = [];
    await slider.focus();
    for (const inputs of [[9, 0, 9, 0, 9], [0, 9, 0, 9, 0]]) {
        await page.evaluate(n => window.frameProbe.arm(n), inputs.length);
        for (const frame of inputs) await page.keyboard.press(frame === 9 ? "End" : "Home");
        rapid.push(await settled(inputs));
    }
    await page.evaluate(() => window.frameProbe.stop());
    const closed = await kernel("origins()\nview.viewer.close()\nview.close()\nprint('MSV_CAPTURE_JSON '+json.dumps(view.closed))");
    assert.ok(closed);
    await page.waitForFunction(() => window.__captureControllers.every(c => c.disposed));
    await writeFile(join(output,"trajectory-timing.json"), JSON.stringify({scene, source, rows, rapid, closed}));
}
