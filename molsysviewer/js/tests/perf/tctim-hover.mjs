/** Real pointer input before the first synchronous TcTIM pick. */
import assert from "node:assert/strict";

export async function tctimHover(page, scene) {
    const payload = scene.messages.find(m => m.op === "load_molsys_payload").payload;
    const targets = [701, 2460].map(atom => ({ atom, xyz: payload.structures[0].coordinates[atom] }));
    // Fixed input delay for comparison with the traces. mountVerified already
    // confirmed the frame. A synchronous identify here would warm the pick pass.
    await page.waitForTimeout(2000);
    const points = await page.evaluate(targets => {
        const { c, Harness, plugin, pollProbe } = window;
        const { OrderedSet } = Harness;
        const canvas = plugin.canvas3d;
        const points = targets.map(({ atom, xyz }) => {
            const projected = Harness.projectScenePosition(c, xyz);
            const x = Math.round(projected.x), y = Math.round(projected.y);
            if (document.elementFromPoint(x, y) !== plugin.canvas3dContext.canvas) throw Error("Target obscured");
            return { atom, x, y };
        });
        const probe = window.tcHover = { records: [] };
        const move = e => {
            if (!e.isTrusted || probe.pending) throw Error("Unexpected TcTIM pointer event");
            const { x, y } = points[probe.records.length % 2];
            if (e.clientX !== (probe.entered ? 80 : x) || e.clientY !== (probe.entered ? 540 : y))
                throw Error("Wrong pointer position");
            probe.pending = { start: performance.now(), stamp: e.timeStamp };
        };
        document.addEventListener("pointermove", move, true);
        const hover = plugin.behaviors.interaction.hover.subscribe(({ current, page }) => {
            const p = probe.pending;
            if (!p || p.hover !== undefined) return;
            p.hover = performance.now();
            const { x, y, atom } = points[probe.records.length % 2];
            if (probe.entered) {
                if (current.loci.kind !== "empty-loci" || page[0] !== 80 || page[1] !== 540)
                    throw Error("Expected empty canvas on exit");
                return;
            }
            if (current.loci.kind !== "element-loci" || page[0] !== x || page[1] !== y)
                throw Error("Missing TcTIM hover at " + x + ", " + y);
            const atoms = current.loci.elements.flatMap(({ unit, indices }) => {
                if (!pollProbe.source.units.some(u => u.model === unit.model)) throw Error("Wrong source model");
                return Array.from({ length: OrderedSet.size(indices) }, (_, i) =>
                    unit.model.atomicHierarchy.atomSourceIndex.value(unit.elements[OrderedSet.getAt(indices, i)]));
            });
            if (atoms.length !== 1 || atoms[0] !== atom) throw Error("Unexpected TcTIM hit " + atoms);
            probe.repr = current.repr;
        });
        const draw = canvas.didDraw.subscribe(() => {
            const p = probe.pending;
            if (p?.hover === undefined || !probe.repr) return;
            const marked = probe.repr.renderObjects.some(o => o.values.markerAverage.ref.value > 0);
            if (marked === !!probe.entered) return;
            const draw = performance.now();
            const point = points[probe.records.length % 2];
            const block = new Uint8Array(41 * 41 * 4);
            canvas.webgl.bindDrawingBuffer();
            canvas.webgl.readPixels(point.x - 20, canvas.webgl.gl.drawingBufferHeight - point.y - 21, 41, 41, block);
            const ready = performance.now();
            if (c.getStructureData() !== pollProbe.source || c.trajectory.getTrajectoryState().currentFrame !== 0)
                throw Error("Hover changed the model");
            if (marked) {
                probe.entered = { block, times: { dispatch: p.start - p.stamp, hover: p.hover - p.start,
                    draw: draw - p.start, readback: ready - p.start } };
            } else {
                let changed = 0;
                for (let i = 0; i < block.length; i += 4) {
                    if ([0, 1, 2].some(k => Math.abs(block[i+k] - probe.entered.block[i+k]) > 16)) changed++;
                }
                probe.records.push({ ...point, ...probe.entered.times, changed });
                probe.entered = probe.repr = undefined;
            }
            probe.pending = undefined;
        });
        probe.dispose = () => {
            document.removeEventListener("pointermove", move, true);
            hover.unsubscribe();
            draw.unsubscribe();
        };
        return points;
    }, targets);
    let pageError;
    const captureError = error => { pageError ??= error; };
    page.on("pageerror", captureError);
    try {
        for (let i = 0; i < 102; i++) {
            const { x, y } = points[i % 2];
            await page.mouse.move(x, y);
            await page.waitForFunction(() => !!window.tcHover.entered, null, { timeout: 10000 });
            await page.mouse.move(80, 540);
            await page.waitForFunction(i => window.tcHover.records.length === i + 1, i, { timeout: 10000 });
        }
        const result = await page.evaluate(() => ({
            pose: window.c.getCameraSnapshot(), records: window.tcHover.records,
        }));
        assert.ok(result.records.every(r => r.changed >= 10), "Missing marked pixels near a TcTIM hit");
        return result;
    } catch (error) {
        throw pageError ?? error;
    } finally {
        page.off("pageerror", captureError);
        await page.evaluate(() => { window.tcHover.dispose(); delete window.tcHover; });
    }
}
