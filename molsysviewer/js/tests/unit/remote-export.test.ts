import assert from "node:assert/strict";
import test from "node:test";
import { exportSignal } from "../e2e/remote-export";

function control(action: string, payload: Record<string, unknown>) {
    return JSON.stringify({ kind: "control", envelope: { action, payload, sessionId: "private" } });
}

test("remote export diagnostics distinguish placement commands and published formats", () => {
    for (const [format, action] of [["png", "download_image"], ["html", "export_html"]] as const) {
        const other = format === "png" ? "html" : "png";
        const command = control("interaction_context_action", { action });
        const ready = control("remote_download_ready", { filename: `molsysviewer.${format}`, url: "/private" });
        assert.equal(exportSignal(command, true, format), "sent");
        assert.equal(exportSignal(command, true, other), undefined);
        assert.equal(exportSignal(command, false, format), undefined);
        assert.equal(exportSignal(ready, false, format), "ready");
        assert.equal(exportSignal(ready, false, other), undefined);
        assert.equal(exportSignal(ready, true, format), undefined);
    }
});

test("remote export diagnostics keep only the refusal signal and ignore unrelated frames", () => {
    const rejected = control("remote_download_failed", { message: "private", request_id: "private" });
    assert.equal(exportSignal(rejected, false, "png"), "rejected");
    for (const payload of [Buffer.from(rejected), "{", "null", "[]", " ".repeat(16_384) + rejected,
        control("interaction_context_action", { action: "reset_view" }),
        JSON.stringify({ kind: "data", envelope: { action: "remote_download_failed" } })]) {
        assert.equal(exportSignal(payload, false, "png"), undefined);
    }
});
