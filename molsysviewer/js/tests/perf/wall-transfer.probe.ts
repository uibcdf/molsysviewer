/** Export native GLB and direct wall buffers from one confirmed 181L draw. */
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { chromium } from "playwright";
import type { captureTransfer } from "./wall-transfer-native";

const [input, output] = process.argv.slice(2);
assert.ok(input && output && process.env.PW_CHROMIUM_BIN && !process.env.E2E_WS_ENDPOINT);
const here = dirname(fileURLToPath(import.meta.url));
const fixture = readFileSync(input);
mkdirSync(output);
const browser = await chromium.launch({
    executablePath: process.env.PW_CHROMIUM_BIN, headless: true,
    args: ["--use-gl=angle", "--use-angle=gl-egl", "--disable-software-rasterizer"],
});
try {
    const page = await browser.newPage({ viewport: { width: 800, height: 600 }, deviceScaleFactor: 1 });
    const errors: string[] = [];
    page.on("pageerror", error => errors.push(error.message));
    await page.setContent('<body style="margin:0"><div id="root" style="position:relative;width:800px;height:600px"></div>');
    await page.addScriptTag({ path: resolve(here, "harness.bundle.js") });
    await page.addScriptTag({ path: resolve(here, "wall-transfer-native.js") });
    const { vertices, glb, clippedPng, uncutPng, ...record } = await page.evaluate(async scene =>
        (window as unknown as { WallTransfer: { captureTransfer: typeof captureTransfer } }).WallTransfer.captureTransfer(scene),
    JSON.parse(fixture.toString("utf8")));
    assert.deepEqual(errors, []);
    const payload = {
        "positions.f32le": vertices.positions, "normals.f32le": vertices.normals, "triangles.u32le": vertices.triangles,
        "native.glb": glb, "clipped.png": clippedPng, "uncut.png": uncutPng,
    };
    const files = Object.fromEntries(Object.entries(payload).map(([name, data]) => {
        const bytes = Buffer.from(data, "base64");
        writeFileSync(resolve(output, name), bytes);
        return [name, createHash("sha256").update(bytes).digest("hex")];
    }));
    writeFileSync(resolve(output, "native.json"), JSON.stringify({
        ...record, browser: browser.version(), fixture: createHash("sha256").update(fixture).digest("hex"), files,
    }, null, 2) + "\n");
} finally { await browser.close(); }
