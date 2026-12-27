import type { StudioActionResult } from "./saved-list-tools";
import type { PanelAction, PanelContext } from "./types";
import { makeButton, studioRequestId } from "./ui-helpers";

export function makePythonCopy(readCode: () => string | Promise<string>, codeLabel: string, buttonLabel?: string): HTMLElement {
    const controls = document.createElement("div");
    Object.assign(controls.style, { display: "flex", flexDirection: "column", gap: "6px" });
    const status = document.createElement("div");
    status.style.fontSize = "10px";
    status.setAttribute("role", "status");
    const code = document.createElement("textarea");
    code.readOnly = true;
    code.rows = 3;
    code.setAttribute("aria-label", codeLabel);
    let latestClick = 0;
    const copy = makeButton("Copy Python", async () => {
        const click = ++latestClick;
        code.remove();
        status.textContent = "";
        let python: string;
        try {
            const result = readCode();
            if (typeof result !== "string") status.textContent = "Preparing Python code…";
            python = typeof result === "string" ? result : await result;
        } catch (error) {
            if (click === latestClick) status.textContent = error instanceof Error ? error.message : String(error);
            return;
        }
        if (click !== latestClick || !controls.isConnected) return;

        const clipboard = controls.ownerDocument.defaultView?.navigator.clipboard;
        if (clipboard) {
            try {
                await clipboard.writeText(python);
                if (click === latestClick) status.textContent = "Python copied.";
                return;
            } catch {
                // Some notebook hosts or browsers require a fresh gesture.
            }
        }
        if (click !== latestClick || !controls.isConnected) return;
        status.textContent = "Select and copy the Python code.";
        code.value = python;
        controls.appendChild(code);
        code.focus();
        code.select();
    });
    if (buttonLabel) copy.setAttribute("aria-label", buttonLabel);
    controls.append(copy, status);
    return controls;
}

/** Share one pending clipboard request across the editor or its visible rows. */
export class StudioPythonCopy {
    private readonly rows = new Map<string, HTMLElement>();
    private pending?: { id: string; tag: string; resolve: (code: string) => void; reject: (error: Error) => void };

    constructor(private readonly ctx: PanelContext, private readonly action: PanelAction,
        private readonly domain: string, private readonly codeLabel: string,
        private readonly details?: (tag: string) => Record<string, unknown>) {}

    controls(tag: string): HTMLElement {
        if (!this.rows.has(tag)) this.reset();
        return this.rowControls(tag);
    }

    rowControls(tag: string, buttonLabel?: string): HTMLElement {
        let controls = this.rows.get(tag);
        if (!controls) {
            const label = buttonLabel ? `${this.codeLabel} ${tag}` : this.codeLabel;
            controls = makePythonCopy(() => this.request(tag), label, buttonLabel);
            this.rows.set(tag, controls);
        }
        return controls;
    }

    retainRows(tags: string[]): void {
        const live = new Set(tags);
        for (const tag of this.rows.keys()) {
            if (!live.has(tag)) this.rows.delete(tag);
        }
        if (this.pending && !live.has(this.pending.tag)) {
            this.pending.reject(new Error("The editor closed."));
            this.pending = undefined;
        }
    }

    update(result: StudioActionResult): boolean {
        const pending = this.pending;
        if (!pending || result.action !== this.action || result.domain !== this.domain || pending.id !== result.request_id) return false;
        this.pending = undefined;
        if (result.ok && typeof result.python_code === "string") pending.resolve(result.python_code);
        else pending.reject(new Error(result.error_message || "Could not prepare Python code."));
        return true;
    }

    reset(): void {
        this.retainRows([]);
    }

    private request(tag: string): Promise<string> {
        this.pending?.reject(new Error("A newer copy request replaced this one."));
        return new Promise((resolve, reject) => {
            const id = studioRequestId(this.action);
            this.pending = { id, tag, resolve, reject };
            try {
                this.ctx.onAction(this.action, { ...this.details?.(tag), tag, request_id: id });
            } catch (error) {
                if (this.pending?.id === id) this.pending = undefined;
                reject(error);
            }
        });
    }
}
