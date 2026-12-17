/** Independent TcTIM interface replay, with the same Y orbit as wall-baseline.ts. */
import assert from "node:assert/strict";
import { readFileSync, writeFileSync } from "node:fs";
import { resolve } from "node:path";
import { mountVerified } from "./interaction-polling.mjs";
import { tctimHover } from "./tctim-hover.mjs";

export async function tctimOrbit(browser, host, memory, directory, run, measureHover = false) {
    const { page, check, errors } = await host(browser, { width: 1920, height: 1080 });
    const session = await browser.newBrowserCDPSession();
    const samples = { idle: await memory(session) };
    const start = performance.now();
    const bytes = readFileSync(resolve(directory, "scene.json"));
    const read = performance.now();
    const scene = JSON.parse(bytes);
    const decoded = performance.now();
    const applied = await mountVerified(page, scene);
    const mounted = performance.now();
    let pointer;
    if (measureHover) {
        const hovered = await tctimHover(page, scene);
        for (const key of ["position", "target", "up"]) assert.deepEqual(hovered.pose[key], applied.pose[key]);
        pointer = hovered.records;
    }
    const picks = await page.evaluate(residues => {
        const { c, Harness, pollProbe } = window;
        const coords = new Map();
        for (const unit of pollProbe.source.units) for (const element of unit.elements) {
            const index = unit.model.atomicHierarchy.atomSourceIndex.value(element);
            coords.set(index, unit.conformation.position(element, [0, 0, 0]));
        }
        // The cookbook camera faces -Z. Start with the nearest reported Cα
        // on each chain and demand the same source index from a native pick.
        return ["A", "B"].map(chain => {
            const atoms = residues.filter(r => r.chain_id === chain).flatMap(r => r.atom_indices)
                .sort((a, b) => coords.get(b)[2] - coords.get(a)[2]);
            const begin = performance.now();
            for (const [i, atom] of atoms.entries()) {
                const { point, target } = Harness.pickScenePosition(c, coords.get(atom));
                if (target?.atom_index === atom && document.elementFromPoint(point.x, point.y)?.tagName === "CANVAS")
                    return { chain, atom, point, attempts: i + 1, searchMs: performance.now() - begin };
            }
            throw Error("Cannot recover a visible interface atom on " + chain);
        });
    }, scene.inputs.observation.residues);
    const picked = performance.now();
    const info = await check();
    assert.deepEqual(info.viewport, [1920, 1080]);
    samples.picked = await memory(session);
    const { uri, ...capture } = await page.evaluate(async camera => {
        const { c, plugin } = window, canvas = plugin.canvas3d;
        const before = canvas.webgl.resources.getByteCounts();
        const options = { width: 900, height: 600, scale: 1, preset: "current", transparent: false };
        const started = performance.now();
        const uri = await c.getImageDataUri({ ...options, cameraSnapshot: camera, signal: new AbortController().signal });
        const renderMs = performance.now() - started;
        const pass = plugin.helpers.viewportScreenshot.imagePass;
        const settings = { ...options, multiSample: pass.props.multiSample, illumination: pass.props.illumination.enabled,
            antialiasing: pass.props.postprocessing.antialiasing.name, background: canvas.props.renderer.backgroundColor };
        if (settings.illumination || pass.width !== options.width || pass.height !== options.height)
            throw Error("Unexpected native TcTIM export");
        return { uri, renderMs, settings, before, afterCapture: canvas.webgl.resources.getByteCounts(),
            restored: c.getCameraSnapshot() };
    }, scene.camera);
    for (const key of ["position", "target", "up"]) assert.deepEqual(capture.restored[key], applied.pose[key]);
    assert.match(uri, /^data:image\/png;base64,/);
    writeFileSync(resolve(directory, "tctim-" + run + ".png"), Buffer.from(uri.split(",")[1], "base64"));
    samples.exported = await memory(session);
    const orbit = await page.evaluate(async camera => {
        const { c, Harness, plugin, pollProbe } = window, canvas = plugin.canvas3d;
        const draw = () => Harness.readCanvasDraw(canvas, () => performance.now(), 30000, undefined,
            () => !plugin.state.data.behaviors.isUpdating.value && canvas.commitQueueSize.value === 0);
        const rotate = ([x, y, z], a) =>
            [x * Math.cos(a) + z * Math.sin(a), y, z * Math.cos(a) - x * Math.sin(a)];
        const offset = camera.position.map((x, j) => x - camera.target[j]), intervals = [];
        let previous = await draw();
        for (let i = -9; i <= 100; i++) {
            const angle = 2 * Math.PI * i / 100;
            const position = rotate(offset, angle).map((x, j) => x + camera.target[j]);
            const up = rotate(camera.up, angle);
            canvas.camera.setState({ position, up }, 0);
            const at = await draw(), pose = c.getCameraSnapshot();
            for (const [key, expected] of Object.entries({ position, up, target: camera.target })) {
                if (!expected.every((v, j) => Math.abs(pose[key][j] - v) < 1e-5))
                    throw Error("Orbit lost " + key + " at step " + i);
            }
            if (c.trajectory.getTrajectoryState().currentFrame !== 0 || c.getStructureData() !== pollProbe.source)
                throw Error("Orbit changed the model");
            if (i > 0) intervals.push(at - previous);
            previous = at;
        }
        return { intervals, afterOrbit: canvas.webgl.resources.getByteCounts() };
    }, scene.camera);
    samples.orbit = await memory(session);
    await page.evaluate(() => { delete window.pollProbe; window.c.dispose(); });
    samples.disposed = await memory(session);
    await session.detach();
    await page.close();
    assert.deepEqual(errors, []);
    console.log("TcTIM", run, picks.map(p => p.atom), "export", Math.round(capture.renderMs), "ms");
    return { run, ...info, ...applied, pointer, picks, ...capture, ...orbit, samples, readMs: read - start,
        decodeMs: decoded - read, mountAndCheckMs: mounted - decoded, throughBothPicksMs: picked - start };
}
