/** Exercise the Studio proof controls with checked 181L and TcTIM assets. */
import assert from "node:assert/strict";
import { readFile, writeFile } from "node:fs/promises";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { chromium } from "playwright";

const [input, output] = process.argv.slice(2);
assert.ok(input && output);
const browser = await chromium.launch({ executablePath: process.env.PW_CHROMIUM_BIN || "/usr/bin/google-chrome",
    args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"] });
try {
    const page = await browser.newPage({ acceptDownloads: true });
    await page.setContent('<div id="root" style="width:880px;height:720px"></div>');
    await page.addScriptTag({ path: fileURLToPath(new URL("../e2e/harness.bundle.js", import.meta.url)) });
    await page.evaluate(async messages => {
        const controller = await Harness.createController("root");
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
    await page.locator('[data-molsysviewer-group-panel-section="export"]').evaluate(section => {
        section.append(Harness.publicationProofControls());
    });
    const proof = page.locator("[data-molsysviewer-publication-proof]");
    await proof.locator("summary").click();
    const notes = proof.getByLabel("Include annotations", { exact: true });
    const paper = proof.getByLabel("Paper", { exact: true });
    const layout = proof.getByLabel("Layout", { exact: true });
    const pick = (label, file) => proof.getByLabel(label, { exact: true }).setInputFiles(join(input, file));
    const receipt = {};
    async function compose(name) {
        await proof.getByRole("button", { name: "Preview publication" }).click();
        await proof.locator("canvas").waitFor({ state: "visible", timeout: 10000 });
        const ready = page.waitForEvent("download");
        await proof.getByRole("button", { name: "Download proof PNG" }).click();
        const path = join(output, name + ".png");
        await (await ready).saveAs(path);
        const png = await readFile(path);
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
    await pick("Transparent annotations PNG", "181L-overlay.png");
    await paper.selectOption("transparent");
    const annotated = await compose("181L-transparent");
    await notes.uncheck();
    const bare = await compose("181L-bare");
    assert.notDeepEqual(annotated, bare);
    assert.deepEqual(receipt["181L-transparent"], receipt["181L-bare"]);
    await notes.check();
    await paper.selectOption("dark");
    assert.notDeepEqual(await compose("181L-dark"), annotated);
    await pick("Transparent annotations PNG", "TcTIM-plot.png");
    await proof.getByRole("button", { name: "Preview publication" }).click();
    await proof.getByText("The annotation layer must match the dimensions", { exact: false }).waitFor();
    assert.ok(await proof.getByRole("button", { name: "Download proof PNG" }).isDisabled());
    await notes.uncheck();
    await pick("Molecular PNG", "TcTIM-film.png");
    await pick("Plot PNG", "TcTIM-plot.png");
    await paper.selectOption("white");
    await layout.selectOption("side-by-side");
    await compose("TcTIM-side-by-side");
    await layout.selectOption("stacked");
    await compose("TcTIM-stacked");
    assert.ok(receipt["TcTIM-stacked"].height > receipt["TcTIM-side-by-side"].height);
    assert.deepEqual(await state(), before);
    await writeFile(join(output, "studio-proof.json"), JSON.stringify({ scene: before, proofs: receipt }, null, 2) + "\n");
} finally { await browser.close(); }
