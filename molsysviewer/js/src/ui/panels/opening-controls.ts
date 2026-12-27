import type { OpeningProgress } from "../../messages/viewer-messages";
import type { PanelContext } from "./types";
import { makeButton } from "./ui-helpers";

const labels: Record<OpeningProgress["stage"], string> = {
    queued: "Waiting for a reader…",
    reading_manifest: "Reading session and scene…",
    extracting_system: "Extracting molecular data…",
    reading_system: "Reading molecular data…",
    checking_session: "Checking the session and Movie…",
    reading_sources: "Preparing molecular sources…",
    checking_identity: "Checking coordinates and atom identities…",
    checking_scene: "Checking and applying the scene…",
};

/** Only the live Python owner can offer cancellation or confirm its result. */
export class OpeningControls {
    readonly button: HTMLButtonElement;
    private id?: string;
    private cancelling = false;

    constructor(private ctx: PanelContext, private status: HTMLElement) {
        this.button = makeButton("Cancel opening", () => this.cancel());
        this.button.type = "button";
        this.button.setAttribute("data-molsysviewer-cancel-opening", "true");
        this.finish();
    }

    update(message: OpeningProgress): void {
        if (this.cancelling) return;
        this.id = message.request_id;
        this.status.textContent = labels[message.stage] ?? "Opening…";
        this.button.hidden = message.stage === "checking_scene";
        this.button.disabled = this.button.hidden;
    }

    finish(): void {
        this.id = undefined;
        this.cancelling = false;
        this.button.hidden = true;
        this.button.disabled = true;
    }

    private cancel(): void {
        if (!this.id || this.button.disabled) return;
        this.cancelling = true;
        this.button.disabled = true;
        this.status.textContent = "Waiting for Python to confirm cancellation…";
        try {
            this.ctx.onAction("cancel_opening", { request_id: this.id });
        } catch (error) {
            this.cancelling = false;
            this.button.disabled = false;
            this.status.textContent = String(error);
        }
    }
}
