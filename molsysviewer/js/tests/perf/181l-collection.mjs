/** Compare controller residency on the same verified wall, without notebook comm latency. */
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";

export async function collection(browser, host, memory, { scenes, strategy, cycles, budget }) {
    const { page, check, errors } = await host(browser, { width: 1920, height: 1080 });
    const session = await browser.newBrowserCDPSession();
    const heap = await page.context().newCDPSession(page);
    const samples = [await memory(session)];
    const draws = [];
    const capacity = strategy === "resident" ? scenes.length : strategy === "cache" ? 2 : 1;
    await page.evaluate(({ scenes, capacity, strategy }) => {
        const resident = new Map(), retired = [];
        const root = document.getElementById("root");
        let sequence = 0;
        function release(entry) {
            retired.push(new WeakRef(entry.controller));
            entry.controller.dispose();
            entry.host.remove();
        }
        window.switchTo = async index => {
            const scene = scenes[index];
            const start = performance.now();
            let entry = resident.get(index);
            const hit = !!entry;
            if (entry) {
                resident.delete(index);
            } else if ((strategy === "restore" || strategy === "reopen") && resident.size) {
                entry = resident.values().next().value;
                resident.clear();
                await entry.controller.handleMessage({ op: "clear_all" }, { throwOnError: true });
            } else {
                if (resident.size === capacity) {
                    const old = resident.keys().next().value;
                    release(resident.get(old));
                    resident.delete(old);
                }
                const element = document.createElement("div");
                element.id = "scene-" + (++sequence);
                element.style.cssText = "position:absolute;inset:0";
                root.append(element);
                entry = { host: element, controller: await window.Harness.createController(element.id) };
            }
            for (const item of resident.values()) {
                item.host.style.visibility = "hidden";
                item.controller.plugin.canvas3d.pause(true);
            }
            const c = entry.controller;
            entry.host.style.visibility = "visible";
            c.plugin.canvas3d.pause(false);
            if (!hit) for (const msg of scene.messages) await c.handleMessage(msg, { throwOnError: true });
            resident.set(index, entry);
            window.plugin = c.plugin;
            const frame = await c.waitForCollectionDraw(scene.frame, scene.atoms, new AbortController().signal);
            const elapsed_ms = performance.now() - start;
            const native = c.getCameraSnapshot();
            const structure = c.getStructureData();
            const correct = frame === scene.frame && structure.elementCount === scene.atoms
                && ["position", "target", "up"].every(key => scene.camera[key].every((v, i) => Math.abs(native[key][i] - v) < 1e-5))
                && (scene.tag ? window.Harness.inspectTaggedRefs(c, "shape", scene.tag).length === 1
                    : structure.units.every(unit => Array.from(unit.elements).every(element => {
                        const index = unit.model.atomicHierarchy.atomSourceIndex.value(element);
                        const axis = unit.model.atomicConformation;
                        return ["x", "y", "z"].every((key, dim) =>
                            Math.abs(axis[key][element] - scene.coordinates[index][dim]) < 1e-4);
                    })));
            const bytes = [...resident.values()].reduce((total, item) =>
                total + Object.values(item.controller.plugin.canvas3d.webgl.resources.getByteCounts()).reduce((a, b) => a + b, 0), 0);
            return { index, elapsed_ms, frame, correct, hit, contexts: resident.size, bytes };
        };
        window.checkRestoredPick = index => {
            const scene = scenes[index], c = resident.get(index).controller;
            const data = ref => c.plugin.state.data.cells.get(ref).obj.data;
            const region = data(c.state.regionIndex.get(scene.region).component);
            const lining = region.units.flatMap(unit => Array.from(unit.elements,
                element => unit.model.atomicHierarchy.atomSourceIndex.value(element)));
            const [{ ref }] = window.Harness.inspectTaggedRefs(c, "shape", scene.tag);
            const { repr } = data(ref);
            const mesh = repr.getAllLoci()[0].shape.geometry;
            const coords = mesh.vertexBuffer.ref.value;
            for (let i = 0; i < mesh.vertexCount; i += 5) {
                const hit = window.Harness.pickScenePosition(c, Array.from(coords.subarray(3*i, 3*i+3)));
                if (hit.owner?.tag !== scene.tag) continue;
                const x = Math.round(hit.point.x), y = Math.round(hit.point.y);
                const canvas = c.plugin.canvas3d;
                if (document.elementFromPoint(x, y)?.tagName === "CANVAS"
                    && canvas.getLoci(canvas.identify([x, y])?.id).repr === repr) {
                    return { tag: hit.owner.tag, lining, x, y };
                }
            }
            throw new Error("The restored cavity is not pickable.");
        };
        window.releaseAll = () => {
            for (const entry of resident.values()) release(entry);
            resident.clear();
            window.plugin = window.__controller = window.__messages = window.__lastMessage = undefined;
        };
        window.retained = () => retired.filter(ref => ref.deref()).length;
    }, { scenes, strategy, capacity });
    draws.push(await page.evaluate(() => window.switchTo(0)));
    const info = await check();
    assert.deepEqual(info.viewport, [1920, 1080]);
    samples.push(await memory(session));
    const gpu = samples[1].framebuffers?.[0]?.gpu;
    if (gpu === undefined) throw new Error("The browser GPU could not be identified by PID.");
    for (let step = 1; step <= cycles; step++) {
        const free = Number(execFileSync("nvidia-smi", ["-i", String(gpu), "--query-gpu=memory.free",
            "--format=csv,noheader,nounits"], { encoding: "utf8", timeout: 5000 }));
        if (!(free >= 512)) throw new Error("The GPU reserve fell below 512 MiB.");
        if (strategy === "reopen" && step > 1) {
            const opening = await page.evaluate(() => window.switchTo(0));
            assert.ok(opening.correct);
            draws.push({ ...opening, opening: true });
        }
        const row = await page.evaluate(index => window.switchTo(index), strategy === "reopen"
            ? 1 + (step - 1) % (scenes.length - 1) : step % scenes.length);
        assert.ok(row.correct, "Wrong scene, frame or camera at step " + step);
        draws.push(row);
        if (strategy === "reopen") {
            await page.evaluate(() => window.releaseAll());
            assert.equal(await page.locator("canvas").count(), 0);
        }
        if (step === 1 || step % 10 === 0 || step === cycles) samples.push(await memory(session));
        if (row.bytes > budget.webgl_bytes) {
            console.log("Memory budget exceeded", row.bytes, budget.webgl_bytes);
            break;
        }
    }
    let pick;
    if (strategy === "restore" && scenes[0].tag && draws.length === cycles + 1) {
        const index = draws.at(-1).index;
        pick = await page.evaluate(index => window.checkRestoredPick(index), index);
        assert.deepEqual(pick.lining.sort((a, b) => a - b), [...scenes[index].lining].sort((a, b) => a - b));
    }
    await page.evaluate(() => window.releaseAll());
    await page.evaluate(() => new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done))));
    // A pending native animation or delayed cleanup can survive the first draw.
    // Record the retention curve separately from timed measurements.
    const retained = [];
    for (const delay of [0, 250, 1000, 4000]) {
        if (delay) await new Promise(resolve => setTimeout(resolve, delay));
        await heap.send("HeapProfiler.collectGarbage");
        retained.push(await page.evaluate(() => window.retained()));
        if (!retained.at(-1)) break;
    }
    const retired_live = retained.at(-1);
    const remaining_canvases = await page.locator("canvas").count();
    samples.push(await memory(session));
    assert.deepEqual(errors, []);
    console.log("Collection teardown", { retained, remaining_canvases });
    return { ...info, strategy, count: scenes.length, cycles, draws, memory: samples, retained, retired_live, remaining_canvases, pick };
}
