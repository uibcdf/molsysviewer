import type { ContactPersistenceReport, InteractionSummary } from "../../managers/handlers/interaction-handlers";
import type { StudioActionResult } from "./saved-list-tools";
import type { PanelContext } from "./types";
import { makeButton, makeStyledSelect, studioRequestId } from "./ui-helpers";
import { makeTable, percentage, persistenceGroupLabel } from "./interaction-persistence-controls";

export type InterfaceChoice = { label: string; token: string; n_structures: number };
export type InterfaceFiles = { "comparison.json": string; "contacts.csv": string };
type Pair = { group_indices: number[]; fraction: number | null } | null;
type Side = Pick<ContactPersistenceReport, "groups"> & {
    method: string; n_sampled: number; n_evaluated: number; denominator: number; n_unprojectable_occurrences: number;
};
type Report = {
    primary: Side;
    reference: Side;
    pairs: { primary: Pair; reference: Pair; reference_minus_primary: number | null }[];
};

export function parseGroupPairs(value: string): number[][] {
    const left = new Set<number>(), right = new Set<number>();
    return value.split(",").map(row => {
        const match = /^\s*(\d+)\s*:\s*(\d+)\s*$/.exec(row);
        if (!match) throw new Error("Enter primary:reference group indices separated by commas.");
        const a = Number(match[1]), b = Number(match[2]);
        if (![a, b].every(Number.isSafeInteger)) throw new Error("Use integer group indices within the supported range.");
        if (left.has(a) || right.has(b)) throw new Error("Each group can appear only once on its side.");
        left.add(a); right.add(b);
        return [a, b];
    });
}

function weights(value: string): number[] | null {
    if (!value.trim()) return null;
    const values = value.split(",").map(text => text.trim() ? Number(text) : NaN);
    if (values.some(number => !Number.isFinite(number) || number < 0)) throw new Error("Use finite nonnegative weights.");
    return values;
}

function download(name: keyof InterfaceFiles, files: InterfaceFiles) {
    const type = name === "contacts.csv" ? "text/csv" : "application/json";
    const href = URL.createObjectURL(new Blob([files[name]], { type: type + ";charset=utf-8" }));
    const link = document.createElement("a");
    link.download = name;
    link.href = href;
    document.body.appendChild(link);
    try { link.click(); } finally {
        link.remove();
        setTimeout(() => URL.revokeObjectURL(href), 1000);
    }
}

function summary(report: Report, files: InterfaceFiles): HTMLElement {
    const host = document.createElement("div");
    host.setAttribute("data-molsysviewer-interface-comparison", "true");
    const { primary, reference, pairs } = report;
    const count = pairs.filter(item => !item.primary || !item.reference).length;
    host.textContent = `Snapshot · ${pairs.length} pairs · ${count} unmatched`;
    for (const side of [primary, reference]) {
        const line = document.createElement("div");
        const name = side === primary ? "Primary" : "Reference";
        line.textContent = `${name} · ${side.method} · ${side.n_evaluated}/${side.n_sampled} evaluated · weight ${side.denominator}`;
        if (side.n_unprojectable_occurrences) {
            line.append(` · ${side.n_unprojectable_occurrences} observations could not be assigned to a group pair`);
        }
        host.appendChild(line);
    }
    if (pairs.length) {
        const { scroll, body } = makeTable("Interface persistence comparison", ["Primary", "Reference", "Δ (pp)"]);
        body.style.fontVariantNumeric = "tabular-nums";
        for (const pair of pairs.slice(0, 20)) {
            const row = body.insertRow();
            for (const key of ["primary", "reference"] as const) {
                const item = pair[key];
                const cell = row.insertCell();
                cell.textContent = item ? `${item.group_indices.join(" × ")} · ${percentage(item.fraction)}` : "Unmatched";
                if (item) cell.title = item.group_indices.map(group => persistenceGroupLabel(report[key], group)).join(" × ");
            }
            const delta = pair.reference_minus_primary;
            const cell = row.insertCell();
            cell.textContent = delta === null ? "—" : (delta * 100).toFixed(2);
        }
        host.append(scroll, "Δ is reference minus primary in percentage points. Check each set’s method and filter before interpreting differences.");
        if (pairs.length > 20) host.append("First 20 pairs shown. Both downloads include all pairs.");
    }
    const actions = document.createElement("div");
    Object.assign(actions.style, { display: "flex", gap: "4px", marginTop: "6px" });
    actions.append(makeButton("Download CSV", () => download("contacts.csv", files)),
        makeButton("Download JSON", () => download("comparison.json", files)));
    host.appendChild(actions);
    return host;
}

/** Only the initiating panel owns the reviewed report and its downloads. */
export class InterfaceComparison {
    private choices?: InterfaceChoice[];
    private token = "";
    private map = "";
    private left = "";
    private right = "";
    private snapshot?: { report: Report; files: InterfaceFiles };
    private pending?: { id: string; action: "list_interface_sets" | "compare_interfaces" };
    private error = "";

    constructor(readonly item: InteractionSummary, private readonly system: number,
        private readonly context: PanelContext, private readonly repaint: () => void) {}

    current(items: InteractionSummary[], system?: number): boolean {
        return system === this.system && items.some(item => item.tag === this.item.tag && item.status !== "broken"
            && item.analysis_name === this.item.analysis_name && item.analysis_revision === this.item.analysis_revision
            && item.query_revision === this.item.query_revision);
    }

    private send(action: "list_interface_sets" | "compare_interfaces", extra?: Record<string, unknown>) {
        const { tag, analysis_name, analysis_revision, query_revision } = this.item;
        const id = studioRequestId(action);
        this.pending = { id, action };
        this.snapshot = undefined;
        this.error = "";
        this.repaint();
        this.context.onAction(action, { request_id: id, system_revision: this.system,
            tag, analysis_name, analysis_revision, query_revision, ...extra });
    }

    refresh() {
        this.choices = undefined;
        this.send("list_interface_sets");
    }

    private selectReference(token: string) {
        if (token === this.token) return;
        this.token = token;
        this.map = "";
        this.right = "";
        this.snapshot = undefined;
        this.error = "";
    }

    update(result: StudioActionResult) {
        if (!this.pending || result.domain !== "interactions" || result.action !== this.pending.action
            || result.request_id !== this.pending.id) return false;
        this.pending = undefined;
        if (!result.ok) this.error = result.error_message || "Interface comparison failed.";
        else if (result.action === "list_interface_sets") {
            this.choices = result.interface_sets;
            if (!this.choices?.some(choice => choice.token === this.token)) {
                this.selectReference(this.choices?.[0]?.token ?? "");
            }
        } else if (result.interface_files) {
            const files = result.interface_files;
            this.snapshot = { report: JSON.parse(files["comparison.json"]), files };
        }
        this.repaint();
        return true;
    }

    render(panel: HTMLElement) {
        const result = document.createElement("div");
        if (this.pending) {
            panel.textContent = this.pending.action === "list_interface_sets" ? "Finding interaction sets…" : "Comparing stored contacts…";
            panel.setAttribute("role", "status");
            return;
        }
        const invalidate = () => { this.snapshot = undefined; this.error = ""; result.replaceChildren(); };
        if (this.choices?.length) {
            const chooser = makeStyledSelect(this.choices.map(({ label, token, n_structures }) =>
                ({ label: `${label} · ${n_structures} structures`, value: token })), this.token, value => {
                this.selectReference(value);
                this.repaint();
            });
            chooser.setAttribute("aria-label", "Reference interaction set");
            chooser.style.maxWidth = "100%";
            panel.append("Compare stored interchain pairs. Each set keeps its display filter. Choose the reference set.", chooser);
            const field = (name: string, key: "map" | "left" | "right", placeholder: string) => {
                const label = document.createElement("label");
                label.textContent = name;
                const input = document.createElement("input");
                input.setAttribute("data-molsysviewer-interface-field", key);
                input.placeholder = placeholder;
                input.value = this[key];
                input.addEventListener("input", () => { invalidate(); this[key] = input.value; });
                Object.assign(input.style, { width: "100%", boxSizing: "border-box", color: "#fff", padding: "5px",
                    background: "#161923", border: "1px solid #57596b", borderRadius: "5px" });
                label.appendChild(input);
                panel.appendChild(label);
            };
            field("Group map (primary:reference)", "map", "0:0, 249:249");
            field("Primary weights", "left", "Uniform if blank");
            field("Reference weights", "right", "Uniform if blank");
            panel.append("Enter one weight per loaded structure, separated by commas. The persistence map minimum does not apply.");
            panel.appendChild(makeButton("Compare stored interfaces", () => {
                try {
                    this.send("compare_interfaces", { token: this.token, group_pairs: parseGroupPairs(this.map),
                        weights: weights(this.left), reference_weights: weights(this.right) });
                } catch (error) {
                    this.pending = undefined;
                    this.error = (error as Error).message;
                    this.repaint();
                }
            }));
        }
        if (this.error) { result.setAttribute("role", "alert"); result.textContent = this.error; }
        if (this.snapshot) result.appendChild(summary(this.snapshot.report, this.snapshot.files));
        panel.append(result, makeButton("Refresh sets", () => this.refresh()));
    }
}
