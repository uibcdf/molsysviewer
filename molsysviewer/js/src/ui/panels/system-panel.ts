import { Structure } from "molstar/lib/mol-model/structure";
import {
    ActiveSelectionPayload,
    GroupSelectionItem,
    buildGroupItemsFromStructure,
} from "../../managers/active-selection";
import { AddLabelMessage } from "../../messages/viewer-messages";
import { ContextMenuTarget, displayChain } from "../context-menu";
import { GroupStrip } from "../group-strip";
import { projectGroupMarks, type GroupMarks } from "../group-strip-marks";
import type { MeasurementSummary } from "../../messages/measurement-projection";
import type {
    OnAnnotationContext,
    OnContext,
    OnFocus,
    OnHover,
    OnInteraction,
    OnSelect,
    RegionSummary,
} from "../group-panel";
import { PanelContext, StudioPanel } from "./types";
import { makeButton } from "./ui-helpers";

function sameAtoms(a?: number[], b?: number[]): boolean {
    return a === b || (!!a && !!b && a.length === b.length && a.every((atom, i) => atom === b[i]));
}

const CHAIN_STRIP_WIDTH = 144;
// Keep ordinary small systems synchronous, with their original strip widths.
const EAGER_CHAIN_LIMIT = 6;

/** Interaction callbacks the System strips need, threaded from the controller. */
export interface SystemPanelCallbacks {
    onSelect: OnSelect;
    onInteraction: OnInteraction;
    onFocus: OnFocus;
    onHover: OnHover;
    onContext: OnContext;
    onAnnotationContext: OnAnnotationContext;
    atomColor?: (index: number) => number | undefined;
    /**
     * Reports hierarchy availability even when the strips are still hidden.
     * The host owns panel-level visibility.
     */
    onRebuilt: (naturalVisible: boolean) => void;
    onLoad?: () => void;
}

/**
 * Studio -> System subpanel.
 *
 * Owns the per-chain GroupStrip persistent widgets, the modifier legend,
 * and the annotation overlays that live on the
 * strips. It manages the strip lifecycle (build/prune/collapse-state) and
 * propagates selection / context-target / annotations to them. Panel-level
 * visibility stays with the host, reached through the onRebuilt callback.
 */
export class SystemPanel implements StudioPanel {
    readonly key = "system";
    private host: HTMLElement | null = null;
    private stripsRow: HTMLDivElement | null = null;
    private emptyState: HTMLDivElement | null = null;
    private inspector: HTMLDivElement | null = null;
    /** Hierarchy relayed from a host, used only when this endpoint has none. */
    private relayedItems: GroupSelectionItem[] | null = null;

    private readonly strips = new Map<string, GroupStrip>();
    private readonly pendingStrips = new Map<Element, { chain: string; strip: GroupStrip }>();
    private stripObserver?: IntersectionObserver;
    private marks = new Map<GroupSelectionItem, GroupMarks>();
    private groups: GroupSelectionItem[] = [];
    private readonly groupsByChain = new Map<string, GroupSelectionItem[]>();
    private visible = false;
    private regions: RegionSummary[] = [];
    private measurements: MeasurementSummary[] = [];
    private structure?: Structure;
    private activeColorScheme: "neutral" | "physicochemical" = "neutral";
    private currentContextTarget: ContextMenuTarget | null = null;
    private readonly annotationMessages: AddLabelMessage[] = [];
    private readonly collapseStateByChain = new Map<string, { molecules: number[]; components: string[] }>();
    // A chrome refresh must not rebuild a residue hierarchy that has not changed.
    // The rows remain O(residues), but their DOM is reconciled on structure changes only.
    private structureNeedsReconcile = true;
    private currentSelection: ActiveSelectionPayload = {
        event: "interaction_active_selection_changed",
        source_kind: "empty",
        target_level: "none",
        element_level: "none",
        items: [],
        atom_indices: [],
        group_indices: [],
        component_indices: [],
        chain_indices: [],
        molecule_indices: [],
        entity_indices: [],
        count_atoms: 0,
        count_groups: 0,
        count_shapes: 0,
        count_annotations: 0,
    };

    constructor(
        private readonly ctx: PanelContext,
        private readonly callbacks: SystemPanelCallbacks,
        private readonly hasAuthority = true,
    ) {}

    setVisible(visible: boolean): void {
        if (this.visible === visible) return;
        this.visible = visible;
        if (!visible) {
            this.stopObservingStrips();
            return;
        }
        this.reconcileStrips();
        this.showVisibleStrips();
    }

    setColorScheme(scheme: "neutral" | "physicochemical"): void {
        if (this.activeColorScheme === scheme) return;
        this.activeColorScheme = scheme;
        for (const strip of this.strips.values()) {
            strip.setColorScheme(scheme);
        }
    }

    mount(host: HTMLElement): void {
        this.host = host;
        Object.assign(host.style, {
            flexDirection: "column",
            overflowX: "hidden",
            overflowY: "hidden",
            gap: "6px",
        });
        host.appendChild(this.makeSystemHeader());
        this.inspector = document.createElement("div");
        this.inspector.setAttribute("data-molsysviewer-context-inspector", "true");
        this.inspector.style.display = "none";
        host.appendChild(this.inspector);
        if (this.hasAuthority) {
            this.emptyState = document.createElement("div");
            this.emptyState.setAttribute("data-molsysviewer-system-empty", "true");
            this.emptyState.textContent = "No molecular system is loaded. ";
            this.emptyState.appendChild(makeButton("Load systems", () => this.callbacks.onLoad?.()));
            host.appendChild(this.emptyState);
        }
        this.stripsRow = document.createElement("div");
        Object.assign(this.stripsRow.style, {
            display: "flex",
            flexDirection: "row",
            flex: "1 1 0",
            minHeight: "0",
            overflowX: "auto",
            overflowY: "hidden",
            paddingBottom: "8px",
        });
        host.appendChild(this.stripsRow);
    }

    // ── Domain state pushed from the host ──────────────────────

    setStructure(structure: Structure | undefined): void {
        if (this.structure === structure) return;
        this.structure = structure;
        this.relayedItems = null;
        if (!structure) this.annotationMessages.length = 0;
        this.refreshHierarchy();
    }

    /**
     * Render from a hierarchy derived elsewhere, for an endpoint that has no
     * structure of its own — the popped-out Studio window.
     *
     * Strips use the same source atom indices in local and relayed views.
     * Only the controller with a molecular canvas resolves current-frame loci.
     */
    setHierarchyItems(items: GroupSelectionItem[]): void {
        if (this.structure) return; // a real structure always wins over a relay
        this.relayedItems = Array.isArray(items) ? items : [];
        this.refreshHierarchy();
    }

    updateSelection(selection: ActiveSelectionPayload): void {
        this.currentSelection = selection;
        for (const strip of this.strips.values()) {
            strip.updateSelection(selection);
        }
        if (this.visible) this.revealSelectedChain();
    }

    setRegions(items: RegionSummary[]): void {
        if (items.length === this.regions.length && items.every((item, i) => {
            const old = this.regions[i];
            return old.tag === item.tag && old.hidden === item.hidden && old.enabled === item.enabled
                && sameAtoms(old.atom_indices, item.atom_indices);
        })) return;
        this.regions = items;
        this.refreshMarks();
    }

    setMeasurements(items: MeasurementSummary[]): void {
        if (items.length === this.measurements.length && items.every((item, i) => {
            const old = this.measurements[i];
            return old.tag === item.tag && old.hidden === item.hidden && old.broken === item.broken
                && sameAtoms(old.atomIndices, item.atomIndices);
        })) return;
        this.measurements = items;
        this.refreshMarks();
    }

    private refreshMarks(): void {
        if (this.strips.size === 0 && this.pendingStrips.size === 0) return;
        this.marks = projectGroupMarks(this.groups, this.regions, this.measurements);
        for (const strip of this.strips.values()) strip.setMarks(this.marks);
    }

    updateContextTarget(target: ContextMenuTarget | null): void {
        this.currentContextTarget = target;
        for (const strip of this.strips.values()) {
            strip.updateContextTarget(target);
        }
    }

    /** A read-only target snapshot, independent from the active selection. */
    inspectTarget(target: ContextMenuTarget, frame?: number): void {
        if (!this.inspector || target.kind !== "structure") return;
        this.inspector.replaceChildren();
        Object.assign(this.inspector.style, { display: "block", padding: "8px", borderRadius: "8px", background: "rgba(0,0,0,0.18)", fontSize: "12px" });
        const heading = document.createElement("strong"); heading.textContent = "Context target";
        this.inspector.appendChild(heading);
        const entries: [string, string | number | undefined][] = [
            ["Group", target.group_name ?? target.metadata?.group_name],
            ["Group ID", target.metadata?.group_id], ["Chain", displayChain(target)],
            ["Pointed atom", target.atom_index === undefined ? undefined : target.metadata?.atom_name],
            ["Atom index", target.atom_index], ["Source", target.source_label],
            ["Target atoms", target.atom_indices.length], ["Structure index", frame],
        ];
        for (const [label, value] of entries) {
            if (value === undefined) continue;
            const row = document.createElement("div"); row.textContent = `${label}: ${value}`;
            this.inspector.appendChild(row);
        }
        const close = document.createElement("button"); close.type = "button"; close.textContent = "Close inspection";
        close.addEventListener("click", () => this.clearInspection()); this.inspector.appendChild(close);
    }

    clearInspection(): void { if (this.inspector) { this.inspector.replaceChildren(); this.inspector.style.display = "none"; } }

    addLabelOverlay(msg: AddLabelMessage): void {
        this.annotationMessages.push(msg);
        for (const strip of this.strips.values()) {
            strip.addLabelOverlay(msg);
        }
    }

    clearAnnotationOverlays(): void {
        this.annotationMessages.length = 0;
        for (const strip of this.strips.values()) {
            strip.clearAnnotationOverlays();
        }
    }

    clearAnnotationOverlaysByTag(tag?: string): void {
        if (!tag) {
            this.clearAnnotationOverlays();
            return;
        }
        for (let index = this.annotationMessages.length - 1; index >= 0; index--) {
            if (this.annotationMessages[index].tag === tag || this.annotationMessages[index].options?.tag === tag) {
                this.annotationMessages.splice(index, 1);
            }
        }
        for (const strip of this.strips.values()) {
            strip.clearAnnotationOverlaysByTag(tag);
        }
    }

    retagAnnotationOverlays(oldTag: string, newTag: string): void {
        for (const message of this.annotationMessages) {
            if (message.tag === oldTag) message.tag = newTag;
            if (message.options?.tag === oldTag) message.options.tag = newTag;
        }
        for (const strip of this.strips.values()) {
            strip.retagAnnotationOverlays(oldTag, newTag);
        }
    }

    captureCollapseState(): void {
        for (const [chain, strip] of this.strips.entries()) {
            this.collapseStateByChain.set(chain, strip.getCollapseState());
        }
    }

    dispose(): void {
        this.captureCollapseState();
        this.clearPendingStrips();
        for (const strip of this.strips.values()) strip.dispose();
        this.strips.clear();
        this.groups = [];
        this.groupsByChain.clear();
        this.marks.clear();
        this.regions = [];
        this.measurements = [];
    }

    // ── Strip lifecycle ────────────────────────────────────────

    /** Refresh the visible strips and report whether System has a hierarchy. */
    rebuild(): void {
        if (!this.stripsRow) return;
        if (this.emptyState) this.emptyState.style.display = this.structure?.units.length || this.relayedItems?.length ? "none" : "";
        this.reconcileStrips();
        this.callbacks.onRebuilt(this.groupsByChain.size > 0);
    }

    private refreshHierarchy(): void {
        // Derive locally when there is a structure; otherwise use what the host
        // relayed. Never both, so there is only ever one producer of this shape.
        this.groups = this.structure
            ? buildGroupItemsFromStructure(this.structure)
            : (this.relayedItems ?? []);
        this.groupsByChain.clear();
        for (const item of this.groups) {
            const chain = item.chain_name ?? "?";
            if (!this.groupsByChain.has(chain)) this.groupsByChain.set(chain, []);
            this.groupsByChain.get(chain)!.push(item);
        }

        this.clearPendingStrips();
        if (!this.visible) {
            this.captureCollapseState();
            for (const strip of this.strips.values()) strip.dispose();
            this.strips.clear();
        }
        this.structureNeedsReconcile = true;
        const chains = this.groupsByChain.size;
        this.ctx.setBadge(chains > 0 ? `${chains} chain${chains === 1 ? "" : "s"}, ${this.groups.length} groups`
            : "Molecular Hierarchy & Sequence");
        this.rebuild();
    }

    private reconcileStrips(): void {
        if (!this.visible || !this.stripsRow || !this.structureNeedsReconcile) return;
        this.captureCollapseState();
        for (const [chain, strip] of this.strips.entries()) {
            if (!this.groupsByChain.has(chain)) {
                strip.dispose();
                this.strips.delete(chain);
            }
        }

        const lazy = this.groupsByChain.size > EAGER_CHAIN_LIMIT && typeof IntersectionObserver !== "undefined";
        this.marks = projectGroupMarks(this.groups, this.regions, this.measurements);
        let index = 0;
        for (const [chain, items] of this.groupsByChain) {
            let strip = this.strips.get(chain);
            if (!strip) {
                strip = new GroupStrip(
                    this.stripsRow,
                    chain,
                    this.callbacks.onSelect,
                    this.callbacks.onInteraction,
                    this.callbacks.onFocus,
                    this.callbacks.onHover,
                    this.callbacks.onContext,
                    this.callbacks.onAnnotationContext,
                    this.callbacks.atomColor,
                );
            }
            strip.setChainTitle(displayChain(items[0]) ?? chain);
            const element = strip.element;
            const current = this.stripsRow.children[index++];
            if (current !== element) this.stripsRow.insertBefore(element, current ?? null);
            strip.setWidth(lazy ? CHAIN_STRIP_WIDTH : undefined);
            if (lazy && !this.strips.has(chain)) {
                strip.defer(() => this.mountPendingStrip(element));
                this.pendingStrips.set(element, { chain, strip });
            } else {
                this.strips.set(chain, strip);
                this.setStripData(strip, chain, items, !lazy);
            }
        }
        this.structureNeedsReconcile = false;
        this.revealSelectedChain();
        this.showVisibleStrips();
    }

    private setStripData(strip: GroupStrip, chain: string, items: GroupSelectionItem[], revealSelection: boolean): void {
        strip.setData(items, {
            colorScheme: this.activeColorScheme,
            collapse: this.collapseStateByChain.get(chain),
            selection: this.currentSelection,
            contextTarget: this.currentContextTarget,
            labels: this.annotationMessages,
            marks: this.marks,
        }, revealSelection);
    }

    private revealSelectedChain(): void {
        if (this.pendingStrips.size === 0) return;
        const selected = this.currentSelection.items.find(item => item.source_kind === "element"
            && (item.element_level === "group" || item.element_level === "chain"));
        if (!selected || selected.source_kind !== "element") return;
        for (const [element, { chain }] of this.pendingStrips) {
            if (chain !== (selected.chain_name ?? "?")) continue;
            this.mountPendingStrip(element, true);
            break;
        }
    }

    private mountPendingStrip(element: Element, revealSelection = false): void {
        const pending = this.pendingStrips.get(element);
        if (!pending || !this.visible) return;
        const { chain, strip } = pending;
        this.pendingStrips.delete(element);
        this.stripObserver?.unobserve(element);
        this.strips.set(chain, strip);
        this.setStripData(strip, chain, this.groupsByChain.get(chain)!, revealSelection);
    }

    private showVisibleStrips(): void {
        if (!this.stripsRow || this.pendingStrips.size === 0 || this.stripObserver) return;
        const row = this.stripsRow;
        const bounds = row.getBoundingClientRect();
        // Read all bounds together before mounting any residue controls.
        const visible = [...this.pendingStrips.keys()].filter(element => {
            const { left, right } = element.getBoundingClientRect();
            return left < bounds.right && right > bounds.left;
        });
        for (const element of visible) this.mountPendingStrip(element);
        if (this.pendingStrips.size === 0) return;
        const observer = new IntersectionObserver(entries => {
            if (this.stripObserver !== observer) return;
            for (const entry of entries) if (entry.isIntersecting) this.mountPendingStrip(entry.target);
        }, { root: row });
        this.stripObserver = observer;
        for (const element of this.pendingStrips.keys()) observer.observe(element);
    }

    private stopObservingStrips(): void {
        this.stripObserver?.disconnect();
        this.stripObserver = undefined;
    }

    private clearPendingStrips(): void {
        this.stopObservingStrips();
        for (const { strip } of this.pendingStrips.values()) strip.dispose();
        this.pendingStrips.clear();
    }

    // ── Header / color-scheme menu ─────────────────────────────

    private makeSystemHeader(): HTMLDivElement {
        const header = document.createElement("div");
        Object.assign(header.style, {
            display: "flex",
            flexDirection: "row",
            justifyContent: "space-between",
            alignItems: "center",
            position: "relative",
            width: "100%",
            flex: "0 0 auto",
            gap: "8px",
        });
        header.appendChild(this.makeModifierLegend());
        return header;
    }

    private makeModifierLegend(): HTMLDivElement {
        const legend = document.createElement("div");
        legend.setAttribute("data-molsysviewer-selection-modifier-legend", "true");
        Object.assign(legend.style, {
            display: "flex",
            flexWrap: "wrap",
            alignItems: "center",
            gap: "6px",
            minWidth: "0",
            color: "rgba(244,244,245,0.56)",
            fontSize: "10px",
            lineHeight: "1.2",
        });

        const entries: Array<[string, string]> = [
            ["Click", "Replace"],
            ["Shift", "Add/toggle"],
            ["Shift+Alt", "Range"],
            ["Drag", "Range"],
            ["Shift+drag", "Add range"],
            ["R", "Region"],
            ["M", "Measurement"],
        ];
        for (const [key, label] of entries) {
            const item = document.createElement("span");
            item.setAttribute("data-molsysviewer-selection-modifier-legend-item", key);
            Object.assign(item.style, {
                display: "inline-flex",
                alignItems: "center",
                gap: "4px",
                whiteSpace: "nowrap",
            });

            const keyEl = document.createElement("span");
            Object.assign(keyEl.style, {
                padding: "1px 4px",
                borderRadius: "4px",
                background: "rgba(255,255,255,0.06)",
                border: "1px solid rgba(255,255,255,0.08)",
                color: "rgba(244,244,245,0.82)",
                fontWeight: "700",
            });
            keyEl.textContent = key;

            const labelEl = document.createElement("span");
            labelEl.textContent = label;

            item.appendChild(keyEl);
            item.appendChild(labelEl);
            legend.appendChild(item);
        }
        return legend;
    }

}
