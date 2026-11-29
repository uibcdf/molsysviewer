import assert from "node:assert/strict";
import { copyFile, writeFile } from "node:fs/promises";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { setTimeout as delay } from "node:timers/promises";
import type { Page } from "playwright";
import { chromium } from "./e2e-browser";
import { fixtureEnvironment, withFixtureWorkspace } from "./fixture-workspace";
import { captureCanvasPopupControllers, mountCanvasPopupFixture } from "./canvas-popup-fixture";
import { PythonFixtureBridge } from "./python-fixture-bridge";
import { receiveMovieStory, receiveOfflineMovieStory, receiveRestoredMovieStory } from "./movie-story-scenario.mjs";

async function operation(page: Page, event: any) {
    await page.evaluate(async value => (window as any).__popupWidgetModel.send({ movie_story: value }), event);
    const deadline = performance.now() + 120000;
    do {
        const reply = await page.evaluate(async () => (window as any).__popupWidgetModel.send({ movie_story_status: true }));
        if (reply.movie_story_result) {
            assert.equal(reply.movie_story_result.ok, true, JSON.stringify(reply.movie_story_result));
            return reply.movie_story_result;
        }
        await delay(100);
    } while (performance.now() < deadline);
    throw new Error("Molecular story did not complete its correlated operation.");
}

async function run() {
    await withFixtureWorkspace("movie-story", async workspace => {
        const here = dirname(fileURLToPath(import.meta.url));
        const browser = await chromium.launch();
        let bridge: PythonFixtureBridge | undefined, release: (() => Promise<void>) | undefined;
        try {
            const page = await browser.newPage({ viewport: { width: 1000, height: 800 } });
            const errors: string[] = []; page.on("pageerror", error => errors.push(String(error)));
            const env = { ...fixtureEnvironment(workspace), MOLSYSVIEWER_MOVIE_STORY_WORKSPACE: workspace };
            bridge = new PythonFixtureBridge(resolve(here, "movie-story-bridge.py"), resolve(here, "../../../.."), 30000, { env });
            release = await mountCanvasPopupFixture(page, bridge); await captureCanvasPopupControllers(page);
            const { metadata, snapshots, exports } = await receiveMovieStory(page, event => operation(page, event));
            const evidence = process.env.MOLSYSVIEWER_MOVIE_EVIDENCE_DIR;
            if (evidence) {
                await writeFile(resolve(evidence, "native-snapshots.json"), JSON.stringify({ metadata, snapshots, exports }, null, 2));
                await copyFile(resolve(workspace, "story.msv"), resolve(evidence, "story.msv"));
                await page.screenshot({ path: resolve(evidence, "live-story.png") });
            }
            await release(); release = undefined; await bridge.close(); bridge = undefined;
            await page.goto("about:blank");
            // Recover into an independent authority and native runtime. No detector runs.
            bridge = new PythonFixtureBridge(resolve(here, "movie-story-bridge.py"), resolve(here, "../../../.."), 30000,
                { env: { ...env, MOLSYSVIEWER_MOVIE_STORY_SESSION: resolve(workspace, "story.msv") } });
            release = await mountCanvasPopupFixture(page, bridge); await captureCanvasPopupControllers(page);
            await receiveRestoredMovieStory(page, event => operation(page, event), metadata);
            await release(); release = undefined; await bridge.close(); bridge = undefined;
            // The complete story now plays offline with no scientific/Python owner.
            await receiveOfflineMovieStory(page, resolve(workspace, "story.html"), metadata);
            assert.deepEqual(errors, []);
            if (evidence) await page.screenshot({ path: resolve(evidence, "offline-story.png") });
            console.log("PASS integrated molecular Movie: native forward/reverse/preview, explicit sparse coverage/identity/geometry, independent session recovery, PNG/MP4/WebM reference pixels, and offline full-story playback; no hidden scientific calls");
        } finally { await release?.(); await bridge?.close(); await browser.close(); }
    });
}
run().catch(error => { console.error(error); process.exit(1); });
