import assert from "node:assert/strict";
import { writeFile } from "node:fs/promises";
import { join } from "node:path";
import {
    receiveMovieStory,
    receiveOfflineMovieStory,
    receiveRestoredMovieStory,
} from "../molsysviewer/js/tests/e2e/movie-story-scenario.mjs";

export async function receiveJupyterMovieStory({ browser, page, kernel, config, report, setStage }) {
    const phase = (name) => {
        setStage(name);
        console.log(name);
    };
    const operation = (event) => kernel(`await movie_story_call(json.loads(${JSON.stringify(JSON.stringify(event))}))`);
    const bindDisplayedController = async () => {
        const widget = await kernel("print('MSV_CAPTURE_JSON '+json.dumps(movie_story_widget()))");
        await page.waitForFunction(({ id, atoms }) => {
            const controller = window.__captureControllers.find((candidate) =>
                !candidate.disposed && candidate.model?.get("runtime_viewer_id") === id);
            const canvas = controller?.plugin.canvas3dContext?.canvas;
            if (controller?.getStructureData()?.elementCount !== atoms
                || !canvas?.isConnected || !canvas.closest("[data-molsysviewer-canvas-output]")) return false;
            window.__movieStoryController = controller;
            return true;
        }, widget);
        return widget.id;
    };

    report.movie_story_cases = 0;
    const originalId = await bindDisplayedController();
    if (config.profile === "movie-timing") {
        const { measure } = await import("./_jupyter_movie_timing.mjs");
        phase("Movie timing");
        await measure(page, operation, kernel, config.output, originalId);
        assert.equal(await kernel("_owner.close()\nprint('MSV_CAPTURE_JSON '+json.dumps(view.closed))"), true);
        await page.waitForFunction(() => window.__captureControllers.every(c => c.disposed));
        report.movie_story_cases++;
        return;
    }
    const { metadata, snapshots, exports } = await receiveMovieStory(page, operation, phase);
    report.movie_story_cases++;

    phase("Movie story restore");
    const restore = page.locator(".jp-NotebookPanel:visible .jp-Cell").nth(1);
    await restore.locator(".cm-content").click();
    await page.getByRole("button", { name: /Run this cell and advance/ }).click();
    await restore.locator("[data-molsysviewer-canvas-output] canvas").waitFor();
    assert.notEqual(await bindDisplayedController(), originalId);
    const restored = await receiveRestoredMovieStory(page, operation, metadata);
    assert.equal(restored.origin.restored, true);
    assert.deepEqual(restored.origin.module_sha256, metadata.origin.module_sha256);
    report.movie_story_cases++;
    const closed = await kernel("_owner.close()\nprint('MSV_CAPTURE_JSON '+json.dumps(view.closed and previous_view.closed))");
    assert.equal(closed, true);
    await page.waitForFunction(() => window.__captureControllers.every((controller) => controller.disposed));

    phase("Movie story offline");
    const offline = await browser.newPage({ viewport: { width: 1000, height: 800 } });
    const errors = [];
    offline.on("pageerror", (error) => errors.push(String(error)));
    try {
        await receiveOfflineMovieStory(offline, join(config.output, "notebooks/story.html"), metadata);
        assert.deepEqual(errors, []);
        report.movie_story_cases++;
    } finally {
        await offline.close();
    }
    await writeFile(join(config.output, "movie-story-observations.json"), JSON.stringify({
        metadata, snapshots, exports, restored, both_views_closed: closed,
    }, null, 2));
}
