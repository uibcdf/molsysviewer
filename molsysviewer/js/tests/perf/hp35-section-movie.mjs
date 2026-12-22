/** Check the saved HP35 scale Movie against independent frozen coordinates. */
import assert from "node:assert/strict";
import { readFile, writeFile } from "node:fs/promises";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";
import { chromium } from "playwright";
import { assertHp35Sample, digest, readHp35Inputs, readHp35Native } from "./hp35-section-oracle.mjs";

const [directory, fixture] = process.argv.slice(2);
assert.ok(directory && fixture, "Supply the Movie output directory and frozen scale fixture.");
const inputs = await readHp35Inputs(directory, fixture);
const { plan } = inputs;
const artifact = resolve(directory, "movie.html");
assert.equal(digest(await readFile(artifact)), plan.offline_html_sha256);

const browser = await chromium.launch({
    executablePath: process.env.PW_CHROMIUM_BIN || "/usr/bin/google-chrome",
    args: ["--enable-gpu", "--use-gl=angle", "--use-angle=gl-egl", "--disable-software-rasterizer"],
});
const observations = [];
const failures = [];
let browserProcesses;
let openMs, reloadMs;
const errors = [];
try {
    const page = await browser.newPage({ viewport: { width: 1120, height: 800 } });
    page.on("pageerror", error => errors.push(error.message));
    await page.context().setOffline(true);
    const cdp = await browser.newBrowserCDPSession();
    const ready = () => page.waitForSelector('[data-molsysviewer-movie-ready="true"]', { timeout: 60_000 });
    const opening = performance.now();
    await page.goto(pathToFileURL(artifact).href, { timeout: 60_000 });
    await ready();
    openMs = performance.now() - opening;
    browserProcesses = (await cdp.send("SystemInfo.getProcessInfo")).processInfo;
    console.log(`Chromium GPU PID ${browserProcesses.find(row => row.type === "GPU")?.id}`);

    async function compare(label, time) {
        const started = performance.now();
        if (time !== undefined) await page.evaluate(time => window.__molsysviewerDocsMovie.seek(time), time);
        const elapsed = performance.now() - started;
        const native = await page.evaluate(readHp35Native, { indices: plan.atom_indices });
        const row = { label, ...(time === undefined ? {} : { seek_ms: elapsed }), ...native };
        observations.push(row);
        try {
            if (time !== undefined) assert.equal(native.time_ms, time);
            row.max_coordinate_error_angstrom = assertHp35Sample(inputs, native, native.time_ms);
        } catch (error) {
            failures.push({ label, time_ms: native.time_ms, error: error.message });
        }
    }

    for (const at of [0, 1699, 1700, 3400, 5100, 2990, 0]) await compare("opened", at);
    await page.screenshot({ path: resolve(directory, "beginning.png") });
    await page.getByRole("button", { name: "Play", exact: true }).click();
    await page.waitForFunction(() => window.__molsysviewerDocsMovie.state.time_ms >= 1700, undefined, { timeout: 25_000 });
    await page.evaluate(() => window.__molsysviewerDocsMovie.pause());
    await compare("paused");
    assert.equal(await page.evaluate(() => window.__molsysviewerDocsMovie.state.playing), false);
    await page.getByRole("button", { name: "Play", exact: true }).click();
    await page.waitForFunction(duration => {
        const state = window.__molsysviewerDocsMovie.state;
        return !state.playing && state.time_ms === duration;
    }, plan.duration_ms, { timeout: 30_000 });
    await compare("played to end");
    await page.screenshot({ path: resolve(directory, "ending.png") });
    const reloading = performance.now();
    await page.reload({ timeout: 60_000 });
    await ready();
    reloadMs = performance.now() - reloading;
    for (const at of [6800, 3400, 1700, 0]) await compare("reloaded", at);
    assert.deepEqual(errors, []);
    assert.deepEqual(failures, []);
    console.log(`HP35 scale Movie matched all ${observations.length} native controls.`);
} finally {
    await writeFile(resolve(directory, "native-observations.json"), JSON.stringify({
        chrome: browser.version(), browser_processes: browserProcesses, open_ms: openMs, reload_ms: reloadMs,
        observations, failures, page_errors: errors,
    }, null, 2) + "\n");
    await browser.close();
}
