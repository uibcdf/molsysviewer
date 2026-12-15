import assert from "node:assert/strict";
import { buffer } from "node:stream/consumers";
import type { Page } from "playwright";

type Format = "png" | "html";
type Placement = "client" | "server";

// Keep the diagnostic vocabulary closed. Frames can also contain credentials,
// molecular data, download URLs and error messages from another process.
export function exportSignal(frame: string | Buffer, sent: boolean, format: Format) {
    if (typeof frame !== "string" || frame.length > 16_384) return;
    let message;
    try { message = JSON.parse(frame); }
    catch { return; }
    if (message?.kind !== "control") return;
    const envelope = message.envelope;
    if (sent) {
        const expected = format === "png" ? "download_image" : "export_html";
        if (envelope?.action === "interaction_context_action" && envelope.payload?.action === expected) return "sent";
    } else {
        if (envelope?.action === "remote_download_failed") return "rejected";
        if (envelope?.action === "remote_download_ready"
            && envelope.payload?.filename === `molsysviewer.${format}`) return "ready";
    }
}

async function localPngStatus(page: Page) {
    const status = await page.locator("[data-molsysviewer-export-image-status]")
        .textContent({ timeout: 1_000 }).catch(() => null);
    if (status === null) return "unavailable";
    if (status === "Rendering PNG…") return "rendering";
    if (status === "PNG download started.") return "link-clicked";
    return status ? "other-message" : "empty";
}

/** Attach before navigation so a reconnect and its replacement socket are both visible. */
export function observeRemoteExports(page: Page, placement: Placement) {
    let active: { format: Format; mark: (stage: string) => void } | undefined;
    function frame(payload: string | Buffer, sent: boolean) {
        if (!active) return;
        const signal = exportSignal(payload, sent, active.format);
        if (signal) active.mark(signal);
    }
    page.on("websocket", socket => {
        socket.on("framesent", event => frame(event.payload, true));
        socket.on("framereceived", event => frame(event.payload, false));
        socket.on("close", () => active?.mark("socketClosed"));
        socket.on("socketerror", () => active?.mark("socketError"));
    });
    page.on("crash", () => active?.mark("crash"));
    page.on("pageerror", () => active?.mark("pageError"));
    page.on("console", message => {
        if (message.type() === "error") active?.mark("consoleError");
    });
    page.on("response", response => {
        if (active && /^https?:\/\/[^/]+\/session\/download\//.test(response.url())) {
            active.mark(`http${response.status()}`);
        }
    });

    return async function download(format: Format): Promise<Buffer> {
        assert.ok(!active, "remote exports must run sequentially");
        const localPng = placement === "client" && format === "png";
        const timeout = localPng ? 60_000 : 30_000;
        const kind = format === "png" ? "image" : "html";
        const start = performance.now();
        const ms: Record<string, number> = {};
        const mark = (stage: string) => { ms[stage] ??= Math.round(performance.now() - start); };
        active = { format, mark };
        const receipt = { placement, format, timeout, ms };
        try {
            const [artifact] = await Promise.all([
                page.waitForEvent("download", { timeout }).then(value => {
                    mark("download");
                    // The suite watchdog may terminate a stalled stream before its final receipt.
                    console.log(`[E2E download] ${placement} ${format} started at +${ms.download} ms`);
                    return value;
                }),
                page.locator(`[data-molsysviewer-export-${kind}="true"]`)
                    .click(placement === "server" ? { timeout: 5_000 } : {}).then(() => mark("clickReturned")),
            ]);
            assert.equal(artifact.suggestedFilename(), `molsysviewer.${format}`);
            // A shared browser's filesystem is private. Consume its entire stream.
            const stream = await artifact.createReadStream();
            assert.ok(stream, "remote export must expose a download stream");
            const bytes = await buffer(stream);
            assert.ok(bytes.length > 0, "empty remote export");
            mark("complete");
            console.log("[E2E export]", JSON.stringify({ ...receipt, bytes: bytes.length }));
            return bytes;
        } catch (error) {
            mark("failed");
            const studio = localPng ? await localPngStatus(page) : undefined;
            console.error("[E2E export]", JSON.stringify({ ...receipt, studio }));
            throw error;
        } finally {
            active = undefined;
        }
    };
}
