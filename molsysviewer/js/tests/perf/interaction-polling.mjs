/** Compare two native interaction rates on each unchanged page and GPU. */
import assert from "node:assert/strict";
import { execFile } from "node:child_process";
import { promisify } from "node:util";

const execute = promisify(execFile);
const processes = async session => (await session.send("SystemInfo.getProcessInfo")).processInfo;

async function graphicsUtilization(ids) {
    try {
        const { stdout } = await execute("nvidia-smi", ["pmon", "-s", "u", "-c", "4"], { timeout: 6500 });
        const rows = stdout.split("\n").map(line => line.trim().split(/\s+/))
            .filter(([, pid, type]) => type?.includes("G") && ids.includes(Number(pid)));
        // The first report covers activity before this window.
        const samples = rows.slice(1).map(([device, , , sm]) => ({ device: Number(device), sm: Number(sm) }));
        if (samples.length === 3 && samples.every(p => Number.isFinite(p.sm) && p.device === samples[0].device))
            return samples;
    } catch { /* Per-process GPU accounting isn't available on every driver. */ }
    return null;
}

async function measure(page, session, moving) {
    const before = await processes(session);
    const gpu = graphicsUtilization(before.map(p => p.id));
    const start = performance.now();
    await page.evaluate(() => {
        const probe = window.pollProbe;
        probe.samples = { moves: [], hover: [], draws: [], hits: 0 };
        probe.start = performance.now();
    });
    // Four horizontal sweeps start and end outside the model. Both windows
    // follow the same browser frame clock, including any dropped frames.
    if (moving) {
        for (let i = 1; i <= 240; i++) {
            const fraction = 1 - Math.abs(1 - (i % 120) / 60);
            await page.mouse.move(480 + 960 * fraction, 520);
        }
    } else {
        await page.evaluate(async () => {
            for (let i = 0; i < 240; i++) await new Promise(done => requestAnimationFrame(done));
        });
    }
    const samples = await page.evaluate(() => {
        const p = window.pollProbe, samples = p.samples;
        p.samples = undefined;
        return { ...samples, elapsedMs: performance.now() - p.start };
    });
    const after = await processes(session);
    const elapsedMs = performance.now() - start;
    const cpu = before.map(({ id, cpuTime }) => after.find(p => p.id === id)?.cpuTime - cpuTime);
    const cpuSeconds = before.length === after.length && cpu.every(s => Number.isFinite(s) && s >= 0)
        ? cpu.reduce((total, t) => total + t, 0) : null;
    const smPercent = await gpu;
    if (moving) {
        assert.ok(samples.moves.length && samples.hits && samples.draws.length, "No molecular hover while moving");
    } else {
        assert.equal(samples.moves.length, 0);
        assert.equal(samples.hover.length, 0);
    }
    return { ...samples, cpuSeconds, cpuWindowMs: elapsedMs, smPercent };
}

export async function mountVerified(page, scene) {
    return page.evaluate(async ({ messages, camera }) => {
        const plugin = window.plugin = await window.mount(messages);
        const pose = await window.draw(plugin), c = window.c, canvas = plugin.canvas3d;
        const source = c.getStructureData();
        const coordinates = messages.find(m => m.op === "load_molsys_payload").payload.structures[0].coordinates;
        if (source.elementCount !== coordinates.length) throw Error("Incomplete structure");
        const seen = new Set();
        for (const unit of source.units) for (const element of unit.elements) {
            const index = unit.model.atomicHierarchy.atomSourceIndex.value(element);
            seen.add(index);
            const xyz = unit.conformation.position(element, [0, 0, 0]);
            if (!xyz.every((v, i) => Math.abs(v - coordinates[index][i]) < 1e-4)) throw Error("Wrong coordinate");
        }
        if (seen.size !== coordinates.length) throw Error("Wrong atom map");
        for (const key of ["position", "target", "up"]) {
            if (!pose[key].every((v, i) => Math.abs(v - camera[key][i]) < 1e-5)) throw Error("Wrong camera " + key);
        }
        const p = window.pollProbe = { source };
        document.addEventListener("pointermove", () => p.samples?.moves.push(performance.now() - p.start), true);
        plugin.behaviors.interaction.hover.subscribe(({ current }) => {
            if (!p.samples) return;
            p.samples.hover.push(performance.now() - p.start);
            if (current.repr && current.loci.kind !== "empty-loci") p.samples.hits++;
        });
        canvas.didDraw.subscribe(() => p.samples?.draws.push(performance.now() - p.start));
        return { pose, atoms: source.elementCount, rate: canvas.props.interaction.maxFps };
    }, { messages: scene.messages, camera: scene.camera });
}

async function compare(browser, host, name, scene, rates) {
    const { page, check, errors } = await host(browser, { width: 1920, height: 1080 });
    const session = await browser.newBrowserCDPSession();
    const applied = await mountVerified(page, scene);
    const info = await check();
    assert.deepEqual(info.viewport, [1920, 1080]);
    assert.equal(applied.rate, 30);
    const trials = [];
    for (const rate of rates) {
        await page.evaluate(async rate => {
            const canvas = window.plugin.canvas3d;
            canvas.setProps({ interaction: { maxFps: rate } });
            await window.draw(window.plugin);
            if (canvas.props.interaction.maxFps !== rate) throw Error("Wrong applied rate");
        }, rate);
        // Warm and clear the initial highlight, including pending async picks.
        await page.mouse.move(949, 520);
        await page.mouse.move(480, 520);
        await page.evaluate(async () => {
            for (let i = 0; i < 30; i++) await new Promise(done => requestAnimationFrame(done));
        });
        const idle = await measure(page, session, false);
        const motion = await measure(page, session, true);
        const pose = await page.evaluate(() => {
            const c = window.c;
            if (c.getStructureData() !== window.pollProbe.source || c.trajectory.getTrajectoryState().currentFrame !== 0)
                throw Error("Source changed while measuring");
            return c.getCameraSnapshot();
        });
        for (const key of ["position", "target", "up"]) assert.deepEqual(pose[key], applied.pose[key]);
        trials.push({ rate, idle, motion });
        console.log(name, rate, "moves", motion.moves.length, "events", motion.hover.length, "hits", motion.hits);
    }
    await page.evaluate(() => window.c.dispose());
    await session.detach();
    await page.close();
    assert.deepEqual(errors, []);
    return { ...info, ...applied, trials };
}

export async function polling(browser, host, scene, run) {
    const order = run % 2 ? ["wall", "tctim"] : ["tctim", "wall"];
    const rates = run === 1 || run === 4 ? [30, 60] : [60, 30];
    const result = { run, order, rates };
    for (const name of order) {
        result[name] = await compare(browser, host, name, name === "wall" ? scene : scene.tctim, rates);
    }
    return result;
}
