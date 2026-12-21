/** Drive the prepared Cycles sequence through visible Movie controls in Jupyter. */
import assert from "node:assert/strict";
import { writeFile } from "node:fs/promises";
import { join } from "node:path";

export async function receiveJupyterCyclesMovie({ page, kernel, config, report, setStage }) {
    const call = intent => kernel(`print('MSV_CAPTURE_JSON '+json.dumps(await cycles_movie(${JSON.stringify(intent)})))`);
    const identity = await call("identity");
    await page.waitForFunction(({ viewer, atoms }) => {
        const c = window.__captureControllers.find(candidate => !candidate.disposed
            && candidate.model?.get("runtime_viewer_id") === viewer);
        const canvas = c?.plugin.canvas3dContext?.canvas;
        if (c?.getStructureData()?.elementCount !== atoms || !canvas?.isConnected) return false;
        window.__cyclesMovieController = c;
        return true;
    }, identity);
    await page.evaluate(() => {
        const c = window.__cyclesMovieController;
        c.setPanelMode("navigate", true);
        c.groupPanel.setExpanded(true);
        c.groupPanel.openSection("movie");
    });
    await page.getByRole("tab", { name: "Export", exact: true }).click();
    const engine = page.getByLabel("Render engine", { exact: true });
    assert.equal(await engine.inputValue(), "molstar");
    assert.deepEqual(await engine.locator("option").evaluateAll(options => options.map(option => option.value)),
        ["molstar", ...identity.rates.map(String)]);
    await engine.selectOption(String(identity.fps));
    assert.equal(await engine.locator("option:checked").textContent(), `Blender Cycles · ${identity.fps} fps`);
    await page.getByLabel("Cycles MP4 path in Python session", { exact: true }).fill(identity.path);
    await page.getByLabel("Allow replacing an existing output file", { exact: true }).check();
    const render = page.getByRole("button", { name: "Render Cycles Movie", exact: true });
    const progress = page.locator("[data-molsysviewer-movie-progress]");
    const idle = (timeout = 30_000) => page.waitForFunction(() => {
        const p = window.__cyclesMovieController.groupPanel.moviePanel;
        return p.state && !p.state.busy && p.pending === null;
    }, undefined, { timeout });
    const frame = () => page.evaluate(() => window.__cyclesMovieController.trajectory.getTrajectoryState().currentFrame);
    const initialFrame = await frame();

    setStage("Cycles Movie cancel after two verified films");
    await render.click();
    await progress.filter({ hasText: `Exporting frame 2 of ${identity.count}` }).waitFor({ timeout: 40_000 });
    const active = await call("running");
    assert.equal(active.length, identity.workers, "The configured Blender workers must be running at cancellation.");
    await page.getByRole("button", { name: "Cancel operation", exact: true }).click();
    await idle();
    const cancelled = await call("cancelled");
    assert.ok(active.every(pid => cancelled.retired_children.includes(pid)));

    setStage("Cycles Movie resume and regenerate the corrupted film");
    await render.click();
    await page.waitForFunction(() => {
        const row = window.__cyclesMovieController.groupPanel.moviePanel.state.progress;
        return row?.frame_index === 0 && row.frame_reused === true;
    });
    await idle(identity.fps === 24 ? 330_000 : 90_000);
    await page.getByText(/^Saved .*Blender Cycles$/).waitFor();
    assert.match(await page.getByText(/^Saved .*Blender Cycles$/).textContent(), new RegExp(` · ${identity.fps} fps · `));
    const completed = await call("complete");
    assert.equal(completed.cache["00"], cancelled.saved["00"]);
    assert.equal(completed.cache["01"], cancelled.saved["01"]);
    assert.deepEqual(completed.decoded.pts_seconds, identity.pts_seconds);
    assert.equal(await frame(), initialFrame);

    setStage("Python Movie export reuses all verified films");
    const python = await call("python");
    assert.equal(python.progress.filter(row => row.frame_reused).length, identity.count);
    assert.deepEqual(python.decoded, completed.decoded);
    await idle();

    let extended;
    if (identity.extended) {
        setStage("Real encoder failure and changed prepared project");
        const failure = await call("encoder_failure");
        assert.deepEqual(failure.decoded, completed.decoded);

        setStage("Latest linked Cycles preview with a visible Mol* canvas");
        const reference = page.getByRole("button", { name: "Close preview", exact: true });
        await reference.waitFor();
        assert.equal(await call("preview_start"), true);
        await page.getByRole("button", { name: "Render sample", exact: true }).click();
        const preview = await call("preview_scrub");
        assert.deepEqual(preview.map(row => row.size_px), [[320, 240], [640, 480]]);
        await page.getByText("Refined · 2000.000 ms", { exact: true }).waitFor();
        assert.equal(await frame(), 2);
        const canvas = page.locator("[data-molsysviewer-canvas-output] canvas").first();
        assert.equal(await canvas.isVisible(), true);
        await page.getByRole("button", { name: "Pin result", exact: true }).click();
        await reference.click();
        await reference.waitFor({ state: "detached" });
        setStage("Thirty closed linked preview panes on the same kernel");
        const lifecycle = await call("preview_lifecycle");
        assert.equal(lifecycle.closed, 30);
        extended = { failure, preview, lifecycle };
    }

    // Reopen the original MSV in the same kernel after retiring its old
    // widget and its in-flight Blender child.
    if (extended) {
        setStage("Close a linked worker and reopen the saved Movie in the same kernel");
        const restore = page.locator(".jp-NotebookPanel:visible .jp-Cell").nth(1);
        await restore.locator(".cm-content").click();
        await page.getByRole("button", { name: /Run this cell and advance/ }).click();
        await restore.getByRole("button", { name: "Render sample", exact: true }).waitFor();
        const recovered = await call("identity");
        const retired = await kernel("print('MSV_CAPTURE_JSON '+json.dumps(preview_retirement))");
        assert.equal(retired.viewer, identity.viewer);
        assert.notEqual(recovered.viewer, identity.viewer);
        await page.waitForFunction(({ viewer, atoms }) => {
            const c = window.__captureControllers.find(candidate => !candidate.disposed
                && candidate.model?.get("runtime_viewer_id") === viewer);
            return window.__cyclesMovieController.disposed && c?.getStructureData()?.elementCount === atoms;
        }, recovered);
        await restore.getByRole("button", { name: "Render sample", exact: true }).click();
        await restore.getByText("Refined · 0.000 ms", { exact: true }).waitFor();
        extended.recovered = { viewer: recovered.viewer, retired, sha256: await call("preview_recovered") };
        await restore.getByRole("button", { name: "Close preview", exact: true }).click();
    }
    setStage("Changed timeline retires prepared render selection");
    assert.deepEqual(await call("edit"), []);
    if (!extended) {
        await page.getByRole("button", { name: "Export Movie", exact: true }).waitFor();
        assert.equal(await engine.count(), 0);
    }
    report.cycles_movie_cases = 4;
    await writeFile(join(config.output, "cycles-movie-observations.json"), JSON.stringify({
        identity, cancelled, completed, python, extended, prepared_selection_retired: true,
    }, null, 2) + "\n");
}
