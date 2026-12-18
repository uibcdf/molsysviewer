/** Opt-in print-size control. Never accept a software fallback as an EGL trial. */
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { resolve } from "node:path";
import { chromium, type Page } from "playwright";

export async function runWallPrint(
    fixture: string, output: string, background: string,
    mount: (page: Page, scene: any, width: number, height: number) => Promise<void>,
    pocket: (page: Page, mode: string, scene: any) => Promise<unknown>,
) {
    assert.ok(["light", "dark", "transparent"].includes(background));
    assert.ok(process.env.PW_CHROMIUM_BIN && !process.env.E2E_WS_ENDPOINT);
    const source = readFileSync(fixture);
    const scene = JSON.parse(source.toString()).wall;
    assert.equal(scene.anchors.length, 3);
    assert.equal(scene.atoms.length, 53);
    assert.equal(scene.mouths.length, 2);
    mkdirSync(output);
    const browser = await chromium.launch({
        headless: true, executablePath: process.env.PW_CHROMIUM_BIN,
        args: ["--use-gl=angle", "--use-angle=gl-egl", "--disable-software-rasterizer"],
    });
    try {
        const page = await browser.newPage({ viewport: { width: 1920, height: 1080 }, deviceScaleFactor: 1 });
        const errors: string[] = [];
        page.on("pageerror", error => errors.push(error.message));
        page.on("console", message => { if (message.type() === "error") errors.push(message.text()); });
        await mount(page, scene, 1920, 1080);
        const { renderer, projection } = await page.evaluate(async camera => {
            const w = window as any, cv = w.c.plugin.canvas3d, gl = cv.webgl.gl;
            const ext = gl.getExtension("WEBGL_debug_renderer_info");
            if (!(gl instanceof WebGL2RenderingContext) || !ext) throw new Error("Missing WebGL2 device identity");
            await w.Harness.readCanvasDraw(cv, () => performance.now(), 30000, undefined,
                () => !w.c.plugin.state.data.behaviors.isUpdating.value && cv.commitQueueSize.value === 0);
            const mounted = w.c.getCameraSnapshot();
            await w.c.setCameraSnapshot(camera, 0);
            cv.commit(true);
            const settled = w.c.getCameraSnapshot();
            return { renderer: String(gl.getParameter(ext.UNMASKED_RENDERER_WEBGL)), projection: { mounted, settled } };
        }, scene.camera);
        console.log("181L before capture", projection.mounted.radius, projection.settled.radius);
        for (const key of ["position", "target", "up", "mode", "fov"]) {
            assert.deepEqual(projection.settled[key], scene.camera[key]);
        }
        assert.match(renderer, /RTX 2080 Ti/);
        assert.doesNotMatch(renderer, /swiftshader|llvmpipe|softpipe|lavapipe|software/i);
        const records = [];
        const stages = ["ordinary", "denoised", "restored"];
        for (const stage of stages) {
            const result = await page.evaluate(async ({ stage, background, scene }) => {
                const w = window as any, c = w.c, cv = c.plugin.canvas3d;
                const structure = c.getStructureData();
                const state = () => structuredClone({ camera: c.getCameraSnapshot(),
                    background: cv.props.renderer.backgroundColor, illumination: cv.props.illumination,
                    frame: c.trajectory.getTrajectoryState().currentFrame, screenshot: c.plugin.helpers.viewportScreenshot.values });
                const initial = state();
                if (structure?.elementCount !== 1441 || initial.frame !== 0) throw new Error("Unexpected 181L source");
                const memory = () => cv.webgl.resources.getByteCounts();
                const before = memory();
                let actual = null;
                const requested = stage === "denoised" ? { mode: "ssgi", iterations: 64, denoise: true } : null;
                const result = await w.Harness.captureWallPublication(c, scene, {
                    width: 2400, height: 1800, scale: 1, transparent: background === "transparent",
                    preset: background === "dark" ? "publication-dark" : "publication-light",
                    ...(requested ? { illumination: requested, onIllumination: (value: unknown) => { actual = value; } } : {}),
                }, true);
                if (structure !== c.getStructureData()) throw new Error("The live 181L model was replaced");
                const pass = c.plugin.helpers.viewportScreenshot.imagePass;
                if (pass.width !== 2400 || pass.height !== 1800 || pass.props.illumination.enabled) {
                    throw new Error("Image pass was not restored");
                }
                return { ...result, before, after: memory(), requested, actual, sampling: pass.props.multiSample,
                    initial, recovered: state() };
            }, { scene, stage, background });
            const { uri, native, withoutLegend, ...sample } = result;
            assert.deepEqual(sample.recovered, sample.initial);
            assert.equal(sample.sampling.sampleLevel, 4);
            assert.deepEqual(sample.actual, sample.requested
                ? { ...sample.requested, schedule: "ssgi-ramp-v1", sample_level: 4 } : null);
            for (const [i, label] of sample.composition.labels.entries()) {
                for (const axis of [0, 1]) assert.ok(Math.abs(label.anchor[axis] - scene.anchors[i][axis]) < 0.001);
            }
            const hashes: Record<string, string> = {};
            for (const [key, image] of Object.entries({ native, withoutLegend, figure: uri }) as [string, string][]) {
                assert.match(image, /^data:image\/png;base64,/);
                const bytes = Buffer.from(image.split(",")[1], "base64");
                hashes[key] = createHash("sha256").update(bytes).digest("hex");
                if (stage !== "restored") writeFileSync(resolve(output, stage + "-" + key + ".png"), bytes);
            }
            records.push({ stage, ...sample, hashes });
            console.log(background, stage, sample.renderMs, sample.totalMs, hashes.figure);
        }
        assert.deepEqual(records[0].hashes, records[2].hashes);
        assert.notEqual(records[0].hashes.native, records[1].hashes.native);
        const layers = await pocket(page, "wall", scene);
        await page.evaluate(() => (window as any).c.dispose());
        assert.deepEqual(errors, []);
        writeFileSync(resolve(output, "print.json"), JSON.stringify({ renderer, browser: browser.version(), background,
            fixture: createHash("sha256").update(source).digest("hex"), projection, records, layers }, null, 2));
    } finally { await browser.close(); }
}
