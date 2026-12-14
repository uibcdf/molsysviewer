/** Qualify documentation assets from a built Sphinx site. */
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { readFile, readdir, realpath } from "node:fs/promises";
import { createServer } from "node:http";
import { extname, relative, resolve, sep } from "node:path";
import { fileURLToPath } from "node:url";
import { parseArgs } from "node:util";
import { chromium, type Frame, type Page, type Response } from "playwright";
import { e2eLaunchOptions } from "./e2e-browser";

const root = fileURLToPath(new URL("../../../../", import.meta.url));
const prefix = "/release-preview/molsysviewer/";
const sceneDirectory = "_static/views/";
const runtimePath = "_static/viewer.js";
const timeout = 20_000;
const contentTypes: Record<string, string> = {
    ".html": "text/html; charset=utf-8",
    ".js": "text/javascript",
    ".json": "application/json",
    ".css": "text/css",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".woff2": "font/woff2",
};

function docsServer(site: string) {
    return createServer(async (request, response) => {
        try {
            const path = decodeURIComponent(new URL(request.url!, "http://127.0.0.1").pathname);
            if (path.startsWith(prefix) && request.method === "GET") {
                const file = await realpath(resolve(site, path.slice(prefix.length)));
                const inside = relative(site, file);
                if (inside && inside !== ".." && !inside.startsWith(`..${sep}`) && resolve(site, inside) === file) {
                    const bytes = await readFile(file);
                    response.writeHead(200, { "Content-Type": contentTypes[extname(file)] ?? "application/octet-stream" });
                    response.end(bytes);
                    return;
                }
            }
        } catch {
            // Missing, invalid and unreadable requests have no response body.
        }
        response.writeHead(404).end();
    });
}

async function openPage(page: Page, url: URL) {
    const response = await page.goto(url.href, { waitUntil: "domcontentloaded", timeout });
    assert.ok(response?.ok(), `${url.pathname} returned HTTP ${response?.status() ?? "unknown"}`);
    assert.equal(page.url(), url.href, "page resolved outside its deployed path");
}

async function checkScene(
    page: Page, frame: Frame, sceneUrl: URL, runtimeUrl: URL, expectedVersion: string, responses: Response[],
) {
    await frame.waitForURL(sceneUrl.href, { timeout });
    const root = frame.locator("#molsysviewer-root");
    await frame.locator('#molsysviewer-root:is([data-molsysviewer-rendered="true"], [data-molsysviewer-error="true"])')
        .waitFor({ state: "attached", timeout });
    assert.equal(await root.getAttribute("data-molsysviewer-rendered"), "true", await root.innerText());
    const metadata = await frame.evaluate(() => {
        const config = (name: string) => JSON.parse(document.getElementById(`molsysviewer-${name}`)!.textContent!);
        const ui = config("ui");
        return {
            version: ui.scene_version,
            background: ui.background_mode,
            runtime: config("runtime-candidates").map((candidate: string) => new URL(candidate, location.href).href),
            inline: config("runtime-source"),
        };
    });
    assert.equal(metadata.version, expectedVersion, "exporter version differs from the expected version");
    assert.equal(metadata.background, "transparent", "publication scene must retain its transparent background");
    assert.deepEqual(metadata.runtime, [runtimeUrl.href], "scene must use the shared runtime at its deployed path");
    assert.equal(metadata.inline, "", "scene embeds a separate runtime");
    assert.ok(responses.some(response => response.url() === runtimeUrl.href && response.ok()
        && response.request().frame() === frame), "scene did not load the shared runtime successfully");
    assert.equal(await frame.locator('[data-molsysviewer-version-mismatch="true"]').count(), 0, "runtime reports a version mismatch");

    const initial = await frame.waitForFunction(() => {
        const controller = (window as any).__molsysviewerDocsController;
        const canvas = controller?.plugin.canvas3d;
        if (controller?.getStructureData()?.elementCount > 0 && canvas?.reprCount.value > 0 && canvas.didDraw.value > 0) {
            return { position: Array.from(canvas.camera.state.position) as number[], draw: canvas.didDraw.value as number };
        }
    }, null, { timeout });
    // Playwright resolves waitForFunction only when the draw observation is truthy.
    const before = (await initial.jsonValue())!;
    await initial.dispose();
    const canvas = root.locator("canvas").first();
    await canvas.scrollIntoViewIfNeeded({ timeout });
    const box = await canvas.boundingBox({ timeout });
    assert.ok(box && box.width > 150 && box.height > 150, "no usable molecular canvas");
    const x = box.x + box.width / 2, y = box.y + box.height / 2;
    await page.mouse.move(x, y);
    await page.mouse.down();
    await page.mouse.move(x + 55, y + 35, { steps: 6 });
    await page.mouse.up();
    await frame.waitForFunction(({ position, draw }) => {
        const canvas = (window as any).__molsysviewerDocsController.plugin.canvas3d;
        return canvas.didDraw.value > draw && position.some((value, i) => Math.abs(value - canvas.camera.state.position[i]) > 0.01);
    }, before, { timeout });
}

async function run() {
    const { values } = parseArgs({ options: {
        site: { type: "string" }, version: { type: "string" }, "runtime-sha256": { type: "string" },
    } });
    const { site: sitePath, version, "runtime-sha256": expectedHash } = values;
    assert.ok(sitePath && version && expectedHash && /^[0-9a-f]{64}$/.test(expectedHash),
        "Usage: npm run test:docs-scenes -- --site SITE --version VERSION --runtime-sha256 SHA256");
    const site = await realpath(sitePath);
    const expected = execFileSync("git", ["ls-files", "-z", `docs/${sceneDirectory}*.html`], { cwd: root, encoding: "utf8" })
        .split("\0").filter(Boolean).map(file => file.slice(`docs/${sceneDirectory}`.length)).sort();
    assert.ok(expected.length > 0, "the source has no tracked documentation scenes");
    const built = (await readdir(resolve(site, sceneDirectory))).filter(file => file.endsWith(".html")).sort();
    assert.deepEqual(built, expected, "built scene inventory differs from the tracked documentation exports");
    const actualHash = createHash("sha256").update(await readFile(resolve(site, runtimePath))).digest("hex");
    assert.equal(actualHash, expectedHash, "built shared runtime differs from the qualified installation");
    const embeds: [string, string][] = JSON.parse(execFileSync(process.env.PYTHON || "python", [
        "-I", "-B", resolve(root, "devtools/e2e/docs_scene_inventory.py"), site,
    ], { encoding: "utf8" }));
    console.log(`Checking ${expected.length} scenes and ${embeds.length} embeds on ${new Set(embeds.map(([host]) => host)).size} pages`);

    const server = docsServer(site);
    await new Promise<void>((resolve, reject) => server.once("error", reject).listen(0, "127.0.0.1", resolve));
    try {
        const address = server.address();
        assert.ok(address && typeof address !== "string");
        const base = new URL(`http://127.0.0.1:${address.port}${prefix}`);
        const runtimeUrl = new URL(runtimePath, base);
        const browser = await chromium.launch(e2eLaunchOptions());
        try {
            const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
            await page.route(/^https?:/, route => route.request().url().startsWith(base.href) ? route.continue() : route.abort());
            assert.ok(await page.evaluate(() => !!document.createElement("canvas").getContext("webgl2")), "WebGL2 unavailable");
            const responses: Response[] = [];
            page.on("response", response => responses.push(response));
            let passed = 0;
            for (const [host, scene] of [...expected.map(scene => [null, scene] as const), ...embeds]) {
                const label = host ? `${host} → ${scene}` : scene;
                try {
                    const sceneUrl = new URL(sceneDirectory + encodeURIComponent(scene), base);
                    const pageUrl = host ? new URL(host, base) : sceneUrl;
                    if (page.url() !== pageUrl.href) {
                        responses.length = 0;
                        await openPage(page, pageUrl);
                    }
                    let frame = page.mainFrame();
                    if (host) {
                        const iframe = page.locator(`iframe[src$="/${scene}"]`);
                        assert.equal(await iframe.count(), 1, "documentation page did not embed the expected scene");
                        assert.equal(await iframe.evaluate((element: HTMLIFrameElement) => element.src), sceneUrl.href,
                            "iframe resolves outside its expected deployed path");
                        await iframe.scrollIntoViewIfNeeded({ timeout });
                        const handle = (await iframe.elementHandle({ timeout }))!;
                        const child = await handle.contentFrame();
                        await handle.dispose();
                        assert.ok(child, "could not enter the scene iframe");
                        frame = child;
                    }
                    await checkScene(page, frame, sceneUrl, runtimeUrl, version, responses);
                    passed++;
                    console.log(`PASS ${label}`);
                } catch (error) {
                    console.error(`FAIL ${label} — ${error instanceof Error ? error.message : error}`);
                }
            }
            console.log(`Documentation scenes: ${passed}/${expected.length + embeds.length} passed on Chromium ${browser.version()}`);
            console.log(`Exporter ${version}, runtime SHA-256 ${actualHash}, site prefix ${prefix}`);
            assert.equal(passed, expected.length + embeds.length);
        } finally {
            await browser.close();
        }
    } finally {
        server.closeAllConnections();
        await new Promise<void>((resolve, reject) => server.close(error => error ? reject(error) : resolve()));
    }
}

run().catch(error => { console.error(error); process.exitCode = 1; });
