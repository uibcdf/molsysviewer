/** Drive the prepared Cycles controls through the native Jupyter comm. */
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFile, writeFile } from "node:fs/promises";
import { join } from "node:path";
import { setTimeout as pause } from "node:timers/promises";

export async function receiveJupyterCycles({ browser, page, kernel, config, report, setStage }) {
    const call = intent => kernel(`print('MSV_CAPTURE_JSON ' + json.dumps(await cycles(${JSON.stringify(intent)})))`);
    const identity = await call("identity");
    await page.waitForFunction(({ id, atoms }) => {
        const c = window.__captureControllers.find(candidate => !candidate.disposed
            && candidate.model?.get("runtime_viewer_id") === id);
        const canvas = c?.plugin.canvas3dContext?.canvas;
        if (c?.getStructureData()?.elementCount !== atoms
            || !canvas?.isConnected || !canvas.closest("[data-molsysviewer-canvas-output]")) return false;
        window.__cyclesController = c;
        return true;
    }, { id: identity.viewer, atoms: identity.atom_count });
    // The structure can arrive before the saved camera in a real notebook.
    await page.waitForFunction(saved => {
        const c = window.__cyclesController;
        const actual = c.getCameraSnapshot();
        return !c.plugin.canvas3d.camera.transition.inTransition
            && ["position", "target", "up"].every(key =>
                actual[key].every((value, index) => value === saved[key][index]));
    }, identity.camera);
    const renderStructuralMovie = async (label, filename) => {
        await page.evaluate(() => {
            const c = window.__cyclesController;
            c.groupPanel.openSection("movie");
        });
        await page.getByRole("tab", { name: "Export", exact: true }).click();
        const engine = page.getByLabel("Render engine", { exact: true });
        assert.deepEqual(await engine.locator("option").evaluateAll(options => options.map(option => option.value)),
            ["molstar", "structural_cycles"]);
        await engine.selectOption("structural_cycles");
        await page.getByText(label, { exact: true }).waitFor();
        const path = join(config.output, filename);
        await page.getByLabel("Cycles MP4 path in Python session", { exact: true }).fill(path);
        await page.getByRole("button", { name: "Render Cycles Movie", exact: true }).click();
        await page.getByText(/^Saved .*Blender Cycles$/).waitFor({ timeout: 90_000 });
        const result = await call("structural-movie-complete");
        assert.equal(result.path, path);
        assert.equal(result.fps, 2);
        assert.equal(result.codec, "h264");
        return result;
    };
    if (identity.case === "structural-video" || identity.case === "studio-structural") {
        setStage("Prepare six structural Movie projects");
        const movie = await call("prepare-live-movie");
        assert.deepEqual(movie.frames.map(frame => [frame.time_ms, frame.capture.structure_index]),
            [[0, 3], [500, 4], [1000, 5], [1500, 3], [2000, 4], [2500, 5]]);
        assert.equal(new Set(movie.frames.map(frame => frame.capture.camera.position[0])).size, 6);
        assert.equal(new Set(movie.frames.map(frame => frame.capture.sections[0].point_angstrom[0])).size, 6);
        assert.ok(movie.frames.every(frame => frame.capture.sections[0].invert));
        let studio;
        if (identity.case === "studio-structural") {
            assert.deepEqual(movie.frames.map(frame => frame.capture.annotations.map(row => row.atom_index)),
                [[11], [11], [11], [], [11], [11]]);
            setStage("Render annotated structural Cycles Movie from Studio");
            await page.evaluate(() => {
                const c = window.__cyclesController;
                c.setPanelMode("navigate", true);
                c.groupPanel.setExpanded(true);
            });
            studio = await renderStructuralMovie("642 × 482 · CPU · 2 fps · Atom callouts", "studio-structural.mp4");
            assert.equal(await call("edit-structural-movie"), null);
            await page.getByRole("button", { name: "Export Movie", exact: true }).waitFor();
            assert.equal(await page.getByLabel("Render engine", { exact: true }).count(), 0);
        }
        assert.equal(await call("close"), true);
        await page.waitForFunction(() => window.__cyclesController.disposed);
        report.cycles_cases = 1;
        await writeFile(join(config.output, "cycles-notebook.json"), JSON.stringify({
            identity, chrome: browser.version(), movie, studio, projectsReopened: 6, closed: true,
        }, null, 2) + "\n");
        return;
    }
    await page.evaluate(() => {
        const c = window.__cyclesController;
        c.setPanelMode("navigate", true);
        c.groupPanel.setExpanded(true);
        c.groupPanel.openSection("export");
    });

    const card = page.locator("[data-molsysviewer-cycles-still]");
    const phase = async value => {
        const expected = page.locator(`[data-molsysviewer-cycles-phase="${value}"]`);
        const outcome = value === "complete"
            ? expected.or(page.locator('[data-molsysviewer-cycles-phase="error"]'))
            : expected;
        await outcome.waitFor({ state: "visible", timeout: value === "complete" ? 90_000 : 18_000 });
        if (value === "complete" && !await expected.isVisible()) {
            throw new Error(await card.getByRole("status").innerText());
        }
    };
    const camera = () => page.evaluate(() => {
        const { position, target, up, mode, fov } = window.__cyclesController.getCameraSnapshot();
        return { position, target, up, mode, fov };
    });
    const setCamera = async snapshot => {
        await page.evaluate(pose => window.__cyclesController.setCameraSnapshot(pose, 0), snapshot);
        await page.waitForFunction(expected => {
            const c = window.__cyclesController;
            const actual = c.getCameraSnapshot();
            return !c.plugin.canvas3d.camera.transition.inTransition
                && actual.mode === expected.mode && actual.fov === expected.fov
                && ["position", "target", "up"].every(key =>
                    actual[key].every((value, index) => value === expected[key][index]));
        }, snapshot);
        return camera();
    };
    const start = device => card.getByRole("button", { name: `Render with Cycles (${device})`, exact: true }).click();
    const waitForBlender = async () => {
        const deadline = performance.now() + 9000;
        do {
            const state = await call("state");
            if (state.children.length) return state.children;
            await pause(65);
        } while (performance.now() < deadline);
        throw new Error("The real Blender child did not appear in the Jupyter kernel.");
    };
    const expectImage = async (receipt, filename, device) => {
        await page.locator(`[data-molsysviewer-cycles-sha256="${receipt.png_sha256}"] img`).waitFor();
        assert.match(await card.locator("[data-molsysviewer-cycles-device]").innerText(), device);
        const download = page.waitForEvent("download");
        await card.getByRole("link", { name: "Download Cycles PNG" }).click();
        const path = join(config.output, filename);
        await (await download).saveAs(path);
        assert.equal(createHash("sha256").update(await readFile(path)).digest("hex"), receipt.png_sha256);
    };
    await phase("idle");
    if (identity.case === "structural-181l") {
        setStage("181L refuses an incompatible executable before capture");
        const original = await camera();
        await call("configure-invalid-live-still");
        await start("CPU");
        await phase("error");
        assert.match(await card.getByRole("status").innerText(), /Blender did not report its version and Cycles capability/);
        assert.equal(await call("check-invalid-live-still"), true);
        assert.deepEqual(await call("state"), { children: [], receipt: null, pending_requests: 0, active_job: null });
        assert.deepEqual(await camera(), original);

        setStage("181L structural still in Studio");
        await call("cpu");
        await phase("idle");
        await start("CPU");
        await phase("complete");
        const still = await call("inspect-live-still");
        assert.equal(still.capture.sections[0].tag, "open-channel");
        await expectImage(still.render, "181l-cpu.png", /CPU/);
        await page.screenshot({ path: join(config.output, "jupyter-live-still.png") });

        setStage("181L structural Movie in Studio");
        const movie = await call("prepare-live-movie");
        assert.deepEqual(movie.frames.map(frame => [frame.time_ms, frame.capture.structure_index]),
            [[0, 0], [500, 0], [1000, 0]]);
        assert.equal(new Set(movie.frames.map(frame => frame.capture.camera.position[0])).size, 3);
        assert.ok(movie.frames.every(frame => frame.capture.sections[0].tag === "open-channel"));
        const studio = await renderStructuralMovie("480 × 360 · CPU · 2 fps", "studio-181l.mp4");
        assert.equal(await call("close"), true);
        await page.waitForFunction(() => window.__cyclesController.disposed);
        report.cycles_cases = 1;
        await writeFile(join(config.output, "cycles-notebook.json"), JSON.stringify({
            identity, chrome: browser.version(), still, movie, studio, projectsReopened: 4, closed: true,
        }, null, 2) + "\n");
        return;
    }
    if (identity.case === "live") {
        setStage("Studio prepares its live Cycles project");
        const frozen = await camera();
        await start("CPU");
        await phase("complete");
        const { receipt, children, pending_requests } = await call("state");
        assert.deepEqual(children, []);
        assert.equal(pending_requests, 0);
        const still = await call("inspect-live-still");
        const { position, target, up, mode, fov } = still.capture.camera;
        assert.deepEqual({ position, target, up, mode, fov }, frozen);
        assert.equal(still.capture.structure_index, 3);
        assert.equal(still.capture.sections.length, 1);
        assert.equal(still.capture.sections[0].invert, true);
        await expectImage(receipt, "live-cpu.png", /CPU/);
        await page.screenshot({ path: join(config.output, "jupyter-live-still.png") });
        report.cycles_cases = 1;

        setStage("Cancelled live Cycles bundle");
        await call("configure-live-cancel");
        await phase("idle");
        await start("CPU");
        await phase("rendering");
        await card.getByRole("button", { name: "Cancel Cycles render", exact: true }).click();
        await phase("cancelled");
        assert.equal(await call("check-live-cancel"), true);
        assert.deepEqual(await call("state"), { children: [], receipt, pending_requests: 0, active_job: null });
        report.cycles_cases++;

        setStage("Live structural Movie samples");
        const movie = await call("prepare-live-movie");
        assert.deepEqual(movie.frames.map(frame => [frame.time_ms, frame.capture.structure_index]), [[0, 3], [500, 4]]);
        assert.notDeepEqual(movie.frames[0].capture.camera.position, movie.frames[1].capture.camera.position);
        assert.notEqual(movie.frames[0].capture.geometry_sha256, movie.frames[1].capture.geometry_sha256);
        assert.ok(movie.frames.every(frame => frame.capture.sections[0].invert));
        assert.equal(await call("close"), true);
        await page.waitForFunction(() => window.__cyclesController.disposed);
        report.cycles_cases++;
        await writeFile(join(config.output, "cycles-notebook.json"), JSON.stringify({
            identity, chrome: browser.version(), still, movie, cancelled: true, closed: true,
        }, null, 2) + "\n");
        return;
    }
    setStage("Cycles CPU render");
    const posed = identity.case === "181L"
        ? { position: [37, -2, 60], up: [0, 1, 0] }
        : Object.fromEntries(["position", "target", "up", "mode"].map(key => [key, identity.camera[key]]));
    if (identity.case === "frozen") posed.position = posed.position.map((value, index) => value + [3, -1, 0][index]);
    const frozen = await setCamera({ ...await camera(), ...posed });
    await start("CPU");
    await phase("rendering");
    const cpuChild = await waitForBlender();
    const moved = await setCamera({ ...frozen, position: frozen.position.map((value, i) => value + [20, 21, -7][i]) });
    assert.ok((await call("state")).children.some(pid => cpuChild.includes(pid)));
    await phase("complete");
    const result = await call("state");
    const cpu = result.receipt;
    assert.equal(cpu.device, "CPU");
    if (identity.case === "frozen") {
        assert.equal(identity.structure_index, 3);
        assert.equal(cpu.source.source_frame, identity.structure_index);
        assert.equal(cpu.frozen_structure_index, identity.structure_index);
        assert.equal(cpu.source.session_sha256, identity.inputs.session);
        assert.notDeepEqual(frozen.position, identity.camera.position);
    } else assert.equal(cpu.source.pdb_id, identity.case);
    assert.deepEqual(cpu.live_camera, frozen);
    assert.equal(cpu.source_session_sha256, identity.inputs.session);
    assert.equal(cpu.project_sha256, identity.inputs.project);
    assert.deepEqual(await camera(), moved);
    assert.deepEqual(result.children, []);
    assert.equal(result.pending_requests, 0);
    await expectImage(cpu, `${identity.case}-jupyter-cpu.png`, /CPU/);
    await page.screenshot({ path: join(config.output, "jupyter-cpu.png") });
    report.cycles_cases = 1;

    setStage("Cycles CPU cancellation");
    await start("CPU");
    await phase("rendering");
    const cancelled = await waitForBlender();
    await card.getByRole("button", { name: "Cancel Cycles render", exact: true }).click();
    await phase("cancelled");
    const afterCancel = await call("state");
    assert.deepEqual(afterCancel, { children: [], receipt: cpu, pending_requests: 0, active_job: null });
    assert.equal(await card.getAttribute("data-molsysviewer-cycles-sha256"), cpu.png_sha256);
    assert.deepEqual(await camera(), moved);
    report.cycles_cases++;

    setStage("Cycles unavailable GPU");
    await call("unavailable");
    await phase("idle");
    await call("watch-unavailable");
    await start("OptiX");
    await phase("error");
    const unavailable = await card.getByRole("status").innerText();
    assert.match(unavailable, /selected OptiX GPU is unavailable/);
    const unavailableWitness = await call("finish-watch");
    assert.deepEqual(unavailableWitness, { blender_pids: [], compute: [] });
    assert.deepEqual(await call("state"), afterCancel);
    assert.equal(await card.getAttribute("data-molsysviewer-cycles-sha256"), cpu.png_sha256);
    report.cycles_cases++;

    let optix = { status: "device not selected" };
    if (identity.gpu) {
        setStage("Cycles OptiX render");
        await call("optix");
        await phase("idle");
        const gpuCamera = await setCamera(frozen);
        assert.deepEqual(gpuCamera, frozen);
        await call("watch-optix");
        await start("OptiX");
        await phase("complete");
        const witness = await call("finish-watch");
        const state = await call("state");
        assert.deepEqual(state.children, []);
        assert.equal(state.pending_requests, 0);
        const receipt = state.receipt;
        assert.equal(receipt.device, "GPU");
        assert.equal(receipt.gpu.backend, "OPTIX");
        assert.equal(receipt.gpu.physical.uuid, identity.gpu);
        assert.deepEqual(receipt.live_camera, gpuCamera);
        assert.deepEqual(receipt.camera_world, cpu.camera_world);
        assert.ok(witness.compute.some(([pid, uuid, mib]) =>
            witness.blender_pids.includes(pid) && uuid === identity.gpu && mib > 0));
        assert.ok(witness.compute.every(([, uuid]) => uuid === identity.gpu));
        await expectImage(receipt, `${identity.case}-jupyter-optix.png`, /OptiX/);
        await page.screenshot({ path: join(config.output, "jupyter-optix.png") });
        optix = { status: "passed", receipt, witness };
        report.cycles_cases++;
    }
    let changedStructure = null;
    if (identity.case === "frozen") {
        setStage("Cycles rejects a different frozen structure");
        await call("cpu");
        await phase("idle");
        const index = await call("advance-frozen-structure");
        await page.waitForFunction(frame => window.__cyclesController.trajectory.getTrajectoryState().currentFrame === frame, index);
        await start("CPU");
        await phase("error");
        changedStructure = await card.getByRole("status").innerText();
        assert.match(changedStructure, /view differs from the prepared Cycles scene/);
        const state = await call("state");
        assert.deepEqual(state.children, []);
        assert.equal(state.pending_requests, 0);
        assert.deepEqual(state.receipt, optix.receipt ?? cpu);
        report.cycles_cases++;
    }
    assert.equal(await call("close"), true);
    await page.waitForFunction(() => window.__cyclesController.disposed);
    await writeFile(join(config.output, "cycles-notebook.json"), JSON.stringify({
        identity, chrome: browser.version(), frozen, moved, cpu,
        cancelled, childrenAfterCancel: afterCancel.children,
        unavailable, unavailableWitness, optix, changedStructure, closed: true,
    }, null, 2) + "\n");
}
