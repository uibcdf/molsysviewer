import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { linkSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { chromium } from "../e2e/e2e-browser";
import { checkedMovieStorySample } from "../e2e/movie-story-scenario.mjs";
import type { capture } from "./hed-cycles-native";

const [source, output] = process.argv.slice(2);
assert.ok(source && output && !process.env.E2E_WS_ENDPOINT && process.env.E2E_ALLOW_SKIP !== "1");
const here = dirname(fileURLToPath(import.meta.url));
const sha = (bytes: Buffer) => createHash("sha256").update(bytes).digest("hex");
const expected = JSON.parse(readFileSync(resolve(source, "story.json"), "utf8"));
const samples = expected.samples ?? [0, 500, 1000, 1500, 2000, 2500].map(time => expected.expected[time]);
const html = resolve(source, "story.html");
assert.equal(sha(readFileSync(html)), expected.html_sha256);
const center = expected.recipe.baseline.camera.target;
const browser = await chromium.launch();
try {
    const page = await browser.newPage({ viewport: { width: 1024, height: 768 } });
    const errors: string[] = [], requests: string[] = [];
    page.on("pageerror", err => errors.push(err.message));
    page.on("request", r => { if (/^https?:/.test(r.url())) requests.push(r.url()); });
    await page.context().setOffline(true);
    await page.goto(pathToFileURL(html).href);
    await page.waitForSelector('[data-molsysviewer-movie-ready="true"]', { timeout: 45000 });
    await page.addScriptTag({ path: resolve(here, "hed-cycles-native.js") });
    await page.locator('[data-molsysviewer-datacard="candidate-distance"]').evaluate(el => {
        (el as HTMLElement).style.left = "14px";
        (el as HTMLElement).style.top = `${el.parentElement!.clientHeight - el.getBoundingClientRect().height - 14}px`;
    });
    mkdirSync(output);
    const records = new Map<number, any>(samples.map((row: any) => [row.sample.time_ms, row]));
    const times = [...records.keys()];
    const reverse = times.length === 72 ? [times[59], times[47], times[35], times[23], 0] : [2000, 1500, 1000, 0];
    const files = new Map<string, string>();
    const store = (path: string, bytes: Buffer) => {
        const digest = sha(bytes);
        const previous = files.get(digest);
        if (previous) linkSync(previous, path);
        else { writeFileSync(path, bytes); files.set(digest, path); }
        return digest;
    };
    const started = performance.now();
    for (const [index, at] of [...times, ...reverse].entries()) {
        await page.evaluate(async time => (window as any).__molsysviewerDocsMovie.seek(time), at);
        const received = await checkedMovieStorySample(page, records.get(at));
        if (index >= times.length) continue;
        const { glb, overlayPng, ...snapshot } = await page.evaluate(origin =>
            (window as any).HedCycles.capture(origin) as ReturnType<typeof capture>, center);
        const folder = resolve(output, String(index).padStart(2, "0"));
        mkdirSync(folder);
        const geometry = Buffer.from(glb, "base64"), overlay = Buffer.from(overlayPng, "base64");
        writeFileSync(resolve(folder, "draw.json"), JSON.stringify({
            ...snapshot, received, index, time_ms: at, geometry_sha256: store(resolve(folder, "scene.glb"), geometry),
            overlay_sha256: store(resolve(folder, "overlay.png"), overlay), browser: browser.version(),
        }, null, 2) + "\n");
        if (times.length === 72 && (index + 1) % 12 === 0) process.stderr.write(`Checked ${index + 1}/72 native draws\n`);
    }
    assert.deepEqual(errors, []);
    assert.deepEqual(requests, []);
    writeFileSync(resolve(output, "timing.json"), JSON.stringify({
        samples: times.length, reverse_ms: reverse, seconds: (performance.now() - started) / 1000,
        unique_bytes: files.size, browser: browser.version(),
    }, null, 2) + "\n");
} finally {
    await browser.close();
}
