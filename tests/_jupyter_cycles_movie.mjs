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
    await engine.selectOption("prepared_cycles");
    await page.getByLabel("Cycles MP4 path in Python session", { exact: true }).fill(identity.path);
    await page.getByLabel("Allow replacing an existing output file", { exact: true }).check();
    const render = page.getByRole("button", { name: "Render Cycles Movie", exact: true });
    const progress = page.locator("[data-molsysviewer-movie-progress]");
    const idle = () => page.waitForFunction(() => {
        const p = window.__cyclesMovieController.groupPanel.moviePanel;
        return p.state && !p.state.busy && p.pending === null;
    });

    setStage("Cycles Movie cancel after two verified films");
    await render.click();
    await progress.filter({ hasText: /^Exporting frame 2 of 6$/ }).waitFor({ timeout: 40_000 });
    const active = await call("running");
    assert.ok(active.length, "A real Blender process must be running at cancellation.");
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
    await idle();
    await page.getByText(/^Saved .*Blender Cycles$/).waitFor();
    const completed = await call("complete");
    assert.equal(completed.cache["00"], cancelled.saved["00"]);
    assert.equal(completed.cache["01"], cancelled.saved["01"]);
    assert.deepEqual(completed.decoded.pts_seconds, ["0", "1/2", "1", "3/2", "2", "5/2"]);

    setStage("Python Movie export reuses all six verified films");
    const python = await call("python");
    assert.equal(python.progress.filter(row => row.frame_reused).length, 6);
    await idle();

    setStage("Changed timeline retires prepared render selection");
    assert.equal(await call("edit"), false);
    await page.getByRole("button", { name: "Export Movie", exact: true }).waitFor();
    assert.equal(await engine.count(), 0);
    report.cycles_movie_cases = 4;
    await writeFile(join(config.output, "cycles-movie-observations.json"), JSON.stringify({
        identity, cancelled, completed, python, prepared_selection_retired: true,
    }, null, 2) + "\n");
}
