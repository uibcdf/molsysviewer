/** Keep the two default openings distinct from a controlled native export comparison. */
import assert from "node:assert/strict";
import { readFileSync, writeFileSync } from "node:fs";
import { resolve } from "node:path";

const desktop = { width: 1920, height: 1080 }, narrow = { width: 600, height: 420 };

async function open(browser, host, directory, scene, product, size, save) {
    const { page, check } = await host(browser, size);
    const standalone = product === "molstar";
    if (standalone) {
        const app = resolve("node_modules/molstar/build/viewer");
        await page.addStyleTag({ path: resolve(app, "molstar.css") });
        await page.addScriptTag({ path: resolve(app, "molstar.js") });
    }
    const camera = await page.evaluate(async ({ standalone, source, save }) => {
        if (standalone) {
            const viewer = await window.molstar.Viewer.create("root", save ? {} : { layoutShowControls: false });
            await viewer.loadStructureFromData(source, "mmcif", { dataLabel: "181L" });
            window.plugin = viewer.plugin;
        } else window.plugin = await window.mount(source);
        return window.draw(window.plugin);
    }, { standalone, save, source: standalone ? Array.from(readFileSync(resolve(directory, "181l.bcif"))) : scene.messages });
    const info = await check();
    if (save) await page.screenshot({ path: resolve(directory, "bundle", product + "-" + size.width + ".png") });
    return { page, check, opening: { ...info, camera } };
}

async function matched(page, xyz) {
    // Native Mol* builders run independently on the structure each host actually loaded.
    return page.evaluate(async xyz => {
        const p = window.plugin, canvas = p.canvas3d;
        const [s] = p.managers.structure.hierarchy.current.structures;
        const structure = s.cell.obj.data;
        if (structure.elementCount !== 1441) throw Error("Wrong structure size " + structure.elementCount);
        let maxError = 0;
        const seen = new Set();
        for (const unit of structure.units) for (const element of unit.elements) {
            const source = unit.model.atomicHierarchy.atomSourceIndex.value(element);
            const position = unit.conformation.position(element, [0, 0, 0]);
            seen.add(source);
            for (let i = 0; i < 3; i++) maxError = Math.max(maxError, Math.abs(position[i] - xyz[source][i]));
        }
        if (seen.size !== xyz.length || !(maxError < 1e-4)) throw Error("Ordered coordinates changed " + maxError);
        await p.managers.structure.component.clear([s]);
        const all = await p.builders.structure.tryCreateComponentStatic(s.cell, "all");
        await p.builders.structure.representation.addRepresentation(all, {
            type: "ball-and-stick", color: "element-symbol", size: "physical",
        });
        const pose = { mode: "perspective", position: [36, 18, 92], target: [36, 18, 9], up: [0, 1, 0],
            fov: Math.PI / 4, radius: 30, radiusMax: 40 };
        canvas.setProps({renderer: {backgroundColor: 0xffffff}});
        canvas.requestCameraReset({ snapshot: pose, durationMs: 0 });
        await window.draw(p);
        // A reset derives radiusMax from the host's structure bounds.
        canvas.camera.setState(pose, 0);
        const applied = await window.draw(p);
        for (const key of Object.keys(pose)) {
            if (JSON.stringify(pose[key]) !== JSON.stringify(applied[key])) throw Error("Wrong matched " + key);
        }
        const helper = p.helpers.viewportScreenshot;
        helper.behaviors.values.next({ ...helper.values, transparent: false, format: {name:"png", params:{}},
            resolution: {name:"custom", params:{width:800, height:600}} });
        const capture = () => window.c
            ? window.c.getImageDataUri({ width: 800, height: 600, signal: new AbortController().signal })
            : helper.getImageDataUri();
        await capture();
        const start = performance.now();
        const uri = await capture(), elapsed = performance.now() - start;
        const pass = helper.imagePass;
        return { uri, elapsed, applied, maxError, settings: {size: [pass.width, pass.height],
            illumination: pass.props.illumination.enabled, aa: pass.props.postprocessing.antialiasing.name,
            multiSample: pass.props.multiSample, background: canvas.props.renderer.backgroundColor} };
    }, xyz);
}

export async function gallery(browser, host, scene, directory, run) {
    const order = run % 2 ? ["molsysviewer", "molstar"] : ["molstar", "molsysviewer"];
    const xyz = scene.messages.find(m => m.op === "load_molsys_payload").payload.structures[0].coordinates;
    const result = { run, order };
    for (const product of order) {
        const { page, check } = await open(browser, host, directory, scene, product, desktop, false);
        const { uri, ...measurement } = await matched(page, xyz);
        assert.match(uri, /^data:image\/png;base64,/);
        assert.deepEqual(measurement.settings.size, [800, 600]);
        writeFileSync(resolve(directory, product + "-" + run + ".png"), Buffer.from(uri.split(",")[1], "base64"));
        const controlled = await check();
        assert.deepEqual(controlled.viewport, [1920, 1080]);
        await page.close();
        result[product] = { controlled, ...measurement };
        if (run === 1) {
            for (const [name, size] of Object.entries({ desktop, narrow })) {
                const original = await open(browser, host, directory, scene, product, size, true);
                result[product][name] = original.opening;
                await original.page.close();
            }
        }
        console.log(product, run, measurement.elapsed, measurement.settings);
    }
    for (const key of ["controlled", "applied", "settings"]) {
        assert.deepEqual(result.molsysviewer[key], result.molstar[key], key);
    }
    return result;
}
