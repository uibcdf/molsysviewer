import assert from "node:assert/strict";
import { writeFile } from "node:fs/promises";
import { chromium } from "playwright";

const [bundle, output] = process.argv.slice(2);
assert.ok(bundle && output, "Supply the native probe bundle and a fresh JSON output path");
const args = ["--enable-gpu", "--use-gl=angle", "--use-angle=vulkan", "--enable-features=Vulkan",
    "--disable-vulkan-surface", "--disable-software-rasterizer"];
const browser = await chromium.launch({ headless: true, executablePath: process.env.PW_CHROMIUM_BIN, args });
const evidence = { chrome: browser.version(), trials: [] };
try {
    for (const marking of [true, false]) {
        const page = await browser.newPage({ viewport: { width: 1008, height: 480 } });
        const warnings = [], errors = [];
        page.on("console", message => {
            if (message.type() === "warning" || message.type() === "error") warnings.push(message.text());
        });
        page.on("pageerror", error => errors.push(error.message));
        await page.setContent('<style>body{margin:0}#stage{width:1008px;height:480px;position:relative}</style><div id="stage"></div>');
        await page.addScriptTag({ path: bundle });
        const trial = await page.evaluate(enabled => Native.run(enabled), marking);
        evidence.trials.push({ ...trial, errors,
            unlinked: warnings.some(text => text.includes("program not linked")),
            lostWarnings: warnings.some(text => text.includes("GL_CONTEXT_LOST_KHR")) });
        await page.close();
    }
} finally {
    await browser.close();
}
await writeFile(output, JSON.stringify(evidence, null, 2), { flag: "wx" });
for (const trial of evidence.trials) {
    assert.equal(trial.atoms, 1);
    assert.equal(trial.objects, 1);
    assert.equal(trial.selected, 1);
    assert.ok(Number.isFinite(trial.first), "Expected a marked draw");
    assert.deepEqual(trial.errors, []);
}
const [overlay, material] = evidence.trials;
assert.ok(!material.lost && !material.events.length, "Material control lost its context");
assert.ok(!overlay.lost && !overlay.events.length, "Marking pass lost its context");
