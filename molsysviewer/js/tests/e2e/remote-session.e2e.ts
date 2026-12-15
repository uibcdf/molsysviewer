import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { once } from "node:events";
import { createInterface } from "node:readline";
import { buffer, text } from "node:stream/consumers";
import { dirname, resolve } from "node:path";
import { setTimeout as delay } from "node:timers/promises";
import { fileURLToPath } from "node:url";
import type { Page } from "playwright";

import { chromium, failOrExplicitlySkip } from "./e2e-browser";

const __dirname = dirname(fileURLToPath(import.meta.url));

const UPLOAD_PDB = `ATOM      1  N   MET A   1      11.104  13.207   8.551  1.00 20.00           N
ATOM      2  CA  MET A   1      12.560  13.329   8.276  1.00 20.00           C
ATOM      3  C   MET A   1      13.189  11.956   8.001  1.00 20.00           C
ATOM      4  O   MET A   1      12.589  10.935   8.353  1.00 20.00           O
END
`;

function waitForPrefixedJson(lines: ReturnType<typeof createInterface>, prefix: string): Promise<Record<string, any>> {
    return new Promise((resolveValue, rejectValue) => {
        const timeout = setTimeout(() => {
            cleanup();
            rejectValue(new Error(`Python bridge did not emit ${prefix} within 60 seconds`));
        }, 60_000);
        const onLine = (line: string) => {
            if (!line.startsWith(prefix)) return;
            cleanup();
            resolveValue(JSON.parse(line.slice(prefix.length)));
        };
        const onClose = () => {
            cleanup();
            rejectValue(new Error(`Python bridge ended before ${prefix}`));
        };
        const cleanup = () => {
            clearTimeout(timeout);
            lines.off("line", onLine);
            lines.off("close", onClose);
        };
        lines.on("line", onLine);
        lines.on("close", onClose);
    });
}

function assertHardwareRenderer(session: Record<string, any>): void {
    assert.equal(session.webgl2, true, "the render worker must expose WebGL2");
    assert.equal(session.software_rendering, false, `software renderer is not server-rendering evidence: ${session.renderer}`);
    assert.equal(typeof session.renderer, "string");
    assert.ok(session.renderer.length > 0, "the render worker must report its renderer");
    assert.doesNotMatch(session.renderer, /swiftshader|llvmpipe|softpipe|software rasterizer/i);

    const expected = process.env.MSV_EXPECTED_GPU_REGEX;
    if (!expected) return;
    let pattern: RegExp;
    try {
        pattern = new RegExp(expected, "i");
    } catch (error) {
        throw new Error(`MSV_EXPECTED_GPU_REGEX is invalid: ${expected}`, { cause: error });
    }
    assert.match(
        session.renderer,
        pattern,
        `renderer does not match the site certification pattern ${expected}`,
    );
}

async function waitForVideo(page: Page, phase: "initial" | "recovered" | "reconnected", timeout: number) {
    // A newly negotiated stream may start at lower resolution. Check the
    // decoder on the new peer, not the previous frame still in the video tag.
    // Poll the resolved stats. Playwright's waitForFunction checks the
    // truthiness of an async predicate's Promise before it resolves.
    const decodedOnNewPeer = () => page.evaluate(async phase => {
        const runtime = (window as any).__molsysviewerRemoteClient;
        const peer: RTCPeerConnection | undefined = runtime?.peerConnection?.();
        if (!peer || peer.connectionState !== "connected" || peer === (window as any).__lastDecodedPeer) return false;
        if (phase === "reconnected" && (runtime.socket === (window as any).__molsysviewerSocketBeforeReconnect
            || runtime.socket.readyState !== WebSocket.OPEN)) return false;
        const video: HTMLVideoElement = runtime.video;
        if (video.readyState < 2 || video.videoWidth !== 1920 || video.videoHeight !== 1080) return false;
        const reports = await peer.getStats();
        const decoded = Array.from(reports.values()).some(report =>
            report.type === "inbound-rtp" && report.kind === "video" && report.framesDecoded > 0
            && report.frameWidth === 1920 && report.frameHeight === 1080);
        if (!decoded || peer !== runtime.peerConnection()) return false;
        (window as any).__lastDecodedPeer = peer;
        return true;
    }, phase);
    const deadline = performance.now() + timeout;
    while (!await decodedOnNewPeer()) {
        if (performance.now() >= deadline) throw new Error(`${phase} peer failed to decode 1080p within ${timeout} ms`);
        await delay(100);
    }
    assert.equal(await page.locator("canvas").count(), 0, "the remote client must not initialize Mol*/WebGL");
    console.log(`[E2E remote-session] ${Date.now()} ${phase} peer decoded 1080p`);
}

async function downloadExport(page: Page, kind: "image" | "html", filename: string) {
    const [download] = await Promise.all([
        page.waitForEvent("download", { timeout: 30_000 }),
        page.locator(`[data-molsysviewer-export-${kind}="true"]`).click({ timeout: 5_000 }),
    ]);
    assert.equal(download.suggestedFilename(), filename);
    // The suite connects to a shared browser. Its download path is not local.
    const stream = await download.createReadStream();
    assert.ok(stream, `${filename} must expose a completed download stream`);
    return stream;
}

async function molecularVideoPoint(page: Page) {
    // Find a colored interior point in the actual spacefill video. Account
    // for the letterboxing of the 16:9 stream in the taller client viewport.
    const point = await page.waitForFunction(() => {
        const video = document.querySelector("video")!;
        const surface = document.querySelector('[aria-label="Remote molecular viewport"]');
        const width = 320, height = 180;
        const context = new OffscreenCanvas(width, height).getContext("2d")!;
        context.drawImage(video, 0, 0, width, height);
        const pixels = context.getImageData(0, 0, width, height).data;
        const colored = (x: number, y: number) => {
            const i = 4 * (y * width + x);
            const r = pixels[i], g = pixels[i + 1], b = pixels[i + 2];
            return Math.max(r, g, b) - Math.min(r, g, b) > 60;
        };
        const box = video.getBoundingClientRect();
        const scale = Math.min(box.width / width, box.height / height);
        let best = Infinity;
        let target: { x: number; y: number } | undefined;
        for (let y = height / 4; y < height * 0.75; y++) {
            for (let x = width / 4; x < width * 0.75; x++) {
                const dx = x + 0.5 - width / 2, dy = y + 0.5 - height / 2;
                const distance = dx * dx + dy * dy;
                if (distance >= best || !colored(x, y) || !colored(x - 2, y) || !colored(x + 2, y)
                    || !colored(x, y - 2) || !colored(x, y + 2)) continue;
                const point = { x: box.x + box.width / 2 + dx * scale, y: box.y + box.height / 2 + dy * scale };
                if (document.elementFromPoint(point.x, point.y) !== surface) continue;
                target = point;
                best = distance;
            }
        }
        return target;
    }, undefined, { timeout: 10_000, polling: 100 });
    return point.jsonValue();
}

async function run(): Promise<void> {
    const bridge = spawn(
        process.env.PYTHON || "python",
        [resolve(__dirname, "remote-session-bridge.py")],
        { stdio: ["pipe", "pipe", "pipe"] },
    );
    // The bridge's stderr is captured rather than inherited so its failure can be read
    // and classified, and it is echoed so nothing is swallowed.
    let bridgeStderr = "";
    bridge.stderr.setEncoding("utf8");
    bridge.stderr.on("data", chunk => {
        bridgeStderr += chunk;
        process.stderr.write(chunk);
    });
    const lines = createInterface({ input: bridge.stdout });
    const exited = once(bridge, "exit");
    const request = (command: string, prefix: string) => {
        const result = waitForPrefixedJson(lines, prefix);
        bridge.stdin.write(command + "\n");
        return result;
    };
    let browser: Awaited<ReturnType<typeof chromium.launch>> | null = null;
    try {
        let session: Record<string, any>;
        try {
            session = await waitForPrefixedJson(lines, "MSV_REMOTE_SESSION=");
        } catch (error) {
            // This suite certifies server-side rendering on a GPU host: `assertHardwareRenderer`
            // rejects swiftshader and llvmpipe by name. A host whose command-line browser
            // cannot commit an http navigation cannot run it at all -- the worker page stays
            // at about:blank, so no canvas appears and the worker reports it never loaded
            // (uibcdf/molsysviewer#77).
            //
            // Routed through `failOrExplicitlySkip` rather than skipped quietly: this file
            // still fails by default, and opting out stays an explicit, visible act.
            if (bridgeStderr.includes("the render worker page never loaded")) {
                failOrExplicitlySkip(
                    "the render worker page never loaded, so server-side rendering cannot be " +
                        "certified on this host (uibcdf/molsysviewer#77)",
                    error,
                );
            }
            throw error;
        }
        assertHardwareRenderer(session);
        console.log(`[E2E remote-session] renderer=${session.renderer}`);

        browser = await chromium.launch();
        const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
        const errors: string[] = [];
        page.on("pageerror", error => errors.push(String(error)));
        page.on("console", message => {
            if (message.type() === "error") errors.push(message.text());
        });
        await page.goto(session.client_url, { waitUntil: "domcontentloaded" });
        try {
            await waitForVideo(page, "initial", 30_000);
        } catch (error) {
            const client = await page.evaluate(() => {
                const runtime = (window as any).__molsysviewerRemoteClient;
                const peer = runtime?.peerConnection?.();
                return {
                    runtime: !!runtime,
                    socket: runtime?.socket?.readyState,
                    connectionState: peer?.connectionState,
                    iceConnectionState: peer?.iceConnectionState,
                    signalingState: peer?.signalingState,
                    videoReadyState: runtime?.video?.readyState,
                    videoWidth: runtime?.video?.videoWidth,
                    status: document.querySelector('[data-molsysviewer-remote-status]')?.textContent,
                };
            });
            const backend = await request("stop", "MSV_REMOTE_RESULT=");
            throw new Error(`remote peer timeout: ${JSON.stringify({ client, backend, errors })}`, { cause: error });
        }

        console.log(`[E2E remote-session] ${Date.now()} requesting worker restart`);
        const recovery = await request("kill-worker", "MSV_REMOTE_WORKER_RECOVERED=");
        assert.equal(recovery.state, "recovered");
        assertHardwareRenderer(recovery);
        assert.equal(recovery.previous_pid, session.pid);
        assert.notEqual(recovery.pid, recovery.previous_pid);
        console.log(`[E2E remote-session] ${Date.now()} worker ${recovery.previous_pid} replaced by ${recovery.pid}`);
        await waitForVideo(page, "recovered", 45_000);

        await page.evaluate(() => {
            const runtime = (window as any).__molsysviewerRemoteClient;
            (window as any).__molsysviewerSocketBeforeReconnect = runtime.socket;
            runtime.socket.close(4000, "E2E reconnect probe");
        });
        try {
            await waitForVideo(page, "reconnected", 30_000);
        } catch (error) {
            const client = await page.evaluate(() => {
                const runtime = (window as any).__molsysviewerRemoteClient;
                const peer = runtime.peerConnection?.();
                return {
                    socketReadyState: runtime.socket?.readyState,
                    socketChanged: runtime.socket !== (window as any).__molsysviewerSocketBeforeReconnect,
                    peerConnectionState: peer?.connectionState,
                    peerIceState: peer?.iceConnectionState,
                    videoReadyState: runtime.video?.readyState,
                    status: document.querySelector('[data-molsysviewer-remote-status]')?.textContent,
                    statusKind: document.querySelector('[data-molsysviewer-remote-status]')?.getAttribute('data-molsysviewer-remote-status'),
                };
            });
            const backend = await request("stop", "MSV_REMOTE_RESULT=");
            const { worker_peer_diagnostics: workerPeerDiagnostics, ...backendSummary } = backend;
            throw new Error(`remote reconnect timeout: ${JSON.stringify({
                client,
                backend: backendSummary,
                workerPeer: {
                    connectionState: workerPeerDiagnostics?.connectionState,
                    iceConnectionState: workerPeerDiagnostics?.iceConnectionState,
                    signalingState: workerPeerDiagnostics?.signalingState,
                },
                errors,
            })}`, { cause: error });
        }

        await page.evaluate(() => {
            (window as any).__molsysviewerRemoteClient.workbench.panel.setExpanded(true);
        });
        await page.locator('[data-molsysviewer-group-panel-tab="whole"]').click();
        await page.locator('[data-molsysviewer-whole-presence="true"]').waitFor({ timeout: 5_000 });
        const representation = page.locator('select[data-molsysviewer-whole-representation="true"]');
        await representation.selectOption("spacefill");
        await page.waitForFunction(() =>
            (document.querySelector('select[data-molsysviewer-whole-representation="true"]') as HTMLSelectElement | null)?.value === "spacefill"
        );
        await page.locator('[data-molsysviewer-whole-visibility="hide"]').click();
        await page.locator('[data-molsysviewer-whole-visibility="show"]').waitFor({ timeout: 5_000 });
        await page.locator('[data-molsysviewer-whole-visibility="show"]').click();
        await page.locator('[data-molsysviewer-whole-visibility="hide"]').waitFor({ timeout: 5_000 });
        await page.evaluate(() => {
            (window as any).__molsysviewerRemoteClient.workbench.panel.setExpanded(false);
        });

        const trajectorySlider = page.locator('[data-molsysviewer-trajectory-frame="true"]');
        await trajectorySlider.waitFor({ state: "visible", timeout: 5_000 });
        assert.equal(await trajectorySlider.getAttribute("max"), "4999");
        await trajectorySlider.evaluate((element: HTMLInputElement) => {
            element.value = "7";
            element.dispatchEvent(new Event("input", { bubbles: true }));
            element.dispatchEvent(new Event("change", { bubbles: true }));
        });
        await page.waitForFunction(() =>
            (window as any).__molsysviewerRemoteClient.workbench.trajectory.currentFrame === 7
        );
        await page.locator('[data-molsysviewer-trajectory-step="next"]').click();
        await page.waitForFunction(() =>
            (window as any).__molsysviewerRemoteClient.workbench.trajectory.currentFrame === 8
        );

        await page.evaluate(() => {
            (window as any).__molsysviewerRemoteClient.workbench.panel.setExpanded(true);
        });
        await page.locator('[data-molsysviewer-group-panel-tab="export"]').click();
        const png = await buffer(await downloadExport(page, "image", "molsysviewer.png"));
        assert.deepEqual([...png.subarray(0, 8)], [137, 80, 78, 71, 13, 10, 26, 10]);
        assert.equal(png.toString("ascii", 12, 16), "IHDR");
        assert.deepEqual([png.readUInt32BE(16), png.readUInt32BE(20)], [3840, 2160]);
        assert.equal(png.subarray(-8, -4).toString("ascii"), "IEND");
        const html = await text(await downloadExport(page, "html", "molsysviewer.html"));
        assert.match(html.slice(0, 200), /<!doctype html>/i);
        assert.match(html, /MolSysViewer/);
        console.log("[E2E remote-session] PNG and HTML downloads verified");
        await page.evaluate(() => {
            (window as any).__molsysviewerRemoteClient.workbench.panel.setExpanded(false);
        });

        const viewport = page.locator('[aria-label="Remote molecular viewport"]');
        const box = await viewport.boundingBox();
        assert.ok(box);
        const before = await request("camera", "MSV_REMOTE_CAMERA=");
        await page.mouse.move(box.x + box.width * 0.45, box.y + box.height * 0.5);
        await page.mouse.down();
        await page.mouse.move(box.x + box.width * 0.6, box.y + box.height * 0.58, { steps: 12 });
        await page.mouse.up();
        const after = await request("camera", "MSV_REMOTE_CAMERA=");
        assert.notDeepEqual(after.position, before.position, "the remote drag must move the worker camera");

        const point = await molecularVideoPoint(page);
        assert.ok(point);
        await page.mouse.click(point.x, point.y);
        await page.waitForFunction(() =>
            (window as any).__molsysviewerRemoteClient.workbench.activeSelectionAtomCount > 0,
            undefined, { timeout: 10_000 },
        );
        const selection = await request("selection", "MSV_REMOTE_SELECTION=");
        assert.equal(selection.kind, "structure");
        assert.ok(selection.picked.some((atom: number) => selection.selected.includes(atom)),
            "the Python selection must include an atom from the video pick");
        console.log("[E2E remote-session] camera motion and molecular selection verified");

        await page.mouse.click(point.x, point.y, { button: "right" });
        const contextMenu = page.locator('[data-molsysviewer-context-menu="true"]');
        await contextMenu.waitFor({ state: "visible", timeout: 5_000 });
        const contextTitle = await page.locator('[data-molsysviewer-context-menu-title="true"]').textContent();
        assert.notEqual(contextTitle, "Canvas", "worker picking must project the molecular target, not an empty fallback");
        const measure = contextMenu.locator('[data-molsysviewer-context-submenu="Measure"]');
        if (await measure.isVisible()) await measure.click();
        assert.equal(
            await contextMenu.getByRole("menuitem", { name: "Distance", exact: true }).count(),
            0,
            "unsupported remote measurement startup must not be offered",
        );
        if (await contextMenu.getByRole("menu", { name: "Measure", exact: true }).isVisible()) {
            await page.keyboard.press("Escape");
        }
        await contextMenu.getByRole("menuitem", { name: "Focus Target", exact: true }).click({ timeout: 5_000 });
        await contextMenu.waitFor({ state: "hidden", timeout: 5_000 });

        await request("prepare-upload", "MSV_REMOTE_UPLOAD_READY=");
        await page.locator('[data-molsysviewer-upload-input="true"]').setInputFiles({
            name: "uploaded.pdb",
            mimeType: "chemical/x-pdb",
            buffer: Buffer.from(UPLOAD_PDB),
        });
        await page.locator('[data-molsysviewer-upload-status="loaded"]').waitFor({ timeout: 30_000 });
        await page.waitForFunction(() =>
            document.querySelector('[data-molsysviewer-upload-status="loaded"]')?.textContent?.includes("4 atoms")
        );

        const result = await request("stop", "MSV_REMOTE_RESULT=");
        const {
            active_selection_count: activeSelectionCount,
            context_kind: contextKind,
            context_action: contextAction,
            worker_peer_diagnostics: workerPeerDiagnostics,
            ...lifecycle
        } = result;
        assert.equal(contextKind, "structure");
        assert.equal(contextAction, "focus_target");
        assert.equal(activeSelectionCount, 0, "replacing the molecular system must clear stale selection indices");
        assert.ok(
            workerPeerDiagnostics?.stats?.some((item: any) =>
                item.type === "outbound-rtp" && Number(item.framesEncoded ?? item.framesSent ?? 0) > 0
            ),
            `render worker must encode video frames: ${JSON.stringify(workerPeerDiagnostics)}`,
        );
        assert.deepEqual(lifecycle, {
            video_connected: true,
            registrations: 2,
            input_channel_open: true,
            worker_input_received: true,
            whole_visible: true,
            whole_representation: null,
            trajectory_frame: 0,
            n_atoms: 4,
            label: "uploaded",
            service_failure: null,
            worker_host_failure: null,
            worker_recovery_count: 1,
            worker_recovery_state: "recovered",
        });
        await page.waitForFunction(() =>
            document.querySelector('[data-molsysviewer-remote-status]')?.getAttribute('data-molsysviewer-remote-status') === "disconnected",
            undefined,
            { timeout: 5_000 },
        );
        assert.deepEqual(await exited, [0, null]);
        assert.deepEqual(errors, []);
        console.log("[E2E remote-session] 1080p video, workbench, trajectory, PNG/HTML export, upload, camera and authoritative picking passed");
    } finally {
        // Let the bridge's finally block reap its Chrome process even on a
        // failed assertion. Killing Python first can orphan a live GPU worker.
        if (bridge.exitCode === null && bridge.signalCode === null) {
            bridge.stdin.end();
            const fallback = setTimeout(() => bridge.kill("SIGTERM"), 12_000);
            try { await exited; }
            finally { clearTimeout(fallback); }
        }
        await browser?.close();
    }
}

run().catch(error => {
    console.error(error);
    process.exit(1);
});
