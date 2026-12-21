/** Exercise the Studio proof controls with checked 181L and TcTIM assets. */
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { createHash } from "node:crypto";
import { once } from "node:events";
import { readFile, writeFile } from "node:fs/promises";
import { join } from "node:path";
import { createInterface } from "node:readline";
import { fileURLToPath } from "node:url";
import { chromium } from "playwright";

const [input, output, python] = process.argv.slice(2);
assert.ok(input && output && python);
const browser = await chromium.launch({ executablePath: process.env.PW_CHROMIUM_BIN || "/usr/bin/google-chrome",
    args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"] });
const bridge = spawn(python, ["-B", fileURLToPath(new URL("../e2e/studio-usability-bridge.py", import.meta.url))],
    { stdio: ["pipe", "pipe", "inherit"] });
const lines = createInterface({ input: bridge.stdout });
try {
    const page = await browser.newPage({ acceptDownloads: true });
    await page.exposeFunction("publicationPython", async event => {
        const response = once(lines, "line");
        bridge.stdin.write(JSON.stringify({ id: event.request_id, family: "publication-proof", events: [event] }) + "\n");
        const [raw] = await response;
        const message = JSON.parse(raw);
        assert.equal(message.id, event.request_id);
        assert.equal(message.error, undefined, message.error);
        return message.result.messages;
    });
    await page.setContent('<div id="root" style="width:880px;height:720px"></div>');
    await page.addScriptTag({ path: fileURLToPath(new URL("../e2e/harness.bundle.js", import.meta.url)) });
    await page.evaluate(async messages => {
        const controller = await Harness.createController("root", undefined, async event => {
            if (event.event !== "interaction_context_action" || event.action !== "compose_publication") return;
            for (const reply of await window.publicationPython(event)) await controller.handleMessage(reply);
        });
        for (const message of messages) await controller.handleMessage(message);
        controller.setPanelMode("navigate", true);
        controller.groupPanel.openSection("export");
        window.proofController = controller;
    }, JSON.parse(await readFile(join(input, "messages.json"), "utf8")));
    await page.waitForFunction(() => window.proofController.getStructureData()?.elementCount === 1441);
    const state = () => page.evaluate(() => {
        const c = window.proofController;
        const pose = c.getCameraSnapshot();
        return { atoms: c.getStructureData().elementCount, frame: c.trajectory.getTrajectoryState().currentFrame,
            pose: { position: pose.position, target: pose.target, up: pose.up } };
    });
    const before = await state();
    const proof = page.locator("[data-molsysviewer-publication-proof]");
    await proof.locator("summary").click();
    const notes = proof.getByLabel("Include annotations", { exact: true });
    const paper = proof.getByLabel("Paper", { exact: true });
    const layout = proof.getByLabel("Layout", { exact: true });
    const pick = (label, file) => proof.getByLabel(label, { exact: true }).setInputFiles(join(input, file));
    const receipt = {};
    async function download(name, format) {
        await proof.getByLabel("Download format").selectOption(format);
        const ready = page.waitForEvent("download");
        await proof.getByRole("button", { name: "Download proof" }).click();
        const path = join(output, name + "." + format);
        await (await ready).saveAs(path);
        return readFile(path);
    }
    async function compose(name) {
        await proof.getByRole("button", { name: "Preview publication" }).click();
        await proof.getByRole("img", { name: "Publication proof preview" }).waitFor({ state: "visible", timeout: 15000 });
        const png = await download(name, "png");
        assert.equal(png.toString("ascii", 37, 41), "pHYs");
        assert.equal(png.readUInt32BE(41), 11811);
        assert.equal(png.readUInt32BE(45), 11811);
        assert.equal(png.readUInt8(49), 1);
        receipt[name] = { width: png.readUInt32BE(16), height: png.readUInt32BE(20),
            status: await proof.getByRole("status").innerText() };
        assert.equal(receipt[name].width, 2102);
        return png;
    }
    await pick("Molecular PNG", "181L-film.png");
    await pick("Annotations (PNG or SVG)", "181L-overlay.png");
    await paper.selectOption("transparent");
    const annotated = await compose("181L-transparent");
    await notes.uncheck();
    const bare = await compose("181L-bare");
    assert.notDeepEqual(annotated, bare);
    assert.deepEqual(receipt["181L-transparent"], receipt["181L-bare"]);
    await notes.check();
    await paper.selectOption("dark");
    assert.notDeepEqual(await compose("181L-dark"), annotated);
    await pick("Annotations (PNG or SVG)", "TcTIM-plot.svg");
    await proof.getByRole("button", { name: "Preview publication" }).click();
    await proof.getByText("The annotation layer must align with the dimensions", { exact: false }).waitFor();
    assert.ok(await proof.getByRole("img", { name: "Publication proof preview" }).isHidden());
    await notes.uncheck();
    await pick("Molecular PNG", "TcTIM-film.png");
    await pick("Plot (PNG or SVG)", "TcTIM-plot.svg");
    await paper.selectOption("white");
    await layout.selectOption("side-by-side");
    await compose("TcTIM-side-by-side");
    await layout.selectOption("stacked");
    await compose("TcTIM-stacked");
    const svg = (await download("TcTIM-stacked", "svg")).toString("utf8");
    assert.match(svg, /width="178mm"/);
    assert.match(svg, /<text[^>]*>4\.433<\/text>/);
    assert.match(svg, /<text[^>]*>Thr76<\/text>/);
    const pdf = await download("TcTIM-stacked", "pdf");
    assert.equal(pdf.toString("ascii", 0, 5), "%PDF-");
    assert.match(pdf.toString("latin1"), /\/Font\s/);
    const recipe = JSON.parse(await download("TcTIM-stacked", "json"));
    assert.deepEqual(recipe.recipe, { layout: "stacked", paper: "white", width_mm: 178, ppi: 300 });
    assert.equal(recipe.inputs.plot.sha256,
        createHash("sha256").update(await readFile(join(input, "TcTIM-plot.svg"))).digest("hex"));
    assert.ok(receipt["TcTIM-stacked"].height > receipt["TcTIM-side-by-side"].height);
    assert.deepEqual(await state(), before);
    await writeFile(join(output, "studio-proof.json"), JSON.stringify({ scene: before, proofs: receipt }, null, 2) + "\n");
} finally {
    lines.close();
    bridge.stdin.end();
    await browser.close();
}
