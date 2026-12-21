import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { chromium } from "../e2e/e2e-browser";
import type { captureTcTIM } from "./tctim-blender-native";

const [input, output] = process.argv.slice(2);
assert.ok(input && output && !process.env.E2E_WS_ENDPOINT && process.env.E2E_ALLOW_SKIP !== "1");
const here = dirname(fileURLToPath(import.meta.url));
const bytes = readFileSync(input);
const sha = (data: Buffer) => createHash("sha256").update(data).digest("hex");
const browser = await chromium.launch();
try {
    const page = await browser.newPage({ viewport: { width: 800, height: 600 }, deviceScaleFactor: 1 });
    const errors: string[] = [];
    page.on("pageerror", error => errors.push(error.message));
    await page.setContent('<body style="margin:0"><div id="root" style="position:relative;width:800px;height:600px"></div>');
    await page.addScriptTag({ path: resolve(here, "../e2e/harness.bundle.js") });
    await page.addScriptTag({ path: resolve(here, "tctim-blender-native.js") });
    const { glb, ...result } = await page.evaluate(scene =>
        (window as any).TcTIMBlender.captureTcTIM(scene) as ReturnType<typeof captureTcTIM>,
    JSON.parse(bytes.toString("utf8")));
    assert.deepEqual(errors, []);
    const geometry = Buffer.from(glb, "base64");
    mkdirSync(output);
    writeFileSync(resolve(output, "cartoon.glb"), geometry);
    writeFileSync(resolve(output, "native.json"), JSON.stringify({
        ...result, scene_sha256: sha(bytes), glb_sha256: sha(geometry), browser: browser.version(),
    }, null, 2) + "\n");
} finally {
    await browser.close();
}
