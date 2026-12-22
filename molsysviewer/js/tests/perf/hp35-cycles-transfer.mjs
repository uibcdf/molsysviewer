/** Receive three exact saved HP35 Movie samples and their native cartoon geometry. */
import assert from "node:assert/strict";
import { readFile, writeFile } from "node:fs/promises";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";
import { chromium } from "playwright";
import { assertHp35Sample, digest, readHp35Inputs, readHp35Native } from "./hp35-section-oracle.mjs";

const [work, fixture, probe] = process.argv.slice(2);
assert.ok(work && fixture && probe, "Supply the offline Movie workspace, frozen fixture and built native probe.");
const inputs = await readHp35Inputs(work, fixture);
const { plan } = inputs;
const artifact = resolve(work, "movie.html");
assert.equal(digest(await readFile(artifact)), plan.offline_html_sha256);

const browser = await chromium.launch({
    executablePath: process.env.PW_CHROMIUM_BIN || "/usr/bin/google-chrome",
    args: ["--enable-gpu", "--use-gl=angle", "--use-angle=gl-egl", "--disable-software-rasterizer"],
});
try {
    const page = await browser.newPage({ viewport: { width: 640, height: 480 } });
    const errors = [];
    page.on("pageerror", error => errors.push(error.message));
    await page.context().setOffline(true);
    await page.goto(pathToFileURL(artifact).href, { timeout: 60_000 });
    await page.waitForSelector('[data-molsysviewer-movie-ready="true"]', { timeout: 60_000 });
    await page.addScriptTag({ path: probe });
    const cdp = await browser.newBrowserCDPSession();
    const gpu = (await cdp.send("SystemInfo.getProcessInfo")).processInfo.find(info => info.type === "GPU");
    const samples = [];
    for (const time of [0, 3500, 6500]) {
        await page.evaluate(time => window.__molsysviewerDocsMovie.seek(time), time);
        const native = await page.evaluate(readHp35Native, { indices: plan.atom_indices });
        assert.equal(native.time_ms, time);
        const coordinateError = assertHp35Sample(inputs, native, time);
        const start = performance.now();
        const { glb, ...geometry } = await page.evaluate(() =>
            window.HP35Cycles.captureCartoon(window.__molsysviewerDocsController));
        const bytes = Buffer.from(glb, "base64");
        const file = `sample-${time}.glb`;
        await writeFile(resolve(work, file), bytes);
        samples.push({ time_ms: time, sample_index: time / 500, native, geometry, file,
            geometry_sha256: digest(bytes), geometry_bytes: bytes.length, transfer_ms: performance.now() - start,
            max_coordinate_error_angstrom: coordinateError });
    }
    assert.deepEqual(errors, []);
    await writeFile(resolve(work, "native-cycles-inputs.json"), JSON.stringify({
        chrome: browser.version(), gpu_pid: gpu?.id, session_sha256: plan.session_sha256,
        runtime_sha256: plan.runtime.runtime_sha256, offline_html_sha256: plan.offline_html_sha256,
        native_probe_sha256: digest(await readFile(probe)), samples,
    }, null, 2) + "\n");
    console.log("HP35: transferred the 24 native cartoons at each of three verified Movie samples.");
} finally {
    await browser.close();
}
