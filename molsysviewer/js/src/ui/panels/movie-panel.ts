import { BasePanel } from "./base-panel";
import { StudioPythonCopy } from "./python-copy";
import type { PanelAction, PanelContext } from "./types";
import type { StudioActionResult } from "./saved-list-tools";
import { makeButton, makeSectionHeader, makeStyledSelect, studioRequestId, workflowHelp } from "./ui-helpers";
import { continuousAppearance } from "../../managers/movie-appearance";

type Key = { time_ms: number; value: any; easing?: string };
type Track = { tag: string; target: { domain: string; tag?: string }; property: string; n_keys: number };
export type MoviePanelState = {
    op: "set_movie_state"; revision: number; version: number | null; duration_ms: number; n_tracks: number;
    system_loaded: boolean; live_available: boolean; busy: string | null; job_id: string | null;
    codec_selection?: number; prepared_cycles?: boolean; prepared_cycles_rates?: number[];
    structural_cycles?: { fps: string; size_px: [number, number]; callouts: boolean } | null;
    progress?: { frames_written?: number; total_frames?: number; time_ms?: number; format?: string; phase?: string } | null;
    last_output?: { path: string; bytes: number; codec?: string; renderer?: string; fps?: number | string } | null; request_id?: string;
    editor?: { offset: number; tracks: Track[]; track: (Track & { keys: Key[]; key_offset: number }) | null;
        representations?: string[]; targets?: Array<{ domain: string; tag?: string }>; target_count?: number };
};

const properties: Record<string, string[]> = {
    camera: ["pose"], structure: ["index"], whole: ["visible", "representation", "color", "alpha"],
    region: ["visible", "representation", "color", "alpha"], shape: ["visible", "color", "alpha"],
    annotation: ["visible", "text"], measurement: ["visible"], interaction: ["visible", "color", "alpha"],
    layer: ["visible"], scene: ["background", "lighting"], section: ["point", "normal"],
};
const labels: Record<string, string> = { pose: "Camera pose", index: "Structure", visible: "Visibility",
    color: "Color", alpha: "Opacity", representation: "Representation", text: "Text", background: "Background", lighting: "Lighting",
    point: "Section anchor", normal: "Section normal" };
const workflowTabs = [["timeline", "Timeline"], ["preview", "Preview"], ["export", "Export"]] as const;
type MovieTab = typeof workflowTabs[number][0];

function note(text: string): HTMLElement {
    const el = document.createElement("p"); el.textContent = text;
    Object.assign(el.style, { fontSize: "11px", lineHeight: "1.5", margin: "4px 0", opacity: "0.8" }); return el;
}
function card(): HTMLDivElement {
    const el = document.createElement("div");
    Object.assign(el.style, { display: "flex", flexDirection: "column", gap: "8px", padding: "10px",
        border: "1px solid rgba(255,255,255,0.12)", borderRadius: "8px", marginBottom: "10px" }); return el;
}

function cyclesRates(state?: MoviePanelState): number[] {
    return state?.prepared_cycles_rates ?? (state?.prepared_cycles ? [2] : []);
}

/** Local forms are drafts; every accepted edit and live operation belongs to Python's Movie manager. */
export class MoviePanel extends BasePanel {
    readonly key = "movie";
    private state?: MoviePanelState;
    private tab: MovieTab = "timeline";
    private readonly workflowId = studioRequestId("movie-workflow");
    private visible = false;
    private request = "";
    private pending: string | null = null;
    private pendingDuration: string | null = null;
    private pendingAction: PanelAction | null = null;
    private draftRevision: number | null = null;
    private message = "";
    private selected = "";
    private offset = 0;
    private keyOffset = 0;
    private tracks: Track[] = [];
    private track: (Track & { keys: Key[]; key_offset: number }) | null = null;
    private duration = "10";
    private durationTouched = false;
    private tag = "";
    private domain = "camera";
    private target = "";
    private property = "pose";
    private at = "0";
    private easing = "linear";
    private value = "0";
    private secondValue = "0.6";
    private thirdValue = "0";
    private shown = true;
    private replace = false;
    private confirmation = "";
    private previewAt = "0";
    private loop = false;
    private path = "movie.mp4";
    private fps = "25";
    private width = "1280";
    private height = "720";
    private overwrite = false;
    private includeOverlays = true;
    private codec = "auto";
    private renderEngine = "molstar";
    private settingsOpen = false;
    private representations: string[] = [];
    private targets: Array<{ domain: string; tag?: string }> = [];

    private readonly pythonCopy?: StudioPythonCopy;

    constructor(private ctx: PanelContext, private hasAuthority = true) {
        super();
        if (hasAuthority) this.pythonCopy = new StudioPythonCopy(ctx, "copy_movie_python", "movie", "Python Movie",
            () => ({ revision: this.state?.revision }));
    }

    override setVisible(visible: boolean): void {
        const opened = visible && !this.visible; this.visible = visible;
        super.setVisible(visible);
        if (opened && this.hasAuthority) this.refresh();
    }
    private refresh(): void {
        this.request = studioRequestId("movie-inspect");
        try {
            this.ctx.onAction("movie_inspect", { request_id: this.request, offset: this.offset,
                key_offset: this.keyOffset, tag: this.selected || undefined });
        } catch (error) {
            this.message = error instanceof Error ? error.message : String(error); this.scheduleRender();
        }
    }
    setState(state: MoviePanelState): void {
        if (this.state && state.revision < this.state.revision) return;
        if (state.editor && state.request_id !== this.request) return;
        const changed = !this.state || state.revision !== this.state.revision;
        if (changed || state.busy) this.pythonCopy?.reset();
        const rates = cyclesRates(state);
        const controlsChanged = !this.state || state.busy !== this.state.busy
            || state.codec_selection !== this.state.codec_selection || rates.join() !== cyclesRates(this.state).join()
            || JSON.stringify(state.structural_cycles) !== JSON.stringify(this.state.structural_cycles);
        if (this.renderEngine === "structural_cycles" ? !state.structural_cycles
            : this.renderEngine !== "molstar" && !rates.includes(Number(this.renderEngine))) this.renderEngine = "molstar";
        this.state = state;
        this.ctx.setBadge(state.version === 2 ? `${state.n_tracks} tracks` : state.version === 1 ? "Legacy" : "Empty");
        if (!this.durationTouched && state.duration_ms) this.duration = String(state.duration_ms / 1000);
        if (state.editor) {
            this.tracks = state.editor.tracks; this.track = state.editor.track;
            this.representations = state.editor.representations ?? []; this.targets = state.editor.targets ?? [];
            if (this.selected && !this.track) {
                this.selected = ""; this.replace = false;
                this.message = "The selected track is no longer present. Your draft is kept.";
            }
        }
        if (changed && !state.editor && this.visible) this.refresh();
        if (changed || controlsChanged || state.editor) this.scheduleRender();
        else this.updateProgress();
    }
    override updateStudioAction(result: StudioActionResult): void {
        if (this.pythonCopy?.update(result)) return;
        if (result.request_id !== this.pending) return;
        this.pending = null;
        this.message = result.ok ? "Completed." : result.error_message || "The Movie operation could not complete.";
        if (result.ok) {
            if (this.pendingDuration === this.duration) this.durationTouched = false;
            if (this.pendingAction && ["movie_start", "movie_set_duration", "movie_clear", "movie_set_key",
                "movie_capture_key", "movie_remove_track", "movie_remove_key"].includes(this.pendingAction)) {
                this.replace = false; this.confirmation = "";
                this.draftRevision = this.durationTouched ? this.state?.revision ?? null : null;
            }
        }
        this.pendingDuration = null; this.pendingAction = null;
        if (this.visible) this.refresh();
        this.scheduleRender();
    }
    private submit(action: PanelAction, details: Record<string, unknown> = {}): void {
        const request_id = studioRequestId(action);
        this.pending = request_id; this.pendingAction = action; this.message = "Working…";
        this.pendingDuration = ["movie_start", "movie_set_duration"].includes(action) ? this.duration : null;
        try {
            this.ctx.onAction(action, { revision: this.state?.revision, ...details, request_id });
        } catch (error) {
            this.pending = null; this.pendingDuration = null; this.pendingAction = null;
            this.message = error instanceof Error ? error.message : String(error);
        }
        this.scheduleRender();
    }
    private markDraft(): void {
        if (this.tab === "timeline" && this.draftRevision === null) this.draftRevision = this.state?.revision ?? null;
    }
    private get staleDraft(): boolean { return this.draftRevision !== null && this.draftRevision !== this.state?.revision; }
    private useKeptDraft(): void {
        this.draftRevision = this.state?.revision ?? null;
        this.message = "Draft kept. Review its targets and timing before saving.";
        this.refresh(); this.scheduleRender();
    }
    private button(label: string, action: () => void, enabled = true): HTMLButtonElement {
        const button = makeButton(label, action);
        button.disabled = !this.hasAuthority || !enabled; return button;
    }
    private field(label: string, key: string, value: string, change: (value: string) => void,
        type = "text", disabled = false): HTMLElement {
        const row = document.createElement("label"); row.textContent = label;
        Object.assign(row.style, { display: "flex", flexDirection: "column", gap: "4px", fontSize: "11px" });
        const input = document.createElement("input"); input.type = type; input.value = value;
        input.disabled = disabled;
        input.setAttribute(`data-molsysviewer-movie-${key}`, "true");
        Object.assign(input.style, { width: "100%", minWidth: "0", boxSizing: "border-box", color: "#f4f4f5",
            background: "rgba(0,0,0,0.28)", border: "1px solid rgba(255,255,255,0.16)", padding: "6px", borderRadius: "5px" });
        if (type === "number") input.step = "any";
        input.addEventListener("input", () => { this.markDraft(); change(input.value); }); row.appendChild(input); return row;
    }
    private check(label: string, checked: boolean, change: (value: boolean) => void): HTMLElement {
        const row = document.createElement("label"), input = document.createElement("input");
        input.type = "checkbox"; input.checked = checked; input.addEventListener("change", () => { this.markDraft(); change(input.checked); });
        row.append(input, document.createTextNode(label)); row.style.fontSize = "11px"; return row;
    }
    private select(label: string, values: Array<string | { value: string; label: string }>, current: string,
        change: (value: string) => void, disabled = false): HTMLElement {
        const row = document.createElement("label"); row.textContent = label;
        Object.assign(row.style, { display: "flex", flexDirection: "column", gap: "4px", fontSize: "11px" });
        const select = makeStyledSelect(values, current, value => { this.markDraft(); change(value); }); select.disabled = disabled;
        select.setAttribute("aria-label", label);
        row.appendChild(select); return row;
    }
    private activateTab(tab: MovieTab, focus = false): void {
        this.tab = tab; this.scheduleRender();
        // BasePanel restores the old active field across a repaint. A keyboard
        // tab change deliberately moves focus to the newly selected tab.
        if (focus) this.host?.querySelector<HTMLButtonElement>(`[data-molsysviewer-movie-tab="${tab}"]`)?.focus();
    }
    protected paint(): void {
        if (!this.host) return;
        this.host.replaceChildren(); this.host.appendChild(makeSectionHeader("Movie · experimental"));
        this.host.appendChild(note("Prepare scene objects first, then record their camera, structure and visual changes. The Movie is included when you save work in Export."));
        if (!this.hasAuthority) {
            this.host.appendChild(note("Movie authoring requires a connected Python session. This exported view has no editing authority.")); return;
        }
        const tabs = document.createElement("div"); tabs.setAttribute("role", "tablist"); tabs.setAttribute("aria-label", "Movie workflow");
        tabs.setAttribute("data-molsysviewer-movie-workflow", "true");
        Object.assign(tabs.style, { display: "flex", gap: "5px", margin: "8px 0" });
        const focusStyle = document.createElement("style");
        focusStyle.textContent = '[data-molsysviewer-movie-workflow] [role="tab"]:focus-visible { outline: 2px solid currentColor; outline-offset: 2px; }';
        this.host.appendChild(focusStyle);
        for (const [index, [value, label]] of workflowTabs.entries()) {
            const button = this.button(label, () => this.activateTab(value, true));
            button.id = `${this.workflowId}-tab-${value}`;
            button.setAttribute("aria-controls", `${this.workflowId}-panel-${value}`);
            button.setAttribute("role", "tab"); button.setAttribute("aria-selected", String(this.tab === value));
            button.tabIndex = this.tab === value ? 0 : -1;
            button.style.boxShadow = this.tab === value ? "inset 0 -2px 0 currentColor" : "none";
            button.addEventListener("keydown", event => {
                const next = event.key === "ArrowRight" ? (index + 1) % workflowTabs.length
                    : event.key === "ArrowLeft" ? (index + workflowTabs.length - 1) % workflowTabs.length
                    : event.key === "Home" ? 0 : event.key === "End" ? workflowTabs.length - 1 : undefined;
                if (next !== undefined) {
                    event.preventDefault(); event.stopPropagation(); this.activateTab(workflowTabs[next][0], true);
                } else if (event.key === "Enter" || event.key === " ") event.stopPropagation();
            });
            button.setAttribute("data-molsysviewer-movie-tab", value); tabs.appendChild(button);
        }
        this.host.appendChild(tabs);
        const status = note(this.message || (this.state ? `${this.state.n_tracks} tracks · ${(this.state.duration_ms / 1000).toFixed(2)} s` : "Reading Movie…"));
        status.setAttribute("role", "status"); status.setAttribute("aria-live", "polite"); this.host.appendChild(status);
        if (this.staleDraft) {
            this.host.appendChild(note("The Movie changed in Python or another window. Your draft is kept; review the updated plan before using it."));
            this.host.appendChild(this.button("Use kept draft", () => this.useKeptDraft(), !this.state?.busy && this.pending === null));
        }
        if (this.state && !this.state.live_available) this.host.appendChild(note("Live Movie actions require a compatible renderer and an integrated async host. Timeline editing remains available; this host has not advertised that live route."));
        if (this.state?.busy) {
            const progress = note(""); progress.setAttribute("data-molsysviewer-movie-progress", "true"); this.host.appendChild(progress);
            if (this.state.job_id) this.host.appendChild(this.button("Cancel operation", () => this.submit("movie_cancel", { job_id: this.state?.job_id })));
            else this.host.appendChild(note("This operation was started from Python."));
        }
        for (const [value] of workflowTabs) {
            const body = document.createElement("div"); body.id = `${this.workflowId}-panel-${value}`;
            body.setAttribute("role", "tabpanel"); body.setAttribute("aria-labelledby", `${this.workflowId}-tab-${value}`);
            body.hidden = this.tab !== value;
            this.host.appendChild(body);
            if (body.hidden) continue;
            if (value === "timeline") this.timeline(body);
            else if (value === "preview") this.preview(body);
            else this.export(body);
        }
        this.updateProgress();
    }
    private updateProgress(): void {
        const el = this.host?.querySelector('[data-molsysviewer-movie-progress]');
        if (el) el.textContent = this.state?.progress
            ? this.state.progress.format === "html" ? "Saving offline presentation…"
                : `Exporting frame ${this.state.progress.frames_written} of ${this.state.progress.total_frames}`
            : this.state?.busy === "movie_play" ? "Preview is running. Pause to inspect the last drawn moment." : "Waiting for the operation to finish…";
    }
    private get editable(): boolean { return !!this.state && !this.state.busy && this.pending === null && !this.staleDraft; }
    private timeline(parent: HTMLElement): void {
        const setup = card();
        if (this.pythonCopy && this.state?.version && !this.state.busy) {
            parent.appendChild(this.pythonCopy.rowControls("timeline", "Copy Python for saved Movie plan"));
        }
        setup.appendChild(this.field("Duration (seconds)", "duration", this.duration, value => { this.duration = value; this.durationTouched = true; }, "number"));
        if (this.state?.version !== 2 || this.confirmation === "new") {
            if (this.state?.version === 1) setup.appendChild(note("A legacy Movie is loaded. Reviewed migration remains available in Python; starting here replaces that plan."));
            const replacing = this.state?.version != null;
            setup.appendChild(this.button(replacing ? "Confirm new Movie from this canvas" : "Capture initial scene", () => this.submit("movie_start",
                { duration_ms: Number(this.duration) * 1000, confirmed: replacing && this.confirmation === "new" }), this.editable && !!this.state?.system_loaded && !!this.state?.live_available && (!replacing || this.confirmation === "new")));
            if (replacing && this.confirmation !== "new") setup.appendChild(this.button("Start a new Movie…", () => { this.confirmation = "new"; this.scheduleRender(); }, this.editable));
            if (this.confirmation === "new") setup.appendChild(this.button("Keep current Movie", () => { this.confirmation = ""; this.scheduleRender(); }));
            parent.appendChild(setup); return;
        }
        setup.appendChild(this.button("Set duration", () => this.submit("movie_set_duration", { duration_ms: Number(this.duration) * 1000 }), this.editable));
        setup.appendChild(this.button("New Movie…", () => { this.confirmation = "new"; this.scheduleRender(); }, this.editable));
        setup.appendChild(this.button(this.confirmation === "clear" ? "Confirm remove Movie plan" : "Remove Movie plan…", () => {
            if (this.confirmation === "clear") this.submit("movie_clear", { confirmed: true });
            else { this.confirmation = "clear"; this.scheduleRender(); }
        }, this.editable));
        const settings = document.createElement("details"), summary = document.createElement("summary");
        settings.open = this.settingsOpen; summary.textContent = `Movie settings · ${this.state!.duration_ms / 1000} s`;
        settings.append(summary, setup); settings.addEventListener("toggle", () => { this.settingsOpen = settings.open; });
        parent.appendChild(settings);
        const list = card(); list.appendChild(makeSectionHeader("Tracks"));
        list.appendChild(this.button("New track", () => {
            this.selected = ""; this.track = null; this.tag = ""; this.domain = "camera"; this.property = "pose";
            this.target = ""; this.at = "0"; this.replace = false;
            this.draftRevision = this.state?.revision ?? null;
            this.scheduleRender();
        }, this.editable));
        for (const track of this.tracks) {
            const button = this.button(`${track.tag} · ${labels[track.property] ?? track.property} · ${track.n_keys} keys`, () => {
                this.selected = track.tag; this.tag = track.tag; this.domain = track.target.domain;
                this.target = track.target.tag ?? ""; this.property = track.property; this.keyOffset = 0; this.track = null;
                this.defaultValue();
                this.draftRevision = this.state?.revision ?? null;
                this.replace = false; this.refresh();
            }); button.setAttribute("data-molsysviewer-movie-track", track.tag); list.appendChild(button);
        }
        if (this.offset > 0) list.appendChild(this.button("Previous tracks", () => { this.offset = Math.max(0, this.offset - 20); this.refresh(); }));
        if (this.offset + this.tracks.length < this.state!.n_tracks) list.appendChild(this.button("Next tracks", () => { this.offset += 20; this.refresh(); }));
        if (this.state!.n_tracks) parent.appendChild(list);
        this.editor(parent);
    }
    private editor(parent: HTMLElement): void {
        const form = card(); form.appendChild(makeSectionHeader(this.selected ? "Edit track" : "New track"));
        form.appendChild(this.field("Track name", "track-name", this.tag, value => { this.tag = value; }, "text", !!this.selected));
        form.appendChild(this.select("Target", Object.keys(properties), this.domain, value => {
            this.domain = value; this.property = properties[value][0]; this.defaultValue(); this.scheduleRender();
        }, !!this.selected));
        if (!["camera", "structure", "whole", "scene"].includes(this.domain)) {
            const field = this.field("Object name in the initial scene", "target", this.target, value => { this.target = value; }, "text", !!this.selected);
            const input = field.querySelector("input")!, choices = document.createElement("datalist");
            choices.id = studioRequestId("movie-targets"); input.setAttribute("list", choices.id);
            for (const target of this.targets.filter(target => target.domain === this.domain)) {
                const option = document.createElement("option"); option.value = target.tag ?? ""; choices.appendChild(option);
            }
            field.appendChild(choices); form.appendChild(field);
        }
        form.appendChild(this.select("Property", properties[this.domain].map(value => ({ value, label: labels[value] })), this.property,
            value => { this.property = value; this.defaultValue(); this.scheduleRender(); }, !!this.selected));
        form.appendChild(this.field("Key time (seconds)", "key-time", this.at, value => { this.at = value; }, "number"));
        const anchor = this.property === "point";
        const sectionVector = anchor || this.property === "normal";
        if (this.property === "pose" || continuousAppearance.has(this.property)) {
            form.appendChild(this.select("Transition to next key", ["linear", "ease-in", "ease-out", "ease-in-out"], this.easing, value => { this.easing = value; }));
        } else form.appendChild(note("This property changes at the saved key time; it is held between keys."));
        if (this.property === "visible") form.appendChild(this.check("Visible", this.shown, value => { this.shown = value; }));
        else if (this.property === "representation") form.appendChild(this.select("Representation", this.representations, this.value, value => { this.value = value; }));
        else if (sectionVector) {
            form.append(
                this.field(anchor ? "Anchor X (nm)" : "Normal X", "value", this.value, value => { this.value = value; }, "number"),
                this.field(anchor ? "Anchor Y (nm)" : "Normal Y", anchor ? "anchor-y" : "normal-y",
                    this.secondValue, value => { this.secondValue = value; }, "number"),
                this.field(anchor ? "Anchor Z (nm)" : "Normal Z", anchor ? "anchor-z" : "normal-z",
                    this.thirdValue, value => { this.thirdValue = value; }, "number"),
            );
        } else if (this.property !== "pose") {
            form.appendChild(this.field(this.property === "lighting" ? "Ambient intensity (0–1)" : labels[this.property], "value", this.value,
                value => { this.value = value; }, ["index", "alpha", "lighting"].includes(this.property) ? "number" : ["color", "background"].includes(this.property) ? "color" : "text"));
            if (this.property === "lighting") form.appendChild(this.field("Diffuse intensity (0–1)", "diffuse", this.secondValue, value => { this.secondValue = value; }, "number"));
        }
        if (this.domain === "shape" && this.property !== "visible") form.appendChild(note("Shape material tracks currently support spheres."));
        form.appendChild(this.check("Replace a key at the same time", this.replace, value => { this.replace = value; }));
        form.appendChild(this.button(this.property === "pose" ? "Capture this camera as key" : "Save key", () => {
            const target = { domain: this.domain, ...(!["camera", "structure", "whole", "scene"].includes(this.domain) ? { tag: this.target } : {}) };
            const value = this.property === "visible" ? this.shown : ["index", "alpha"].includes(this.property) ? Number(this.value)
                : ["color", "background"].includes(this.property) ? Number.parseInt(this.value.slice(1), 16)
                : this.property === "lighting" ? { ambient: Number(this.value), diffuse: Number(this.secondValue) }
                : sectionVector ? [this.value, this.secondValue, this.thirdValue].map(field => field.trim() === "" ? null : Number(field))
                : this.value;
            this.submit(this.property === "pose" ? "movie_capture_key" : "movie_set_key", { tag: this.tag, target,
                property: this.property, time_ms: Number(this.at) * 1000, easing: this.easing, value, replace: this.replace });
        }, this.editable && (this.property !== "pose" || !!this.state?.live_available)));
        if (this.track) {
            form.appendChild(makeSectionHeader("Saved keys"));
            for (const key of this.track.keys) {
                const row = document.createElement("div"), seconds = String(key.time_ms / 1000);
                row.setAttribute("data-molsysviewer-movie-key", String(key.time_ms));
                const edit = this.button(`Edit ${seconds} s`, () => {
                    this.markDraft();
                    this.at = String(key.time_ms / 1000); this.easing = key.easing ?? "linear"; this.replace = true;
                    this.shown = !!key.value;
                    this.value = ["color", "background"].includes(this.property) ? `#${Number(key.value).toString(16).padStart(6, "0")}`
                        : this.property === "lighting" ? String(key.value.ambient) : sectionVector ? String(key.value[0]) : String(key.value);
                    if (this.property === "lighting") this.secondValue = String(key.value.diffuse);
                    if (sectionVector) {
                        this.secondValue = String(key.value[1]); this.thirdValue = String(key.value[2]);
                    }
                    this.scheduleRender();
                });
                edit.setAttribute("data-molsysviewer-movie-edit-key", String(key.time_ms));
                edit.setAttribute("aria-label", `Edit ${this.selected} key at ${seconds} seconds (${key.time_ms} ms)`);
                row.appendChild(edit);
                if (this.track.n_keys > 1) {
                    const remove = this.button(`Remove ${seconds} s`, () => this.submit("movie_remove_key", { tag: this.selected, time_ms: key.time_ms }), this.editable);
                    remove.setAttribute("data-molsysviewer-movie-remove-key", String(key.time_ms));
                    remove.setAttribute("aria-label", `Remove ${this.selected} key at ${seconds} seconds (${key.time_ms} ms)`);
                    row.appendChild(remove);
                }
                form.appendChild(row);
            }
            if (this.keyOffset > 0) form.appendChild(this.button("Previous keys", () => { this.keyOffset = Math.max(0, this.keyOffset - 100); this.refresh(); }));
            if (this.keyOffset + this.track.keys.length < this.track.n_keys) form.appendChild(this.button("Next keys", () => { this.keyOffset += 100; this.refresh(); }));
            form.appendChild(this.button(this.confirmation === "track" ? "Confirm remove track" : "Remove track…", () => {
                if (this.confirmation === "track") this.submit("movie_remove_track", { tag: this.selected, confirmed: true });
                else { this.confirmation = "track"; this.scheduleRender(); }
            }, this.editable));
        }
        form.appendChild(workflowHelp("movie", ["Prepare regions, interactions and labels before recording the initial scene.",
            "For a camera move, add a key, rotate or zoom the canvas, then capture another camera key at a later time.",
            "Time and duration are shown in seconds; the Python Movie API stores milliseconds. Edits do not move the scene until preview or seek."]));
        parent.appendChild(form);
    }
    private preview(parent: HTMLElement): void {
        const root = card(), enabled = this.state?.version === 2 && this.state.live_available;
        root.appendChild(this.field("Movie time (seconds)", "preview-time", this.previewAt, value => { this.previewAt = value; }, "number"));
        const slider = document.createElement("input"); slider.type = "range"; slider.min = "0";
        slider.max = String((this.state?.duration_ms ?? 0) / 1000); slider.step = "0.01"; slider.value = this.previewAt;
        slider.setAttribute("aria-label", "Movie time"); slider.addEventListener("input", () => {
            this.previewAt = slider.value;
            const input = this.host?.querySelector<HTMLInputElement>('[data-molsysviewer-movie-preview-time]');
            if (input) input.value = this.previewAt;
        });
        root.appendChild(slider);
        root.appendChild(this.button("Go to time", () => this.submit("movie_seek", { time_ms: Number(this.previewAt) * 1000 }), enabled && this.editable));
        root.appendChild(this.check("Loop preview", this.loop, value => { this.loop = value; }));
        root.appendChild(this.button("Play", () => this.submit("movie_play", { time_ms: Number(this.previewAt) * 1000, loop: this.loop }), enabled && this.editable));
        root.appendChild(this.button("Pause", () => this.submit("movie_pause"), this.state?.busy === "movie_play"));
        root.appendChild(this.button(this.confirmation === "reset" ? "Confirm restore initial scene" : "Restore initial scene…", () => {
            if (this.confirmation === "reset") this.submit("movie_reset", { confirmed: true });
            else { this.confirmation = "reset"; this.scheduleRender(); }
        }, enabled && this.editable));
        root.appendChild(note("Restoring the initial scene replaces current scene objects with the recorded baseline. The molecular system and scientific analyses are preserved."));
        parent.appendChild(root);
    }
    private export(parent: HTMLElement): void {
        const root = card();
        const rates = cyclesRates(this.state);
        const configured = this.state?.structural_cycles;
        const structural = this.renderEngine === "structural_cycles" ? configured : null;
        if (rates.length || configured) {
            root.appendChild(this.select("Render engine", [
                { value: "molstar", label: "Mol*" },
                ...(configured ? [{ value: "structural_cycles", label: `Blender Cycles · structural · ${configured.fps} fps` }] : []),
                ...rates.map(rate => ({ value: String(rate), label: `Blender Cycles · ${rate} fps` })),
            ], this.renderEngine, value => {
                this.renderEngine = value;
                this.scheduleRender();
            }, !this.editable));
        }
        if (this.renderEngine !== "molstar") {
            root.appendChild(this.field("Cycles MP4 path in Python session", "path", this.path, value => { this.path = value; }));
            root.appendChild(note(structural
                ? `${structural.size_px.join(" × ")} · CPU · ${structural.fps} fps${structural.callouts ? " · Atom callouts" : ""}`
                : "1024 × 576 · CPU. Includes the saved scientific overlays."));
            root.appendChild(this.check("Allow replacing an existing output file", this.overwrite, value => { this.overwrite = value; }));
            root.appendChild(this.button("Render Cycles Movie", () => this.submit("movie_export", {
                ...(structural ? { renderer: "structural_cycles" } : { renderer: "prepared_cycles", fps: Number(this.renderEngine) }),
                path: this.path, overwrite: this.overwrite,
            }), this.editable));
            this.showExportResult(root);
            parent.appendChild(root);
            return;
        }
        root.appendChild(this.field("Output path in Python session (.mp4, .webm, .zip or .html)", "path", this.path, value => { this.path = value; }));
        root.appendChild(this.field("Frames per second", "fps", this.fps, value => { this.fps = value; }));
        root.appendChild(this.field("Width (pixels)", "width", this.width, value => { this.width = value; }, "number"));
        root.appendChild(this.field("Height (pixels)", "height", this.height, value => { this.height = value; }, "number"));
        if (this.state?.codec_selection === 1) {
            const advanced = document.createElement("details"), summary = document.createElement("summary");
            summary.textContent = "Video codec";
            advanced.appendChild(summary);
            advanced.appendChild(this.select("Video codec", [
                { value: "auto", label: "Automatic (recommended)" },
                { value: "h264", label: "H.264 · MP4" },
                { value: "vp9", label: "VP9 · WebM" },
                { value: "av1", label: "AV1 · WebM" },
            ], this.codec, value => { this.codec = value; }));
            advanced.appendChild(note("Automatic prefers VP9 for WebM and uses AV1 when VP9 is unavailable. An explicit choice requires that codec. Choose Automatic for PNG or HTML."));
            root.appendChild(advanced);
        }
        root.appendChild(this.check("Allow replacing an existing output file", this.overwrite, value => { this.overwrite = value; }));
        root.appendChild(this.check("Include visible plots and legends", this.includeOverlays, value => { this.includeOverlays = value; }));
        root.appendChild(note("Native labels are included. For media, expand plot cards inside the canvas and keep their layout and opacity fixed during export. Unavailable or changing overlays stop export without replacing the file. Output is written in the Python session, including when that session runs remotely."));
        root.appendChild(note("HTML is an offline interactive presentation with Play, Pause and Seek. It uses the same recipe without a Python session; frame rate and image sampling do not apply. Static regions are required."));
        root.appendChild(this.button("Export Movie", () => this.submit("movie_export", this.exportOptions()), this.editable && this.state?.version === 2 && !!this.state?.live_available));
        this.showExportResult(root);
        parent.appendChild(root);
    }
    private showExportResult(root: HTMLElement): void {
        if (this.state?.last_output) {
            const result = this.state.last_output;
            const names: Record<string, string> = { h264: "H.264", vp9: "VP9", av1: "AV1" };
            const codec = names[result.codec ?? ""];
            root.appendChild(note([`Saved ${result.path}`, `${result.bytes} bytes`, codec,
                result.fps === undefined ? undefined : `${result.fps} fps`, result.renderer].filter(Boolean).join(" · ")));
        }
    }
    private exportOptions(): Record<string, unknown> {
        return { path: this.path, fps: this.fps, width_px: Number(this.width), height_px: Number(this.height),
            overwrite: this.overwrite, include_overlays: this.includeOverlays,
            ...(this.state?.codec_selection === 1 ? { codec: this.codec } : {}) };
    }
    private defaultValue(): void {
        if (this.property !== "pose" && !continuousAppearance.has(this.property)) this.easing = "linear";
        this.value = this.property === "representation" ? "ball-and-stick" : ["color", "background"].includes(this.property)
            ? "#34d399" : this.property === "text" ? "" : this.property === "alpha" ? "1" : this.property === "lighting" ? "0.4" : "0";
        this.secondValue = this.property === "lighting" ? "0.6" : "0";
        this.thirdValue = this.property === "normal" ? "1" : "0";
    }
}
