import assert from "node:assert/strict";
import { spawn, type ChildProcessWithoutNullStreams } from "node:child_process";
import { once } from "node:events";
import { createServer } from "node:http";
import { createInterface } from "node:readline";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import type { Page } from "playwright";

import { chromium } from "./e2e-browser";

const __dirname = dirname(fileURLToPath(import.meta.url));

const UPLOAD_PDB = `ATOM      1  N   MET A   1      11.104  13.207   8.551  1.00 20.00           N
ATOM      2  CA  MET A   1      12.560  13.329   8.276  1.00 20.00           C
ATOM      3  C   MET A   1      13.189  11.956   8.001  1.00 20.00           C
ATOM      4  O   MET A   1      12.589  10.935   8.353  1.00 20.00           O
END
`;

function waitForJson(lines: ReturnType<typeof createInterface>, prefix: string): Promise<any> {
    return new Promise((resolveValue, rejectValue) => {
        const lineHandler = (line: string) => {
            if (!line.startsWith(prefix)) return;
            cleanup();
            resolveValue(JSON.parse(line.slice(prefix.length)));
        };
        const closeHandler = () => {
            cleanup();
            rejectValue(new Error(`Python bridge ended before ${prefix}`));
        };
        const cleanup = () => {
            lines.off("line", lineHandler);
            lines.off("close", closeHandler);
        };
        lines.on("line", lineHandler);
        lines.on("close", closeHandler);
    });
}

function requestBridge(
    bridge: Pick<ChildProcessWithoutNullStreams, "stdin">,
    lines: ReturnType<typeof createInterface>,
    command: string,
    prefix: string,
): Promise<any> {
    const response = waitForJson(lines, prefix);
    bridge.stdin.write(`${command}\n`);
    return response;
}

async function runEmbeddedHost() {
    const bridge = spawn(process.env.PYTHON || "python", [
        resolve(__dirname, "embedded-session-bridge.py"),
    ], { stdio: ["pipe", "pipe", "inherit"] });
    const lines = createInterface({ input: bridge.stdout });
    const exited = once(bridge, "exit");
    const host = createServer();
    let browser: Awaited<ReturnType<typeof chromium.launch>> | undefined;
    try {
        let urls = await waitForJson(lines, "MSV_EMBED=");
        const origins = [new URL(urls.panel).origin, new URL(urls.witness).origin];
        assert.notEqual(origins[0], origins[1]);
        host.on("request", (_, res) => {
            res.setHeader("Content-Type", "text/html");
            res.setHeader("Content-Security-Policy", `default-src 'none'; frame-src ${origins.join(" ")}`);
            res.end("<!doctype html><title>Host</title><main></main><aside></aside>");
        });
        host.listen(0, "127.0.0.1");
        await once(host, "listening");
        const address = host.address();
        assert.ok(address && typeof address !== "string");
        browser = await chromium.launch();
        const page = await browser.newPage({ viewport: { width: 1400, height: 1080 } });
        const errors: string[] = [];
        page.on("pageerror", error => errors.push(error.name));
        await page.goto(`http://127.0.0.1:${address.port}/`);
        const attach = async (name: string, src: string) => {
            await page.evaluate(({ name, src }) => {
                const frame = document.createElement("iframe");
                frame.name = name;
                frame.width = "1000";
                frame.height = "500";
                frame.src = src;
                document.querySelector(name === "panel" ? "main" : "aside")!.append(frame);
            }, { name, src });
            const ui = page.frameLocator(`iframe[name="${name}"]`);
            await ui.locator('[data-molsysviewer-remote-status="ready"]').waitFor({ state: "attached" });
            await ui.locator("canvas").waitFor();
            const toggle = ui.locator('[data-molsysviewer-group-panel-toggle="true"]');
            if (await toggle.filter({ hasText: /^>$/ }).isVisible()) await toggle.click();
            await ui.locator('[data-molsysviewer-group-panel-tab="selection"]').click();
            return ui;
        };
        const witness = await attach("witness", urls.witness);
        const witnessCard = witness.locator("[data-molsysviewer-active-selection-card]");
        for (let cycle = 0; cycle < 2; cycle++) {
            assert.equal(new URL(urls.panel).origin, origins[0]);
            const ui = await attach("panel", urls.panel);
            await requestBridge(bridge, lines, "attached", "MSV_SELECTED=");
            await witnessCard.getByText(/^1 atom in /).waitFor();
            // The active dot compares the exact atom list against the saved selection.
            const active = (tag: string) => ui.locator(`[data-molsysviewer-saved-selection-card="${tag}"]`)
                .locator('[data-molsysviewer-saved-selection-active-dot="true"]');
            await active("first").waitFor();
            const element = page.locator('iframe[name="panel"]');
            const frame = page.frame({ name: "panel" })!;
            for (const width of [820, 1050]) {
                const before = await ui.locator("canvas").evaluate((c: HTMLCanvasElement) => c.width);
                const box = await element.boundingBox();
                assert.ok(box);
                await element.evaluate((el: HTMLIFrameElement) => { el.hidden = true; });
                await element.waitFor({ state: "hidden" });
                await element.evaluate((el: HTMLIFrameElement, w) => {
                    el.width = String(w);
                    el.style.marginLeft = w < 1000 ? "120px" : "0";
                    el.hidden = false;
                }, width);
                await frame.waitForFunction(({ width, before }) => {
                    const canvas = document.querySelector("canvas");
                    return innerWidth === width && !!canvas && canvas.width > 0 && canvas.width !== before;
                }, { width, before });
                assert.notEqual((await element.boundingBox())?.x, box.x);
                await active("first").waitFor();
            }
            await ui.locator('[data-molsysviewer-saved-selection-activate="second"]').click();
            await active("second").waitFor();
            assert.deepEqual(await requestBridge(bridge, lines, "activated", "MSV_RETURNED="), [1, 19]);
            await element.evaluate(el => el.remove());
            assert.ok(frame.isDetached());
            if (cycle === 0) urls = await requestBridge(bridge, lines, "removed", "MSV_EMBED=");
        }
        await requestBridge(bridge, lines, "removed", "MSV_SURVIVED=");
        await witnessCard.getByText(/^3 atoms in /).waitFor();
        bridge.stdin.write("stop\n");
        assert.deepEqual(await exited, [0, null]);
        assert.deepEqual(errors, []);
        console.log("[E2E embedded host] bidirectional selection, resize, retirement, reopen and independent view passed");
    } finally {
        await browser?.close();
        host.close();
        if (bridge.exitCode === null) bridge.kill("SIGTERM");
    }
}

async function runAddonPanel() {
    const bridge = spawn(process.env.PYTHON || "python", [
        resolve(__dirname, "remote-client-rendering-bridge.py"), "--addon-panel",
    ], { stdio: ["pipe", "pipe", "inherit"] });
    const lines = createInterface({ input: bridge.stdout });
    const exited = once(bridge, "exit");
    let browser: Awaited<ReturnType<typeof chromium.launch>> | undefined;
    try {
        const session = await waitForJson(lines, "MSV_CLIENT_RENDER_SESSION=");
        browser = await chromium.launch();
        const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
        const errors: string[] = [];
        page.on("pageerror", error => errors.push(String(error)));
        page.on("console", message => {
            if (message.type() === "error") errors.push(message.text());
        });
        const response = await page.goto(session.client_url, { waitUntil: "domcontentloaded" });
        assert.match(response?.headers()["content-security-policy"] ?? "", /(?:^|; )script-src 'self';/);
        await page.locator('[data-molsysviewer-remote-status="ready"]').waitFor({ state: "attached" });
        bridge.stdin.write("open-workbench\n");

        const workspace = page.locator('[data-molsysviewer-addon-workspace-tab="remote-report"]');
        const core = page.locator('[data-molsysviewer-addon-workspace-tab="core"]');
        const reportState = page.locator('[data-remote-panel-state="true"]');
        const mount = async () => {
            const [module] = await Promise.all([
                page.waitForResponse(response =>
                    new URL(response.url()).pathname.startsWith("/session/addon-modules/") && response.ok()),
                workspace.click(),
            ]);
            await reportState.waitFor({ state: "visible" });
            await page.waitForFunction(() =>
                document.querySelector("[data-remote-panel-state]")?.textContent === "Panel state from Python");
            assert.equal(await page.locator("[data-remote-panel-mounts]").getAttribute("data-remote-panel-mounts"), "1");
            return module.url();
        };
        const firstUrl = await mount();
        await core.click();
        await reportState.waitFor({ state: "detached" });
        assert.equal(await page.locator("body").getAttribute("data-remote-panel-unmounted"), "true");
        assert.notEqual(await mount(), firstUrl);
        assert.deepEqual(errors, []);

        const finished = waitForJson(lines, "MSV_CLIENT_RENDER_RESULT=");
        bridge.stdin.write("stop\n");
        const result = await finished;
        assert.equal(result.structure_complete, true);
        assert.equal(result.service_failure, null);
        assert.deepEqual(await exited, [0, null]);
        console.log("[E2E remote-client-rendering] authenticated add-on mount, cleanup and remount passed");
    } finally {
        await browser?.close();
        if (bridge.exitCode === null) bridge.kill("SIGTERM");
    }
}

async function checkPngDownload(page: Page) {
    // Exercise the portable download at native viewport resolution. The
    // default 2× export has separate renderer timing evidence under #22.
    const scale = page.getByRole("combobox", { name: "Resolution Scale" });
    await scale.selectOption("1");
    const expectedSize = await page.locator("canvas").evaluate((canvas: HTMLCanvasElement) => [canvas.width, canvas.height]);
    const [pngDownload] = await Promise.all([
        page.waitForEvent("download", { timeout: 60_000 }),
        page.locator('[data-molsysviewer-export-image="true"]').click(),
    ]);
    assert.equal(pngDownload.suggestedFilename(), "molsysviewer.png");
    const pngStream = await pngDownload.createReadStream();
    assert.ok(pngStream, "local PNG download must expose a byte stream");
    const chunks: Buffer[] = [];
    for await (const chunk of pngStream) chunks.push(Buffer.from(chunk));
    const png = Buffer.concat(chunks);
    assert.deepEqual([...png.subarray(0, 8)], [137, 80, 78, 71, 13, 10, 26, 10]);
    assert.equal(png.toString("ascii", 12, 16), "IHDR");
    const decodedSize = await page.evaluate(async encoded => {
        const bytes = Uint8Array.from(atob(encoded), value => value.charCodeAt(0));
        const image = await createImageBitmap(new Blob([bytes], { type: "image/png" }));
        try { return [image.width, image.height]; }
        finally { image.close(); }
    }, png.toString("base64"));
    assert.deepEqual(decodedSize, expectedSize);
    console.log(`[E2E remote-client-rendering] PNG downloaded and decoded at ${decodedSize.join("×")} px`);
}

async function molecularTarget(page: Page) {
    // The remote client exposes no Mol* controller. Find an interior pixel
    // in the actual pentalanine draw, then let Python identify the click.
    const canvas = page.locator("canvas");
    const png = await canvas.screenshot({ scale: "css" });
    return canvas.evaluate(async (element, encoded) => {
        const bytes = Uint8Array.from(atob(encoded), c => c.charCodeAt(0));
        const image = await createImageBitmap(new Blob([bytes], { type: "image/png" }));
        const { width, height } = image;
        const context = new OffscreenCanvas(width, height).getContext("2d")!;
        try { context.drawImage(image, 0, 0); }
        finally { image.close(); }
        const box = element.getBoundingClientRect();
        if (Math.round(box.width) !== width || Math.round(box.height) !== height) {
            throw new Error("Canvas changed dimensions during the molecular pick");
        }
        const pixels = context.getImageData(0, 0, width, height).data;
        // The fixture has a uniform light background. Ignore the margins
        // containing controls and the thin antialiased edges of the molecule.
        const foreground = (x: number, y: number) => {
            const i = 4 * (y * width + x);
            return Math.max(pixels[i], pixels[i + 1], pixels[i + 2]) < 215;
        };
        let nearest = Infinity;
        let point: { x: number; y: number } | undefined;
        for (let y = Math.floor(height / 4); y < height * 0.75; y += 2) {
            for (let x = Math.floor(width / 4); x < width * 0.75; x += 2) {
                const distance = (x - width / 2) ** 2 + (y - height / 2) ** 2;
                if (distance >= nearest || !foreground(x, y)
                    || !foreground(x - 5, y) || !foreground(x + 5, y)
                    || !foreground(x, y - 5) || !foreground(x, y + 5)) continue;
                if (document.elementFromPoint(box.x + x, box.y + y) !== element) continue;
                point = { x, y };
                nearest = distance;
            }
        }
        if (!point) throw new Error("No unobscured pentalanine target in the reconnected canvas");
        return point;
    }, png.toString("base64"));
}

async function run(pngOnly: boolean) {
    const bridge = spawn(
        process.env.PYTHON || "python",
        [resolve(__dirname, "remote-client-rendering-bridge.py")],
        { stdio: ["pipe", "pipe", "inherit"] },
    );
    const lines = createInterface({ input: bridge.stdout });
    let browser: Awaited<ReturnType<typeof chromium.launch>> | null = null;
    try {
        const session = await waitForJson(lines, "MSV_CLIENT_RENDER_SESSION=");
        browser = await chromium.launch();
        const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
        const errors: string[] = [];
        page.on("pageerror", error => errors.push(String(error)));
        page.on("console", message => {
            if (message.type() === "error") errors.push(message.text());
        });
        await page.goto(session.client_url, { waitUntil: "domcontentloaded" });
        await page.waitForFunction(() => {
            const runtime = (window as any).__molsysviewerRemoteClient;
            const canvas = document.querySelector("canvas") as HTMLCanvasElement | null;
            return runtime?.socket?.readyState === WebSocket.OPEN
                && canvas !== null && canvas.width > 0 && canvas.height > 0;
        }, undefined, { timeout: 30_000 });
        const surface = await page.evaluate(async () => {
            await document.fonts.ready;
            const fontStyle = document.querySelector<HTMLStyleElement>("#molsysviewer-font-varela");
            return {
                canvases: document.querySelectorAll("canvas").length,
                videos: document.querySelectorAll("video").length,
                webgl2: !!document.querySelector("canvas")?.getContext("webgl2"),
                embeddedVarela: fontStyle?.textContent?.includes("data:font/woff2;base64,") === true,
                varelaLoaded: document.fonts.check('12px "Varela Round"'),
                externalFontLinks: document.querySelectorAll('link[href*="fonts.googleapis.com"]').length,
                status: document.querySelector('[data-molsysviewer-remote-status]')?.getAttribute(
                    "data-molsysviewer-remote-status",
                ),
            };
        });
        assert.equal(surface.canvases, 1);
        assert.equal(surface.videos, 0, "client rendering must not create a remote video viewport");
        assert.equal(surface.webgl2, true);
        assert.equal(surface.embeddedVarela, true);
        assert.equal(surface.varelaLoaded, true);
        assert.equal(surface.externalFontLinks, 0);
        assert.equal(surface.status, "ready");

        const structure = await requestBridge(bridge, lines, "client-structure", "MSV_CLIENT_RENDER_STRUCTURE=");
        assert.equal(structure.registrations, 1);
        const panelToggle = page.locator('[data-molsysviewer-group-panel-toggle="true"]');
        const openStudio = async () => {
            // Reconnection can restore Studio between a visibility check
            // and Playwright resolving the collapsed-only locator again.
            // Read and act on the same toggle in one browser task.
            await panelToggle.evaluate((button: HTMLButtonElement) => {
                if (button.textContent === ">") button.click();
            });
            await panelToggle.filter({ hasText: /^<$/ }).waitFor();
        };
        await openStudio();
        await page.locator('[data-molsysviewer-group-panel-tab="export"]').click();
        await checkPngDownload(page);
        if (pngOnly) {
            const stopped = once(bridge, "exit");
            const result = await requestBridge(bridge, lines, "stop", "MSV_CLIENT_RENDER_RESULT=");
            assert.equal(result.structure_complete, true);
            assert.equal(result.n_atoms, 62);
            assert.equal(result.service_failure, null);
            assert.deepEqual(errors, []);
            assert.deepEqual(await stopped, [0, null]);
            return;
        }
        await panelToggle.click();

        await page.evaluate(() => {
            const runtime = (window as any).__molsysviewerRemoteClient;
            (window as any).__molsysviewerClientRenderSocketBeforeReconnect = runtime.socket;
            runtime.socket.close(4000, "E2E client-render reconnect probe");
        });
        await page.waitForFunction(() => {
            const runtime = (window as any).__molsysviewerRemoteClient;
            return runtime.socket !== (window as any).__molsysviewerClientRenderSocketBeforeReconnect
                && runtime.socket.readyState === WebSocket.OPEN
                && runtime.registered === true
                && document.querySelectorAll("canvas").length === 1;
        }, undefined, { timeout: 30_000 });
        const reconnected = await requestBridge(bridge, lines, "client-structure", "MSV_CLIENT_RENDER_STRUCTURE=");
        assert.equal(reconnected.registrations, 2);

        // Registration precedes restoration of the Studio drawer. Establish
        // its layout before measuring the canvas for a real camera drag.
        await openStudio();
        await page.locator('[data-molsysviewer-group-panel-tab="whole"]').click();
        const canvas = page.locator("canvas");
        await canvas.hover({ trial: true });
        const cameraBefore = await requestBridge(
            bridge,
            lines,
            "camera",
            "MSV_CLIENT_RENDER_CAMERA=",
        );
        assert.ok(cameraBefore, "Python must observe the initial client camera snapshot");
        const canvasBox = await canvas.boundingBox();
        assert.ok(canvasBox, "the local Mol* canvas must have a visible bounding box");
        await page.mouse.move(
            canvasBox.x + canvasBox.width * 0.5,
            canvasBox.y + canvasBox.height * 0.5,
        );
        await page.mouse.down();
        await page.mouse.move(
            canvasBox.x + canvasBox.width * 0.68,
            canvasBox.y + canvasBox.height * 0.57,
            { steps: 12 },
        );
        await page.mouse.up();
        const cameraAfter = await requestBridge(
            bridge,
            lines,
            "camera",
            "MSV_CLIENT_RENDER_CAMERA=",
        );
        assert.notDeepEqual(cameraAfter, cameraBefore, "local canvas drag must update Python camera state");

        await requestBridge(bridge, lines, "arm-pick", "MSV_PICK_READY=");
        const position = await molecularTarget(page);
        await canvas.click({ position });
        const selection = await requestBridge(bridge, lines, "molecular-pick", "MSV_CLIENT_RENDER_SELECTION=");
        assert.equal(selection.kind, "structure", JSON.stringify({ position, selection }));
        assert.ok(selection.picked.length > 0 && selection.selected.length > 0);
        assert.ok(selection.picked.some((atom: number) => selection.selected.includes(atom)),
            "The Python selection must contain an atom from the clicked molecule");

        await openStudio();
        await page.locator('[data-molsysviewer-group-panel-tab="whole"]').click();
        const representation = page.locator('select[data-molsysviewer-whole-representation="true"]');
        await representation.waitFor({ state: "visible", timeout: 10_000 });
        await representation.selectOption("spacefill");
        await page.waitForFunction(() =>
            (document.querySelector('select[data-molsysviewer-whole-representation="true"]') as HTMLSelectElement | null)?.value
                === "spacefill"
        );
        await page.locator('[data-molsysviewer-group-panel-tab="system"]').click();
        const groupItem = page.locator('[data-molsysviewer-group-item="true"]').first();
        await groupItem.waitFor({ state: "visible", timeout: 10_000 });
        await groupItem.click();
        await page.locator('[data-molsysviewer-group-panel-tab="selection"]').click();
        await page.locator('[data-molsysviewer-active-selection-card="true"]').waitFor({
            state: "visible",
            timeout: 10_000,
        });

        const trajectorySlider = page.locator('[data-molsysviewer-trajectory-frame="true"]');
        const controls = await page.getByRole("button", { name: "Show canvas controls" }).boundingBox();
        assert.ok(controls);
        await page.mouse.move(controls.x + controls.width / 2, controls.y + controls.height / 2);
        await trajectorySlider.waitFor({ state: "visible", timeout: 10_000 });
        await trajectorySlider.fill("7");
        await page.waitForFunction(() =>
            (document.querySelector('[data-molsysviewer-trajectory-frame="true"]') as HTMLInputElement | null)?.value
                === "7"
        );
        await page.locator('[data-molsysviewer-trajectory-step="next"]').click();
        await page.waitForFunction(() =>
            (document.querySelector('[data-molsysviewer-trajectory-frame="true"]') as HTMLInputElement | null)?.value
                === "8"
        );

        await page.locator('[data-molsysviewer-group-panel-tab="export"]').click();
        const htmlDownloadPromise = page.waitForEvent("download", { timeout: 30_000 });
        await page.locator('[data-molsysviewer-export-html="true"]').click();
        const htmlDownload = await htmlDownloadPromise;
        assert.equal(htmlDownload.suggestedFilename(), "molsysviewer.html");
        const htmlStream = await htmlDownload.createReadStream();
        assert.ok(htmlStream, "canonical HTML download must expose a byte stream");
        const htmlPrefix = await new Promise<string>((resolvePrefix, rejectPrefix) => {
            htmlStream!.once("data", chunk => resolvePrefix(Buffer.from(chunk).subarray(0, 64).toString("utf8")));
            htmlStream!.once("error", rejectPrefix);
        });
        assert.match(htmlPrefix.toLowerCase(), /<!doctype html>/);
        htmlStream!.destroy();

        const preUploadState = await requestBridge(
            bridge,
            lines,
            "state",
            "MSV_CLIENT_RENDER_STATE=",
        );
        assert.equal(preUploadState.n_atoms, 62);
        assert.ok(preUploadState.selection_count > 0);
        assert.equal(preUploadState.trajectory_frame, 8);
        assert.equal(preUploadState.whole_representation, "spacefill");

        await page.locator('[data-molsysviewer-upload-input="true"]').setInputFiles({
            name: "client-upload.pdb",
            mimeType: "chemical/x-pdb",
            buffer: Buffer.from(UPLOAD_PDB),
        });
        await page.locator('[data-molsysviewer-upload-status="loaded"]').waitFor({
            state: "visible",
            timeout: 30_000,
        });
        assert.match(
            await page.locator('[data-molsysviewer-upload-status="loaded"]').innerText(),
            /client-upload\.pdb: 4 atoms · 1 frame/,
        );

        const stopped = once(bridge, "exit");
        const result = await requestBridge(bridge, lines, "stop", "MSV_CLIENT_RENDER_RESULT=");
        const {
            active_selection_count: activeSelectionCount,
            trajectory_frame: trajectoryFrame,
            ...lifecycle
        } = result;
        assert.equal(activeSelectionCount, 0, "replacement upload must clear the stale selection");
        assert.equal(trajectoryFrame, 0, "replacement upload must reset the trajectory frame");
        assert.deepEqual(lifecycle, {
            ready: true,
            structure_complete: true,
            n_atoms: 4,
            registrations: 2,
            whole_representation: null,
            service_failure: null,
        });
        await page.waitForFunction(() =>
            document.querySelector('[data-molsysviewer-remote-status]')?.getAttribute(
                "data-molsysviewer-remote-status",
            ) === "disconnected",
            undefined,
            { timeout: 5_000 },
        );
        assert.deepEqual(await stopped, [0, null]);
        assert.deepEqual(errors, []);
        console.log("[E2E remote-client-rendering] local WebGL, reconnect, actions, exports and upload passed");
    } finally {
        await browser?.close();
        if (bridge.exitCode === null) bridge.kill("SIGTERM");
    }
}

async function main() {
    if (process.argv.includes("--embedded-host")) return runEmbeddedHost();
    if (process.argv.includes("--png-only")) {
        await run(true);
        return;
    }
    await runAddonPanel();
    if (!process.argv.includes("--addon-panel")) await run(false);
}

main().catch(error => {
    console.error(error);
    process.exit(1);
});
