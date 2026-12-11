import { atomIndicesToLoci, sourceAtomIndex, sourceGroupIndex } from "../plugin/atom-indices";
import { getFloatingPanelSize } from "../ui/floating-panel-layout";
import { PluginContext } from "molstar/lib/mol-plugin/context";
import { createSecureRuntimeId } from "../messages/popup-channel";
import { isPngDataUri, type StudioImageResult } from "./studio-image-exports";
import { waitForImageAssets } from "../plugin/image-assets";
import { trajectorySyncToAuthority } from "../messages/trajectory-intent";
import { dynamicRegionReplyAction } from "../messages/frame-query";
import { DefaultPluginSpec } from "molstar/lib/mol-plugin/spec";
import { PluginBehaviors } from "molstar/lib/mol-plugin/behavior";
import { StateObjectRef } from "molstar/lib/mol-state";
import { Structure, StructureElement } from "molstar/lib/mol-model/structure";
import { Shape, ShapeGroup } from "molstar/lib/mol-model/shape";
import { Loci } from "molstar/lib/mol-model/loci";
import { StructureComponentRef } from "molstar/lib/mol-plugin-state/manager/structure/hierarchy-state";
import { Camera } from "molstar/lib/mol-canvas3d/camera";
import { Task } from "molstar/lib/mol-task";
import { PluginCommands } from "molstar/lib/mol-plugin/commands";
import { OrderedSet } from "molstar/lib/mol-data/int/ordered-set";
import { ButtonsType } from "molstar/lib/mol-util/input/input-observer";
import { Vec2, Vec3 } from "molstar/lib/mol-math/linear-algebra";
import { normalizeControlsMode, normalizeViewerMode } from "../ui/local-ui-model";

import { VARELA_ROUND_WOFF2_DATA_URL } from "../assets/varela-round/font-data";
import { disposeControls } from "../ui/controls";
import { ViewerMessage, KnownViewerMessage, type SetTrajectoryComparisonMessage, type SystemSyncStateMessage } from "../messages/viewer-messages";
import { LoadedStructure } from "../plugin/structure";
import { installFontAtlasUploads } from "../plugin/font-atlas-uploads";
import { LoaderHandlers } from "./handlers/loader-handlers";
import { AnnotationHandlers } from "./handlers/annotation-handlers";
import { MeasurementHandlers } from "./handlers/measurement-handlers";
import { InteractionHandlers, type InteractionSummary } from "./handlers/interaction-handlers";
import { ShapeHandlers, type TrajectoryShapeRenderStatus } from "./handlers/shape-handlers";
import { BoxDisplayHandler } from "./handlers/box-display";
import { BOX_TAG, isAutomaticBoxClear } from "../messages/box-display";
import { addNetworkLinksFromPython, type SitePickProjection } from "../shapes";
import { PointPlacementOverlay } from "../ui/point-placement";
import { SceneHandlers } from "./handlers/scene-handlers";
import { StateHandlers } from "./handlers/state-handlers";
import { TrajectoryHandlers, TrajectoryState } from "./handlers/trajectory-handlers";
import { TrajectoryComparison } from "./trajectory-comparison";
import { MovieHandlers } from "./handlers/movie-handlers";
import { MoviePreviewClock } from "./movie-preview-clock";
import { drawMovieOverlays, overlaySnapshot, MovieOverlayError, type MovieOverlaySnapshot, type OverlayId } from "../ui/movie-overlay-composition";
import { waitForCanvasDraw } from "./canvas-draw";
import { CapturePresentationFence } from "./capture-presentation";
import type { MovingVisualSnapshot } from "../messages/visual-state-snapshot";
import type { CameraIntentApplication } from "./camera-sync";
import { ContextMenuTarget, LastMeasurementSummary, RegionSummary, SavedSelectionSummary, ViewerContextMenu } from "../ui/context-menu";
import { MeasurementEndpointPolicy, MeasurementToolAction, MeasurementToolController } from "./measurement-tools";
import { ToolStatusOverlay } from "../ui/tool-status";
import { LegendOverlay } from "../ui/legend-overlay";
import { TrajectoryPlotOverlay } from "../ui/trajectory-plot-overlay";
import { ResultPlotOverlay } from "../ui/result-plot-overlay";
import { WebGLStatusOverlay } from "../ui/webgl-status-overlay";
import { SystemSyncOverlay } from "../ui/system-sync-overlay";
import { ActiveSelectionController, ActiveSelectionItem, buildGroupItemsFromStructure, getContextScopeAvailability, type ContextScopeAvailability, type GroupSelectionItem, lociToGroupItems } from "./active-selection";
import type { ActiveSelectionPayload } from "./active-selection";
import {
    decodeArrayNativeMolSys,
    type DecodedArrayNativeMolSys,
    type LoadMolSysArrayPayloadMessage,
} from "../messages/array-native-transport";
import { GroupPanel, type SectionSummary, type SectionSettings } from "../ui/group-panel";
import { AddonsPanel } from "../ui/addons-panel";
import { FloatingPanelShell } from "../ui/floating-panel-shell";
import { MsvPerAtomColorThemeProvider } from "../themes/per-atom-color";
import { MsvPhysicochemicalColorThemeProvider } from "../themes/physicochemical-color";
import { HoverTooltip } from "../ui/hover-tooltip";
import type { MeasurementSeries, MeasurementSettings, MeasurementSummary } from "../ui/panels/measures-panel";
import type { AnnotationSettings, AnnotationSummary } from "../ui/panels/annotations-panel";
import type { ShapeRenderStatus, ShapeSummary } from "../ui/panels/shapes-panel";
import type { LayerSummary } from "../ui/panels/layers-panel";
type SavedSelectionRecord = SavedSelectionSummary & { atom_indices: number[] };

type InteractionKind = "hover" | "click" | "context";
type PanelRefreshTarget = "navigate" | "addons";
type SitePick = SitePickProjection & { index: number };

// A message is not a request to repaint every Studio surface. This map is the
// audited bridge between protocol operations and the panels they invalidate.
// Absent operations, including unknown ones, intentionally refresh nothing.
const PANEL_REFRESH_BY_OPERATION: Partial<Record<KnownViewerMessage["op"], readonly PanelRefreshTarget[]>> = {
    set_region_summaries: ["navigate"],
    set_whole_summary: ["navigate"],
    set_annotation_summaries: ["addons"],
    set_measurement_summaries: ["addons"],
    set_shape_summaries: ["addons"],
    set_layer_summaries: ["addons"],
    set_section_summaries: ["navigate"],
    save_selection: ["navigate"],
    set_selection_tag: ["navigate"],
    delete_selection: ["navigate"],
    clear_selections: ["navigate"],
    add_label: ["addons"],
    update_label: ["addons"],
    add_distance_measurement: ["addons"],
    add_angle_measurement: ["addons"],
    add_dihedral_measurement: ["addons"],
    add_sphere: ["addons"],
    update_sphere: ["addons"],
    add_alpha_sphere_set: ["addons"],
    add_rings: ["addons"],
    add_hbonds: ["addons"],
    add_network_links: ["addons"],
    add_triangle_faces: ["addons"],
    add_channel_tube: ["addons"],
    add_tetrahedra: ["addons"],
    add_anisotropy_ellipsoids: ["addons"],
    add_pharmacophore_features: ["addons"],
    add_displacement_vectors: ["addons"],
    add_pocket_blob: ["addons"],
    add_scalar_isosurface: ["addons"],
    add_pocket_surface: ["addons"],
    create_layer: ["addons"],
    show_layer: ["addons"],
    hide_layer: ["addons"],
    delete_layer: ["addons"],
    set_layer_tag: ["addons"],
    clear_scene: ["addons"],
    clear_shapes_by_tag: ["addons"],
    clear_all: ["addons"],
    set_figure_spec: ["addons"],
    set_canvas_visibility: ["addons"],
    set_whole_representation: ["addons"],
    load_molsys_payload: ["addons"],
    load_structure_from_string: ["addons"],
    load_pdb_string: ["addons"],
    load_structure_from_url: ["addons"],
    load_pdb_id: ["addons"],
    set_addon_runtime_summary: ["addons"],
};
type AddonRuntimeSummary = {
    name: string;
    title?: string;
    workspaceTitles: string[];
    panelTitles: string[];
    workbenchTitles: string[];
    contextActionTitles: string[];
    exportHelperTitles: string[];
    active?: boolean;
    enabled?: boolean;
    description?: string;
};
type WorkspaceRuntime = {
    id: string;
    title: string;
    subtitle?: string;
    addon?: string;
    order?: number;
    entryPanel?: string;
    panelCount?: number;
    workbenchSectionCount?: number;
    workbenchSectionTitles?: string[];
    contextActionCount?: number;
    exportHelperCount?: number;
};
type AddonPanelRuntime = {
    key: string;
    workspaceId: string;
    addon: string;
    id: string;
    title: string;
    order?: number;
    description?: string;
    entry?: string;
    widget_class?: string;
};
type AddonSectionRuntime = {
    key: string;
    workspaceId: string;
    addon: string;
    title: string;
    itemTitle: string;
    itemSubtitle?: string;
    panelId?: string;
};
type AddonContextActionRuntime = { addon: string; id: string; title: string; target_kinds: string[]; group?: string };
type AddonContextItemRuntime = { addon: string; id: string; title: string; group?: string; order?: number; enabled?: boolean; target_kinds?: string[]; payload?: any };
type AddonDiagnosticRuntime = { kind?: string; source: string; reason: string; traceback?: string };

type InteractionPayload =
    | { event: "interaction_hover" | "interaction_click"; kind: "empty" }
    | {
        event: "interaction_hover" | "interaction_click";
        kind: "structure";
        atom_indices: number[];
        group_indices?: number[];
        chain_indices?: number[];
        entity_indices?: number[];
        group_name?: string;
        chain_name?: string;
        entity_name?: string;
        atom_index?: number;
        atom_id?: string;
        metadata?: {
            chain_id: string;
            group_name: string;
            group_id: string;
            group_index: number;
            atom_name: string;
            element: string;
        };
    }
    | { event: "interaction_hover" | "interaction_click"; kind: "shape"; atom_indices: number[]; tag?: string; shape_name?: string; entity_ref?: unknown; site_pick?: SitePick }
    | { event: "interaction_hover" | "interaction_click"; kind: "interaction"; atom_indices: number[]; tag?: string; shape_name?: string; entity_ref?: unknown }
    | { event: "interaction_hover" | "interaction_click"; kind: "measurement"; atom_indices: number[]; tag?: string; measurement_name?: string }
    | { event: "interaction_hover" | "interaction_click"; kind: "annotation"; atom_indices: number[]; tag: string; text?: string };

type ContextInteractionPayload =
    | { event: "interaction_context_menu"; kind: "empty"; page_x?: number; page_y?: number }
    | {
        event: "interaction_context_menu";
        kind: "structure";
        available_scopes?: ContextScopeAvailability;
        atom_indices: number[];
        group_indices?: number[];
        chain_indices?: number[];
        entity_indices?: number[];
        group_name?: string;
        chain_name?: string;
        entity_name?: string;
        page_x?: number;
        page_y?: number;
        atom_index?: number;
        atom_id?: string;
        metadata?: {
            chain_id: string;
            group_name: string;
            group_id: string;
            group_index: number;
            atom_name: string;
            element: string;
        };
    }
    | { event: "interaction_context_menu"; kind: "shape"; atom_indices: number[]; tag?: string; shape_name?: string; entity_ref?: unknown; site_pick?: SitePick; page_x?: number; page_y?: number }
    | { event: "interaction_context_menu"; kind: "interaction"; atom_indices: number[]; tag?: string; shape_name?: string; entity_ref?: unknown; page_x?: number; page_y?: number }
    | { event: "interaction_context_menu"; kind: "measurement"; atom_indices: number[]; tag?: string; measurement_name?: string; page_x?: number; page_y?: number }
    | {
        event: "interaction_context_menu";
        kind: "annotation";
        atom_indices: number[];
        tag?: string;
        text?: string;
        page_x?: number;
        page_y?: number;
    };

function normalizeToElementLoci(loci: any): any {
    if (StructureElement.Loci.is(loci)) return loci;
    try {
        return Loci.normalize(loci, "element", true);
    } catch {
        return loci;
    }
}

function lociToAtomIndices(loci: any): number[] {
    const normalized = normalizeToElementLoci(loci);
    if (!StructureElement.Loci.is(normalized)) return [];
    const atomIndices: number[] = [];
    const seen = new Set<number>();
    for (const element of normalized.elements) {
        const size = OrderedSet.size(element.indices);
        for (let i = 0; i < size; i++) {
            const unitIndex = OrderedSet.getAt(element.indices, i);
            const atomIndex = sourceAtomIndex(element.unit.model, element.unit.elements[unitIndex]);
            if (!seen.has(atomIndex)) {
                seen.add(atomIndex);
                atomIndices.push(atomIndex);
            }
        }
    }
    return atomIndices;
}

function shapeTargetFromLoci(loci: any): { kind: "shape" | "interaction"; atom_indices: number[]; tag?: string; shape_name?: string; entity_ref?: unknown; site_pick?: SitePick } | null {
    const shape = ShapeGroup.isLoci(loci) ? loci.shape : Shape.isLoci(loci) ? loci.shape : null;
    if (!shape) return null;
    const sourceData = (shape.sourceData ?? {}) as Record<string, unknown>;
    const atomIndices = Array.isArray(sourceData.atom_indices)
        ? sourceData.atom_indices.map((i) => (typeof i === "number" ? Math.trunc(i) : Number(i))).filter((i) => Number.isFinite(i))
        : [];

    let shapeName = shape.name;
    let groupAtoms: number[] | null = null;
    let entityRef: unknown = undefined;
    let sitePick: SitePick | undefined;
    if (ShapeGroup.isLoci(loci) && loci.groups.length > 0) {
        try {
            const groupIdx = OrderedSet.getAt(loci.groups[0].ids, 0);
            if (typeof shape.getLabel === "function") {
                shapeName = shape.getLabel(groupIdx, 0);
            }
            // Prefer the picked group's own atoms (face/edge/tetra) when the shape
            // exposes them, so a pick selects only that simplex, not the whole shape.
            const interaction = (sourceData as any).interaction;
            const observation = interaction?.observations?.[groupIdx];
            if (observation) {
                groupAtoms = [...new Set<number>(observation.participants.flatMap((p: {atom_indices: number[]}) => p.atom_indices))];
                entityRef = { kind: "interaction", analysis_name: interaction.analysis_name, analysis_revision: interaction.analysis_revision,
                    query_revision: interaction.query_revision, frame: interaction.frame, occurrence_index: observation.occurrence_index,
                    query_offset: observation.query_offset, interaction_type: observation.interaction_type };
            }
            const perGroup = (sourceData as any).__groupAtoms;
            if (Array.isArray(perGroup) && Array.isArray(perGroup[groupIdx])) {
                groupAtoms = perGroup[groupIdx].map((i: any) => Math.trunc(Number(i))).filter((i: number) => Number.isFinite(i));
            }
            const perGroupEntityRefs = (sourceData as any).__groupEntityRefs;
            if (Array.isArray(perGroupEntityRefs) && perGroupEntityRefs[groupIdx] !== undefined) {
                entityRef = perGroupEntityRefs[groupIdx];
            } else if (Array.isArray((sourceData as any).entity_refs) && (sourceData as any).entity_refs[groupIdx] !== undefined) {
                entityRef = (sourceData as any).entity_refs[groupIdx];
            }
            const projection = sourceData.site_pick as SitePickProjection | undefined;
            if (projection && typeof entityRef === "string") sitePick = { ...projection, index: groupIdx };
        } catch (e) {
            console.warn("[MolSysViewer] Error getting shape group label:", e);
        }
    }

    return {
        kind: sourceData.kind === "interaction" ? "interaction" : "shape",
        atom_indices: groupAtoms ?? atomIndices,
        tag: typeof sourceData.tag === "string" ? sourceData.tag : undefined,
        shape_name: shapeName,
        ...(entityRef !== undefined ? { entity_ref: entityRef } : {}),
        ...(sitePick !== undefined ? { site_pick: sitePick } : {}),
    };
}

function extractAtomMetadata(loci: any) {
    const normalized = normalizeToElementLoci(loci);
    if (!StructureElement.Loci.is(normalized) || normalized.elements.length === 0) return null;
    const element = normalized.elements[0];
    const size = OrderedSet.size(element.indices);
    if (size === 0) return null;
    const unitIndex = OrderedSet.getAt(element.indices, 0);
    const atomIndex = element.unit.elements[unitIndex];
    
    const unit = element.unit;
    const model = unit.model;
    const hierarchy = model?.atomicHierarchy;
    if (!hierarchy) return null;
    
    const residueIndexByAtom = hierarchy.residueAtomSegments.index;
    const chainIndexByAtom = hierarchy.chainAtomSegments.index;
    const atoms = hierarchy.atoms;
    const residues = hierarchy.residues;
    const chains = hierarchy.chains;
    
    const groupIndex = residueIndexByAtom[atomIndex];
    const chainIndex = chainIndexByAtom[atomIndex];
    
    const authSeqId = residues.auth_seq_id.value(groupIndex);
    const compId = atoms.label_comp_id.value(atomIndex);
    const chainId = chains.label_asym_id.value(chainIndex);
    const atomName = atoms.label_atom_id.value(atomIndex);
    const elementSymbol = atoms.type_symbol.value(atomIndex);
    const atomId = model.atomicConformation.atomId.value(atomIndex).toString();
    
    return {
        atom_index: sourceAtomIndex(model, atomIndex),
        atom_id: atomId,
        metadata: {
            chain_id: chainId,
            group_name: compId,
            group_id: authSeqId.toString(),
            group_index: sourceGroupIndex(model, groupIndex),
            atom_name: atomName,
            element: elementSymbol,
        }
    };
}

function normalizeContextPayloadFromLoci(loci: any, page_x?: number, page_y?: number): ContextInteractionPayload {
    const groupItems = lociToGroupItems(loci);
    const atomIndices = lociToAtomIndices(loci);
    const meta = extractAtomMetadata(loci);
    // A bond/group can have useful residue metadata without a unique atom pick.
    if (meta && atomIndices.length !== 1) delete (meta as any).atom_index;
    if (groupItems.length === 0) {
        if (atomIndices.length > 0) {
            return { event: "interaction_context_menu", kind: "structure", atom_indices: atomIndices, page_x, page_y, ...(meta || {}) };
        }
        const shapeTarget = shapeTargetFromLoci(loci);
        if (shapeTarget) return { event: "interaction_context_menu", ...shapeTarget, page_x, page_y };
        return { event: "interaction_context_menu", kind: "empty", page_x, page_y };
    }
    const item = groupItems[0];
    return {
        event: "interaction_context_menu",
        kind: "structure",
        atom_indices: item.atom_indices,
        group_indices: item.group_indices,
        chain_indices: item.chain_indices,
        entity_indices: item.entity_indices,
        group_name: item.group_name,
        chain_name: item.chain_name,
        entity_name: item.entity_name,
        page_x,
        page_y,
        ...(meta || {}),
    };
}

export function normalizeInteractionEvent(kind: InteractionKind, ev: any): InteractionPayload {
    if (kind === "context") {
        throw new Error("Use normalizeContextInteractionEvent for context interactions");
    }
    const event = kind === "hover" ? "interaction_hover" : "interaction_click";
    const groupItems = lociToGroupItems(ev?.current?.loci);
    const atomIndices = lociToAtomIndices(ev?.current?.loci);
    const meta = extractAtomMetadata(ev?.current?.loci);
    if (groupItems.length === 0) {
        if (atomIndices.length > 0) {
            return { event, kind: "structure", atom_indices: atomIndices, ...(meta || {}) };
        }
        const shapeTarget = shapeTargetFromLoci(ev?.current?.loci);
        if (shapeTarget) return { event, ...shapeTarget };
        return { event, kind: "empty" };
    }
    const item = groupItems[0];
    return {
        event,
        kind: "structure",
        atom_indices: item.atom_indices,
        group_indices: item.group_indices,
        chain_indices: item.chain_indices,
        entity_indices: item.entity_indices,
        group_name: item.group_name,
        chain_name: item.chain_name,
        entity_name: item.entity_name,
        ...(meta || {}),
    };
}

export function normalizeContextInteractionEvent(ev: any, fallbackLoci?: any): ContextInteractionPayload {
    const loci = ev?.current?.loci ?? fallbackLoci;
    const page = ev?.page;
    const page_x = typeof page?.[0] === "number" ? page[0] : (typeof ev?.event?.clientX === "number" ? ev.event.clientX : undefined);
    const page_y = typeof page?.[1] === "number" ? page[1] : (typeof ev?.event?.clientY === "number" ? ev.event.clientY : undefined);
    return normalizeContextPayloadFromLoci(loci, page_x, page_y);
}

function isSecondaryButton(ev: any): boolean {
    return ev?.button === ButtonsType.Flag.Secondary;
}

type ContextMenuSuppressTarget = Pick<HTMLElement, "addEventListener" | "removeEventListener">;

type ContextMenuHost = ContextMenuSuppressTarget & Pick<HTMLElement, "contains">;

export function suppressCanvasContextMenu(host: ContextMenuHost, canvasHost: HTMLElement): () => void {
    let secondaryPressInsideHost = false;
    const globalTarget = typeof window !== "undefined" ? window : undefined;

    const isInsideHost = (event: Event): boolean => {
        const target = event.target;
        if (target != null && host.contains(target as Node)) return true;
        const composedPath = (event as Event & { composedPath?: () => EventTarget[] }).composedPath;
        if (typeof composedPath === "function") {
            return composedPath.call(event).includes(host as unknown as EventTarget);
        }
        return false;
    };

    const onPointerDown = (event: Event) => {
        const pointer = event as Event & { button?: number };
        if (pointer.button === 2 && isInsideHost(event)) {
            secondaryPressInsideHost = true;
        }
    };

    const clearSecondaryPress = () => {
        secondaryPressInsideHost = false;
    };

    const onContextMenu = (event: Event) => {
        const target = event.target;
        const canMatchElement = typeof Element !== "undefined" && target instanceof Element;
        if (canMatchElement && target.closest("[data-molsysviewer-group-strip]")) return;
        if (canMatchElement && target.closest("[data-molsysviewer-context-menu]")) return;
        if (!secondaryPressInsideHost && !isInsideHost(event)) return;
        event.preventDefault();
        // Only stop propagation if the target is not inside the canvasHost,
        // allowing the canvas itself to receive its own contextmenu events.
        const isInsideCanvas = target && typeof canvasHost.contains === "function" && canvasHost.contains(target as Node);
        if (!isInsideCanvas) {
            event.stopPropagation();
        }
        secondaryPressInsideHost = false;
    };

    host.addEventListener("contextmenu", onContextMenu, true);
    globalTarget?.addEventListener("pointerdown", onPointerDown, true);
    globalTarget?.addEventListener("pointerup", clearSecondaryPress, true);
    globalTarget?.addEventListener("pointercancel", clearSecondaryPress, true);
    globalTarget?.addEventListener("contextmenu", onContextMenu, true);

    return () => {
        host.removeEventListener("contextmenu", onContextMenu, true);
        globalTarget?.removeEventListener("pointerdown", onPointerDown, true);
        globalTarget?.removeEventListener("pointerup", clearSecondaryPress, true);
        globalTarget?.removeEventListener("pointercancel", clearSecondaryPress, true);
        globalTarget?.removeEventListener("contextmenu", onContextMenu, true);
    };
}

/** Extracts annotation or measurement payload from a Mol* interaction event carrying a tooltip tag.
 *  Returns null when the event has no tooltip or the tag is unknown to both registries. */
export function resolveTooltipPayload(
    interactionKind: "hover" | "click",
    ev: any,
    annotations: { hasTag: (t: string) => boolean; getSpec: (t: string) => { text: string; atom_indices: number[] } | undefined },
    measurements: { hasTag: (t: string) => boolean; getSpec: (t: string) => { kind: string; atom_indices: number[] } | undefined },
): InteractionPayload | null {
    const tooltipTag = (ev?.current?.repr as any)?.props?.tooltip?.trim();
    if (!tooltipTag) return null;
    const event = interactionKind === "hover" ? "interaction_hover" : "interaction_click";
    if (annotations.hasTag(tooltipTag)) {
        const spec = annotations.getSpec(tooltipTag);
        return { event, kind: "annotation", tag: tooltipTag, text: spec?.text, atom_indices: spec?.atom_indices ?? [] };
    }
    if (measurements.hasTag(tooltipTag)) {
        const spec = measurements.getSpec(tooltipTag);
        return { event, kind: "measurement", tag: tooltipTag, measurement_name: spec?.kind, atom_indices: spec?.atom_indices ?? [] };
    }
    return null;
}

export function registerInteractionObservers(
    plugin: any,
    notify?: (msg: any) => void,
    openContextMenu?: (payload: ContextInteractionPayload) => void,
    onPrimaryClick?: (ev: any) => void,
    onSecondaryClick?: (ev: any) => void,
    onHover?: (ev: any) => void,
    notifyHover?: (ev: any) => void,
    notifyClick?: (ev: any) => void,
): void {
    const hover = plugin?.behaviors?.interaction?.hover;
    const click = plugin?.behaviors?.interaction?.click;
    if (typeof hover?.subscribe === "function") {
        // Mol* re-emits hover on every resolved pick (rate-limited by maxFps),
        // storing prevLoci but never using it to suppress. A mouse resting on one
        // atom therefore produced ~30 identical messages per second to Python.
        // Local UI still sees every tick through onHover/notifyHover; only the
        // Python-bound projection is deduplicated, and "hovered thing changed" is
        // the semantic a hover callback expects anyway.
        let lastHoverKey: string | null = null;
        hover.subscribe((ev: any) => {
            onHover?.(ev);
            if (notifyHover) {
                notifyHover(ev);
                return;
            }
            if (!notify) return;
            const payload = normalizeInteractionEvent("hover", ev);
            let key: string;
            try {
                key = JSON.stringify(payload);
            } catch {
                key = "";  // unserializable: never suppress
            }
            if (key !== "" && key === lastHoverKey) return;
            lastHoverKey = key;
            notify(payload);
        });
    }
    if (typeof click?.subscribe === "function") {
        click.subscribe((ev: any) => {
            // Mol* replays a no-button seed on subscription. It is not an
            // empty-canvas click and can overwrite Python's restored selection.
            if (ev?.button === ButtonsType.Flag.None && ev.buttons === ButtonsType.Flag.None && ev.page === undefined) return;
            if (isSecondaryButton(ev)) {
                const payload = normalizeContextInteractionEvent(ev);
                notify?.(payload);
                onSecondaryClick?.(ev);
                openContextMenu?.(payload);
                return;
            }
            onPrimaryClick?.(ev);
            if (notifyClick) {
                notifyClick(ev);
            } else {
                notify?.(normalizeInteractionEvent("click", ev));
            }
        });
    }
}

export function createMolSysViewerPluginSpec() {
    const spec = DefaultPluginSpec();
    const behaviors = (spec.behaviors ?? []).filter((behavior: any) =>
        behavior.transformer !== PluginBehaviors.Camera.FocusLoci
        && behavior.transformer !== PluginBehaviors.Representation.FocusLoci
    );
    return {
        ...spec,
        behaviors,
    };
}

/**
 * Controller that translates Python messages into Mol* actions and manages state refs.
 * Refactored to use specialized handlers for better maintainability.
 */
/** Pointer travel (px) past which a right-press counts as a drag, not a click. */
const CONTEXT_MENU_DRAG_THRESHOLD_PX = 5;

export class MolSysViewerController {
    presentResult?: (id: string, destination: "notebook" | "window") => Promise<string | void>;
    private readonly contextMenu: ViewerContextMenu;
    private readonly measurementTools: MeasurementToolController;
    private readonly activeSelection: ActiveSelectionController;
    private applyingSelectionProjection = false;
    private readonly toolStatusOverlay: ToolStatusOverlay;
    private readonly pointPlacement: PointPlacementOverlay;
    private readonly legendOverlay: LegendOverlay;
    private readonly trajectoryPlotOverlay: TrajectoryPlotOverlay;
    private readonly resultPlotOverlay: ResultPlotOverlay;
    private readonly webglStatusOverlay: WebGLStatusOverlay;
    private readonly systemSyncOverlay: SystemSyncOverlay;
    private systemSyncState: SystemSyncStateMessage["state"] = "synchronized";
    private webglContextLost = false;
    private readonly groupPanel: GroupPanel;
    private readonly addonsPanel: AddonsPanel;
    public readonly sharedShell?: FloatingPanelShell;
    private splitResizeObserver?: ResizeObserver;
    private canvasResizeSubscription?: { unsubscribe(): void };
    private pendingHtmlDownload: string | null = null;
    private pendingCameraIntent?: { release(): void };
    private cameraNavigationFactory?: () => CameraIntentApplication | undefined;
    public readonly canvasHost: HTMLDivElement;
    private readonly isPanelOnly: boolean;
    private readonly releaseFontAtlasUploads?: () => void;
    private canvasInsetAnimFrame: ReturnType<typeof requestAnimationFrame> | null = null;
    private canvasInsetFrom = { left: 0, right: 0 };
    private canvasInsetTo = { left: 0, right: 0 };
    private canvasInsetStart = 0;
    private readonly canvasInsetDuration = 160; // ms — must match panel slide duration
    private readonly releaseContextMenuSuppression?: () => void;
    private readonly releaseGlobalEscapeHandler?: () => void;
    private lastContextLoci: any = null;
    private helpOpener?: () => void;
    private lastContextPayload: ContextInteractionPayload | null = null;
    private lastHoverLoci: any = null;
    private lastHoverPayload: InteractionPayload | null = null;
    private hoverTelemetryEnabled = false;
    private pendingHoverPayload: InteractionPayload | null = null;
    private hoverDebounceTimer: ReturnType<typeof setTimeout> | null = null;
    private readonly hoverDebounceMs = 60;
    private lastPrimaryGroupClick: { key: string; time: number } | null = null;
    private savedSelections: SavedSelectionRecord[] = [];
    private annotationSummaries: AnnotationSummary[] = [];
    private annotationSettings: AnnotationSettings = { systemLoaded: false, activeSelectionCount: 0 };
    private measurementSummaries: MeasurementSummary[] = [];
    private measurementSettings: MeasurementSettings = {
        endpointPolicyDefault: "centroid",
        representativeAtoms: { protein: "CA", nucleic: "P", lipid: "P", other: "" },
        structureIndex: 0,
        systemLoaded: false,
    };
    private shapeSummaries: ShapeSummary[] = [];
    private layerSummaries: LayerSummary[] = [];
    private sectionSummaries: SectionSummary[] = [];
    private sectionSettings: SectionSettings = { activeSelectionCount: 0, systemLoaded: false };
    private shapeRenderStatuses = new Map<string, ShapeRenderStatus>();
    private dynamicRegionEvaluationInFlight: number | null = null;
    private dynamicRegionEvaluationPendingFrame: number | null = null;
    private dynamicRegionEvaluationAppliedFrame: number | null = null;
    private dynamicRegionObservedFrame: number | null = null;
    private dynamicRegionRequestSequence = 0;
    private dynamicRegionRequestId: number | null = null;
    private dynamicRegionRequests = new Map<number, number>();
    private disposed = false;
    private capturePresentation?: CapturePresentationFence;
    private addonsScene: { styleTag?: string; preset?: string; figurePreset?: string; figureScale?: number; figureVariants?: string[]; figureBackground?: string } | null = null;
    private addonsList: AddonRuntimeSummary[] = [];
    private addonWorkspaces: WorkspaceRuntime[] = [];
    private addonPanels: AddonPanelRuntime[] = [];
    private addonRuntimeInitialized = false;
    private addonSections: AddonSectionRuntime[] = [];
    private addonContextActions: AddonContextActionRuntime[] = [];
    private addonContextItems: AddonContextItemRuntime[] = [];
    private addonDiagnostics: AddonDiagnosticRuntime[] = [];
    private addonsActive: { section: "annotations" | "measurements" | "shapes"; tag: string } | null = null;
    private addonsContext: { section: "annotations" | "measurements" | "shapes"; tag: string } | null = null;
    private syncingPanelExpansion = false;
    private lastPanelMode: "navigate" | "addons" = "navigate";
    private lastCorePanelMode: "navigate" | "addons" = "navigate";
    private currentWorkspace = "core";
    private readonly currentWorkspacePanelByWorkspace = new Map<string, string>();
    private activePanelMsgListeners: Array<(msg: any) => void> = [];
    private activePanelCleanup: (() => void) | null = null;
    private activePanelWidgetKey: string | null = null;
    private readonly addonListeners = new Map<string, Map<string, Array<(payload: any) => void>>>();

    public registerAddonListener(addonName: string, eventName: string, cb: (payload: any) => void) {
        if (!this.addonListeners.has(addonName)) {
            this.addonListeners.set(addonName, new Map());
        }
        const addonEvents = this.addonListeners.get(addonName)!;
        if (!addonEvents.has(eventName)) {
            addonEvents.set(eventName, []);
        }
        addonEvents.get(eventName)!.push(cb);
    }

    public unregisterAddonListener(addonName: string, eventName: string, cb: (payload: any) => void) {
        const addonEvents = this.addonListeners.get(addonName);
        if (!addonEvents) return;
        const callbacks = addonEvents.get(eventName);
        if (!callbacks) return;
        const idx = callbacks.indexOf(cb);
        if (idx >= 0) {
            callbacks.splice(idx, 1);
        }
    }

    private readonly layoutChangeListeners: Array<(state: { isSplit: boolean, isAmbient: boolean, visible: boolean, expanded: boolean }) => void> = [];
    public registerLayoutChangeListener(cb: (state: { isSplit: boolean, isAmbient: boolean, visible: boolean, expanded: boolean }) => void) {
        this.layoutChangeListeners.push(cb);
        return () => {
            const index = this.layoutChangeListeners.indexOf(cb);
            if (index >= 0) this.layoutChangeListeners.splice(index, 1);
        };
    }
    public triggerLayoutChange(state: { isSplit: boolean, isAmbient: boolean, visible: boolean, expanded: boolean }) {
        for (const cb of this.layoutChangeListeners) {
            try { cb(state); } catch (e) { console.error("Error in layout change listener", e); }
        }
    }

    private triggerLocalAddonEvent(eventName: string, payload: any) {
        for (const [addonName, addonEvents] of this.addonListeners) {
            const callbacks = addonEvents.get(eventName);
            if (callbacks) {
                for (const cb of callbacks) {
                    try { cb(payload); } catch (e) { console.error(`Error in local addon listener for ${addonName}:${eventName}`, e); }
                }
            }
        }
    }
    private emitDebouncedHover(payload: InteractionPayload) {
        if (!this.hoverTelemetryEnabled) return;
        this.pendingHoverPayload = payload;
        if (this.hoverDebounceTimer !== null) clearTimeout(this.hoverDebounceTimer);
        this.hoverDebounceTimer = setTimeout(() => {
            this.hoverDebounceTimer = null;
            const latest = this.pendingHoverPayload;
            this.pendingHoverPayload = null;
            if (latest && this.hoverTelemetryEnabled) this.notify?.(latest);
        }, this.hoverDebounceMs);
    }

    public setHoverTelemetryEnabled(enabled: boolean) {
        if (enabled === this.hoverTelemetryEnabled) return;
        this.hoverTelemetryEnabled = enabled;
        if (enabled) return;
        if (this.hoverDebounceTimer !== null) clearTimeout(this.hoverDebounceTimer);
        this.hoverDebounceTimer = null;
        this.pendingHoverPayload = null;
    }

    private static showInitFailureOverlay(target: HTMLElement, message: string) {
        const overlay = document.createElement("div");
        overlay.setAttribute("data-molsysviewer-error", "webgl");
        Object.assign(overlay.style, {
            position: "absolute",
            inset: "0",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            padding: "24px",
            textAlign: "center",
            background: "rgba(10, 10, 10, 0.78)",
            color: "#f2f2f2",
            fontFamily: "\"IBM Plex Sans\", system-ui, sans-serif",
            fontSize: "14px",
            lineHeight: "1.4",
            zIndex: "10",
            pointerEvents: "none",
        });
        overlay.textContent = message;
        target.appendChild(overlay);
    }

    static async create(target: HTMLElement, notify?: (msg: any) => void, existingCanvas?: HTMLCanvasElement, options?: { panelModeStyle?: string, model?: any, onPanelPopClick?: () => void, isPanelOnly?: boolean, supportsStudioImages?: boolean, hasInitialStructures?: boolean, hasAuthority?: boolean }): Promise<MolSysViewerController> {
        // Wrap the Mol* canvas in a host div so panels can shift it without
        // resizing the outer target element.  No CSS transition here — inset
        // animation is driven frame-by-frame via rAF so Mol*'s ResizeObserver
        // fires on every frame and keeps the molecule in sync with the panel.
        const canvasHost = document.createElement("div");
        Object.assign(canvasHost.style, {
            position: "absolute",
            top: "0",
            left: "0",
            right: "0",
            bottom: "0",
        });
        target.appendChild(canvasHost);

        const canvas = existingCanvas ?? document.createElement("canvas");
        if (!existingCanvas) {
            canvas.style.width = "100%";
            canvas.style.height = "100%";
            canvas.style.display = "block";
            canvasHost.appendChild(canvas);
        } else if (existingCanvas.parentElement !== canvasHost) {
            canvasHost.appendChild(existingCanvas);
        }

        const plugin = new PluginContext(createMolSysViewerPluginSpec());
        await plugin.init();

        // Register custom colour themes after plugin init.
        plugin.representation.structure.themes.colorThemeRegistry.add(MsvPerAtomColorThemeProvider);
        plugin.representation.structure.themes.colorThemeRegistry.add(MsvPhysicochemicalColorThemeProvider);

        const init = (plugin as any).initViewerAsync ?? (plugin as any).initViewer;
        let ok = false;
        if (typeof init === "function") {
            const result = init.call(plugin, canvas, canvasHost);
            ok = typeof result?.then === "function" ? await result : !!result;
        } else {
            console.error("[MolSysViewer] Plugin init function not found (initViewer/initViewerAsync missing)");
        }
        if (!ok) {
            const message = "WebGL unavailable / GPU driver mismatch. Mol* viewer failed to initialize.";
            console.error("[MolSysViewer] Failed to init Mol* viewer");
            MolSysViewerController.showInitFailureOverlay(target, message);
            notify?.({ event: "viewer_init_failed", reason: "webgl", message });
        }
        // Studio-only endpoints keep native parameter state, but their hidden
        // canvas has no molecular scene to animate. The associated visible
        // canvas owns drawing, playback and correlated scientific captures.
        if (options?.isPanelOnly) plugin.animationLoop.stop({ noDraw: true });
        MolSysViewerController.takeCameraAuthority(plugin);
        // Visible translucent geometry must remain addressable. Keep a positive
        // threshold so ownership masks (zero opacity) are still excluded.
        plugin.canvas3d?.setProps({ renderer: { pickingAlphaThreshold: 0.01 } });

        return new MolSysViewerController(plugin, target, notify, canvasHost, options);
    }

    /**
     * Stop Mol* deriving camera bounds from whatever the scene happens to be.
     *
     * `scene_contracts.md` Contract S9. A scene mutation leaves the scene
     * transiently empty (a representation swap: up to ~1.25s for 181L's cartoon,
     * because `commit()` returns long before the geometry arrives). Mol* then
     * re-derives the camera bounds from nothing, and the trackball's
     * `checkDistances()` — which runs on *every frame*, not only on input —
     * clamps the camera to those bounds and writes `camera.position`. The bounds
     * recover with the geometry; the camera does not. Measured: the camera moved
     * from 79.79 to exactly 10, leaving the user inside the molecule with the
     * wheel unable to zoom out.
     *
     * There are two bounds, and `checkDistances` takes the smaller:
     *
     * - `camera.state.radiusMax`, re-derived on every commit from
     *   `scene.boundingSphere` (`canvas3d.js:744`) — keyed on the scene being
     *   *empty*. `manualReset` gates that line, so the collapse stops being
     *   something to avoid and becomes impossible by construction, whatever the
     *   timing. That is the point: a guard held for the duration of a mutation
     *   would have to be remembered at every present and future call site.
     * - the trackball's own `p.maxDistance`, set from the *visible* bounding
     *   sphere as `max(10 * radius, 20)` (`canvas3d.js:678-685`) — keyed on
     *   nothing being *visible*, so hiding is as damaging as emptying, and not
     *   guarded by the `radius > 0` its neighbour uses. Turning the auto-adjust
     *   off leaves it at its `1e150` default and, as a bonus, makes
     *   `resolveCameraReset` a no-op on an empty scene — which closes the hole
     *   that `manualReset` cannot, since `requestCameraReset` sets the reset flag
     *   directly and is reachable from our own "Reset view".
     *
     * The cost is deliberate and accepted: Mol* no longer re-frames
     * opportunistically when geometry appears outside the view. That behaviour is
     * the same species as this defect — Mol* moving the camera on its own reading
     * of a scene we are in the middle of changing — so losing it is consistency,
     * not a concession. Framing is now ours to ask for, in `frameLoadedStructure`.
     *
     * Both params are `isHidden` in Mol*. They are typed, so removal breaks the
     * build; a change of *semantics* would remove this protection silently, which
     * is why the invariant is also checked at runtime (`reportStrandedCamera`).
     */
    private static takeCameraAuthority(plugin: PluginContext): void {
        try {
            plugin.canvas3d?.setProps({
                camera: { manualReset: true },
                trackball: { autoAdjustMinMaxDistance: { name: "off", params: {} } },
            } as any);
        } catch (error) {
            // Non-fatal: without this the viewer still works, it is just exposed
            // to the defect above. Loud, because silence is how it was missed.
            console.error("[MolSysViewer] could not take camera authority", error);
        }
    }

    public readonly loader: LoaderHandlers;
    public readonly annotations: AnnotationHandlers;
    public readonly measurements: MeasurementHandlers;
    public readonly interactions: InteractionHandlers;
    private interactionSummaries: InteractionSummary[] = [];
    public readonly shapes: ShapeHandlers;
    public readonly boxDisplay: BoxDisplayHandler;
    public readonly scene: SceneHandlers;
    public readonly state: StateHandlers;
    public readonly trajectory: TrajectoryHandlers;
    private readonly comparison: TrajectoryComparison;
    private comparisonSettings: SetTrajectoryComparisonMessage["comparison"] = null;
    private comparisonRevision = 0;
    public readonly movie: MovieHandlers;
    public readonly moviePreviewClock = new MoviePreviewClock();

    private currentStructure?: StateObjectRef; // Ref to structure root
    private loadedStructure?: LoadedStructure; // Loaded structure bundle
    private currentActiveSelection: ActiveSelectionPayload | null = null;
    private contextHistoryState = { canUndo: false, canRedo: false };
    private lastMeasurementSummary: LastMeasurementSummary | null = null;
    private measurementTagCounter = 0;
    private welcomeCard: HTMLDivElement | null = null;
    private welcomeDismissed = false;
    private structureLoadPending = false;
    private readonly model?: any;

    private localViewerMode = "standard";
    private localControlsMode = "compact";
    private localPanelModeStyle = "drawer";

    getViewerMode(): string {
        return normalizeViewerMode(this.model ? this.model.get("viewer_mode") : this.localViewerMode);
    }
    getControlsMode(): string {
        return normalizeControlsMode(this.model ? this.model.get("controls_mode") : this.localControlsMode);
    }
    /** Initial UI projection for another canvas of this session. */
    getCanvasUiState(): Record<string, unknown> {
        return {
            viewer_mode: this.getViewerMode(),
            controls_mode: this.getControlsMode(),
            panel_mode_style: this.getPanelModeStyle(),
            ...Object.fromEntries([
                "show_controls", "autohide_controls", "autohide_scope",
                "controls_position", "controls_position_fullscreen",
            ].filter(trait => this.model?.get(trait) !== undefined)
                .map(trait => [trait, this.model.get(trait)])),
        };
    }
    getPanelModeStyle(): string {
        return this.model ? (this.model.get("panel_mode_style") || "drawer") : this.localPanelModeStyle;
    }

    getActivePanel(): "navigate" | "addons" | null {
        if (this.groupPanel.isExpanded()) return "navigate";
        if (this.addonsPanel.isExpanded()) return "addons";
        return null;
    }
    canPopoutPanel(): boolean { return !!this.initOptions?.onPanelPopClick; }
    hasPythonAuthority(): boolean { return this.initOptions?.hasAuthority !== false; }

    private savedHostPanelState: any = null;

    public saveHostPanelState(): void {
        if (this.sharedShell) {
            this.savedHostPanelState = {
                isSplit: this.sharedShell.isSplit,
                isAmbient: this.sharedShell.isAmbient,
                minimized: this.sharedShell.minimized,
                expanded: this.groupPanel.isExpanded() || this.addonsPanel.isExpanded(),
                activePanel: this.getActivePanel(),
            };
        }
    }

    /**
     * How large a popped-out panel window should open.
     *
     * Uses the shell's proportional sizing operation so popup and floating
     * defaults cannot drift into separate sets of constants.
     *
     * Clamped to the screen, with a floor, so a small or oddly-shaped widget
     * cannot produce a window too cramped to use.
     */
    getPanelPopupSize(): { width: number; height: number } {
        const hostWidth = this.host.clientWidth || 0;
        const hostHeight = this.host.clientHeight || 0;
        const preferred = getFloatingPanelSize(hostWidth || 1400, hostHeight || 1000, !!document.fullscreenElement?.contains(this.host));
        const preferredWidth = preferred.width;
        // A little more height than the panel itself: the window has title-bar
        // chrome the panel does not, and it comes out of the content otherwise.
        const preferredHeight = preferred.height + 60;

        const screenWidth = window.screen?.availWidth ?? preferredWidth;
        const screenHeight = window.screen?.availHeight ?? preferredHeight;
        return {
            width: Math.round(Math.max(420, Math.min(preferredWidth, screenWidth - 40))),
            height: Math.round(Math.max(560, Math.min(preferredHeight, screenHeight - 60))),
        };
    }

    /**
     * The molecular hierarchy this endpoint derived, for relaying to a pop-out.
     *
     * The System subpanel is the one Studio section built from the structure
     * rather than from a Python summary, so a panel-only window — which has no
     * structure by design — rendered it empty. It used to work only because the
     * pre-R2 pop-out replayed the whole command log and built a second full copy
     * of the structure in a window with no canvas to draw it on.
     *
     * Relaying the derived list instead costs one entry per *group* (302 for
     * 181L) and, more importantly, keeps a single producer:
     * `buildGroupItemsFromStructure`. Projecting it from Python would have meant
     * two derivations of one shape with nothing forcing them to agree — and the
     * disagreement would be silent, because `chain_indices` and `entity_indices`
     * here are Mol*'s internal indices, not MolSysMT's, and they travel in
     * selection payloads.
     */
    getHierarchyItems(): GroupSelectionItem[] {
        return this.activeSelection.getAllAvailableItems();
    }

    /**
     * Adopt a hierarchy derived elsewhere. Only meaningful for an endpoint with
     * no structure of its own: a host always derives its own and must not be
     * told, or the two could disagree.
     */
    setHierarchyItems(items: GroupSelectionItem[]): void {
        if (!Array.isArray(items) || this.currentStructure) return;
        this.activeSelection.setAllAvailableItems(items);
        this.groupPanel.setHierarchyItems(items);
    }

    public restoreHostPanelState(): void {
        if (this.sharedShell && this.savedHostPanelState) {
            this.sharedShell.setSplit(this.savedHostPanelState.isSplit);
            this.sharedShell.setAmbient(this.savedHostPanelState.isAmbient);
            this.sharedShell.setVisible(true);
            this.setPanelMode(this.savedHostPanelState.activePanel, this.savedHostPanelState.expanded);
        } else if (this.sharedShell) {
            this.sharedShell.setVisible(true);
        }
    }

    setViewerMode(mode: string) {
        if (mode === "classic" || mode === "integrated") mode = "standard"; // Historical projections only.
        const presets: Record<string, [string, string]> = {
            standard: ["compact", "integrated"], cinema: ["cinema", "integrated"],
        };
        if (!presets[mode]) return;
        if (this.model) {
            this.model.set("viewer_mode", mode);
            this.model.save_changes();
        } else {
            this.localViewerMode = mode;
        }
        this.setPanelModeStyle(presets[mode][1]);
        this.setControlsMode(presets[mode][0]);
    }
    setControlsMode(mode: string) {
        mode = normalizeControlsMode(mode);
        if (this.model) {
            this.model.set("controls_mode", mode);
            this.model.save_changes();
        } else {
            this.localControlsMode = mode;
        }
    }
    setPanelModeStyle(style: string) {
        if (this.model) {
            this.model.set("panel_mode_style", style);
            this.model.save_changes();
        } else {
            this.localPanelModeStyle = style;
        }
    }

    setCanvasVisibility(visible: boolean) {
        if (this.canvasHost) {
            if (!visible) this.pointPlacement?.cancel();
            this.canvasHost.style.display = visible ? "block" : "none";
            this.sharedShell?.setCanvasHidden(!visible);
            this.updateCanvasInsets();
        }
    }

    /** Retire the gesture while its connector can still deliver cancellation. */
    cancelPointPlacement(): void { this.pointPlacement.cancel(); }

    // Getters for scene state delegated to scene handler
    get isSpinActive() { return this.scene.isSpinActive; }
    get isSwingActive() { return this.scene.isSwingActive; }
    get isDarkMode() { return this.scene.isDarkMode; }

    private nextMeasurementTag(): string {
        this.measurementTagCounter += 1;
        return `measurement_${this.measurementTagCounter}`;
    }

    private constructor(public readonly plugin: PluginContext, private readonly host: HTMLElement, private readonly notify?: (msg: any) => void, canvasHost?: HTMLDivElement, private readonly initOptions?: { panelModeStyle?: string, viewerMode?: string, controlsMode?: string, isAmbient?: boolean, isSplit?: boolean, model?: any, isPanelOnly?: boolean, supportsStudioImages?: boolean, onPanelPopClick?: () => void, hasInitialStructures?: boolean, hasAuthority?: boolean }) {
        if (plugin.canvas3d) this.releaseFontAtlasUploads = installFontAtlasUploads(plugin.canvas3d.webgl);
        this.model = initOptions?.model;
        this.isPanelOnly = !!initOptions?.isPanelOnly;
        // Initial scene replay starts after controller/panel setup. Its molecular
        // input is already known, so every empty-state update in that interval
        // belongs to a pending load. Loader cleanup (or explicit clear) releases
        // the state on success/failure, just as for later system replacements.
        this.structureLoadPending = !!initOptions?.hasInitialStructures;
        if (initOptions?.viewerMode) {
            this.localViewerMode = initOptions.viewerMode;
        }
        if (initOptions?.controlsMode) {
            this.localControlsMode = initOptions.controlsMode;
        }
        if (initOptions?.panelModeStyle) {
            this.localPanelModeStyle = initOptions.panelModeStyle;
        }
        this.canvasHost = canvasHost ?? (() => { const d = document.createElement("div"); host.appendChild(d); return d; })();
        this.pointPlacement = new PointPlacementOverlay(this.canvasHost, event => this.notify?.(event),
            () => { if (!this.disposed) this.updateWelcomeState(); });
        if (this.isPanelOnly) {
            this.canvasHost.style.display = "none";
        }
        this.injectGlobalStyles();
        const emitInteractionEvent = (msg: any) => {
            if (msg?.event === "interaction_hover") {
                this.emitDebouncedHover(msg as InteractionPayload);
                return;
            }
            if (msg?.event === "interaction_tool_state") {
                if (msg?.status === "started" || msg?.status === "progress") {
                    this.toolStatusOverlay.update({
                        action: msg.action,
                        pickedCount: msg.picked_count,
                        requiredPicks: msg.required_picks,
                        remainingPicks: msg.remaining_picks,
                        endpointPolicy: msg.endpoint_policy,
                    });
                } else {
                    this.toolStatusOverlay.update({ action: null });
                }
            } else if (msg?.event === "interaction_active_selection_changed") {
                this.currentActiveSelection = msg;
                this.groupPanel.updateSelection(msg);
                this.syncVisualSelection(msg);
                this.triggerLocalAddonEvent("selection-changed", msg);
            } else if (msg?.event === "interaction_measurement_created") {
                this.lastMeasurementSummary = {
                    action: msg.action,
                    picked_count: msg.picked_count,
                };
            }
            if (msg?.event !== "interaction_active_selection_changed" || !this.applyingSelectionProjection) this.notify?.(msg);
        };

        this.toolStatusOverlay = new ToolStatusOverlay(host);
        this.legendOverlay = new LegendOverlay(host);
        this.trajectoryPlotOverlay = new TrajectoryPlotOverlay(host, (frame) => {
            void this.trajectory.setTrajectoryFrame(frame);
            // A plot click is the same user navigation intent as the slider.
            // Keep raw/render projections silent to avoid authority feedback.
            if (this.hasPythonAuthority()) {
                const intent = trajectorySyncToAuthority({ op: "set_trajectory_frame", index: frame });
                if (intent) this.notify?.(intent);
            }
        }, undefined, tag => this.notify?.({ event: "trajectory_plot_hidden", tag }));
        this.resultPlotOverlay = new ResultPlotOverlay(host,
            message => this.notify?.(message),
            () => this.systemSyncState === "synchronized",
            id => {
                const open = this.presentResult || (window as any).molsysviewer_present_result;
                return open ? open(id, "notebook") : Promise.reject(new Error("Display the source View again to open its result."));
            });
        this.webglStatusOverlay = new WebGLStatusOverlay(host);
        this.systemSyncOverlay = new SystemSyncOverlay(host, () => this.notify?.({
            event: "interaction_context_action", action: "sync_system_edits",
        }));
        new HoverTooltip(host, plugin);
        this.measurementTools = new MeasurementToolController(plugin, emitInteractionEvent, async ({ action, picks_atom_indices, endpoint_policy }) => {
            const tag = this.nextMeasurementTag();
            const structure = this.getStructureData();
            const measurementOptions = this.measurements.buildMeasurementOptions(
                picks_atom_indices,
                endpoint_policy,
                structure,
            );
            const value = this.measurements.computeMeasurementValue(picks_atom_indices, measurementOptions, structure);
            const options = {
                tag,
                picks_atom_indices,
                endpoint_policy: measurementOptions.endpoint_policy,
                endpoint_kinds: measurementOptions.endpoint_kinds,
                endpoint_labels: measurementOptions.endpoint_labels,
                endpoint_atom_indices: measurementOptions.endpoint_atom_indices,
            };
            if (action === "distance") {
                await this.measurements.addDistance({ op: "add_distance_measurement", tag, options });
            } else if (action === "angle") {
                await this.measurements.addAngle({ op: "add_angle_measurement", tag, options });
            } else {
                await this.measurements.addDihedral({ op: "add_dihedral_measurement", tag, options });
            }
            return {
                tag,
                endpoint_policy: measurementOptions.endpoint_policy,
                endpoint_kinds: measurementOptions.endpoint_kinds,
                endpoint_labels: measurementOptions.endpoint_labels,
                endpoint_atom_indices: measurementOptions.endpoint_atom_indices,
                value,
            };
        });
        const floatingPanels = initOptions?.panelModeStyle === "floating" || 
                               initOptions?.panelModeStyle === "floating-unified" || 
                               initOptions?.panelModeStyle === "integrated" ||
                               initOptions?.panelModeStyle === "ambient" ||
                               initOptions?.panelModeStyle === "split";
        const floatingUnified = initOptions?.panelModeStyle === "floating-unified" || 
                                initOptions?.panelModeStyle === "integrated" ||
                                initOptions?.panelModeStyle === "ambient" ||
                                initOptions?.panelModeStyle === "split";

        let sharedShell: FloatingPanelShell | undefined = undefined;
        if (floatingUnified) {
            sharedShell = new FloatingPanelShell(host, { 
                title: "Studio", 
                panelModeStyle: initOptions?.panelModeStyle,
                onPanelPopClick: initOptions?.onPanelPopClick,
                onFullscreenClick: () => { void this.toggleFullscreen(); },
                isPanelOnly: this.isPanelOnly,
            });
            if (this.isPanelOnly) {
                sharedShell.setSplit(true);
                sharedShell.setVisible(true);
                sharedShell.setExpanded(true);
            } else {
                if (initOptions?.isAmbient !== undefined) {
                    sharedShell.setAmbient(initOptions.isAmbient);
                }
                if (initOptions?.isSplit !== undefined) {
                    sharedShell.setSplit(initOptions.isSplit);
                }
            }
            // Close button of the shared shell collapses both panels (or closes the window in isPanelOnly)
            sharedShell.toggleButton.addEventListener("click", (event) => {
                event.preventDefault();
                event.stopPropagation();
                if (this.isPanelOnly) {
                    try { window.close(); } catch (e) {}
                } else {
                    this.collapsePanels();
                }
            });
            sharedShell.setVisible(true);
            this.sharedShell = sharedShell;
            sharedShell.onLayoutChange = state => {
                this.updateCanvasInsets();
                this.triggerLayoutChange(state);
            };

            if (floatingUnified && !this.isPanelOnly) {
                sharedShell.onResize = () => {
                    this.updateCanvasInsets();
                };

                const ro = new ResizeObserver(() => {
                    this.updateCanvasInsets();
                    sharedShell?.clampPosition();
                });
                ro.observe(host);
                this.splitResizeObserver = ro;
            }
        }

        this.activeSelection = new ActiveSelectionController(emitInteractionEvent);
        this.comparison = new TrajectoryComparison(plugin, () => this.state.getComparisonStyles(), (event, frame, reference) => {
            if (this.measurementTools.isActive() || this.pointPlacement.active) return;
            if (reference) {
                const atoms = lociToAtomIndices(event.current?.loci);
                const picked = new Set(atoms);
                const mapped = reference.atom_pairs.filter(([, right]) => picked.has(right)).map(([left]) => left);
                if (mapped.length) this.activeSelection.setFromAtomIndices(mapped, this.getStructureData());
                this.comparison.markReference(atoms);
                this.groupPanel.setComparisonPick(atoms.length, mapped.length);
                return;
            }
            this.activeSelection.handlePrimaryClick(event);
            emitInteractionEvent({ ...normalizeInteractionEvent("click", event), structure_index: frame, viewport: "reference" });
        }, comparison_camera => emitInteractionEvent({ event: "camera_snapshot", comparison_camera }));
        this.groupPanel = new GroupPanel(host, (items, op) => {
            this.activeSelection.setItems(items, op);
        }, (item, modifiers) => {
            this.activeSelection.handleItemClick(item, modifiers);
        }, (item) => {
            const loci = this.groupPanel.focusItem(item);
            if (loci) void this.focusLoci(loci);
        }, (item) => {
            if (!item) {
                this.plugin.managers.interactivity.lociHighlights.clearHighlights();
                emitInteractionEvent({ event: "interaction_hover", kind: "empty" });
                return;
            }
            const loci = this.groupPanel.focusItem(item);
            if (!loci) return;
            this.plugin.managers.interactivity.lociHighlights.highlightOnly({ loci }, false);
            emitInteractionEvent({
                event: "interaction_hover",
                kind: "structure",
                atom_indices: item.atom_indices,
            });
        }, (item, pageX, pageY) => {
            this.openContextMenuForItem(item, pageX, pageY, emitInteractionEvent);
        }, (target, pageX, pageY) => {
            if (target.kind === "annotation") {
                this.openContextMenuForAnnotation(target, pageX, pageY, emitInteractionEvent);
            }
        }, (tag) => {
            const saved = this.savedSelections.find((item) => item.tag === tag);
            if (!saved) return;
            this.activeSelection.setFromAtomIndices(saved.atom_indices, this.getStructureData());
        }, (tag) => {
            const region = this.state.getRegionSummaries().find((item) => item.tag === tag);
            if (!region) return;
            this.focusTarget({ atom_indices: region.atom_indices });
        }, (action, details) => {
            if (action === "export_html") {
                this.pendingHtmlDownload = `html-${Date.now()}-${Math.random().toString(36).slice(2)}`;
                details = { ...details, request_id: this.pendingHtmlDownload };
            }
            if (action === "download_image") {
                this.downloadViewportImage();
                return;
            }
            if (action === "cancel_image_download") { this.cancelImageDownload(); return; }
            if (action === "reset_view") {
                void this.resetView();
                return;
            }
            if (action === "undo_active_selection") {
                emitInteractionEvent({ event: "scene_history_undo" });
                return;
            }
            if (action === "redo_active_selection") {
                emitInteractionEvent({ event: "scene_history_redo" });
                return;
            }
            if (action === "begin_scene_history_coalescing") {
                emitInteractionEvent({ event: "scene_history_coalescing_begin" });
                return;
            }
            if (action === "end_scene_history_coalescing") {
                emitInteractionEvent({ event: "scene_history_coalescing_end" });
                return;
            }
            if (action === "selection_query_preview_request") {
                emitInteractionEvent({
                    event: "selection_query_preview_request",
                    ...details,
                });
                return;
            }
            if (action === "create_section_from_selection") {
                details = { ...details, camera_forward: getCameraDirection() };
            }
            emitInteractionEvent({
                event: "interaction_context_action",
                action,
                ...details,
            });
        }, { sharedShell, floating: floatingPanels, model: this.model,
             hasAuthority: this.initOptions?.hasAuthority !== false,
             initialHasSystem: this.initOptions?.hasInitialStructures,
             canCompare: this.hasPythonAuthority() && !this.isPanelOnly });
        const addonsOptions: any = sharedShell ? { sharedShell } : (floatingPanels ? { floating: true } : {});
        addonsOptions.model = this.model;
        addonsOptions.onAction = (action: string, details: any) => {
            emitInteractionEvent({
                event: "interaction_context_action",
                action,
                ...details,
            });
            if (this.initOptions?.hasAuthority === false && action === "addon_register_module") {
                throw new Error("Registering an add-on needs a running MolSysViewer session.");
            }
        };
        this.addonsPanel = new AddonsPanel(host, addonsOptions);
        // Workspaces and absolute shapes do not require a molecular system.
        this.addonsPanel.setVisible(true);
        if (this.isPanelOnly) {
            this.groupPanel.setExpanded(true);
            this.groupPanel.setImageSource(this.initOptions?.supportsStudioImages ? "associated" : "unavailable");
        }
        this.refreshPanelWorkspaceChrome();
        this.groupPanel.setOnExpandedChange((expanded) => {
            this.handlePanelExpansionChanged("navigate", expanded);
        });
        this.groupPanel.setOnNavigateToSettings(() => {
            this.setPanelMode("addons", true);
            this.selectWorkspace("core");
        });
        this.addonsPanel.setOnExpandedChange((expanded) => {
            this.handlePanelExpansionChanged("addons", expanded);
        });
        const getCameraDirection = (): [number, number, number] => {
            const snap = this.plugin.canvas3d?.camera.getSnapshot?.();
            if (!snap) return [0, 0, -1];
            const dx = snap.target[0] - snap.position[0];
            const dy = snap.target[1] - snap.position[1];
            const dz = snap.target[2] - snap.position[2];
            const len = Math.sqrt(dx * dx + dy * dy + dz * dz) || 1;
            return [dx / len, dy / len, dz / len];
        };
        this.contextMenu = new ViewerContextMenu(host, emitInteractionEvent, (action, target, details) => {
            if (action === "show_help") { this.helpOpener?.(); return true; }
            if (action === "focus_all") {
                const structure = this.getStructureData();
                if (structure) void this.focusLoci(Structure.Loci(structure));
                return true;
            }
            if (action === "open_region_in_studio") {
                if (!details?.tag) return true;
                if (this.currentWorkspace !== "core") this.selectWorkspace("core");
                this.setPanelMode("navigate", true); this.groupPanel.openRegionObject(details.tag);
                return true;
            }
            if (action === "edit_object_in_studio" || action === "edit_annotation_text") {
                if (!["annotation", "shape", "measurement"].includes(target.kind) || !("tag" in target) || !target.tag) return true;
                if (this.currentWorkspace !== "core") this.selectWorkspace("core");
                this.setPanelMode("navigate", true);
                this.groupPanel.openContextObject(target.kind as "annotation" | "shape" | "measurement", target.tag, action === "edit_annotation_text");
                return true;
            }
            if (action === "inspect_picked_interaction" || action === "edit_interaction_in_studio") {
                if (target.kind !== "interaction" || !target.tag) return true;
                if (this.currentWorkspace !== "core") this.selectWorkspace("core");
                this.setPanelMode("navigate", true); this.groupPanel.openSection("interactions");
                if (action === "inspect_picked_interaction") this.groupPanel.inspectInteractionOccurrence(target.tag, target.entity_ref);
                else this.groupPanel.openInteractionObject(target.tag);
                return true;
            }
            if (action === "inspect_target" || action === "open_shapes_for_target" || action === "open_interactions_for_target") {
                if (target.kind !== "structure" || !target.atom_indices.length) return true;
                if (this.currentWorkspace !== "core") this.selectWorkspace("core");
                this.setPanelMode("navigate", true);
                if (action === "inspect_target") {
                    this.groupPanel.inspectContextTarget(target, this.isPanelOnly ? undefined : this.interactions.currentFrame);
                    this.groupPanel.openSection("system");
                } else if (action === "open_shapes_for_target") {
                    this.groupPanel.stageShapeContext(target.atom_indices);
                    this.groupPanel.openSection("shapes");
                } else {
                    this.groupPanel.stageInteractionContext(target.atom_indices, details?.workflow === "calculate");
                    this.groupPanel.openSection("interactions");
                }
                return true;
            }
            if (action === "select_context_target" || action === "create_region_from_target" || action === "create_annotation_from_target") {
                // The one backend dispatcher resolves canonical atom/group/chain scope.
                // A popped-out Studio has no local trajectory geometry; its
                // topology actions do not claim the host's frame is zero.
                if (details && !this.isPanelOnly) details.structure_index = this.interactions.currentFrame;
                return;
            }
            if (action === "focus_target") {
                if (target.kind !== "empty" && !target.atom_indices.length && target.focusable && this.lastContextLoci) {
                    void this.focusLoci(this.lastContextLoci);
                    return true;
                }
                this.focusTarget(target);
                return;
            }
            if (action === "focus_region") {
                const tag = typeof details?.tag === "string" ? details.tag : null;
                if (!tag) return;
                const region = this.state.getRegionSummaries().find((item) => item.tag === tag);
                if (!region) return;
                this.focusTarget({ atom_indices: region.atom_indices });
                return;
            }
            if (action === "focus_selection") {
                this.focusCurrentSelection();
                return;
            }
            if (action === "hide_measurement") {
                // ViewerContextMenu owns the single backend notification.
                return;
            }
            if (action === "delete_measurement") {
                return;
            }
            if (action === "activate_selection") {
                return;
            }
            if (action === "clear_selection") {
                this.activeSelection.clear();
                return true;
            }
            if (action === "toggle_canvas_visibility") {
                const isHidden = this.canvasHost.style.display === "none";
                this.setCanvasVisibility(isHidden);
                return true;
            }
            if (action === "reset_view") {
                void this.resetView();
                return;
            }
            if (action === "toggle_background") {
                void this.toggleBackground(details?.mode);
                return;
            }
            if (action === "toggle_spin") {
                void this.toggleSpin(details?.enabled);
                return;
            }
            if (action === "toggle_swing") {
                void this.toggleSwing(details?.enabled);
                return;
            }
            if (action === "open_navigate") {
                if (this.currentWorkspace !== "core") this.selectWorkspace("core");
                this.setPanelMode("navigate", true);
                if (details?.studio_section) this.groupPanel.openSection(details.studio_section);
                return true;
            }
            if (action === "open_workbench") {
                this.setPanelMode("addons", true);
                return true;
            }
            if (action === "set_viewer_mode") {
                const mode = details?.text;
                if (mode) {
                    this.setViewerMode(mode);
                    this.refreshNavigatePanel();
                    this.refreshAddonsPanel();
                }
                return true;
            }
            if (action === "toggle_region_visibility" || action === "toggle_region_enabled") {
                return;
            }
            if (action === "delete_region") {
                return;
            }
            if (action === "rename_region") {
                return;
            }
            if (
                action === "delete_annotation"
                || action === "delete_shape"
                || action === "delete_interaction"
                || action === "focus_interaction"
                || action === "select_picked_interaction"
                || action === "focus_picked_interaction"
                || action === "toggle_interaction_visibility"
                || action === "toggle_annotation_visibility"
                || action === "toggle_shape_visibility"
                || action === "save_selection"
                || action === "remove_selection"
                || action === "create_region_from_selection"
                || action === "create_section_from_selection"
                || action === "add_label_from_selection"
                || action === "expand_selection"
                || action === "set_picking_level"
                || action === "addon_context_action"
                || action === "undo_scene"
                || action === "redo_scene"
            ) {
                return;
            }
            this.startMeasurementTool(action, details?.endpoint_policy);
            return true; // Tool launch is local; completion persists its managed object.
        }, () => {
            this.addonsContext = null;
            this.refreshAddonsPanel();
        }, getCameraDirection, this.initOptions?.hasAuthority === false ? {
            allowedActions: new Set(["focus_target", "inspect_target", "focus_region", "focus_selection", "clear_selection",
                "reset_view", "focus_all", "show_help", "toggle_background", "toggle_spin", "toggle_swing", "set_viewer_mode", "open_navigate"]),
        } : {});
        this.releaseContextMenuSuppression = suppressCanvasContextMenu(host, this.canvasHost);
        this.releaseGlobalEscapeHandler = this.installGlobalEscapeHandler();

        if (this.canvasHost) {
            const openCanvasContextMenu = (event: MouseEvent) => {
                if (this.comparison.ownsReferencePoint(event.clientX)) return;
                const canvas = this.plugin.canvas3dContext?.canvas;
                const canvas3d = this.plugin.canvas3d;
                let current = this.plugin.behaviors.interaction.hover.value?.current;
                if (canvas && canvas3d) {
                    const rect = canvas.getBoundingClientRect();
                    const pick = canvas3d.identify(Vec2.create(
                        event.clientX - rect.left,
                        event.clientY - rect.top,
                    ));
                    current = canvas3d.getLoci(pick?.id);
                }
                let payload: ContextInteractionPayload;

                if (current?.loci && !Loci.isEmpty(current.loci)) {
                    const tooltipTag = (current.repr as any)?.props?.tooltip?.trim();
                    if (tooltipTag && this.annotations.hasTag(tooltipTag)) {
                        const spec = this.annotations.getSpec(tooltipTag);
                        payload = {
                            event: "interaction_context_menu",
                            kind: "annotation",
                            atom_indices: spec?.atom_indices ?? [],
                            tag: tooltipTag,
                            text: spec?.text,
                            page_x: event.clientX,
                            page_y: event.clientY,
                        };
                    } else if (tooltipTag && this.measurements.hasTag(tooltipTag)) {
                        const spec = this.measurements.getSpec(tooltipTag);
                        payload = {
                            event: "interaction_context_menu",
                            kind: "measurement",
                            atom_indices: spec?.atom_indices ?? [],
                            tag: tooltipTag,
                            measurement_name: spec?.kind,
                            page_x: event.clientX,
                            page_y: event.clientY,
                        };
                    } else {
                        payload = normalizeContextPayloadFromLoci(current.loci, event.clientX, event.clientY);
                        payload = this.normalizeManagedContextPayload(payload, current.loci);
                    }
                    this.lastContextLoci = current.loci;
                    const bounds = Loci.getBoundingSphere(current.loci);
                    (payload as ContextMenuTarget).focusable = !!bounds && Number.isFinite(bounds.radius) && bounds.radius >= 0
                        && bounds.center.every(Number.isFinite);
                } else {
                    payload = {
                        event: "interaction_context_menu",
                        kind: "empty",
                        page_x: event.clientX,
                        page_y: event.clientY,
                    };
                    this.lastContextLoci = null;
                }

                const remoteRequestId = (event as MouseEvent & {
                    molsysviewerRemoteRequestId?: unknown;
                }).molsysviewerRemoteRequestId;
                if (typeof remoteRequestId === "string") {
                    (payload as ContextInteractionPayload & { request_id?: string }).request_id = remoteRequestId;
                }

                if (payload.kind === "structure") {
                    const structure = this.getStructureData();
                    if (structure) payload.available_scopes = getContextScopeAvailability(structure, payload.atom_indices);
                }
                this.lastContextPayload = payload;
                this.groupPanel.updateContextTarget(payload);
                this.syncWorkbenchContextFromPayload(payload);
                emitInteractionEvent(payload);

                this.contextMenu.open(
                    payload,
                    event.clientX,
                    event.clientY,
                    this.currentActiveSelection,
                    this.lastMeasurementSummary,
                    this.savedSelections.map(({ tag, atom_count }) => ({ tag, atom_count })),
                    this.getRelevantRegionSummaries(payload),
                    this.addonContextActions,
                    this.addonContextItems,
                    {
                        isSpinActive: this.scene.isSpinActive,
                        canMeasure: !this.isPanelOnly && this.lastContextLoci !== null,
                        pickingLevel: this.initOptions?.hasAuthority === false ? undefined : this.activeSelection.pickingLevel,
                        canFocusAll: !!this.getStructureData(),
                        canHelp: !!this.helpOpener,
                        ...this.contextHistoryState,
                        isSwingActive: this.scene.isSwingActive,
                        isDarkMode: this.scene.isDarkMode,
                        isNavigateExpanded: this.groupPanel.isExpanded(),
                        isAddonsExpanded: this.addonsPanel.isExpanded(),
                        currentViewerMode: this.getViewerMode(),
                        isCanvasVisible: this.canvasHost.style.display !== "none",
                    }
                );
            };

            let secondaryPress: { pointerId: number; x: number; y: number } | null = null;
            const cancelSecondaryPress = () => {
                secondaryPress = null;
                window.removeEventListener("pointermove", onPointerMove, true);
                window.removeEventListener("pointerup", onPointerUp, true);
                window.removeEventListener("pointercancel", onPointerCancel, true);
                window.removeEventListener("blur", cancelSecondaryPress);
            };
            const onPointerMove = (event: PointerEvent) => {
                if (secondaryPress?.pointerId === event.pointerId
                    && this.exceedsContextMenuDragThreshold(secondaryPress, event.clientX, event.clientY)) {
                    cancelSecondaryPress();
                }
            };
            const onPointerCancel = (event: PointerEvent) => {
                if (secondaryPress?.pointerId === event.pointerId) cancelSecondaryPress();
            };
            const onPointerUp = (event: PointerEvent) => {
                const press = secondaryPress;
                if (press?.pointerId !== event.pointerId) return;
                cancelSecondaryPress();
                if (event.button === 2 && event.composedPath().includes(this.canvasHost)
                    && !this.exceedsContextMenuDragThreshold(press, event.clientX, event.clientY)) {
                    openCanvasContextMenu(event);
                }
            };
            const onPointerDown = (event: PointerEvent) => {
                if (event.button !== 2 || this.pointPlacement.active) return;
                cancelSecondaryPress();
                secondaryPress = { pointerId: event.pointerId, x: event.clientX, y: event.clientY };
                window.addEventListener("pointermove", onPointerMove, true);
                window.addEventListener("pointerup", onPointerUp, true);
                window.addEventListener("pointercancel", onPointerCancel, true);
                window.addEventListener("blur", cancelSecondaryPress);
            };
            const handleCanvasContextMenu = (event: MouseEvent) => {
                event.preventDefault();
                event.stopPropagation();
                if (this.pointPlacement.active) return;
                // Native secondary-pointer menus may arrive on press or release.
                // The pointer sequence owns those. Keyboard and explicit remote
                // context requests do not have a secondary pointer sequence.
                const pointerMenu = event.button === 2 && (!(event instanceof PointerEvent) || !!event.pointerType);
                if (!event.isTrusted || !pointerMenu) openCanvasContextMenu(event);
            };

            this.canvasHost.addEventListener("pointerdown", onPointerDown, true);
            this.canvasHost.addEventListener("contextmenu", handleCanvasContextMenu, true);
            const previousRelease = this.releaseContextMenuSuppression;
            this.releaseContextMenuSuppression = () => {
                previousRelease?.();
                cancelSecondaryPress();
                this.canvasHost.removeEventListener("pointerdown", onPointerDown, true);
                this.canvasHost.removeEventListener("contextmenu", handleCanvasContextMenu, true);
            };
        }

        // The canvas gesture owns context-target notifications. Mol*'s click
        // observer supplies hover and primary-pick data through their callbacks.
        registerInteractionObservers(plugin, undefined, undefined, (ev) => {
            if (!this.measurementTools.isActive()) {
                const target = this.normalizeManagedInteractionPayload(normalizeInteractionEvent("click", ev), ev.current?.loci);
                this.activeSelection.handlePrimaryClick(ev,
                    target.kind !== "empty" && target.kind !== "structure" ? target : undefined);
                this.handlePotentialDoubleClickFocus(ev);
            }
            this.measurementTools.handlePrimaryClick(ev?.current?.loci);
        }, undefined, (ev) => {
            this.lastHoverLoci = ev?.current?.loci ?? null;
            const tooltipTag = (ev?.current?.repr as any)?.props?.tooltip?.trim();
            if (tooltipTag && this.annotations.hasTag(tooltipTag)) {
                const spec = this.annotations.getSpec(tooltipTag);
                this.lastHoverPayload = {
                    event: "interaction_hover",
                    kind: "annotation",
                    atom_indices: spec?.atom_indices ?? [],
                    tag: tooltipTag,
                    text: spec?.text,
                };
            } else if (tooltipTag && this.measurements.hasTag(tooltipTag)) {
                const spec = this.measurements.getSpec(tooltipTag);
                this.lastHoverPayload = {
                    event: "interaction_hover",
                    kind: "measurement",
                    atom_indices: spec?.atom_indices ?? [],
                    tag: tooltipTag,
                    measurement_name: spec?.kind,
                };
            } else {
                this.lastHoverPayload = this.normalizeManagedInteractionPayload(normalizeInteractionEvent("hover", ev), ev.current?.loci);
            }
        }, (ev) => {
            const resolved = resolveTooltipPayload("hover", ev, this.annotations, this.measurements);
            const payload = resolved
                ? resolved
                : this.normalizeManagedInteractionPayload(normalizeInteractionEvent("hover", ev), ev.current?.loci);
            emitInteractionEvent(payload);
        }, (ev) => {
            const resolved = resolveTooltipPayload("click", ev, this.annotations, this.measurements);
            if (resolved) {
                emitInteractionEvent(resolved);
            } else {
                emitInteractionEvent(this.normalizeManagedInteractionPayload(normalizeInteractionEvent("click", ev), ev.current?.loci));
            }
        });

        // Initialize handlers with necessary context callbacks
        
        this.state = new StateHandlers(plugin, {
            applyCameraNavigation: (operation, hooks) => this.withCameraNavigation(operation, hooks),
            onViewpointIntent: () => this.cancelInitialFraming(),
            getStructure: () => this.getStructureData(),
            getLoadedStructure: () => this.loadedStructure,
            getCurrentStructureRef: () => this.currentStructure,
            getComponents: () => this.getComponents(),
            notify: (msg) => this.notify?.(msg),
            setManagedLayerVisibility: async (tag, kind, visible) => {
                if (kind === "annotation") {
                    await this.annotations.setVisibility(tag, visible);
                    return true;
                }
                if (kind === "measurement") {
                    await this.measurements.setVisibility(tag, visible);
                    return true;
                }
                return false;
            }
        });

        this.shapes = new ShapeHandlers(
            plugin,
            (ref, tag) => this.state.registerShapeRef(ref, tag),
            {
                clearByTag: (tag) => this.state.clearShapesByTag(tag),
                getCurrentFrame: () => this.trajectory.getTrajectoryState().currentFrame,
                subscribeToTrajectoryState: (cb) =>
                    this.trajectory.onTrajectoryState(
                        (state) => cb(state.currentFrame),
                        { immediate: false },
                    ),
                notifyShapeRenderStatus: (status) => this.handleShapeRenderStatus(status),
            },
        );
        this.annotations = new AnnotationHandlers(plugin, {
            getStructure: () => this.getStructureData(),
            registerRef: (ref, tag) => this.state.registerTaggedRef(ref, tag, "annotation"),
            unregisterRef: (ref, tag) => this.state.unregisterTaggedRef(ref, tag, "annotation"),
            addLabelOverlay: (msg) => this.groupPanel.addLabelOverlay(msg),
        });
        this.measurements = new MeasurementHandlers(plugin, {
            getStructure: () => this.getStructureData(),
            registerRef: (ref, tag) => this.state.registerTaggedRef(ref, tag, "measurement"),
            unregisterRef: (ref, tag) => this.state.unregisterTaggedRef(ref, tag, "measurement"),
        });

        this.scene = new SceneHandlers(plugin, host, {
            applyCameraNavigation: (operation, hooks) => this.withCameraNavigation(operation, hooks),
            clearShapes: () => this.state.clearShapesByTag(), // clear all shapes
            clearLabels: async () => {
                await this.annotations.clearLabels();
                this.groupPanel.clearAnnotationOverlays();
            },
            getComponents: () => this.getComponents(),
            clearShapesByTag: async (tag) => {
                await this.state.clearShapesByTag(tag);
                this.groupPanel.clearAnnotationOverlaysByTag(tag);
                if (tag) await this.annotations.clearLabelByTag(tag);
            },
            registerShapeRef: (ref, tag) => this.state.registerShapeRef(ref, tag),
            removeLoadedStructure: () => this.removeLoadedStructure(),
            notify: (msg) => this.notify?.(msg)
        });

        this.loader = new LoaderHandlers(plugin, {
            clearGlobalRepresentations: () => this.state.clearGlobalRepresentations(),
            captureCurrentStructure: () => this.captureCurrentStructure(),
            setLoadedStructure: (ls) => {
                if (this.loadedStructure !== ls) this.comparison.close();
                this.loadedStructure = ls;
                this.resetDynamicRegionEvaluation();
                if (ls && this.comparisonSettings) void this.applyComparison().catch(error => this.showToast(String(error)));
            },
            getLoadedStructure: () => this.loadedStructure,
            setExpectedFrameCount: (n) => this.trajectory.setExpectedFrameCount(n),
        });

        this.trajectory = new TrajectoryHandlers(plugin, {
            afterFrameApplied: () => this.annotations.refresh(),
            onFrameModelApplied: frame => {
                this.pointPlacement.cancel();
                this.prepareFrameDependentQueries(frame);
            },
            isFrameReady: frame => this.areFrameProjectionsCurrent(frame),
            isFramePresentationRetained: () => this.capturePresentation?.isPending === true
                && document.visibilityState !== "hidden",
            getLoadedStructure: () => this.loadedStructure,
            notifyTrajectoryState: () => this.notifyTrajectoryState(),
            onPlaybackStopped: (frame, navigationRevision) => {
                const box = this.boxDisplay.projection;
                this.notify?.({ event: "trajectory_frame_changed", frame,
                    ...(navigationRevision === undefined ? {} : { navigation_revision: navigationRevision }),
                    ...(box ? { box_display: box } : {}) });
            },
            notify: (msg) => this.notify?.(msg),
            getBoxProjection: () => this.boxDisplay?.projection,
        });
        this.boxDisplay = new BoxDisplayHandler({
            getLoaded: () => this.loadedStructure,
            getFrame: () => this.trajectory.getTrajectoryState().currentFrame,
            isFollower: () => this.trajectory.isFollower,
            render: (options, previous) => addNetworkLinksFromPython(plugin, options, previous),
            register: ref => this.state.registerShapeRef(ref, BOX_TAG),
            remove: async ref => {
                if (plugin.state.data.cells.has(ref)) {
                    const update = plugin.state.data.build();
                    update.delete(ref);
                    await plugin.runTask(plugin.state.data.updateTree(update));
                }
                this.state.unregisterTaggedRef(ref, BOX_TAG, "shape");
            },
            failure: error => console.warn("[MolSysViewer] Box display refresh failed", error),
        });
        this.interactions = new InteractionHandlers(plugin, {
            register: (ref, tag) => this.state.registerTaggedRef(ref, tag, "interaction"),
            unregister: (ref, tag) => this.state.unregisterTaggedRef(ref, tag, "interaction"),
            notify: message => this.notify?.(message),
            summaries: (items, frame) => { this.interactionSummaries = items; this.groupPanel.setInteractionFrame(items, frame); },
            layerHidden: tag => this.layerSummaries.some(item => item.tag === tag && item.hidden),
        });
        this.movie = new MovieHandlers({
            setTrajectoryFrame: async index => { await this.trajectory.setTrajectoryFrame(index); },
            setCameraSnapshot: (snap, durationMs) => this.setCameraSnapshot(snap, durationMs),
            getCameraSnapshot: () => this.getCameraSnapshot(),
            waitForDraw: async signal => {
                const canvas = this.plugin.canvas3d;
                if (!canvas) throw new Error("Movie playback has no WebGL canvas.");
                await waitForCanvasDraw(canvas, undefined, signal);
            },
            getImageDataUri: async (options) => {
                const result = await this.getImageDataUri(options);
                return typeof result === "string" ? result : undefined;
            },
            showLayer: (tag) => this.state.showLayer({ op: "show_layer", tag, kind: "shape" }),
            hideLayer: (tag) => this.state.hideLayer({ op: "hide_layer", tag, kind: "shape" }),
            notify: (msg) => this.notify?.(msg),
        });
        // Subscriptions to local event bus
        let contextFrame = this.trajectory.getTrajectoryState().currentFrame;
        this.trajectory.onTrajectoryState(
            (state) => {
                this.groupPanel.setTrajectoryComparison(this.comparisonSettings, state.currentFrame, state.frameCount);
                // Playback options also publish trajectory state. They do not
                // invalidate a pick in the unchanged molecular structure.
                if (state.currentFrame !== contextFrame) {
                    contextFrame = state.currentFrame;
                    this.contextMenu.close();
                    this.groupPanel.clearContextInspection();
                }
                this.boxDisplay.onFrame(state.currentFrame);
                this.triggerLocalAddonEvent("frame-changed", state.currentFrame);
                this.trajectoryPlotOverlay.setFrame(state.currentFrame);
                this.prepareFrameDependentQueries(state.currentFrame);
                void this.annotations.refresh().catch(error => console.warn("[MolSysViewer] Annotation refresh failed", error));
            },
            { immediate: false },
        );

        this.canvasResizeSubscription = plugin.canvas3d?.resized.subscribe(() => {
            const gl = plugin.canvas3d?.webgl.gl;
            if (gl) this.groupPanel.setImageDimensions(gl.drawingBufferWidth, gl.drawingBufferHeight);
        });
        if (plugin.canvas3d?.didDraw) {
            plugin.canvas3d.didDraw.subscribe(() => {
                const cameraState = plugin.canvas3d!.camera.getSnapshot();
                this.annotations.onCamera(cameraState);
                this.triggerLocalAddonEvent("camera-moved", cameraState);
            });
        }

        // WebGL context loss/recovery. Mol* already listens on the canvas and
        // rebuilds GL resources from the retained scene on restore; we subscribe
        // to its observables to inform the user and the Python kernel, then force
        // a redraw. No scene re-injection: Mol* restores it (re-injecting would
        // duplicate the scene).
        plugin.canvas3dContext?.contextLost?.subscribe(() => this.handleWebGLContextLost());
        plugin.canvas3dContext?.contextRestored?.subscribe(() => this.handleWebGLContextRestored());

        this.refreshNavigatePanel();
        this.refreshAddonsPanel();
        this.updateWelcomeState();
    }

    private handleShapeRenderStatus(status: TrajectoryShapeRenderStatus): void {
        const panelStatus: ShapeRenderStatus = {
            tag: status.tag,
            op: status.op,
            frame: status.frame,
            status: status.status,
            requestedAtoms: status.requested_atoms,
            usedAtoms: status.used_atoms,
            reason: status.reason,
        };
        this.shapeRenderStatuses.set(status.tag, panelStatus);
        this.groupPanel.updateShapeRenderStatus(panelStatus);
        this.notify?.({ event: "shape_render_status", ...status });
    }

    private handleWebGLContextLost(): void {
        if (this.webglContextLost) return;
        this.webglContextLost = true;
        this.pointPlacement.cancel();
        this.webglStatusOverlay.show("GPU connection lost. Restoring the scene…");
        this.notify?.({ event: "webgl_context_lost" });
    }

    private handleWebGLContextRestored(): void {
        if (!this.webglContextLost) return;
        this.webglContextLost = false;
        this.webglStatusOverlay.hide();
        // Mol* has rebuilt GL resources from the retained scene; force a repaint.
        this.plugin.canvas3d?.requestDraw();
        this.notify?.({ event: "webgl_context_restored" });
    }

    dispose(): void {
        this.cancelImageDownload();
        this.imageExportLifetime.abort();
        this.disposed = true;
        this.comparison.close();
        if (this.canvasInsetAnimFrame !== null) {
            cancelAnimationFrame(this.canvasInsetAnimFrame);
            this.canvasInsetAnimFrame = null;
        }
        this.capturePresentation?.dispose();
        this.moviePreviewClock.release();
        this.trajectory?.dispose();
        this.boxDisplay?.dispose();
        this.cancelInitialFraming();
        this.pendingCameraIntent?.release();
        this.pendingHtmlDownload = null;
        this.canvasResizeSubscription?.unsubscribe();
        disposeControls(this);
        this.helpOpener = undefined;
        this.annotations.dispose();
        this.interactions.clear();
        this.measurementTools.dispose();
        this.pointPlacement.cancel();
        this.toolStatusOverlay.dispose();
        this.legendOverlay.dispose();
        this.trajectoryPlotOverlay.dispose();
        this.resultPlotOverlay.dispose();
        this.webglStatusOverlay.dispose();
        this.systemSyncOverlay.dispose();
        this.groupPanel.dispose();
        this.addonsPanel.dispose();
        this.sharedShell?.dispose();
        this.splitResizeObserver?.disconnect();
        this.contextMenu.dispose();
        this.releaseContextMenuSuppression?.();
        this.releaseGlobalEscapeHandler?.();
        this.releaseFontAtlasUploads?.();
        this.plugin.dispose();
    }

    private startMeasurementTool(action: MeasurementToolAction, endpointPolicy?: MeasurementEndpointPolicy): void {
        this.pointPlacement.cancel();
        if (!this.lastContextLoci) return;
        const atoms = endpointPolicy === "atom" ? lociToAtomIndices(this.lastContextLoci) : [];
        if (endpointPolicy === "atom" && atoms.length !== 1) return;
        this.measurementTools.start(action, this.lastContextLoci, endpointPolicy);
    }

    private installGlobalEscapeHandler(): () => void {
        const onKeyDown = (event: KeyboardEvent) => {
            if (((event.composedPath?.()[0] ?? event.target) as HTMLElement)
                ?.closest?.("[data-molsysviewer-system-sync], .molsysviewer-playback-settings")) return;
            if (this.host.contains(event.target as Node) && this.contextMenu.handleEscape(event)) return;
            if ((event.target as HTMLElement)?.closest?.("[data-molsysviewer-context-menu]")) return;
            if ((event.target as HTMLElement)?.closest?.("[data-molsysviewer-load-file-picker], [data-molsysviewer-clear-view-confirmation]")) return;
            if ((event.target as HTMLElement)?.closest?.("input, textarea, [contenteditable]")) return;
            if (!this.host.contains(event.target as Node)) return;

            if (event.key === "Escape") {
                if (this.pointPlacement.active) {
                    event.preventDefault();
                    event.stopPropagation();
                    this.pointPlacement.cancel();
                    return;
                }
                if (this.measurementTools.isActive()) return;
                if (this.groupPanel.isExpanded() || this.addonsPanel.isExpanded()) {
                    event.preventDefault();
                    event.stopPropagation();
                    this.collapsePanels();
                    this.contextMenu.close();
                    return;
                }
                if (this.currentActiveSelection?.source_kind !== "empty") {
                    event.preventDefault();
                    event.stopPropagation();
                    this.activeSelection.clear();
                    this.contextMenu.close();
                }
                return;
            }

            if (event.key === "n" || event.key === "N") {
                event.preventDefault();
                event.stopPropagation();
                if (this.groupPanel.isVisible()) {
                    const open = this.groupPanel.isExpanded();
                    this.collapsePanels();
                    if (!open) this.setPanelMode("navigate", true);
                }
                return;
            }

            if (event.key === "w" || event.key === "W") {
                event.preventDefault();
                event.stopPropagation();
                if (this.addonsPanel.isVisible()) {
                    const open = this.addonsPanel.isExpanded();
                    this.collapsePanels();
                    if (!open) this.setPanelMode("addons", true);
                }
                return;
            }
        };
        window.addEventListener("keydown", onKeyDown, true);
        return () => window.removeEventListener("keydown", onKeyDown, true);
    }

    private panelOpenState = false;

    public onTogglePanelModeOverride?: () => boolean;

    public togglePanelMode(): void {
        if (this.onTogglePanelModeOverride && this.onTogglePanelModeOverride()) {
            return;
        }
        const anyExpanded = this.groupPanel.isExpanded() || this.addonsPanel.isExpanded();
        if (anyExpanded) {
            this.collapsePanels();
        } else {
            if (this.sharedShell) {
                this.sharedShell.setVisible(true);
            }
            this.setPanelMode(undefined, true);
        }
    }

    private collapsePanels(): void {
        this.panelOpenState = false;
        this.syncingPanelExpansion = true;
        try {
            this.groupPanel.setExpanded(false);
            this.addonsPanel.setExpanded(false);
            this.sharedShell?.setExpanded(false);
        } finally {
            this.syncingPanelExpansion = false;
        }
        this.updateCanvasInsets();
        this.updateWelcomeState();
        this.emitPanelModeState();
    }

    private updateCanvasInsets(): void {
        if (this.disposed || this.isPanelOnly) return;
        let toLeft = 0;
        let toRight = 0;
        if (this.sharedShell) {
            // Studio and Add-ons are views within the same left-hand dock.
            toLeft = this.sharedShell.dockedInset;
        } else {
            if (this.groupPanel.isVisible() && this.groupPanel.isExpanded()) {
                toLeft = this.groupPanel.panelContentWidth;
            }
            if (this.addonsPanel.isVisible() && this.addonsPanel.isExpanded()) {
                toRight = this.addonsPanel.panelContentWidth;
            }
        }

        // Cancel any running animation and read current *animated* position as start.
        if (this.canvasInsetAnimFrame !== null) {
            if (this.canvasInsetTo.left === toLeft && this.canvasInsetTo.right === toRight) return;
            cancelAnimationFrame(this.canvasInsetAnimFrame);
            this.canvasInsetAnimFrame = null;
        }
        const fromLeft = parseFloat(this.canvasHost.style.left) || 0;
        const fromRight = parseFloat(this.canvasHost.style.right) || 0;
        if (fromLeft === toLeft && fromRight === toRight) return;

        this.canvasInsetFrom = { left: fromLeft, right: fromRight };
        this.canvasInsetTo = { left: toLeft, right: toRight };
        this.canvasInsetStart = performance.now();

        // CSS `ease` ≈ easeOutQuad: starts fast, decelerates — matches the
        // panel's `transition: transform 160ms ease`.
        const ease = (t: number) => t * (2 - t);

        const tick = (now: number) => {
            const t = Math.min((now - this.canvasInsetStart) / this.canvasInsetDuration, 1);
            const e = ease(t);
            const l = this.canvasInsetFrom.left + (this.canvasInsetTo.left - this.canvasInsetFrom.left) * e;
            const r = this.canvasInsetFrom.right + (this.canvasInsetTo.right - this.canvasInsetFrom.right) * e;
            this.canvasHost.style.left = `${l}px`;
            this.canvasHost.style.right = `${r}px`;
            // Force a synchronous layout flush so that plugin.handleResize()
            // reads the *new* offsetWidth in this same rAF tick and not the
            // stale value from the previous frame.
            // eslint-disable-next-line @typescript-eslint/no-unused-expressions
            void this.canvasHost.offsetWidth;
            // Tell Mol* to resize now: resizeCanvas() reads the new offsetWidth,
            // sets canvas.width, and schedules a viewport update for the next
            // _animate tick — keeps the molecule one frame behind at most.
            this.plugin.handleResize();
            if (t < 1) {
                this.canvasInsetAnimFrame = requestAnimationFrame(tick);
            } else {
                this.canvasInsetAnimFrame = null;
            }
        };

        this.canvasInsetAnimFrame = requestAnimationFrame(tick);
    }

    private handlePanelExpansionChanged(source: "navigate" | "addons", expanded: boolean): void {
        if (this.syncingPanelExpansion) return;
        if (expanded) {
            this.rememberPanelMode(source);
        }
        if (!expanded) {
            this.updateCanvasInsets();
            this.updateWelcomeState();
            return;
        }
        this.syncingPanelExpansion = true;
        try {
            if (source === "navigate") {
                this.addonsPanel.setExpanded(false);
            } else {
                this.groupPanel.setExpanded(false);
            }
        } finally {
            this.syncingPanelExpansion = false;
        }
        this.updateCanvasInsets();
        this.updateWelcomeState();
        this.emitPanelModeState();
    }

    private rememberPanelMode(mode: "navigate" | "addons"): void {
        const changed = this.lastPanelMode !== mode;
        this.lastPanelMode = mode;
        if (this.currentWorkspace === "core") {
            this.lastCorePanelMode = mode;
        }
        if (changed) this.updateSharedPanelStack();
    }

    private updateSharedPanelStack(): void {
        this.sharedShell?.setPanelOptions([
            { id: "navigate", title: "Studio", active: this.lastPanelMode === "navigate" },
            { id: "addons", title: "Add-ons", active: this.lastPanelMode === "addons" },
        ]);
    }

    private setPanelMode(panel?: "navigate" | "addons" | null, expanded?: boolean): void {
        const shouldExpand = this.isPanelOnly ? true : (expanded !== false);
        if (!shouldExpand) {
            this.collapsePanels();
            return;
        }

        const requested =
            this.currentWorkspace === "core"
                ? (panel ?? this.lastCorePanelMode)
                : "addons";
        let target: "navigate" | "addons" | null = null;
        if (this.isPanelOnly) {
            target = requested === "addons" ? "addons" : "navigate";
        } else {
            if (requested === "navigate" && this.groupPanel.isVisible()) {
                target = "navigate";
            } else if (requested === "addons" && this.addonsPanel.isVisible()) {
                target = "addons";
            } else if (this.groupPanel.isVisible()) {
                target = "navigate";
            } else if (this.addonsPanel.isVisible()) {
                target = "addons";
            }
        }
        if (!target) {
            target = "navigate";
        }

        this.panelOpenState = true;
        this.syncingPanelExpansion = true;
        try {
            this.groupPanel.setExpanded(target === "navigate");
            this.addonsPanel.setExpanded(target === "addons");
            if (this.sharedShell) {
                this.sharedShell.setVisible(true);
                this.sharedShell.setExpanded(true);
            }
            this.rememberPanelMode(target);
        } finally {
            this.syncingPanelExpansion = false;
        }
        this.updateCanvasInsets();
        this.updateWelcomeState();
        this.emitPanelModeState();
    }

    private refreshPanelWorkspaceChrome(): void {
        const workspaceOptions = this.getWorkspaceOptions();
        const availableWorkspaces = new Set(workspaceOptions.map((item) => item.id));
        if (!availableWorkspaces.has(this.currentWorkspace)) {
            this.currentWorkspace = "core";
        }

        if (this.currentWorkspace === "core") {
            // Studio also owns shapes, loading and settings on an empty canvas.
            // Individual molecular tools retain their own data prerequisites.
            this.groupPanel.setRuntimeVisible(true);
            this.groupPanel.setOnNavigateToWorkbench(() => {
                this.setPanelMode("addons", true);
            }, "Add-ons");
            this.addonsPanel.setOnNavigateToNavigate(() => {
                this.setPanelMode("navigate", true);
            }, "Studio");
        } else {
            this.groupPanel.setRuntimeVisible(false);
            this.groupPanel.setOnNavigateToWorkbench(undefined);
            this.addonsPanel.setOnNavigateToNavigate(() => {
                this.selectWorkspace("core");
                this.setPanelMode(this.lastCorePanelMode, true);
            }, "Core");
        }

        this.groupPanel.setWorkspaces(workspaceOptions, this.currentWorkspace, (workspaceId) => {
            this.selectWorkspace(workspaceId);
        });
        this.addonsPanel.setWorkspaces(workspaceOptions, this.currentWorkspace, (workspaceId) => {
            this.selectWorkspace(workspaceId);
        });

        if (this.sharedShell) {
            this.sharedShell.setOnSelectPanel((panelId) => {
                if (panelId === "navigate" || panelId === "addons") {
                    if (this.currentWorkspace !== "core") {
                        this.selectWorkspace("core");
                    }
                    this.setPanelMode(panelId, true);
                    this.refreshPanelWorkspaceChrome();
                }
            });
            this.updateSharedPanelStack();
        }

        this.groupPanel.setPanelStack([
            { id: "navigate", title: "Studio", active: true },
            { id: "addons", title: "Add-ons", active: false },
        ], (panelId) => {
            if (panelId === "addons") this.setPanelMode("addons", true);
        });

        this.addonsPanel.setPanelStack([
            { id: "navigate", title: "Studio", active: false },
            { id: "addons", title: "Add-ons", active: true },
        ], (panelId) => {
            if (panelId === "navigate") {
                this.selectWorkspace("core");
                this.setPanelMode("navigate", true);
            }
        });

        if (this.currentWorkspace !== "core") {
            const panels = this.getWorkspacePanels(this.currentWorkspace);
            const selectedId = this.ensureWorkspacePanelSelection(this.currentWorkspace);
            this.addonsPanel.setWorkspacePanels(
                panels.map((item) => ({
                    id: item.id,
                    title: item.title,
                    description: item.description,
                    entry: item.entry,
                    addon: item.addon,
                    active: item.id === selectedId,
                })),
                (panelId) => {
                    this.selectWorkspacePanel(this.currentWorkspace, panelId);
                },
            );
        } else {
            this.addonsPanel.setWorkspacePanels([], undefined);
        }
    }

    private openContextMenuForItem(
        item: ActiveSelectionItem,
        pageX: number,
        pageY: number,
        emitInteractionEvent: (msg: any) => void,
    ): void {
        const loci = this.groupPanel.focusItem(item);
        if (!loci && !this.isPanelOnly) return;
        this.lastContextLoci = loci ?? null;
        const payload = {
            event: "interaction_context_menu" as const,
            kind: "structure" as const,
            atom_indices: item.atom_indices,
            group_name: item.source_kind === "element" ? item.group_name : undefined,
            chain_name: item.source_kind === "element" ? item.chain_name : undefined,
            available_scopes: item.source_kind === "element" ? item.available_scopes : undefined,
            page_x: pageX,
            page_y: pageY,
        };
        this.lastContextPayload = payload;
        this.groupPanel.updateContextTarget(payload);
        this.syncWorkbenchContextFromPayload(payload);
        emitInteractionEvent(payload);
        this.contextMenu.open(
            payload,
            pageX,
            pageY,
            this.currentActiveSelection,
            this.lastMeasurementSummary,
            this.savedSelections.map(({ tag, atom_count }) => ({ tag, atom_count })),
            this.getRelevantRegionSummaries(payload),
            this.addonContextActions,
            this.addonContextItems,
            {
                isSpinActive: this.scene.isSpinActive,
                canMeasure: !this.isPanelOnly && this.lastContextLoci !== null,
                pickingLevel: this.initOptions?.hasAuthority === false ? undefined : this.activeSelection.pickingLevel,
                canFocusAll: !!this.getStructureData(),
                canHelp: !!this.helpOpener,
                ...this.contextHistoryState,
                isSwingActive: this.scene.isSwingActive,
                isDarkMode: this.scene.isDarkMode,
                isNavigateExpanded: this.groupPanel.isExpanded(),
                isAddonsExpanded: this.addonsPanel.isExpanded(),
                currentViewerMode: this.getViewerMode(),
            }
        );
    }

    private openContextMenuForAnnotation(
        target: Extract<ContextInteractionPayload, { kind: "annotation" }>,
        pageX: number,
        pageY: number,
        emitInteractionEvent: (msg: any) => void,
    ): void {
        this.lastContextLoci = null;
        const payload = {
            ...target,
            page_x: pageX,
            page_y: pageY,
        };
        this.lastContextPayload = payload;
        this.groupPanel.updateContextTarget(payload);
        this.syncWorkbenchContextFromPayload(payload);
        emitInteractionEvent(payload);
        this.contextMenu.open(
            payload,
            pageX,
            pageY,
            this.currentActiveSelection,
            this.lastMeasurementSummary,
            this.savedSelections.map(({ tag, atom_count }) => ({ tag, atom_count })),
            this.getRelevantRegionSummaries(payload),
            this.addonContextActions,
            this.addonContextItems,
            {
                isSpinActive: this.scene.isSpinActive,
                pickingLevel: this.initOptions?.hasAuthority === false ? undefined : this.activeSelection.pickingLevel,
                canFocusAll: !!this.getStructureData(),
                canHelp: !!this.helpOpener,
                ...this.contextHistoryState,
                isSwingActive: this.scene.isSwingActive,
                isDarkMode: this.scene.isDarkMode,
                isNavigateExpanded: this.groupPanel.isExpanded(),
                isAddonsExpanded: this.addonsPanel.isExpanded(),
                currentViewerMode: this.getViewerMode(),
            }
        );
    }

    private focusCurrentSelection(): void {
        const selection = this.currentActiveSelection;
        if (!selection || selection.source_kind === "empty" || selection.atom_indices.length === 0) return;
        const loci = this.atomIndicesToLoci(selection.atom_indices);
        if (!loci) return;
        void this.focusLoci(loci);
    }

    /** Controls owns the help overlay; the context menu reuses that owner. */
    setHelpOpener(open?: () => void): void { this.helpOpener = open; }

    private focusTarget(target: ContextMenuTarget | { atom_indices?: number[] }): void {
        const atomIndices = "atom_indices" in target && Array.isArray(target.atom_indices) ? target.atom_indices : [];
        if (atomIndices.length === 0) return;
        const loci = this.atomIndicesToLoci(atomIndices);
        if (!loci) return;
        void this.focusLoci(loci);
    }

    private focusLoci(loci: Loci): Promise<void> {
        return this.withCameraNavigation(() => this.plugin.managers.camera.focusLoci(loci));
    }

    private syncWorkbenchContextFromPayload(payload: ContextInteractionPayload | null): void {
        if (!payload) {
            this.addonsContext = null;
            this.refreshAddonsPanel();
            return;
        }
        if (payload.kind === "annotation" && typeof payload.tag === "string") {
            this.addonsContext = { section: "annotations", tag: payload.tag };
        } else if (payload.kind === "measurement" && typeof payload.tag === "string") {
            this.addonsContext = { section: "measurements", tag: payload.tag };
        } else if (payload.kind === "shape" && typeof payload.tag === "string") {
            this.addonsContext = { section: "shapes", tag: payload.tag };
        } else {
            this.addonsContext = null;
        }
        this.refreshAddonsPanel();
    }

    private normalizeManagedInteractionPayload(payload: InteractionPayload, loci?: any): InteractionPayload {
        // Hover, click and context use the same current scene owner, including
        // source data with no embedded tag and shapes renamed after creation.
        const normalized = this.normalizeManagedContextPayload({ ...payload, event: "interaction_context_menu" }, loci);
        return { ...normalized, event: payload.event } as InteractionPayload;
    }

    private normalizeManagedContextPayload(payload: ContextInteractionPayload, loci?: any): ContextInteractionPayload {
        const shape = loci && (ShapeGroup.isLoci(loci) || Shape.isLoci(loci)) ? loci.shape : null;
        const owner = shape ? this.state.findShapeOwner(shape.sourceData) : null;
        if (owner && payload.kind !== "empty" && payload.kind !== "structure") {
            if (owner.kind === "interaction") return { ...payload, kind: "interaction", tag: owner.tag };
            if (owner.kind === "shape") return { ...payload, kind: "shape", tag: owner.tag,
                atom_indices: payload.atom_indices.length ? payload.atom_indices
                    : this.shapeSummaries.find(item => item.tag === owner.tag)?.atomIndices ?? [] };
            if (owner.kind === "measurement") {
                const spec = this.measurements.getSpec(owner.tag);
                return { event: payload.event, kind: "measurement", tag: owner.tag,
                    atom_indices: spec?.atom_indices ?? payload.atom_indices, measurement_name: spec?.kind,
                    page_x: payload.page_x, page_y: payload.page_y };
            }
            if (owner.kind === "annotation") {
                const spec = this.annotations.getSpec(owner.tag);
                return { event: payload.event, kind: "annotation", tag: owner.tag, text: spec?.text,
                    atom_indices: spec?.atom_indices ?? payload.atom_indices,
                    page_x: payload.page_x, page_y: payload.page_y };
            }
        }
        if (payload.kind !== "shape" || typeof payload.tag !== "string") return payload;
        if (!this.measurements.hasTag(payload.tag)) return payload;
        return {
            event: payload.event,
            kind: "measurement",
            atom_indices: payload.atom_indices,
            tag: payload.tag,
            measurement_name: payload.shape_name,
            page_x: payload.page_x,
            page_y: payload.page_y,
        };
    }

    private getRelevantRegionSummaries(target: ContextInteractionPayload | { atom_indices?: number[] }): RegionSummary[] {
        const atomIndices = "atom_indices" in target && Array.isArray(target.atom_indices) ? target.atom_indices : [];
        if (atomIndices.length === 0) return [];
        const targetSet = new Set(atomIndices);
        return this.state
            .getRegionSummaries()
            .filter((region) => region.atom_indices.some((idx) => targetSet.has(idx)));
    }

    private upsertSavedSelection(msg: any): void {
        const tag = typeof msg?.tag === "string" ? msg.tag : null;
        if (!tag) return;
        const atomIndices = Array.isArray(msg?.atom_indices)
            ? msg.atom_indices.filter((value: unknown): value is number => typeof value === "number")
            : [];
        const atomCount = atomIndices.length;
        const elementLevel = typeof msg?.element_level === "string" ? msg.element_level : undefined;
        const next = this.savedSelections.filter((item) => item.tag !== tag);
        next.push({ tag, atom_count: atomCount, atom_indices: atomIndices, element_level: elementLevel });
        this.savedSelections = next.sort((a, b) => a.tag.localeCompare(b.tag));
    }

    private renameSavedSelection(msg: any): void {
        const tag = typeof msg?.tag === "string" ? msg.tag : null;
        const newTag = typeof msg?.new_tag === "string" ? msg.new_tag : null;
        if (!tag || !newTag) return;
        this.savedSelections = this.savedSelections.map((item) => item.tag === tag ? { ...item, tag: newTag } : item)
            .sort((a, b) => a.tag.localeCompare(b.tag));
    }

    private deleteSavedSelection(msg: any): void {
        const tag = typeof msg?.tag === "string" ? msg.tag : null;
        if (!tag) return;
        this.savedSelections = this.savedSelections.filter((item) => item.tag !== tag);
    }

    private handlePotentialDoubleClickFocus(ev: any): void {
        if (!!ev?.modifiers?.shift) return;
        const items = lociToGroupItems(ev?.current?.loci);
        if (items.length !== 1) {
            this.lastPrimaryGroupClick = null;
            return;
        }
        const item = items[0];
        const key = `${item.chain_indices.join(",")}:${item.group_indices.join(",")}`;
        const time = Date.now();
        if (this.lastPrimaryGroupClick && this.lastPrimaryGroupClick.key === key && time - this.lastPrimaryGroupClick.time <= 400) {
            this.lastPrimaryGroupClick = null;
            this.focusTarget({ atom_indices: item.atom_indices });
            return;
        }
        this.lastPrimaryGroupClick = { key, time };
    }

    private atomIndicesToLoci(atomIndices: number[]): StructureElement.Loci | null {
        const structure = this.getStructureData();
        return structure ? atomIndicesToLoci(structure, atomIndices) : null;
    }

    private syncVisualSelection(selection: ActiveSelectionPayload): void {
        this.comparison.setSelection(selection.atom_indices ?? []);
        this.plugin.managers.interactivity.lociSelects.deselectAll();
        if (!selection || selection.source_kind === "empty" || selection.items.length === 0) return;
        const orderedItems = [...selection.items].sort((a, b) => {
            const left = a.group_indices[0] ?? a.atom_indices[0] ?? Number.MAX_SAFE_INTEGER;
            const right = b.group_indices[0] ?? b.atom_indices[0] ?? Number.MAX_SAFE_INTEGER;
            return left - right;
        });
        // Shape items: select the picked shape-group loci (face triangle, edge
        // cylinder, etc.) so it stays visually marked alongside its atoms. The
        // ``_loci`` refs only survive on the frontend's live JS items (not the
        // JSON-round-tripped ``msg.items``), so we read them from the controller.
        const liveItems = this.activeSelection.getCurrentItems();
        for (const liveItem of liveItems) {
            const shapeLoci = (liveItem as any)._loci;
            if (shapeLoci) {
                try {
                    this.plugin.managers.interactivity.lociSelects.select({ loci: shapeLoci }, true);
                } catch (e) {
                    console.warn("[MolSysViewer] shape loci select failed:", e);
                }
            }
        }
        for (const item of orderedItems) {
            const loci = this.atomIndicesToLoci(item.atom_indices);
            if (!loci) continue;
            this.plugin.managers.interactivity.lociSelects.select({ loci }, true);
        }
    }

    private async applyComparison(referenceCamera?: Camera.Snapshot, refreshStyles = false): Promise<void> {
        await this.comparison.apply(this.comparisonSettings, this.comparisonRevision,
            this.loadedStructure, referenceCamera, refreshStyles);
        const trajectory = this.trajectory.getTrajectoryState();
        this.groupPanel.setTrajectoryComparison(this.comparisonSettings, trajectory.currentFrame, trajectory.frameCount);
    }

    getComparisonCamera() { return this.comparison.getCamera(this.comparisonRevision); }

    // Message Dispatcher
    /**
     * Whether the pointer has travelled far enough from the initial press
     * to count as a drag rather than a right-click. The small
     * tolerance keeps a plain right-click working even if the hand shakes.
     */
    exceedsContextMenuDragThreshold(anchor: { x: number; y: number }, x: number, y: number): boolean {
        return Math.hypot(x - anchor.x, y - anchor.y) > CONTEXT_MENU_DRAG_THRESHOLD_PX;
    }

    async handleMessage(msg: ViewerMessage, options: { throwOnError?: boolean; cameraIntent?: CameraIntentApplication } = {}) {
        if (!msg || typeof msg !== "object") return;
        if (!("op" in msg)) {
            console.warn("[MolSysViewer] message missing 'op'", msg);
            return;
        }
        // CameraSync hosts consume this marker before scene dispatch. A
        // controller replaying an export directly has no peers to order.
        if (msg.op === "set_camera_sync_revision") return;

        const changesFrameContext = msg.op === "set_trajectory_frame" && !this.trajectory.isNoOpFrameProjection(msg);
        const changesGeometry = (typeof msg.op === "string" && msg.op.startsWith("load_"))
            || msg.op === "clear_all" || msg.op === "partial_coordinates_update";
        if (changesGeometry) this.pointPlacement.cancel();
        if (changesGeometry || changesFrameContext) {
            this.contextMenu.close();
            this.groupPanel.clearContextInspection();
        }

        // Start watching camera input as early as possible. Establishing it lazily
        // inside a representation change was too late: a viewpoint the user set
        // before that first change went unnoticed and was discarded on the next
        // rebuild. This is idempotent and returns immediately once tracking is on.
        this.state?.ensureCameraInputTracking?.();

        const isLoaderOp = msg.op === "load_structure_from_string" ||
            msg.op === "load_pdb_string" ||
            msg.op === "load_molsys_payload" ||
            msg.op === "load_molsys_payload_ref" ||
            (msg as any).op === "load_molsys_array_payload_ref" ||
            msg.op === "load_structure_from_url" ||
            msg.op === "load_pdb_id";
        try {
            if (isLoaderOp) {
                this.setStructureLoadPending(true);
            }

            if ((msg as any).op === "load_molsys_payload" || (msg as any).op === "load_molsys_payload_ref" || (msg as any).op === "load_molsys_array_payload_ref") {
                const structures = (msg as any).payload?.structures;
                if (Array.isArray(structures)) {
                    this.trajectory.setExpectedFrameCount(structures.length);
                } else if (typeof (msg as any).n_structures === "number") {
                    this.trajectory.setExpectedFrameCount((msg as any).n_structures);
                } else if ((msg as any).multiple_structures === true) {
                    // No structures array yet, but Python told us there are multiple frames.
                    this.trajectory.setExpectedFrameCount(2);
                }
            }
            switch (msg.op) {
                case "html_export_ready": {
                    // Scene projections are shared with popups. Only the requesting
                    // controller may turn this transient reply into a download.
                    if (msg.request_id !== this.pendingHtmlDownload || typeof msg.html !== "string") break;
                    this.pendingHtmlDownload = null;
                    const doc = this.canvasHost.ownerDocument;
                    const url = URL.createObjectURL(new Blob([msg.html], { type: "text/html;charset=utf-8" }));
                    const link = doc.createElement("a"); link.href = url; link.download = "molsysviewer.html";
                    doc.body.appendChild(link); link.click(); link.remove();
                    setTimeout(() => URL.revokeObjectURL(url), 1000);
                    break;
                }
                case "set_hover_telemetry":
                    this.setHoverTelemetryEnabled((msg as any).enabled === true);
                    break;
                // Loader Ops
                case "load_structure_from_string":
                case "load_pdb_string": await this.loader.loadFromString(msg); break;
                case "load_molsys_payload": await this.loader.loadMolSysPayload(msg); break;
                case "load_molsys_payload_ref": await this.loader.loadMolSysPayloadRef(msg); break;
                case "load_molsys_array_payload_ref": await this.loader.loadMolSysArrayPayloadRef(msg); break;
                case "load_structure_from_url": await this.loader.loadFromUrl(msg); break;
                case "load_pdb_id": await this.loader.loadPdbId(msg); break;

                // Shape Ops
                case "add_sphere": await this.shapes.addSphere(msg); break;
                case "update_sphere": {
                    const tag = typeof (msg as any).tag === "string"
                        ? (msg as any).tag
                        : typeof (msg as any).options?.tag === "string"
                            ? (msg as any).options.tag
                            : undefined;
                    if (typeof tag === "string") {
                        await this.state.deleteLayer({ op: "delete_layer", tag, kind: "shape" });
                        await this.shapes.addSphere({ op: "add_sphere", options: { ...((msg as any).options ?? {}), tag } });
                    }
                    break;
                }
                case "add_alpha_sphere_set": await this.shapes.addAlphaSphereSet(msg); break;
                case "add_pocket_surface": await this.shapes.addPocketSurface(msg); break;
                case "add_pocket_blob": await this.shapes.addPocketBlob(msg); break;
                case "add_scalar_isosurface": await this.shapes.addScalarIsosurface(msg); break;
                case "add_channel_tube": await this.shapes.addChannelTube(msg); break;
                case "add_rings": await this.shapes.addRings(msg); break;
                case "add_anisotropy_ellipsoids": await this.shapes.addAnisotropyEllipsoids(msg); break;
                case "add_pharmacophore_features": await this.shapes.addPharmacophore(msg); break;
                case "set_interaction_frame":
                    if (this.isPanelOnly) break;
                    this.contextMenu.invalidateInteractionContext();
                    await this.interactions.apply(msg); break;
                case "interaction_frame_complete":
                    this.interactions.finishResponse(msg.request_id);
                    this.plugin.canvas3d?.requestDraw();
                    break;
                case "set_interaction_series":
                    this.contextMenu.invalidateInteractionContext();
                    await this.interactions.setSeries(msg); break;
                case "set_interaction_summaries": {
                    if (!this.interactions.setSummaries(msg.interactions, msg.projection_revision, !this.isPanelOnly)) break;
                    this.contextMenu.invalidateInteractionContext();
                    this.interactionSummaries = msg.interactions;
                    const frame = this.isPanelOnly ? msg.frame : this.interactions.currentFrame;
                    this.groupPanel.setInteractions({ ...msg, backend_available: this.initOptions?.hasAuthority === false ? false : msg.backend_available, frame, interactions: msg.interactions.map(item => item.frame === frame ? item : { ...item, frame, status: "pending", n_observations: 0, n_supported: 0, n_skipped: 0 }) });
                    this.refreshAddonsPanel(false);
                    break;
                }
                case "interaction_action_result": this.groupPanel.updateInteractionCreation(msg.request_id, msg.ok, msg.analysis_name, msg.error_message); break;
                case "system_load_result": this.groupPanel.updateSystemLoading(msg.request_id, msg.ok, msg.n_atoms, msg.n_structures, msg.n_sources, msg.error_message); break;
                case "system_file_browse_result": this.groupPanel.updateSystemFiles(msg); break;
                case "studio_action_result":
                    if (msg.action === "download_image") this.receiveImageDownload(msg);
                    else { this.groupPanel.updateStudioAction(msg); this.addonsPanel.updateStudioAction(msg); }
                    break;
                case "set_movie_state": this.groupPanel.setMovieState(msg); break;
                case "interaction_inspection": this.groupPanel.updateInteractionInspection(msg.request_id, msg.result); break;
                case "interaction_interface_report": this.groupPanel.updateInteractionInterface(msg.request_id, msg.result); break;
                case "interaction_contact_persistence": this.groupPanel.updateContactPersistence(msg.request_id, msg.result, msg.error); break;
                case "add_network_links":
                    if (msg.options?.tag === BOX_TAG && msg.options.box_display) {
                        await this.boxDisplay.define(msg.options, msg.options.box_display);
                        this.trajectory.notifyListeners();
                    } else await this.shapes.addNetworkLinks(msg);
                    break;
                case "add_hbonds": await this.shapes.addHbonds(msg); break;
                case "add_displacement_vectors": await this.shapes.addDisplacementVectors(msg); break;
                case "add_tetrahedra": await this.shapes.addTetrahedra(msg); break;
                case "add_triangle_faces": await this.shapes.addTriangleFaces(msg); break;
                case "add_label": {
                    await this.annotations.addLabel(msg);
                    const tag = (msg as any).tag ?? (msg as any).options?.tag ?? "annotation";
                    this.showToast(`Label added${tag !== "annotation" ? ` ('${tag}')` : ""}`);
                    break;
                }
                case "update_label": await this.annotations.updateLabel(msg); break;
                case "add_distance_measurement": {
                    await this.measurements.addDistance(msg);
                    const tag = (msg as any).tag ?? (msg as any).options?.tag ?? "measurement";
                    this.showToast(`Distance measurement added${tag !== "measurement" ? ` ('${tag}')` : ""}`);
                    break;
                }
                case "add_angle_measurement": {
                    await this.measurements.addAngle(msg);
                    const tag = (msg as any).tag ?? (msg as any).options?.tag ?? "measurement";
                    this.showToast(`Angle measurement added${tag !== "measurement" ? ` ('${tag}')` : ""}`);
                    break;
                }
                case "add_dihedral_measurement": {
                    await this.measurements.addDihedral(msg);
                    const tag = (msg as any).tag ?? (msg as any).options?.tag ?? "measurement";
                    this.showToast(`Dihedral measurement added${tag !== "measurement" ? ` ('${tag}')` : ""}`);
                    break;
                }
                case "set_measurement_settings": this.measurements.setSettings(msg.options); break;
                case "set_trajectory_summary":
                    this.trajectory.applySummary(msg);
                    this.groupPanel.setLoadSystemRevision(typeof msg.system_revision === "number" ? msg.system_revision : undefined);
                    break;

                // Scene Ops
                case "reset_view":
                case "reset_camera": await this.scene.resetView(options.cameraIntent); break;
                case "toggle_fullscreen": await this.scene.toggleFullscreen(msg); break;
                case "toggle_background": await this.scene.toggleBackground(msg); break;
                case "toggle_swing": await this.scene.toggleSwing(msg); break;
                case "toggle_spin": await this.scene.toggleSpin(msg); break;
                case "set_fog": await this.scene.setFog(msg as any); break;
                case "set_sections": await this.scene.setSections(msg as any); break;
                case "sync_section_position": await this.scene.syncSectionPosition(msg as any); break;
                case "set_section_drag": await this.scene.setActiveSectionDrag(msg as any); break;
                case "set_background_color": await this.scene.setBackgroundColor(msg as any); break;
                case "set_lighting": await this.scene.setLighting(msg as any); break;
                case "set_clip_planes": await this.scene.setClipPlanes(msg as any); break;
                case "set_legend": this.legendOverlay.set((msg as any).options?.items, (msg as any).options?.position); break;
                case "set_trajectory_plot": this.trajectoryPlotOverlay.set((msg as any).options); break;
                case "set_result_plots": if (!this.isPanelOnly) this.resultPlotOverlay.set(msg.cards); break;
                case "set_point_placement": {
                    if (this.isPanelOnly) break;
                    if (msg.plane === null) {
                        this.pointPlacement.clear(msg.placement_id);
                        break;
                    }
                    const canvas = this.plugin.canvas3dContext?.canvas;
                    const renderer = this.plugin.canvas3d;
                    const trajectory = this.trajectory.getTrajectoryState();
                    const frame = this.getStructureData() ? trajectory.currentFrame : null;
                    if (!canvas || !renderer || this.webglContextLost || frame !== msg.structure_index
                        || this.canvasHost.style.display === "none" || trajectory.isPlaying) {
                        this.notify?.({ event: "point_placement_cancelled", placement_id: msg.placement_id });
                        break;
                    }
                    this.contextMenu.close();
                    this.measurementTools.cancel();
                    this.pointPlacement.set(msg, canvas, renderer);
                    break;
                }
                case "result_plot_feedback": if (!this.isPanelOnly) void this.resultPlotOverlay.feedback(msg); break;
                case "set_camera_mode": await this.scene.setCameraMode(msg as any); break;
                case "set_panel_mode": this.setPanelMode((msg as any).panel, (msg as any).expanded); break;
                case "set_workspace": this.selectWorkspace((msg as any).workspace ?? "core"); break;
                case "set_workspace_panel": {
                    const workspaceId = typeof (msg as any).workspace === "string"
                        ? (msg as any).workspace
                        : this.currentWorkspace;
                    const panelId = typeof (msg as any).panel === "string"
                        ? (msg as any).panel
                        : "";
                    if (!panelId) break;
                    if (workspaceId === "core") {
                        this.selectWorkspace("core");
                        if (panelId === "navigate" || panelId === "addons") {
                            this.setPanelMode(panelId, true);
                        }
                        break;
                    }
                    this.selectWorkspace(workspaceId);
                    this.selectWorkspacePanel(workspaceId, panelId);
                    break;
                }
                case "clear_scene":
                        if ((msg.options?.shapes ?? true)) this.boxDisplay.forget();
                        if ((msg.options?.shapes ?? true)) this.interactions.clear();
                        await this.scene.clearScene(msg);
                        this.checkCameraAfterSceneMutation("clear_scene");
                    break;
                case "clear_all":
                    this.comparisonSettings = null;
                    this.comparison.close();
                    this.resetDynamicRegionEvaluation();
                    this.boxDisplay.forget();
                    this.setStructureLoadPending(msg.awaiting_structure === true);
                    this.interactions.clear();
                    await this.scene.clearAll();
                    break;
                case "clear_shapes_by_tag":
                    if (isAutomaticBoxClear(msg)) break;
                    if (!(msg as any).tag || (msg as any).tag === BOX_TAG) this.boxDisplay.forget();
                    await this.scene.clearShapesByTag(msg);
                    break;

                // State/Region Ops
                case "set_focus_fade": await this.state.setFocusFade(msg); break;
                case "create_region": {
                    this.resetDynamicRegionEvaluation();
                    await this.state.createRegion(msg);
                    const tag = (msg as any).tag || "region";
                    this.showToast(`Region '${tag}' created`);
                    break;
                }
                case "set_region_representation":
                    await this.state.setRegionRepresentation(msg);
                    this.checkCameraAfterSceneMutation("set_region_representation");
                    break;
                case "set_region_order": await this.state.setRegionOrder(msg as any); break;
                case "show_region": await this.state.showRegion(msg); break;
                case "show_only_region": await this.state.showOnlyRegion(msg); break;
                case "hide_region": await this.state.hideRegion(msg); break;
                case "set_region_enabled": await this.state.setRegionEnabled(msg); break;
                case "set_regions_visibility": await this.state.setRegionsVisibility(msg as any); break;
                case "set_region_summaries":
                    this.state.setRegionSummaries(msg as any);
                    if (this.dynamicRegionObservedFrame === null && this.state.hasFrameDependentDynamicRegions()) {
                        this.dynamicRegionObservedFrame = this.trajectory.getTrajectoryState().currentFrame;
                        this.requestDynamicRegionEvaluationForFrame(this.dynamicRegionObservedFrame);
                    }
                    break;
                case "set_layer_summaries": {
                    const records = Array.isArray((msg as any).layers) ? (msg as any).layers : [];
                    this.layerSummaries = records
                        .filter((item: any) => typeof item?.tag === "string" && (item.provenance === "auto" || item.provenance === "user"))
                        .map((item: any) => ({
                            tag: item.tag,
                            owner: typeof item.owner === "string" ? item.owner : undefined,
                            provenance: item.provenance,
                            hidden: !!item.hidden,
                        }));
                    break;
                }
                case "set_section_summaries": {
                    const records = Array.isArray((msg as any).sections) ? (msg as any).sections : [];
                    this.sectionSummaries = records
                        .filter((item: any) => typeof item?.tag === "string")
                        .map((item: any) => ({
                            tag: item.tag,
                            owner: typeof item.owner === "string" ? item.owner : undefined,
                            point: Array.isArray(item.point) && item.point.length === 3
                                ? [Number(item.point[0]), Number(item.point[1]), Number(item.point[2])]
                                : [0, 0, 0],
                            unit: typeof item.unit === "string" ? item.unit : "",
                            normal: Array.isArray(item.normal) && item.normal.length === 3
                                ? [Number(item.normal[0]), Number(item.normal[1]), Number(item.normal[2])]
                                : [0, 0, 1],
                            invert: !!item.invert,
                            hidden: !!item.hidden,
                        }));
                    this.sectionSettings = {
                        activeSelectionCount: typeof (msg as any).active_selection_count === "number"
                            ? (msg as any).active_selection_count : 0,
                        systemLoaded: !!(msg as any).system_loaded,
                    };
                    this.groupPanel.setSections(this.sectionSummaries, this.sectionSettings);
                    break;
                }
                case "set_whole_summary":
                    this.state.setWholeSummary(msg as any);
                    this.refreshNavigatePanel(false);
                    break;
                case "set_annotation_summaries": {
                    const records = Array.isArray((msg as any).annotations) ? (msg as any).annotations : [];
                    this.annotationSummaries = records.filter((item: any) => typeof item?.tag === "string").map((item: any) => ({
                        kind: typeof item.kind === "string" ? item.kind : "annotation",
                        tag: item.tag,
                        owner: typeof item.owner === "string" ? item.owner : undefined,
                        layerTag: typeof item.layer_tag === "string" ? item.layer_tag : undefined,
                        text: typeof item.text === "string" ? item.text : item.tag,
                        style: item.style && typeof item.style === "object" ? {
                            ...(typeof item.style.color === "string" ? { color: item.style.color } : {}),
                            ...(typeof item.style.size_em === "number" ? { size_em: item.style.size_em } : {}),
                            ...(typeof item.style.background === "boolean" ? { background: item.style.background } : {}),
                            ...(typeof item.style.background_opacity === "number" ? { background_opacity: item.style.background_opacity } : {}),
                        } : {},
                        hidden: !!item.hidden,
                        nAtoms: typeof item.n_atoms === "number" ? item.n_atoms : 0,
                        atomIndices: Array.isArray(item.atom_indices) ? item.atom_indices.filter((value: unknown): value is number => typeof value === "number") : [],
                        anchor: {
                            type: typeof item.anchor?.type === "string" ? item.anchor.type : "atoms",
                            indices: Array.isArray(item.anchor?.indices) ? item.anchor.indices.filter((value: unknown): value is number => typeof value === "number") : [],
                        },
                        broken: !!item.broken,
                        brokenReason: typeof item.broken_reason === "string" ? item.broken_reason : undefined,
                    }));
                    this.annotationSettings = {
                        systemLoaded: !!(msg as any).system_loaded,
                        activeSelectionCount: typeof (msg as any).active_selection_count === "number"
                            ? (msg as any).active_selection_count
                            : 0,
                    };
                    break;
                }
                case "set_measurement_summaries": {
                    const records = Array.isArray((msg as any).measurements) ? (msg as any).measurements : [];
                    this.measurementSummaries = records.filter((item: any) => typeof item?.tag === "string").map((item: any) => ({
                        kind: ["distance", "angle", "dihedral"].includes(item.kind) ? item.kind : "measurement",
                        tag: item.tag,
                        owner: typeof item.owner === "string" ? item.owner : undefined,
                        layerTag: typeof item.layer_tag === "string" ? item.layer_tag : undefined,
                        picks: typeof item.n_picks === "number" ? item.n_picks : 0,
                        hidden: !!item.hidden,
                        atomIndices: Array.isArray(item.atom_indices) ? item.atom_indices.filter((value: unknown): value is number => typeof value === "number") : [],
                        value: typeof item.value === "number" ? item.value : null,
                        valueStatus: typeof item.value_status === "string" ? item.value_status : undefined,
                        unit: typeof item.unit === "string" ? item.unit : "",
                        endpointLabels: Array.isArray(item.endpoint_labels) ? item.endpoint_labels.filter((value: unknown): value is string => typeof value === "string") : [],
                        endpointPolicy: typeof item.endpoint_policy === "string" ? item.endpoint_policy : "centroid",
                        broken: !!item.broken,
                        brokenReason: typeof item.broken_reason === "string" ? item.broken_reason : undefined,
                    }));
                    const atoms = (msg as any).representative_atoms ?? {};
                    this.measurementSettings = {
                        endpointPolicyDefault: ["atom", "centroid", "representative_atom"].includes((msg as any).endpoint_policy_default)
                            ? (msg as any).endpoint_policy_default : "centroid",
                        representativeAtoms: {
                            protein: typeof atoms.protein === "string" ? atoms.protein : "CA",
                            nucleic: typeof atoms.nucleic === "string" ? atoms.nucleic : "P",
                            lipid: typeof atoms.lipid === "string" ? atoms.lipid : "P",
                            other: typeof atoms.other === "string" ? atoms.other : "",
                        },
                        structureIndex: typeof (msg as any).structure_index === "number" ? (msg as any).structure_index : 0,
                        systemLoaded: !!(msg as any).system_loaded,
                    };
                    this.groupPanel.refreshExpandedMeasurementSeries(new Set(this.measurementSummaries.map(item => item.tag)));
                    break;
                }
                case "measurement_series": {
                    this.groupPanel.updateMeasurementSeries({
                        tag: String((msg as any).tag ?? ""),
                        requestId: typeof (msg as any).request_id === "number" ? (msg as any).request_id : null,
                        unit: typeof (msg as any).unit === "string" ? (msg as any).unit : "",
                        nFrames: typeof (msg as any).n_frames === "number" ? (msg as any).n_frames : 0,
                        nValid: msg.n_valid,
                        mean: msg.mean,
                        meanKind: msg.mean_kind,
                        resultantLength: msg.resultant_length,
                        rows: msg.rows,
                        sparkline: Array.isArray((msg as any).sparkline) ? (msg as any).sparkline.filter((value: unknown): value is number => typeof value === "number") : [],
                        sparklineIndices: Array.isArray((msg as any).sparkline_indices) ? (msg as any).sparkline_indices.filter((value: unknown): value is number => typeof value === "number") : [],
                        seriesIndex: typeof (msg as any).series_index === "number" ? (msg as any).series_index : null,
                    } satisfies MeasurementSeries);
                    break;
                }
                case "set_shape_summaries": {
                    const records = Array.isArray((msg as any).shapes) ? (msg as any).shapes : [];
                    this.shapeSummaries = records.filter((item: any) => typeof item?.tag === "string").map((item: any) => ({
                        op: typeof item.op === "string" ? item.op : "",
                        kind: typeof item.kind === "string" ? item.kind : "shape",
                        tag: item.tag,
                        owner: typeof item.owner === "string" ? item.owner : undefined,
                        layerTag: typeof item.layer_tag === "string" ? item.layer_tag : undefined,
                        title: typeof item.title === "string" ? item.title : item.tag,
                        subtitle: typeof item.subtitle === "string" ? item.subtitle : undefined,
                        hidden: !!item.hidden,
                        atomIndices: Array.isArray(item.atom_indices) ? item.atom_indices.filter((value: unknown): value is number => typeof value === "number") : [],
                        color: typeof item.color === "string" ? item.color.toLowerCase() : undefined,
                        nColors: typeof item.n_colors === "number" ? item.n_colors : undefined,
                        radius: item.radius && typeof item.radius.magnitude === "number" && typeof item.radius.unit === "string"
                            ? { magnitude: item.radius.magnitude, unit: item.radius.unit } : undefined,
                        nRadii: typeof item.n_radii === "number" ? item.n_radii : undefined,
                        alpha: typeof item.alpha === "number" ? item.alpha : undefined,
                        radiusScale: typeof item.radius_scale === "number" ? item.radius_scale : undefined,
                        lengthScale: typeof item.length_scale === "number" ? item.length_scale : undefined,
                        broken: !!item.broken,
                        brokenReason: typeof item.broken_reason === "string" ? item.broken_reason : undefined,
                    }));
                    const currentTags = new Set(this.shapeSummaries.map(item => item.tag));
                    for (const tag of this.shapeRenderStatuses.keys()) {
                        if (!currentTags.has(tag)) this.shapeRenderStatuses.delete(tag);
                    }
                    break;
                }
                case "set_dynamic_region_atoms": {
                    if (this.isPanelOnly) break;
                    const requestedFrame = msg.request_id === undefined ? undefined : this.dynamicRegionRequests.get(msg.request_id);
                    const action = dynamicRegionReplyAction(msg, this.trajectory.getTrajectoryState().currentFrame,
                        requestedFrame ?? null, requestedFrame === undefined ? null : msg.request_id!);
                    if (action === "ignore") break;
                    if (action !== "complete") await this.state.setDynamicRegionAtoms(msg);
                    if (action === "apply" || action === "complete") {
                        this.handleDynamicRegionEvaluationResponse(msg.frame, msg.request_id, action === "apply");
                    } else if (this.dynamicRegionEvaluationInFlight === null) {
                        this.dynamicRegionEvaluationAppliedFrame = msg.frame!;
                        this.plugin.canvas3d?.requestDraw();
                    }
                    break;
                }
                case "dynamic_region_evaluation_warning": {
                    // Python freezes a dynamic region to static when evaluating it
                    // blows the per-frame budget. It has always sent this warning,
                    // but no handler existed, so the region just stopped following
                    // the trajectory with nothing said on screen.
                    const tag = typeof (msg as any).tag === "string" ? (msg as any).tag : "region";
                    if ((msg as any).action === "frozen_to_static" && Array.isArray((msg as any).atom_indices)) {
                        // Freezing is a shared static scene definition, rather
                        // than geometry for the recipient's current query frame.
                        await this.state.setDynamicRegionAtoms({ op: "set_dynamic_region_atoms",
                            regions: [{ tag, atom_indices: (msg as any).atom_indices }] });
                    }
                    const elapsed = Number((msg as any).elapsed_ms);
                    const budget = Number((msg as any).budget_ms);
                    const timing = Number.isFinite(elapsed) && Number.isFinite(budget)
                        ? ` (${elapsed.toFixed(0)}ms > ${budget.toFixed(0)}ms budget)`
                        : "";
                    this.showToast(`Region '${tag}' frozen to static: too slow to follow frames${timing}`);
                    break;
                }
                case "set_system_sync_state":
                    this.systemSyncState = (msg as SystemSyncStateMessage).state;
                    this.systemSyncOverlay.setState(msg as any);
                    this.triggerLocalAddonEvent("system-sync-changed", Object.freeze({
                        state: (msg as any).state,
                        operation_id: (msg as any).operation_id ?? null,
                        target_revision: (msg as any).target_revision ?? 0,
                        integration_revision: (msg as any).integration_revision ?? 0,
                        pending_operations: (msg as any).pending_operations ?? 0,
                        reason: (msg as any).reason ?? null,
                    }));
                    if ((msg as any).state !== "synchronized") {
                        this.pointPlacement.cancel();
                        await this.trajectory.setTrajectoryPlayback({ op: "set_trajectory_playback", action: "stop" });
                    }
                    break;
                case "set_history_state":
                    this.contextHistoryState = {
                        canUndo: Boolean((msg as any).can_undo),
                        canRedo: Boolean((msg as any).can_redo),
                    };
                    this.contextMenu.updateHistoryState(this.contextHistoryState);
                    this.groupPanel?.updateSelectionHistoryState({
                        canUndo: Boolean((msg as any).can_undo),
                        canRedo: Boolean((msg as any).can_redo),
                    });
                    break;
                case "region_details": this.groupPanel.updateRegionDetails(msg as any); break;
                case "whole_details": this.groupPanel.updateWholeDetails(msg as any); break;
                case "batch_region_operations": await this.state.applyRegionOperations(msg as any); break;
                case "delete_region": {
                    this.resetDynamicRegionEvaluation();
                    await this.state.deleteRegion(msg);
                    const tag = (msg as any).tag || "region";
                    this.showToast(`Region '${tag}' deleted`);
                    break;
                }
                case "rename_region": await this.state.renameRegion(msg); break;
                case "create_layer": await this.state.createLayer(msg); break;
                case "show_layer": await this.state.showLayer(msg); break;
                case "hide_layer": await this.state.hideLayer(msg); break;
                case "delete_layer":
                    if (msg.kind === "region") this.resetDynamicRegionEvaluation();
                    await this.state.deleteLayer(msg, () => {
                        if (msg.kind === "interaction" && msg.tag) this.interactions.drop(msg.tag);
                        if (msg.kind === "annotation" && typeof msg.tag === "string" && this.annotations.hasTag(msg.tag)) {
                            this.annotations.dropTag(msg.tag);
                        }
                        if (msg.kind === "measurement" && typeof msg.tag === "string" && this.measurements.hasTag(msg.tag)) {
                            this.measurements.dropTag(msg.tag);
                        }
                    });
                    break;
                case "set_layer_tag":
                    if ((msg as any).kind === "region") this.resetDynamicRegionEvaluation();
                    if (
                        (msg as any).kind === "annotation"
                        && typeof (msg as any).tag === "string"
                        && typeof (msg as any).new_tag === "string"
                        && this.annotations.hasTag((msg as any).tag)
                    ) {
                        this.annotations.renameTag((msg as any).tag, (msg as any).new_tag);
                    }
                    if (
                        typeof (msg as any).tag === "string"
                        && typeof (msg as any).new_tag === "string"
                        && (msg as any).kind === "measurement"
                        && this.measurements.hasTag((msg as any).tag)
                    ) {
                        this.measurements.renameTag((msg as any).tag, (msg as any).new_tag);
                    }
                    await this.state.setLayerTag(msg);
                    break;
                case "set_atom_colors":
                    await this.state.setAtomColors(msg as any);
                    if (this.comparisonSettings) await this.applyComparison(undefined, true);
                    this.groupPanel.render();
                    break;
                case "clear_atom_colors":
                    await this.state.clearAtomColors(msg as any);
                    if (this.comparisonSettings) await this.applyComparison(undefined, true);
                    this.groupPanel.render();
                    break;
                case "set_whole_representation":
                    await this.state.setWholeRepresentation(msg);
                    if (this.comparisonSettings) await this.applyComparison(undefined, true);
                    this.checkCameraAfterSceneMutation("set_whole_representation");
                    break;
                case "show_whole":
                    await this.state.showWhole(msg);
                    if (this.comparisonSettings) await this.applyComparison(undefined, true);
                    this.refreshNavigatePanel(false);
                    break;
                case "hide_whole":
                    await this.state.hideWhole(msg);
                    if (this.comparisonSettings) await this.applyComparison(undefined, true);
                    this.refreshNavigatePanel(false);
                    break;
                case "zoom": await this.state.zoom(msg, options.cameraIntent); break;
                case "zoom_to_position": await this.scene.zoomToPosition(msg as any, options.cameraIntent); break;
                case "set_camera_snapshot":
                    // An explicitly applied snapshot is a deliberate viewpoint and
                    // must survive a later representation rebuild.
                    this.state.markIntentionalViewpoint();
                    if (options.cameraIntent) this.applyCameraSnapshotIntent((msg as any).snapshot, (msg as any).duration_ms, options.cameraIntent);
                    else await this.setCameraSnapshot((msg as any).snapshot, (msg as any).duration_ms);
                    break;
                case "clear_active_selection":
                    this.activeSelection.clear();
                    break;
                case "set_picking_level":
                    this.activeSelection.pickingLevel = msg.level;
                    this.groupPanel.setPickingLevel(msg.level);
                    break;
                case "set_active_selection":
                    this.applyingSelectionProjection = true;
                    try {
                        if (Array.isArray(msg.items) && msg.items.length) {
                            this.activeSelection.setItems(msg.items.map(item => {
                                const local = { ...item };
                                if (item.source_kind !== "element" && item.tag) {
                                    const kind = item.source_kind === "annotation" ? "annotation"
                                        : item.scene_kind ?? (this.interactionSummaries.some(entry => entry.tag === item.tag) ? "interaction" : "shape");
                                    const loci = this.state.resolveObjectLoci(kind, item.tag, item.shape_groups,
                                        item.source_kind === "shape" ? item.entity_ref : undefined);
                                    if (loci) Object.defineProperty(local, "_loci", { value: loci, enumerable: false });
                                }
                                return local;
                            }), "replace");
                        } else this.activeSelection.setFromAtomIndices(
                            Array.isArray(msg.atom_indices) ? msg.atom_indices : [], this.getStructureData());
                    } finally { this.applyingSelectionProjection = false; }
                    break;
                case "save_selection":
                    this.upsertSavedSelection(msg);
                    break;
                case "set_selection_tag":
                    this.renameSavedSelection(msg);
                    break;
                case "delete_selection":
                    this.deleteSavedSelection(msg);
                    break;
                case "clear_selections":
                    this.savedSelections = [];
                    break;

                // Trajectory Ops
                case "set_trajectory_comparison":
                    if (this.isPanelOnly || !this.hasPythonAuthority()) break;
                    this.comparisonSettings = msg.comparison;
                    this.comparisonRevision = msg.comparison_revision;
                    await this.applyComparison(msg.reference_camera);
                    break;
                case "step_trajectory": await this.trajectory.stepTrajectory(msg); break;
                case "set_trajectory_frame":
                    if (!await this.trajectory.setTrajectoryFrame(msg)) break;
                    if ((msg as any).box_follow === true) {
                        this.boxDisplay.onFrame(this.trajectory.getTrajectoryState().currentFrame, true);
                        await this.boxDisplay.whenSettled();
                        this.trajectory.notifyListeners();
                    }
                    await this.boxDisplay.applyProjection((msg as any).box_display);
                    this.trajectory.applyPlaybackProjection((msg as any).playback_projection,
                        this.trajectory.getTrajectoryState().currentFrame);
                    break;
                case "set_trajectory_playback":
                    await this.trajectory.setTrajectoryPlayback(msg);
                    if (this.trajectory.getTrajectoryState().isPlaying) this.pointPlacement.cancel();
                    break;
                case "partial_coordinates_update":
                    this.resetDynamicRegionEvaluation();
                    await this.trajectory.partialCoordinatesUpdate(msg as any);
                    if (this.comparisonSettings) {
                        await this.applyComparison(undefined, true);
                    }
                    break;

                // Movie Ops
                case "play_movie": {
                    const mode = (msg as any).mode ?? "play";
                    if (mode === "export") {
                        void this.movie.exportFrames(
                            (msg as any).keyframes ?? [],
                            Number((msg as any).fps ?? 25),
                            Number((msg as any).total_frames ?? 0),
                            typeof (msg as any).width_px === "number" ? (msg as any).width_px : undefined,
                            typeof (msg as any).height_px === "number" ? (msg as any).height_px : undefined,
                        );
                    } else {
                        await this.movie.play(
                            (msg as any).keyframes ?? [],
                            !!(msg as any).loop,
                            typeof (msg as any).start_time_ms === "number" ? (msg as any).start_time_ms : 0.0
                        );
                    }
                    break;
                }
                case "stop_movie":
                    if (msg.movie_preview_id) this.moviePreviewClock.release(msg.movie_preview_id);
                    else await this.movie.stop();
                    break;
                case "set_addon_runtime_summary": {
                    const prevWorkspaceIds = this.addonRuntimeInitialized
                        ? new Set(this.getWorkspaceOptions().map((item) => item.id))
                        : null;
                    this.addonWorkspaces = this.buildAddonWorkspaceSummary(msg as any);
                    this.addonPanels = this.buildAddonPanelSummary(msg as any);
                    if (!this.getWorkspaceOptions().some((item) => item.id === this.currentWorkspace)) {
                        this.currentWorkspace = "core";
                    }
                    this.addonsList = this.buildAddonRuntimeSummary(msg as any);
                    this.addonSections = this.buildAddonSectionSummary(msg as any);
                    this.addonContextActions = this.buildAddonContextActionSummary(msg as any);
                    this.addonDiagnostics = this.buildAddonDiagnosticSummary(msg as any);
                    this.addonRuntimeInitialized = true;
                    if (prevWorkspaceIds !== null) {
                        const newWorkspaces = this.getWorkspaceOptions().filter((item) => !prevWorkspaceIds.has(item.id));
                        if (newWorkspaces.length === 1 && this.currentWorkspace === "core") {
                            this.selectWorkspace(newWorkspaces[0].id);
                            break;
                        }
                    }
                    break;
                }

                case "set_addon_context_items": {
                    const rawItems = Array.isArray((msg as any).items) ? (msg as any).items : [];
                    this.addonContextItems = rawItems
                        .filter((it: any) => it && typeof it.addon === "string" && typeof it.id === "string" && typeof it.title === "string")
                        .map((it: any) => ({
                            addon: it.addon as string,
                            id: it.id as string,
                            title: it.title as string,
                            group: typeof it.group === "string" ? it.group : undefined,
                            order: typeof it.order === "number" ? it.order : 0,
                            enabled: it.enabled !== false,
                            target_kinds: Array.isArray(it.target_kinds)
                                ? it.target_kinds.filter((v: unknown): v is string => typeof v === "string")
                                : [],
                            payload: it.payload ?? {},
                        }));
                    break;
                }

                case "mount_addon_panel": {
                    const mAddon = (msg as any).addon as string | undefined;
                    const mPanel = (msg as any).panel as string | undefined;
                    const mEsm = (msg as any).esm as string | undefined;
                    const mEsmUrl = (msg as any).esm_url as unknown;
                    const mCss = (msg as any).css as string | undefined;
                    const readOnlyActions = new Set<string>(Array.isArray((msg as any).read_only_actions)
                        ? (msg as any).read_only_actions.filter((value: unknown) => typeof value === "string" && value.length > 0)
                        : []);
                    if (!mAddon || !mPanel) break;
                    if (mEsmUrl === undefined) {
                        if (!mEsm) break;
                    } else if (typeof mEsmUrl !== "string" || !/^\/session\/addon-modules\/[A-Za-z0-9_-]{32}\.js$/.test(mEsmUrl)) {
                        break;
                    }
                    const mKey = `${mAddon}:${mPanel}`;
                    if (this.activePanelWidgetKey === mKey || !this.isSelectedAddonPanel(mAddon, mPanel)) break;
                    this.cleanupActivePanelWidget(true);
                    const container = document.createElement("div");
                    Object.assign(container.style, { display: "flex", flexDirection: "column", width: "100%", minWidth: "0" });
                    const el = document.createElement("div");
                    Object.assign(el.style, { display: "flex", flexDirection: "column", gap: "8px", width: "100%" });
                    let styleEl: HTMLStyleElement | null = null;
                    if (mCss) {
                        styleEl = document.createElement("style");
                        styleEl.textContent = mCss;
                        container.appendChild(styleEl);
                    }
                    container.appendChild(el);
                    const msgListeners: Array<(msg: any) => void> = [];
                    const pendingPresentations = new Set<() => void>();
                    this.activePanelMsgListeners = msgListeners;

                    const addonStateLocal: Record<string, any> = this.model
                        ? { ...((this.model.get("addon_states") || {})[mAddon] || {}) }
                        : {};
                    const changeListeners: Record<string, Array<(model: any, val: any) => void>> = {};

                    const panelModel = {
                        present_view: (id: string, destination: "notebook" | "window") => {
                            if ((this.systemSyncState ?? "synchronized") !== "synchronized") {
                                return Promise.reject(new Error("Update the view before presenting a result."));
                            }
                            const open = this.presentResult || (window as any).molsysviewer_present_result;
                            if (open) return open(id, destination);
                            // Native Qt uses the same panel route; its host owns
                            // the new window and QApplication lifetime.
                            return new Promise<void>((resolve, reject) => {
                                const request = createSecureRuntimeId("presentation-request");
                                const timer = setTimeout(() => { remove(); reject(new Error("The host did not present the result.")); }, 30000);
                                const receive = (message: any) => {
                                    if (message?.type !== "presentation" || message.request_id !== request) return;
                                    remove();
                                    if (message.error) reject(new Error(message.error)); else resolve();
                                };
                                const remove = () => {
                                    clearTimeout(timer);
                                    pendingPresentations.delete(cancel);
                                    const index = msgListeners.indexOf(receive);
                                    if (index >= 0) msgListeners.splice(index, 1);
                                };
                                const cancel = () => { remove(); reject(new Error("The panel was closed.")); };
                                pendingPresentations.add(cancel);
                                msgListeners.push(receive);
                                this.notify?.({ event: "addon_panel_action", addon: mAddon, panel: mPanel,
                                    content: { type: "present_view", id, destination, request_id: request } });
                            });
                        },
                        send: (content: any) => {
                            if ((this.systemSyncState ?? "synchronized") !== "synchronized" && !(readOnlyActions.has(content?.id)
                                && content?.type === "action" && content?.payload && typeof content.payload === "object"
                                && !Array.isArray(content.payload)
                                && ["pending", "sync_failed"].includes(this.systemSyncState))) return;
                            this.notify?.({ event: "addon_panel_action", addon: mAddon, panel: mPanel, content });
                        },
                        on: (event: string, cb: (msg: any) => void) => {
                            if (event === "msg:custom") {
                                msgListeners.push(cb);
                            } else if (event.startsWith("change:")) {
                                const key = event.split(":")[1];
                                if (key) {
                                     (changeListeners[key] || (changeListeners[key] = [])).push(cb);
                                }
                            } else if (event.startsWith("viewer:")) {
                                const viewerEvent = event.split(":")[1];
                                if (viewerEvent && mAddon) {
                                    this.registerAddonListener(mAddon, viewerEvent, cb);
                                }
                            }
                        },
                        off: (event: string, cb: (msg: any) => void) => {
                            if (event === "msg:custom") {
                                const idx = msgListeners.indexOf(cb);
                                if (idx >= 0) msgListeners.splice(idx, 1);
                            } else if (event.startsWith("change:")) {
                                const key = event.split(":")[1];
                                if (key && changeListeners[key]) {
                                    const idx = changeListeners[key].indexOf(cb);
                                    if (idx >= 0) changeListeners[key].splice(idx, 1);
                                }
                            } else if (event.startsWith("viewer:")) {
                                const viewerEvent = event.split(":")[1];
                                if (viewerEvent && mAddon) {
                                    this.unregisterAddonListener(mAddon, viewerEvent, cb);
                                }
                            }
                        },
                        get: (key: string) => {
                            if (this.model) {
                                const states = this.model.get("addon_states") || {};
                                const addonState = states[mAddon] || {};
                                return addonState[key];
                            }
                            return addonStateLocal[key];
                        },
                        set: (keyOrObj: any, val?: any) => {
                            if ((this.systemSyncState ?? "synchronized") !== "synchronized") return;
                            const updates: Record<string, any> = {};
                            if (typeof keyOrObj === "string") {
                                updates[keyOrObj] = val;
                            } else if (keyOrObj && typeof keyOrObj === "object") {
                                Object.assign(updates, keyOrObj);
                            }

                            let changed = false;
                            for (const [k, v] of Object.entries(updates)) {
                                if (addonStateLocal[k] !== v) {
                                    addonStateLocal[k] = v;
                                    changed = true;
                                    if (changeListeners[k]) {
                                        for (const cb of changeListeners[k]) {
                                            try { cb(panelModel, v); } catch (e) { console.error(e); }
                                        }
                                    }
                                }
                            }

                            if (this.model && changed) {
                                const states = { ...this.model.get("addon_states") || {} };
                                states[mAddon] = { ...states[mAddon] || {}, ...addonStateLocal };
                                this.model.set("addon_states", states);
                                this.model.save_changes();
                            }

                            this.notify?.({
                                event: "addon_panel_state_changed",
                                addon: mAddon,
                                panel: mPanel,
                                state: updates
                            });
                        }
                    };

                    let onModelChange: (() => void) | undefined = undefined;
                    if (this.model) {
                        onModelChange = () => {
                            const states = this.model.get("addon_states") || {};
                            const addonState = states[mAddon] || {};
                            for (const key of Object.keys(changeListeners)) {
                                const v = addonState[key];
                                if (addonStateLocal[key] !== v) {
                                    addonStateLocal[key] = v;
                                    for (const cb of changeListeners[key]) {
                                        try { cb(panelModel, v); } catch (e) { console.error(e); }
                                    }
                                }
                            }
                        };
                    }

                    let blobUrl: string | undefined;
                    const releaseModule = () => {
                        if (blobUrl !== undefined) URL.revokeObjectURL(blobUrl);
                    };
                    try {
                        const moduleUrl = mEsmUrl ?? (blobUrl = URL.createObjectURL(
                            new Blob([mEsm!], { type: "application/javascript" }),
                        ));
                        const module = await import(/* @vite-ignore */ moduleUrl);
                        if (this.activePanelMsgListeners !== msgListeners || !this.isSelectedAddonPanel(mAddon, mPanel)) {
                            releaseModule();
                            break;
                        }
                        if (this.model && onModelChange) this.model.on("change:addon_states", onModelChange);
                        const renderFn = module.default?.render ?? module.render;
                        let cleanup: (() => void) | undefined;
                        if (typeof renderFn === "function") {
                            const result = renderFn({ model: panelModel, el });
                            if (typeof result === "function") cleanup = result;
                        }
                        this.activePanelCleanup = () => {
                            for (const cancel of pendingPresentations) cancel();
                            if (typeof cleanup === "function") { try { cleanup(); } catch { /* ignore */ } }
                            if (this.model && onModelChange) {
                                this.model.off("change:addon_states", onModelChange);
                            }
                            releaseModule();
                        };
                    } catch (err) {
                        console.error("[MolSysViewer] Error loading addon panel ESM:", err);
                        if (this.model && onModelChange) this.model.off("change:addon_states", onModelChange);
                        releaseModule();
                        break;
                    }
                    this.activePanelWidgetKey = mKey;
                    this.addonsPanel.mountAddonWidget(container);
                    this.systemSyncOverlay?.setReader?.(readOnlyActions.size ? container : null);
                    break;
                }

                case "addon_panel_message": {
                    const messageKey = `${(msg as any).addon}:${(msg as any).panel}`;
                    if (messageKey !== this.activePanelWidgetKey) break;
                    const content = (msg as any).content;
                    if (content) {
                        for (const cb of this.activePanelMsgListeners) {
                            try { cb(content); } catch { /* ignore */ }
                        }
                    }
                    break;
                }

                case "backend_error_occurred": {
                    if ((msg as any).trigger_event === "request_dynamic_region_evaluation") {
                        const id = (msg as any).request_id;
                        const frame = this.dynamicRegionRequests.get(id);
                        if (frame !== undefined) {
                            if (id === this.dynamicRegionRequestId) this.dynamicRegionEvaluationAppliedFrame = null;
                            this.handleDynamicRegionEvaluationResponse(frame, id, false, false);
                        }
                    }
                    const errorType = typeof (msg as any).error_type === "string" ? (msg as any).error_type : "BackendError";
                    const errorMessage = typeof (msg as any).error_message === "string" ? (msg as any).error_message : "Backend action failed.";
                    this.showToast(`${errorType}: ${errorMessage}`, 6000);
                    break;
                }

                case "selection_query_preview": {
                    this.groupPanel.updateSelectionQueryPreview(msg as any);
                    break;
                }

                case "set_figure_spec":
                    // The shared workbench projection below owns the figure settings.
                    break;
                case "set_canvas_visibility": {
                    const visible = (msg as any).visible !== false;
                    this.setCanvasVisibility(visible);
                    break;
                }

                default:
                    console.warn("[MolSysViewer] unknown op:", (msg as any).op, msg);
                    break;
            }
            const refreshTargets = PANEL_REFRESH_BY_OPERATION[msg.op as KnownViewerMessage["op"]] ?? [];
            if (refreshTargets.includes("addons")) this.applyWorkbenchMessage(msg);
            if (refreshTargets.includes("navigate")) this.refreshNavigatePanel(false);
            if (refreshTargets.includes("addons")) this.refreshAddonsPanel(false);
            if (refreshTargets.length > 0) this.refreshPanelWorkspaceChrome();
            this.syncStripOverlaysForMessage(msg);
            // Absolute geometry is also a complete scene. Camera authority
            // disables Mol*'s automatic first framing, so addon-first workspaces
            // must receive it here just as molecular loads do. Follow additions
            // only until the user explicitly chooses a viewpoint.
            if (typeof msg.op === "string" && msg.op.startsWith("add_") && !this.getStructureData()
                && !this.state.hasIntentionalViewpoint() && this.state.hasSceneContent()) {
                await this.frameLoadedStructure(10000, true);
            }
        } catch (error) {
            console.error("[MolSysViewer] Error handling message:", msg, error);
            if (options.throwOnError) throw error;
        } finally {
            if (isLoaderOp) this.setStructureLoadPending(false);
            else if (PANEL_REFRESH_BY_OPERATION[msg.op as KnownViewerMessage["op"]]?.includes("addons")) {
                this.updateWelcomeState();
            }
            // A follower's next queued projection must not replace a coherent
            // prefix before its capture draw. The primary retains its ready
            // frame through its own clock, leaving its message queue runnable.
            // Incoherent prefixes never wait for their scientific replies.
            await this.capturePresentation?.afterSceneMessage(() => !this.disposed && this.trajectory.isFollower
                && this.areFrameProjectionsCurrent(this.trajectory.getTrajectoryState().currentFrame));
        }
    }

    async handleArrayNativeMolSysMessage(
        msg: LoadMolSysArrayPayloadMessage,
        buffers: readonly DataView[],
    ): Promise<void> {
        this.setStructureLoadPending(true);
        try {
            const payload = decodeArrayNativeMolSys(msg, buffers);
            await this.loadArrayNativeMolSysPayload(payload, msg.label);
        } finally {
            this.setStructureLoadPending(false);
        }
    }

    async loadArrayNativeMolSysPayload(
        payload: DecodedArrayNativeMolSys,
        label?: string,
    ): Promise<void> {
        this.setStructureLoadPending(true);
        try {
            this.trajectory.setExpectedFrameCount(payload.nStructures);
            await this.loader.loadArrayNativeMolSysPayload(payload, label);
        } finally {
            this.setStructureLoadPending(false);
        }
    }

    // Helper accessors for internal state management
    
    getStructureData(): Structure | undefined {
        const structures = this.plugin.managers.structure.hierarchy.current.structures;
        const last = structures.length ? structures[structures.length - 1] : undefined;
        return last?.cell.obj?.data;
    }

    private getComponents(): StructureComponentRef[] {
        const structures = this.plugin.managers.structure.hierarchy.current.structures;
        const last = structures.length ? structures[structures.length - 1] : undefined;
        return last?.components ?? [];
    }

    hasRegion(tag: string): boolean {
        return this.state.hasRegion(tag);
    }

    isRegionHidden(tag: string): boolean | undefined {
        return this.state.isRegionHidden(tag);
    }

    private captureCurrentStructure() {
        const structures = this.plugin.managers.structure.hierarchy.current.structures;
        const last = structures.length ? structures[structures.length - 1] : undefined;
        if (last) {
            const structure = last.cell.obj?.data;
            this.currentStructure = last.cell.transform.ref as any;
            this.groupPanel.setStructure(structure);
            this.refreshNavigatePanel();
            this.addonsPanel.setVisible(true);
            if (structure) {
                this.activeSelection.setAllAvailableItems(buildGroupItemsFromStructure(structure));
            }
            // Notify state handler that structure is ready so it can apply pending ops
            this.state.onStructureLoaded();
            this.trajectory.notifyListeners();
            void this.frameLoadedStructure();
        } else {
            this.currentStructure = undefined;
            this.groupPanel.setStructure(undefined);
            this.refreshNavigatePanel();
            this.activeSelection.setAllAvailableItems([]);
        }
        this.updateWelcomeState();
    }

    /**
     * Frame a freshly loaded structure. Ours to do since `takeCameraAuthority`.
     *
     * Contract S9. With `manualReset` set, Mol* no longer frames anything by
     * itself — **including the rescue that used to hide this whole class of
     * defect**, which is why the first regression test written for it passed with
     * the fix removed. This call is now the only thing that frames the scene, so
     * it is a guarantee rather than a convenience.
     *
     * Two properties it has to have:
     *
     * - **Ask only once the scene has content.** `resolveCameraReset` clears
     *   `cameraResetRequested` whether or not it acted, so a request made against
     *   an empty scene is consumed and silently lost.
     * - **Re-ask if it did not take.** `radiusMax` still being 0 afterwards is
     *   exactly the test Mol*'s own `syncVisibility` uses for "never framed".
     *
     * The request also sets `radiusMax` from a *finished* scene on its way past
     * (`canvas3d.js:691`, not gated by `manualReset`), so framing and the camera
     * bound are established by the same call and cannot disagree.
     */
    private async frameLoadedStructure(timeoutMs = 10000, forceInitialGeometry = false): Promise<void> {
        const canvas3d: any = this.plugin.canvas3d;
        if (!canvas3d) return;
        const token = ++this.frameRequestToken;
        const deadline = Date.now() + timeoutMs;
        // State transforms can finish before Canvas3D commits their renderables.
        // Commit the first absolute geometry before reading its scene bounds.
        if (forceInitialGeometry) canvas3d.commit?.(true);
        let requested = !forceInitialGeometry;

        const sceneHasContent = () => (canvas3d.boundingSphere?.radius ?? 0) > 0;

        // The request is only *resolved* during a draw, so ask for one rather than
        // waiting for something else to need it. A visible canvas draws anyway;
        // an idle or offscreen one may not, and then the framing never happens.
        const request = () => {
            canvas3d.requestCameraReset?.({ durationMs: 0, snapshot: (_scene: unknown, camera: Camera) => {
                // Mol* may consume this reset after a later explicit snapshot
                // or input. Preserve that current pose if this initial-fit
                // owner has retired; otherwise keep Mol*'s native focus.
                return token === this.frameRequestToken ? {} : camera.getSnapshot();
            } });
            canvas3d.requestDraw?.();
            requested = true;
        };
        // Mol* 5.4.1 exposes cached sphere objects. With manualReset enabled,
        // the first all-scene bounds may still be zero until resolving a reset
        // asks the scene to calculate them. Waiting for that cache first would
        // deadlock the first shape-only frame.
        if (forceInitialGeometry) request();

        // "Did it land?" cannot be `radiusMax > 0`: Mol*'s *default* is 10
        // (`camera.js:230`), so that test passes on a camera that has never framed
        // anything — it reported success here while the viewer sat unframed at its
        // initial position. `resolveCameraReset` sets `radiusMax = getSceneRadius()`,
        // so agreeing with the scene radius is what actually distinguishes them.
        const framed = () => {
            if (!requested) return false;
            if (forceInitialGeometry) {
                const state = canvas3d.camera?.state;
                const bounds = canvas3d.boundingSphereVisible;
                if (!(state?.radius > 0) || !bounds || Vec3.distance(state.target, bounds.center) > 0.01) return false;
            }
            const radiusMax = canvas3d.camera?.state?.radiusMax ?? 0;
            const sceneRadius = (canvas3d.boundingSphere?.radius ?? 0)
                * (canvas3d.props?.sceneRadiusFactor ?? 1);
            if (sceneRadius <= 0) return false;
            return Math.abs(radiusMax - sceneRadius) / sceneRadius < 0.1;
        };

        // Re-ask on every tick rather than on a slow retry cadence. The request is
        // just a flag Mol* consumes at the next fully-committed frame, so asking
        // again is free, and asking rarely costs the user a visibly unframed
        // viewer: at a 120ms cadence this framed 1.3s later than Mol* did on its
        // own, which is a regression the user would see as a late jump.
        while (Date.now() < deadline) {
            if (token !== this.frameRequestToken) return;
            if (forceInitialGeometry && this.state.hasIntentionalViewpoint()) return;
            if (framed()) return;
            if (sceneHasContent()) request();
            else canvas3d.requestDraw?.();
            await new Promise(resolve => setTimeout(resolve, 16));
        }
    }

    /** Serialises framing so a newer load cannot be overtaken by an older one. */
    private frameRequestToken = 0;

    private cancelInitialFraming(): void {
        this.frameRequestToken++;
    }

    /**
     * Say so when the camera ends up somewhere nobody chose.
     *
     * Contract S9's detection half. `takeCameraAuthority` is supposed to make
     * this impossible, but it rests on two params Mol* declares `isHidden`: a
     * release that *removes* them breaks the build, while one that changes their
     * *semantics* would remove the protection with everything still compiling and
     * every test still green. This is the only thing that would tell us.
     *
     * **Reported, never repaired.** The condition — the camera closer to its
     * target than the scene's own radius, i.e. inside the structure — is sharp
     * enough to diagnose and not sharp enough to act on: it cannot distinguish a
     * clamp from a viewpoint the user deliberately flew into. As a repair a false
     * positive yanks the camera; as a signal it costs a log line. That asymmetry
     * is the whole argument, and it is why the earlier repair attempt was dropped.
     */
    /**
     * Check the camera once a scene mutation has actually finished on screen.
     *
     * Not awaited by the caller: this must not delay the message queue, and the
     * answer is not available yet anyway — `commit()` returns before the geometry
     * arrives, which is the very gap Contract S9 is about. Waits for the scene to
     * carry something again, then looks once.
     */
    private checkCameraAfterSceneMutation(after: string, timeoutMs = 10000): void {
        const canvas3d: any = this.plugin.canvas3d;
        if (!canvas3d) return;
        void (async () => {
            const deadline = Date.now() + timeoutMs;
            while (Date.now() < deadline) {
                if ((canvas3d.boundingSphere?.radius ?? 0) > 0) {
                    this.reportStrandedCamera(after);
                    return;
                }
                await new Promise(resolve => setTimeout(resolve, 50));
            }
        })();
    }

    private reportStrandedCamera(after: string): void {
        const canvas3d: any = this.plugin.canvas3d;
        const state = canvas3d?.camera?.state;
        const sceneRadius = canvas3d?.boundingSphere?.radius ?? 0;
        if (!state || sceneRadius <= 0) return;
        const distance = Math.hypot(
            state.position[0] - state.target[0],
            state.position[1] - state.target[1],
            state.position[2] - state.target[2],
        );
        if (distance >= sceneRadius) return;
        this.notify?.({
            event: "camera_stranded_inside_scene",
            distance: Number(distance.toFixed(2)),
            scene_radius: Number(sceneRadius.toFixed(2)),
            after,
        });
    }

    private async removeLoadedStructure() {
        if (!this.loadedStructure) return;
        await this.state.clearState(); // Clear regions/layers first
        const refs: Array<StateObjectRef | undefined> = [
            this.loadedStructure.structure,
            this.loadedStructure.trajectory,
            this.loadedStructure.data,
        ];
        for (const ref of refs) {
            const resolved = StateObjectRef.resolveRef(ref);
            if (resolved) {
                await PluginCommands.State.RemoveObject(this.plugin, {
                    state: this.plugin.state.data,
                    ref: resolved,
                    removeParentGhosts: true,
                });
            }
        }
        this.loadedStructure = undefined;
        this.currentStructure = undefined;
        this.groupPanel.setStructure(undefined);
        this.updateWelcomeState();
    }

    private applyWorkbenchMessage(msg: ViewerMessage): void {
        const op = (msg as any)?.op;
        if (typeof op !== "string") return;

        if (op === "clear_all") {
            this.addonsScene = null;
            this.addonsActive = null;
            this.addonsContext = null;
            return;
        }

        if (op === "clear_scene") {
            const options = (msg as any).options ?? {};
            if (options.styles) this.addonsScene = null;
            if (this.addonsActive?.section === "annotations" && options.labels) this.addonsActive = null;
            if (this.addonsActive?.section === "shapes" && options.shapes) this.addonsActive = null;
            if (this.addonsContext?.section === "annotations" && options.labels) this.addonsContext = null;
            if (this.addonsContext?.section === "shapes" && options.shapes) this.addonsContext = null;
            return;
        }

        if (op === "delete_layer") {
            const tag = (msg as any).tag;
            if (typeof tag !== "string") return;
            if (this.addonsActive?.tag === tag) this.addonsActive = null;
            if (this.addonsContext?.tag === tag) this.addonsContext = null;
            return;
        }

        if (op === "set_layer_tag") {
            const oldTag = (msg as any).tag;
            const newTag = (msg as any).new_tag;
            const kind = (msg as any).kind;
            if (typeof oldTag !== "string" || typeof newTag !== "string") return;
            const section = kind === "annotation"
                ? "annotations"
                : kind === "measurement"
                    ? "measurements"
                    : kind === "shape"
                        ? "shapes"
                        : null;
            if (section !== null) {
                if (this.addonsActive?.section === section && this.addonsActive.tag === oldTag) {
                    this.addonsActive = { section, tag: newTag };
                }
                if (this.addonsContext?.section === section && this.addonsContext.tag === oldTag) {
                    this.addonsContext = { section, tag: newTag };
                }
            }
            return;
        }

        if (op === "load_molsys_payload" || op === "load_structure_from_string" || op === "load_pdb_string" ||
            op === "load_structure_from_url" || op === "load_pdb_id") {
            if (this.addonsScene === null) {
                this.addonsScene = {
                    figurePreset: "publication-light",
                    figureScale: 2.0,
                    figureVariants: ["dark", "transparent"],
                };
            }
            return;
        }

        if (op === "set_whole_representation") {
            const styleTag =
                typeof (msg as any).user_preset?.name === "string"
                    ? (msg as any).user_preset.name
                    : typeof (msg as any).preset === "string"
                        ? (msg as any).preset
                        : undefined;
            const preset =
                typeof (msg as any).preset === "string"
                    ? (msg as any).preset
                    : typeof (msg as any).representation === "string"
                        ? (msg as any).representation
                        : undefined;
            this.addonsScene = {
                ...this.addonsScene,
                styleTag,
                preset,
                figurePreset: this.addonsScene?.figurePreset ?? "publication-light",
                figureScale: this.addonsScene?.figureScale ?? 2.0,
                figureVariants: this.addonsScene?.figureVariants ?? ["dark", "transparent"],
            };
        }

        if (op === "set_figure_spec") {
            const figureBackground = typeof (msg as any).figure_background === "string" ? (msg as any).figure_background as string : undefined;
            const figurePreset = typeof (msg as any).figure_preset === "string" ? (msg as any).figure_preset : undefined;
            const figureScale = typeof (msg as any).figure_scale === "number" ? (msg as any).figure_scale : undefined;
            const figureVariants = Array.isArray((msg as any).figure_variants) ? (msg as any).figure_variants as string[] : undefined;
            this.addonsScene = {
                ...this.addonsScene,
                ...(figurePreset !== undefined ? { figurePreset } : {}),
                ...(figureScale !== undefined ? { figureScale } : {}),
                ...(figureVariants !== undefined ? { figureVariants } : {}),
                ...(figureBackground !== undefined ? { figureBackground } : {}),
            };
        }
    }

    private refreshAddonsPanel(refreshChrome = true): void {
        this.groupPanel.setLayers(
            [...this.layerSummaries].sort((left, right) => left.tag.localeCompare(right.tag)),
        );
        this.groupPanel.setAnnotations(
            [...this.annotationSummaries].sort((left, right) => left.tag.localeCompare(right.tag)),
            this.annotationSettings,
        );
        this.groupPanel.setMeasurements(
            [...this.measurementSummaries].sort((left, right) => left.tag.localeCompare(right.tag)),
            this.measurementSettings,
        );
        this.groupPanel.setShapes(
            [...this.shapeSummaries].sort((left, right) => left.tag.localeCompare(right.tag)),
            this.shapeRenderStatuses,
        );
        this.groupPanel.setLayerObjects([
            ...this.interactionSummaries.map(item => ({ kind: "interaction" as const, tag: item.tag, title: item.analysis_name, layerTag: item.layer_tag, hidden: item.hidden })),
            ...this.annotationSummaries.map((item) => ({
                kind: "annotation" as const,
                tag: item.tag,
                owner: item.owner,
                title: item.text,
                layerTag: item.layerTag,
                hidden: item.hidden,
            })),
            ...this.measurementSummaries.map((item) => ({
                kind: "measurement" as const,
                tag: item.tag,
                owner: item.owner,
                title: `${item.kind[0].toUpperCase()}${item.kind.slice(1)}`,
                layerTag: item.layerTag,
                hidden: item.hidden,
            })),
            ...this.shapeSummaries.map((item) => ({
                kind: "shape" as const,
                tag: item.tag,
                owner: item.owner,
                title: item.title,
                layerTag: item.layerTag,
                hidden: item.hidden,
            })),
        ]);

        const canvas3d = this.plugin.canvas3d;
        const fogName = canvas3d?.props.cameraFog?.name;
        const fogIntensity = (canvas3d?.props.cameraFog?.params as { intensity?: number } | undefined)?.intensity;
        this.groupPanel.setScene({
            styleTag: this.addonsScene?.styleTag,
            preset: this.addonsScene?.preset,
            figurePreset: this.addonsScene?.figurePreset,
            figureScale: this.addonsScene?.figureScale,
            figureVariants: this.addonsScene?.figureVariants,
            figureBackground: this.addonsScene?.figureBackground,
            imageWidth: canvas3d?.webgl.gl.drawingBufferWidth,
            imageHeight: canvas3d?.webgl.gl.drawingBufferHeight,
            isDarkMode: this.scene.isDarkMode,
            isSpinActive: this.scene.isSpinActive,
            isSwingActive: this.scene.isSwingActive,
            cameraMode: canvas3d?.props.camera?.mode ?? "perspective",
            fogEnabled: fogName === "on",
            fogIntensity: typeof fogIntensity === "number" ? fogIntensity / 100 : 0.5,
        });
        if (this.currentWorkspace === "core") {
            this.addonsPanel.setActiveWorkspacePanel(null);
        } else {
            const panels = this.getWorkspacePanels(this.currentWorkspace);
            const selectedId = this.ensureWorkspacePanelSelection(this.currentWorkspace);
            this.addonsPanel.setWorkspacePanels(
                panels.map((item) => ({
                    id: item.id,
                    title: item.title,
                    description: item.description,
                    entry: item.entry,
                    addon: item.addon,
                    active: item.id === selectedId,
                })),
                (panelId) => {
                    this.selectWorkspacePanel(this.currentWorkspace, panelId);
                },
            );
            const activePanel = panels.find((item) => item.id === selectedId) ?? null;
            const workspaceTitle = this.getWorkspaceOptions().find((item) => item.id === this.currentWorkspace)?.title ?? this.currentWorkspace;
            const workspaceSections = this.addonSections.filter((item) => item.workspaceId === this.currentWorkspace);
            const activeAddonSummary = activePanel
                ? this.addonsList.find((item) => item.name === activePanel.addon)
                : null;
            this.addonsPanel.setActiveWorkspacePanel(
                activePanel
                    ? {
                        workspaceTitle,
                        title: activePanel.title,
                        description: activePanel.description,
                        entry: activePanel.entry,
                        addon: activePanel.addon,
                        contextActionTitles: activeAddonSummary?.contextActionTitles ?? [],
                        exportHelperTitles: activeAddonSummary?.exportHelperTitles ?? [],
                        sections: workspaceSections
                            .filter((item) => item.panelId === undefined || item.panelId === activePanel.id)
                            .map((item) => ({
                                key: item.key,
                                title: item.title,
                                itemTitle: item.itemTitle,
                                itemSubtitle: item.itemSubtitle,
                            })),
                    }
                    : null,
            );
        }
        this.addonsPanel.setAddons(
            this.addonsList.map((item) => ({
                ...item,
                active: this.currentWorkspace !== "core" && this.workspaceBelongsToAddon(this.currentWorkspace, item.name),
            }))
        );
        this.addonsPanel.setAddonDiagnostics(this.addonDiagnostics);
        this.addonsPanel.setAddonWorkbenchSections([]);
        if (refreshChrome) this.refreshPanelWorkspaceChrome();
    }

    private buildAddonWorkspaceSummary(msg: any): WorkspaceRuntime[] {
        const specs: any[] = Array.isArray(msg?.workspace_specs) ? msg.workspace_specs : [];
        return specs
            .filter((item: any) => typeof item?.id === "string" && typeof item?.title === "string")
            .map((item: any) => ({
                id: item.id as string,
                title: item.title as string,
                addon: typeof item?.addon === "string" ? item.addon as string : undefined,
                order: Number.isFinite(item?.order) ? item.order as number : 0,
                entryPanel: typeof item?.entry_panel === "string" ? item.entry_panel as string : undefined,
            }))
            .sort((left, right) => left.order - right.order || left.id.localeCompare(right.id));
    }

    private buildAddonPanelSummary(msg: any): AddonPanelRuntime[] {
        const specs: any[] = Array.isArray(msg?.panel_specs) ? msg.panel_specs : [];
        const workspaceSpecs = Array.isArray(msg?.workspace_specs) ? msg.workspace_specs : [];
        const workspaceByAddon = new Map<string, string>();
        for (const item of workspaceSpecs) {
            if (typeof item?.addon !== "string" || typeof item?.id !== "string") continue;
            if (!workspaceByAddon.has(item.addon)) workspaceByAddon.set(item.addon, item.id);
        }
        return specs
            .filter(
                (item: any) =>
                    typeof item?.addon === "string"
                    && typeof item?.id === "string"
                    && typeof item?.title === "string"
                    && (item?.target === undefined || item?.target === "panel_mode"),
            )
            .map((item: any) => ({
                key: `${item.addon}:${item.id}`,
                workspaceId: workspaceByAddon.get(item.addon as string) ?? (item.addon as string),
                addon: item.addon as string,
                id: item.id as string,
                title: item.title as string,
                order: Number.isFinite(item?.order) ? item.order as number : 0,
                description: typeof item?.description === "string" ? item.description as string : undefined,
                entry: typeof item?.entry === "string" ? item.entry as string : undefined,
                widget_class: typeof item?.widget_class === "string" ? item.widget_class as string : undefined,
            }))
            .sort((left, right) => left.order - right.order || left.key.localeCompare(right.key));
    }

    private buildAddonRuntimeSummary(msg: any): AddonRuntimeSummary[] {
        const records = Array.isArray(msg?.addon_records) ? msg.addon_records : [];
        const workspaceSpecs = Array.isArray(msg?.workspace_specs) ? msg.workspace_specs : [];
        const panelSpecs = Array.isArray(msg?.panel_specs) ? msg.panel_specs : [];
        const workbenchSections = Array.isArray(msg?.addon_sections) ? msg.addon_sections : [];
        const contextActionSpecs = Array.isArray(msg?.context_action_specs) ? msg.context_action_specs : [];
        const exportHelperSpecs = Array.isArray(msg?.export_helper_specs) ? msg.export_helper_specs : [];

        const workspaceTitle = (name: string, workspaces: any[]) => {
            const titled = workspaces.filter((item) => typeof item?.title === "string" && item.title.trim());
            return (titled.find((item) => item.id === name) ?? titled[0])?.title;
        };

        if (records.length > 0) {
            return records.map((rec: any) => ({
                name: rec.name,
                title: workspaceTitle(rec.name, Array.isArray(rec.workspaces) ? rec.workspaces : [])
                    ?? workspaceTitle(rec.name, workspaceSpecs.filter((item: any) => item?.addon === rec.name)),
                enabled: rec.enabled !== false,
                description: rec.description || "",
                workspaceTitles: workspaceSpecs
                    .filter((item: any) => item?.addon === rec.name && typeof item?.title === "string")
                    .map((item: any) => item.title as string),
                panelTitles: panelSpecs
                    .filter((item: any) => item?.addon === rec.name && typeof item?.title === "string")
                    .map((item: any) => item.title as string),
                workbenchTitles: workbenchSections
                    .filter((item: any) => item?.addon === rec.name && typeof item?.title === "string")
                    .map((item: any) => item.title as string),
                contextActionTitles: contextActionSpecs
                    .filter((item: any) => item?.addon === rec.name && typeof item?.title === "string")
                    .map((item: any) => item.title as string),
                exportHelperTitles: exportHelperSpecs
                    .filter((item: any) => item?.addon === rec.name && typeof item?.title === "string")
                    .map((item: any) => item.title as string),
            })).sort((left: { name: string }, right: { name: string }) => left.name.localeCompare(right.name));
        }

        const names: string[] = Array.isArray(msg?.addons)
            ? msg.addons.filter((value: unknown): value is string => typeof value === "string")
            : [];

        return names
            .map((name) => ({
                name,
                title: workspaceTitle(name, workspaceSpecs.filter((item: any) => item?.addon === name)),
                enabled: true,
                description: "",
                workspaceTitles: workspaceSpecs
                    .filter((item: any) => item?.addon === name && typeof item?.title === "string")
                    .map((item: any) => item.title as string),
                panelTitles: panelSpecs
                    .filter((item: any) => item?.addon === name && typeof item?.title === "string")
                    .map((item: any) => item.title as string),
                workbenchTitles: workbenchSections
                    .filter((item: any) => item?.addon === name && typeof item?.title === "string")
                    .map((item: any) => item.title as string),
                contextActionTitles: contextActionSpecs
                    .filter((item: any) => item?.addon === name && typeof item?.title === "string")
                    .map((item: any) => item.title as string),
                exportHelperTitles: exportHelperSpecs
                    .filter((item: any) => item?.addon === name && typeof item?.title === "string")
                    .map((item: any) => item.title as string),
            }))
            .sort((left, right) => left.name.localeCompare(right.name));
    }

    private buildAddonSectionSummary(msg: any): AddonSectionRuntime[] {
        const specs: any[] = Array.isArray(msg?.addon_sections) ? msg.addon_sections : [];
        const workspaceSpecs = Array.isArray(msg?.workspace_specs) ? msg.workspace_specs : [];
        const workspaceByAddon = new Map<string, string>();
        for (const item of workspaceSpecs) {
            if (typeof item?.addon !== "string" || typeof item?.id !== "string") continue;
            if (!workspaceByAddon.has(item.addon)) workspaceByAddon.set(item.addon, item.id);
        }
        return specs
            .filter(
                (item: any) =>
                    typeof item?.addon === "string"
                    && typeof item?.id === "string"
                    && typeof item?.title === "string"
                    && (item?.target_panel === undefined || item?.target_panel === "addons")
            )
            .map((item: any) => ({
                key: `${item.addon}:${item.id}`,
                workspaceId: workspaceByAddon.get(item.addon as string) ?? (item.addon as string),
                addon: item.addon as string,
                title: item.title as string,
                itemTitle: `Add-on: ${item.addon as string}`,
                itemSubtitle: typeof item?.entry === "string" ? item.entry as string : undefined,
                panelId: typeof item?.meta?.panel === "string" ? item.meta.panel : undefined,
            }))
            .sort((left, right) => left.key.localeCompare(right.key));
    }

    private buildAddonContextActionSummary(msg: any): AddonContextActionRuntime[] {
        const specs: any[] = Array.isArray(msg?.context_action_specs) ? msg.context_action_specs : [];
        return specs
            .filter((item: any) => typeof item?.addon === "string" && typeof item?.id === "string" && typeof item?.title === "string")
            .map((item: any) => ({
                addon: item.addon as string,
                id: item.id as string,
                title: item.title as string,
                target_kinds: Array.isArray(item.target_kinds)
                    ? item.target_kinds.filter((value: unknown): value is string => typeof value === "string")
                    : [],
                group: typeof item.group === "string" ? item.group : undefined,
            }))
            .sort((left, right) => `${left.addon}:${left.id}`.localeCompare(`${right.addon}:${right.id}`));
    }

    private buildAddonDiagnosticSummary(msg: any): AddonDiagnosticRuntime[] {
        const discoveryFailures = Array.isArray(msg?.discovery_failures) ? msg.discovery_failures : [];
        const lifecycleFailures = Array.isArray(msg?.lifecycle_failures) ? msg.lifecycle_failures : [];
        return [
            ...discoveryFailures.map((item: any) => ({ ...item, kind: typeof item?.kind === "string" ? item.kind : "discovery" })),
            ...lifecycleFailures.map((item: any) => ({ ...item, kind: typeof item?.kind === "string" ? item.kind : "lifecycle" })),
        ]
            .filter((item: any) => typeof item?.source === "string" && typeof item?.reason === "string")
            .map((item: any) => ({
                kind: typeof item?.kind === "string" ? item.kind as string : undefined,
                source: item.source as string,
                reason: item.reason as string,
                traceback: typeof item?.traceback === "string" ? item.traceback as string : undefined,
            }))
            .sort((left, right) => left.source.localeCompare(right.source));
    }

    private refreshNavigatePanel(refreshChrome = true): void {
        this.groupPanel.setSavedSelections(this.savedSelections);
        this.groupPanel.setWholeSummary(this.state.getWholeSummary());
        this.groupPanel.setRegionStyleOptions({
            ...this.state.getRegionStyleOptions(),
            wholeHidden: this.state.isWholeHidden(),
        });
        this.groupPanel.setRegions(
            this.state.getRegionSummaries().map((item) => ({
                tag: item.tag,
                atom_count: item.atom_count,
                hidden: item.hidden,
                enabled: item.enabled,
                // Forward layer membership (Phase 9) to the panel; without it the
                // Layers subpanel never groups a region under its layer.
                layer: item.layer,
                mode: item.mode,
                frame_dependent: item.frame_dependent,
                representation: item.representation,
                preset: item.preset,
                representation_params: item.representation_params,
                overlap_tags: item.overlap_tags,
                available_attributes: item.available_attributes,
            }))
        );
        if (refreshChrome) this.refreshPanelWorkspaceChrome();
    }

    private getWorkspaceOptions(): WorkspaceRuntime[] {
        const options: WorkspaceRuntime[] = [
            { id: "core", title: "Core", subtitle: "Studio + Workbench" },
        ];

        for (const workspace of this.addonWorkspaces) {
            const panelCount = this.getWorkspacePanels(workspace.id).length;
            const workbenchSections = this.addonSections.filter((item) => item.workspaceId === workspace.id);
            const workbenchSectionCount = workbenchSections.length;
            const workbenchSectionTitles = workbenchSections.map((item) => item.title);
            const contextActionCount = this.addonContextActions.filter((item) => this.workspaceBelongsToAddon(workspace.id, item.addon)).length;
            const exportHelperCount = this.addonsList.find((item) => item.name === workspace.addon)?.exportHelperTitles.length ?? 0;
            const totalVisible = panelCount + workbenchSectionCount;
            if (totalVisible <= 0) continue;

            const summaryParts: string[] = [];
            if (panelCount > 0) summaryParts.push(`${panelCount} panel${panelCount === 1 ? "" : "s"}`);
            if (workbenchSectionCount > 0) summaryParts.push(`${workbenchSectionCount} section${workbenchSectionCount === 1 ? "" : "s"}`);
            if (contextActionCount > 0) summaryParts.push(`${contextActionCount} context action${contextActionCount === 1 ? "" : "s"}`);
            if (exportHelperCount > 0) summaryParts.push(`${exportHelperCount} export helper${exportHelperCount === 1 ? "" : "s"}`);

            options.push({
                ...workspace,
                subtitle: summaryParts.join(" · "),
                panelCount,
                workbenchSectionCount,
                workbenchSectionTitles,
                contextActionCount,
                exportHelperCount,
            });
        }

        return options;
    }

    private getWorkspacePanels(workspaceId: string): AddonPanelRuntime[] {
        return this.addonPanels.filter((item) => item.workspaceId === workspaceId);
    }

    private isSelectedAddonPanel(addon: string, panelId: string): boolean {
        const workspace = this.currentWorkspace;
        return workspace !== "core" && this.currentWorkspacePanelByWorkspace.get(workspace) === panelId
            && this.getWorkspacePanels(workspace).some(panel => panel.id === panelId && panel.addon === addon && !!panel.widget_class);
    }

    private ensureWorkspacePanelSelection(workspaceId: string): string | null {
        const panels = this.getWorkspacePanels(workspaceId);
        if (panels.length === 0) {
            this.currentWorkspacePanelByWorkspace.delete(workspaceId);
            return null;
        }
        const current = this.currentWorkspacePanelByWorkspace.get(workspaceId);
        if (current && panels.some((item) => item.id === current)) return current;
        const entry = this.addonWorkspaces.find(item => item.id === workspaceId)?.entryPanel;
        const next = panels.find(item => item.id === entry)?.id ?? panels[0].id;
        this.currentWorkspacePanelByWorkspace.set(workspaceId, next);
        return next;
    }

    private cleanupActivePanelWidget(preserveWorkspaceChrome = false): void {
        this.systemSyncOverlay?.setReader?.(null);
        if (this.activePanelWidgetKey) {
            const parts = this.activePanelWidgetKey.split(":");
            if (parts.length > 0) {
                const addonName = parts[0];
                this.addonListeners.delete(addonName);
            }
        }
        if (this.activePanelCleanup) {
            try { this.activePanelCleanup(); } catch { /* ignore */ }
            this.activePanelCleanup = null;
        }
        this.activePanelMsgListeners = [];
        this.activePanelWidgetKey = null;
        if (preserveWorkspaceChrome) {
            this.addonsPanel.unmountAddonWidgetOnly();
        } else {
            this.addonsPanel.unmountAddonWidget();
        }
    }

    private selectWorkspacePanel(workspaceId: string, panelId: string): void {
        const panels = this.getWorkspacePanels(workspaceId);
        if (!panels.some((item) => item.id === panelId)) return;

        // Unmount previous widget panel if navigating away from one
        const prevPanelId = this.currentWorkspacePanelByWorkspace.get(workspaceId);
        if (prevPanelId && prevPanelId !== panelId) {
            const prevPanel = panels.find((item) => item.id === prevPanelId);
            if (prevPanel?.widget_class) {
                this.notify?.({ event: "panel_unmount", addon: prevPanel.addon, panel: prevPanelId });
                this.cleanupActivePanelWidget(true);
            }
        }

        this.currentWorkspacePanelByWorkspace.set(workspaceId, panelId);

        // Mount new widget panel if it has one
        const newPanel = panels.find((item) => item.id === panelId);
        const newKey = `${newPanel?.addon}:${panelId}`;
        if (newPanel?.widget_class && this.activePanelWidgetKey !== newKey) {
            this.notify?.({ event: "panel_navigate", addon: newPanel.addon, panel: panelId });
        } else if (!newPanel?.widget_class) {
            this.cleanupActivePanelWidget();
        }

        this.refreshAddonsPanel();
        this.emitPanelModeState();
    }

    private workspaceBelongsToAddon(workspaceId: string, addonName: string): boolean {
        return this.addonWorkspaces.some((item) => item.id === workspaceId && item.addon === addonName);
    }

    private showToast(message: string, durationMs = 3000): void {
        const toast = document.createElement("div");
        toast.setAttribute("data-molsysviewer-toast", "true");
        Object.assign(toast.style, {
            position: "absolute",
            bottom: "48px",
            left: "50%",
            transform: "translateX(-50%)",
            background: "rgba(24,24,30,0.93)",
            color: "rgba(244,244,245,0.96)",
            border: "1px solid rgba(255,255,255,0.14)",
            borderRadius: "8px",
            padding: "7px 16px",
            fontSize: "12px",
            fontWeight: "500",
            zIndex: "9999",
            pointerEvents: "none",
            whiteSpace: "nowrap",
            opacity: "1",
            transition: "opacity 0.35s ease",
        });
        toast.textContent = message;
        if (!this.host.style.position || this.host.style.position === "static") {
            this.host.style.position = "relative";
        }
        this.host.appendChild(toast);
        setTimeout(() => {
            toast.style.opacity = "0";
            setTimeout(() => toast.remove(), 400);
        }, durationMs);
    }

    private injectGlobalStyles(): void {
        if (document.getElementById("molsysviewer-global-styles")) return;
        const style = document.createElement("style");
        style.id = "molsysviewer-global-styles";
        style.textContent = `
            [data-molsysviewer-group-panel] :is(button, input, select, textarea, summary):focus-visible,
            [data-molsysviewer-addons-panel] :is(button, input, select, textarea, summary):focus-visible {
                outline: 2px solid #a5b4fc !important;
                outline-offset: 2px;
            }
            /* Firefox Scrollbar Styling */
            [data-molsysviewer-group-panel] *,
            [data-molsysviewer-addons-panel] * {
                scrollbar-width: thin;
                scrollbar-color: rgba(255, 255, 255, 0.15) transparent;
            }

            /* Webkit Scrollbar Styling (Chrome, Safari, Edge) */
            [data-molsysviewer-group-panel] *::-webkit-scrollbar,
            [data-molsysviewer-addons-panel] *::-webkit-scrollbar,
            [data-molsysviewer-context-scroll]::-webkit-scrollbar {
                width: 6px;
                height: 6px;
            }
            [data-molsysviewer-group-panel] *::-webkit-scrollbar-track,
            [data-molsysviewer-addons-panel] *::-webkit-scrollbar-track,
            [data-molsysviewer-context-scroll]::-webkit-scrollbar-track {
                background: transparent;
            }
            [data-molsysviewer-group-panel] *::-webkit-scrollbar-thumb,
            [data-molsysviewer-addons-panel] *::-webkit-scrollbar-thumb,
            [data-molsysviewer-context-scroll]::-webkit-scrollbar-thumb {
                background: rgba(255, 255, 255, 0.15);
                border-radius: 3px;
                transition: background 0.15s ease;
            }
            [data-molsysviewer-group-panel] *::-webkit-scrollbar-thumb:hover,
            [data-molsysviewer-addons-panel] *::-webkit-scrollbar-thumb:hover,
            [data-molsysviewer-context-scroll]::-webkit-scrollbar-thumb:hover {
                background: rgba(255, 255, 255, 0.35);
            }

            /* Range Slider Styling */
            [data-molsysviewer-group-panel] input[type="range"] {
                -webkit-appearance: none;
                appearance: none;
                width: 100%;
                height: 4px;
                background: rgba(255, 255, 255, 0.12);
                border-radius: 2px;
                outline: none;
                transition: opacity 0.15s ease;
                accent-color: #6366f1;
            }
            [data-molsysviewer-group-panel] input[type="range"]::-webkit-slider-thumb {
                -webkit-appearance: none;
                appearance: none;
                width: 12px;
                height: 12px;
                border-radius: 50%;
                background: #6366f1;
                cursor: pointer;
                transition: transform 0.1s ease, background 0.1s ease;
            }
            [data-molsysviewer-group-panel] input[type="range"]::-webkit-slider-thumb:hover {
                transform: scale(1.2);
                background: #818cf8;
            }
            [data-molsysviewer-group-panel] input[type="range"]::-moz-range-thumb {
                width: 12px;
                height: 12px;
                border: 0;
                border-radius: 50%;
                background: #6366f1;
                cursor: pointer;
                transition: transform 0.1s ease, background 0.1s ease;
            }
            [data-molsysviewer-group-panel] input[type="range"]::-moz-range-thumb:hover {
                transform: scale(1.2);
                background: #818cf8;
            }

            /* Checkbox Styling */
            [data-molsysviewer-group-panel] input[type="checkbox"] {
                accent-color: #6366f1;
                cursor: pointer;
            }

            /* Custom Focus States */
            [data-molsysviewer-group-panel] input:focus,
            [data-molsysviewer-group-panel] select:focus {
                outline: none;
                box-shadow: 0 0 0 2px rgba(99, 102, 241, 0.35);
            }

            @keyframes molsysviewer-fade-in-up {
                from {
                    opacity: 0;
                    transform: translate(-50%, -46%);
                }
                to {
                    opacity: 1;
                    transform: translate(-50%, -50%);
                }
            }
        `;
        document.head.appendChild(style);
    }

    private setStructureLoadPending(pending: boolean): void {
        this.structureLoadPending = pending;
        this.updateWelcomeState();
    }

    private updateWelcomeState(): void {
        // A panel-only endpoint (the popped-out Studio/Add-ons window) has its
        // canvas hidden and never loads a structure: the panel snapshot carries
        // UI state and deliberately no geometry. "No structure" is therefore its
        // normal, correct condition, not an empty viewer waiting to be filled.
        // Showing the card there covers the panels that are the entire point of
        // the window, and offers a "Load Crambin" button that would load into a
        // canvas the user cannot see.
        if (this.welcomeDismissed || this.isPanelOnly || this.structureLoadPending || this.pointPlacement.active) {
            this.hideWelcomeCard();
            return;
        }
        const workspaceOpen = (this.groupPanel.isVisible() && this.groupPanel.isExpanded())
            || (this.addonsPanel.isVisible() && this.addonsPanel.isExpanded());
        if (workspaceOpen || this.getStructureData() || this.state.hasSceneContent()) {
            this.hideWelcomeCard();
        } else {
            this.showWelcomeCard();
        }
    }

    private showWelcomeCard(): void {
        if (this.welcomeCard) return;

        let fontStyle = document.getElementById("molsysviewer-font-varela") as HTMLStyleElement | null;
        if (!fontStyle) {
            fontStyle = document.createElement("style");
            fontStyle.id = "molsysviewer-font-varela";
            fontStyle.textContent = `@font-face {
                font-family: "Varela Round";
                src: url("${VARELA_ROUND_WOFF2_DATA_URL}") format("woff2");
                font-style: normal;
                font-weight: 400;
                font-display: swap;
            }`;
            document.head.appendChild(fontStyle);
        }

        const card = document.createElement("div");
        card.setAttribute("data-molsysviewer-welcome-card", "true");
        
        Object.assign(card.style, {
            position: "absolute",
            top: "50%",
            left: "50%",
            transform: "translate(-50%, -50%)",
            width: "360px",
            background: "rgba(18, 18, 22, 0.8)",
            backdropFilter: "blur(16px)",
            webkitBackdropFilter: "blur(16px)",
            border: "1px solid rgba(206, 80, 39, 0.15)",
            borderRadius: "16px",
            padding: "24px",
            color: "#f4f4f5",
            fontFamily: "'Varela Round', system-ui, -apple-system, sans-serif",
            boxShadow: "0 10px 30px rgba(0, 0, 0, 0.5), 0 0 25px rgba(206, 80, 39, 0.06), inset 0 1px 0 rgba(255, 255, 255, 0.08)",
            zIndex: "100",
            animation: "molsysviewer-fade-in-up 0.4s cubic-bezier(0.16, 1, 0.3, 1) forwards",
            display: "flex",
            flexDirection: "column",
            gap: "16px",
            pointerEvents: "auto",
        });

        const close = document.createElement("button");
        close.type = "button";
        close.title = "Close welcome card";
        close.setAttribute("aria-label", close.title);
        close.textContent = "×";
        Object.assign(close.style, {
            position: "absolute",
            top: "10px",
            right: "10px",
            width: "28px",
            height: "28px",
            padding: "0",
            borderRadius: "6px",
            border: "1px solid rgba(255,255,255,0.14)",
            background: "rgba(255,255,255,0.08)",
            color: "inherit",
            font: "20px/1 system-ui, sans-serif",
            cursor: "pointer",
        });
        close.addEventListener("click", event => {
            event.stopPropagation();
            this.welcomeDismissed = true;
            this.hideWelcomeCard();
        });
        card.appendChild(close);

        // 3D SVG Isotype (The three branded spheres representing atoms)
        const svgContainer = document.createElement("div");
        svgContainer.innerHTML = `
        <svg width="80" height="40" viewBox="0 0 160 80" style="margin: 0 auto 4px auto; display: block;">
          <defs>
            <radialGradient id="rad-orange" cx="35%" cy="35%" r="65%">
              <stop offset="0%" stop-color="#ff8966" />
              <stop offset="60%" stop-color="#ce5027" />
              <stop offset="100%" stop-color="#7a2408" />
            </radialGradient>
            <radialGradient id="rad-yellow" cx="35%" cy="35%" r="65%">
              <stop offset="0%" stop-color="#fff07a" />
              <stop offset="60%" stop-color="#ffcc00" />
              <stop offset="100%" stop-color="#a68500" />
            </radialGradient>
            <radialGradient id="rad-blue" cx="35%" cy="35%" r="65%">
              <stop offset="0%" stop-color="#4f93db" />
              <stop offset="60%" stop-color="#004082" />
              <stop offset="100%" stop-color="#002147" />
            </radialGradient>
          </defs>
          <circle cx="45" cy="50" r="24" fill="url(#rad-orange)" />
          <circle cx="80" cy="30" r="24" fill="url(#rad-yellow)" />
          <circle cx="115" cy="45" r="24" fill="url(#rad-blue)" />
        </svg>`;
        card.appendChild(svgContainer.firstElementChild!);

        const titleEl = document.createElement("div");
        Object.assign(titleEl.style, {
            fontSize: "20px",
            fontWeight: "700",
            background: "linear-gradient(135deg, #ce5027 0%, #ffcc00 100%)",
            webkitBackgroundClip: "text",
            webkitTextFillColor: "transparent",
            letterSpacing: "-0.02em",
            textAlign: "center",
            fontFamily: "'Varela Round', system-ui, -apple-system, sans-serif",
        });
        titleEl.textContent = "MolSysViewer";
        card.appendChild(titleEl);

        const descEl = document.createElement("div");
        Object.assign(descEl.style, {
            fontSize: "12px",
            lineHeight: "1.5",
            color: "rgba(244, 244, 245, 0.7)",
            textAlign: "center",
            marginBottom: "4px",
            fontFamily: "system-ui, -apple-system, sans-serif", // Clean body text
        });
        descEl.textContent = "An interactive, high-performance molecular visualization workbench integrated directly into your notebook.";
        card.appendChild(descEl);

        const codeBox = document.createElement("div");
        Object.assign(codeBox.style, {
            background: "rgba(0, 0, 0, 0.3)",
            border: "1px solid rgba(255, 255, 255, 0.04)",
            borderRadius: "8px",
            padding: "12px",
            fontFamily: "monospace",
            fontSize: "11px",
            color: "#ffcc00", // Branded yellow for code accent
            display: "flex",
            flexDirection: "column",
            gap: "4px",
        });

        const codeHeader = document.createElement("div");
        Object.assign(codeHeader.style, {
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            marginBottom: "6px",
            fontSize: "9px",
            fontFamily: "'Varela Round', system-ui, -apple-system, sans-serif",
            userSelect: "none",
        });

        const guideTitle = document.createElement("span");
        Object.assign(guideTitle.style, {
            color: "rgba(244, 244, 245, 0.4)",
            fontWeight: "600",
            textTransform: "uppercase",
            letterSpacing: "0.05em",
        });
        guideTitle.textContent = "Jupyter Quick Start";
        codeHeader.appendChild(guideTitle);

        const docsLink = document.createElement("a");
        docsLink.href = "https://www.uibcdf.org/molsysviewer/";
        docsLink.target = "_blank";
        docsLink.rel = "noopener noreferrer";
        docsLink.textContent = "Docs ↗";
        Object.assign(docsLink.style, {
            color: "rgba(255, 204, 0, 0.6)", // Muted branded yellow
            fontWeight: "600",
            textDecoration: "none",
            transition: "color 0.2s ease",
            cursor: "pointer",
        });
        docsLink.onmouseover = () => {
            docsLink.style.color = "#ffcc00"; // Bright branded yellow
        };
        docsLink.onmouseout = () => {
            docsLink.style.color = "rgba(255, 204, 0, 0.6)";
        };
        codeHeader.appendChild(docsLink);

        codeBox.appendChild(codeHeader);

        const line1 = document.createElement("span");
        line1.textContent = "import molsysviewer as msv";
        codeBox.appendChild(line1);

        const line2 = document.createElement("span");
        line2.textContent = "view = msv.new_view('1CRN')";
        line2.style.color = "#ff8966"; // Branded light orange for the argument
        codeBox.appendChild(line2);

        const line3 = document.createElement("span");
        line3.textContent = "view.show()";
        codeBox.appendChild(line3);

        card.appendChild(codeBox);

        const btn = document.createElement("button");
        Object.assign(btn.style, {
            background: "linear-gradient(135deg, #ce5027 0%, #ffcc00 100%)",
            color: "#ffffff",
            border: "none",
            borderRadius: "8px",
            padding: "10px 16px",
            fontSize: "13px",
            fontWeight: "600",
            cursor: "pointer",
            transition: "transform 0.2s ease, opacity 0.2s ease, box-shadow 0.2s ease",
            textAlign: "center",
            marginTop: "4px",
            boxShadow: "0 4px 12px rgba(206, 80, 39, 0.25)",
            fontFamily: "system-ui, -apple-system, sans-serif",
        });
        btn.textContent = this.initOptions?.hasAuthority !== false ? "Load systems…" : "Load Trial Structure (1CRN)";
        btn.setAttribute("data-molsysviewer-welcome-load", "true");

        btn.onmouseover = () => {
            btn.style.transform = "scale(1.02)";
            btn.style.boxShadow = "0 6px 16px rgba(206, 80, 39, 0.4)";
        };
        btn.onmouseout = () => {
            btn.style.transform = "none";
            btn.style.boxShadow = "0 4px 12px rgba(206, 80, 39, 0.25)";
        };
        btn.onclick = () => {
            if (this.initOptions?.hasAuthority !== false) {
                this.hideWelcomeCard();
                if (this.currentWorkspace !== "core") this.selectWorkspace("core");
                this.setPanelMode("navigate", true);
                this.groupPanel.openSystemLoading();
                return;
            }
            btn.style.opacity = "0.7";
            btn.textContent = "Loading Crambin...";
            void this.handleMessage({ op: "load_pdb_id", pdb_id: "1CRN" });
        };
        card.appendChild(btn);

        if (!this.host.style.position || this.host.style.position === "static") {
            this.host.style.position = "relative";
        }
        this.host.appendChild(card);
        this.welcomeCard = card;
    }

    private hideWelcomeCard(): void {
        if (this.welcomeCard) {
            this.welcomeCard.remove();
            this.welcomeCard = null;
        }
    }

    private selectWorkspace(workspaceId: string): void {
        const prevWorkspace = this.currentWorkspace;
        const available = new Set(this.getWorkspaceOptions().map((item) => item.id));
        this.currentWorkspace = available.has(workspaceId) ? workspaceId : "core";

        // Unmount widget panel from the previous workspace if navigating away
        if (prevWorkspace !== this.currentWorkspace && prevWorkspace !== "core") {
            const prevPanelId = this.currentWorkspacePanelByWorkspace.get(prevWorkspace);
            if (prevPanelId) {
                const prevPanel = this.getWorkspacePanels(prevWorkspace).find((item) => item.id === prevPanelId);
                if (prevPanel?.widget_class) {
                    this.notify?.({ event: "panel_unmount", addon: prevPanel.addon, panel: prevPanelId });
                    this.cleanupActivePanelWidget();
                }
            }
        }

        if (this.currentWorkspace !== prevWorkspace) {
            if (this.currentWorkspace !== "core") {
                const title = this.getWorkspaceOptions().find((item) => item.id === this.currentWorkspace)?.title ?? this.currentWorkspace;
                this.showToast(`Switching to workspace: ${title}`);
            } else if (prevWorkspace !== "core") {
                this.showToast("Returning to default workspace");
            }
        }

        this.refreshPanelWorkspaceChrome();
        if (this.currentWorkspace !== "core") {
            // If the active panel of the new workspace has a widget_class, request mount
            const selectedPanelId = this.ensureWorkspacePanelSelection(this.currentWorkspace);
            if (selectedPanelId) {
                const selectedPanel = this.getWorkspacePanels(this.currentWorkspace).find((item) => item.id === selectedPanelId);
                const newKey = `${selectedPanel?.addon}:${selectedPanelId}`;
                if (selectedPanel?.widget_class && this.activePanelWidgetKey !== newKey) {
                    this.notify?.({ event: "panel_navigate", addon: selectedPanel.addon, panel: selectedPanelId });
                }
            }
            this.setPanelMode("addons", true);
            this.emitPanelModeState();
            return;
        }
        this.setPanelMode(this.lastCorePanelMode, true);
        this.refreshNavigatePanel();
        this.refreshAddonsPanel();
        this.emitPanelModeState();
    }

    private emitPanelModeState(): void {
        const navigateExpanded = this.groupPanel.isVisible() && this.groupPanel.isExpanded();
        const addonsExpanded = this.addonsPanel.isVisible() && this.addonsPanel.isExpanded();
        const expanded = navigateExpanded || addonsExpanded;
        const panel = navigateExpanded
            ? "navigate"
            : addonsExpanded
                ? "addons"
                : null;
        const workspacePanel =
            this.currentWorkspace === "core"
                ? panel
                : this.ensureWorkspacePanelSelection(this.currentWorkspace);
        this.notify?.({
            event: "panel_mode_state",
            panel,
            expanded,
            workspace: this.currentWorkspace,
            workspace_panel: workspacePanel ?? null,
        });
    }

    // Facades for external access (e.g. from Index or Popout)
    
    async resetView() { await this.scene.resetView(); }
    async toggleFullscreen(enable?: boolean) { 
        await this.scene.toggleFullscreen(enable ?? !document.fullscreenElement); 
    }
    async toggleBackground(mode?: "light" | "dark") { await this.scene.toggleBackground(mode); } // Pass mode directly (undefined triggers toggle)
    // Actually, direct calls from UI buttons might not pass msg. Scene handler handles boolean or msg.
    async toggleSpin(enable?: boolean) { await this.scene.toggleSpin(enable ?? !this.scene.isSpinActive); }
    async toggleSwing(enable?: boolean) { await this.scene.toggleSwing(enable ?? !this.scene.isSwingActive); }
    setCameraMotionFollower(enabled: boolean) { this.scene.setMotionFollower(enabled); }
    
    stepTrajectory(by: number) { return this.trajectory.stepTrajectory(by); }
    playTrajectory(opts: any) { return this.trajectory.playTrajectory(opts); }
    stopTrajectoryPlayback() { return this.trajectory.stopTrajectoryPlayback(); }
    setTrajectoryFollower(enabled: boolean) { this.trajectory.setFollower(enabled); }
    setTrajectoryFrame(index: number) { return this.trajectory.setTrajectoryFrame(index); }
    
    onTrajectoryState(cb: (state: TrajectoryState) => void, opts?: { immediate?: boolean }) { 
        return this.trajectory.onTrajectoryState(cb, opts); 
    }
    
    getCameraSnapshot(): Camera.Snapshot | undefined {
        return this.plugin.canvas3d?.camera.getSnapshot?.();
    }

    readMovieExportOverlays(): string[] {
        return Array.from(this.host.querySelectorAll<HTMLElement>(
            "[data-molsysviewer-legend], [data-molsysviewer-plot-navigation]",
        )).filter(element => {
            const bounds = element.getBoundingClientRect();
            return bounds.width > 0 && bounds.height > 0;
        }).map(element => element.getAttribute("data-molsysviewer-plot-navigation") ?? "colour-legend");
    }

    setOverlayBottomInset(pixels: number): void {
        this.trajectoryPlotOverlay.setBottomInset(pixels);
        this.resultPlotOverlay.setBottomInset(pixels);
        this.legendOverlay.setBottomInset(pixels);
    }

    snapshotMovieOverlays(width: number, height: number, required: OverlayId[]): MovieOverlaySnapshot {
        this.assertLiveCaptureCanvas();
        if (required.length > 32) throw new MovieOverlayError("MovieOverlayLimit", "Movie composition exceeds 32 overlays.");
        const rect = this.host.getBoundingClientRect();
        const legend = this.legendOverlay.movieSnapshot();
        const layers = [...(legend ? [legend] : []), ...this.trajectoryPlotOverlay.movieSnapshots()];
        const ids = (rows: OverlayId[]) => rows.map(row => JSON.stringify([row.kind, row.tag])).sort();
        if (JSON.stringify(ids(layers)) !== JSON.stringify(ids(required))) throw new MovieOverlayError("MovieOverlayUnavailable", "Movie overlays differ from the declared visible plots and legend.");
        return overlaySnapshot({ width: rect.width, height: rect.height }, layers, width, height);
    }

    private imageExportPending = false;
    private readonly imageExportLifetime = new AbortController();
    private pendingImageDownload: string | null = null;
    private imageDownloadTimer?: ReturnType<typeof setTimeout>;

    async getImageDataUri(options?: {
        width?: number;
        height?: number;
        scale?: number;
        transparent?: boolean;
        preset?: string;
        cameraSnapshot?: Camera.Snapshot;
        sampleLevel?: number;
        signal?: AbortSignal;
        movieOverlays?: MovieOverlaySnapshot;
        nativeViewport?: boolean;
    }): Promise<string | { success: false; error_type: string; message: string; requested_width: number; requested_height: number; max_renderbuffer_size?: number; max_viewport_width?: number; max_viewport_height?: number } | undefined> {
        const helper = this.plugin.helpers.viewportScreenshot;
        if (!helper) return void 0;

        const width = Number(options?.width);
        const height = Number(options?.height);
        const scale = Number(options?.scale);
        const validScale = Number.isFinite(scale) && scale > 0 ? scale : 1;
        const useCustomResolution = Number.isFinite(width) && width > 0 && Number.isFinite(height) && height > 0;
        const viewportWidth = this.plugin.canvas3d?.webgl.gl.drawingBufferWidth ?? 0;
        const viewportHeight = this.plugin.canvas3d?.webgl.gl.drawingBufferHeight ?? 0;
        const targetWidth = useCustomResolution ? width : viewportWidth;
        const targetHeight = useCustomResolution ? height : viewportHeight;
        const scaledWidth = Math.max(1, Math.round(targetWidth * validScale));
        const scaledHeight = Math.max(1, Math.round(targetHeight * validScale));
        if (this.isPanelOnly || this.disposed) return {
            success: false, error_type: "NoLiveCanvas", message: "PNG export needs its originating molecular canvas.",
            requested_width: scaledWidth, requested_height: scaledHeight,
        };
        if (this.imageExportPending) return {
            success: false, error_type: "IMAGE_EXPORT_BUSY", message: "A canvas image export is already running.",
            requested_width: scaledWidth, requested_height: scaledHeight,
        };
        const gl = this.plugin.canvas3d?.webgl?.gl as WebGLRenderingContext | WebGL2RenderingContext | undefined;
        if (gl) {
            const maxRenderbufferSize = Number(gl.getParameter(gl.MAX_RENDERBUFFER_SIZE));
            const viewportDims = gl.getParameter(gl.MAX_VIEWPORT_DIMS) as ArrayLike<number> | undefined;
            const maxViewportWidth = viewportDims ? Number(viewportDims[0]) : Number.NaN;
            const maxViewportHeight = viewportDims ? Number(viewportDims[1]) : Number.NaN;
            const exceedsRenderbuffer = Number.isFinite(maxRenderbufferSize)
                && (scaledWidth > maxRenderbufferSize || scaledHeight > maxRenderbufferSize);
            const exceedsViewport = Number.isFinite(maxViewportWidth) && Number.isFinite(maxViewportHeight)
                && (scaledWidth > maxViewportWidth || scaledHeight > maxViewportHeight);
            if (exceedsRenderbuffer || exceedsViewport) {
                const limits = [
                    Number.isFinite(maxRenderbufferSize) ? "MAX_RENDERBUFFER_SIZE=" + maxRenderbufferSize : undefined,
                    Number.isFinite(maxViewportWidth) && Number.isFinite(maxViewportHeight) ? "MAX_VIEWPORT_DIMS=" + maxViewportWidth + "x" + maxViewportHeight : undefined,
                ].filter(Boolean).join(", ");
                return {
                    success: false,
                    error_type: "GPU_LIMIT_EXCEEDED",
                    message: "Requested image export size " + scaledWidth + "x" + scaledHeight + "px exceeds WebGL GPU limits" + (limits ? " (" + limits + ")" : "") + ". Reduce width, height, or scale.",
                    requested_width: scaledWidth,
                    requested_height: scaledHeight,
                    max_renderbuffer_size: Number.isFinite(maxRenderbufferSize) ? maxRenderbufferSize : undefined,
                    max_viewport_width: Number.isFinite(maxViewportWidth) ? maxViewportWidth : undefined,
                    max_viewport_height: Number.isFinite(maxViewportHeight) ? maxViewportHeight : undefined,
                };
            }
        }
        const currentSnapshot = options?.cameraSnapshot ? this.getCameraSnapshot() : void 0;
        const preset = typeof options?.preset === "string" ? options.preset : "current";
        const targetBackgroundMode =
            !options?.transparent && preset === "publication-light"
                ? "light"
                : !options?.transparent && preset === "publication-dark"
                    ? "dark"
                    : void 0;
        const shouldRestoreBackground = targetBackgroundMode
            ? (targetBackgroundMode === "dark" && !this.scene.isDarkMode)
                || (targetBackgroundMode === "light" && this.scene.isDarkMode)
            : false;

        const previousMultiSample = options?.sampleLevel === undefined ? undefined : { ...helper.imagePass.props.multiSample };
        this.imageExportPending = true;
        try {
            if (previousMultiSample) helper.imagePass.setProps({ multiSample: {
                ...previousMultiSample, mode: options!.sampleLevel === 0 ? "off" : "on", sampleLevel: options!.sampleLevel!,
            } });
            if (targetBackgroundMode && shouldRestoreBackground) {
                await this.scene.toggleBackground(targetBackgroundMode);
            }
            if (options?.cameraSnapshot) {
                await this.setCameraSnapshot(options.cameraSnapshot, 0);
            }
            helper.behaviors.values.next({
                ...helper.values,
                transparent: !!options?.transparent,
                format: { name: "png", params: {} },
                resolution: { name: "custom", params: { width: scaledWidth, height: scaledHeight } },
            });
            const imagePass = helper.imagePass;
            await waitForImageAssets(imagePass, [this.imageExportLifetime.signal, ...(options?.signal ? [options.signal] : [])]);
            if (options?.signal) {
                const signal = options.signal;
                if (signal.aborted) throw new DOMException("Movie frame cancelled.", "AbortError");
                // Use Mol*'s public image pass in an independently owned task.
                // Cancelling an image must never abort an unrelated plugin task.
                const task = Task.create(options.nativeViewport ? "Render PNG image" : "Render Movie frame", async ctx => {
                    this.plugin.animationLoop.stop({ noDraw: true });
                    try {
                        await ctx.update("Rendering Movie frame");
                        const pass = imagePass;
                        await pass.updateBackground();
                        const size = options.nativeViewport ? helper.getSizeAndViewport()
                            : { width: scaledWidth, height: scaledHeight, viewport: undefined };
                        const data = await pass.getImageData(ctx, size.width, size.height, size.viewport);
                        const canvas = document.createElement("canvas");
                        canvas.width = data.width;
                        canvas.height = data.height;
                        const context = canvas.getContext("2d");
                        if (!context) throw new Error("Movie PNG canvas is unavailable.");
                        context.putImageData(data, 0, 0);
                        if (options.movieOverlays) {
                            await ctx.update("Composing Movie overlays");
                            await drawMovieOverlays(context, options.movieOverlays, signal);
                        }
                        await ctx.update("Encoding Movie PNG");
                        return canvas.toDataURL("image/png");
                    } finally {
                        if (!this.disposed) this.plugin.animationLoop.start({ immediate: true });
                    }
                });
                const abort = () => this.plugin.managers.task.requestAbort(task.id, "Movie frame cancelled");
                signal.addEventListener("abort", abort, { once: true });
                try { return await this.plugin.managers.task.run(task, { createNewContext: true }); }
                finally { signal.removeEventListener("abort", abort); }
            }
            return await helper.getImageDataUri();
        } finally {
            try {
                if (!this.disposed) {
                    if (previousMultiSample) helper.imagePass.setProps({ multiSample: previousMultiSample });
                    if (options?.cameraSnapshot && currentSnapshot) await this.setCameraSnapshot(currentSnapshot, 0);
                    if (targetBackgroundMode && shouldRestoreBackground) await this.scene.toggleBackground(this.scene.isDarkMode ? "light" : "dark");
                }
            } finally { this.imageExportPending = false; }
        }
    }

    async downloadViewportImage() {
        if (this.disposed || this.pendingImageDownload) return;
        this.groupPanel.setImageResult(true, "Rendering PNG…");
        try {
            const preset = this.addonsScene?.figurePreset || "publication-light";
            const scale = this.addonsScene?.figureScale || 2.0;
            const variants = this.addonsScene?.figureVariants || ["dark", "transparent"];
            const transparent = this.addonsScene?.figureBackground !== undefined
                ? this.addonsScene.figureBackground === "transparent" : variants.includes("transparent");

            if (this.isPanelOnly) {
                if (!this.initOptions?.supportsStudioImages || !this.notify) throw new Error("Use a canvas to export PNG images.");
                const request = this.pendingImageDownload = createSecureRuntimeId("png-download");
                this.imageDownloadTimer = setTimeout(() => this.cancelImageDownload("PNG export timed out. Please try again."), 180_000);
                this.notify({ event: "interaction_context_action", action: "download_image", request_id: request,
                    scale, transparent, preset });
                return;
            }

            const dataUri = await this.getImageDataUri({
                scale,
                transparent,
                preset,
            });

            if (typeof dataUri === "string") {
                this.downloadImageUri(dataUri);
            } else if (typeof dataUri === "object" && dataUri.success === false) {
                throw new Error(dataUri.message);
            } else {
                throw new Error("PNG rendering returned no image. Please try again.");
            }
            this.groupPanel.setImageResult(false, "PNG download started.");
        } catch (error) {
            if (this.pendingImageDownload) this.cancelImageDownload();
            const message = error instanceof Error ? error.message : String(error);
            console.error("[MolSysViewer] PNG export failed", error);
            this.groupPanel.setImageResult(false, message);
        }
    }

    private downloadImageUri(uri: string) {
        if (this.disposed) return;
        if (!isPngDataUri(uri)) throw new Error("PNG rendering returned no valid image.");
        const doc = this.host.ownerDocument, link = doc.createElement("a");
        link.href = uri; link.download = "molsysviewer.png";
        doc.body.appendChild(link);
        try { link.click(); } finally { link.remove(); }
    }

    private cancelImageDownload(message = "PNG export cancelled.") {
        const request = this.pendingImageDownload;
        if (!request) return;
        this.pendingImageDownload = null;
        clearTimeout(this.imageDownloadTimer); this.imageDownloadTimer = undefined;
        if (!this.disposed) this.groupPanel.setImageResult(false, message);
        try { this.notify?.({ event: "interaction_context_action", action: "cancel_image_download", request_id: request }); }
        catch { /* A retiring popup may already have lost its transport. */ }
    }

    private receiveImageDownload(result: Pick<StudioImageResult, "request_id" | "ok" | "image_data_uri" | "error_message">) {
        if (this.disposed || result.request_id !== this.pendingImageDownload) return;
        this.pendingImageDownload = null;
        clearTimeout(this.imageDownloadTimer); this.imageDownloadTimer = undefined;
        try {
            if (!result.ok || !result.image_data_uri) throw new Error(result.error_message || "PNG export failed.");
            this.downloadImageUri(result.image_data_uri);
            this.groupPanel.setImageResult(false, "PNG download started.");
        } catch (error) { this.groupPanel.setImageResult(false, error instanceof Error ? error.message : "PNG export failed."); }
    }

    setCameraNavigationHandler(factory: () => CameraIntentApplication | undefined): () => void {
        this.cameraNavigationFactory = factory;
        return () => { if (this.cameraNavigationFactory === factory) this.cameraNavigationFactory = undefined; };
    }

    private async withCameraNavigation(operation: () => void | Promise<void>, hooks?: CameraIntentApplication): Promise<void> {
        const canvas = this.plugin.canvas3d;
        if (!canvas) { await operation(); return; }
        const request = canvas.requestCameraReset;
        // Preserve Mol* focus calculations and durations. The interception is
        // scoped to this operation and never remains installed on the canvas.
        const intercept: typeof request = options => {
            const application = hooks ?? this.cameraNavigationFactory?.();
            if (application) this.requestCameraIntent(options, application, request);
            else {
                this.cancelInitialFraming();
                request.call(canvas, options);
            }
        };
        canvas.requestCameraReset = intercept;
        let pending: void | Promise<void>;
        // The installed Camera.Reset/focusLoci/focusSphere request their reset
        // synchronously. Restore before yielding to another operation/input.
        try { pending = operation(); }
        finally { if (canvas.requestCameraReset === intercept) canvas.requestCameraReset = request; }
        await pending;
    }

    private applyCameraSnapshotIntent(snapshot: Camera.Snapshot | undefined, durationMs: number | undefined, hooks: CameraIntentApplication): void {
        if (!snapshot) return;
        this.requestCameraIntent({ snapshot, durationMs: Math.max(0, Number(durationMs ?? 0)) }, hooks);
    }

    private requestCameraIntent(options: Parameters<NonNullable<PluginContext["canvas3d"]>["requestCameraReset"]>[0], hooks: CameraIntentApplication,
        request = this.plugin.canvas3d?.requestCameraReset): void {
        if (hooks.signal.aborted) return;
        const canvas = this.plugin.canvas3d;
        if (!canvas || !request) throw new Error("No live canvas is available for the camera intent.");
        this.cancelInitialFraming();
        // A newer provider will replace the older request; retiring its observer
        // must not issue a second reset or cancel the new canvas owner.
        this.pendingCameraIntent?.release();
        const owner = { release: () => {} };
        const release = () => {
            hooks.signal.removeEventListener("abort", abort);
            if (this.pendingCameraIntent === owner) this.pendingCameraIntent = undefined;
        };
        const abort = () => {
            if (this.pendingCameraIntent !== owner) return;
            release();
            canvas.camera.transition.inTransition = false;
            // Native controls may consume queued input before the next scene
            // commit. Resolve that newer pose at commit, rather than restoring
            // the camera from before the gesture was applied.
            request.call(canvas, { snapshot: () => canvas.camera.getSnapshot(), durationMs: 0 });
            canvas.requestDraw();
        };
        owner.release = release;
        this.pendingCameraIntent = owner;
        hooks.registerCleanup(release);
        hooks.signal.addEventListener("abort", abort, { once: true });
        try {
            request.call(canvas, { ...options, snapshot: (scene, camera) => {
                if (hooks.signal.aborted || this.pendingCameraIntent !== owner) return canvas.camera.getSnapshot();
                // Mol* resolves focus/defaults after the full scene is committed.
                // Its next stateChanged is this provider's exact resolved reset.
                hooks.beforeResolve();
                // An empty partial preserves Camera.Reset's scene-derived
                // focus while satisfying Mol*'s SnapshotProvider type.
                return (typeof options?.snapshot === "function" ? options.snapshot(scene, camera) : options?.snapshot) ?? {};
            } });
            canvas.requestDraw();
        } catch (error) { release(); throw error; }
    }

    async setCameraSnapshot(snapshot?: Camera.Snapshot, durationMs?: number) {
        if (!snapshot) return;
        this.cancelInitialFraming();
        this.state.markIntentionalViewpoint();
        try {
            await PluginCommands.Camera.SetSnapshot(this.plugin, {
                snapshot,
                durationMs: Math.max(0, Number(durationMs ?? 0)),
            });
        } catch (err) {
            console.warn("[MolSysViewer] setCameraSnapshot failed", err);
        }
    }

    private prepareFrameDependentQueries(frame: number) {
        if (this.isPanelOnly) return;
        this.interactions.onFrame(frame);
        // Begin I/O as soon as the model applies, overlapping derived refresh.
        // Repeated metadata notifications must not restart the same query.
        if (this.dynamicRegionObservedFrame !== frame) {
            this.dynamicRegionObservedFrame = frame;
            this.requestDynamicRegionEvaluationForFrame(frame);
        }
    }

    private requestDynamicRegionEvaluationForFrame(frame: number) {
        if (this.disposed || this.isPanelOnly || !this.state.hasFrameDependentDynamicRegions()) return;
        const normalizedFrame = Math.max(0, Math.trunc(Number(frame) || 0));
        for (const [id, requestedFrame] of this.dynamicRegionRequests) {
            if (requestedFrame !== normalizedFrame) continue;
            this.dynamicRegionEvaluationInFlight = normalizedFrame;
            this.dynamicRegionRequestId = id;
            this.dynamicRegionEvaluationPendingFrame = null;
            return;
        }
        this.dynamicRegionEvaluationInFlight = null;
        this.dynamicRegionRequestId = null;
        if (this.dynamicRegionRequests.size >= 2) {
            this.dynamicRegionEvaluationPendingFrame = normalizedFrame;
            return;
        }
        this.dynamicRegionEvaluationPendingFrame = null;
        this.dynamicRegionEvaluationInFlight = normalizedFrame;
        this.dynamicRegionRequestId = ++this.dynamicRegionRequestSequence;
        this.dynamicRegionRequests.set(this.dynamicRegionRequestId, normalizedFrame);
        this.notify?.({
            event: "request_dynamic_region_evaluation",
            frame: normalizedFrame,
            request_id: this.dynamicRegionRequestId,
        });
    }

    private resetDynamicRegionEvaluation() {
        this.dynamicRegionRequests.clear();
        this.dynamicRegionEvaluationInFlight = null;
        this.dynamicRegionEvaluationPendingFrame = null;
        this.dynamicRegionEvaluationAppliedFrame = null;
        this.dynamicRegionObservedFrame = null;
        this.dynamicRegionRequestId = null;
        // Keep the sequence monotonic across scene replacement: an old response
        // must not acquire the identity of the new scene's first query.
    }

    private handleDynamicRegionEvaluationResponse(frame: unknown, requestId?: number, applied = false, retryCurrent = true) {
        const completed = Math.trunc(Number(frame));
        if (requestId === undefined || !Number.isFinite(completed)
            || this.dynamicRegionRequests.get(requestId) !== completed) return;
        this.dynamicRegionRequests.delete(requestId);
        if (requestId === this.dynamicRegionRequestId) {
            this.dynamicRegionEvaluationInFlight = null;
            this.dynamicRegionRequestId = null;
        }
        if (applied) this.dynamicRegionEvaluationAppliedFrame = completed;
        this.dynamicRegionEvaluationPendingFrame = null;
        const current = this.trajectory.getTrajectoryState().currentFrame;
        if (this.dynamicRegionEvaluationAppliedFrame !== current && (retryCurrent || current !== completed)) {
            this.requestDynamicRegionEvaluationForFrame(current);
        }
        this.plugin.canvas3d?.requestDraw();
    }

    prepareMovingVisualCapture(): void {
        this.comparison.requestDraw();
        this.assertLiveCaptureCanvas();
        const frame = this.trajectory.getTrajectoryState().currentFrame;
        // A read must not invalidate membership already applied to this frame.
        // Molecular/region edits reset these stamps; missing or pending science
        // still follows the ordinary query path and remains a draw prerequisite.
        if (this.dynamicRegionEvaluationAppliedFrame !== frame
            || this.dynamicRegionEvaluationInFlight !== null || this.dynamicRegionEvaluationPendingFrame !== null) {
            this.requestDynamicRegionEvaluationForFrame(frame);
        }
    }

    retainMovingCapturePresentation(capture: Promise<unknown>): () => void {
        if (this.disposed) return () => {};
        return (this.capturePresentation ??= new CapturePresentationFence()).retain(capture);
    }

    private assertLiveCaptureCanvas(): void {
        const element = this.plugin.canvas3dContext?.canvas;
        if (this.disposed || !element?.isConnected || !Array.from(element.getClientRects()).some(rect => rect.width > 0 && rect.height > 0)
            || getComputedStyle(element).visibility === "hidden") {
            throw new DOMException("The requested canvas is not visible.", "NoLiveCanvas");
        }
    }

    /** Called synchronously by the completed-draw reader; never mutates the scene. */
    readMovingVisualState(): MovingVisualSnapshot | undefined {
        this.assertLiveCaptureCanvas();
        const frame = this.trajectory.getTrajectoryState().currentFrame;
        if (!this.areFrameProjectionsCurrent(frame)) return;
        const snapshot = this.getCameraSnapshot();
        if (!snapshot) return;
        const comparison_camera = this.getComparisonCamera();
        if (this.comparisonSettings?.sync_cameras === false && !comparison_camera) return;
        const box = this.boxDisplay.structureIndex;
        return { snapshot, structure_index: frame, playback: this.trajectory.getPlaybackSnapshot(),
            ...(comparison_camera ? { comparison_camera } : {}),
            ...(box === undefined ? {} : { box_structure_index: box }) };
    }

    private areFrameProjectionsCurrent(frame: number): boolean {
        // Native labels and centroid measurements are dependencies in this tree.
        // Callouts and other explicit projections expose their own applied state.
        if (this.systemSyncState !== "synchronized" || this.plugin.state.data.behaviors.isUpdating.value
            || !this.trajectory.isCaptureFrameReady(frame) || !this.boxDisplay.isFrameReady(frame)
            || !this.shapes.isFrameReady(frame) || !this.interactions.isFrameReady(frame)
            || !this.annotations.isGeometryCurrent() || !this.movie.isCaptureSafe) return false;
        if (this.state.hasFrameDependentDynamicRegions() && (this.dynamicRegionEvaluationInFlight !== null
            || this.dynamicRegionEvaluationPendingFrame !== null || this.dynamicRegionEvaluationAppliedFrame !== frame)) return false;
        return true;
    }

    private notifyTrajectoryState() {
        // Just a bridge if needed, but handlers can notify directly via callbacks or listeners
        // TrajectoryHandler handles its own listeners
    }

    private syncStripOverlaysForMessage(msg: ViewerMessage) {
        switch ((msg as any).op) {
            case "add_label":
                this.groupPanel.addLabelOverlay(msg as any);
                break;
            case "clear_scene":
                if ((msg as any).options?.labels) this.groupPanel.clearAnnotationOverlays();
                break;
            case "delete_layer":
                if ((msg as any).kind === "annotation") {
                    this.groupPanel.clearAnnotationOverlaysByTag((msg as any).tag);
                }
                break;
            case "set_layer_tag":
                if ((msg as any).kind === "annotation" && typeof (msg as any).tag === "string" && typeof (msg as any).new_tag === "string") {
                    this.groupPanel.retagAnnotationOverlays((msg as any).tag, (msg as any).new_tag);
                }
                break;
            case "clear_all":
                this.groupPanel.clearAnnotationOverlays();
                break;
        }
    }
}
