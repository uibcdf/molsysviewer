/** Exercise a pinned Mol* 6 browser bundle using a real, local 181L structure. */
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFile, writeFile } from "node:fs/promises";
import { createServer } from "node:http";
import { join } from "node:path";
import { chromium } from "playwright";

const [bundle, structure, output, lane = "core", study = "live"] = process.argv.slice(2);
assert.ok(bundle && structure && output && ["core", "compatibility", "vulkan"].includes(lane));
assert.ok(["live", "surface", "surface-cpu"].includes(study));
const comparesSurface = study !== "live";
const visible = process.env.MSV_MOLSTAR_VISIBLE === "1";
if (visible) {
    assert.equal(lane, "vulkan", "Select the Vulkan presentation route.");
    assert.equal(study, "live");
    if (process.platform === "linux") {
        assert.ok(process.env.DISPLAY || process.env.WAYLAND_DISPLAY, "A visible X11 or Wayland desktop is required.");
    }
}
const featureLevel = lane === "vulkan" ? "core" : lane;
const files = {
    "/molstar.js": [await readFile(join(bundle, "molstar.js")), "text/javascript"],
    "/molstar.css": [await readFile(join(bundle, "molstar.css")), "text/css"],
    "/181L.pdb": [await readFile(structure), "text/plain"],
};
const hash = bytes => createHash("sha256").update(bytes).digest("hex");
const server = createServer(({ url }, response) => {
    if (url === "/") {
        response.setHeader("Content-Type", "text/html");
        response.end('<link rel="stylesheet" href="/molstar.css"><style>#app{position:absolute;inset:0}</style>'
            + '<div id="app"></div><script src="/molstar.js"></script>');
    } else if (files[url]) {
        response.setHeader("Content-Type", files[url][1]);
        response.end(files[url][0]);
    } else {
        response.writeHead(404).end();
    }
});
await new Promise(resolve => server.listen(0, "127.0.0.1", resolve));
let browser;
const diagnostics = [];
const receipt = {
    lane, study, visible, featureLevel, inputs: Object.fromEntries(Object.entries(files).map(([url, [bytes]]) => [url, hash(bytes)])),
    attempts: {}, diagnostics,
};
try {
    browser = await chromium.launch({
        headless: !visible,
        executablePath: process.env.PW_CHROMIUM_BIN || "/usr/bin/google-chrome",
        args: ["--enable-unsafe-webgpu", "--enable-gpu", "--use-gl=angle", "--use-angle=gl-egl",
            ...(lane === "vulkan" ? ["--enable-features=Vulkan", "--use-webgpu-adapter=vulkan",
                ...(visible ? [] : ["--disable-vulkan-surface"])]
                : ["--use-webgpu-adapter=opengles", "--disable-features=Vulkan"]), "--disable-software-rasterizer"],
    });
    const cdp = await browser.newBrowserCDPSession();
    const system = await cdp.send("SystemInfo.getInfo");
    receipt.browser = { version: browser.version(), devices: system.gpu.devices };
    for (const backend of ["webgl2", "webgpu"]) {
        const page = await browser.newPage({ viewport: { width: 800, height: 600 } });
        page.on("console", message => {
            if (["error", "warning"].includes(message.type())
                && (diagnostics.length < 30 || /falling back|device lost/.test(message.text()))) {
                diagnostics.push([backend, message.type(), message.text().slice(0, 1200)]);
            }
        });
        page.on("pageerror", error => diagnostics.push([backend, "pageerror", error.message]));
        // Keep the published source bytes unchanged. Record the physical compatibility
        // adapter separately and refuse later requests to exercise actual fallback.
        await page.addInitScript(level => {
            const gpu = navigator.gpu;
            window.adapterRequests = [];
            if (!gpu) return;
            const native = gpu.requestAdapter.bind(gpu);
            gpu.requestAdapter = async options => {
                if (window.refuseWebGPU) {
                    window.adapterRequests.push({ refused: true });
                    return null;
                }
                const adapter = await native(level === "compatibility" ? { ...options, featureLevel: level } : options);
                window.adapterRequests.push(adapter ? {
                    vendor: adapter.info.vendor, architecture: adapter.info.architecture,
                    description: adapter.info.description, isFallbackAdapter: adapter.info.isFallbackAdapter,
                    core: adapter.features.has("core-features-and-limits"),
                } : null);
                return adapter;
            };
        }, featureLevel);
        await page.goto("http://127.0.0.1:" + server.address().port);
        const record = receipt.attempts[backend] = {};
        try {
            record.initial = await page.evaluate(async selected => {
                const viewer = await molstar.Viewer.create("app", {
                    graphicsBackend: selected, layoutShowControls: false, layoutIsExpanded: false,
                    layoutShowLog: false, layoutShowSequence: false, pickScale: 1, transparency: "blended",
                });
                const plugin = viewer.plugin;
                await Promise.race([plugin.canvas3dInitialized, new Promise((_, reject) =>
                    setTimeout(() => reject(Error("Mol* canvas init timed out")), 12000))]);
                const canvas = plugin.canvas3d;
                const builders = plugin.builders.structure;
                const raw = await plugin.builders.data.rawData({ data: await (await fetch("/181L.pdb")).text() });
                const trajectory = await builders.parseTrajectory(raw, "pdb");
                const model = await builders.createModel(trajectory, { modelIndex: 0 });
                const structure = await builders.createStructure(model, { name: "model", params: {} });
                const component = await builders.tryCreateComponentStatic(structure, "all");
                const molecular = molstar.lib.structure;
                const lociApi = molecular.StructureElement.Loci;
                const prop = molecular.StructureProperties;
                const graph = plugin.state.data;
                const changes = [];
                canvas.contextChanged.subscribe(({ reason, dropped }) => changes.push({ reason, dropped: dropped.length }));
                const add = async (type, typeParams = {}) => builders.representation.addRepresentation(component, {
                    type, typeParams, color: "element-symbol",
                });
                const rep = await add("ball-and-stick", { sizeFactor: 0.22, tryUseImpostor: false });
                const hardware = () => canvas.graphics.device ? {
                    name: "webgpu", vendor: canvas.graphics.device.adapterInfo.vendor,
                    description: canvas.graphics.device.adapterInfo.description,
                } : {
                    name: canvas.graphics.isWebGL2 ? "webgl2" : "webgl1",
                    description: canvas.graphics.gl.getParameter(
                        canvas.graphics.gl.getExtension("WEBGL_debug_renderer_info").UNMASKED_RENDERER_WEBGL),
                };
                const draw = async () => {
                    canvas.commit(true);
                    canvas.requestDraw();
                    await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
                };
                const position = [0, 0, 0];
                const data = structure.cell.obj.data;
                const witnesses = [];
                let witnessComponent, originalLocus;
                for (const unit of data.units) {
                    const location = molecular.StructureElement.Location.create(data, unit);
                    for (const [index, atom] of unit.elements.entries()) {
                        location.element = atom;
                        if (prop.residue.label_seq_id(location) === 10 && prop.atom.label_atom_id(location) === "O") {
                            unit.conformation.position(atom, position);
                            witnesses.push({ xyz: [...position], chain: prop.chain.auth_asym_id(location) });
                            const locus = lociApi(data, [{ unit, indices: Int32Array.of(index) }]);
                            originalLocus = locus;
                            const bundle = molecular.StructureElement.Bundle.fromLoci(locus);
                            witnessComponent = await builders.tryCreateComponentFromExpression(structure,
                                molecular.StructureElement.Bundle.toExpression(bundle), "Asp10-O");
                        }
                    }
                }
                if (witnesses.length !== 1) throw Error("Ambiguous Asp10 O from native 181L");
                const witnessRep = await builders.representation.addRepresentation(witnessComponent, {
                    type: "spacefill", typeParams: { tryUseImpostor: false }, color: "element-symbol",
                });
                const pick = async (point, expected) => {
                    const surface = plugin.canvas3dContext.canvas;
                    const projected = [0, 0, 0, 0];
                    canvas.camera.project(projected, point);
                    const x = projected[0] * surface.clientWidth / surface.width;
                    const y = (surface.height - projected[1]) * surface.clientHeight / surface.height;
                    for (const [dx, dy] of [[0, 0], [3, 0], [-3, 0], [0, 3], [0, -3]]) {
                        const read = canvas.asyncIdentify([x + dx, y + dy]);
                        if (!read) continue;
                        let timer;
                        const expiry = new Promise((_, reject) => {
                            timer = setTimeout(() => reject(Error("Native pick readback timed out.")), 2500);
                        });
                        const raw = await Promise.race([read.wait(), expiry]).finally(() => clearTimeout(timer));
                        const loci = canvas.getLoci(raw?.id).loci;
                        if (loci.kind !== "element-loci") continue;
                        const atom = lociApi.getFirstLocation(loci);
                        const identity = {
                            chain: prop.chain.auth_asym_id(atom), residue: prop.residue.auth_seq_id(atom),
                            name: prop.residue.label_comp_id(atom), atom: prop.atom.label_atom_id(atom),
                            atomId: prop.atom.id(atom), model: atom.unit.model.modelNum,
                            sourceIndex: prop.atom.sourceIndex(atom), frame: model.cell.params.values.modelIndex,
                            residueAtoms: lociApi.size(lociApi.extendToWholeResidues(lociApi.remap(loci, data))),
                        };
                        if (!expected || (identity.residue === 10 && identity.atom === "O")) {
                            plugin.managers.structure.selection.fromLoci("set", loci);
                            return identity;
                        }
                    }
                    throw Error(`The projected witness did not return a matching native locus at ${x},${y}`);
                };
                const camera = canvas.camera.getSnapshot();
                const xyz = witnesses[0].xyz;
                canvas.requestCameraReset({ snapshot: {
                    ...camera, mode: "perspective", target: xyz, position: [xyz[0], xyz[1], xyz[2] + 42],
                    up: [0, 1, 0], radius: 30, radiusMax: 36,
                }, durationMs: 0 });
                await draw();
                window.probe = { plugin, canvas, graph, rep, witnessRep, data, originalLocus, add, draw, pick, xyz,
                    hardware, changes };
                return { version: molstar.version, hardware: hardware(), witnesses, requests: window.adapterRequests,
                    backends: plugin.graphicsBackends.map(({ id }) => id) };
            }, backend);
            assert.equal(record.initial.hardware.name, backend, JSON.stringify(record.initial));
            const frame = async stage => {
                const displayed = await page.locator("#app canvas").first().screenshot();
                await writeFile(join(output, `${backend}-${stage}-display.png`), displayed);
                const { reads, cameras } = await page.evaluate(async () => {
                    const { plugin, canvas } = window.probe;
                    const screenshot = plugin.helpers.viewportScreenshot;
                    const captured = [];
                    const poses = [];
                    for (let i = 0; i < 3; i++) {
                        poses.push(canvas.camera.getSnapshot());
                        const uri = await screenshot.getImageDataUri();
                        captured.push(uri);
                        if (i > 0 && uri === captured[i - 1]) break;
                    }
                    return { reads: captured, cameras: poses };
                });
                const prefix = "data:image/png;base64,";
                assert.ok(reads.every(uri => uri.startsWith(prefix)));
                const readbacks = reads.map(uri => Buffer.from(uri.slice(prefix.length), "base64"));
                (record.readbacks ??= {})[stage] = readbacks.map(hash);
                if (comparesSurface) (record.cameras ??= {})[stage] = cameras;
                const png = readbacks.at(-1);
                await writeFile(join(output, `${backend}-${stage}.png`), png);
                if (!png.equals(readbacks.at(-2))) {
                    for (const [index, samples] of readbacks.slice(0, -1).entries()) {
                        await writeFile(join(output, `${backend}-${stage}-read-${index + 1}.png`), samples);
                    }
                }
                if (lane === "vulkan" && study === "live" && (stage === "baseline" || stage === "fallback")) {
                    const comparison = await page.evaluate(async ([screen, native, requireVisible]) => {
                        if (requireVisible && (document.visibilityState !== "visible" || !window.outerWidth || !window.outerHeight)) {
                            throw Error("The Mol* viewport is not visible on a desktop.");
                        }
                        const sample = async (uri) => {
                            const bitmap = await createImageBitmap(await (await fetch(uri)).blob());
                            try {
                                const canvas = document.createElement("canvas");
                                canvas.width = 128;
                                canvas.height = 96;
                                const ctx = canvas.getContext("2d", { willReadFrequently: true });
                                ctx.fillStyle = "white";
                                ctx.fillRect(0, 0, 128, 96);
                                ctx.drawImage(bitmap, 0, 0, 128, 96);
                                return ctx.getImageData(0, 0, 128, 96).data;
                            } finally { bitmap.close(); }
                        };
                        const [a, b] = await Promise.all([sample(screen), sample(native)]);
                        const foreground = (image, index) => [0, 1, 2].some(c => Math.abs(image[index+c] - image[c]) >= 24);
                        let diff = 0, intersection = 0, union = 0;
                        for (let i = 0; i < a.length; i += 4) {
                            for (let c = 0; c < 3; c++) diff += Math.abs(a[i+c] - b[i+c]);
                            const first = foreground(a, i), second = foreground(b, i);
                            intersection += Number(first && second);
                            union += Number(first || second);
                        }
                        return { rgbMeanAbsoluteDifference: diff / (128 * 96 * 3),
                            foregroundOverlap: union ? intersection / union : 0, foregroundPixels: union };
                    }, [prefix + displayed.toString("base64"), prefix + png.toString("base64"), visible]);
                    const matches = comparison.foregroundPixels >= 24 && comparison.foregroundOverlap >= 0.75
                        && comparison.rgbMeanAbsoluteDifference <= 8;
                    (record.presentation ??= {})[stage] = { ...comparison, matches };
                }
                return hash(png);
            };
            if (comparesSurface) {
                record.surface = {};
                for (const variant of ["reference", "surface-with-context", "surface-with-context-pinned",
                    "surface-only", "surface-uniform",
                    "surface-uniform-mesh", "surface-element-again"]) {
                    const state = await page.evaluate(async ({ variant, useGpu }) => {
                        const { canvas, add, graph, rep, witnessRep, draw } = window.probe;
                        const p = window.probe;
                        if (variant === "surface-with-context") {
                            p.extra = await add("molecular-surface", { alpha: 1, resolution: 1.2,
                                ...(useGpu ? {} : { tryUseGpu: false }) });
                        } else if (variant === "surface-with-context-pinned") {
                            const target = [34.67, 12.32, 10];
                            const position = [34.67, 12.32, 94];
                            canvas.camera.setState({ ...canvas.camera.getSnapshot(), target, position, up: [0, 1, 0],
                                radius: 32, radiusMax: 45 }, 0);
                        } else if (variant === "surface-only") {
                            graph.updateCellState(rep.ref, { isHidden: true });
                            graph.updateCellState(witnessRep.ref, { isHidden: true });
                        } else if (variant !== "reference") {
                            await graph.build().to(p.extra).update(old => ({
                                ...old,
                                type: { ...old.type, params: { ...old.type.params,
                                    smoothColors: { name: variant === "surface-uniform-mesh" ? "off" : "auto", params: {} },
                                } },
                                colorTheme: variant === "surface-element-again" ? {
                                    name: "element-symbol", params: {},
                                } : { name: "uniform", params: { value: 0x8f9aab, saturation: 0, lightness: 0 } },
                            })).commit();
                        }
                        await draw();
                        await canvas.graphics.device?.queue.onSubmittedWorkDone();
                        const values = p.extra?.cell.obj.data.repr.renderObjects.map(({ values }) => ({
                            groups: values.uGroupCount?.ref.value, draws: values.drawCount?.ref.value,
                            vertices: values.uVertexCount?.ref.value,
                            color: values.dColorType?.ref.value, alpha: values.alpha?.ref.value,
                        }));
                        return { camera: canvas.camera.getSnapshot(), values };
                    }, { variant, useGpu: study !== "surface-cpu" });
                    record.surface[variant] = { ...state, png: await frame(variant) };
                }
                continue;
            }
            record.frames = { baseline: await frame("baseline") };
            const attemptPick = await page.evaluate(async () => {
                const { pick, xyz, rep, graph, draw } = window.probe;
                graph.updateCellState(rep.ref, { isHidden: true });
                await draw();
                try {
                    return { identity: await pick(xyz, true) };
                } catch (error) {
                    return { error: error.message };
                } finally {
                    graph.updateCellState(rep.ref, { isHidden: false });
                    await draw();
                }
            });
            record.pick = attemptPick.identity;
            record.pickError = attemptPick.error;
            for (const stage of ["representation", "hidden", "translucent", "clip"]) {
                await page.evaluate(async stage => {
                    const p = window.probe;
                    const changeType = (rep, params) => p.graph.build().to(rep).update(old => ({
                        ...old, type: { ...old.type, params: { ...old.type.params, ...params } },
                    }));
                    if (stage === "representation") {
                        p.extra = await p.add("molecular-surface", { alpha: 1, resolution: 1.2 });
                    } else if (stage === "hidden") {
                        p.graph.updateCellState(p.extra.ref, { isHidden: true });
                    } else if (stage === "translucent") {
                        await changeType(p.extra, { alpha: 0.38 }).commit();
                        p.graph.updateCellState(p.extra.ref, { isHidden: false });
                    } else {
                        const clip = { variant: "pixel", objects: [{
                            type: "plane", invert: false, position: p.xyz, rotation: { axis: [1, 0, 0], angle: 0 },
                            scale: [1, 1, 1], transform: [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1],
                        }] };
                        await changeType(p.rep, { clip }).commit();
                        await changeType(p.extra, { clip }).commit();
                    }
                    await p.draw();
                }, stage);
                record.frames[stage] = await frame(stage);
            }
            if (backend === "webgpu") {
                record.fallback = await page.evaluate(async () => {
                    const { canvas, changes, draw, hardware, plugin, xyz, pick, data, originalLocus } = window.probe;
                    // Restore the same witness-only representation and camera clipping before comparison.
                    window.probe.graph.updateCellState(window.probe.extra.ref, { isHidden: true });
                    window.probe.graph.updateCellState(window.probe.rep.ref, { isHidden: true });
                    await draw();
                    const select = plugin.managers.structure.selection;
                    const lociApi = molstar.lib.structure.StructureElement.Loci;
                    select.fromLoci("set", originalLocus, false);
                    const selectedAtomCount = lociApi.size(select.getLoci(data));
                    select.fromLoci("set", lociApi.extendToWholeResidues(originalLocus), false);
                    const selectedResidueCount = lociApi.size(select.getLoci(data));
                    const device = canvas.graphics.device;
                    window.refuseWebGPU = true;
                    device.destroy();
                    const loss = await device.lost;
                    const start = performance.now();
                    let automatic = true;
                    while (hardware().name !== "webgl2") {
                        if (performance.now() - start > 4200) {
                            automatic = false;
                            const webgl2 = plugin.graphicsBackends.filter(candidate => candidate.id === "webgl2");
                            if (!await plugin.setGraphicsBackends(webgl2) || hardware().name !== "webgl2")
                                throw Error(`No WebGL2 recovery (${JSON.stringify({ changes, requests: window.adapterRequests })})`);
                            break;
                        }
                        await new Promise(resolve => requestAnimationFrame(resolve));
                    }
                    await draw();
                    const selection = select.getLoci(data);
                    const retainedSelection = selection.kind === "element-loci"
                        ? molstar.lib.structure.StructureElement.Loci.size(selection) : 0;
                    const after = await pick(xyz, true);
                    return { reason: loss.reason, automatic, after, selectedAtomCount, selectedResidueCount,
                        retainedSelection, hardware: hardware(), changes, requests: window.adapterRequests };
                });
                assert.deepEqual(record.fallback.after, receipt.attempts.webgl2.pick);
                assert.ok(record.fallback.changes.some(({ reason }) => reason ===
                    (record.fallback.automatic ? "fallback" : "switch")));
                assert.equal(record.fallback.selectedAtomCount, 1);
                assert.equal(record.fallback.selectedResidueCount, record.fallback.after.residueAtoms);
                assert.equal(record.fallback.retainedSelection, record.fallback.selectedResidueCount);
                if (lane === "vulkan") {
                    // The single isolated oxygen used for exact picking is too small for a presentation check.
                    await page.evaluate(async () => {
                        const { graph, rep, draw } = window.probe;
                        graph.updateCellState(rep.ref, { isHidden: false });
                        await draw();
                    });
                }
                record.frames.fallback = await frame("fallback");
            }
            assert.equal(new Set(Object.values(record.frames)).size, Object.keys(record.frames).length,
                "Live edits must change every native image");
        } catch (error) {
            record.error = String(error);
        } finally {
            await page.close();
        }
    }
    if (receipt.attempts.webgl2.pick && receipt.attempts.webgpu.pick) {
        assert.deepEqual(receipt.attempts.webgl2.pick, receipt.attempts.webgpu.pick);
    }
    if (visible) {
        const gl = receipt.attempts.webgl2, gpu = receipt.attempts.webgpu;
        for (const image of [gl.presentation?.baseline, gpu.presentation?.baseline, gpu.presentation?.fallback]) {
            assert.ok(image?.matches, `The presented image disagrees with native readback: ${JSON.stringify(image)}`);
        }
        assert.ok(gpu.fallback?.automatic && gpu.fallback.changes.some(
            ({ reason, dropped }) => reason === "fallback" && dropped === 0));
    }
    if (comparesSurface) {
        const stage = "surface-with-context-pinned";
        const gl = receipt.attempts.webgl2, gpu = receipt.attempts.webgpu;
        assert.deepEqual(gl.surface[stage].values, gpu.surface[stage].values);
        const camera = gl.cameras[stage][0];
        for (const trial of [gl, gpu]) {
            for (const pose of trial.cameras[stage]) {
                for (const key of ["position", "target", "up", "fov", "mode"]) assert.deepEqual(pose[key], camera[key]);
            }
            assert.equal(new Set(trial.readbacks[stage]).size, 1, "Pinned camera did not produce repeatable images");
        }
    }
} finally {
    await browser?.close();
    await new Promise(resolve => server.close(resolve));
    await writeFile(join(output, `molstar-${lane}.json`), JSON.stringify(receipt, null, 2) + "\n");
}
assert.ok(!Object.values(receipt.attempts).some(attempt => attempt.error || attempt.pickError),
    JSON.stringify(receipt.attempts, null, 2));
