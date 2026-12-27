import type { ComparisonTab } from "../../messages/viewer-messages";
import type { StudioActionResult } from "./saved-list-tools";
import type { PanelContext } from "./types";
import { makeButton, makeStyledSelect, studioRequestId } from "./ui-helpers";

/** Short-lived choices belong to this Studio output. Python owns the frozen reference. */
export class ComparisonTabs {
    private pending?: { action: "list_comparison_tabs" | "compare_tab"; id: string };
    private tabs?: ComparisonTab[];
    private selected?: ComparisonTab;
    private index = 0;
    private error = "";

    constructor(private readonly ctx: PanelContext, private readonly repaint: () => void) {}

    private choose(tab?: ComparisonTab): void {
        this.selected = tab;
        this.index = tab?.structure_index ?? 0;
    }

    private request(action: "list_comparison_tabs" | "compare_tab"): void {
        if (this.pending) return;
        const request_id = studioRequestId(action);
        this.pending = { action, id: request_id };
        this.error = "";
        this.repaint();
        this.ctx.onAction(action, { request_id, ...(action === "compare_tab"
            ? { token: this.selected?.token, structure_index: this.index } : {}) });
    }

    update(result: StudioActionResult): boolean {
        if (result.domain !== "viewport" || result.request_id !== this.pending?.id
            || result.action !== this.pending?.action) return false;
        this.pending = undefined;
        this.tabs = result.ok && result.action === "list_comparison_tabs" ? result.comparison_tabs : undefined;
        this.choose(this.tabs?.[0]);
        this.error = result.ok ? "" : result.error_message || "Could not compare the selected tab.";
        this.repaint();
        return true;
    }

    render(panel: HTMLElement): void {
        if (this.pending) {
            const status = document.createElement("div");
            status.setAttribute("role", "status");
            status.textContent = this.pending.action === "compare_tab" ? "Copying structure…" : "Finding molecular tabs…";
            panel.append(status);
            return;
        }
        if (!this.tabs && !this.error) {
            panel.append(makeButton("Compare with…", () => this.request("list_comparison_tabs")));
            return;
        }
        const selected = this.selected;
        if (selected && this.tabs) {
            const select = makeStyledSelect(this.tabs.map(tab => ({ label: tab.label, value: tab.token })),
                selected.token, value => {
                    this.choose(this.tabs?.find(tab => tab.token === value));
                    this.repaint();
                });
            select.setAttribute("aria-label", "Reference tab");
            select.style.maxWidth = "100%";
            const field = document.createElement("label");
            field.textContent = `Structure (0–${selected.n_structures - 1}) `;
            const input = document.createElement("input");
            input.type = "number";
            input.setAttribute("aria-label", "Reference structure");
            input.min = "0";
            input.max = String(selected.n_structures - 1);
            input.step = "1";
            input.required = true;
            input.value = String(this.index);
            input.style.width = "6em";
            field.append(input);
            const policy = document.createElement("div");
            policy.textContent = `Copy one structure (${selected.n_atoms} atoms). The copy stays independent of its tab.`;
            const apply = makeButton("Use frozen copy", () => {
                if (input.reportValidity()) this.request("compare_tab");
            });
            input.oninput = () => { this.index = input.valueAsNumber; };
            panel.append(select, field, policy, apply);
        } else {
            const message = document.createElement("div");
            message.setAttribute("role", this.error ? "alert" : "status");
            message.textContent = this.error || "Load a molecular system in another tab, then refresh.";
            panel.append(message);
        }
        const actions = document.createElement("div");
        Object.assign(actions.style, { display: "flex", gap: "6px" });
        actions.append(makeButton("Refresh tabs", () => this.request("list_comparison_tabs")), makeButton("Cancel", () => {
            this.tabs = undefined;
            this.choose();
            this.error = "";
            this.repaint();
        }));
        panel.append(actions);
    }
}
