/** Opt-in measured scalar colours, sampled only at independently picked Cα centres. */
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { resolve } from "node:path";
import { chromium, type Page } from "playwright";
import { illustrated, type IllustrationRecipe } from "./wall-illustration";

type Stage = [string, number, boolean, IllustrationRecipe?];
const scalarStages: Stage[] = [
    ["ordinary", 0, false], ["denoised", 64, true], ["raw", 64, false],
    ["long", 256, true], ["repeat", 64, true], ["restored", 0, false],
];

export async function runScalarPrint(
    source: string, output: string, mount: (page: Page, scene: any, width: number, height: number) => Promise<void>,
    illustration = false,
) {
    assert.ok(process.env.PW_CHROMIUM_BIN && !process.env.E2E_WS_ENDPOINT);
    const bytes = readFileSync(source);
    const scene = JSON.parse(bytes.toString());
    assert.equal(scene.rows.length, 68);
    const stages: Stage[] = illustration
        ? Object.entries(scene.illustration as Record<string, IllustrationRecipe>)
            .map(([name, recipe]) => [name, 64, true, recipe])
        : scalarStages;
    if (illustration) assert.deepEqual(stages.map(row => row[0]),
        ["baseline", "dark-combined", "dark-outline", "fill", "ignored", "light-combined", "light-outline", "restored"]);
    mkdirSync(output);
    const browser = await chromium.launch({
        headless: true, executablePath: process.env.PW_CHROMIUM_BIN,
        args: ["--use-gl=angle", "--use-angle=gl-egl", "--disable-software-rasterizer"],
    });
    try {
        const page = await browser.newPage({ viewport: { width: 1200, height: 900 }, deviceScaleFactor: 1 });
        const errors: string[] = [];
        page.on("pageerror", error => errors.push(error.message));
        page.on("console", message => { if (message.type() === "error") errors.push(message.text()); });
        await mount(page, scene, 1200, 900);
        const renderer = await page.evaluate(async pose => {
            const w = window as any, c = w.c, cv = c.plugin.canvas3d, gl = cv.webgl.gl;
            const ext = gl.getExtension("WEBGL_debug_renderer_info");
            if (!(gl instanceof WebGL2RenderingContext) || !ext) throw new Error("WebGL2 identity missing");
            await c.setCameraSnapshot(pose, 0);
            cv.commit(true);
            w.draw = () => w.Harness.readCanvasDraw(cv, () => performance.now(), 30000, undefined,
                () => !c.plugin.state.data.behaviors.isUpdating.value && cv.commitQueueSize.value === 0);
            await w.draw();
            return String(gl.getParameter(ext.UNMASKED_RENDERER_WEBGL));
        }, scene.camera);
        assert.match(renderer, /RTX 2080 Ti/);
        assert.doesNotMatch(renderer, /swiftshader|llvmpipe|softpipe|lavapipe|software/i);
        const records = [];
        for (const [stage, iterations, denoise, recipe] of stages) {
            const capture = () => page.evaluate(async ({ iterations, denoise, transparent }) => {
                const w = window as any, c = w.c, cv = c.plugin.canvas3d;
                const source = c.getStructureData();
                const state = () => structuredClone({ pose: c.getCameraSnapshot(), frame: c.trajectory.getTrajectoryState().currentFrame,
                    atoms: c.getStructureData().elementCount, background: cv.props.renderer.backgroundColor,
                    screenshot: c.plugin.helpers.viewportScreenshot.values, illumination: cv.props.illumination });
                const before = state();
                const movieOverlays = c.snapshotMovieOverlays(2400, 1800, [{ kind: "colour_legend", tag: "colour-legend" }]);
                const key = movieOverlays.layers[0];
                // Rerasterize the saved SVG at a legible print size. Keep the
                // captured viewer unchanged and leave a margin around the key.
                key.output = { x: 48, y: 48, width: key.bounds.width * 3.5, height: key.bounds.height * 3.5 };
                const svg = new DOMParser().parseFromString(key.svg, "image/svg+xml");
                const swatches = Array.from(svg.querySelectorAll("rect")).slice(1).map(rect => {
                    const center = (axis: string) => Number(rect.getAttribute(axis)) + 6;
                    return { color: parseInt(rect.getAttribute("fill")!.slice(1), 16),
                        x: Math.floor(key.output.x + center("x") * key.output.width / key.bounds.width),
                        y: Math.floor(key.output.y + center("y") * key.output.height / key.bounds.height) };
                });
                const labels = Array.from(svg.querySelectorAll("text"), item => item.textContent);
                const requested = iterations ? { mode: "ssgi", iterations, denoise } : null;
                let actual = null;
                let art: unknown;
                const start = performance.now();
                const uri = await c.getImageDataUri({
                    width: 2400, height: 1800, scale: 1, preset: "current", transparent,
                    movieOverlays, signal: new AbortController().signal,
                    ...(requested ? { illumination: requested, onIllumination: (value: unknown) => { actual = value; } } : {}),
                    ...(transparent && { onIlluminationProgress: (n: number) => {
                        if (n === iterations) art = w.artReceipt();
                    } }),
                });
                const ms = performance.now() - start;
                if (typeof uri !== "string") throw new Error(uri?.message ?? "Missing image");
                if (transparent && !art) throw new Error("Missing native illustration receipt");
                if (source !== c.getStructureData()) throw new Error("TcTIM was replaced");
                const pass = c.plugin.helpers.viewportScreenshot.imagePass;
                const sites = [];
                for (const chain of ["A", "B"]) {
                    const region = c.state.regionIndex.get("interface-" + chain);
                    const data = (ref: string) => c.plugin.state.data.cells.get(ref).obj.data;
                    const structure = data(region.component), repr = data(region.representations[0]).repr;
                    for (const unit of structure.units) for (const element of unit.elements) {
                        const atom = unit.model.atomicHierarchy.atomSourceIndex.value(element);
                        const color = Number(repr.theme.color.color({ kind: "element-location", structure, unit, element }, false));
                        const xyz = unit.conformation.position(element, [0, 0, 0]);
                        const [x, y] = pass._camera.project([], xyz);
                        const center = w.Harness.projectScenePosition(c, xyz);
                        if (!(Math.abs(2 * center.x - x) < 0.5 && Math.abs(2 * center.y - (1800 - y)) < 0.5)) {
                            throw new Error("Live and print projections differ for atom " + atom);
                        }
                        // Four live pixels span eight output pixels. Reject occlusions
                        // and boundaries before inspecting any PNG colour.
                        const hits = [[0, 0], [2, 0], [-2, 0], [0, 2], [0, -2]].map(offset => {
                            const { point, target } = w.Harness.pickScenePosition(c, xyz, offset);
                            return document.elementFromPoint(point.x, point.y)?.tagName === "CANVAS" ? target?.atom_index ?? null : null;
                        });
                        sites.push({ chain, atom, color, hits, x: Math.floor(x), y: Math.floor(1800 - y) });
                    }
                }
                return { uri, before, after: state(), labels, swatches, box: key.output, requested, actual,
                    sites, ms, webglBytes: cv.webgl.resources.getByteCounts(), sampleLevel: pass.props.multiSample.sampleLevel,
                    ...(art ? { illustration: art } : {}) };
            }, { iterations, denoise, transparent: Boolean(recipe) });
            const result = recipe ? await illustrated(page, recipe, 300, capture) : await capture();
            const { uri, ...sample } = result;
            assert.deepEqual(sample.before, sample.after);
            assert.equal(sample.before.atoms, 3983);
            assert.equal(sample.before.frame, 0);
            for (const key of ["position", "up", "target"]) assert.deepEqual(sample.before.pose[key], scene.camera[key]);
            assert.equal(sample.sampleLevel, 4);
            assert.deepEqual(sample.actual, sample.requested
                ? { ...sample.requested, schedule: "ssgi-ramp-v1", sample_level: 4 } : null);
            assert.deepEqual(sample.labels, scene.legend.map((entry: any) => entry.label));
            assert.deepEqual(sample.swatches.map(row => row.color), scene.legend.map((entry: any) => entry.color));
            assert.equal(sample.sites.length, 68);
            assert.equal(new Set(sample.sites.map(s => s.atom)).size, 68);
            for (const site of sample.sites) {
                const expected = scene.rows.find((r: any) => r.atom === site.atom && r.chain === site.chain);
                assert.equal(site.color, expected.color, "Incorrect native colour for atom " + site.atom);
            }
            const visible = sample.sites.filter(s => s.hits.every(hit => hit === s.atom));
            assert.deepEqual(new Set(visible.map(s => s.chain)), new Set(["A", "B"]));
            const png = Buffer.from(uri.split(",")[1], "base64");
            const hash = createHash("sha256").update(png).digest("hex");
            if (stage !== "restored" && stage !== "repeat") writeFileSync(resolve(output, stage + ".png"), png);
            console.log(stage, visible.length, hash, sample.ms);
            records.push({ stage, hash, ...sample });
        }
        assert.equal(records[0].hash, records.at(-1)!.hash);
        if (illustration) {
            assert.equal(records[0].hash, records.find(item => item.stage === "ignored")!.hash);
        } else {
            assert.equal(records[1].hash, records.at(-2)!.hash);
            assert.equal(new Set(records.map(item => item.hash)).size, 4);
        }
        for (const record of records.slice(1)) {
            assert.deepEqual(record.sites, records[0].sites);
            const comparable = (state: typeof record.before) => {
                if (!illustration) return state;
                const { ignoreOutline: _trialSetting, ...illumination } = state.illumination;
                return { ...state, illumination };
            };
            assert.deepEqual(comparable(record.before), comparable(records[0].before));
        }
        await page.evaluate(() => (window as any).c.dispose());
        assert.deepEqual(errors, []);
        writeFileSync(resolve(output, "print.json"), JSON.stringify({
            browser: browser.version(), renderer, fixture: createHash("sha256").update(bytes).digest("hex"), records,
        }, null, 2));
    } finally { await browser.close(); }
}
