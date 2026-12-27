// Use wall-clock time: Chrome's virtual clock can finish before a GPU draw.
import assert from "node:assert/strict";
import { createRequire } from "node:module";
import { fileURLToPath, pathToFileURL } from "node:url";

const require = createRequire(new URL("../../molsysviewer/js/package.json", import.meta.url));
const { chromium } = require("playwright");
const [file, executablePath, scenario] = process.argv.slice(2);
if (!file || !executablePath) throw new Error("Expected an HTML file and a Chromium executable.");
const browser = await chromium.launch({
    executablePath,
    headless: true,
    args: ["--no-sandbox", "--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"],
});
try {
    const context = await browser.newContext({ offline: true });
    const page = await context.newPage();
    if (!await page.evaluate(() => document.createElement("canvas").getContext("webgl2") !== null)) {
        throw new Error("WebGL2 is unavailable; exported scene rendering cannot be validated.");
    }
    const errors = [];
    page.on("console", message => { if (message.type() === "error") errors.push(message.text()); });
    page.on("pageerror", error => errors.push(String(error)));
    if (scenario === "comparison") {
        await page.addInitScript({ path: fileURLToPath(new URL("./comparison-hit.js", import.meta.url)) });
    }
    await page.goto(pathToFileURL(file).href);
    await page.waitForFunction(() => {
        const root = document.getElementById("molsysviewer-root");
        return root?.dataset.molsysviewerRendered === "true" || root?.dataset.molsysviewerError === "true";
    }, undefined, { timeout: 45000 });
    if (scenario === "comparison") {
        assert.equal(await page.locator("#molsysviewer-root").getAttribute("data-molsysviewer-rendered"), "true", errors.join("\n"));
        const result = await page.evaluate(async () => {
            const c = window.__molsysviewerDocsController;
            const main = c.plugin.canvas3d, pane = c.comparison.pane;
            const direction = camera => camera.position.map((value, i) => Math.round(value - camera.target[i]));
            return {
                authority: c.hasPythonAuthority(), cameras: [direction(main.camera), direction(pane.camera)],
                shared: main.webgl === pane.webgl, drawn: !!main.didDraw.value && !!pane.didDraw.value,
                pairs: c.comparison.settings.reference.atom_pairs, hit: window.referenceHit(c),
                png: (await c.getImageDataUri()).error_type,
            };
        });
        assert.equal(result.authority, false);
        assert.equal(result.shared && result.drawn, true);
        assert.deepEqual(result.cameras, [[0, 0, 32], [30, 0, 0]]);
        assert.deepEqual(result.pairs, Array.from({ length: 22 }, (_, i) => [21 - i, i]));
        assert.equal(result.png, "COMPARISON_IMAGE_UNSUPPORTED");
        assert.ok(result.hit);
        await page.mouse.click(result.hit.x, result.hit.y);
        await page.waitForFunction(() => window.__molsysviewerDocsController.currentActiveSelection?.atom_indices.length === 1);
        const [left] = await page.evaluate(() => {
            const c = window.__molsysviewerDocsController;
            c.setPanelMode("navigate", true);
            c.groupPanel.openSection("viewport");
            return c.currentActiveSelection.atom_indices;
        });
        const summary = page.locator("[data-molsysviewer-trajectory-comparison]");
        await summary.getByText(`Right ${21 - left} · Left ${left}`, { exact: true }).waitFor({ timeout: 5000 });
        assert.match(await summary.innerText(), /22 pairs · 0 unmatched left · 0 unmatched right/);
        assert.equal(await summary.locator("button, input, textarea, select").count(), 0);
    }
    if (scenario === "dismiss-version-mismatch") {
        await page.evaluate(async () => {
            const ui = JSON.parse(document.getElementById("molsysviewer-ui").textContent);
            const messages = JSON.parse(document.getElementById("molsysviewer-messages").textContent);
            const source = JSON.parse(document.getElementById("molsysviewer-runtime-source").textContent);
            const url = URL.createObjectURL(new Blob([source], { type: "text/javascript" }));
            document.getElementById("molsysviewer-root").style.width = "50%";
            const second = document.createElement("div");
            second.id = "second-view";
            Object.assign(second.style, { position: "absolute", inset: "0 0 0 50%" });
            document.body.appendChild(second);
            try {
                const { bootDocsView } = await import(url);
                await bootDocsView({ el: second, initialMessages: messages, ui: { ...ui, scene_version: "999.0.0" } });
            } finally {
                URL.revokeObjectURL(url);
            }
        });
        const visibleNotice = "[data-molsysviewer-version-mismatch]";
        const first = page.locator("#molsysviewer-root");
        const second = page.locator("#second-view");
        const firstNotice = first.locator(visibleNotice);
        const secondNotice = second.locator(visibleNotice);
        assert.match(await firstNotice.textContent(), /0\.19\.0/);
        assert.match(await secondNotice.textContent(), /999\.0\.0/);
        const button = firstNotice.getByRole("button", { name: "Dismiss version mismatch warning" });
        await button.focus({ timeout: 5000 });
        await page.keyboard.press("Enter");
        await firstNotice.waitFor({ state: "detached", timeout: 5000 });
        assert.equal(await secondNotice.isVisible(), true);
        assert.equal(await first.evaluate(root => root.contains(document.activeElement)), true);
        await secondNotice.getByRole("button", { name: "Dismiss version mismatch warning" }).click();
        await secondNotice.waitFor({ state: "detached", timeout: 5000 });
        await first.locator("canvas").first().click({ button: "right", position: { x: 120, y: 120 } });
        await first.locator('[data-molsysviewer-context-menu="true"]').waitFor({ timeout: 5000 });
    }
    const dom = await page.evaluate(() => {
        const clone = document.documentElement.cloneNode(true);
        clone.querySelector("#molsysviewer-runtime-source").textContent = "";
        return clone.outerHTML;
    });
    process.stdout.write(JSON.stringify({ dom, console: errors.join("\n") }));
} finally {
    await browser.close();
}
