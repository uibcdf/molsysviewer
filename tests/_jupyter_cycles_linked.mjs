/** Receive two linked 181L panes and reconnect their actual kernel WebSocket. */
import assert from "node:assert/strict";
import { writeFile } from "node:fs/promises";
import { join } from "node:path";

export async function trackKernelTransport(page) {
    let offline = false;
    let attempts = 0;
    let channel;
    await page.routeWebSocket(url => url.pathname.endsWith("/channels"), async route => {
        attempts++;
        if (offline) await route.close({ code: 4001, reason: "Receiving transport offline" });
        else {
            const server = route.connectToServer();
            channel = { route, server };
        }
    });
    return {
        count: () => attempts,
        async disconnect() {
            offline = true;
            const status = { code: 4001, reason: "Receiving transport offline" };
            await Promise.all([channel.route.close(status), channel.server.close(status)]);
        },
        reconnect() { offline = false; },
    };
}

export async function receiveLinkedCycles({ page, kernel, config, report, setStage, transport }) {
    const phase = name => { setStage(name); console.log(name); };
    const call = (intent, index = 0, delta = 0) =>
        kernel(`print('MSV_CAPTURE_JSON '+json.dumps(await linked_call(${JSON.stringify(intent)},${index},${JSON.stringify(delta)})))`);
    const identity = await call("identity");
    const panels = page.locator(".molsysviewer-linked-cycles-preview");
    await page.waitForFunction(({ views, atoms }) => {
        const controllers = views.map((id, index) => window.__captureControllers.find(c => !c.disposed
            && c.model?.get("runtime_viewer_id") === id && c.getStructureData()?.elementCount === atoms[index]));
        if (!controllers.every(Boolean)) return false;
        window.__linkedControllers = controllers;
        return true;
    }, identity);
    const renderer = await page.evaluate(() => {
        const gl = window.__linkedControllers[0].plugin.canvas3d.webgl.gl;
        return gl.getParameter(gl.getExtension("WEBGL_debug_renderer_info").UNMASKED_RENDERER_WEBGL);
    });
    if (process.env.MOLSYSVIEWER_LINKED_PHYSICAL_GPU === "1") assert.match(renderer, /NVIDIA/);
    const labels = page.getByText("Refined · linked Cycles", { exact: true });
    await labels.nth(identity.views.length - 1).waitFor({ timeout: 45_000 });
    const initial = await call("ledger");
    if (identity.tctim) {
        phase("Measured TcTIM linked still with two independent sections");
        const sections = await call("two_sections");
        let selected;
        for (let i = 0; i < 70; i++) {
            const [stream] = await call("ledger");
            selected = stream.at(-1);
            if (selected.quality === "Refined" && selected.observation.live_sections.length === 2) break;
            await new Promise(resolve => setTimeout(resolve, 200));
        }
        assert.equal(selected.quality, "Refined");
        assert.deepEqual(selected.observation.live_sections.map(row => row.tag), sections.map(row => row.tag));
        const original = initial[0].at(-1).observation;
        const geometry = selected.observation.section_geometry;
        assert.equal(geometry.scalar_sites.length, 68);
        assert.deepEqual(geometry.scalar_sites, original.section_geometry.scalar_sites);
        assert.ok(geometry.structure.every(([, , margins]) => margins.length === 2 && margins.every(m => m < 2e-4)));
        assert.notDeepEqual(geometry.structure.map(row => row[1]), original.section_geometry.structure.map(row => row[1]));
        assert.notEqual(selected.observation.png_sha256, original.png_sha256);
        assert.equal(await call("close"), true);
        report.cycles_linked_cases = 1;
        await writeFile(join(config.output, "tctim-observations.json"),
            JSON.stringify({ identity, renderer, initial, sections, selected }, null, 2) + "\n");
        return;
    }
    assert.equal(initial[0].at(-1).observation.png_sha256, initial[1].at(-1).observation.png_sha256);
    assert.equal(initial[1][0].worker_pid, initial[1][1].worker_pid);
    assert.notEqual(initial[0][0].worker_pid, initial[0][1].worker_pid);

    phase("Linked native camera and 181L section");
    const camera = await page.evaluate(() => {
        const control = window.__linkedControllers[0];
        const start = control.getCameraSnapshot();
        const pose = { ...start, position: [start.position[0] + 11, start.position[1], start.position[2]] };
        control.setCameraSnapshot(pose, 0);
        return pose;
    });
    const point = await call("section", 0, 0.5);
    const pointAngstrom = point.map(value => value * 10);
    const newSection = async () => {
        for (let i = 0; i < 100; i++) {
            const ledger = await call("ledger");
            const reading = ledger[0].at(-1);
            if (reading.quality === "Refined" && reading.revision > initial[0].at(-1).revision) return ledger;
            await new Promise(resolve => setTimeout(resolve, 150));
        }
        assert.fail(`The new camera and section did not refine: ${JSON.stringify(await call("state"))}`);
    };
    const changed = await newSection();
    const fresh = changed[0].at(-1).observation;
    assert.deepEqual(fresh.live_sections[0].point_angstrom, pointAngstrom);
    assert.ok(Math.abs(fresh.live_camera.position[0] - camera.position[0]) < 1e-4);
    assert.notEqual(fresh.png_sha256, initial[0].at(-1).observation.png_sha256);
    assert.deepEqual(fresh.section_geometry.wall, initial[0].at(-1).observation.section_geometry.wall);
    assert.notDeepEqual(fresh.section_geometry.structure, initial[0].at(-1).observation.section_geometry.structure);
    // Capture scheduling can produce additional validation receipts. The
    // second pane must keep the same camera, geometry, and visible image.
    for (const row of changed[1].slice(initial[1].length)) {
        assert.deepEqual(row.observation.live_sections, initial[1].at(-1).observation.live_sections);
        assert.deepEqual(row.observation.live_camera, initial[1].at(-1).observation.live_camera);
    }
    await panels.nth(0).getByText("Refined · linked Cycles", { exact: true }).waitFor();
    await panels.nth(1).getByText("Refined · linked Cycles", { exact: true }).waitFor();
    const idle = await call("idle");

    phase("Retire an in-flight render across kernel transport reconnect");
    await call("section", 1, -0.4);
    const inFlight = await call("active", 1);
    const attempts = transport.count();
    await transport.disconnect();
    try {
        await page.waitForFunction(() =>
            window.jupyterapp.shell.currentWidget.sessionContext.session.kernel.connectionStatus !== "connected");
        // Keep the actual comm unavailable longer than the pane's capture deadline.
        await new Promise(resolve => setTimeout(resolve, 3500));
    } finally {
        transport.reconnect();
    }
    await page.waitForFunction(() =>
        window.jupyterapp.shell.currentWidget.sessionContext.session.kernel.connectionStatus === "connected");
    assert.ok(transport.count() > attempts);
    let recovered;
    for (let i = 0; i < 100; i++) {
        recovered = await call("ledger");
        if (recovered.every((rows, index) =>
            rows.at(-1).quality === "Refined" && rows.at(-1).revision >= changed[index].at(-1).revision + 2)) break;
        await new Promise(resolve => setTimeout(resolve, 150));
    }
    assert.ok(recovered.every((rows, index) => rows.at(-1).revision >= changed[index].at(-1).revision + 2));
    const reopened = recovered[0].at(-1).observation;
    assert.deepEqual(reopened.live_sections, fresh.live_sections);
    assert.deepEqual(reopened.section_geometry, fresh.section_geometry);
    for (const axis of ["position", "target", "up"]) {
        assert.ok(reopened.live_camera[axis].every((x, i) => Math.abs(x - fresh.live_camera[axis][i]) < 5e-4),
            `Recovered ${axis}: ${reopened.live_camera[axis]} from ${fresh.live_camera[axis]}`);
    }
    assert.notEqual(recovered[1].at(-1).worker_pid, inFlight);
    assert.equal(await call("retired", 1, inFlight), true);
    assert.equal((await call("identity")).pid, identity.pid);

    phase("Publish the approved 181L shot while moving the canvas and section");
    const approved = await call("approve");
    const edited = await call("section", 0, -0.45);
    await page.evaluate(() => {
        const control = window.__linkedControllers[0];
        const pose = control.getCameraSnapshot();
        control.setCameraSnapshot({ ...pose, position: [pose.position[0] + 6, ...pose.position.slice(1)] }, 0);
    });
    const final = await call("final");
    assert.deepEqual(final.live_camera, approved.recipe.camera);
    assert.deepEqual(final.live_sections, approved.recipe.sections);
    assert.notDeepEqual(final.live_sections[0].point_angstrom, edited.map(value => value * 10));
    assert.equal(final.approved_preview.png_sha256, approved.sha256);

    phase("Measure three preview modes on the same physical or software canvas");
    await call("mode", 1, "off");
    const navigation = [];
    for (const mode of ["off", "fresh", "reused"]) {
        await call("mode", 0, mode);
        if (mode !== "off") await call("active", 0);
        const timings = await page.evaluate(async () => {
            const control = window.__linkedControllers[0];
            const canvas = control.plugin.canvas3d;
            const saved = control.getCameraSnapshot();
            const applied = async target => new Promise((resolve, reject) => {
                const started = performance.now();
                const timer = setTimeout(() => { draw.unsubscribe(); reject(Error("Mol* pose did not draw.")); }, 3000);
                const draw = canvas.didDraw.subscribe(() => {
                    const actual = control.getCameraSnapshot();
                    if (Math.abs(actual.position[0] - target.position[0]) > 1e-4) return;
                    clearTimeout(timer);
                    draw.unsubscribe();
                    resolve(performance.now() - started);
                });
                control.setCameraSnapshot(target, 0);
                canvas.requestDraw();
            });
            const timings = [];
            for (let step = 1; step <= 16; step++) {
                const position = [...saved.position];
                position[0] += step * 0.12;
                timings.push(await applied({ ...saved, position }));
            }
            await applied(saved);
            return timings;
        });
        const p95 = [...timings].sort((a, b) => a - b)[Math.ceil(timings.length * 0.95) - 1];
        navigation.push({ mode, elapsedMs: timings, p95 });
    }
    assert.equal(await call("close"), true);
    report.cycles_linked_cases = 6;
    await writeFile(join(config.output, "linked-observations.json"), JSON.stringify({
        identity, renderer, initial, changed, idle, recovered, inFlight, approved, final, navigation,
        channelAttempts: transport.count(),
    }, null, 2) + "\n");
}
