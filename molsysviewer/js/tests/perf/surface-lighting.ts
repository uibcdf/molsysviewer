/** Check both production PNG routes against the native passes and an isolated adaptive control. */
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { mkdirSync, writeFileSync } from "node:fs";
import { resolve } from "node:path";
import { chromium as localChromium, type Page } from "playwright";
import { chromium } from "../e2e/e2e-browser";

type Trial = { route: "ordinary" | "cancellable", exponent: number, adaptive: boolean };

async function capture(page: Page, trial: Trial) {
    return page.evaluate(async ({ route, exponent, adaptive }) => {
        const w = window as any, c = w.c, cv = c.plugin.canvas3d;
        const ready = () => !c.plugin.state.data.behaviors.isUpdating.value && cv.commitQueueSize.value === 0;
        await w.Harness.readCanvasDraw(cv, () => performance.now(), 30000, undefined, ready);
        const gl = cv.webgl.gl, ext = gl.getExtension("WEBGL_debug_renderer_info");
        const renderer = ext && gl.getParameter(ext.UNMASKED_RENDERER_WEBGL);
        const pass = c.plugin.helpers.viewportScreenshot.imagePass;
        const gi = pass.illuminationPass, ms = pass.multiSamplePass;
        if (!(gl instanceof WebGL2RenderingContext) || !renderer || !gi.supported) {
            throw new Error("This experiment requires WebGL2 with illumination support");
        }
        const source = c.getStructureData(), camera = c.getCameraSnapshot();
        const pose = (state: any) => JSON.stringify([state.position, state.target, state.up, state.mode, state.fov]);
        const initial = pose(camera), interactive = JSON.stringify(cv.props.illumination);
        function verify(state: any) {
            if (source?.elementCount !== 1441 || source !== c.getStructureData()
                || c.trajectory.getTrajectoryState().currentFrame !== 0 || pose(state) !== initial
                || pose(c.getCameraSnapshot()) !== initial || JSON.stringify(cv.props.illumination) !== interactive) {
                throw new Error("The 181L model, frame, camera or live illumination changed during capture");
            }
        }
        verify(camera);
        const saved = structuredClone(pass.props.illumination), sampling = structuredClone(pass.props.multiSample);
        if (saved.enabled) throw new Error("Ordinary capture already uses illumination");
        // In 5.13.1 a zero FPS target removes elapsed time from step selection.
        // The sequence still ramps from half the step budget to the full budget.
        const illumination = { ...saved, enabled: true, maxIterations: exponent, rendersPerFrame: [1, 1],
            denoise: true, targetFps: adaptive ? saved.targetFps : 0 };
        // An early override is lost on the next helper read in Mol* 5.13.1.
        pass.setProps({ illumination });
        const reset = c.plugin.helpers.viewportScreenshot.imagePass;
        if (reset !== pass || reset.props.illumination.enabled) throw new Error("Recheck the native pass getter");

        const options = { width: 320, height: 240, sampleLevel: 2, preset: "current", transparent: false };
        const get = pass.getImageData, trace = gi.render, multi = ms.render;
        const adjust = gi.tracing.getAdjustedProps;
        const captures = [];
        for (const stage of ["ordinary", "ssgi", "restored"]) {
            const iterations: number[] = [];
            const rays: { iteration: number, at: number, steps: number, refineSteps: number, rendersPerFrame: number }[] = [];
            let ordinary = 0, reads = 0;
            const lit = stage === "ssgi";
            function check(ctx: any, props: any) {
                verify(ctx.camera.state);
                if (props.illumination.enabled !== lit || props.multiSample.mode !== "on"
                    || props.multiSample.sampleLevel !== 2 || (lit && (!props.illumination.denoise
                        || props.illumination.targetFps !== illumination.targetFps
                        || gi.getMaxIterations(props.illumination) !== 2 ** exponent))) {
                    throw new Error("Unexpected native settings at " + stage);
                }
            }
            gi.tracing.getAdjustedProps = function(props: any, iteration: number) {
                const result = adjust.call(this, props, iteration);
                rays.push({ iteration, at: performance.now(), ...result });
                return result;
            };
            gi.render = function(ctx: any, props: any, ...args: any[]) {
                check(ctx, props);
                const result = trace.call(this, ctx, props, ...args);
                iterations.push(this.iteration);
                return result;
            };
            ms.render = function(index: number, ctx: any, props: any, ...args: any[]) {
                check(ctx, props);
                ordinary++;
                return multi.call(this, index, ctx, props, ...args);
            };
            // Only the historical adaptive control may override the pass here.
            // All repeatable trials must arrive with the production settings.
            pass.getImageData = async function(...args: any[]) {
                reads++;
                const previous = this.props.illumination;
                if (lit && adaptive) this.setProps({ illumination });
                try { return await get.apply(this, args); }
                finally { if (lit && adaptive) this.setProps({ illumination: previous }); }
            };
            try {
                const signal = route === "cancellable" ? new AbortController().signal : undefined;
                const records: unknown[] = [];
                const requested = lit && !adaptive ? { mode: "ssgi", iterations: 2 ** exponent, denoise: true } : undefined;
                const start = performance.now();
                const uri = await c.getImageDataUri({
                    ...options, signal, illumination: requested, onIllumination: (record: unknown) => records.push(record),
                });
                const duration = performance.now() - start;
                verify(c.getCameraSnapshot());
                if (typeof uri !== "string" || !uri.startsWith("data:image/png;base64,")
                    || pass.width !== 320 || pass.height !== 240 || gl.isContextLost() || gl.getError() !== gl.NO_ERROR
                    || JSON.stringify(pass.props.illumination) !== JSON.stringify(saved)
                    || JSON.stringify(pass.props.multiSample) !== JSON.stringify(sampling)) {
                    throw new Error("Invalid PNG or leaked settings after " + stage);
                }
                captures.push({ stage, ms: duration, uri, reads, iterations, rays, ordinary, records });
            } finally {
                pass.getImageData = get;
                gi.tracing.getAdjustedProps = adjust;
                gi.render = trace;
                ms.render = multi;
            }
        }
        const decode = async (uri: string) => {
            const img = new Image();
            img.src = uri;
            await img.decode();
            if (img.width !== 320 || img.height !== 240) throw new Error("Wrong decoded size");
            const canvas = document.createElement("canvas");
            canvas.width = 320;
            canvas.height = 240;
            const ctx = canvas.getContext("2d")!;
            ctx.drawImage(img, 0, 0);
            return ctx.getImageData(0, 0, 320, 240).data;
        };
        const [before, lit, after] = await Promise.all(captures.map(row => decode(row.uri)));
        let changed = 0;
        for (let i = 0; i < before.length; i += 4) {
            if ([0, 1, 2, 3].some(k => before[i + k] !== after[i + k])) throw new Error("Ordinary pixels changed");
            if ([0, 1, 2].some(k => Math.abs(before[i + k] - lit[i + k]) > 3)) changed++;
        }
        return { renderer, camera, illumination, options, captures, changed };
    }, trial);
}

export async function runLightingTrial(
    scenes: Record<string, any>,
    mount: (page: Page, scene: any) => Promise<void>,
    pocket: (page: Page, mode: string, scene: any) => Promise<unknown>,
    output: string, expectedGpu?: string,
) {
    assert.ok(!process.env.E2E_WS_ENDPOINT && process.env.E2E_ALLOW_SKIP !== "1");
    mkdirSync(output);
    const browser = expectedGpu ? await localChromium.launch({
        headless: true,
        executablePath: process.env.PW_CHROMIUM_BIN ?? "/usr/bin/google-chrome",
        args: ["--use-gl=angle", "--use-angle=gl-egl", "--disable-software-rasterizer"],
    }) : await chromium.launch();
    try {
        const page = await browser.newPage({ viewport: { width: 1100, height: 830 }, deviceScaleFactor: 1 });
        const errors: string[] = [];
        page.on("pageerror", e => errors.push(String(e)));
        page.on("console", msg => { if (msg.type() === "error") errors.push(msg.text()); });
        for (const mode of ["wall", "solid", "wireframe", "levels"]) {
            const scene = scenes[mode];
            assert.equal(scene.atoms.length, 53);
            assert.equal(scene.atoms[0], 82);
            await mount(page, scene);
            let reference: string | undefined;
            const trials: Trial[] = [];
            const hardwareWall = expectedGpu && mode === "wall";
            for (const adaptive of hardwareWall ? [true, false] : [false]) {
                trials.push({ route: "ordinary", exponent: 2, adaptive }, { route: "cancellable", exponent: 2, adaptive });
            }
            // Additional small GPU controls isolate convergence on one frozen camera.
            if (hardwareWall) {
                for (const exponent of [4, 6, 8]) trials.push({ route: "cancellable", exponent, adaptive: false });
            }
            let lit: string | undefined;
            for (const trial of trials) {
                const { route, exponent, adaptive } = trial;
                const count = 2 ** exponent;
                const { captures, ...evidence } = await capture(page, trial);
                if (expectedGpu) {
                    assert.ok(evidence.renderer.includes(expectedGpu));
                    assert.doesNotMatch(evidence.renderer, /swiftshader|llvmpipe|softpipe|lavapipe|software/i);
                } else assert.match(evidence.renderer, /SwiftShader/i);
                for (const key of ["position", "up", "target"]) assert.deepEqual(evidence.camera[key], scene.camera[key]);
                assert.ok(evidence.changed > 0);
                const sequence = Array.from({ length: count }, (_, i) => i + 1);
                assert.deepEqual(captures.map(r => r.iterations), [[], sequence, []]);
                const expected = { mode: "ssgi", iterations: count, denoise: true, schedule: "ssgi-ramp-v1", sample_level: 2 };
                assert.deepEqual(captures.map(r => r.records), [[], adaptive ? [] : [expected], []]);
                const samples = captures[1].rays;
                assert.deepEqual(samples.map(r => r.iteration), sequence.map(i => i - 1));
                assert.ok(samples.every(r => r.rendersPerFrame === 1));
                if (!adaptive && count === 4) {
                    assert.deepEqual(samples.map(r => r.steps), [16, 17, 18, 19]);
                    assert.deepEqual(samples.map(r => r.refineSteps), [1, 1, 1, 1]);
                    lit ??= captures[1].uri;
                    assert.ok(captures[1].uri === lit, "SSGI routes diverged with matched ray settings");
                }
                assert.deepEqual(captures.map(r => r.ordinary), [1, 0, 1]);
                assert.deepEqual(captures.map(r => r.reads), [1, 1, 1]);
                reference ??= captures[0].uri;
                assert.ok(captures[0].uri === reference && captures[2].uri === reference, "PNG did not recover");
                const images = captures.map(({ uri, ...row }) => {
                    const png = Buffer.from(uri.split(",")[1], "base64");
                    const sha256 = createHash("sha256").update(png).digest("hex");
                    writeFileSync(resolve(output, sha256 + ".png"), png);
                    return { ...row, sha256 };
                });
                const result = { mode, route, browser: browser.version(), scene: scene.sha256, ...evidence, images };
                const key = [mode, route, count, adaptive ? "adaptive" : "repeatable"].join("-");
                writeFileSync(resolve(output, key + ".json"), JSON.stringify(result, null, 2) + "\n");
                console.log(key, evidence.changed, images.map(r => r.ms.toFixed(1)));
            }
            if (mode === "wall") await interruptLighting(page, reference!);
            await pocket(page, mode, scene);
            await page.evaluate(() => (window as any).c.dispose());
            assert.deepEqual(errors, []);
        }
    } finally { await browser.close(); }
}

async function interruptLighting(page: Page, reference: string) {
    const result = await page.evaluate(async reference => {
        const c = (window as any).c, cv = c.plugin.canvas3d, pass = c.plugin.helpers.viewportScreenshot.imagePass;
        const gi = pass.illuminationPass, render = gi.render;
        const options = { width: 320, height: 240, sampleLevel: 2, preset: "current", transparent: false };
        const illumination = { mode: "ssgi", iterations: 64, denoise: false };
        const abort = new AbortController();
        const state = () => JSON.stringify([c.getCameraSnapshot(), c.trajectory.getTrajectoryState().currentFrame,
            cv.props.illumination, pass.props.illumination, pass.props.multiSample]);
        const initial = state();
        let steps = 0, receipts = 0, rejected = false;
        gi.render = function(ctx: any, props: any, ...args: any[]) {
            if (props.illumination.denoise) throw new Error("Denoising stayed enabled");
            const value = render.call(this, ctx, props, ...args);
            if (++steps === 2) abort.abort();
            return value;
        };
        try {
            await c.getImageDataUri({ ...options, illumination, signal: abort.signal, onIllumination: () => receipts++ });
        } catch (error) {
            if (!abort.signal.aborted) throw error;
            rejected = true;
        } finally { gi.render = render; }
        if (state() !== initial) throw new Error("Cancelled SSGI leaked camera, frame or pass settings");
        // Exercise the native support predicate with one required capability withheld.
        const extensions = cv.webgl.extensions, float = extensions.colorBufferFloat;
        let unsupported;
        try {
            extensions.colorBufferFloat = null;
            unsupported = await c.getImageDataUri({ ...options, illumination, onIllumination: () => receipts++ });
        } finally { extensions.colorBufferFloat = float; }
        const uri = await c.getImageDataUri(options);
        return { steps, receipts, rejected, error: unsupported?.error_type, recovered: uri === reference && state() === initial };
    }, reference);
    assert.deepEqual(result, { steps: 2, receipts: 0, rejected: true, error: "SSGI_UNSUPPORTED", recovered: true });
    console.log(JSON.stringify(result));
}
