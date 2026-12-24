/** Headless physical GPU probes. Invoked by devtools/benchmarks/rendering_181l_review.py. */
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { readFileSync, writeFileSync } from "node:fs";
import { resolve } from "node:path";
import { chromium } from "playwright";
import { gallery } from "./181l-gallery.mjs";
import { tctimOrbit } from "./tctim-orbit.mjs";
import { polling } from "./interaction-polling.mjs";
import { collection } from "./181l-collection.mjs";

const [, , directory, mode, expected] = process.argv;
const isTcTIM = mode === "tctim" || mode === "tctim-hover";
const scene = isTcTIM ? undefined : JSON.parse(readFileSync(resolve(directory, "scene.json")));
const bundle = resolve(directory, "bundle");
const viewport = { width: 1920, height: 1080 };

async function host(browser, size) {
    const page = await browser.newPage({ viewport: size, deviceScaleFactor: 1 });
    const errors = [];
    page.on("pageerror", error => errors.push(error.message));
    // Both readers use local bytes. No remote models or annotations.
    await page.route(/^https?:/, route => route.abort());
    await page.setContent('<body style="margin:0"><div id="root" style="position:relative;width:100vw;height:100vh"></div>');
    await page.addScriptTag({ path: resolve("tests/e2e/harness.bundle.js") });
    await page.evaluate(() => {
        window.mount = async messages => {
            const c = window.c = await window.Harness.createController("root");
            for (const msg of messages) await c.handleMessage(msg, { throwOnError: true });
            return c.plugin;
        };
        window.draw = async plugin => {
            const canvas = plugin.canvas3d;
            return window.Harness.readCanvasDraw(canvas, () => canvas.camera.getSnapshot(), 15000, undefined,
                () => !plugin.state.data.behaviors.isUpdating.value && !canvas.commitQueueSize.value &&
                    !canvas.camera.transition.inTransition && !plugin.isBusy);
        };
    });
    const check = async () => {
        const info = await page.evaluate(() => {
            const canvas = window.plugin.canvas3d, gl = canvas.webgl.gl;
            if (!(gl instanceof WebGL2RenderingContext)) throw Error("No WebGL2");
            return { renderer: gl.getParameter(gl.getExtension("WEBGL_debug_renderer_info").UNMASKED_RENDERER_WEBGL),
                viewport: [gl.drawingBufferWidth, gl.drawingBufferHeight], dpr: devicePixelRatio };
        });
        assert.ok(info.renderer.includes(expected) && !/swiftshader|llvmpipe|software/i.test(info.renderer));
        assert.equal(info.dpr, 1);
        assert.deepEqual(errors, []);
        return info;
    };
    return { page, check, errors };
}

async function memory(session) {
    const { processInfo } = await session.send("SystemInfo.getProcessInfo");
    let rss = 0;
    for (const { id } of processInfo) {
        try {
            const status = readFileSync("/proc/" + id + "/status", "utf8");
            rss += Number(/^VmRSS:\s+(\d+) kB$/m.exec(status)?.[1]);
        } catch (error) {
            if (!["ENOENT", "EACCES"].includes(error.code)) throw error;
            rss = NaN;
        }
    }
    let framebuffers = null;
    try {
        const rows = execFileSync("nvidia-smi", ["pmon", "-s", "m", "-c", "1"], { encoding: "utf8", timeout: 5000 });
        const matched = rows.split("\n").map(s => s.trim().split(/\s+/)).filter(([, pid, type, mb]) =>
            type?.includes("G") && processInfo.some(p => p.id === Number(pid)) && Number.isFinite(Number(mb)));
        if (matched.length) framebuffers = matched.map(([gpu, , , mb]) => ({ gpu: Number(gpu), mb: Number(mb) }));
    } catch { /* Hosts without graphics PID accounting retain null. */ }
    return { rssKiB: rss || null, framebuffers };
}

async function hover(browser, run) {
    const { page, check, errors } = await host(browser, viewport);
    const session = await browser.newBrowserCDPSession();
    const samples = { idle: await memory(session) };
    const rate = await page.evaluate(async ({ messages, faster }) => {
        window.plugin = await window.mount(messages);
        const canvas = window.plugin.canvas3d;
        if (faster) canvas.setProps({ interaction: { maxFps: 60 } });
        await window.draw(window.plugin);
        return canvas.props.interaction.maxFps;
    }, { messages: scene.messages, faster: mode === "hover60" });
    assert.equal(rate, mode === "hover60" ? 60 : 30);
    const info = await check();
    assert.deepEqual(info.viewport, [1920, 1080]);
    samples.mounted = await memory(session);
    const point = await page.evaluate(({ tag, camera }) => {
        const { c, Harness: h, plugin } = window, canvas = plugin.canvas3d;
        if (c.trajectory.getTrajectoryState().currentFrame !== 0 || c.getStructureData().elementCount !== 1441)
            throw Error("Wrong model");
        for (const key of ["position", "target", "up"]) {
            if (JSON.stringify(c.getCameraSnapshot()[key]) !== JSON.stringify(camera[key])) throw Error("Unexpected camera");
        }
        const [{ ref }] = h.inspectTaggedRefs(c, "shape", tag);
        const repr = plugin.state.data.cells.get(ref).obj.data.repr;
        const mesh = repr.getAllLoci()[0].shape.geometry, vertices = mesh.vertexBuffer.ref.value;
        let x, y;
        for (let i = 0; i < mesh.vertexCount; i += 5) {
            const hit = h.pickScenePosition(c, Array.from(vertices.subarray(3*i, 3*i+3)));
            if (hit.owner?.tag !== tag) continue;
            x = Math.round(hit.point.x); y = Math.round(hit.point.y);
            if (document.elementFromPoint(x, y)?.tagName === "CANVAS" &&
                canvas.getLoci(canvas.identify([x, y])?.id).repr === repr) break;
            x = undefined;
        }
        if (!x) throw Error("Cannot pick the publication wall");
        const probe = window.probe = { records: [] };
        document.addEventListener("pointermove", e => {
            probe.start = performance.now();
            probe.entering = e.clientX === x && e.clientY === y;
            probe.picked = undefined;
        }, true);
        plugin.behaviors.interaction.hover.subscribe(({ current }) => {
            if (probe.start && (probe.entering ? current.repr === repr : current.loci.kind === "empty-loci")) {
                probe.picked = performance.now();
            }
        });
        const pixels = () => {
            const block = new Uint8Array(41 * 41 * 4);
            canvas.webgl.bindDrawingBuffer();
            canvas.webgl.readPixels(x - 20, canvas.webgl.gl.drawingBufferHeight - y - 21, 41, 41, block);
            return block;
        };
        canvas.didDraw.subscribe(() => {
            if (!probe.picked) return;
            const marked = repr.renderObjects.some(o => o.values.markerAverage.ref.value > 0);
            if (marked !== probe.entering) return;
            const draw = performance.now(), block = pixels(), ready = performance.now();
            if (!marked) probe.before = block;
            else if (probe.before) {
                let changed = 0;
                for (let i = 0; i < block.length; i += 4) {
                    if ([0,1,2].some(k => Math.abs(block[i+k] - probe.before[i+k]) > 16)) changed++;
                }
                probe.records.push({ hover: probe.picked - probe.start, draw: draw - probe.start,
                    readback: ready - probe.start, changed });
            }
            probe.start = probe.picked = undefined;
            probe.last = marked;
        });
        return { x, y };
    }, { tag: scene.tag, camera: scene.camera });
    // Warm up the first hover and clear it to obtain an unmarked pixel control.
    for (let i = 0; i <= 110; i++) {
        await page.mouse.move(point.x, point.y);
        await page.waitForFunction(() => window.probe.last === true, null, {timeout: 5000});
        if (i === 5) samples.hover = await memory(session);
        await page.mouse.move(80, 540);
        await page.waitForFunction(() => window.probe.last === false, null, {timeout: 5000});
    }
    const rows = await page.evaluate(() => window.probe.records.slice(10));
    assert.equal(rows.length, 100);
    assert.ok(rows.every(r => r.hover >= 0 && r.draw >= r.hover && r.readback >= r.draw && r.changed >= 10));
    // Sample the allocated image before its native promise releases the canvas.
    await page.exposeFunction("sampleCapture", async () => { samples.capture = await memory(session); });
    await page.evaluate(async () => {
        const c = window.c, pass = c.plugin.helpers.viewportScreenshot.imagePass, original = pass.getImageData;
        try {
            pass.getImageData = async function(...args) {
                const image = await original.apply(this, args);
                await window.sampleCapture();
                return image;
            };
            const uri = await c.getImageDataUri({ width: 800, height: 600, signal: new AbortController().signal });
            if (!uri?.startsWith("data:image/png;")) throw Error("Capture failed");
        } finally { pass.getImageData = original; }
        c.dispose();
    });
    assert.ok(samples.capture);
    samples.disposed = await memory(session);
    assert.deepEqual(errors, []);
    const p95 = Object.fromEntries(["hover", "draw", "readback"].map(key =>
        [key, rows.map(r => r[key]).sort((a, b) => a - b)[94]]));
    console.log("Hover", run, p95);
    return { run, ...info, rate, point, samples, rows, p95 };
}

async function reopen(browser) {
    const { page, check, errors } = await host(browser, viewport);
    const session = await browser.newBrowserCDPSession();
    // Separate diagnostic. Never force collection in the normal retention run.
    const heap = mode === "reopen-gc" ? await page.context().newCDPSession(page) : undefined;
    async function collect() {
        if (!heap) return undefined;
        await heap.send("HeapProfiler.collectGarbage");
        const usage = await heap.send("Runtime.getHeapUsage");
        const dom = await heap.send("Memory.getDOMCounters");
        const live = await page.evaluate(() => Object.fromEntries(
            Object.entries(window.released ?? {}).map(([key, refs]) =>
                [key, refs.flatMap((r, i) => r.deref() ? [i + 1] : [])])));
        return { usage, dom, live };
    }
    const initialHeap = await collect();
    const idle = await memory(session), cycles = [];
    for (let cycle = 1; cycle <= 30; cycle++) {
        await page.evaluate(async messages => {
            window.plugin = await window.mount(messages);
            await window.draw(window.plugin);
        }, scene.messages);
        const info = await check();
        assert.deepEqual(info.viewport, [1920, 1080]);
        const { outputs, resources } = await page.evaluate(async ({ scene, stages }) => {
            const { c, Harness } = window;
            if (c.getStructureData().elementCount !== 1441 || c.trajectory.getTrajectoryState().currentFrame !== 0)
                throw Error("Wrong reopened structure");
            const result = await Harness.captureWallPublication(c, scene, {
                width: 800, height: 600, scale: 1, preset: "current", transparent: false,
            }, stages);
            // Keep the original bytes from this pass. A diagnostic rerender can
            // hide exactly the transient discrepancy that prompted the check.
            const outputs = stages ? { "-native": result.native, "-labels": result.withoutLegend, "": result.uri }
                : { "": result.uri };
            return { outputs, resources: c.plugin.canvas3d.webgl.resources.getByteCounts() };
        }, { scene, stages: mode === "reopen-stages" });
        for (const [suffix, uri] of Object.entries(outputs)) {
            assert.match(uri, /^data:image\/png;base64,/);
            writeFileSync(resolve(directory, `cycle-${cycle}${suffix}.png`), Buffer.from(uri.split(",")[1], "base64"));
        }
        await page.evaluate(async track => {
            if (track) {
                const refs = window.released ??= { controller: [], plugin: [], canvas: [] };
                refs.controller.push(new WeakRef(window.c));
                refs.plugin.push(new WeakRef(window.plugin));
                refs.canvas.push(new WeakRef(window.plugin.canvas3d.webgl.gl.canvas));
            }
            window.c.dispose();
            window.c = window.plugin = window.__controller = undefined;
            document.getElementById("root").replaceChildren();
            await new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)));
            if (document.querySelector("canvas")) throw Error("Detached renderer left a live canvas");
        }, !!heap);
        assert.deepEqual(errors, []);
        const collected = await collect();
        const disposed = await memory(session);
        cycles.push({ cycle, ...info, resources, disposed, collected });
        console.log("Cycle", cycle, disposed.rssKiB);
    }
    return { idle, initialHeap, cycles };
}

const results = [];
const reopening = ["reopen", "reopen-gc", "reopen-stages"].includes(mode);
const runs = reopening || mode === "collection" ? 1 : mode === "polling" ? 4 : 3;
for (let run = 1; run <= runs; run++) {
    const browser = await chromium.launch({ headless: true, executablePath: process.env.PW_CHROMIUM_BIN ?? "/usr/bin/google-chrome",
        args: ["--use-gl=angle", "--use-angle=gl-egl", "--disable-software-rasterizer"] });
    try {
        const result = isTcTIM ? await tctimOrbit(browser, host, memory, directory, run, mode === "tctim-hover")
            : mode === "polling" ? await polling(browser, host, scene, run)
            : mode === "gallery" ? await gallery(browser, host, scene, directory, run)
            : mode === "collection" ? await collection(browser, host, memory, scene)
            : reopening ? await reopen(browser) : await hover(browser, run);
        results.push({ browser: browser.version(), ...result });
    } finally { await browser.close(); }
}
writeFileSync(resolve(bundle, "measurements.json"), JSON.stringify(results, null, 2) + "\n");
