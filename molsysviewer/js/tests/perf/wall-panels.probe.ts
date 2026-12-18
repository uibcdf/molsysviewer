/** Fixed 181L overview and detail. Both render on the same disposable Mol* canvas. */
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFileSync, writeFileSync } from "node:fs";
import { resolve } from "node:path";
import { chromium } from "playwright";
import { decode } from "../e2e/studio-image-tools";

const output = resolve(process.argv[2]);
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
        for (const index of [0, 1, 0]) {
            const { uri, before, after, composition, renderMs, totalMs, firstRadius } = await page.evaluate(async ({ scene, index }) => {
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
                const before = snapshot();
                const { uri, composition, renderMs, totalMs } = await w.Harness.captureWallPublication(c,
                    { ...scene, camera }, { width: 2400, height: 1800, scale: scene.options.scale,
                        preset: scene.options.preset, transparent: false, illumination: scene.options.illumination });
                await w.draw();
                if (!w.tiles[index]) w.tiles[index] = uri;
                return { uri, composition, before, after: snapshot(), renderMs, totalMs, firstRadius };
            }, { scene, index });
            assert.deepEqual(after, before);
            assert.equal(before.frame, 0);
            assert.equal(before.clips.length, 10);
            assert.ok(before.clips.every((clip: number[]) => clip[0] === 1));
            assert.deepEqual(before.camera, { ...before.camera, ...scene.cameras[index] });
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
