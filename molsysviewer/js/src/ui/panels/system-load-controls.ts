import type { OpeningProgress } from "../../messages/viewer-messages";
import { OpeningControls } from "./opening-controls";
import type { PanelContext } from "./types";
import type { SystemFileBrowseResult } from "../../messages/viewer-messages";
import { LoadFilePicker } from "./load-file-picker";
import type { StudioActionResult } from "./saved-list-tools";
import { makeButton, makeSettingsCard, makeStyledSelect, studioRequestId, workflowHelp } from "./ui-helpers";

export interface SystemLoadRow {
    source: string;
    demo?: string;
    label: string;
    selection: string;
    structures: string;
}
export type SystemInputMode = "independent" | "complementary";
export type SystemLoadMode = "add" | "replace" | "append_structures";

/** A panel-local list of successfully submitted Python paths and PDB IDs. */
export function recentLoadSources(previous: string[], submitted: string[]): string[] {
    const recent = new Set<string>();
    for (const value of [...submitted, ...previous]) {
        const source = value.trim();
        if (!source || source.length > 2048 || /[\r\n]/.test(source) || /^[a-z][\w+.-]*:\/\//i.test(source)) continue;
        recent.add(source);
        if (recent.size === 5) break;
    }
    return [...recent];
}

/** Parse a user-declared ordered structure selection without rounding indices. */
export function systemStructureIndices(text: string): "all" | number[] {
    text = text.trim();
    if (text === "all") return text;
    if (text.startsWith("[") !== text.endsWith("]")) throw new Error("Structure-list brackets must be paired.");
    const parts = text.replace(/^\[/, "").replace(/\]$/, "").split(",").map(part => part.trim());
    if (!parts.length || parts.some(part => !/^\d+$/.test(part))) {
        throw new Error("Structures must be 'all' or a comma-separated list of nonnegative integers.");
    }
    const indices = parts.map(Number);
    if (indices.some(index => !Number.isSafeInteger(index)) || new Set(indices).size !== indices.length) {
        throw new Error("Structure indices must be unique integers that can be represented exactly.");
    }
    return indices;
}

function atomSelection(text: string): string | number[] {
    text = text.trim() || "all";
    if (!text.startsWith("[")) return text;
    const values = JSON.parse(text);
    if (!Array.isArray(values) || !values.length || values.some(value => !Number.isSafeInteger(value) || value < 0)) {
        throw new Error("Atom indices must be a nonempty list of nonnegative integers.");
    }
    return values;
}

/** Translate Studio input intention to the existing, explicit public load contract. */
export function systemLoadArguments(rows: SystemLoadRow[], input: SystemInputMode, mode: SystemLoadMode, pair: boolean): Record<string, unknown> {
    if (!rows.length || rows.some(row => !row.demo && !row.source.trim())) throw new Error("Enter a path or PDB ID, or choose a demo for every source.");
    if (input !== "independent" && input !== "complementary") throw new Error("Unknown source interpretation.");
    if (!["add", "replace", "append_structures"].includes(mode)) throw new Error("Unknown load operation.");
    const multiple = input === "independent" && rows.length > 1;
    if (!multiple && rows.length > 1 && rows.some(row => row.demo)) {
        throw new Error("Demos are complete systems. Choose independent systems for multiple sources.");
    }
    if (multiple && mode === "append_structures") throw new Error("Append structures accepts one system, including its complementary files.");
    const sources = rows.map(row => row.demo ? { demo: row.demo } : row.source.trim());
    const labels = rows.map(row => row.label.trim() || row.demo || null);
    const selectedRows = multiple ? rows : rows.slice(0, 1);
    const selections = selectedRows.map(row => atomSelection(row.selection));
    const structures = selectedRows.map(row => systemStructureIndices(row.structures));
    return {
        molecular_system: sources.length === 1 ? sources[0] : sources,
        multiple, mode,
        ...(multiple ? { labels } : { label: labels[0] }),
        selection: multiple ? selections : selections[0],
        structure_indices: multiple ? structures : structures[0],
        structure_pairing: pair ? "by_index" : null,
    };
}

/** Persistent loading draft with a scrollable editor and fixed action/result. */
export class SystemLoadControls {
    readonly root = document.createElement("div");
    private readonly form = document.createElement("form");
    private readonly fields = document.createElement("fieldset");
    private readonly rowsHost = document.createElement("div");
    private readonly status = document.createElement("div");
    private readonly availability = document.createElement("div");
    private readonly input: HTMLSelectElement;
    private readonly operation: HTMLSelectElement;
    private readonly pair = document.createElement("input");
    private readonly pairing = document.createElement("div");
    private readonly submitButton: HTMLButtonElement;
    private readonly clearButton: HTMLButtonElement;
    private readonly confirmation = document.createElement("dialog");
    private readonly picker: LoadFilePicker;
    private readonly advanced = new WeakMap<SystemLoadRow, boolean>();
    private readonly summaries = new Map<SystemLoadRow, HTMLElement>();
    private readonly sourceInputs = new Map<SystemLoadRow, HTMLInputElement>();
    private readonly sourceChoices = new Map<SystemLoadRow, HTMLSelectElement>();
    private readonly clearRecent: HTMLButtonElement;
    private demos: string[] = [];
    private recent: string[] = [];
    private rows: SystemLoadRow[] = [];
    private pickTarget?: SystemLoadRow;
    private readonly opening: OpeningControls;
    private pending: { id: string; sources: string[] } | null = null;
    private pendingClear: string | null = null;
    private systemRevision?: number;
    private serial = 0;
    private hasSystem = false;
    private pairingApplicable = false;

    constructor(private readonly ctx: PanelContext) {
        this.opening = new OpeningControls(ctx, this.status);
        this.root.setAttribute("data-molsysviewer-system-load", "true");
        Object.assign(this.root.style, { display: "flex", flexDirection: "column", flex: "1 1 0", minHeight: "0", overflow: "hidden", fontSize: "12px" });
        Object.assign(this.form.style, { display: "flex", flexDirection: "column", flex: "1 1 0", minHeight: "0", gap: "6px" });
        this.form.addEventListener("submit", event => { event.preventDefault(); this.submit(); });
        Object.assign(this.fields.style, { margin: "0", padding: "0 4px 0 0", border: "0", display: "flex", flexDirection: "column", gap: "6px", minWidth: "0", minHeight: "0", flex: "1 1 0", overflowY: "auto" });
        this.rowsHost.style.flexShrink = "0";
        this.fields.appendChild(this.rowsHost);
        const add = makeButton("Add source", () => this.addRow());
        add.setAttribute("data-molsysviewer-load-add-source", "true");
        add.style.flex = "0 0 auto";
        this.fields.appendChild(add);
        this.clearRecent = makeButton("Clear recent sources", () => {
            this.recent = [];
            this.refreshChoices();
            this.status.textContent = "Recent sources cleared from this panel.";
            this.refreshState();
            add.focus();
        });
        this.clearRecent.style.flexShrink = "0";
        this.fields.appendChild(this.clearRecent);
        this.input = makeStyledSelect([
            { value: "independent", label: "Independent systems: one per source" },
            { value: "complementary", label: "Complementary files: one system" },
        ], "independent", () => this.renderRows());
        this.input.setAttribute("data-molsysviewer-load-input-mode", "true");
        this.input.setAttribute("aria-label", "Source interpretation");
        this.input.style.flexShrink = "0";
        this.fields.appendChild(this.input);
        this.pair.type = "checkbox";
        this.pair.setAttribute("data-molsysviewer-load-pairing", "true");
        const pairingLabel = document.createElement("label");
        pairingLabel.append(this.pair, document.createTextNode(" Pair structures in their listed order"));
        this.pairing.appendChild(pairingLabel);
        const rule = document.createElement("div");
        rule.textContent = "Combining trajectories requires matching counts and times. Coordinates are not aligned; Whole keeps its current box.";
        Object.assign(rule.style, { fontSize: "11px", color: "rgba(244,244,245,0.7)" });
        this.pairing.appendChild(rule);
        this.pairing.style.flexShrink = "0";
        this.fields.appendChild(this.pairing);
        const tips = workflowHelp("loading", [
            "Choosing a demo or recent source only edits this row. Check the options and load operation before submitting.",
            "This panel remembers up to five successful paths or PDB IDs in memory. Clear recent sources forgets them without changing the draft.",
            "Files must be accessible to the running Python session. Browse selects files there; it does not upload files from your browser computer. You can also type a path or PDB ID.",
            "Several PDBs: add one source per system and choose Independent systems. Each source keeps its own region. No alignment is performed.",
            "Topology and trajectory: add both paths and choose Complementary files: one system. Options in the first source apply to the combined system.",
            "Options default to all atoms and structure 0 (the first frame). Enter all for a complete trajectory, or an ordered zero-based list such as 0, 8, 3.",
            "Appending structures requires an existing system with compatible atom identity and order. Selecting files only fills this draft; the primary button applies the chosen operation.",
        ]);
        tips.style.flexShrink = "0";
        this.fields.appendChild(tips);
        this.form.appendChild(this.fields);
        const footer = document.createElement("div");
        footer.setAttribute("data-molsysviewer-load-footer", "true");
        Object.assign(footer.style, { flexShrink: "0", display: "flex", flexDirection: "column", gap: "5px", borderTop: "1px solid rgba(255,255,255,0.1)", paddingTop: "6px" });
        this.operation = makeStyledSelect([
            { value: "add", label: "Add to Whole" }, { value: "replace", label: "Replace Whole" },
            { value: "append_structures", label: "Append structures" },
        ], "add", () => this.refreshState());
        this.operation.setAttribute("data-molsysviewer-load-operation", "true");
        this.operation.setAttribute("aria-label", "Load operation");
        footer.appendChild(this.operation);
        this.availability.setAttribute("data-molsysviewer-load-availability", "true");
        this.availability.style.fontSize = "11px";
        footer.appendChild(this.availability);
        this.submitButton = makeButton("Load system", () => this.submit());
        this.submitButton.type = "submit";
        this.submitButton.style.flex = "0 0 auto";
        this.submitButton.setAttribute("data-molsysviewer-load-submit", "true");
        const actions = document.createElement("div");
        Object.assign(actions.style, { display: "flex", gap: "6px", flexWrap: "wrap" });
        this.submitButton.style.flex = "1 1 auto";
        this.clearButton = makeButton("Clear View…", () => {
            if (this.hasSystem && this.systemRevision !== undefined && !this.isPending()) {
                this.confirmation.showModal();
            }
        });
        this.clearButton.style.flex = "0 0 auto";
        this.clearButton.setAttribute("data-molsysviewer-clear-view", "true");
        actions.append(this.submitButton, this.opening.button, this.clearButton);
        footer.appendChild(actions);
        this.status.setAttribute("data-molsysviewer-load-status", "true");
        this.status.setAttribute("role", "status");
        Object.assign(this.status.style, { maxHeight: "48px", overflowY: "auto", overflowWrap: "anywhere", fontSize: "11px" });
        footer.appendChild(this.status);
        this.form.appendChild(footer);
        this.picker = new LoadFilePicker(ctx, paths => {
            const index = this.pickTarget ? this.rows.indexOf(this.pickTarget) : -1;
            if (index < 0) return;
            this.rows[index].source = paths[0];
            this.rows.splice(index + 1, 0, ...paths.slice(1).map(source => ({ source, label: "", selection: "all", structures: "0" })));
            this.renderRows();
            this.sourceInput(index)?.focus();
        }, () => {
            this.form.style.display = "flex";
            const index = this.pickTarget ? this.rows.indexOf(this.pickTarget) : -1;
            this.sourceInput(index)?.focus();
        });
        this.confirmation.setAttribute("data-molsysviewer-clear-view-confirmation", "true");
        this.confirmation.setAttribute("aria-label", "Clear View");
        Object.assign(this.confirmation.style, {
            maxWidth: "min(320px, calc(100% - 54px))", margin: "auto", padding: "14px",
            background: "#232329", color: "#f4f4f5", border: "1px solid #55555d", borderRadius: "8px",
        });
        const warning = document.createElement("p");
        warning.id = studioRequestId("clear-view-warning");
        warning.textContent = "Clear the loaded system, scene and Undo/Redo history? This cannot be undone.";
        warning.style.margin = "0 0 12px";
        this.confirmation.setAttribute("aria-describedby", warning.id);
        const choices = document.createElement("div");
        Object.assign(choices.style, { display: "flex", gap: "6px" });
        const cancel = makeButton("Cancel", () => this.confirmation.close());
        cancel.autofocus = true;
        const confirm = makeButton("Clear View", () => this.clear());
        confirm.setAttribute("data-molsysviewer-clear-view-accept", "true");
        choices.append(cancel, confirm);
        this.confirmation.append(warning, choices);
        this.root.append(this.form, this.picker.root, this.confirmation);
        this.addRow();
    }

    open(): void {}
    setDemos(keys: string[]): void {
        if (keys.length === this.demos.length && keys.every((key, index) => key === this.demos[index])) return;
        this.demos = [...keys];
        this.refreshChoices();
    }
    isPending(): boolean { return this.pending !== null || this.pendingClear !== null; }
    updateFiles(result: SystemFileBrowseResult): void { this.picker.update(result); }

    setSystemRevision(revision: number | undefined): void {
        if (revision === this.systemRevision) return;
        if (this.confirmation.open) this.confirmation.close();
        this.systemRevision = revision;
        this.refreshState();
    }

    setSystemAvailable(available: boolean): void {
        if (!available && this.pending) return; // Rebuilding a submitted load is not a new empty-session choice.
        this.hasSystem = available;
        if (!available && this.confirmation.open) this.confirmation.close();
        if (!available && this.operation.value === "append_structures") this.operation.value = "add";
        this.refreshState();
    }

    updateOpeningProgress(message: OpeningProgress): void {
        if (this.pending?.id === message.request_id) this.opening.update(message);
    }

    updateResult(requestId: string, ok: boolean, atoms?: number, structures?: number, sources?: number, error?: string): boolean {
        if (!this.pending || requestId !== this.pending.id) return false;
        this.opening.finish();
        if (ok && (atoms ?? 0) > 0) {
            this.hasSystem = true;
            this.recent = recentLoadSources(this.recent, this.pending.sources);
            this.refreshChoices();
        }
        this.pending = null;
        this.fields.disabled = false;
        this.root.setAttribute("aria-busy", "false");
        this.status.textContent = ok ? `Loaded: ${atoms} atoms, ${structures} structures, ${sources} source(s).` : (error || "Loading failed.");
        this.refreshState();
        return true;
    }

    updateStudioAction(result: StudioActionResult): void {
        if (result.action !== "clear_view" || result.request_id !== this.pendingClear) return;
        this.pendingClear = null;
        this.fields.disabled = false;
        this.root.setAttribute("aria-busy", "false");
        this.status.textContent = result.ok ? "View cleared." : (result.error_message || "Could not clear the view.");
        if (result.ok) {
            this.hasSystem = false;
            this.operation.value = "add";
            this.input.value = "independent";
            this.pair.checked = false;
            this.recent = [];
            this.rows = [];
            this.addRow();
        } else {
            this.refreshState();
            this.clearButton.focus();
        }
    }

    private addRow(): void {
        this.rows.push({ source: "", label: "", selection: "all", structures: "0" });
        this.renderRows();
        this.sourceInput(this.rows.length - 1)?.focus();
    }

    private sourceInput(index: number): HTMLInputElement | null {
        return index < 0 ? null : this.sourceInputs.get(this.rows[index]) ?? null;
    }

    private refreshChoices(): void {
        this.clearRecent.style.display = this.recent.length ? "" : "none";
        for (const [row, select] of this.sourceChoices) {
            const option = (label: string, value: string) => {
                const item = document.createElement("option");
                item.textContent = label;
                item.value = value;
                select.appendChild(item);
            };
            select.replaceChildren();
            option(row.demo ? "File path or PDB ID" : "Demos and recent sources…", "");
            for (const key of this.demos) option(`Demo · ${key}`, `demo:${key}`);
            this.recent.forEach((source, index) => option(`Recent · ${source}`, `recent:${index}`));
            select.value = row.demo ? `demo:${row.demo}` : "";
            select.style.display = this.demos.length || this.recent.length ? "" : "none";
        }
    }

    private renderRows(): void {
        this.rowsHost.replaceChildren();
        this.summaries.clear();
        this.sourceInputs.clear();
        this.sourceChoices.clear();
        this.rows.forEach((row, index) => {
            const card = makeSettingsCard(`Source ${index + 1}`);
            card.setAttribute("data-molsysviewer-load-source", String(index));
            const field = (parent: HTMLElement, key: Exclude<keyof SystemLoadRow, "demo">, label: string) => {
                const wrap = document.createElement("label");
                wrap.textContent = label;
                Object.assign(wrap.style, { display: "flex", flexDirection: "column", gap: "3px", minWidth: "0", flex: "1 1 auto" });
                const control = document.createElement("input"); control.type = "text"; control.value = row[key];
                control.setAttribute("data-molsysviewer-load-field", key);
                if (key === "source") {
                    this.sourceInputs.set(row, control);
                    control.addEventListener("keydown", event => {
                        if (event.key !== "Enter" || event.isComposing ||
                            event.shiftKey || event.ctrlKey || event.altKey || event.metaKey) return;
                        event.preventDefault();
                        event.stopPropagation();
                        if (!event.repeat) this.submitButton.click();
                    });
                }
                Object.assign(control.style, { width: "100%", boxSizing: "border-box", background: "rgba(255,255,255,0.05)", color: "#f4f4f5", border: "1px solid rgba(255,255,255,0.15)", borderRadius: "4px", padding: "4px" });
                control.addEventListener("input", () => { row[key] = control.value; this.refreshState(); });
                wrap.appendChild(control); parent.appendChild(wrap);
            };
            const sourceRow = document.createElement("div");
            Object.assign(sourceRow.style, { display: "flex", alignItems: "flex-end", gap: "6px" });
            field(sourceRow, "source", "File path or PDB ID");
            const browse = makeButton("Browse…", () => {
                this.pickTarget = row;
                this.form.style.display = "none";
                this.picker.open();
            });
            browse.title = "Choose files accessible to the Python session";
            browse.style.flex = "0 0 auto";
            browse.setAttribute("data-molsysviewer-load-browse", String(index));
            sourceRow.appendChild(browse);
            card.appendChild(sourceRow);
            const choice = makeStyledSelect([], "", value => {
                row.demo = value.startsWith("demo:") ? value.slice(5) : undefined;
                if (value.startsWith("recent:")) {
                    row.source = this.recent[Number(value.slice(7))];
                    this.sourceInput(index)!.value = row.source;
                }
                sourceRow.style.display = row.demo ? "none" : "flex";
                this.refreshChoices();
                this.refreshState();
                if (!row.demo) this.sourceInput(index)?.focus();
            });
            choice.setAttribute("aria-label", `Demo or recent source ${index + 1}`);
            choice.style.width = "100%";
            choice.style.minWidth = "0";
            if (row.demo) sourceRow.style.display = "none";
            this.sourceChoices.set(row, choice);
            card.appendChild(choice);
            if (this.input.value === "independent" || index === 0) {
                const options = document.createElement("details");
                options.open = this.advanced.get(row) ?? false;
                options.setAttribute("data-molsysviewer-load-options", String(index));
                options.addEventListener("toggle", () => this.advanced.set(row, options.open));
                const summary = document.createElement("summary"); summary.style.cursor = "pointer";
                this.summaries.set(row, summary); options.appendChild(summary);
                field(options, "label", "Label (optional)");
                field(options, "selection", "Atoms: MolSysMT selection or [0, 2, ...]");
                field(options, "structures", "Structures: 0, 8, 3 or all (0-based)");
                card.appendChild(options);
            }
            if (this.rows.length > 1) {
                const remove = makeButton("Remove input", () => { this.rows.splice(index, 1); this.renderRows(); });
                remove.title = "Remove this input row; loaded atoms are unchanged.";
                remove.setAttribute("data-molsysviewer-load-remove-source", String(index)); card.appendChild(remove);
            }
            this.rowsHost.appendChild(card);
        });
        this.refreshChoices();
        this.refreshState();
    }

    private refreshState(): void {
        this.input.style.display = this.rows.length > 1 ? "" : "none";
        this.operation.style.display = this.hasSystem ? "" : "none";
        this.operation.disabled = this.isPending();
        this.clearButton.style.display = this.hasSystem && this.systemRevision !== undefined ? "" : "none";
        this.clearButton.disabled = this.isPending();
        const append = this.operation.querySelector('option[value="append_structures"]') as HTMLOptionElement | null;
        if (append) append.disabled = !this.hasSystem || (this.rows.length > 1 && this.input.value === "independent");
        const multiple = this.input.value === "independent" && this.rows.length > 1;
        const combining = multiple || (this.hasSystem && this.operation.value === "add");
        this.pairingApplicable = combining && (multiple ? this.rows : this.rows.slice(0, 1)).some(row => {
            try { const value = systemStructureIndices(row.structures); return value === "all" || value.length > 1; } catch { return false; }
        });
        this.pairing.style.display = this.pairingApplicable ? "" : "none";
        this.pair.disabled = !this.pairingApplicable;
        for (const [row, summary] of this.summaries) {
            const frames = row.structures === "0" ? "first structure" : row.structures === "all" ? "all structures" : `structures: ${row.structures}`;
            summary.textContent = `Options · ${frames}${!row.selection.trim() || row.selection.trim() === "all" ? " · all atoms" : " · selected atoms"}`;
        }
        this.submitButton.textContent = this.pending ? "Loading…" : !this.hasSystem ? `Load system${multiple ? "s" : ""}`
            : this.operation.value === "replace" ? "Replace system"
            : this.operation.value === "append_structures" ? "Append structures" : `Add system${multiple ? "s" : ""}`;
        const invalidAppend = this.operation.value === "append_structures"
            && (!this.hasSystem || multiple);
        this.availability.textContent = invalidAppend ? "Append accepts one system: use complementary files or one source." : "";
        this.availability.style.display = invalidAppend ? "" : "none";
        this.submitButton.disabled = this.isPending() || invalidAppend;
        this.status.style.display = this.status.textContent ? "" : "none";
    }

    private submit(): void {
        if (this.isPending()) return;
        try {
            if (this.operation.value === "append_structures" && !this.hasSystem) throw new Error("Load a system before appending structures.");
            const args = systemLoadArguments(this.rows, this.input.value as SystemInputMode, this.operation.value as SystemLoadMode, this.pairingApplicable && this.pair.checked);
            this.pending = {
                id: `load-${Date.now()}-${++this.serial}-${Math.random().toString(36).slice(2)}`,
                sources: this.rows.filter(row => !row.demo).map(row => row.source),
            };
            this.fields.disabled = true; this.root.setAttribute("aria-busy", "true");
            this.status.textContent = "Loading…";
            this.refreshState();
            this.ctx.onAction("load_systems", { ...args, request_id: this.pending.id });
        } catch (error) {
            this.pending = null; this.fields.disabled = false; this.root.setAttribute("aria-busy", "false");
            this.status.textContent = String(error instanceof Error ? error.message : error);
            this.refreshState();
        }
    }

    private clear(): void {
        const revision = this.systemRevision;
        if (!this.confirmation.open || !this.hasSystem || revision === undefined || this.isPending()) return;
        this.confirmation.close();
        this.pendingClear = studioRequestId("clear-view");
        this.fields.disabled = true;
        this.root.setAttribute("aria-busy", "true");
        this.status.textContent = "Clearing…";
        this.refreshState();
        this.ctx.onAction("clear_view", { confirmed: true, system_revision: revision, request_id: this.pendingClear });
    }
}
