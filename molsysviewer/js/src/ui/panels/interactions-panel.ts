import { SavedListTools, type StudioActionResult } from "./saved-list-tools";
import { ListSearch } from "../list-search";
import { BasePanel } from "./base-panel";
import { StudioPythonCopy } from "./python-copy";
import { InterfaceComparison } from "./interface-comparison";
import type { PanelContext } from "./types";
import { makeButton, makeSectionHeader, studioRequestId, workflowHelp } from "./ui-helpers";
import type { InteractionSummary, InteractionAnalysisSummary, InteractionInspection, InteractionSummariesMessage,
    InteractionCalculationFamily, InteractionInterfaceReport, InterfaceResidue, ContactOrder, ContactPair, ContactPersistenceReport } from "../../managers/handlers/interaction-handlers";
import type { ActiveSelectionPayload } from "../../managers/active-selection";
import type { SavedSelectionSummary, SelectionQueryPreview } from "../group-panel";
import { ManualQueryComposer } from "../query-composer";
import { renderSelectionDock } from "./selection-dock";
import { calculationCriteria, initialCalculationCriterion, scientificParameters, changeScientificUnit,
    type ScientificValues } from "./interaction-calculation-controls";
import { percentage, persistenceMatrix, persistenceFrames, persistenceGroupLabel, persistenceStatistics,
    persistenceChart, contactTable } from "./interaction-persistence-controls";

type PersistenceOptions = { weights: number[] | null; minimum: number | null; order?: ContactOrder };

const box = () => {
    const el = document.createElement("div");
    Object.assign(el.style, { display: "flex", flexDirection: "column", gap: "7px", padding: "10px",
        borderRadius: "6px", border: "1px solid rgba(255,255,255,0.08)", background: "rgba(255,255,255,0.035)" });
    return el;
};
function append(parent: HTMLElement, ...children: Array<Node | string>) {
    for (const child of children) parent.appendChild(typeof child === "string" ? document.createTextNode(child) : child);
}
const row = () => { const el = document.createElement("div"); Object.assign(el.style, { display: "flex", gap: "4px", flexWrap: "wrap" }); return el; };
const note = (text: string) => { const el = document.createElement("div"); el.textContent = text; Object.assign(el.style, { fontSize: "11px", color: "rgba(244,244,245,0.65)", overflowWrap: "anywhere" }); return el; };
function field(parent: HTMLElement, label: string, value: string, key: string, change: (value: string) => void, type = "text", identity?: string) {
    const wrap = document.createElement("label"); wrap.appendChild(note(label));
    const input = document.createElement("input"); input.type = type; input.value = value;
    // BasePanel restores the first data attribute. Scientific identity changes
    // with criterion/unit, so an old focused value cannot overwrite a new one.
    if (identity) input.setAttribute("data-molsysviewer-interaction-control", identity);
    input.setAttribute("data-molsysviewer-interaction-field", key);
    Object.assign(input.style, { width: "100%", boxSizing: "border-box", minWidth: "0", background: "rgba(0,0,0,0.2)",
        border: "1px solid rgba(255,255,255,0.12)", borderRadius: "6px", padding: "4px 6px", color: "#fff", fontSize: "11px" });
    input.addEventListener("input", () => change(input.value)); wrap.appendChild(input); parent.appendChild(wrap); return input;
}
function select(parent: HTMLElement, values: Array<[string, string]>, current: string, change: (value: string) => void) {
    const el = document.createElement("select"); Object.assign(el.style, { width: "100%", minWidth: "0", color: "#fff", background: "#272335", padding: "5px", borderRadius: "6px" });
    if (parent.tagName === "LABEL" && parent.firstElementChild?.textContent) el.setAttribute("aria-label", parent.firstElementChild.textContent);
    for (const [value, text] of values) { const option = document.createElement("option"); option.value = value; option.textContent = text; el.appendChild(option); }
    el.value = current; el.addEventListener("change", () => change(el.value)); parent.appendChild(el); return el;
}
function indices(value: string, allowCurrent = false): "all" | "current" | number[] {
    const text = value.trim(); if (text === "all" || (allowCurrent && text === "current")) return text as "all" | "current";
    if (!/^\d+(\s*,\s*\d+)*$/.test(text)) throw new Error("Use all, current (calculation), or comma-separated integer indices.");
    return text.split(",").map(v => Number(v.trim()));
}
const statusText = (item: InteractionSummary) => {
    if (item.status === "render-error") return "Interaction rendering failed. Check viewer diagnostics.";
    if (item.status === "unavailable") return "Interaction projection unavailable. Return to this structure to retry.";
    if (item.status === "pending") return "Loading this structure…";
    if (item.status === "render-limit") return "Display exceeds the occurrence or byte preparation budget. Reduce the display filter.";
    if (item.status === "unevaluated") return "Not evaluated";
    if (item.status === "excluded") return "Excluded by display filter";
    if (item.status === "broken") return "Analysis or selection needs repair";
    if (!item.n_observations) return "Evaluated · no matching observations";
    return `${item.hidden || item.layer_hidden ? 0 : item.n_supported} drawn / ${item.n_observations} observations · ${item.hidden || item.layer_hidden ? 0 : item.n_segments ?? item.n_supported} segments${item.n_skipped ? ` · ${item.n_skipped} unsupported` : ""}`;
};

export class InteractionsPanel extends BasePanel {
    private analysisSearch = new ListSearch();
    private deletionTarget: string | null = null;
    private deletionPending: string | null = null;
    private deletionMessage = "";
    readonly key = "interactions";
    private items: InteractionSummary[] = [];
    private analyses: InteractionAnalysisSummary[] = [];
    private families: InteractionCalculationFamily[] = [];
    private criteria = new Map<string, string>();
    private scientificDrafts = new Map<string, ScientificValues>();
    private frame = 0;
    private loaded = false;
    private backendAvailable = true;
    private source = "calculate";
    private name = "hbonds";
    private stored = "";
    private kind = "hbond";
    private calcStructures = "current";
    private calcAtomScope = "all";
    private pbc = false;
    private filename = "";
    private fileAnalysis = "";
    private aligned = false;
    private atomMap = "";
    private frameMap = "";
    private tag = "";
    private layer = "";
    private mode = "involving_selection";
    private displayStructures = "all";
    private types = "";
    private exclusive = false;
    private a: number[] | null = null;
    private b: number[] | null = null;
    private slot: "a" | "b" = "a";
    private selection: ActiveSelectionPayload | null = null;
    private saved: SavedSelectionSummary[] = [];
    private dockTab: "active" | "query" | "saved" = "active";
    private composer: ManualQueryComposer;
    private editing: string | null = null;
    private systemRevision?: number;
    private inspecting: string | null = null;
    private seekingObservation: { tag: string; frame: number; name: string; revision: string; query: string } | null = null;
    private inspection: InteractionInspection | null = null;
    private interfaceRequest: { tag: string; id: string } | null = null;
    private interfaceReport: InteractionInterfaceReport | null = null;
    private comparison?: InterfaceComparison;
    private persistenceAvailable = false;
    private persistence: { tag: string; id: string; options: PersistenceOptions; mapOffset: number;
        anchor?: number; report?: ContactPersistenceReport; error?: string } | null = null;
    private persistenceWeightDraft = "";
    private persistenceMinimumDraft = "";
    private requestId = 0;
    private error = "";
    private creationRequest = 0;
    private busy: number | null = null;
    private formOpen = false;
    private formDetails: HTMLDetailsElement | null = null;
    private visualOptionsOpen = false;
    private visualOptionsDetails: HTMLDetailsElement | null = null;
    private filtersOpen = false;
    private analysesOpen = false;
    private filtersDetails: HTMLDetailsElement | null = null;
    private analysesDetails: HTMLDetailsElement | null = null;
    private openForm(): void {
        this.formOpen = true;
        if (this.formDetails) this.formDetails.open = true;
    }
    private openFilters(): void {
        this.filtersOpen = true;
        if (this.filtersDetails) this.filtersDetails.open = true;
    }
    private metadata(parent: HTMLElement, text: string): void {
        const details = document.createElement("details"), summary = document.createElement("summary");
        summary.textContent = "Scientific metadata"; details.appendChild(summary); details.appendChild(note(text)); parent.appendChild(details);
    }
    private color = "#34d399";
    private radius = "0.025";
    private alpha = "0.85";
    private readonly filterCopy?: StudioPythonCopy;
    constructor(private ctx: PanelContext, private hasAuthority: boolean) {
        super(); this.savedListTools = new SavedListTools("interactions", ctx, () => this.scheduleRender()); this.composer = new ManualQueryComposer("interactions", details => ctx.onAction("selection_query_preview_request", details), undefined, { buttonLabel: "Select" });
        if (hasAuthority) this.filterCopy = new StudioPythonCopy(ctx, "copy_interaction_filter_python", "interactions",
            "Python interaction filter", tag => ({ query_revision: this.items.find(item => item.tag === tag)?.query_revision }));
    }
    private retireEditor(): void {
        // Detach before BasePanel captures focus. The create form reuses field
        // names and must not recover text from a focused, now orphaned input.
        this.formDetails?.remove();
        this.formDetails = this.visualOptionsDetails = this.filtersDetails = null;
        this.formOpen = this.visualOptionsOpen = this.filtersOpen = false;
        this.editing = null;
        this.tag = this.layer = this.types = this.error = "";
        this.a = this.b = null;
        this.slot = "a";
        this.mode = "involving_selection";
        this.displayStructures = "all";
        this.exclusive = false;
    }
    setSummary(message: InteractionSummariesMessage) {
        // Frame updates omit system_revision. Filter edits change query_revision
        // without replacing the underlying analysis or the user's draft.
        const replaced = message.system_revision !== undefined && this.systemRevision !== undefined
            && message.system_revision !== this.systemRevision;
        this.systemRevision = message.system_revision ?? this.systemRevision;
        if (this.editing) {
            const previous = this.items.find(item => item.tag === this.editing);
            const next = message.interactions.find(item => item.tag === this.editing);
            if (replaced || !message.system_loaded || !previous || !next || previous.analysis_revision !== next.analysis_revision
                || previous.analysis_name !== next.analysis_name) this.retireEditor();
        }
        if (this.deletionTarget && !message.analyses.some(item => item.name === this.deletionTarget && item.n_references === 0)) this.deletionTarget = null;
        this.reconcileEditorTargets((message.interactions || []).map(item => item.tag));
        const previous = this.items.find(item => item.tag === this.inspecting);
        const next = message.interactions.find(item => item.tag === this.inspecting);
        if (replaced || this.frame !== message.frame || (this.inspecting && (!next || previous?.query_revision !== next.query_revision
            || previous?.analysis_name !== next.analysis_name || previous?.analysis_revision !== next.analysis_revision))) {
            this.inspection = null; this.inspecting = null; this.requestId++;
        }
        const reportTag = this.interfaceRequest?.tag;
        if (reportTag) {
            const previousSet = this.items.find(item => item.tag === reportTag);
            const nextSet = message.interactions.find(item => item.tag === reportTag);
            if (this.frame !== message.frame || !nextSet || previousSet?.query_revision !== nextSet.query_revision) {
                this.interfaceRequest = null;
                this.interfaceReport = null;
            }
        }
        this.backendAvailable = message.backend_available ?? this.backendAvailable;
        this.persistenceAvailable = message.contact_persistence_available ?? this.persistenceAvailable;
        if (!this.persistenceAvailable || !this.comparison?.current(message.interactions, this.systemRevision)) {
            this.comparison = undefined;
        }
        if (this.persistence) {
            const { tag } = this.persistence;
            const previousSet = this.items.find(item => item.tag === tag);
            const nextSet = message.interactions.find(item => item.tag === tag);
            if (replaced || !this.persistenceAvailable || !nextSet || previousSet?.analysis_name !== nextSet.analysis_name
                || previousSet?.query_revision !== nextSet.query_revision
                || previousSet?.analysis_revision !== nextSet.analysis_revision) this.persistence = null;
            else if (this.frame !== message.frame && this.persistence.report) {
                // During playback, keep the aggregate and retire frame-local identities.
                this.persistence.anchor = undefined;
                this.persistence.report = { ...this.persistence.report, table: undefined, linked: undefined };
            }
        }
        this.families = message.calculation_families ?? this.families;
        if (this.families.length && !this.families.some(family => family.kind === this.kind)) this.kind = this.families[0].kind;
        if (this.filterCopy) {
            const previous = new Map(this.items.map(item => [item.tag, item.query_revision]));
            this.filterCopy.retainRows(message.interactions.filter(item =>
                item.status !== "broken" && previous.get(item.tag) === item.query_revision).map(item => item.tag));
        }
        this.items = message.interactions; this.analyses = message.analyses; this.loaded = message.system_loaded; this.frame = message.frame;
        const seek = this.seekingObservation;
        if (seek) {
            const current = !replaced && this.items.some(item => item.tag === seek.tag && item.analysis_name === seek.name
                && item.analysis_revision === seek.revision && item.query_revision === seek.query);
            if (!current || seek.frame === this.frame) this.seekingObservation = null;
            if (current && seek.frame === this.frame) this.inspect(seek.tag);
        }
        if (!this.analyses.some(item => item.name === this.stored)) this.stored = this.analyses[0]?.name ?? "";
        this.ctx.setBadge(String(this.items.length)); this.scheduleRender();
    }
    override updateStudioAction(result: StudioActionResult): void {
        if (this.comparison?.update(result)) return;
        if (this.filterCopy?.update(result)) return;
        super.updateStudioAction(result);
        if (result.action !== "delete_interaction_analysis" || result.request_id !== this.deletionPending) return;
        this.deletionPending = null;
        this.deletionMessage = result.ok ? "Analysis deleted. Scene undo/redo history was cleared." : result.error_message || "Deletion failed.";
        if (result.ok) this.deletionTarget = null;
        this.scheduleRender();
    }
    setFrame(items: InteractionSummary[], frame: number) { this.setSummary({ op: "set_interaction_summaries", interactions: items, analyses: this.analyses, system_loaded: this.loaded, frame }); }
    setSelection(selection: ActiveSelectionPayload) { this.selection = selection; this.scheduleRender(); }
    /** Stage target A; calculation and display still require explicit submission. */
    stageContextAtoms(atoms: number[], calculate: boolean): void {
        this.disclosures.openCreation();
        this.openForm(); this.openFilters();
        this.a = [...atoms]; this.b = null; this.slot = "a";
        this.mode = "involving_selection"; this.exclusive = false; this.filtersOpen = true;
        this.editing = null;
        this.source = calculate ? "calculate" : "stored";
        if (calculate) { this.calcAtomScope = "a"; this.calcStructures = "current"; this.name = ""; }
        this.scheduleRender();
    }
    inspectOccurrence(tag: string, identity: unknown, selectParticipants = false): void {
        if (!this.backendAvailable || !this.items.some(item => item.tag === tag)) return;
        this.inspecting = tag; this.inspection = null;
        this.emit("inspect_interaction_occurrence", { tag, identity, select_participants: selectParticipants, request_id: ++this.requestId });
    }
    openObject(tag: string): void {
        const item = this.items.find(item => item.tag === tag);
        if (!item) return;
        this.openForm(); this.openFilters();
        this.editing = item.tag; this.tag = item.tag; this.layer = item.layer_tag;
        this.a = item.filter.selection === "all" ? null : [...item.filter.selection];
        this.b = Array.isArray(item.filter.selection_2) ? [...item.filter.selection_2] : null;
        this.mode = item.filter.mode;
        this.displayStructures = item.filter.structure_indices === "all" ? "all" : item.filter.structure_indices.join(",");
        this.types = item.filter.interaction_types?.join(",") ?? ""; this.exclusive = item.filter.exclusive;
        this.color = `#${item.style.color.toString(16).padStart(6, "0")}`;
        this.radius = String(item.style.radius_nm); this.alpha = String(item.style.alpha);
        this.scheduleRender();
    }
    setSavedSelections(items: SavedSelectionSummary[]) { this.saved = items; this.scheduleRender(); }
    updateQuery(preview: SelectionQueryPreview) {
        const updated = this.composer.updatePreview(preview);
        if (updated && preview.ok === true) {
            const { expression, syntax } = this.composer.value();
            if (expression) this.ctx.onAction("apply_selection_query", { expression, syntax, op: "replace" });
        }
        return updated;
    }
    updateInspection(requestId: number, result: InteractionInspection) {
        if (requestId !== this.requestId || result.frame !== this.frame || result.tag !== this.inspecting) return;
        const item = this.items.find(item => item.tag === result.tag);
        if (!item || item.analysis_name !== result.analysis_name || item.analysis_revision !== result.analysis_revision
            || item.query_revision !== result.query_revision) return;
        if (result.picked && this.persistenceAvailable && result.observations.length === 1) {
            const previous = this.persistence?.tag === result.tag ? this.persistence : null;
            if (!previous) this.persistenceWeightDraft = this.persistenceMinimumDraft = "";
            this.requestPersistence(result.tag, previous?.options ?? { weights: null, minimum: null }, 0,
                undefined, 0, result.observations[0].occurrence_index);
        }
        this.inspection = result; this.scheduleRender();
    }
    updateInterfaceReport(requestId: string, report: InteractionInterfaceReport): void {
        if (requestId !== this.interfaceRequest?.id || report.frame !== this.frame || report.tag !== this.interfaceRequest.tag) return;
        const item = this.items.find(item => item.tag === report.tag);
        if (!item || item.analysis_revision !== report.analysis_revision || item.query_revision !== report.query_revision) return;
        this.interfaceReport = report;
        this.scheduleRender();
    }

    private toggleInterface(tag: string): void {
        if (this.interfaceRequest?.tag === tag) {
            this.interfaceRequest = null;
            this.interfaceReport = null;
            this.scheduleRender();
            return;
        }
        const id = studioRequestId("interaction-interface");
        this.interfaceRequest = { tag, id };
        this.interfaceReport = null;
        this.emit("inspect_interaction_interface", { tag, frame: this.frame, request_id: id });
    }

    private renderInterface(): HTMLElement {
        const panel = box();
        panel.setAttribute("data-molsysviewer-interface-report", "true");
        const report = this.interfaceReport;
        if (!report) {
            panel.appendChild(note("Requesting interface residues…"));
            return panel;
        }
        panel.appendChild(note(`${report.analysis_name} · Structure ${report.frame}`));
        const empty = {
            evaluated: "No residues participate in interchain observations for this filter.",
            unevaluated: "Evaluation is unavailable for this structure.",
            excluded: "The display filter excludes this structure.",
            broken: "The source analysis is unavailable.",
            "report-limit": "The interface report exceeds its size limit. Narrow the display filter.",
        };
        if (!report.residues.length) {
            panel.appendChild(note(empty[report.status]));
            return panel;
        }
        const chains = new Map<number, InterfaceResidue[]>();
        const labelCounts = new Map<string, number>();
        for (const residue of report.residues) {
            const chain = chains.get(residue.chain_index);
            if (chain) {
                chain.push(residue);
            } else {
                chains.set(residue.chain_index, [residue]);
                const label = residue.chain_id || String(residue.chain_index);
                labelCounts.set(label, (labelCounts.get(label) ?? 0) + 1);
            }
        }
        for (const [index, residues] of chains) {
            const chain = residues[0].chain_id || String(index);
            const label = (labelCounts.get(chain) ?? 0) > 1 ? `${chain} (index ${index})` : chain;
            panel.appendChild(note(`Chain ${label} · ${residues.length} ${residues.length === 1 ? "residue" : "residues"}`));
            for (const residue of residues) {
                const name = [residue.group_name, residue.group_id].filter(value => value != null).join(" ").trim()
                    || `Group ${residue.group_index}`;
                const button = makeButton(name, () => this.emit("focus_interaction_residue", {
                    tag: report.tag, frame: report.frame, system_revision: report.system_revision,
                    analysis_revision: report.analysis_revision, query_revision: report.query_revision,
                    chain_index: index, group_index: residue.group_index,
                }));
                button.setAttribute("aria-label", `Focus ${name} in chain ${label}, group index ${residue.group_index}`);
                button.setAttribute("data-molsysviewer-interface-residue", `${index}:${residue.group_index}`);
                panel.appendChild(button);
            }
        }
        return panel;
    }
    updateContactPersistence(id: string, report?: ContactPersistenceReport, error?: string): void {
        if (this.persistence?.id !== id) return;
        if (report) {
            const item = this.items.find(candidate => candidate.tag === this.persistence?.tag);
            if (!item || report.tag !== item.tag || report.analysis_name !== item.analysis_name || report.analysis_revision !== item.analysis_revision
                || report.query_revision !== item.query_revision) return;
            if (report.table && report.table.frame !== this.frame) {
                report = { ...report, table: undefined, linked: undefined };
                this.persistence.anchor = undefined;
            }
            if (!report.frames) this.persistence.mapOffset = report.offset;
        }
        Object.assign(this.persistence, { report, error });
        this.scheduleRender();
    }
    private tableRequest(tag: string, options: PersistenceOptions, frame: number, offset = 0, anchor?: number) {
        const item = this.items.find(candidate => candidate.tag === tag)!;
        return { ...options.order, frame, offset, anchor, analysis_name: item.analysis_name, analysis_revision: item.analysis_revision,
            query_revision: item.query_revision, system_revision: this.systemRevision };
    }
    private requestPersistence(tag: string, options: PersistenceOptions, offset = 0, pair?: ContactPair,
        tableOffset = 0, anchor?: number): void {
        const id = studioRequestId("contact-persistence");
        this.persistence = { tag, id, options, anchor, mapOffset: pair ? this.persistence?.mapOffset ?? 0 : offset };
        this.emit("inspect_contact_persistence", { tag, weights: options.weights, group_pair: pair, offset, request_id: id,
            min_persistence: pair ? null : options.minimum, table: this.tableRequest(tag, options, this.frame, tableOffset, anchor) });
    }
    private togglePersistence(tag: string): void {
        if (this.persistence?.tag === tag) {
            this.persistence = null;
            this.scheduleRender();
        } else {
            this.persistenceWeightDraft = "";
            this.persistenceMinimumDraft = "";
            this.requestPersistence(tag, { weights: null, minimum: null });
        }
    }
    private renderPersistence(state: NonNullable<InteractionsPanel["persistence"]>): HTMLElement {
        const panel = box();
        panel.setAttribute("data-molsysviewer-contact-persistence", "true");
        field(panel, "Weights by loaded structure, comma-separated (blank for uniform)", this.persistenceWeightDraft,
            "persistence-weights", value => { this.persistenceWeightDraft = value; });
        const minimum = field(panel, "Minimum persistence (%) for map and statistics · blank for all",
            this.persistenceMinimumDraft, "persistence-minimum", value => { this.persistenceMinimumDraft = value; });
        minimum.inputMode = "decimal";
        const apply = () => {
            const draft = this.persistenceWeightDraft.trim();
            const weights = draft ? draft.split(",").map(value => value.trim() ? Number(value) : NaN) : null;
            const text = this.persistenceMinimumDraft.trim();
            // Shift the decimal point before rounding to binary64. Dividing
            // Number("66.67") by 100 would reject an exact fraction of 0.6667.
            const fraction = text ? Number(text + "e-2") : null;
            if (weights?.some(weight => !Number.isFinite(weight) || weight < 0)) {
                state.error = "Enter finite, nonnegative weights.";
            } else if (fraction !== null && (!/^(?:\d+\.?\d*|\.\d+)$/.test(text) || fraction > 1)) {
                state.error = "Enter a minimum from 0 to 100 percent or leave it blank.";
            } else {
                this.requestPersistence(state.tag, { weights, minimum: fraction, order: state.options.order }, 0,
                    undefined, 0, state.anchor);
                return;
            }
            this.scheduleRender();
        };
        minimum.addEventListener("keydown", event => {
            if (event.key === "Enter") { event.preventDefault(); apply(); }
        });
        panel.appendChild(makeButton("Apply weights and filter", apply));
        if (state.error) panel.appendChild(note(state.error));
        const report = state.report;
        if (!report) {
            if (!state.error) panel.appendChild(note("Calculating contact persistence…"));
            return panel;
        }
        panel.appendChild(note(`${report.analysis_name} · ${report.method} · ${state.options.weights ? "Custom weights" : "Uniform weights"}`));
        panel.appendChild(note(`${report.n_evaluated} / ${report.n_sampled} sampled structures evaluated · Denominator ${report.denominator}`));
        if (report.denominator === 0) panel.appendChild(note("Persistence is undefined with zero evaluated weight."));
        if (report.n_unprojectable_occurrences) panel.appendChild(note(`${report.n_unprojectable_occurrences} matching observations cannot be assigned to exactly two groups.`));
        const pair = report.frames ? report.pairs[0].group_indices : undefined;
        if (!pair && report.min_persistence != null) {
            panel.appendChild(note(`${report.total} of ${report.unfiltered_total} pairs meet the minimum of ${Number((report.min_persistence * 100).toPrecision(15))}%.`));
        }
        const page = (offset: number) => this.requestPersistence(state.tag, state.options, offset, pair);
        const actions = row();
        const navigate = (groups: ContactPair) => (frame: number) => {
            state.id = studioRequestId("contact-persistence");
            state.anchor = undefined;
            this.emit("select_contact_persistence_frame", { tag: report.tag, frame, group_pair: groups,
                weights: state.options.weights, analysis_revision: report.analysis_revision, query_revision: report.query_revision,
                system_revision: report.system_revision, request_id: state.id, offset: Math.floor(frame / 12) * 12,
                table: this.tableRequest(state.tag, state.options, frame) });
        };
        const table = report.table;
        if (!table) {
            panel.appendChild(makeButton(`Show contacts for structure ${this.frame}`, () => page(report.offset)));
        } else if ("limit_reason" in table) {
            panel.appendChild(note(table.limit_reason));
        } else {
            const range = table.total ? `${table.offset + 1}–${table.offset + table.rows.length} of ${table.total}` : "0";
            panel.appendChild(note(`Structure ${table.frame} · source ${table.source_frame ?? "unknown"} · ${table.status} · ${range} contacts`));
            if (state.anchor !== undefined && table.selected === null) {
                panel.appendChild(note(`Contact #${state.anchor} is outside the visible residue pairs.`));
            }
            if (table.total) {
                panel.appendChild(note("Select an ID to inspect that observation and select its atoms."));
                panel.appendChild(contactTable(table,
                    order => this.requestPersistence(state.tag, { ...state.options, order }, report.offset, pair, 0, state.anchor),
                    item => this.inspectOccurrence(report.tag, { frame: table.frame, system_revision: this.systemRevision,
                        analysis_name: report.analysis_name, analysis_revision: report.analysis_revision, query_revision: report.query_revision,
                        occurrence_index: item.occurrence_index, query_offset: item.query_offset }, true),
                    offset => this.requestPersistence(state.tag, state.options, report.offset, pair, offset)));
            }
        }
        if (pair && report.frames) {
            actions.appendChild(makeButton("Back to map", () => this.requestPersistence(state.tag, state.options,
                state.mapOffset, undefined, 0, state.anchor)));
            const selected = report.pairs[0];
            const labels = pair.map(group => persistenceGroupLabel(report, group));
            panel.appendChild(note(`${labels.join(" × ")} · ${percentage(selected.fraction)} · ${selected.n_present} structures present · Weighted numerator ${selected.numerator}`));
            const go = navigate(pair);
            if (report.peak_count !== undefined) panel.appendChild(persistenceChart(report.frames, report.peak_count, this.frame, go));
            panel.appendChild(persistenceFrames(report.frames, go));
        } else if (report.pairs.length) {
            panel.appendChild(persistenceMatrix(report, selected => this.requestPersistence(state.tag, state.options,
                Math.floor(this.frame / 12) * 12, selected, 0,
                selected.join(":") === report.linked?.group_pair.join(":") ? state.anchor : undefined)));
            if (report.linked) {
                const { group_pair, frames, peak_count } = report.linked;
                panel.appendChild(note(group_pair.map(group => persistenceGroupLabel(report, group)).join(" × ")));
                panel.appendChild(persistenceChart(frames, peak_count, this.frame, navigate(group_pair)));
            }
            panel.appendChild(persistenceStatistics(report));
            panel.appendChild(note(`Pairs ${report.offset + 1}–${report.offset + report.pairs.length} of ${report.total}`));
        } else if (!report.unfiltered_total) {
            panel.appendChild(note("No residue pairs have matching observations in the sampled structures."));
        }
        if (report.offset > 0) actions.appendChild(makeButton("Previous", () => page(Math.max(0, report.offset - 12))));
        const next = report.next_offset;
        if (next !== null) actions.appendChild(makeButton("Next", () => page(next)));
        panel.appendChild(actions);
        return panel;
    }
    updateCreationResult(requestId: number, ok: boolean, name?: string, error?: string) {
        if (requestId !== this.busy) return;
        this.busy = null;
        if (ok && name) { this.source = "stored"; this.stored = name; this.tag = ""; }
        this.error = error ?? "";
        this.scheduleRender();
    }
    private emit(action: Parameters<PanelContext["onAction"]>[0], details?: Record<string, unknown>) {
        this.error = ""; try { this.ctx.onAction(action, details); } catch (error) { this.busy = null; this.error = String(error); } this.scheduleRender();
    }
    private calculationScopeText(): string {
        const scope = this.calcStructures.trim();
        if (scope === "current") return `Only the current structure (${this.frame}) will be evaluated. Display filters do not extend the calculation.`;
        if (scope === "all") return "All loaded structures will be evaluated. Display filters only control what is drawn.";
        return "Only the listed structure indices will be evaluated. Display filters only control what is drawn.";
    }
    private filter() { return { selection: this.a ?? "all", selection_2: this.mode === "between_selections" ? this.b : null,
        mode: this.mode, exclusive: this.mode === "between_selections" && this.exclusive, structure_indices: indices(this.displayStructures),
        interaction_types: this.types.trim() ? this.types.split(",").map(v => v.trim()).filter(Boolean) : null }; }
    private inspect(tag: string, offset = 0) { this.inspecting = tag; this.inspection = null; this.emit("inspect_interaction", { tag, frame: this.frame, offset, request_id: ++this.requestId }); }
    private criterion() {
        const key = this.criteria.get(this.kind) ?? initialCalculationCriterion(this.kind,
            this.families.find(item => item.kind === this.kind)?.default_parameters);
        return calculationCriteria(this.kind).find(item => item.key === key);
    }
    private scientificDraft() {
        const key = `${this.kind}:${this.criterion()?.key}`;
        if (!this.scientificDrafts.has(key)) this.scientificDrafts.set(key, {});
        return this.scientificDrafts.get(key)!;
    }
    private paintScientificControls(parent: HTMLElement) {
        const criteria = calculationCriteria(this.kind), criterion = this.criterion();
        if (!criterion) { parent.appendChild(note("No Studio controls are available for this family.")); return; }
        const heading = document.createElement("label"); heading.appendChild(note("Scientific criterion")); parent.appendChild(heading);
        if (criteria.length > 1) {
            const chooser = select(heading, criteria.map(item => [item.key, item.label]), criterion.key,
                value => { this.criteria.set(this.kind, value); this.scheduleRender(); });
            chooser.setAttribute("data-molsysviewer-interaction-criterion", "true");
        } else heading.appendChild(note(criterion.label));
        parent.appendChild(note(criterion.help));
        parent.appendChild(note("Blank optional fields use the criterion's defaults. Scientific values are stored with the analysis."));
        const draft = this.scientificDraft();
        for (const control of criterion.controls) {
            const group = document.createElement("div"); parent.appendChild(group);
            if (control.type === "choice") {
                const label = document.createElement("label"); label.appendChild(note(control.label)); group.appendChild(label);
                const chooser = select(label, control.choices!, draft[control.key] || "", value => draft[control.key] = value);
                chooser.setAttribute("data-molsysviewer-interaction-field", `parameter-${control.key}`);
            } else if (control.type === "names") {
                field(group, control.label, draft[control.key] || "", `parameter-${control.key}`, value => draft[control.key] = value,
                    "text", `${this.kind}:${criterion.key}:${control.key}`);
            } else {
                const inputRow = row(); group.appendChild(inputRow);
                const unit = draft[`${control.key}-unit`] || (control.type === "length" ? "nm" : "degrees");
                const keys = control.type === "angle-range" ? [`${control.key}-min`, `${control.key}-max`] : [control.key];
                if (control.type === "angle-range") group.prepend(note(control.label));
                keys.forEach((key, index) => {
                    const cell = document.createElement("div"); cell.style.flex = "1"; cell.style.minWidth = "0"; inputRow.appendChild(cell);
                    const input = field(cell, control.type === "angle-range" ? index === 0 ? "Minimum" : "Maximum" : control.label,
                        draft[key] || "", `parameter-${key}`, value => draft[key] = value, "number", `${this.kind}:${criterion.key}:${key}:${unit}`);
                    input.step = "any"; input.min = "0"; input.placeholder = control.required ? "Required" : "Method default";
                    if (control.type !== "length") input.max = String(unit === "degrees" ? 180 : Math.PI);
                    if (control.required) input.setAttribute("aria-required", "true");
                });
                const unitChooser = select(inputRow, control.type === "length" ? [["nm", "nm"], ["angstroms", "Å"]] : [["degrees", "°"], ["radians", "rad"]],
                    unit, value => { changeScientificUnit(draft, control, value); this.scheduleRender(); });
                unitChooser.style.width = "66px"; unitChooser.style.alignSelf = "end";
                unitChooser.setAttribute("aria-label", `${control.label} unit`);
                unitChooser.setAttribute("data-molsysviewer-interaction-field", `parameter-${control.key}-unit`);
            }
        }
    }
    private workflowGuide?: HTMLDetailsElement;

    protected paint() {
        if (!this.host) return;
        if (this.formDetails) this.formOpen = this.formDetails.open;
        if (this.visualOptionsDetails) this.visualOptionsOpen = this.visualOptionsDetails.open;
        // Native toggle events are queued: read the live state before rebuilding.
        const previousFilters = this.filtersDetails;
        if (previousFilters) this.filtersOpen = previousFilters.open;
        const previousAnalyses = this.analysesDetails;
        if (previousAnalyses) this.analysesOpen = previousAnalyses.open;
        this.host.replaceChildren();
        Object.assign(this.host.style, { display: "flex", flexDirection: "column", gap: "9px" });
        this.host.appendChild(makeSectionHeader("Interactions"));
        const experimental = note("Experimental · calculation and result contracts may evolve.");
        experimental.setAttribute("data-molsysviewer-interactions-experimental", "true"); this.host.appendChild(experimental);
        this.host.appendChild(this.workflowGuide ??= workflowHelp("interactions", [
            "Hydrogen bonds: give the calculation a new analysis name and choose Calculate structures = all to evaluate the whole loaded trajectory. Display structures only filters an existing result; it does not calculate missing structures.",
            "Atom filters: stage selections A and B and choose the explicit participant mode. Restrict all participants to A for internal interactions; include at least one in A to also see interactions with other atoms.",
            "An evaluated structure with zero observations is different from Not evaluated. Hydrogen-bond calculations need suitable hydrogen atoms and bonding. Criteria use explicit units; Interactions remains experimental.",
        ]));
        if (!this.backendAvailable) this.host.appendChild(note("Interactions requires a compatible MolSysMT backend. Other viewer tools remain available."));
        const visible = this.items.filter(item => !item.hidden && !item.layer_hidden).length;
        this.host.appendChild(note(`${visible}/${this.items.length} sets visible · structure ${this.frame}`));
        const all = row(); append(all, makeButton("Show all", () => this.emit("show_all_interactions")), makeButton("Hide all", () => this.emit("hide_all_interactions"))); this.host.appendChild(all);
        if (this.error) this.host.appendChild(note(this.error));
        const creation = document.createElement("details"); this.formDetails = creation;
        creation.setAttribute("data-molsysviewer-interaction-form", "true"); creation.open = !!this.editing || this.formOpen;
        const creationTitle = document.createElement("summary"); creationTitle.textContent = this.editing ? `Edit ${this.editing}` : "New interaction set";
        creation.appendChild(creationTitle); this.host.appendChild(creation);
        const form = box(); creation.appendChild(form);
        if (!this.editing) {
            const tabs = row(); for (const [value, text] of [["calculate", "Calculate"], ["stored", "Stored analysis"], ["file", "H5MSM file"]]) {
                const btn = makeButton(text, () => { this.source = value; this.scheduleRender(); }); btn.setAttribute("data-molsysviewer-interaction-source", value); if (this.source === value) btn.style.background = "rgba(139,92,246,0.25)"; tabs.appendChild(btn);
            } form.appendChild(tabs);
            if (this.source === "stored") {
                const storedLabel = document.createElement("label"); storedLabel.appendChild(note("Stored analysis")); form.appendChild(storedLabel);
                select(storedLabel, this.analyses.map(item => [item.name, `${item.name} · ${item.n_occurrences} observations`]), this.stored, value => { this.stored = value; this.scheduleRender(); });
                const analysis = this.analyses.find(item => item.name === this.stored);
                if (analysis) form.appendChild(note(`${analysis.method} · ${analysis.n_evaluated_structures}/${analysis.n_structures} structures evaluated`));
            } else {
                field(form, "Store analysis as", this.name, "name", value => this.name = value);
                if (this.source === "calculate") {
                    const familyLabel = document.createElement("label"); familyLabel.appendChild(note("Interaction family")); form.appendChild(familyLabel);
                    const chooser = select(familyLabel, this.families.map(family => [family.kind, family.label]), this.kind, value => {
                        this.kind = value; this.scheduleRender();
                    });
                    chooser.setAttribute("data-molsysviewer-interaction-kind", "true");
                    this.paintScientificControls(form);
                    if (["ionic_contact", "pi_pi", "cation_pi"].includes(this.kind)) form.appendChild(note("Compound participants use centroid guides. Reported measurements keep the calculation's definition."));
                    if (["disulfide_candidate", "metal_coordination_candidate"].includes(this.kind)) form.appendChild(note("Geometric candidates; covalent topology is unchanged."));
                    const scopeLabel = document.createElement("label"); scopeLabel.appendChild(note("Calculate atoms")); form.appendChild(scopeLabel);
                    const scope = select(scopeLabel, [["all", "All atoms"], ["a", "Within staged A"], ["between", "Between staged A and B"]],
                        this.calcAtomScope, value => { this.calcAtomScope = value; if (value !== "all") this.openFilters(); this.scheduleRender(); });
                    scope.setAttribute("data-molsysviewer-interaction-calc-scope", "true");
                    scope.querySelector<HTMLOptionElement>('option[value="between"]')!.disabled = this.kind === "disulfide_candidate";
                    form.appendChild(note(this.calcAtomScope === "all" ? "Calculation covers all atoms. A/B below filter the display only."
                        : `Calculation uses staged ${this.calcAtomScope === "a" ? "A" : "A and B"} below; atoms outside this scope are not evaluated.`));
                    const structures = field(form, "Calculate structures: current, all, or indices", this.calcStructures, "calc-structures", value => {
                        this.calcStructures = value; coverage.textContent = this.calculationScopeText();
                    });
                    structures.placeholder = "current, all, or 0,2,5";
                    const coverage = note(this.calculationScopeText()); coverage.setAttribute("data-molsysviewer-interaction-calculation-coverage", "true"); form.appendChild(coverage);
                    const pbc = document.createElement("label"); const cb = document.createElement("input"); cb.type = "checkbox"; cb.checked = this.pbc; cb.onchange = () => this.pbc = cb.checked; append(pbc, cb, " Periodic boundary conditions"); form.appendChild(pbc);
                } else {
                    field(form, "H5MSM path in the Python session", this.filename, "filename", value => this.filename = value);
                    field(form, "Analysis name inside the file", this.fileAnalysis, "file-analysis", value => this.fileAnalysis = value);
                    field(form, "Source atom indices in destination order (optional)", this.atomMap, "atom-map", value => this.atomMap = value);
                    field(form, "Source structure indices in destination order (optional)", this.frameMap, "frame-map", value => this.frameMap = value);
                    const agreement = document.createElement("label"); const cb = document.createElement("input"); cb.type = "checkbox"; cb.checked = this.aligned;
                    cb.setAttribute("data-molsysviewer-interaction-aligned", "true"); cb.onchange = () => { this.aligned = cb.checked; this.scheduleRender(); };
                    append(agreement, cb, " I declare that atom and structure indices match this system."); form.appendChild(agreement);
                }
            }
        }
        const visualOptions = document.createElement("details"), visualTitle = document.createElement("summary");
        visualTitle.textContent = "Representation name and layer (optional)"; visualOptions.appendChild(visualTitle); form.appendChild(visualOptions);
        this.visualOptionsDetails = visualOptions;
        visualOptions.open = !!this.editing || this.visualOptionsOpen;
        field(visualOptions, "Set tag (empty = automatic)", this.tag, "tag", value => this.tag = value);
        field(visualOptions, "Layer (empty = automatic)", this.layer, "layer", value => this.layer = value);
        const details = document.createElement("details"); this.filtersDetails = details; details.setAttribute("data-molsysviewer-interaction-filters", "true"); details.open = !!this.editing || this.filtersOpen; details.addEventListener("toggle", () => { if (details.isConnected) this.filtersOpen = details.open; }); const title = document.createElement("summary"); title.textContent = this.source === "calculate" && this.calcAtomScope !== "all" ? "Calculation selections and display filter" : "Display filter and selections"; details.appendChild(title); form.appendChild(details);
        const modeLabel = document.createElement("label"); modeLabel.appendChild(note("Display interactions")); details.appendChild(modeLabel);
        select(modeLabel, [["involving_selection", "All interactions involving the selection"], ["within_selection", "Only within the selection"], ["across_selection_boundary", "Between the selection and the rest"], ["between_selections", "Between selections A and B"]], this.mode, value => { this.mode = value; this.scheduleRender(); });
        details.appendChild(note(`A: ${this.a ? `${this.a.length} atoms` : "all atoms"} · B: ${this.b ? `${this.b.length} atoms` : "unset"}`));
        const slots = row(); append(slots, makeButton("Stage A", () => { this.slot = "a"; this.scheduleRender(); }), makeButton("Stage B", () => { this.slot = "b"; this.scheduleRender(); }), makeButton("Reset selections", () => { this.a = this.b = null; this.scheduleRender(); })); details.appendChild(slots);
        if (this.selection) details.appendChild(renderSelectionDock({ activeSelection: this.selection, savedSelections: this.saved,
            activeTab: this.dockTab, buttonLabel: `Use as ${this.slot.toUpperCase()}`, queryComposer: this.composer,
            dataAttributePrefix: "interaction", onTabChange: tab => { this.dockTab = tab; this.scheduleRender(); },
            onCommitSelection: atoms => { this[this.slot] = [...atoms]; this.scheduleRender(); }, onActivateSavedSelection: item => this.emit("activate_selection", { tag: item.tag }) }));
        field(details, "Display structures: all or indices", this.displayStructures, "display-structures", value => this.displayStructures = value);
        field(details, "Interaction types (comma-separated; empty = all)", this.types, "types", value => this.types = value);
        if (this.mode === "between_selections") { const label = document.createElement("label"); const cb = document.createElement("input"); cb.type = "checkbox"; cb.checked = this.exclusive; cb.onchange = () => this.exclusive = cb.checked; append(label, cb, " Restrict participants to A ∪ B"); details.appendChild(label); }
        if (this.editing) {
            form.appendChild(note("Calculation parameters are fixed. Calculate a new analysis to change cutoffs."));
            field(form, "Color", this.color, "color", value => this.color = value, "color");
            field(form, "Radius (nm)", this.radius, "radius", value => this.radius = value, "number");
            field(form, "Opacity (0–1)", this.alpha, "alpha", value => this.alpha = value, "number");
        }
        const submit = makeButton(this.busy !== null ? "Working…" : this.editing ? "Apply changes" : this.source === "calculate" ? "Calculate and create set" : this.source === "file" ? "Load and create set" : "Create set", () => {
            try {
                if (this.mode === "between_selections" && (!this.a || !this.b)) throw new Error("Stage disjoint selections A and B first.");
                const filter = this.filter();
                if (this.editing) this.emit("edit_interaction", { tag: this.editing, new_tag: this.tag, layer_tag: this.layer,
                    filter, color: this.color, radius_nm: Number(this.radius), radius_unit: "nm", alpha: Number(this.alpha) });
                else {
                    const calculation: Record<string, unknown> = { kind: this.kind, selection: "all",
                        structure_indices: this.source === "calculate" ? indices(this.calcStructures, true) : "current", pbc: this.pbc };
                    if (this.source === "calculate") {
                        calculation.parameters = scientificParameters(this.kind, this.criterion()?.key ?? "", this.scientificDraft());
                        if (this.calcAtomScope !== "all") {
                            if (!this.a?.length) throw new Error("Stage a nonempty selection A for this calculation scope.");
                            calculation.selection = [...this.a];
                            if (this.calcAtomScope === "between") {
                                if (this.kind === "disulfide_candidate") throw new Error("Disulfide candidates support all atoms or within A; choose a supported calculation scope.");
                                const selectedA = new Set(this.a);
                                if (!this.b?.length || this.b.some(atom => selectedA.has(atom))) throw new Error("Stage nonempty disjoint selections A and B for this calculation scope.");
                                calculation.selection_2 = [...this.b];
                            }
                        }
                    }
                    this.busy = ++this.creationRequest;
                    this.emit("create_interaction", { request_id: this.busy, source: this.source, analysis_name: this.source === "stored" ? this.stored : this.name,
                        tag: this.tag, layer_tag: this.layer, filter, calculation, filename: this.filename, file_analysis_name: this.fileAnalysis,
                        assume_aligned: this.aligned, atom_indices: this.source === "file" && this.atomMap ? indices(this.atomMap) : null,
                        structure_indices: this.source === "file" && this.frameMap ? indices(this.frameMap) : null });
                }
            } catch (error) { this.busy = null; this.error = String(error); this.scheduleRender(); }
        });
        submit.disabled = this.busy !== null || !this.loaded || !this.backendAvailable || (!this.editing && this.source === "calculate" && (!this.families.length || !this.criterion())) || (!this.editing && this.source === "file" && !this.aligned) || (!this.editing && this.source === "stored" && !this.stored);
        submit.setAttribute("data-molsysviewer-interaction-create", "true"); form.appendChild(submit);
        if (this.editing) form.appendChild(makeButton("Done editing", () => { this.editing = null; this.tag = this.layer = ""; this.formOpen = false; if (this.formDetails) this.formDetails.open = false; this.scheduleRender(); }));
        this.host.appendChild(makeSectionHeader("Saved sets"));
        if (!this.items.length) this.host.appendChild(note("No interaction sets. Calculate an analysis or load one from H5MSM."));
        for (const item of this.items) {
            const card = box(); card.setAttribute("data-molsysviewer-interaction-set", item.tag);
            card.setAttribute("data-molsysviewer-list-search-text", [item.tag, item.analysis_name, item.layer_tag].filter(Boolean).join(" "));
            append(card, note(`${item.tag} · ${item.analysis_name}`), note(statusText(item)), note(`${item.layer_hidden ? "Hidden by layer" : item.hidden ? "Hidden" : "Visible"} · layer ${item.layer_tag}`));
            const actions = row();
            for (const [text, action] of [["Focus", "focus_interaction"], [item.hidden ? "Show" : "Hide", "toggle_interaction_visibility"], ["Delete", "delete_interaction"]] as const) { const button = makeButton(text, () => this.emit(action, { tag: item.tag })); if (action === "focus_interaction") button.disabled = !item.n_supported; actions.appendChild(button); }
            actions.appendChild(makeButton("Edit", () => this.openObject(item.tag)));
            actions.appendChild(makeButton("Inspect", () => this.inspect(item.tag)));
            if (this.hasAuthority && this.backendAvailable) {
                const open = this.interfaceRequest?.tag === item.tag;
                actions.appendChild(makeButton(open ? "Hide interface report" : "Interface report", () => this.toggleInterface(item.tag)));
                if (this.persistenceAvailable && item.status !== "broken") {
                    const open = this.persistence?.tag === item.tag;
                    actions.appendChild(makeButton(open ? "Hide contact persistence" : "Contact persistence", () => this.togglePersistence(item.tag)));
                    if (this.systemRevision !== undefined) {
                        const comparing = this.comparison?.item.tag === item.tag;
                        actions.appendChild(makeButton(comparing ? "Hide comparison" : "Compare interfaces", () => {
                            if (comparing) {
                                this.comparison = undefined;
                                this.scheduleRender();
                            } else {
                                this.comparison = new InterfaceComparison(item, this.systemRevision!, this.ctx, () => this.scheduleRender());
                                this.comparison.refresh();
                            }
                        }));
                    }
                }
            }
            card.appendChild(actions);
            if (this.filterCopy && this.backendAvailable && item.status !== "broken") {
                card.appendChild(this.filterCopy.rowControls(item.tag, `Copy Python for filter ${item.tag}`));
            }
            if (this.interfaceRequest?.tag === item.tag) card.appendChild(this.renderInterface());
            if (this.comparison?.item.tag === item.tag) {
                const comparison = box();
                comparison.style.fontSize = "12px";
                this.comparison.render(comparison);
                card.appendChild(comparison);
            }
            if (this.persistence?.tag === item.tag) card.appendChild(this.renderPersistence(this.persistence));
            if (this.inspecting === item.tag) {
                if (!this.inspection) card.appendChild(note("Requesting current structure observations…"));
                else {
                    const data = this.inspection; card.appendChild(note(`${data.method} · ${data.total} observations`));
                    this.metadata(card, JSON.stringify(data.parameters));
                    card.appendChild(note(`Calculation scope: ${JSON.stringify(data.evaluation_scope)}`));
                    if (data.limit_reason) card.appendChild(note(data.limit_reason));
                    for (const observation of data.observations) {
                        const detail = box();
                        detail.setAttribute("data-molsysviewer-interaction-observation", String(observation.occurrence_index));
                        detail.appendChild(note(`#${observation.occurrence_index} ${observation.interaction_type} · ${observation.participants.map(p => `${p.role} [${p.atom_indices.join(",")}]`).join(" → ")} · ${Object.entries(observation.measurements).map(([name, value]) => `${name}: ${value ?? "unavailable"} ${data.measure_units[name] ?? ""}`).join("; ")} · evidence ${observation.evidence ?? ""}${observation.image_vectors ? ` · images ${JSON.stringify(observation.image_vectors)}` : ""}`));
                        const actions = row();
                        const identity = { tag: item.tag, frame: data.frame, occurrence_index: observation.occurrence_index,
                            analysis_revision: data.analysis_revision, query_revision: data.query_revision };
                        for (const [label, action] of [["Select participants", "select_interaction_observation"], ["Focus participants", "focus_interaction_observation"]] as const) {
                            const button = makeButton(label, () => this.emit(action, identity));
                            button.setAttribute("data-molsysviewer-interaction-observation-action", action);
                            actions.appendChild(button);
                        }
                        const frames = (offset: number) => this.emit("inspect_interaction_trajectory",
                            { ...identity, offset, request_id: ++this.requestId });
                        actions.appendChild(makeButton("Source frames", () => frames(Math.floor(data.frame / 20) * 20)));
                        detail.appendChild(actions);
                        const timeline = data.timeline;
                        if (timeline?.occurrence_index === observation.occurrence_index) {
                            for (const sample of timeline.rows) {
                                const count = sample.count === null ? "" : ` · ${sample.count} occurrences`;
                                const label = `Frame ${sample.frame} · source ${sample.source_frame ?? "unknown"} · ${sample.status}${count}`;
                                detail.appendChild(makeButton(label, () => {
                                    if (sample.frame === this.frame) this.inspect(item.tag);
                                    else {
                                        this.seekingObservation = { tag: item.tag, frame: sample.frame, name: data.analysis_name,
                                            revision: data.analysis_revision, query: data.query_revision };
                                        this.emit("set_trajectory_frame", { index: sample.frame });
                                    }
                                }));
                            }
                            if (timeline.offset > 0) detail.appendChild(makeButton("Previous frames", () => frames(Math.max(0, timeline.offset - 20))));
                            if (timeline.next_offset !== null) detail.appendChild(makeButton("Next frames", () => frames(timeline.next_offset!)));
                        }
                        card.appendChild(detail);
                    }
                    const pagination = row(); if (data.offset) pagination.appendChild(makeButton("Previous", () => this.inspect(item.tag, Math.max(0, data.offset - 50))));
                    if (data.status !== "inspection-limit" && data.next_offset != null) pagination.appendChild(makeButton("Next", () => this.inspect(item.tag, data.next_offset!))); card.appendChild(pagination);
                }
            } this.host.appendChild(card);
        }
        const stored = document.createElement("details"); this.analysesDetails = stored; stored.setAttribute("data-molsysviewer-interaction-analyses", "true"); stored.open = this.analysesOpen; stored.addEventListener("toggle", () => { if (stored.isConnected) this.analysesOpen = stored.open; }); const summary = document.createElement("summary"); summary.textContent = `Stored analyses (${this.analyses.length})`; stored.appendChild(summary);
        const entries: Array<{ card: HTMLElement; text: string }> = [];
        const status = note(""); status.setAttribute("role", "status");
        const filter = () => {
            let matches = 0;
            for (const entry of entries) {
                const visible = this.analysisSearch.matches(entry.text);
                entry.card.style.display = visible ? "flex" : "none";
                if (visible) matches++;
            }
            status.textContent = `${matches}/${entries.length} analyses match${!matches && entries.length ? " · No matches" : ""}`;
        };
        stored.appendChild(this.analysisSearch.field("Search stored analyses", filter)); stored.appendChild(status);
        for (const analysis of this.analyses) {
            const card = box(); card.appendChild(note(`${analysis.name} · ${analysis.n_occurrences} observations · ${analysis.n_evaluated_structures}/${analysis.n_structures} structures · ${analysis.n_references} visual references`));
            card.setAttribute("data-molsysviewer-stored-analysis", analysis.name);
            entries.push({ card, text: `${analysis.name} ${analysis.method}` });
            card.appendChild(note(analysis.method));
            this.metadata(card, `${JSON.stringify(analysis.parameters)} · ${JSON.stringify(analysis.software)}`);
            const actions = row(); actions.appendChild(makeButton("Use", () => { this.openForm(); this.source = "stored"; this.stored = analysis.name; this.editing = null; this.scheduleRender(); }));
            const remove = makeButton("Delete analysis", () => { this.deletionTarget = analysis.name; this.deletionMessage = ""; this.scheduleRender(); });
            remove.disabled = analysis.n_references > 0 || this.deletionPending !== null || !this.backendAvailable;
            remove.title = analysis.n_references > 0 ? "Remove this analysis's visual sets first." : "Review scientific data deletion.";
            actions.appendChild(remove); card.appendChild(actions);
            if (this.deletionTarget === analysis.name) {
                const confirmation = box(); confirmation.setAttribute("data-molsysviewer-analysis-delete-confirmation", analysis.name);
                confirmation.appendChild(note(`Delete scientific analysis “${analysis.name}”? This cannot be undone and clears all scene Undo/Redo history.`));
                const confirm = makeButton(this.deletionPending ? "Deleting…" : "Confirm deletion", () => {
                    if (this.deletionPending) return;
                    this.deletionPending = studioRequestId("delete-analysis"); this.deletionMessage = "Deleting…";
                    try { this.ctx.onAction("delete_interaction_analysis", { analysis_name: analysis.name, request_id: this.deletionPending }); }
                    catch (error) { this.deletionPending = null; this.deletionMessage = String(error); }
                    this.scheduleRender();
                });
                confirm.disabled = this.deletionPending !== null;
                const cancel = makeButton("Cancel", () => { this.deletionTarget = null; this.deletionMessage = ""; this.scheduleRender(); });
                cancel.disabled = this.deletionPending !== null;
                confirmation.append(confirm, cancel); card.appendChild(confirmation);
            }
            stored.appendChild(card);
        } filter(); this.host.appendChild(stored);
        if (this.deletionMessage) { const status = note(this.deletionMessage); status.setAttribute("role", "status"); this.host.appendChild(status); }
    }
}
