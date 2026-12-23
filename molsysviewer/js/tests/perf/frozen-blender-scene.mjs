/** Run the structural capture on a local page generated from the selected MSV. */
import assert from "node:assert/strict";
import { readFile, writeFile } from "node:fs/promises";
import { resolve } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { build } from "esbuild";
import { chromium } from "playwright";

const [directory] = process.argv.slice(2);
assert.ok(directory, "Supply the workspace containing scene.html and source.json.");
const source = JSON.parse(await readFile(resolve(directory, "source.json"), "utf8"));
const bundle = await build({
    entryPoints: [fileURLToPath(new URL("./frozen-blender-scene.ts", import.meta.url))],
    bundle: true, format: "iife", globalName: "FrozenBlenderScene", write: false,
});
const browser = await chromium.launch({
    executablePath: process.env.PW_CHROMIUM_BIN || "/usr/bin/google-chrome",
    args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--disable-dev-shm-usage"],
});
try {
    const page = await browser.newPage({ viewport: { width: 800, height: 600 }, deviceScaleFactor: 1 });
    const errors = [];
    page.on("pageerror", error => errors.push(error.message));
    await page.context().setOffline(true);
    await page.goto(pathToFileURL(resolve(directory, "scene.html")).href);
    const root = page.locator('#molsysviewer-root:is([data-molsysviewer-rendered="true"], [data-molsysviewer-error="true"])');
    await root.waitFor();
    assert.equal(await root.getAttribute("data-molsysviewer-rendered"), "true", await root.innerText());
    await page.addScriptTag({ content: bundle.outputFiles[0].text });
    const { glb, ...observation } = await page.evaluate(expected => window.FrozenBlenderScene.capture(
        window.__molsysviewerDocsController, expected,
    ), { atoms: source.atom_count, frame: source.structure_index, sections: source.sections });
    assert.deepEqual(errors, []);
    await writeFile(resolve(directory, "structure.glb"), Buffer.from(glb, "base64"), { flag: "wx" });
    await writeFile(resolve(directory, "native.json"), JSON.stringify({
        ...observation, browser: browser.version(),
    }, null, 2) + "\n", { flag: "wx" });
} finally {
    await browser.close();
}
