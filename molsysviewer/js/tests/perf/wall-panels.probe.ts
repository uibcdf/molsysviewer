/** Fixed 181L overview and detail. Both render on the same disposable Mol* canvas. */
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFileSync, writeFileSync } from "node:fs";
import { resolve } from "node:path";
import { chromium, type Page } from "playwright";
import { decode } from "../e2e/studio-image-tools";
import { gallerySites } from "./wall-gallery";
import { illustrated } from "./wall-illustration";

const output = resolve(process.argv[2]);
const layers = process.argv[3] === "--layers";
const illustration = layers && process.argv[4] === "--illustration";
const scene = JSON.parse(readFileSync(resolve(output, "fixture.json"), "utf8"));
type Panel = {
    id: string; crop: string; bounds: number[]; options: Record<string, unknown>;
    camera: Record<string, unknown>; frame: number; composition: Record<string, unknown>; rgba_sha256: string;
};
type Run = {
    id: string; renderMs: number; totalMs: number; firstRadius: number; clips: (number | boolean)[][]; png: string;
};
const save = (name: string, uri: string) => {
    const bytes = Buffer.from(uri.split(",")[1], "base64");
    writeFileSync(resolve(output, name + ".png"), bytes);
    return createHash("sha256").update(bytes).digest("hex");
};

/** Separate native passes for the vector proof. The regular sheet remains the annotated control. */
async function renderLayer(page: Page, index: number, ppi: number, state: unknown, control?: "off" | "restored") {
    const result = await page.evaluate(async ({ scene, index, ppi, unfiltered }) => {
        const w = window as any, c = w.c, cv = c.plugin.canvas3d;
        const camera = scene.cameras[index], density = ppi / 100;
        const width = 800 * density, height = 600 * density;
        const repr = (kind: string, tag: string) => {
            const rows = w.Harness.inspectTaggedRefs(c, kind, tag);
            if (rows.length !== 1) throw new Error("Ambiguous print object: " + tag);
            return c.plugin.state.data.cells.get(rows[0].ref).obj.data.repr;
        };
        const graphics = [repr("shape", "__msv_sgizmo_" + scene.section.tag),
            ...["lining", "mouth-1", "mouth-2"].map(tag => repr("annotation", tag))];
        const check = (visible: boolean) => {
            if (graphics.some(r => r.state.visible !== visible || r.renderObjects.some((o: any) => o.state.visible !== visible))) {
                throw new Error("Unexpected section or label visibility");
            }
        };
        check(true);
        let actual = null, masked: unknown, uri: string;
        let art: unknown;
        const started = performance.now();
        try {
            for (const r of graphics) r.setState({ visible: false });
            check(false);
            uri = await c.getImageDataUri({ width, height, scale: 1, transparent: true, cameraSnapshot: camera,
                preset: scene.options.preset, illumination: scene.options.illumination,
                ...(w.artReceipt && { onIlluminationProgress: (n: number) => {
                    if (n === scene.options.illumination.iterations) art = w.artReceipt();
                } }),
                onIllumination: (v: unknown) => { actual = v; } });
            if (w.artReceipt && !art) throw new Error("Missing illustration receipt");
            if (typeof uri !== "string") throw new Error(JSON.stringify(uri));
            check(false);
            masked = w.snapshot();
        } finally {
            for (const r of graphics) r.setState({ visible: true });
            check(true);
        }
        const ms = performance.now() - started;
        const pass = c.plugin.helpers.viewportScreenshot.imagePass;
        const filter = pass.props.postprocessing.antialiasing.name;
        if (unfiltered && filter !== "off") throw new Error("Edge control retained " + filter);
        if (pass.width !== width || pass.height !== height || pass.props.illumination.enabled) {
            throw new Error("Wrong native pass size or illumination recovery");
        }
        const xyz = scene.messages.find((m: any) => m.op === "load_molsys_payload").payload.structures[0].coordinates;
        const anchors = [[82], ...scene.mouths].map((indices: number[]) => {
            const center = [0, 1, 2].map(k => indices.reduce((s, i) => s + xyz[i][k], 0) / indices.length);
            return pass._camera.project([], center).slice(0, 2);
        });
        const pose = Object.fromEntries(Object.keys(camera).map(k => [k, pass._camera.state[k]]));
        const mesh = repr("shape", scene.tag).getAllLoci()[0].shape.geometry;
        const vertices = mesh.vertexBuffer.ref.value;
        let margin = Infinity;
        for (let offset = 0; offset < mesh.vertexCount * 3; offset += 3) {
            const [x, y, z, w] = pass._camera.project([], vertices.subarray(offset, offset + 3));
            if (!(z > 0 && z < 1 && w > 0)) throw new Error("Wall outside the image frustum");
            margin = Math.min(margin, x, width - x, y, height - y);
        }
        if (!(margin > 16 * density && Number.isFinite(margin))) throw new Error("Clipped channel wall");
        const bytes = cv.webgl.resources.getByteCounts();
        await w.draw();
        return { uri, ppi, width, height, ms, bytes, actual, anchors, pose, margin, masked, after: w.snapshot(),
            ...(art ? { illustration: art } : {}) };
    }, { scene, index, ppi, unfiltered: control === "off" });
    const { uri, after, ...record } = result;
    assert.deepEqual(after, state);
    assert.deepEqual(record.masked, state);
    assert.deepEqual(record.pose, scene.cameras[index]);
    assert.deepEqual(record.actual, { ...scene.options.illumination, schedule: "ssgi-ramp-v1", sample_level: 4 });
    const id = "AB"[index];
    const png = save(id + "-" + ppi + (control ? "-" + control : ""), uri);
    console.log(id, ppi, record.ms, png);
    return { id, ...record, png };
}

async function run() {
    const browser = await chromium.launch({
        headless: true, executablePath: process.env.PW_CHROMIUM_BIN,
        args: ["--use-gl=angle", "--use-angle=gl-egl", "--disable-software-rasterizer"],
    });
    try {
        const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } });
        const errors: string[] = [];
        page.on("pageerror", e => errors.push(e.message));
        await page.setContent('<body style="margin:0"><div id="root" style="position:relative;width:1920px;height:1080px"></div>');
        await page.addScriptTag({ path: resolve("tests/e2e/harness.bundle.js") });
        const renderer = await page.evaluate(async scene => {
            const w = window as any, c = w.c = await w.Harness.createController("root");
            for (const m of scene.messages) await c.handleMessage(m, { throwOnError: true });
            const cv = c.plugin.canvas3d, gl = cv.webgl.gl;
            w.draw = () => w.Harness.readCanvasDraw(cv, () => performance.now(), 30000, undefined,
                () => !c.plugin.state.data.behaviors.isUpdating.value && cv.commitQueueSize.value === 0);
            await w.draw();
            if (!(gl instanceof WebGL2RenderingContext) || c.getStructureData()?.elementCount !== 1441) {
                throw new Error("Missing 181L WebGL2 scene");
            }
            w.tiles = [];
            const device = gl.getExtension("WEBGL_debug_renderer_info");
            if (!device) throw new Error("Missing WebGL2 device identity");
            return gl.getParameter(device.UNMASKED_RENDERER_WEBGL);
        }, scene);
        assert.match(renderer, /RTX 2080 Ti/);
        const panels: Panel[] = [], runs: Run[] = [];
        const rasters: Awaited<ReturnType<typeof renderLayer>>[] = [];
        for (const index of [0, 1, 0]) {
            const { before, firstRadius } = await page.evaluate(async ({ scene, index }) => {
                const w = window as any, c = w.c, cv = c.plugin.canvas3d;
                const camera = scene.cameras[index];
                const activate = async () => {
                    await c.setCameraSnapshot(camera, 0);
                    cv.commit(true);
                    await w.draw();
                };
                const snapshot = () => {
                    const refs = [...c.state.globalReprs, ...c.state.regionIndex.get(scene.region).representations];
                    const clips = refs.flatMap(ref => c.plugin.state.data.cells.get(ref).obj.data.repr.renderObjects
                        .filter((o: any) => o.state.visible && o.values.drawCount.ref.value)
                        .map(({ values: v }: any) => [v.dClipObjectCount.ref.value, ...v.uClipObjectPosition.ref.value,
                            ...v.uClipObjectRotation.ref.value, ...v.uClipObjectInvert.ref.value]));
                    return { clips, camera: c.getCameraSnapshot(), frame: c.trajectory.getTrajectoryState().currentFrame };
                };
                // The first draw reorients the camera-relative callouts. Resolve
                // scene bounds again with those transforms in place.
                await activate();
                const firstRadius = c.getCameraSnapshot().radius;
                await activate();
                w.snapshot = snapshot;
                return { before: snapshot(), firstRadius };
            }, { scene, index });
            assert.equal(before.frame, 0);
            assert.equal(before.clips.length, 10);
            assert.ok(before.clips.every((clip: number[]) => clip[0] === 1));
            assert.deepEqual(before.camera, { ...before.camera, ...scene.cameras[index] });
            // Vector labels have their own renderer. Do not rasterize Canvas2D
            // text or marker edges as a prerequisite for a native layer.
            if (layers) {
                if (illustration) {
                    if (index === 0 && rasters.length > 0) {
                        const restored = await renderLayer(page, index, 300, before, "restored");
                        assert.equal(restored.png, scene.control);
                        continue;
                    }
                    for (const ppi of scene.densities) {
                        const layer = await illustrated(page, scene.illustration, ppi, async () => {
                            const layer = await renderLayer(page, index, ppi, before);
                            if (ppi === 300) {
                                const sites = await gallerySites(page, scene);
                                writeFileSync(resolve(output, "AB"[index] + "-sites.json"), JSON.stringify(sites) + "\n");
                            }
                            return layer;
                        });
                        rasters.push(layer);
                    }
                    continue;
                }
                if (rasters.length === 4) {
                    const repeat = await renderLayer(page, index, 300, before);
                    assert.equal(repeat.png, rasters[0].png);
                } else {
                    for (const ppi of [300, 600]) {
                        rasters.push(await renderLayer(page, index, ppi, before));
                        if (ppi === 300 && process.argv[4] === "--gallery") {
                            const sites = await gallerySites(page, scene);
                            const filter = await page.evaluate(async () => {
                                const w = window as any, cv = w.c.plugin.canvas3d;
                                const saved = w.c.plugin.helpers.viewportScreenshot.imagePass.props.postprocessing.antialiasing;
                                const copy = structuredClone(saved);
                                cv.setProps({ postprocessing: { antialiasing: { name: "off", params: {} } } });
                                await w.draw();
                                return copy;
                            });
                            try {
                                const control = await renderLayer(page, index, ppi, before, "off");
                                writeFileSync(resolve(output, "AB"[index] + "-sites.json"),
                                    JSON.stringify({ ...sites, filter, control }) + "\n");
                            } finally {
                                await page.evaluate(async filter => {
                                    const w = window as any;
                                    w.c.plugin.canvas3d.setProps({ postprocessing: { antialiasing: filter } });
                                    await w.draw();
                                }, filter);
                            }
                        }
                    }
                }
                continue;
            }
            const { uri, after, composition, renderMs, totalMs } = await page.evaluate(async ({ scene, index }) => {
                const w = window as any;
                const { uri, composition, renderMs, totalMs } = await w.Harness.captureWallPublication(w.c,
                    { ...scene, camera: scene.cameras[index] }, { width: 2400, height: 1800, scale: scene.options.scale,
                        preset: scene.options.preset, transparent: false, illumination: scene.options.illumination });
                await w.draw();
                if (!w.tiles[index]) w.tiles[index] = uri;
                return { uri, composition, after: w.snapshot(), renderMs, totalMs };
            }, { scene, index });
            assert.deepEqual(after, before);
            const panel: Panel = {
                id: "AB"[index], crop: ["overview", "channel detail"][index],
                bounds: [2412 * index, 180, 2400, 1800], options: scene.options,
                camera: before.camera, frame: before.frame, composition, rgba_sha256: (await decode(page, uri)).sha256,
            };
            const png = createHash("sha256").update(Buffer.from(uri.split(",")[1], "base64")).digest("hex");
            if (runs.length) assert.deepEqual(before.clips, runs[0].clips);
            if (panels[index]) {
                assert.deepEqual(panel, panels[index]);
                assert.equal(png, runs[index].png);
            } else panels.push(panel);
            runs.push({ id: panel.id, renderMs, totalMs, firstRadius, clips: before.clips, png });
        }
        if (layers) {
            await page.evaluate(() => (window as any).c.dispose());
            assert.deepEqual(errors, []);
            writeFileSync(resolve(output, "layers.json"), JSON.stringify({ renderer, rasters }, null, 2) + "\n");
            return;
        }
        const { sheet, preview } = await page.evaluate(async panels => {
            const canvas = document.createElement("canvas");
            canvas.width = 4812; canvas.height = 1980;
            const ctx = canvas.getContext("2d")!;
            ctx.fillStyle = "#d6dee5"; ctx.fillRect(0, 0, canvas.width, canvas.height);
            for (let i = 0; i < panels.length; i++) {
                const image = new Image();
                image.src = (window as any).tiles[i];
                await image.decode();
                const [x, y, width, height] = panels[i].bounds;
                if (image.width !== width || image.height !== height) throw new Error("Unexpected panel size");
                ctx.drawImage(image, x, y);
                ctx.fillStyle = "#fff"; ctx.fillRect(x, 0, width, y);
                ctx.textBaseline = "middle";
                ctx.fillStyle = "#2266cc"; ctx.fillRect(x + 72, 48, 84, 84);
                ctx.fillStyle = "#fff"; ctx.font = "700 54px sans-serif"; ctx.textAlign = "center";
                ctx.fillText(panels[i].id, x + 114, 92);
                ctx.textAlign = "left"; ctx.fillStyle = "#173450"; ctx.font = "600 62px sans-serif";
                ctx.fillText(i ? "Channel detail" : "181L overview", x + 192, 92);
                ctx.textAlign = "right"; ctx.fillStyle = "#496176"; ctx.font = "44px sans-serif";
                ctx.fillText(i ? "Mouths 1 and 2" : "OpenCASTp  ·  53 lining atoms", x + width - 72, 92);
            }
            const preview = document.createElement("canvas");
            preview.width = canvas.width / 3; preview.height = canvas.height / 3;
            const small = preview.getContext("2d")!;
            small.imageSmoothingQuality = "high";
            small.drawImage(canvas, 0, 0, preview.width, preview.height);
            return { sheet: canvas.toDataURL(), preview: preview.toDataURL() };
        }, panels);
        const png = save("panels", sheet);
        save("preview", preview);
        await page.evaluate(() => (window as any).c.dispose());
        assert.deepEqual(errors, []);
        writeFileSync(resolve(output, "panels.json"), JSON.stringify({ renderer, panels, runs, png }, null, 2) + "\n");
        console.log(png, runs.map(run => run.totalMs));
    } finally { await browser.close(); }
}
run().catch(error => { console.error(error); process.exit(1); });
