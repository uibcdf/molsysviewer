/** Receive the installed HP35 Movie on a mounted Jupyter canvas. */
import assert from "node:assert/strict";
import { readFile, writeFile } from "node:fs/promises";
import { createRequire } from "node:module";
import { join } from "node:path";
import { assertHp35Sample, digest, readHp35Inputs, readHp35Native } from "../molsysviewer/js/tests/perf/hp35-section-oracle.mjs";
import { traceHp35Mount } from "./_jupyter_hp35_mount.mjs";
import { checkGpuProcess, desktopWitness, gpuProcesses, tabVulkanArgs, visibleVulkan } from "./_jupyter_tab_gpu.mjs";

const config = JSON.parse(await readFile(process.env.MOLSYSVIEWER_JUPYTER_CAPTURE_SETTINGS, "utf8"));
const inputs = await readHp35Inputs(process.env.MOLSYSVIEWER_HP35_STUDY, process.env.MOLSYSVIEWER_HP35_FIXTURE);
const { plan } = inputs;
const baseline = config.profile === "scale-baseline";
const vulkan = baseline && process.env.MOLSYSVIEWER_HP35_VULKAN === "1";
const mountOnly = baseline || config.profile === "scale-movie-mount";
const systemVisit = process.env.MOLSYSVIEWER_HP35_SYSTEM_VISIT;
assert.ok(!systemVisit || mountOnly && ["baseline", "candidate", "viewport"].includes(systemVisit));
const systemNavigation = process.env.MOLSYSVIEWER_HP35_SYSTEM_NAVIGATION === "1";
assert.ok(!systemNavigation || systemVisit === "viewport");
const referenceDirectory = process.env.MOLSYSVIEWER_HP35_MP4_REFERENCE;
let reference;
if (referenceDirectory) {
    assert.ok(!mountOnly, "MP4 receiving requires the complete scale Movie profile");
    const sums = (await readFile(join(referenceDirectory, "SHA256SUMS"), "utf8")).split("\n");
    const observation = await readFile(join(referenceDirectory, "observations.json"));
    assert.ok(sums.includes(`${digest(observation)}  observations.json`));
    reference = JSON.parse(observation);
    assert.equal(reference.outcome, "passed");
    assert.equal(reference.archive.frames.length, 14);
}
const visible = visibleVulkan(vulkan);
const vulkanRoute = process.env.MOLSYSVIEWER_HP35_VULKAN_ROUTE ?? "compositor";
const { chromium } = createRequire(join(config.viewer_root, "molsysviewer/js/package.json"))("playwright");
const browser = await chromium.launch({
    headless: !visible,
    executablePath: process.env.PW_CHROMIUM_BIN || "/usr/bin/google-chrome",
    args: vulkan
        ? tabVulkanArgs(vulkanRoute, visible)
        : ["--enable-gpu", "--use-gl=angle", "--use-angle=gl-egl", "--disable-software-rasterizer"],
});
const report = { outcome: "failed", stage: "scale Movie open", chrome: browser.version(), seeks: [], page_errors: [] };
if (vulkan) report.vulkanRoute = vulkanRoute;
let page, cdp;
try {
    page = await browser.newPage({ viewport: { width: 1440, height: 1100 } });
    page.setDefaultTimeout(30_000);
    page.on("pageerror", error => report.page_errors.push(error.message));
    await page.addInitScript(() => {
        let runtime;
        const controllers = [];
        Object.defineProperty(window, "hp35Controllers", {
            get: () => controllers.map(reference => reference.deref()).filter(Boolean),
        });
        Object.defineProperty(window, "__molsysviewer_anywidget_runtime__", {
            configurable: true, get: () => runtime, set(value) {
                runtime = value;
                const Controller = value?.module?.MolSysViewerController;
                if (!Controller) return;
                const create = Controller.create;
                Controller.create = async function (...args) {
                    const settle = window.traceHp35Mount?.(args[3]?.model);
                    const controller = await create.apply(this, args);
                    settle?.(controller);
                    controllers.push(new WeakRef(controller));
                    return controller;
                };
            },
        });
    });
    await page.addInitScript({ content: `window.readHp35Native = ${readHp35Native.toString()}` });
    if (mountOnly) {
        const traceInputs = { atomCount: inputs.atomCount, meshCount: inputs.meshCount, plan, benchmark: baseline,
            detail: process.env.MOLSYSVIEWER_HP35_MOUNT_DETAIL === "1" };
        await page.addInitScript({ content: `window.hp35MountTraces = new Map();
            window.hp35MountInputs = ${JSON.stringify(traceInputs)};
            window.traceHp35Mount = ${traceHp35Mount.toString()};` });
    }
    cdp = await browser.newBrowserCDPSession();
    if (baseline) {
        report.gpu_processes = {};
        await checkGpuProcess(cdp, report, "startup");
    } else {
        report.gpu_pid = (await gpuProcesses(cdp))[0];
    }
    console.log(`Chromium GPU PID ${report.gpu_pid}`);
    await page.goto(`http://127.0.0.1:${config.port}/lab/tree/capture.ipynb?token=${config.token}`,
        { waitUntil: "domcontentloaded" });
    const cell = index => page.locator(".jp-NotebookPanel:visible .jp-Cell").nth(index);
    await cell(0).locator(".cm-content").waitFor();
    const no = page.getByRole("button", { name: "No", exact: true });
    if (await no.isVisible()) await no.click();
    await page.waitForFunction(() => window.jupyterapp?.shell.currentWidget?.sessionContext.session?.kernel);
    const pageMetrics = await page.context().newCDPSession(page);
    await pageMetrics.send("Performance.enable");

    function witness(viewerId) {
        return page.evaluate(readHp35Native, { indices: plan.atom_indices, viewerId });
    }

    async function mount(index) {
        const started = performance.now();
        const command = await page.evaluate(async index => {
            const app = window.jupyterapp;
            app.shell.currentWidget.content.activeCellIndex = index;
            const stamp = { event: "cell_dispatch", ms: performance.now(), epoch_ms: Date.now() };
            await app.commands.execute("notebook:run-cell");
            return stamp;
        }, index);
        const result = await page.evaluate(index => {
            const output = window.jupyterapp.shell.currentWidget.content.widgets[index].model.outputs.toJSON();
            const error = output.find(row => row.output_type === "error");
            const stdout = output.filter(row => row.output_type === "stream").map(row =>
                Array.isArray(row.text) ? row.text.join("") : row.text).join("");
            return { viewerId: stdout.match(/MSV_OPEN (\S+)/)?.[1], error: error?.traceback };
        }, index);
        assert.ok(result.viewerId, JSON.stringify(result.error));
        await cell(index).locator("[data-molsysviewer-canvas-output]").first().scrollIntoViewIfNeeded();
        const { viewerId } = result;
        await page.waitForFunction(({ index, viewerId, atoms }) => {
            const host = window.jupyterapp.shell.currentWidget.content.widgets[index].node;
            return window.hp35Controllers.some(c => host.contains(c.canvasHost) && c.canvasHost.isConnected
                && c.model.get("runtime_viewer_id") === viewerId && c.getStructureData()?.elementCount === atoms
                && c.scene._activeSections.length === 1 && c.readMovingVisualState()?.structure_index === 0);
        }, { index, viewerId, atoms: inputs.atomCount }, { timeout: 60_000 });
        const native = await witness(viewerId);
        assertHp35Sample(inputs, native, 0);
        const opened = { viewerId, ms: performance.now() - started, native };
        if (mountOnly) {
            await page.waitForFunction(viewerId => window.hp35MountTraces.get(viewerId)?.draw, viewerId);
            if (baseline) {
                await page.waitForFunction(id => {
                    const trace = window.hp35MountTraces.get(id);
                    return trace.pick || trace.pickError;
                }, viewerId);
            }
            const trace = await page.evaluate(id => window.hp35MountTraces.get(id), viewerId);
            if (baseline) {
                assert.ok(trace.pick, trace.pickError);
                opened.pick = trace.pick;
            }
            assertHp35Sample(inputs, trace.draw, 0);
            opened.trace = { events: [command, ...trace.events], draw: trace.draw };
        }
        return opened;
    }

    async function kernel(code) {
        const result = await page.evaluate(async code => {
            const kernel = window.jupyterapp.shell.currentWidget.sessionContext.session.kernel;
            const query = kernel.requestExecute({ code, stop_on_error: true });
            let stdout = "", failure;
            query.onIOPub = message => {
                if (message.header.msg_type === "stream") stdout += message.content.text;
                if (message.header.msg_type === "error") failure = message.content;
            };
            const reply = await query.done;
            return { line: stdout.split("\n").findLast(line => line.startsWith("MSV_HP35 ")),
                failure: failure ?? (reply.content.status === "ok" ? undefined : reply.content) };
        }, code);
        assert.ok(!result.failure && result.line, JSON.stringify(result.failure));
        return JSON.parse(result.line.slice("MSV_HP35 ".length));
    }

    async function memory() {
        const { metrics } = await pageMetrics.send("Performance.getMetrics");
        const { nodes, jsEventListeners } = await pageMetrics.send("Memory.getDOMCounters");
        const { rss_bytes } = await kernel("import psutil\nreport(dict(rss_bytes=psutil.Process().memory_info().rss))");
        return { kernel_rss_bytes: rss_bytes, page_heap_used_bytes: metrics.find(row => row.name === "JSHeapUsedSize").value,
            nodes, js_event_listeners: jsEventListeners };
    }

    async function visitSystem(viewerId) {
        const visit = await page.evaluate(async viewerId => {
            const controller = window.hp35Controllers.find(c => c.canvasHost.isConnected
                && c.model.get("runtime_viewer_id") === viewerId);
            const panel = controller.groupPanel;
            const body = panel.body;
            const strips = () => [...body.querySelectorAll("[data-molsysviewer-group-strip]")];
            const collapsed = !panel.isExpanded();
            const stripsBefore = strips().length;
            const started = performance.now();
            controller.setPanelMode("navigate", true);
            panel.openSection("system");
            const dom = performance.now() - started;
            await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
            const painted = performance.now() - started;
            const mounted = strips();
            const pressed = [...body.querySelectorAll('[data-molsysviewer-group-item][aria-pressed="true"]')]
                .map(node => node.getAttribute("aria-label") ?? node.textContent);
            const visible = mounted.length > 0 && mounted[0].getBoundingClientRect().width > 0;
            const pending = mounted.filter(strip => strip.tabIndex === 0).length;
            return { collapsed, strips_before: stripsBefore, strips_after: mounted.length, pending, pressed, visible,
                dom_ms: dom, two_frames_ms: painted };
        }, viewerId);
        assert.equal(visit.collapsed, true);
        assert.equal(visit.visible, true);
        assert.ok(visit.pressed.length > 0, "System must show the restored selection on its first opening");
        assert.equal(visit.strips_before, systemVisit === "baseline" ? visit.strips_after : 0);
        assert.equal(visit.strips_after, 2 * inputs.meshCount);
        if (systemVisit === "viewport") {
            assert.ok(visit.pending > 0 && visit.pending < visit.strips_after, "Mount only chains needed at opening");
        }
        const owner = [report.open, report.recovered].find(sample => sample?.viewerId === viewerId);
        owner.system_visit = visit;
        if (systemNavigation) visit.navigation = await exerciseDeferredChains(viewerId);
        await page.evaluate(id => window.hp35Controllers.find(c => c.canvasHost.isConnected
            && c.model.get("runtime_viewer_id") === id).setPanelMode("navigate", false), viewerId);
        assertHp35Sample(inputs, await witness(viewerId), 0);
    }

    async function exerciseDeferredChains(viewerId) {
        const navigation = await page.evaluate(async viewerId => {
            const controller = window.hp35Controllers.find(c => c.canvasHost.isConnected
                && c.model.get("runtime_viewer_id") === viewerId);
            const panel = controller.groupPanel;
            const strips = [...panel.body.querySelectorAll("[data-molsysviewer-group-strip]")];
            const chain = strip => strip.querySelector("[data-molsysviewer-group-strip-title]")
                .getAttribute("data-molsysviewer-group-strip-title");
            const next = strips.find(strip => strip.tabIndex === 0 && strip.previousElementSibling?.querySelector("button"));
            const last = strips.at(-1);
            if (!next || next === last || last.tabIndex !== 0) throw Error("Expected separate pending keyboard and scroll targets");
            const target = panel.systemPanel.groupsByChain.get(chain(last))[0];
            await controller.handleMessage({
                op: "add_label", tag: "hp35-late-chain-label",
                options: { text: "HP35 late chain", atom_indices: target.atom_indices, tag: "hp35-late-chain-label" },
            });
            if (last.querySelector("button")) throw Error("Adding a label must not build an offscreen chain");
            [...next.previousElementSibling.querySelectorAll("button")].at(-1).focus({ preventScroll: true });
            return { keyboard_chain: chain(next), scroll_chain: chain(last) };
        }, viewerId);
        const focusedChain = last => page.evaluate(({ viewerId, last }) => {
            const panel = window.hp35Controllers.find(c => c.canvasHost.isConnected
                && c.model.get("runtime_viewer_id") === viewerId).groupPanel;
            const focus = panel.body.getRootNode().activeElement;
            const strip = focus?.closest("[data-molsysviewer-group-strip]");
            const buttons = strip?.querySelectorAll("button") ?? [];
            return { chain: strip?.querySelector("[data-molsysviewer-group-strip-title]")
                ?.getAttribute("data-molsysviewer-group-strip-title"), edge: focus === buttons[last ? buttons.length - 1 : 0] };
        }, { viewerId, last });
        await page.keyboard.press("Tab");
        assert.deepEqual(await focusedChain(false), { chain: navigation.keyboard_chain, edge: true });
        const last = page.locator("[data-molsysviewer-group-strip]")
            .filter({ has: page.locator(`[data-molsysviewer-group-strip-title="${navigation.scroll_chain}"]`) }).last();
        await last.evaluate(strip => { strip.parentElement.scrollLeft = strip.parentElement.scrollWidth; });
        try {
            await last.locator("[data-molsysviewer-group-item]").first().waitFor({ state: "attached", timeout: 10_000 });
        } catch (error) {
            const state = await last.evaluate(strip => ({
                pending: strip.tabIndex === 0,
                scrollLeft: strip.parentElement.scrollLeft,
                scrollWidth: strip.parentElement.scrollWidth,
                viewport: strip.parentElement.clientWidth,
                bounds: strip.getBoundingClientRect().toJSON(),
            }));
            throw Error(`Scrolling to chain ${navigation.scroll_chain} did not mount its controls: ${JSON.stringify(state)}`, { cause: error });
        }
        const labels = await last.locator("[data-molsysviewer-group-label]").evaluateAll(badges => badges.map(badge => ({
            title: badge.closest("button").title, badge: badge.textContent.trim(),
        })));
        assert.deepEqual(labels, [{ title: "HP35 late chain", badge: "L" }], "Late-mounted group annotation");
        const previousChain = await last.evaluate(last => {
            const previous = [...last.parentElement.children].find(strip => strip.tabIndex === 0
                && strip.nextElementSibling?.querySelector("button"));
            if (!previous) return null;
            previous.nextElementSibling.querySelector("button").focus({ preventScroll: true });
            return previous.querySelector("[data-molsysviewer-group-strip-title]")
                .getAttribute("data-molsysviewer-group-strip-title");
        });
        assert.ok(previousChain, "There must still be an unmounted chain immediately before a mounted one");
        await page.keyboard.press("Shift+Tab");
        assert.deepEqual(await focusedChain(true), { chain: previousChain, edge: true });
        return { ...navigation, reverse_keyboard_chain: previousChain };
    }

    async function seek(owner, time) {
        const result = await kernel(`from time import monotonic
started = monotonic()
sample = await ${owner}.movie.seek_async(${time})
report(dict(sample=sample, seconds=monotonic() - started))`);
        const viewerId = owner === "view" ? report.open.viewerId : report.recovered.viewerId;
        const native = await witness(viewerId);
        assert.equal(result.sample.time_ms, time);
        assert.equal(result.sample.structure_index, native.frame);
        const maximumError = assertHp35Sample(inputs, native, time);
        report.seeks.push({ owner, time_ms: time, seek_ms: 1000 * result.seconds, native,
            max_coordinate_error_angstrom: maximumError });
    }

    report.open = await mount(0);
    if (mountOnly) {
        const mounts = [report.open];
        if (baseline) {
            assert.match(report.open.native.renderer, /NVIDIA.*RTX 2080 Ti/);
            if (vulkan) assert.match(report.open.native.renderer, /Vulkan/);
            if (visible) report.desktop = await desktopWitness(page);
            await checkGpuProcess(cdp, report, "picked");
            const id = report.open.viewerId;
            report.stage = "scale Movie close";
            report.viewport = page.viewportSize();
            // A first draw and a valid pick can occur during Mol* auto-fit.
            // Only compare pixels after the camera and temporal samples settle.
            // Keep this wait outside both opening measurements.
            const settled = () => page.waitForFunction(id => {
                const c = window.hp35Controllers.find(c => c.model.get("runtime_viewer_id") === id);
                const canvas = c.plugin.canvas3d;
                if (canvas.camera.transition.inTransition || canvas.commitQueueSize.value !== 0
                    || c.plugin.state.data.behaviors.isUpdating.value) {
                    window.hp35Quiet = undefined;
                    return false;
                }
                const last = canvas.didDraw.value;
                if (window.hp35Quiet?.last !== last) window.hp35Quiet = { last, since: performance.now() };
                return performance.now() - window.hp35Quiet.since >= 350;
            }, id);
            await settled();
            assert.deepEqual(await witness(id), report.open.native);
            report.scene = await page.evaluate(id => {
                const c = window.hp35Controllers.find(c => c.model.get("runtime_viewer_id") === id);
                const canvas = c.plugin.canvas3d;
                const { width, height } = c.plugin.canvas3dContext.canvas;
                return { width, height, runtime: c.model.get("runtime_bundle_digest"),
                    camera: c.getCameraSnapshot(), lastDraw: canvas.didDraw.value,
                    objects: canvas.getRenderObjects().length,
                    discRadius: c.scene._sectionGizmos.get("hp35-sweep")?.radius,
                    bounds: { center: [...canvas.boundingSphereVisible.center], radius: canvas.boundingSphereVisible.radius },
                    resources: canvas.webgl.resources.getByteCounts() };
            }, id);
            const pixels = await cell(0).locator("[data-molsysviewer-canvas-output] canvas").first()
                .screenshot({ path: join(config.output, "canvas.png") });
            const captured = await page.evaluate(id => {
                const c = window.hp35Controllers.find(c => c.model.get("runtime_viewer_id") === id);
                return { camera: c.getCameraSnapshot(), lastDraw: c.plugin.canvas3d.didDraw.value };
            }, id);
            assert.deepEqual(captured, { camera: report.scene.camera, lastDraw: report.scene.lastDraw });
            report.scene.png = digest(pixels);

            // A separate diagnostic after collecting the unmodified first view.
            // Standardize only the camera, retaining the original native gizmo.
            const pose = await kernel("report(_recipe['baseline']['camera'])");
            await page.evaluate(({ id, pose }) => {
                const c = window.hp35Controllers.find(c => c.model.get("runtime_viewer_id") === id);
                const canvas = c.plugin.canvas3d;
                const distance = Math.hypot(...pose.position.map((x, i) => x - pose.target[i]));
                const radius = distance * Math.sin(canvas.camera.state.fov / 2);
                canvas.camera.setState({ ...pose, radius, radiusMax: radius }, 0);
                canvas.requestDraw();
                window.hp35Quiet = undefined;
            }, { id, pose });
            await settled();
            assert.deepEqual(await witness(id), report.open.native);
            const fixed = await page.evaluate(id => {
                const c = window.hp35Controllers.find(c => c.model.get("runtime_viewer_id") === id);
                return { camera: c.getCameraSnapshot(), lastDraw: c.plugin.canvas3d.didDraw.value,
                    discRadius: c.scene._sectionGizmos.get("hp35-sweep")?.radius };
            }, id);
            assert.deepEqual(fixed.camera.position, pose.position);
            assert.deepEqual(fixed.camera.target, pose.target);
            assert.equal(fixed.discRadius, report.scene.discRadius);
            assert.ok(fixed.lastDraw > report.scene.lastDraw);
            const controlled = await cell(0).locator("[data-molsysviewer-canvas-output] canvas").first()
                .screenshot({ path: join(config.output, "fixed.png") });
            report.fixed = { ...fixed, png: digest(controlled) };
            report.memory = { opened: await memory() };
            report.timing = await kernel(`import resource
confirm_source(view)
verified = observe('end')
view.viewer.close()
view.close()
report(dict(python=_mount_traces, closed=view.closed, pid=os.getpid(),
    runtime=verified['runtime'], kernel_peak_rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024))`);
            assert.equal(report.scene.runtime, report.timing.runtime);
            await page.waitForFunction(() => !document.querySelector("[data-molsysviewer-canvas-output]"));
            await pageMetrics.send("HeapProfiler.collectGarbage");
            report.memory.closed = await memory();
            report.remaining = await page.evaluate(() => window.hp35Controllers.length);
            assert.equal(report.remaining, 0, "A closed HP35 controller is still reachable after GC");
            await checkGpuProcess(cdp, report, "closed");
        } else {
            if (systemVisit) await visitSystem(report.open.viewerId);
            report.stage = "scale Movie recovery";
            report.recovered = await mount(1);
            mounts.push(report.recovered);
            assert.notEqual(report.recovered.viewerId, report.open.viewerId);
            if (systemVisit) await visitSystem(report.recovered.viewerId);
            report.timing = await kernel(`confirm_source(restored)
restored.close()
end = observe('end', baseline=_baseline)
report(dict(python=_mount_traces, closed=view.closed and restored.closed, pid=os.getpid(),
    loaded=len(end['loaded_modules'])))`);
        }
        assert.equal(report.timing.closed, true);
        for (const mount of mounts) {
            const py = report.timing.python[mount.viewerId];
            const browser = mount.trace.events;
            for (const event of ["session_load_start", "session_load_end", "structure_extract_start",
                "structure_extract_end", "h5msm_start", "h5msm_end", "display", "serialize_start",
                "serialize_end", "structure_data_begin_send"]) {
                assert.equal(py.filter(row => row.event === event).length, 1, event);
            }
            for (const event of ["ready", "controller_start", "controller_ready", "structure_data_begin_received",
                "native_load_start", "native_load_end", "first_confirmed_draw"]) {
                assert.equal(browser.filter(row => row.event === event).length, 1, event);
            }
            if (baseline && process.env.MOLSYSVIEWER_EXPERIMENTAL_TYPED_TOPOLOGY === "1") {
                const begin = py.find(row => row.event === "structure_data_begin_send");
                const metadata = browser.find(row => row.event === "structure_data_begin_received");
                assert.equal(begin.topology, 2);
                assert.ok(begin.bytes > 0 && begin.bytes === metadata.bytes);
                assert.equal(browser.filter(row => row.event === "structure_data_begin_ack").length, 1);
                for (const step of ["project_start", "project_end", "encode_start", "encode_end"]) {
                    assert.equal(py.filter(row => row.event === step).length, 1, step);
                }
            }
            const sent = py.filter(row => row.event === "structure_data_chunk_send").map(row => row.bytes);
            const received = browser.filter(row => row.event === "structure_data_chunk_received").map(row => row.bytes);
            assert.equal(received.reduce((sum, bytes) => sum + bytes, 0), inputs.transferBytes);
            assert.deepEqual(sent, received);
        }
        assert.deepEqual(report.page_errors, []);
        report.outcome = "passed";
        console.log("HP35 Movie: verified native draw and matched buffers for", mounts.length, "mounts.");
    } else {
        await receiveMovie();
    }

    async function receiveMovie() {
        const { viewerId } = report.open;
        report.memory = { opened: await memory() };
        report.stage = "scale Movie seek";
        for (const time of [0, 1699, 1700, 3400, 5100, 2990]) await seek("view", time);

        report.stage = "scale Movie preview";
        await kernel("await view.movie.seek_async(0)\npreview = asyncio.create_task(view.movie.play_async())\nreport(True)");
        await page.waitForFunction(viewerId => window.hp35Controllers.some(c => c.model.get("runtime_viewer_id") === viewerId
            && c.trajectory.getTrajectoryState().currentFrame === 5), viewerId);
        const paused = await kernel("paused = await view.movie.pause_async()\nawait preview\nreport(paused)");
        const pausedNative = await witness(viewerId);
        report.preview = { paused, pausedNative };
        assert.ok(paused.time_ms >= 1700 && paused.time_ms < 5100);
        assertHp35Sample(inputs, pausedNative, paused.time_ms);
        const played = await kernel("started = monotonic()\nplayed = await view.movie.play_async(start_time_ms=paused['time_ms'])\nreport(dict(sample=played, seconds=monotonic()-started))");
        const endNative = await witness(viewerId);
        assert.equal(played.sample.time_ms, plan.duration_ms);
        assertHp35Sample(inputs, endNative, played.sample.time_ms);
        Object.assign(report.preview, { played, endNative });

        report.stage = "scale Movie export";
        await page.evaluate(({ viewerId, indices }) => {
            const c = window.hp35Controllers.find(c => c.model.get("runtime_viewer_id") === viewerId);
            const render = c.getImageDataUri;
            const captures = [];
            c.getImageDataUri = async function (options) {
                const native = window.readHp35Native({ indices, viewerId });
                const started = performance.now();
                const png = await render.call(this, options);
                const pngBytes = Uint8Array.from(atob(png.split(",")[1]), letter => letter.charCodeAt(0));
                const hash = await crypto.subtle.digest("SHA-256", pngBytes);
                const checksum = Array.from(new Uint8Array(hash), byte => byte.toString(16).padStart(2, "0")).join("");
                captures.push({ native, png_sha256: checksum, capture_ms: performance.now() - started,
                    width: options.width, height: options.height });
                return png;
            };
            window.finishHp35Captures = () => {
                c.getImageDataUri = render;
                delete window.finishHp35Captures;
                return captures;
            };
        }, { viewerId, indices: plan.atom_indices });
        const output = await kernel(reference ? "report(await capture_mp4())" : "report(await capture())");
        if (reference) report.video = output;
        else report.archive = output;
        const pngFrames = reference ? reference.archive.frames : output.frames;
        report.captures = await page.evaluate(() => window.finishHp35Captures());
        assert.equal(report.captures.length, 14);
        for (const [index, capture] of report.captures.entries()) {
            assert.equal(output.progress[index].frame_index, index);
            assert.equal(output.progress[index].time_ms, 500 * index);
            assert.deepEqual([capture.width, capture.height], [640, 480]);
            assert.equal(capture.png_sha256, pngFrames[index].png_sha256, `PNG capture at sample ${index}`);
            assertHp35Sample(inputs, capture.native, 500 * index);
        }
        report.memory.exported = await memory();

        report.stage = "scale Movie recovery";
        report.recovered = await mount(1);
        assert.notEqual(report.recovered.viewerId, viewerId);
        for (const time of [6800, 3400, 0]) await seek("restored", time);
        report.memory.reopened = await memory();
        report.close = await kernel(`confirm_source(restored)
closed = release_movie_views()
end = observe('end', baseline=_baseline)
report(dict(closed=closed, retained_at_close=close_status(),
    pid=os.getpid(), loaded=len(end['loaded_modules'])))`);
        assert.equal(report.close.closed, true);
        await page.waitForFunction(ids => !window.hp35Controllers.some(c => c.canvasHost.isConnected
            && ids.includes(c.model.get("runtime_viewer_id"))), [viewerId, report.recovered.viewerId]);
        await pageMetrics.send("HeapProfiler.collectGarbage");
        report.memory.closed = await memory();
        report.close.retained_after_idle = await kernel("report(close_status())");
        assert.deepEqual(report.page_errors, []);
        report.outcome = "passed";
        const media = reference ? "MP4 encoding from fourteen reference-matched PNG captures" : "fourteen PNG captures";
        console.log(`HP35 Movie: nine seeks, pause/resume, ${media} and independent recovery passed.`);
    }
} catch (error) {
    report.error_type = error.name;
    console.error(report.stage, error.message);
    if (baseline && cdp) report.gpu_at_failure = await gpuProcesses(cdp).catch(() => null);
    process.exitCode = 1;
} finally {
    await writeFile(join(config.output, "observations.json"), JSON.stringify(report, null, 2) + "\n");
    await browser.close();
}
