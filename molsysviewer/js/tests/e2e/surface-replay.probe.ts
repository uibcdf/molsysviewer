/** Opt-in replay of digest-checked 181L and TIM inputs, outside the CI checkout. */
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import type { Page } from "playwright";
import { chromium } from "./e2e-browser";
import { runWallBaseline } from "../perf/wall-baseline";
import { runWallPrint } from "../perf/wall-print";
import { runScalarPrint } from "../perf/tctim-scalar";
import { runLightingTrial } from "../perf/surface-lighting";
import { withFixtureWorkspace, fixtureEnvironment } from "./fixture-workspace";

const dir = dirname(fileURLToPath(import.meta.url));
if (!process.argv[2]) throw new Error("Pass the MolSysViewer local_data directory");
const loadScenes = () => withFixtureWorkspace("surface-replay", async workspace => {
    const output = resolve(workspace, "scenes.json");
    execFileSync(process.env.PYTHON ?? "python", [
        "-B", resolve(dir, "surface-replay-fixture.py"), resolve(process.argv[2]), output,
    ], { env: fixtureEnvironment(workspace), timeout: 120000 });
    return JSON.parse(readFileSync(output, "utf8"));
});

async function mount(page: Page, scene: any, width = 1000, height = 750) {
    await page.goto("about:blank");
    await page.setContent(`<body style="margin:0"><div id="root" style="position:relative;width:${width}px;height:${height}px"></div>`);
    await page.addScriptTag({ path: resolve(dir, "harness.bundle.js") });
    await page.evaluate(async () => {
        const w = window as any;
        w.events = [];
        document.addEventListener("pointerdown", () => { w.pickStarted = performance.now(); }, true);
        w.c = await w.Harness.createController("root", undefined, (e: any) => {
            if (e.event === "interaction_click" && e.kind === "shape" && w.pickStarted != null) {
                w.pickMs = performance.now() - w.pickStarted;
            }
            w.events.push(e);
        });
    });
    await applyMessages(page, scene.messages, scene.camera);
}

async function applyMessages(page: Page, messages: unknown[], camera: Record<string, number[]>) {
    await page.evaluate(async messages => {
        const w = window as any, c = w.c;
        w.events.length = 0;
        for (const msg of messages) await c.handleMessage(msg, { throwOnError: true });
        await new Promise<void>((done, reject) => {
            const canvas = c.plugin.canvas3d;
            const timer = setTimeout(() => { sub.unsubscribe(); reject(new Error("Draw timed out")); }, 15000);
            let initial = true;
            const sub = canvas.didDraw.subscribe(() => {
                if (!initial) { clearTimeout(timer); sub.unsubscribe(); done(); }
            });
            initial = false;
            canvas.requestDraw();
        });
    }, messages);
    const actual = await page.evaluate(() => (window as any).c.getCameraSnapshot());
    for (const key of ["position", "target", "up"]) {
        assert.deepEqual(actual[key], camera[key], key);
    }
}

async function pocket(page: Page, mode: string, scene: any) {
    const { tag, atoms, region } = scene;
    const result = await page.evaluate(({ tag, region, publication }) => {
        const w = window as any, c = w.c, h = w.Harness;
        const data = (ref: string) => c.plugin.state.data.cells.get(ref)?.obj?.data;
        const source = (u: any, i: number) => u.model.atomicHierarchy.atomSourceIndex.value(i);
        const lining = data(c.state.regionIndex.get(region).component).units.flatMap((unit: any) =>
            Array.from(unit.elements, (element: any) => source(unit, element)));
        const labels = publication ? c.annotations.getSpec("lining").atom_indices : h.inspectTaggedRefs(c, "annotation", "lining").flatMap(({ ref }: any) =>
            data(ref)?.repr?.getAllLoci().flatMap(({ shape }: any) => shape.sourceData.infos.flatMap(({ loci }: any) =>
                loci.elements.flatMap(({ unit, indices }: any) => Array.from({ length: h.OrderedSet.size(indices) },
                    (_, i) => source(unit, unit.elements[h.OrderedSet.getAt(indices, i)]))))) ?? []);
        const overlay = document.querySelector<HTMLElement>("[data-molsysviewer-legend]")!;
        const legend = overlay.offsetWidth && Array.from(overlay.children, row => ({
            label: row.lastElementChild!.textContent, rgb: getComputedStyle(row.firstElementChild!).backgroundColor,
        }));
        let hit: any;
        const layers = h.inspectTaggedRefs(c, "shape", tag).map(({ ref }: any) => {
            const { repr } = data(ref);
            const { shape } = repr.getAllLoci()[0];
            const geometry = shape.geometry, mesh = geometry.kind === "mesh";
            const obj = repr.renderObjects[0], values = obj.values;
            const coords = (mesh ? geometry.vertexBuffer : geometry.startBuffer).ref.value;
            const count = mesh ? geometry.vertexCount : geometry.lineCount * 4;
            for (let i = 0; i < count && !hit; i += Math.max(1, Math.floor(count / 500))) {
                const pick = h.pickScenePosition(c, Array.from(coords.slice(i * 3, i * 3 + 3)));
                if (pick.owner?.tag === tag && document.elementFromPoint(pick.point.x, pick.point.y)?.tagName === "CANVAS") hit = pick;
            }
            return { kind: geometry.kind, visible: obj.state.visible, alpha: obj.state.alphaFactor,
                spacing: geometry.meta?.resolution, size: shape.getSize(0, 0),
                color: shape.getColor(0, 0), count, clips: values.dClipObjectCount.ref.value,
                rotations: Array.from(values.uClipObjectRotation.ref.value), points: Array.from(values.uClipObjectPosition.ref.value) };
        });
        return { lining, labels, legend, layers, hit };
    }, { tag, region, publication: !!scene.section });
    assert.deepEqual(result.lining.sort((a: number, b: number) => a - b), atoms);
    assert.deepEqual(result.labels, [atoms[0]]);
    assert.deepEqual(result.legend, scene.legend.map(({ label, color }: any) => ({
        label, rgb: `rgb(${color >> 16}, ${color >> 8 & 255}, ${color & 255})`,
    })));
    assert.deepEqual(result.layers.map((v: any) => v.alpha), scene.alphas ?? (mode === "levels" ? [0.45, 0.6] : [0.45]));
    for (const [i, layer] of result.layers.entries()) {
        assert.equal(layer.kind, mode === "wireframe" || (scene.redrawn && mode === "levels") ? "lines" : "mesh");
        if (scene.redrawn && mode === "levels") assert.equal(layer.size, 1.5);
        if (scene.redrawn && mode === "wall") assert.equal(layer.spacing, 0.75);
        assert.ok(layer.visible && layer.count > 0);
        assert.equal(layer.color, scene.legend[i].color);
        assert.equal(layer.clips, mode === "wall" ? 2 : 0);
    }
    if (mode === "wall") checkMouths(scene, result.layers[0]);
    if (scene.redrawn) await checkStructuralSection(page, mode, scene);
    assert.ok(result.hit, `No visible ${mode} hit`);
    const { x, y } = result.hit.point;
    await page.mouse.click(x, y);
    const click = await page.waitForFunction(tag => (window as any).events.find((e: any) =>
        e.event === "interaction_click" && e.kind === "shape" && e.tag === tag), tag, { timeout: 5000 });
    const event = await click.jsonValue();
    assert.deepEqual(event.atom_indices, mode === "wall" ? atoms : []);
    console.log(JSON.stringify({ mode, edited: !!scene.alphas, redrawn: !!scene.redrawn, sha256: scene.sha256, camera: scene.camera, tag, lining: atoms.length, labels: result.labels,
        legend: result.legend, layers: result.layers, picked: event.shape_name, pickedAtoms: event.atom_indices.length }));
    return result.layers;
}

// Verify the cut on the rendered structure independently of the pocket's own clips.
async function checkStructuralSection(page: Page, mode: string, scene: any) {
    const xyz = scene.messages.find((m: any) => m.op === "load_molsys_payload").payload.structures[0].coordinates;
    const points: number[][] = mode === "wall" ? scene.atoms.map((i: number) => xyz[i])
        : scene.messages.find((m: any) => m.op === "add_pocket_blob" && m.options.tag === scene.tag).options.centers;
    const center = [0, 1, 2].map(k => points.reduce((sum, point) => sum + point[k], 0) / points.length);
    const delta = scene.camera.position.map((v: number, i: number) => v - scene.camera.target[i]);
    const expected = scene.section ?? { point: center.map(x => x / 10),
        normal: delta.map((x: number) => x / Math.hypot(...delta)), invert: false };
    if (scene.section) {
        assert.equal(expected.tag, "open-channel");
        assert.deepEqual(scene.messages.find((m: any) => m.op === "set_sections").sections, [expected]);
    }
    const clips = await page.evaluate(() => {
        const component = (window as any).c.plugin.managers.structure.component;
        return component.currentStructures.flatMap((s: any) => s.components.flatMap((c: any) =>
            c.representations.flatMap((r: any) => r.cell.obj.data.repr.renderObjects
                .filter((obj: any) => obj.state.visible && obj.values.drawCount.ref.value)
                .map(({ values }: any) => ({
                    count: values.dClipObjectCount.ref.value,
                    point: Array.from(values.uClipObjectPosition.ref.value),
                    rotation: Array.from(values.uClipObjectRotation.ref.value),
                    invert: values.uClipObjectInvert.ref.value[0],
                })))));
    });
    assert.ok(clips.length > 0, "No visible structure to cut");
    for (const clip of clips) {
        assert.equal(clip.count, 1);
        assert.equal(Boolean(clip.invert), expected.invert);
        const [x, y, z, w] = clip.rotation;
        const normal = [2 * (x * y - z * w), 1 - 2 * (x * x + z * z), 2 * (y * z + x * w)];
        for (let j = 0; j < 3; j++) {
            assert.ok(Math.abs(clip.point[j] - expected.point[j] * 10) < 1e-4);
            assert.ok(Math.abs(normal[j] - expected.normal[j]) < 1e-5);
        }
    }
    console.log(JSON.stringify({ mode, center, structuralObjects: clips.length }));
}

// Decode the actual clip uniforms independently of the production axis-angle code.
function checkMouths(scene: any, layer: any) {
    const xyz = scene.messages.find((m: any) => m.op === "load_molsys_payload").payload.structures[0].coordinates;
    const centroid = (indices: number[]) => [0, 1, 2].map(k =>
        indices.reduce((sum, index) => sum + xyz[index][k], 0) / indices.length);
    const center = centroid(scene.atoms);
    for (const [i, mouth] of scene.mouths.entries()) {
        const point = centroid(mouth);
        const delta = point.map((v, j) => v - center[j]);
        const [x, y, z, w] = layer.rotations.slice(4 * i, 4 * i + 4);
        const normal = [2 * (x * y - z * w), 1 - 2 * (x * x + z * z), 2 * (y * z + x * w)];
        for (let j = 0; j < 3; j++) {
            assert.ok(Math.abs(layer.points[3 * i + j] - point[j]) < 1e-4);
            assert.ok(Math.abs(normal[j] - delta[j] / Math.hypot(...delta)) < 1e-5);
        }
    }
}

async function comparison(page: Page, scene: any) {
    await page.waitForFunction(() => {
        const c = (window as any).c, pane = c.comparison.pane;
        return pane?.didDraw.value > 0 && pane.webgl === c.plugin.canvas3d.webgl &&
            pane.reprCount.value > 0 && c.plugin.canvas3d.reprCount.value > 0;
    });
    const rightCamera = await page.evaluate(() => (window as any).c.comparison.pane.camera.getSnapshot());
    for (const key of ["position", "target", "up"]) assert.deepEqual(rightCamera[key], scene.camera[key]);
    const hits = [];
    for (const mapped of [true, false]) {
        const hit = await page.evaluate(({ mapped, pairs }) => {
            const w = window as any, c = w.c, pane = c.comparison.pane;
            const { OrderedSet } = w.Harness;
            const rect = c.plugin.canvas3dContext.canvas.getBoundingClientRect();
            const source = (u: any, i: number) => u.model.atomicHierarchy.atomSourceIndex.value(i);
            const right = new Set(pairs.map((p: number[]) => p[1]));
            for (const unit of c.comparison.structure.units) for (const element of unit.elements) {
                if (right.has(source(unit, element)) !== mapped) continue;
                const xyz = unit.conformation.position(element, [0, 0, 0]);
                const pixel = pane.camera.project([0, 0, 0, 0], xyz);
                const x = Math.floor(pixel[0] / pane.input.pixelRatio), y = Math.floor(rect.height - pixel[1] / pane.input.pixelRatio);
                if (x <= rect.width / 2 || document.elementFromPoint(rect.left + x, rect.top + y)?.tagName !== "CANVAS") continue;
                const loci = pane.getLoci(pane.identify([x, y])?.id).loci;
                if (loci.kind !== "element-loci") continue;
                const indices = loci.elements.flatMap(({ unit, indices }: any) =>
                    Array.from({ length: OrderedSet.size(indices) }, (_, i) => source(unit, unit.elements[OrderedSet.getAt(indices, i)])));
                const expected = pairs.filter((p: number[]) => indices.includes(p[1])).map((p: number[]) => p[0]);
                if (indices.length && expected.length === Number(mapped)) {
                    return { x: rect.left + x, y: rect.top + y, indices, expected, start: w.events.length };
                }
            }
        }, { mapped, pairs: scene.pairs });
        assert.ok(hit, `Missing reference pick (mapped=${mapped})`);
        await page.mouse.click(hit.x, hit.y);
        const status = `${hit.indices.length} picked · ${hit.expected.length} paired`;
        await page.waitForFunction(expected => (window as any).c.groupPanel.viewportPanel.referencePick === expected, status, { timeout: 5000 });
        const changes = await page.evaluate(start => (window as any).events.slice(start)
            .filter((e: any) => e.event === "interaction_active_selection_changed" || e.event === "interaction_click")
            .map((e: any) => e.atom_indices), hit.start);
        assert.deepEqual(changes, mapped ? [hit.expected] : []);
        hits.push({ reference: hit.indices, primary: hit.expected });
    }
    console.log(JSON.stringify({ mode: "comparison", sha256: scene.sha256, pairs: scene.pairs.length, hits }));
}

if (process.argv[2] === "--scalar" || process.argv[2] === "--scalar-illustration") {
    await runScalarPrint(resolve(process.argv[3]), resolve(process.argv[4]), mount, process.argv[2] === "--scalar-illustration");
} else if (process.argv[2] === "--print") {
    await runWallPrint(resolve(process.argv[3]), resolve(process.argv[4]), process.argv[5], mount, pocket);
} else if (process.argv[2] === "--baseline") {
    await runWallBaseline(resolve(process.argv[3]), mount, pocket, process.argv[4]);
} else if (process.argv[3] === "--lighting") {
    assert.ok(process.argv[4], "Pass a new directory for lighting evidence");
    await runLightingTrial(await loadScenes(), mount, pocket, resolve(process.argv[4]), process.argv[5]);
} else {
    await replay();
}

async function replay() {
    const scenes = await loadScenes();
    const browser = await chromium.launch();
    try {
        const page = await browser.newPage({ viewport: { width: 1100, height: 830 } });
        const errors: string[] = [];
        page.on("pageerror", err => errors.push(String(err)));
        page.on("console", msg => { if (msg.type() === "error") errors.push(msg.text()); });
        console.log(JSON.stringify({ browser: browser.version() }));
        for (const mode of ["solid", "wireframe", "levels", "wall", "comparison"]) {
            console.log(mode);
            const scene = scenes[mode];
            await mount(page, scene);
            if (mode === "comparison") await comparison(page, scene);
            else {
                await pocket(page, mode, scene);
                if (scene.edit) {
                    const { messages, legend, alphas, redraw, reopened } = scene.edit;
                    await applyMessages(page, messages, scene.camera);
                    const styled = await pocket(page, mode, { ...scene, legend, alphas });
                    const changed = { ...scene, legend, alphas, redrawn: true };
                    await applyMessages(page, redraw, scene.camera);
                    const live = await pocket(page, mode, changed);
                    assert.notEqual(live[0].count, styled[0].count);
                    await page.evaluate(() => (window as any).c.dispose());
                    await mount(page, { ...changed, messages: reopened });
                    assert.deepEqual(await pocket(page, mode, changed), live);
                }
            }
            await page.evaluate(() => (window as any).c.dispose());
            assert.deepEqual(errors, []);
        }
    } finally {
        await browser.close();
    }
}
