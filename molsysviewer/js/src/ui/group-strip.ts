import { ActiveSelectionItem, ActiveSelectionPayload, ActiveSelectionSetOperation, GroupSelectionItem } from "../managers/active-selection";
import { AddLabelMessage } from "../messages/viewer-messages";
import { ContextMenuTarget } from "./context-menu";
import { ResidueToClass, PhysicochemicalColorsHex } from "../themes/physicochemical-color";
import { GroupStripDrag } from "./group-strip-drag";
import { showGroupMarks, type GroupMarks } from "./group-strip-marks";
import type { OnInteraction } from "./group-panel";

type OnSelect = (items: ActiveSelectionItem[], op: ActiveSelectionSetOperation) => void;
type OnFocus = (item: ActiveSelectionItem) => void;
type OnHover = (item: ActiveSelectionItem | null) => void;
type OnContext = (item: ActiveSelectionItem, pageX: number, pageY: number) => void;
type OnAnnotationContext = (target: ContextMenuTarget, pageX: number, pageY: number) => void;

type StripAction =
    | { kind: "group"; item: GroupSelectionItem }
    | { kind: "molecule"; id: number }
    | { kind: "component"; id: string }
    | { kind: "handle"; items: GroupSelectionItem[] };

type CollapseState = { molecules: number[]; components: string[] };
type StripState = {
    colorScheme: "neutral" | "physicochemical";
    collapse?: CollapseState;
    selection: ActiveSelectionPayload;
    contextTarget: ContextMenuTarget | null;
    labels: readonly AddLabelMessage[];
    marks: Map<GroupSelectionItem, GroupMarks>;
};

function selectionKey(item: ActiveSelectionItem): string {
    const molPart = item.molecule_indices?.join(",") ?? "0";
    const compPart = item.component_indices?.join(",") ?? "0";
    const chainPart = item.chain_indices?.join(",") ?? "0";
    const groupPart = item.group_indices?.join(",") ?? "0";
    
    if (item.source_kind === "annotation") {
        return `${molPart}:${compPart}:${chainPart}:${groupPart}:annotation:${item.tag ?? ""}`;
    }
    return `${molPart}:${compPart}:${chainPart}:${groupPart}`;
}

function buildHierarchyCaption(kind: "molecule" | "component", index: number, name?: string): string {
    const prefix = kind === "molecule" ? "M" : "C";
    const cleanName = typeof name === "string" ? name.trim() : "";
    if (cleanName.length === 0) return `${prefix}${index}`;
    return `${prefix} ${cleanName}`;
}

export class GroupStrip {
    private readonly root: HTMLDivElement;
    private readonly section: HTMLDivElement;
    private readonly title: HTMLDivElement;
    private readonly row: HTMLDivElement;
    private readonly buttons = new Map<GroupSelectionItem, HTMLButtonElement>();
    // Local and relayed hierarchies use the same selection keys. Retain all
    // mounted occurrences so a highlight can change without scanning the DOM.
    private readonly itemsByKey = new Map<string, GroupSelectionItem[]>();
    private readonly actions = new Map<EventTarget, StripAction>();
    private readonly drag: GroupStripDrag;
    private marks = new Map<GroupSelectionItem, GroupMarks>();
    private groupItems: GroupSelectionItem[] = [];
    private selectedElementKeys = new Set<string>();
    private selectedAnnotationKeys = new Set<string>();
    private readonly annotationRecords = new Map<string, Array<{ tag: string; text: string }>>();
    private readonly collapsedMolecules = new Set<number>();
    private readonly collapsedComponents = new Set<string>();
    private contextKey: string | null = null;
    private contextTag?: string;
    private readonly badges = new Map<HTMLSpanElement, { key: string; tag: string }>();
    private activeColorScheme: "neutral" | "physicochemical" = "neutral";

    get element(): HTMLDivElement { return this.root; }

    setChainTitle(label: string): void {
        const title = `Chain ${label}`;
        this.title.textContent = title;
        this.root.setAttribute("role", "group");
        this.root.setAttribute("aria-label", title);
    }

    setWidth(width?: number): void {
        this.root.style.boxSizing = width === undefined ? "" : "border-box";
        this.root.style.width = width === undefined ? "" : `${width}px`;
    }

    /** Keep an offscreen chain in the native tab order until it has controls. */
    defer(load: () => void): void {
        this.root.tabIndex = 0;
        this.root.onfocus = event => {
            const previous = event.relatedTarget;
            const backwards = previous instanceof Node
                && !!(previous.compareDocumentPosition(this.root) & Node.DOCUMENT_POSITION_PRECEDING);
            load();
            const buttons = this.row.querySelectorAll("button");
            (buttons[backwards ? buttons.length - 1 : 0])?.focus();
        };
    }

    setColorScheme(scheme: "neutral" | "physicochemical"): void {
        if (this.activeColorScheme !== scheme) {
            this.activeColorScheme = scheme;
            this.render();
        }
    }

    constructor(
        private readonly host: HTMLElement,
        chainLabel: string,
        private readonly onSelect: OnSelect,
        private readonly onInteraction: OnInteraction,
        private readonly onFocus: OnFocus,
        private readonly onHover: OnHover,
        private readonly onContext: OnContext,
        private readonly onAnnotationContext: OnAnnotationContext,
        private readonly atomColor?: (index: number) => number | undefined,
    ) {
        this.root = document.createElement("div");
        this.root.setAttribute("data-molsysviewer-group-strip", "true");
        Object.assign(this.root.style, {
            minWidth: "120px",
            maxWidth: "150px",
            height: "100%",
            minHeight: "0",
            overflowY: "hidden",
            overflowX: "hidden",
            // Each chain already clips its contents. Keep a highlight repaint
            // within this chain instead of painting every offscreen strip.
            contain: "paint",
            // Give Blink a transform boundary for hit testing. Without it,
            // a click can traverse tens of thousands of offscreen water rows.
            transform: "translateX(0)",
            display: "flex",
            flex: "0 0 auto",
            paddingRight: "4px",
        });

        this.section = document.createElement("div");
        Object.assign(this.section.style, {
            marginBottom: "10px",
            display: "flex",
            flexDirection: "column",
            minHeight: "0",
            height: "100%",
            width: "100%",
        });

        this.title = document.createElement("div");
        this.title.setAttribute("data-molsysviewer-group-strip-title", chainLabel);
        Object.assign(this.title.style, {
            fontWeight: "700",
            marginBottom: "6px",
            opacity: "0.9",
        });
        this.setChainTitle(chainLabel);

        this.row = document.createElement("div");
        this.drag = new GroupStripDrag(this.row, this.buttons, this.onInteraction);
        this.bindRow();
        this.row.setAttribute("data-molsysviewer-group-strip-row", "true");
        Object.assign(this.row.style, {
            display: "flex",
            flexDirection: "column",
            flexWrap: "nowrap",
            gap: "6px",
            overflowY: "auto",
            overflowX: "hidden",
            minHeight: "0",
            flex: "1 1 auto",
            scrollbarWidth: "thin",
            scrollbarColor: "rgba(255, 255, 255, 0.15) transparent",
        });

        this.section.appendChild(this.title);
        this.section.appendChild(this.row);
        this.root.appendChild(this.section);
        this.host.appendChild(this.root);
    }

    /** Apply the complete hierarchy snapshot before creating any buttons. */
    setData(items: GroupSelectionItem[], state: StripState, revealSelection = true): void {
        if (this.root.onfocus) {
            this.root.onfocus = null;
            this.root.removeAttribute("tabindex");
        }
        this.groupItems = items;
        this.activeColorScheme = state.colorScheme;
        this.storeContext(state.contextTarget);
        this.marks = state.marks;
        this.collapsedMolecules.clear();
        this.collapsedComponents.clear();
        for (const id of state.collapse?.molecules ?? []) this.collapsedMolecules.add(id);
        for (const id of state.collapse?.components ?? []) this.collapsedComponents.add(id);
        this.annotationRecords.clear();
        for (const label of state.labels) this.recordLabel(label);
        const scroll = this.storeSelection(state.selection);
        this.render();
        if (scroll && revealSelection) this.scrollToSelection();
    }

    setMarks(marks: Map<GroupSelectionItem, GroupMarks>): void {
        const previous = this.marks;
        this.marks = marks;
        if (!marks.size && !previous.size) return;
        for (const [item, button] of this.buttons) {
            if (!previous.has(item) && !marks.has(item)) continue;
            const labels = this.annotationRecords.get(selectionKey(item)) ?? [];
            showGroupMarks(button, marks.get(item), labels.map(label => label.text));
        }
    }

    updateSelection(selection: ActiveSelectionPayload): void {
        const previous = this.selectedElementKeys;
        const scroll = this.storeSelection(selection);
        this.refreshHighlights(previous, this.contextKey);
        if (scroll) this.scrollToSelection();
    }

    private storeSelection(selection: ActiveSelectionPayload): boolean {
        const nextElements = new Set<string>();
        const nextAnnotations = new Set<string>();
        const scopeAtoms = new Set<number>();
        for (const item of selection.items ?? []) {
            if (item?.source_kind === "element" && item?.element_level === "group") {
                nextElements.add(selectionKey(item));
            } else if (item?.source_kind === "element" && (item.element_level === "chain" || item.element_level === "entity")) {
                for (const atom of item.atom_indices) scopeAtoms.add(atom);
            } else if (item?.source_kind === "annotation" && item?.annotation_kind === "label") {
                nextAnnotations.add(selectionKey(item));
            }
        }
        if (scopeAtoms.size) {
            for (const group of this.groupItems) {
                if (group.atom_indices.length && group.atom_indices.every(atom => scopeAtoms.has(atom))) {
                    nextElements.add(selectionKey(group));
                }
            }
        }
        const selectionChanged = nextElements.size !== this.selectedElementKeys.size
            || [...nextElements].some((k) => !this.selectedElementKeys.has(k));
        this.selectedElementKeys = nextElements;
        this.selectedAnnotationKeys = nextAnnotations;
        return selectionChanged && nextElements.size > 0;
    }

    private scrollToSelection(): void {
        const btn = this.row.querySelector?.("[data-group-item-selected]") as HTMLElement | null;
        btn?.scrollIntoView?.({ behavior: "smooth", block: "nearest" });
    }

    updateContextTarget(target: ContextMenuTarget | null): void {
        const previous = this.contextKey;
        this.storeContext(target);
        this.refreshHighlights(this.selectedElementKeys, previous);
    }

    private storeContext(target: ContextMenuTarget | null): void {
        this.contextKey = target?.kind === "structure" && Array.isArray(target.atom_indices)
            ? this.findSelectionKeyFromAtomIndices(target.atom_indices)
            : null;
        this.contextTag = target?.kind === "annotation" ? target.tag : undefined;
    }

    getCollapseState(): CollapseState {
        return {
            molecules: Array.from(this.collapsedMolecules.values()).sort((a, b) => a - b),
            components: Array.from(this.collapsedComponents.values()).sort(),
        };
    }

    addLabelOverlay(msg: AddLabelMessage): void {
        if (this.recordLabel(msg)) this.render();
    }

    private recordLabel(msg: AddLabelMessage): boolean {
        const text = typeof msg.options?.text === "string" ? msg.options.text.trim() : "";
        const atomIndices = Array.isArray(msg.options?.atom_indices) ? msg.options.atom_indices : [];
        const tag = msg.tag ?? msg.options?.tag ?? "annotation";
        if (!text || atomIndices.length === 0 || this.groupItems.length === 0) return false;

        const key = this.findSelectionKeyFromAtomIndices(atomIndices);
        if (!key) return false;
        const records = this.annotationRecords.get(key) ?? [];
        records.push({ tag, text });
        this.annotationRecords.set(key, records);
        return true;
    }

    clearAnnotationOverlays(): void {
        if (this.annotationRecords.size === 0) return;
        this.annotationRecords.clear();
        this.render();
    }

    clearAnnotationOverlaysByTag(tag?: string): void {
        if (!tag) {
            this.clearAnnotationOverlays();
            return;
        }
        let changed = false;
        for (const [key, records] of this.annotationRecords.entries()) {
            const next = records.filter((record) => record.tag !== tag);
            if (next.length === records.length) continue;
            changed = true;
            if (next.length === 0) {
                this.annotationRecords.delete(key);
            } else {
                this.annotationRecords.set(key, next);
            }
        }
        if (changed) this.render();
    }

    retagAnnotationOverlays(oldTag: string, newTag: string): void {
        let changed = false;
        for (const [key, records] of this.annotationRecords.entries()) {
            const next = records.map((record) => {
                if (record.tag !== oldTag) return record;
                changed = true;
                return { ...record, tag: newTag };
            });
            this.annotationRecords.set(key, next);
        }
        if (changed) this.render();
    }

    dispose(): void {
        this.clearBindings();
        this.root.remove();
    }

    private clearBindings(): void {
        this.drag.cancel();
        this.actions.clear();
        this.buttons.clear();
        this.itemsByKey.clear();
        this.badges.clear();
    }

    // Selection and context leave the hierarchy intact. Keep focus, range
    // gestures and the scroll position of unrelated groups on their own nodes.
    private refreshHighlights(previous: Set<string>, previousContext: string | null): void {
        const next = this.selectedElementKeys;
        if (previous !== next) {
            // Bound the work for a selection spanning many other chains.
            const keys = previous.size + next.size < this.itemsByKey.size
                ? new Set([...previous, ...next]) : this.itemsByKey.keys();
            for (const key of keys) {
                const selected = next.has(key);
                if (previous.has(key) !== selected) this.refreshGroup(key, !selected);
            }
        }
        if (previousContext !== this.contextKey) {
            if (previousContext !== null) this.refreshGroup(previousContext);
            if (this.contextKey !== null) this.refreshGroup(this.contextKey);
        }
        for (const [badge, { key, tag }] of this.badges) this.styleBadge(badge, key, tag);
    }

    private refreshGroup(key: string, deselected = false): void {
        const items = this.itemsByKey.get(key);
        if (!items) return;
        for (const item of items) {
            const button = this.buttons.get(item)!;
            if (deselected) button.removeAttribute("data-group-item-selected");
            this.styleButton(item, button, key);
        }
    }

    private styleButton(item: GroupSelectionItem, button: HTMLButtonElement, key: string): void {
        const selected = this.selectedElementKeys.has(key);
        button.setAttribute("aria-pressed", String(selected));
        const contextSelected = this.contextKey === key;
        const firstAtomIndex = item.atom_indices[0];
        const customColorInt = firstAtomIndex !== undefined ? this.atomColor?.(firstAtomIndex) : undefined;
        let colorHex: string | null = null;
        if (customColorInt !== undefined) {
            colorHex = "#" + customColorInt.toString(16).padStart(6, "0");
        } else if (this.activeColorScheme === "physicochemical") {
            const groupNameUpper = (item.group_name ?? "").split(" ")[0]?.toUpperCase() ?? "";
            const residueClass = ResidueToClass[groupNameUpper];
            if (residueClass) {
                colorHex = PhysicochemicalColorsHex[residueClass];
            }
        }
        if (selected) button.setAttribute("data-group-item-selected", "true");
        Object.assign(button.style, {
            border: selected
                ? (colorHex ? `1px solid ${colorHex}` : "1px solid rgba(255,255,255,0.38)")
                : contextSelected
                    ? "1px solid rgba(251, 191, 36, 0.48)"
                    : (colorHex ? `1px solid ${colorHex}50` : "1px solid rgba(255,255,255,0.12)"),
            background: selected
                ? (colorHex ? `${colorHex}55` : "rgba(255,255,255,0.18)")
                : contextSelected
                    ? "rgba(251, 191, 36, 0.12)"
                    : (colorHex ? `${colorHex}22` : "rgba(255,255,255,0.06)"),
            boxShadow: contextSelected ? "inset 0 0 0 1px rgba(251, 191, 36, 0.18)" : "none",
        });
    }

    private styleBadge(badge: HTMLSpanElement, key: string, tag: string): void {
        const annotationSelected = this.selectedAnnotationKeys.has(`${key}:annotation:${tag}`);
        const annotationContextSelected = this.contextTag === tag;
        Object.assign(badge.style, {
            background: annotationSelected
                ? "rgba(250, 204, 21, 0.22)"
                : annotationContextSelected
                    ? "rgba(251, 191, 36, 0.16)"
                    : "rgba(110, 231, 183, 0.18)",
            color: annotationSelected
                ? "#fde68a"
                : annotationContextSelected
                    ? "#fcd34d"
                    : "#b7f7dd",
            boxShadow: annotationContextSelected ? "inset 0 0 0 1px rgba(251, 191, 36, 0.28)" : "none",
        });
    }

    // Row listeners survive a rebuild. Only controls in the current
    // hierarchy have actions, including identical labels on distinct items.
    private actionAt(target: EventTarget | null): StripAction | undefined {
        for (let node = target as Element | null; node && node !== this.row; node = node.parentElement) {
            const action = this.actions.get(node);
            if (action) return action;
        }
    }

    private bindRow(): void {
        this.row.addEventListener("click", event => {
            const action = this.actionAt(event.target);
            if (!action) return;
            event.preventDefault();
            event.stopPropagation();
            if (action.kind === "molecule") {
                if (!this.collapsedMolecules.delete(action.id)) this.collapsedMolecules.add(action.id);
                this.render();
            } else if (action.kind === "component") {
                if (!this.collapsedComponents.delete(action.id)) this.collapsedComponents.add(action.id);
                this.render();
            } else {
                const first = action.kind === "group" ? action.item : action.items[0];
                this.onInteraction(first, { shift: event.shiftKey, alt: event.altKey });
                if (action.kind === "handle" && action.items.length > 1) this.onSelect(action.items, "add");
            }
        });
        this.row.addEventListener("dblclick", event => {
            const action = this.actionAt(event.target);
            if (action?.kind !== "group") return;
            event.preventDefault();
            event.stopPropagation();
            this.onFocus(action.item);
        });
        this.row.addEventListener("contextmenu", event => {
            const action = this.actionAt(event.target);
            if (action?.kind !== "group") return;
            event.preventDefault();
            event.stopPropagation();
            this.onContext(action.item, event.pageX, event.pageY);
        });
        // Enter and leave do not bubble. Capture only the button's own
        // boundary so moving between its text and badge keeps the hover.
        this.row.addEventListener("mouseenter", event => {
            const action = event.target && this.actions.get(event.target);
            if (action?.kind === "group") this.onHover(action.item);
        }, true);
        this.row.addEventListener("mouseleave", event => {
            if (event.target && this.actions.get(event.target)?.kind === "group") this.onHover(null);
        }, true);
        this.row.addEventListener("pointerdown", event => {
            const action = this.actionAt(event.target);
            if (action?.kind !== "group") return;
            this.drag.start(event, this.buttons.get(action.item)!, action.item, this.groupItems);
        });
    }

    private render(): void {
        this.clearBindings();
        this.row.replaceChildren();
        this.root.style.display = this.groupItems.length === 0 ? "none" : "block";
        if (this.groupItems.length === 0) return;

        // Group items hierarchically: Molecule -> Component -> Residues
        const hierarchy = new Map<number, Map<number, GroupSelectionItem[]>>();
        const moleculeNames = new Map<number, string>();
        const componentNames = new Map<number, string>();

        for (const item of this.groupItems) {
            const moleculeIndices = Array.isArray(item.molecule_indices) ? item.molecule_indices : [];
            const componentIndices = Array.isArray(item.component_indices) ? item.component_indices : [];
            const molId = moleculeIndices[0] ?? 0;
            const compId = componentIndices[0] ?? 0;
            if (!hierarchy.has(molId)) hierarchy.set(molId, new Map());
            if (!hierarchy.get(molId)!.has(compId)) hierarchy.get(molId)!.set(compId, []);
            hierarchy.get(molId)!.get(compId)!.push(item);
            if (item.molecule_name) moleculeNames.set(molId, item.molecule_name);
            if (item.component_name) componentNames.set(compId, item.component_name);
        }

        const COLORS = ["#3b82f6", "#ef4444", "#10b981", "#f59e0b", "#8b5cf6", "#ec4899"];

        for (const [molId, components] of hierarchy.entries()) {
            const molBox = document.createElement("div");
            const molColor = COLORS[molId % COLORS.length];
            const moleculeCollapsed = this.collapsedMolecules.has(molId);
            Object.assign(molBox.style, {
                display: "flex",
                flexDirection: "column",
                gap: "4px",
                paddingLeft: "8px",
                marginLeft: "2px",
                borderLeft: `3px solid ${molColor}88`,
                borderRadius: "4px 0 0 4px",
                marginBottom: "8px",
                position: "relative",
            });
            molBox.title = `Molecule: ${moleculeNames.get(molId) ?? molId}`;

            const molCaption = document.createElement("button");
            molCaption.type = "button";
            molCaption.setAttribute("aria-expanded", String(!moleculeCollapsed));
            molCaption.style.border = "0";
            molCaption.setAttribute("data-molsysviewer-group-strip-molecule-caption", String(molId));
            molCaption.textContent = `${moleculeCollapsed ? "▶" : "▼"} ${buildHierarchyCaption("molecule", molId, moleculeNames.get(molId))}`;
            Object.assign(molCaption.style, {
                alignSelf: "flex-start",
                marginLeft: "2px",
                marginBottom: "2px",
                padding: "2px 7px",
                borderRadius: "999px",
                background: `${molColor}28`,
                color: molColor,
                fontSize: "10px",
                fontWeight: "700",
                letterSpacing: "0.03em",
                textTransform: "uppercase",
                maxWidth: "100%",
                overflow: "hidden",
                textOverflow: "ellipsis",
                whiteSpace: "nowrap",
                cursor: "pointer",
            });
            this.actions.set(molCaption, { kind: "molecule", id: molId });
            molBox.appendChild(molCaption);

            // Add invisible clickable area for molecule selection
            const molHandle = document.createElement("div");
            molHandle.setAttribute("data-molsysviewer-group-strip-molecule-handle", String(molId));
            Object.assign(molHandle.style, {
                position: "absolute",
                left: "-10px",
                top: "0",
                bottom: "0",
                width: "14px",
                cursor: "pointer",
                zIndex: "2",
            });
            // Most solvent molecules have just one component. Reuse its list.
            const members = components.size === 1
                ? components.values().next().value! : Array.from(components.values()).flat();
            this.actions.set(molHandle, { kind: "handle", items: members });
            molBox.appendChild(molHandle);

            if (moleculeCollapsed) {
                this.row.appendChild(molBox);
                continue;
            }

            for (const [compId, items] of components.entries()) {
                const compBox = document.createElement("div");
                const componentKey = `${molId}:${compId}`;
                const componentCollapsed = this.collapsedComponents.has(componentKey);
                Object.assign(compBox.style, {
                    display: "flex",
                    flexDirection: "column",
                    gap: "4px",
                    paddingLeft: "8px",
                    marginLeft: "2px",
                    borderLeft: "1.5px solid rgba(255,255,255,0.22)",
                    borderRadius: "2px 0 0 2px",
                    position: "relative",
                });
                compBox.title = `Component: ${componentNames.get(compId) ?? compId}`;

                const compCaption = document.createElement("button");
                compCaption.type = "button";
                compCaption.setAttribute("aria-expanded", String(!componentCollapsed));
                compCaption.style.border = "0";
                compCaption.setAttribute("data-molsysviewer-group-strip-component-caption", String(compId));
                compCaption.textContent = `${componentCollapsed ? "▶" : "▼"} ${buildHierarchyCaption("component", compId, componentNames.get(compId))}`;
                Object.assign(compCaption.style, {
                    alignSelf: "flex-start",
                    marginLeft: "2px",
                    marginBottom: "2px",
                    padding: "1px 5px",
                    borderRadius: "999px",
                    background: "rgba(255,255,255,0.08)",
                    color: "rgba(244,244,245,0.72)",
                    fontSize: "9px",
                    fontWeight: "600",
                    letterSpacing: "0.03em",
                    textTransform: "uppercase",
                    maxWidth: "100%",
                    overflow: "hidden",
                    textOverflow: "ellipsis",
                    whiteSpace: "nowrap",
                    cursor: "pointer",
                });
                this.actions.set(compCaption, { kind: "component", id: componentKey });
                compBox.appendChild(compCaption);

                // Add invisible clickable area for component selection
                const compHandle = document.createElement("div");
                compHandle.setAttribute("data-molsysviewer-group-strip-component-handle", String(compId));
                Object.assign(compHandle.style, {
                    position: "absolute",
                    left: "-8px",
                    top: "0",
                    bottom: "0",
                    width: "10px",
                    cursor: "pointer",
                    zIndex: "3",
                });
                this.actions.set(compHandle, { kind: "handle", items });
                compBox.appendChild(compHandle);

                if (componentCollapsed) {
                    molBox.appendChild(compBox);
                    continue;
                }

                for (const item of items) {
                    const key = selectionKey(item);
                    const button = document.createElement("button");
                    this.buttons.set(item, button);
                    const occurrences = this.itemsByKey.get(key);
                    if (occurrences) occurrences.push(item);
                    else this.itemsByKey.set(key, [item]);
                    button.type = "button";
                    button.setAttribute("data-molsysviewer-group-item", "true");
                    button.setAttribute("data-chain-name", item.chain_name ?? "");
                    button.setAttribute("data-group-name", item.group_name ?? "");
                    Object.assign(button.style, {
                        display: "flex",
                        alignItems: "center",
                        gap: "3px",
                        userSelect: "none",
                        padding: "4px 8px",
                        borderRadius: "999px",
                        color: "inherit",
                        cursor: "pointer",
                        whiteSpace: "nowrap",
                        font: "inherit",
                        width: "100%",
                        textAlign: "left",
                        fontSize: "11px",
                    });
                    this.styleButton(item, button, key);
                    const text = document.createElement("span");
                    Object.assign(text.style, { overflow: "hidden", textOverflow: "ellipsis", marginRight: "auto" });
                    text.textContent = item.group_name ?? `${item.group_indices[0] ?? "?"}`;
                    button.appendChild(text);

                    const annotationRecords = this.annotationRecords.get(key) ?? [];
                    if (annotationRecords.length > 0) {
                        const badge = document.createElement("span");
                        badge.setAttribute("data-molsysviewer-group-label", "true");
                        const primary = annotationRecords[0];
                        badge.textContent = annotationRecords.length > 1 ? ` ${annotationRecords.length}L` : " L";
                        Object.assign(badge.style, {
                            padding: "1px 3px",
                            borderRadius: "999px",
                            fontSize: "10px",
                            fontWeight: "700",
                        });
                        this.badges.set(badge, { key, tag: primary.tag });
                        this.styleBadge(badge, key, primary.tag);
                        button.appendChild(badge);
                        button.title = annotationRecords.map((record) => record.text).join("\n");
                        badge.addEventListener("click", (event) => {
                            event.preventDefault();
                            event.stopPropagation();
                            this.onSelect([{
                                source_kind: "annotation",
                                annotation_kind: "label",
                                atom_indices: item.atom_indices,
                                group_indices: item.group_indices,
                                component_indices: item.component_indices,
                                chain_indices: item.chain_indices,
                                molecule_indices: item.molecule_indices,
                                entity_indices: item.entity_indices,
                                tag: primary.tag,
                                text: primary.text,
                            }], (event as MouseEvent).shiftKey ? "add" : "replace");
                        });
                        badge.addEventListener("contextmenu", (event) => {
                            event.preventDefault();
                            event.stopPropagation();
                            this.onAnnotationContext(
                                {
                                    event: "interaction_context_menu",
                                    kind: "annotation",
                                    atom_indices: item.atom_indices,
                                    tag: primary.tag,
                                    text: primary.text,
                                },
                                (event as MouseEvent).pageX,
                                (event as MouseEvent).pageY,
                            );
                        });
                    }
                    if (this.marks.has(item)) showGroupMarks(button, this.marks.get(item), annotationRecords.map(label => label.text));
                    this.actions.set(button, { kind: "group", item });
                    compBox.appendChild(button);
                }
                molBox.appendChild(compBox);
            }
            this.row.appendChild(molBox);
        }
    }

    private findSelectionKeyFromAtomIndices(atomIndices: number[]): string | null {
        const input = [...atomIndices].sort((a, b) => a - b);
        for (const item of this.groupItems) {
            if (item.atom_indices.length !== input.length) continue;
            const own = [...item.atom_indices].sort((a, b) => a - b);
            let same = true;
            for (let i = 0; i < own.length; i++) {
                if (own[i] !== input[i]) {
                    same = false;
                    break;
                }
            }
            if (same) return selectionKey(item);
        }
        return null;
    }
}
