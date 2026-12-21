/** Native atom and residue picks across real nonconsecutive pentalanine conformers. */
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFile, writeFile } from "node:fs/promises";
import { createServer } from "node:http";
import { join } from "node:path";
import { chromium } from "playwright";

const [bundle, packetPath, output] = process.argv.slice(2);
assert.ok(bundle && packetPath && output);
const digest = bytes => createHash("sha256").update(bytes).digest("hex");
const packetBytes = await readFile(packetPath);
const packet = JSON.parse(packetBytes);
assert.deepEqual(packet.source_structures, [8, 3, 0]);
assert.equal(packet.atoms.length, 62);
const witnessIndex = 8;
assert.deepEqual(packet.atoms[witnessIndex], ["CA", "C", "ALA", "2"]);
const models = packet.coordinates_angstrom.map((coords, frame) => {
    const lines = [`MODEL     ${String(frame + 1).padStart(4)}`];
    for (let index = 0; index < coords.length; index++) {
        const [name, element, residue, number] = packet.atoms[index];
        const xyz = coords[index].map(value => value.toFixed(3).padStart(8)).join("");
        lines.push(`ATOM  ${String(index + 1).padStart(5)} ${` ${name}`.padEnd(4)} ${residue} A`
            + `${String(number).padStart(4)}    ${xyz}  1.00  0.00          ${element.padStart(2)}`);
    }
    return [...lines, "ENDMDL"].join("\n");
});
const trajectory = models.join("\n") + "\nEND\n";

const files = {
    "/molstar.js": [await readFile(join(bundle, "molstar.js")), "text/javascript"],
    "/molstar.css": [await readFile(join(bundle, "molstar.css")), "text/css"],
    "/pentalanine.pdb": [Buffer.from(trajectory), "text/plain"],
};
const server = createServer(({ url }, response) => {
    if (url === "/") {
        response.setHeader("Content-Type", "text/html");
        response.end('<link rel="stylesheet" href="/molstar.css"><style>#app{position:absolute;inset:0}</style>'
            + '<div id="app"></div><script src="/molstar.js"></script>');
    } else if (files[url]) {
        response.setHeader("Content-Type", files[url][1]);
        response.end(files[url][0]);
    } else {
        response.writeHead(204).end();
    }
});
await new Promise(resolve => server.listen(0, "127.0.0.1", resolve));
const report = { packet: digest(packetBytes), session: packet.session_sha256,
    inputs: Object.fromEntries(Object.entries(files).map(([name, [bytes]]) => [name, digest(bytes)])),
    sourceStructures: packet.source_structures, backends: {} };
let browser;
try {
    browser = await chromium.launch({
        executablePath: process.env.PW_CHROMIUM_BIN || "/usr/bin/google-chrome",
        args: ["--enable-unsafe-webgpu", "--enable-gpu", "--use-gl=angle", "--use-angle=gl-egl",
            "--enable-features=Vulkan", "--use-webgpu-adapter=vulkan", "--disable-vulkan-surface",
            "--disable-software-rasterizer"],
    });
    report.browser = browser.version();
    for (const backend of ["webgl2", "webgpu"]) {
        const page = await browser.newPage({ viewport: { width: 800, height: 600 } });
        try {
            await page.addInitScript(() => {
                const gpu = navigator.gpu;
                const native = gpu.requestAdapter.bind(gpu);
                gpu.requestAdapter = options => window.rejectReplacementDevice ? Promise.resolve(null) : native(options);
            });
            await page.goto("http://127.0.0.1:" + server.address().port);
            report.backends[backend] = await page.evaluate(async ({ backend, sourceStructures, points }) => {
                const viewer = await molstar.Viewer.create("app", {
                    graphicsBackend: backend, layoutShowControls: false, layoutIsExpanded: false,
                    layoutShowLog: false, layoutShowSequence: false, pickScale: 1, transparency: "blended",
                });
                const plugin = viewer.plugin;
                await Promise.race([plugin.canvas3dInitialized, new Promise((_, reject) =>
                    setTimeout(() => reject(Error("Missing native canvas")), 12000))]);
                const canvas = plugin.canvas3d;
                const builders = plugin.builders.structure;
                const raw = await plugin.builders.data.rawData({ data: await (await fetch("/pentalanine.pdb")).text() });
                const trajectory = await builders.parseTrajectory(raw, "pdb");
                const model = await builders.createModel(trajectory, { modelIndex: 0 });
                const structure = await builders.createStructure(model, { name: "model", params: {} });
                const graph = plugin.state.data;
                const all = await builders.tryCreateComponentStatic(structure, "all");
                const context = await builders.representation.addRepresentation(all, {
                    type: "ball-and-stick", typeParams: { sizeFactor: 0.22, tryUseImpostor: false }, color: "element-symbol",
                });
                const { StructureElement, StructureProperties: props } = molstar.lib.structure;
                const { Loci, Location, Bundle } = StructureElement;
                const selection = plugin.managers.structure.selection;
                const owner = () => canvas.graphics.device ? {
                    backend: "webgpu", vendor: canvas.graphics.device.adapterInfo.vendor,
                    architecture: canvas.graphics.device.adapterInfo.architecture,
                    core: canvas.graphics.device.features.has("core-features-and-limits"),
                } : { backend: canvas.graphics.isWebGL2 ? "webgl2" : "webgl1",
                    renderer: canvas.graphics.gl.getParameter(
                        canvas.graphics.gl.getExtension("WEBGL_debug_renderer_info").UNMASKED_RENDERER_WEBGL) };

                let witness;
                const changes = [];
                canvas.contextChanged.subscribe(({ reason, dropped }) => changes.push([reason, dropped.length]));
                const draw = async () => {
                    canvas.commit(true);
                    canvas.requestDraw();
                    await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
                };
                const seek = async frame => {
                    if (witness) await graph.build().delete(witness.ref).commit();
                    await graph.build().to(model).update({ modelIndex: frame }).commit();
                    const data = structure.cell.obj.data;
                    const unit = data.units.find(unit => unit.elements.includes(8));
                    const local = unit.elements.indexOf(8);
                    const atom = Location.create(data, unit, 8);
                    const xyz = unit.conformation.position(atom.element, [0, 0, 0]);
                    if (points[frame].some((component, i) => Math.abs(component - xyz[i]) > 0.00051)) {
                        throw Error(`Frame ${frame} retained stale coordinates: ${xyz}`);
                    }
                    const bundle = Bundle.fromLoci(Loci(data, [{ unit, indices: Int32Array.of(local) }]));
                    witness = await builders.tryCreateComponentFromExpression(structure, Bundle.toExpression(bundle),
                        "Ala2-CA");
                    if (!witness?.cell?.obj?.data.elementCount) throw Error("Empty scripted witness component");
                    await builders.representation.addRepresentation(witness, {
                        type: "spacefill", typeParams: { tryUseImpostor: false }, color: "element-symbol",
                    });
                    graph.updateCellState(context.ref, { isHidden: true });
                    await draw();
                    canvas.camera.setState({
                        ...canvas.camera.getSnapshot(), mode: "perspective", target: xyz,
                        position: [xyz[0], xyz[1], xyz[2] + 14], up: [0, 1, 0], radius: 8, radiusMax: 12,
                    }, 0);
                    await draw();
                    return xyz;
                };
                const pick = async (requestedFrame, xyz) => {
                    const data = structure.cell.obj.data;
                    const target = canvas.camera.project([0, 0, 0, 0], xyz);
                    const surface = plugin.canvas3dContext.canvas;
                    const xy = [target[0] * surface.clientWidth / surface.width,
                        (surface.height - target[1]) * surface.clientHeight / surface.height];
                    let loci;
                    for (const [dx, dy] of [[0, 0], [2, 0], [-2, 0], [0, 2], [0, -2]]) {
                        const raw = await canvas.asyncIdentify([xy[0] + dx, xy[1] + dy])?.wait();
                        loci = canvas.getLoci(raw?.id).loci;
                        if (loci.kind === "element-loci") break;
                    }
                    if (loci?.kind !== "element-loci")
                        throw Error(`Empty native locus in frame ${requestedFrame} at ${xy}; active ${canvas.reprCount.value}; `
                            + JSON.stringify(canvas.camera.getSnapshot()));
                    const atom = Loci.getFirstLocation(loci);
                    const root = Loci.remap(loci, data);
                    const residue = Loci.extendToWholeResidues(root);
                    selection.fromLoci("set", root, false);
                    const atomCount = Loci.size(selection.getLoci(data));
                    selection.fromLoci("set", residue, false);
                    return { frame: model.cell.params.values.modelIndex, source: sourceStructures[requestedFrame],
                        model: atom.unit.model.modelNum, atom: props.atom.label_atom_id(atom),
                        serial: props.atom.id(atom), residue: props.residue.auth_seq_id(atom),
                        chain: props.chain.auth_asym_id(atom), xyz,
                        atomCount, residueCount: Loci.size(selection.getLoci(data)) };
                };
                const initial = owner();
                async function at(frame) { return pick(frame, await seek(frame)); }
                const picks = [];
                for (const frame of [0, 2, 1, 2]) picks.push(await at(frame));
                let recovery = null;
                if (backend === "webgpu") {
                    const device = canvas.graphics.device;
                    window.rejectReplacementDevice = true;
                    device.destroy();
                    const loss = await device.lost;
                    const start = performance.now();
                    while (owner().backend !== "webgl2") {
                        if (performance.now() - start > 10000) throw Error("No WebGL2 fallback");
                        await new Promise(resolve => requestAnimationFrame(resolve));
                    }
                    await draw();
                    const retained = Loci.size(selection.getLoci(structure.cell.obj.data));
                    recovery = { reason: loss.reason, changes, retained, owner: owner(),
                        withoutSeek: await pick(2, picks.at(-1).xyz), afterSeek: await at(1) };
                }
                return { initial, picks, recovery };
            }, { backend, sourceStructures: packet.source_structures,
                points: packet.coordinates_angstrom.map(coords => coords[witnessIndex]) });
        } finally {
            await page.close();
        }
    }
    const gl = report.backends.webgl2, gpu = report.backends.webgpu;
    assert.match(gl.initial.renderer, /NVIDIA/);
    assert.equal(gpu.initial.vendor, "nvidia");
    assert.equal(gpu.initial.core, true);
    assert.deepEqual(gl.picks, gpu.picks);
    for (const [pick, frame] of gl.picks.map((pick, index) => [pick, [0, 2, 1, 2][index]])) {
        assert.deepEqual([pick.frame, pick.source, pick.model, pick.chain, pick.residue, pick.atom, pick.serial,
            pick.atomCount, pick.residueCount], [frame, packet.source_structures[frame], frame + 1, "A", 2, "CA", 9, 1, 10]);
    }
    assert.equal(gpu.recovery.reason, "destroyed");
    assert.deepEqual(gpu.recovery.changes, [["fallback", 0]]);
    assert.equal(gpu.recovery.retained, 10);
    assert.deepEqual(gpu.recovery.withoutSeek, gl.picks[3]);
    assert.deepEqual(gpu.recovery.afterSeek, gl.picks[2]);
} catch (error) {
    report.error = String(error);
    throw error;
} finally {
    await browser?.close();
    await new Promise(resolve => server.close(resolve));
    await writeFile(output, JSON.stringify(report, null, 2) + "\n");
}
