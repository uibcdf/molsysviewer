import type { SetTrajectoryComparisonMessage } from "../../messages/viewer-messages";
import type { StudioActionResult } from "./saved-list-tools";
import type { PanelContext } from "./types";
import { makeButton, makeStyledSelect, studioRequestId } from "./ui-helpers";

type Reference = NonNullable<NonNullable<SetTrajectoryComparisonMessage["comparison"]>["reference"]>;
type Draft = { revision: number; representation: string; text: string };

/** Parse two columns only. Python checks both axes and the one-to-one contract. */
function parsePairs(text: string): Reference["atom_pairs"] {
    const pairs: Reference["atom_pairs"] = [];
    for (const [i, row] of text.split(/\r?\n/).entries()) {
        if (!row.trim()) continue;
        const match = /^\s*(\d+)(?:\s*,\s*|\s+)(\d+)\s*$/.exec(row);
        if (!match || !Number.isSafeInteger(Number(match[1])) || !Number.isSafeInteger(Number(match[2]))) {
            throw new Error(`Line ${i + 1} needs two nonnegative integer indices, left then right.`);
        }
        pairs.push([Number(match[1]), Number(match[2])]);
    }
    return pairs;
}

/** Compute gaps only when requested. A sparse map can cover a very large system. */
function gaps(pairs: Reference["atom_pairs"], axis: 0 | 1, size: number): string {
    const matched = pairs.map(pair => pair[axis]).sort((a, b) => a - b);
    matched.push(size);
    let first = 0;
    const ranges: string[] = [];
    for (const index of matched) {
        if (index > first) ranges.push(index === first + 1 ? String(first) : `${first}–${index - 1}`);
        first = index + 1;
    }
    return ranges.join(", ") || "none";
}

export class ComparisonReferenceEditor {
    private draft?: Draft;
    private pending?: string;
    private error = "";

    constructor(private readonly ctx: PanelContext, private readonly repaint: () => void) {}

    changeRevision(revision: number, active: boolean): void {
        if (!active) {
            this.pending = this.draft = undefined;
            this.error = "";
            return;
        }
        if (this.draft && this.draft.revision !== revision) {
            this.draft = undefined;
            this.error = this.pending ? "" : "The comparison changed. Review the current reference before editing.";
        }
    }

    update(result: StudioActionResult): boolean {
        if (!this.pending || result.domain !== "viewport" || result.action !== "update_structure_comparison"
            || result.request_id !== this.pending) return false;
        this.pending = undefined;
        if (result.ok) this.draft = undefined;
        this.error = result.ok ? "" : result.error_message || "Could not update the reference.";
        this.repaint();
        return true;
    }

    private apply(draft: Draft): void {
        if (this.pending || draft !== this.draft) return;
        let pairs: Reference["atom_pairs"];
        try { pairs = parsePairs(draft.text); }
        catch (error) {
            this.error = (error as Error).message;
            this.repaint();
            return;
        }
        this.error = "";
        this.pending = studioRequestId("update_structure_comparison");
        this.repaint();
        this.ctx.onAction("update_structure_comparison", {
            request_id: this.pending, comparison_revision: draft.revision,
            representation: draft.representation, reference_atom_pairs: pairs,
        });
    }

    render(panel: HTMLElement, reference: Reference, revision: number, readOnly = false): void {
        const pairs = reference.atom_pairs;
        const left = reference.primary_identity.n_atoms, right = reference.payload.atoms.atom_id.length;
        const coverage = document.createElement("details");
        const summary = document.createElement("summary");
        summary.textContent = `${pairs.length} pairs · ${left - pairs.length} unmatched left · ${right - pairs.length} unmatched right`;
        summary.style.cursor = "pointer";
        coverage.append(summary);
        coverage.ontoggle = () => {
            if (!coverage.open || coverage.childElementCount > 1) return;
            for (const [side, indices] of [["Left", gaps(pairs, 0, left)], ["Right", gaps(pairs, 1, right)]]) {
                const info = document.createElement("div");
                info.textContent = `${side} unmatched indices · ${indices}`;
                Object.assign(info.style, { maxHeight: "6em", overflow: "auto", userSelect: "text" });
                coverage.append(info);
            }
        };
        panel.append(coverage);
        if (readOnly) return;
        if (this.error) {
            const alert = document.createElement("div");
            alert.setAttribute("role", "alert");
            alert.textContent = this.error;
            panel.append(alert);
        }
        if (this.pending) {
            const status = document.createElement("div");
            status.setAttribute("role", "status");
            status.textContent = "Updating reference…";
            panel.append(status);
            return;
        }
        const draft = this.draft;
        if (!draft) {
            panel.append(makeButton("Edit reference", () => {
                this.draft = { revision, representation: reference.representation,
                    text: pairs.map(pair => pair.join(" ")).join("\n") };
                this.error = "";
                this.repaint();
            }));
            return;
        }
        const style = document.createElement("label");
        style.textContent = "Right representation ";
        const select = makeStyledSelect(["ball-and-stick", "cartoon", "line", "spacefill"],
            draft.representation, value => { draft.representation = value; });
        select.setAttribute("aria-label", "Right representation");
        style.append(select);
        const prompt = document.createElement("div");
        prompt.textContent = "Use Whole for the left side. Paste one pair per line, left then right. Indices start at 0. Empty clears all pairs. Pairing does not align coordinates.";
        const input = document.createElement("textarea");
        input.setAttribute("aria-label", "Atom pairs");
        input.placeholder = "Left index   Right index";
        input.rows = 4;
        input.spellcheck = false;
        input.value = draft.text;
        input.oninput = () => { draft.text = input.value; };
        Object.assign(input.style, { resize: "vertical", fontFamily: "monospace", color: "inherit",
            background: "rgba(0,0,0,0.28)", borderRadius: "6px", padding: "5px" });
        const actions = document.createElement("div");
        Object.assign(actions.style, { display: "flex", gap: "6px" });
        actions.append(makeButton("Apply reference", () => this.apply(draft)), makeButton("Cancel edit", () => {
            this.draft = undefined;
            this.error = "";
            this.repaint();
        }));
        panel.append(style, prompt, input, actions);
    }
}
