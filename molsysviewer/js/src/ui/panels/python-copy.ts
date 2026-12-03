import type { StudioActionResult } from "./saved-list-tools";
import type { PanelAction, PanelContext } from "./types";
import { makeButton, studioRequestId } from "./ui-helpers";

export function makePythonCopy(readCode: () => string | Promise<string>, codeLabel: string): HTMLElement {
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
    controls.append(copy, status);
    return controls;
}

/** The active editor owns its control and accepts only its own Python reply. */
export class StudioPythonCopy {
    private current?: { tag: string; controls: HTMLElement };
    private pending?: { id: string; resolve: (code: string) => void; reject: (error: Error) => void };

    constructor(private readonly ctx: PanelContext, private readonly action: PanelAction,
        private readonly domain: string, private readonly codeLabel: string) {}

    controls(tag: string): HTMLElement {
        if (this.current?.tag === tag) return this.current.controls;
        this.reset();
        const controls = makePythonCopy(() => this.request(tag), this.codeLabel);
        this.current = { tag, controls };
        return controls;
    }

    update(result: StudioActionResult): boolean {
        const pending = this.pending;
        if (result.action !== this.action || result.domain !== this.domain || pending?.id !== result.request_id) return false;
        this.pending = undefined;
        if (result.ok && typeof result.python_code === "string") pending.resolve(result.python_code);
        else pending.reject(new Error(result.error_message || "Could not prepare Python code."));
        return true;
    }

    reset(): void {
        this.current = undefined;
        this.pending?.reject(new Error("The editor closed."));
        this.pending = undefined;
    }

    private request(tag: string): Promise<string> {
        this.pending?.reject(new Error("A newer copy request replaced this one."));
        return new Promise((resolve, reject) => {
            const id = studioRequestId(this.action);
            this.pending = { id, resolve, reject };
            this.ctx.onAction(this.action, { tag, request_id: id });
        });
    }
}
