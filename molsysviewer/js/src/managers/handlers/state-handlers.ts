import { sourceAtomIndex } from "../../plugin/atom-indices";
import { scaleFields, type ScalarScale } from "../../messages/scalar-scale";
import { Clip } from "molstar/lib/mol-util/clip";
import { ParamDefinition as PD } from "molstar/lib/mol-util/param-definition";
import type { ComparisonStyle } from "../trajectory-comparison";
import { PluginContext } from "molstar/lib/mol-plugin/context";
import { PluginCommands } from "molstar/lib/mol-plugin/commands";
import { StateObjectRef, StateObjectSelector, StateSelection, StateTransform } from "molstar/lib/mol-state";
import { StateTransforms } from "molstar/lib/mol-plugin-state/transforms";
import { PluginStateObject } from "molstar/lib/mol-plugin-state/objects";
import { Structure, StructureElement, Unit } from "molstar/lib/mol-model/structure";
import { Shape, ShapeGroup } from "molstar/lib/mol-model/shape";
import { StructureSelection } from "molstar/lib/mol-model/structure/query";
import { Loci, isEmptyLoci } from "molstar/lib/mol-model/loci";
import { OrderedSet } from "molstar/lib/mol-data/int/ordered-set";
import { SortedArray } from "molstar/lib/mol-data/int/sorted-array";
import { setSubtreeVisibility } from "molstar/lib/mol-plugin/behavior/static/state";
import { createStructureRepresentationParams } from "molstar/lib/mol-plugin-state/helpers/structure-representation-params";
import { Transparency } from "molstar/lib/mol-theme/transparency";
import {
    clearStructureTransparency,
    setStructureTransparency,
} from "molstar/lib/mol-plugin-state/helpers/structure-transparency";
import { StructureComponentRef } from "molstar/lib/mol-plugin-state/manager/structure/hierarchy-state";

import {
    ClearAtomColorsMessage,
    CreateLayerMessage,
    CreateRegionMessage,
    DeleteLayerMessage,
    DeleteRegionMessage,
    RenameRegionMessage,
    HideWholeMessage,
    HideLayerMessage,
    HideRegionMessage,
    SetRegionEnabledMessage,
    SetAtomColorsMessage,
    SetWholeRepresentationMessage,
    SetFocusFadeMessage,
    SetLayerTagMessage,
    SetRegionRepresentationMessage,
    SetRegionOrderMessage,
    SetRegionsVisibilityMessage,
    SetRegionSummariesMessage,
    SetWholeSummaryMessage,
    SetDynamicRegionAtomsMessage,
    BatchRegionOperationsMessage,
    ShowWholeMessage,
    ShowLayerMessage,
    ShowRegionMessage,
    ZoomMessage,
} from "../../messages/viewer-messages";
import { LoadedStructure } from "../../plugin/structure";
import type { CameraIntentApplication } from "../camera-sync";
import { MsvPerAtomColorThemeName, perAtomColors } from "../../themes/per-atom-color";

const DEFAULT_GLOBAL_REPRESENTATION = "cartoon";
const TRANSPARENCY_MANAGER_TAG = "transparency-controls";
type RegionRepresentationState = "none" | "inherit" | "own";

interface RegionEntry {
    component?: StateObjectRef;
    representations: StateTransform.Ref[];
    atomIndices: number[];
    selection?: string;
    hidden?: boolean;
    enabled: boolean;
    representationState: RegionRepresentationState;
    representation?: string;
    preset?: string;
    userPreset?: any;
    params: Record<string, unknown>;
    order: number;
}

export interface RegionSummary {
    tag: string;
    owner?: string;
    atom_indices: number[];
    atom_count: number;
    selection?: string;
    hidden: boolean;
    enabled: boolean;
    /** Tag of the layer this region belongs to, or null (Phase 9). */
    layer?: string | null;
    representation?: string;
    preset?: string;
    representation_params: Record<string, unknown>;
    overlap_tags: string[];
    available_attributes: string[];
    scalar_scale?: ScalarScale;
    mode?: "static" | "dynamic";
    frame_dependent?: boolean;
}

export interface WholeSummary {
    representation?: string | null;
    preset?: string | null;
    params: Record<string, unknown>;
    representation_python?: string;
    has_atom_colors?: boolean;
    visible: boolean;
    color_scheme?: string | null;
    scene_style_name?: string | null;
    available_attributes: string[];
    scalar_scale?: ScalarScale;
    color_schemes: string[];
    inheriting_region_count: number;
    none_state_region_count: number;
    covering_layer_count: number;
    composition?: Record<string, number>;
    contains?: Record<string, boolean>;
    session_size_warning?: string;
    load_demos?: string[];
    focus_presets?: string[];
    focus_overlays?: string[];
}

export interface StateCallbacks {
    getStructure: () => Structure | undefined;
    getLoadedStructure: () => LoadedStructure | undefined;
    getCurrentStructureRef: () => StateObjectRef | undefined;
    getComponents: () => StructureComponentRef[];
    notify: (msg: any) => void;
    applyCameraNavigation?: (operation: () => void | Promise<void>, hooks?: CameraIntentApplication) => Promise<void>;
    onViewpointIntent?: () => void;
    setManagedLayerVisibility?: (tag: string, kind: string, visible: boolean) => Promise<boolean>;
}

export class StateHandlers {
    private readonly regionIndex = new Map<string, RegionEntry>();
    private backendRegionSummaries: RegionSummary[] | null = null;
    private wholeSummary: WholeSummary | null = null;
    /** Last applied global representation, used to detect color-only changes. */
    private lastWholeRepresentation: SetWholeRepresentationMessage | null = null;
    /**
     * True once a deliberate viewpoint exists: the user orbited/zoomed/panned,
     * a camera snapshot was applied, or the view was focused on a selection.
     * Only then is there something worth preserving across a rebuild.
     */
    private intentionalViewpoint = false;
    private cameraInputTracked = false;
    private readonly layerMeta = new Map<string, { kind?: string; meta?: Record<string, unknown> }>();
    private readonly tagIndex = new Map<string, Set<StateTransform.Ref>>();
    private readonly globalReprs = new Set<StateTransform.Ref>();
    private readonly pendingGlobalOps: Array<{ hide: boolean; target: "whole" | "all" }> = [];
    private readonly pendingLayerVisibility = new Map<string, boolean>();
    private readonly pendingRegions: CreateRegionMessage[] = [];
    private regionStyleOptions = { representations: [] as string[], presets: [] as string[] };
    private focusFadeIndices?: number[];
    private focusFadeValue = 0;
    private showOnlyRegionTag?: string;
    private transparencyInitialized = false;
    private previousFadedKey = "";
    private previousFocusFadeValue = 0;
    private previousShowOnlyWholeMask = false;
    private previousRegionOwnershipKey = "";
    private previousWholeHiddenIndices = new Set<number>();
    // Versioned visibility state for the delta protocol: the last applied visible
    // atom indices and the version they were stamped with. A delta only applies
    // when its base_version matches; otherwise we ask the kernel for a full resync.
    private requestedGlobalHidden: boolean | null = null;
    private pendingZoom?: { message: ZoomMessage; hooks?: CameraIntentApplication };

    constructor(private plugin: PluginContext, private callbacks: StateCallbacks) {}

    private taggedKey(kind: string | undefined, tag: string): string {
        return `${kind || "layer"}\u0000${tag}`;
    }

    private parseMolstarThemeSpec(
        value: unknown,
    ): { name: string; params: Record<string, unknown> } | undefined {
        if (typeof value === "string" && value.trim() !== "") {
            return { name: value, params: {} };
        }
        if (value && typeof value === "object") {
            const candidate = value as Record<string, unknown>;
            if (typeof candidate.name === "string" && candidate.name.trim() !== "") {
                const params =
                    candidate.params && typeof candidate.params === "object"
                        ? { ...(candidate.params as Record<string, unknown>) }
                        : {};
                return { name: candidate.name, params };
            }
        }
        return undefined;
    }

    private getStructuralColorThemeFromParams(
        reprType: string | undefined,
        params: Record<string, unknown> | undefined,
    ): { color?: string; colorParams?: Record<string, unknown>; theme?: Record<string, unknown> } {
        const scheme = typeof params?.color_scheme === "string" ? params.color_scheme : undefined;
        if (scheme) {
            const mapped = ({
                element_cpk: "element-symbol",
                secondary_structure_default: "secondary-structure",
                chain_default: "chain-id",
                group_name: "residue-name",
                // tolerated spelling; Python resolves to group_name, this keeps
                // older stored configs working
                residue_name: "residue-name",
                molecule_type: "molecule-type",
                entity_default: "entity-id",
                illustrative_default: "illustrative",
                physicochemical: "msv-physicochemical",
            } as Record<string, string>)[scheme];
            if (mapped) {
                return {
                    color: mapped,
                    colorParams: {},
                    theme: { globalName: mapped },
                };
            }
        }
        const advanced = this.parseMolstarThemeSpec(params?.molstar_color_theme);
        if (advanced) {
            return {
                color: advanced.name,
                colorParams: advanced.params,
                theme: { globalName: advanced.name, globalColorParams: advanced.params },
            };
        }
        return {};
    }

    private getStructuralSizeThemeFromParams(
        reprType: string | undefined,
        params: Record<string, unknown> | undefined,
    ): { size?: string; sizeParams?: Record<string, unknown> } {
        const scheme = typeof params?.size_scheme === "string" ? params.size_scheme : undefined;
        if (scheme) {
            const mapped = ({
                uniform: "uniform",
                physical: "physical",
                uncertainty: "uncertainty",
            } as Record<string, string>)[scheme];
            if (mapped) {
                return {
                    size: mapped,
                    sizeParams: {},
                };
            }
        }
        const advanced = this.parseMolstarThemeSpec(params?.molstar_size_theme);
        if (advanced) {
            return {
                size: advanced.name,
                sizeParams: advanced.params,
            };
        }
        return {};
    }

    private omitStructuralColorKeys(params: Record<string, unknown> | undefined): Record<string, unknown> {
        if (!params) return {};
        const next = { ...params };
        delete next.color_scheme;
        delete next.size_scheme;
        delete next.molstar_color_theme;
        delete next.molstar_size_theme;
        return next;
    }

    registerTaggedRef(ref?: StateObjectRef, tag?: string, kind: string = "shape") {
        const resolvedRef = StateObjectRef.resolveRef(ref);
        if (!resolvedRef) return;
        if (!tag) return;
        const key = this.taggedKey(kind, tag);
        if (!this.tagIndex.has(key)) this.tagIndex.set(key, new Set());
        this.tagIndex.get(key)!.add(resolvedRef);

        if (!this.layerMeta.has(key)) {
            this.layerMeta.set(key, { kind, meta: {} });
            this.callbacks.notify({ event: "layer_ack", tag, kind, meta: {} });
        }

        if (this.pendingLayerVisibility.has(key)) {
            const hide = this.pendingLayerVisibility.get(key)!;
            this.pendingLayerVisibility.delete(key);
            setSubtreeVisibility(this.plugin.state.data, resolvedRef, hide);
        }
    }

    unregisterTaggedRef(ref: string, tag: string, kind: string): void {
        const key = this.taggedKey(kind, tag);
        this.tagIndex.get(key)?.delete(ref);
    }

    registerShapeRef(ref?: StateObjectRef, tag?: string) {
        this.registerTaggedRef(ref, tag, "shape");
    }

    /** Live scene content, including hidden and untagged absolute geometry.
     * Inspect representation cells, never atom coordinates or trajectory frames.
     * Registry metadata alone can outlive a deleted representation.
     */
    hasSceneContent(): boolean {
        for (const cell of this.plugin.state.data.cells.values()) {
            if (PluginStateObject.isRepresentation3D(cell.obj)
                && cell.obj.data.repr.renderObjects.length > 0) return true;
        }
        return false;
    }

    /** Resolve the current owner without relying on stale/absent shape tags.
     * Scans registered scene refs on demand; never reads molecular trajectories.
     */
    findShapeOwner(sourceData: unknown): { kind: string; tag: string } | null {
        if (sourceData === undefined || sourceData === null) return null;
        for (const [key, refs] of this.tagIndex) {
            for (const ref of refs) {
                const cells = this.plugin.state.data.select(StateSelection.Generators.byRef(ref).subtree());
                if (cells.some(cell => cell.obj?.data?.sourceData === sourceData)) {
                    const separator = key.indexOf("\u0000");
                    return { kind: key.slice(0, separator), tag: key.slice(separator + 1) };
                }
            }
        }
        return null;
    }

    /** Resolve portable pick groups against this endpoint's own representations. */
    resolveObjectLoci(kind: string, tag: string, groups?: { ids: number[]; instance: number }[], entityRef?: any): Loci | null {
        const refs = this.tagIndex.get(this.taggedKey(kind, tag));
        if (!refs) return null;
        for (const ref of refs) {
            for (const cell of this.plugin.state.data.select(StateSelection.Generators.byRef(ref).subtree())) {
                const repr = cell.obj?.data?.repr;
                for (const loci of repr?.getAllLoci?.() ?? []) {
                    const shape = Shape.isLoci(loci) || ShapeGroup.isLoci(loci) ? loci.shape : null;
                    if (!shape) continue;
                    // Interaction identities are scoped to one analysis/query
                    // version and frame; never highlight a different occurrence
                    // that happens to reuse the same graphical group number.
                    const data = shape.sourceData as any;
                    const interaction = data?.interaction;
                    if (entityRef?.kind === "interaction" && (!interaction
                        || ["analysis_name", "analysis_revision", "query_revision", "frame"]
                            .some(key => entityRef[key] !== interaction[key]))) continue;
                    if (!groups?.length) return Shape.Loci(shape);
                    const valid = groups.map(group => ({
                        instance: group.instance,
                        ids: SortedArray.ofSortedArray(group.ids.filter(id => id >= 0 && id < shape.groupCount
                            && (entityRef?.kind !== "interaction" || interaction.observations[id]?.occurrence_index === entityRef.occurrence_index))
                            .sort((a, b) => a - b)),
                    })).filter(group => group.ids.length && group.instance >= 0 && group.instance < shape.transforms.length);
                    if (valid.length) return ShapeGroup.Loci(shape, valid);
                }
            }
        }
        return null;
    }

    getRegionSummaries(): RegionSummary[] {
        if (this.backendRegionSummaries !== null) {
            return this.backendRegionSummaries.map(item => ({
                ...item,
                atom_indices: [...item.atom_indices],
                overlap_tags: [...item.overlap_tags],
                available_attributes: [...item.available_attributes],
                ...scaleFields(item.scalar_scale),
                representation_params: { ...item.representation_params },
            }));
        }
        return Array.from(this.regionIndex.entries())
            .map(([tag, entry]) => ({
                tag,
                atom_indices: [...entry.atomIndices],
                atom_count: entry.atomIndices.length,
                selection: entry.selection,
                hidden: !!entry.hidden,
                enabled: entry.enabled,
                representation_params: {},
                overlap_tags: [],
                available_attributes: [],
            }))
            .sort((a, b) => a.tag.localeCompare(b.tag));
    }

    private componentRefId(component: StructureComponentRef): string | undefined {
        return (
            (component as any)?.cell?.transform?.ref
            ?? (component as any)?.transform?.ref
            ?? (component as any)?.ref
        );
    }

    private getRegionComponentRefs(): Set<string> {
        const refs = new Set<string>();
        this.regionIndex.forEach(entry => {
            const ref = StateObjectRef.resolveRef(entry.component);
            if (ref) refs.add(ref);
        });
        return refs;
    }

    private splitComponentsByRegionOwnership(): {
        all: StructureComponentRef[];
        whole: StructureComponentRef[];
        regions: StructureComponentRef[];
    } {
        const all = this.callbacks.getComponents();
        const regionRefs = this.getRegionComponentRefs();
        const whole: StructureComponentRef[] = [];
        const regions: StructureComponentRef[] = [];
        for (const component of all) {
            const ref = this.componentRefId(component);
            if (ref && regionRefs.has(ref)) {
                regions.push(component);
            } else {
                whole.push(component);
            }
        }
        return { all, whole, regions };
    }

    private componentForRegionEntry(entry: RegionEntry, components: StructureComponentRef[]): StructureComponentRef[] {
        const entryRef = StateObjectRef.resolveRef(entry.component);
        if (!entryRef) return [];
        return components.filter(component => this.componentRefId(component) === entryRef);
    }

    private allAtomIndices(structure: Structure): number[] {
        const indices: number[] = [];
        for (const unit of structure.units) {
            if (!Unit.isAtomic(unit)) continue;
            const elementCount = OrderedSet.size(unit.elements);
            for (let ordinal = 0; ordinal < elementCount; ordinal++) {
                indices.push(OrderedSet.getAt(unit.elements, ordinal));
            }
        }
        return indices;
    }

    private unionAtomIndices(...sets: Array<number[] | undefined>): number[] {
        const union = new Set<number>();
        for (const values of sets) {
            for (const value of values ?? []) union.add(value);
        }
        return Array.from(union).sort((a, b) => a - b);
    }

    private atomIndexKey(indices: number[] | undefined): string {
        return Array.isArray(indices) && indices.length > 0 ? indices.join(",") : "";
    }

    private complementAtomIndices(structure: Structure, indices: number[] | undefined): number[] | undefined {
        if (!Array.isArray(indices)) return undefined;
        const keep = new Set(indices);
        return this.allAtomIndices(structure).filter(index => !keep.has(index));
    }

    private isFullyOpaque(params: Record<string, unknown> | undefined): boolean {
        const alpha = params?.alpha;
        return alpha === undefined || alpha === null || Number(alpha) === 1;
    }

    private ownedOpaqueAtomIndices(): number[] {
        const owned = new Set<number>();
        for (const entry of this.ownedOpaqueRegionEntries()) {
            for (const index of entry.atomIndices) owned.add(index);
        }
        return Array.from(owned).sort((a, b) => a - b);
    }

    private ownedOpaqueRegionEntries(): RegionEntry[] {
        return Array.from(this.regionIndex.values())
            .filter(entry =>
                entry.enabled && !entry.hidden
                && entry.representationState !== "none"
                && this.isFullyOpaque(entry.params)
            )
            .sort((left, right) => left.order - right.order);
    }

    private hiddenRegionAtomIndices(): number[] {
        const hidden = new Set<number>();
        for (const entry of this.regionIndex.values()) {
            if (!entry.enabled || !entry.hidden) continue;
            for (const index of entry.atomIndices) hidden.add(index);
        }
        return Array.from(hidden).sort((a, b) => a - b);
    }

    private regionOwnedByHigherOrderAtomIndices(entry: RegionEntry): number[] {
        const masked = new Set<number>();
        for (const owner of this.ownedOpaqueRegionEntries()) {
            if (owner === entry) continue;
            if (owner.order <= entry.order) continue;
            for (const index of owner.atomIndices) masked.add(index);
        }
        if (masked.size === 0) return [];
        const atomSet = new Set(entry.atomIndices);
        return Array.from(masked)
            .filter(index => atomSet.has(index))
            .sort((a, b) => a - b);
    }

    private regionOwnershipKey(): string {
        return Array.from(this.regionIndex.entries())
            .map(([tag, entry]) => `${tag}:${entry.order}:${this.regionOwnedByHigherOrderAtomIndices(entry).join(",")}`)
            .join("|");
    }

    private async applyTransparencyLayer(
        components: StructureComponentRef[],
        atomIndices: number[] | undefined,
        value: number,
    ) {
        const structure = this.callbacks.getStructure();
        if (!structure || components.length === 0 || !Array.isArray(atomIndices) || atomIndices.length === 0) return;
        const selection = this.buildSelectionFromAtomIndices(structure, atomIndices);
        if (!selection || StructureSelection.isEmpty(selection)) return;
        const loci = StructureSelection.toLociWithSourceUnits(selection);
        await setStructureTransparency(this.plugin, components, value, async () => loci);
    }

    private currentGlobalRepresentationRefs(): StateTransform.Ref[] {
        const refs: StateTransform.Ref[] = [];
        this.globalReprs.forEach(ref => {
            const resolved = StateObjectRef.resolveRef(ref);
            if (resolved && this.plugin.state.data.cells.has(resolved)) refs.push(resolved);
        });
        return refs;
    }

    getComparisonStyles(): ComparisonStyle[] {
        if (this.isWholeHidden()) return [];
        return this.currentGlobalRepresentationRefs().flatMap(ref => {
            const cell = this.plugin.state.data.cells.get(ref);
            if (!cell?.obj || !PluginStateObject.Molecule.Structure.Representation3D.is(cell.obj)) return [];
            const params = cell.transform.params as ComparisonStyle["params"];
            return [{ structure: cell.obj.data.sourceData, params }];
        });
    }

    private filteredTransparencyBundle(layers: Array<{ bundle: StructureElement.Bundle; value: number }>, structure: Structure) {
        const transparency = Transparency.ofBundle(layers, structure.root) as Transparency<StructureElement.Loci>;
        const merged = Transparency.merge(transparency) as Transparency<StructureElement.Loci>;
        const filtered = Transparency.filter(merged, structure) as Transparency<StructureElement.Loci>;
        return Transparency.toBundle(filtered);
    }

    private async applyTransparencyToRepresentationRefs(
        refs: StateTransform.Ref[],
        atomIndices: number[] | undefined,
        value: number,
    ) {
        const rootStructure = this.callbacks.getStructure();
        if (!rootStructure || refs.length === 0 || !Array.isArray(atomIndices) || atomIndices.length === 0) return;
        const selection = this.buildSelectionFromAtomIndices(rootStructure, atomIndices);
        if (!selection || StructureSelection.isEmpty(selection)) return;
        const loci = StructureSelection.toLociWithSourceUnits(selection);
        if (Loci.isEmpty(loci) || isEmptyLoci(loci)) return;
        const layer = {
            bundle: StructureElement.Bundle.fromLoci(loci),
            value,
        };
        const state = this.plugin.state.data;
        const update = state.build();
        for (const ref of refs) {
            const reprCell = state.cells.get(ref);
            const reprStructure = (reprCell?.obj?.data?.sourceData as Structure | undefined) ?? rootStructure;
            const transparencyCell = state.select(
                StateSelection.Generators
                    .ofTransformer(StateTransforms.Representation.TransparencyStructureRepresentation3DFromBundle, ref)
                    .withTag(TRANSPARENCY_MANAGER_TAG),
            )[0];
            if (transparencyCell) {
                const existingLayers = transparencyCell.params?.values.layers ?? [];
                const layers = [...existingLayers, layer];
                update.to(transparencyCell).update(this.filteredTransparencyBundle(layers, reprStructure));
            } else {
                update.to(ref).apply(
                    StateTransforms.Representation.TransparencyStructureRepresentation3DFromBundle,
                    this.filteredTransparencyBundle([layer], reprStructure),
                    { tags: TRANSPARENCY_MANAGER_TAG },
                );
            }
        }
        await update.commit({ doNotUpdateCurrent: true });
    }

    private async clearTransparencyFromRepresentationRefs(refs: StateTransform.Ref[]) {
        if (refs.length === 0) return;
        const state = this.plugin.state.data;
        const update = state.build();
        for (const ref of refs) {
            const transparencyCell = state.select(
                StateSelection.Generators
                    .ofTransformer(StateTransforms.Representation.TransparencyStructureRepresentation3DFromBundle, ref)
                    .withTag(TRANSPARENCY_MANAGER_TAG),
            )[0];
            if (transparencyCell) update.delete(transparencyCell.transform.ref);
        }
        await update.commit({ doNotUpdateCurrent: true });
    }

    private async applyWholeTransparencyLayer(
        wholeComponents: StructureComponentRef[],
        atomIndices: number[] | undefined,
        value: number,
    ) {
        const globalRefs = this.currentGlobalRepresentationRefs();
        if (globalRefs.length > 0) {
            await this.applyTransparencyToRepresentationRefs(globalRefs, atomIndices, value);
        } else {
            await this.applyTransparencyLayer(wholeComponents, atomIndices, value);
        }
    }

    private async applyComposedTransparency() {
        const structure = this.callbacks.getStructure();
        if (!structure) return;
        const { all, whole, regions } = this.splitComponentsByRegionOwnership();
        if (all.length === 0) return;

        const faded = this.focusFadeValue > 0
            ? this.complementAtomIndices(structure, this.focusFadeIndices)
            : undefined;
        const regionOwnershipKey = this.regionOwnershipKey();
        const isolated = this.showOnlyRegionTag ? this.regionIndex.get(this.showOnlyRegionTag) : undefined;
        const showOnlyWholeMaskActive = !!isolated;
        const showOnlyWholeMask = isolated
            ? (isolated.representationState === "none"
                ? this.complementAtomIndices(structure, isolated.atomIndices)
                : this.allAtomIndices(structure))
            : undefined;
        // Enabled hidden regions constrain whole in every representation state.
        // Other regions' visuals retain their independent visibility.
        const wholeHidden = this.unionAtomIndices(
            this.ownedOpaqueAtomIndices(),
            // Explicit isolation reveals the selected base set, even where
            // other base regions (hidden by show_only) overlap it.
            isolated ? undefined : this.hiddenRegionAtomIndices(),
            showOnlyWholeMask,
        );

        const fadedKey = this.atomIndexKey(faded);
        const requiresFullRebuild =
            !this.transparencyInitialized
            || fadedKey !== this.previousFadedKey
            || this.focusFadeValue !== this.previousFocusFadeValue
            || showOnlyWholeMaskActive !== this.previousShowOnlyWholeMask
            || regionOwnershipKey !== this.previousRegionOwnershipKey;

        if (requiresFullRebuild) {
            await clearStructureTransparency(this.plugin, all);
            await this.clearTransparencyFromRepresentationRefs(this.currentGlobalRepresentationRefs());

            for (const entry of this.regionIndex.values()) {
                const components = this.componentForRegionEntry(entry, regions);
                if (components.length === 0) continue;
                const regionHidden = this.unionAtomIndices(this.regionOwnedByHigherOrderAtomIndices(entry));
                if (regionHidden.length > 0) {
                    await this.applyTransparencyLayer(components, regionHidden, 1);
                }
            }
            if (Array.isArray(faded) && faded.length > 0) {
                await this.applyWholeTransparencyLayer(whole, faded, Math.min(1, this.focusFadeValue));
            }
            if (wholeHidden.length > 0) {
                await this.applyWholeTransparencyLayer(whole, wholeHidden, 1);
            }
        } else {
            const previousHidden = this.previousWholeHiddenIndices;
            const nextHidden = new Set(wholeHidden);
            const fadedSet = new Set(faded ?? []);
            const added = wholeHidden.filter(index => !previousHidden.has(index));
            const removed = Array.from(previousHidden).filter(index => !nextHidden.has(index));

            if (added.length > 0) {
                await this.applyWholeTransparencyLayer(whole, added, 1);
            }

            if (removed.length > 0) {
                const fadedReleased: number[] = [];
                const clearReleased: number[] = [];
                for (const index of removed) {
                    if (fadedSet.has(index)) {
                        fadedReleased.push(index);
                    } else {
                        clearReleased.push(index);
                    }
                }
                if (fadedReleased.length > 0) {
                    await this.applyWholeTransparencyLayer(whole, fadedReleased, Math.min(1, this.focusFadeValue));
                }
                if (clearReleased.length > 0) {
                    await this.applyWholeTransparencyLayer(whole, clearReleased, 0);
                }
            }
        }

        this.transparencyInitialized = true;
        this.previousFadedKey = fadedKey;
        this.previousFocusFadeValue = this.focusFadeValue;
        this.previousShowOnlyWholeMask = showOnlyWholeMaskActive;
        this.previousRegionOwnershipKey = regionOwnershipKey;
        this.previousWholeHiddenIndices = new Set(wholeHidden);
    }

    async setFocusFade(msg: SetFocusFadeMessage) {
        // Soft spotlight: fade everything *outside* focus_atom_indices to a
        // partial transparency (the buried-feature focus, e.g. for voids).
        const structure = this.callbacks.getStructure();
        if (!structure) return;

        const indices = msg.options?.focus_atom_indices;
        const fade = msg.options?.fade ?? 0;
        this.focusFadeIndices = Array.isArray(indices) && indices.length > 0 ? indices : undefined;
        this.focusFadeValue = fade > 0 ? fade : 0;
        await this.applyComposedTransparency();
    }

    private regionStateFromMessage(
        msg: CreateRegionMessage | SetRegionRepresentationMessage,
    ): RegionRepresentationState {
        if (msg.user_preset || msg.preset) return "own";
        if (msg.representation === "inherit") return "inherit";
        if (typeof msg.representation === "string" && msg.representation.trim() !== "") return "own";
        return "none";
    }

    private withActiveSections(params: Record<string, unknown>) {
        const clip = this.plugin.managers.structure.component.state.options.clipObjects;
        return clip?.objects.length ? { ...params, clip } : params;
    }

    // Mol* updates the existing component representations when sections move.
    // A preset built later starts with fresh defaults. Only restore its planes,
    // preserving the preset's material, lighting and other parameters.
    private async syncSectionClips(refs: StateTransform.Ref[], includeClear = false) {
        const clip = this.plugin.managers.structure.component.state.options.clipObjects;
        if (!clip || (!includeClear && !clip.objects.length)) return;
        const state = this.plugin.state.data;
        const changed = refs.filter(ref => {
            const params = state.cells.get(ref)?.transform.params?.type?.params;
            return params && !PD.areEqual(Clip.Params, params.clip, clip);
        });
        if (!changed.length) return;
        const update = state.build();
        for (const ref of changed) {
            update.to(ref).update(StateTransforms.Representation.StructureRepresentation3D, params => {
                params.type.params.clip = clip;
            });
        }
        await update.commit({ doNotUpdateCurrent: true });
    }

    async syncOwnedSectionClips() {
        // Structure decorators can sit between a structure and its visuals.
        // Check the owned refs after Mol* visits components, including direct
        // whole visuals and nested presets. Matching planes need no commit.
        const refs = this.currentGlobalRepresentationRefs();
        for (const entry of this.regionIndex.values()) refs.push(...entry.representations);
        await this.syncSectionClips(refs, true);
    }

    private async addTypedRegionRepresentation(
        componentRef: StateObjectRef,
        tag: string,
        reprType: string,
        params: Record<string, unknown> | undefined,
    ): Promise<StateTransform.Ref[]> {
        const structuralColor = this.getStructuralColorThemeFromParams(reprType, params);
        const cleanParams = this.omitStructuralColorKeys(params);
        // Mol* draws each endpoint's half-link. A component must have parent
        // bond context to replace the halves that its ownership mask hides in
        // Whole; includeParent filters atom visuals to the component itself.
        if ((reprType === "ball-and-stick" || reprType === "line") && cleanParams.includeParent === undefined) {
            cleanParams.includeParent = true;
        }
        const repr = await this.plugin.builders.structure.representation.addRepresentation(
            componentRef as any,
            {
                type: reprType as any,
                typeParams: this.withActiveSections(cleanParams) as any,
                ...(structuralColor.color ? { color: structuralColor.color as any } : {}),
                ...(structuralColor.colorParams ? { colorParams: structuralColor.colorParams as any } : {}),
            },
            { tag }
        );
        return repr?.ref ? [repr.ref] : [];
    }

    private async applyRepresentationPreset(
        parent: StateObjectRef, preset: string, params: Record<string, unknown>,
    ): Promise<StateTransform.Ref[]> {
        // Mol* accepts a transform ref, cell or selector. A plain { ref }
        // has no selector.cell and the builder silently skips the preset.
        const ref = StateObjectRef.resolveRef(parent);
        if (!ref) throw new Error(`Missing structure for preset ${preset}`);
        const applied = await this.plugin.builders.structure.representation.applyPreset(ref, preset, params);
        // A valid preset (including empty) returns a result even with no visuals.
        if (!applied) throw new Error(`Could not apply representation preset ${preset}`);
        const refs = this.collectRefsFromPreset(applied);
        await this.syncSectionClips(refs);
        return refs;
    }

    private async addOwnRegionRepresentations(
        componentRef: StateObjectRef,
        tag: string,
        msg: SetRegionRepresentationMessage | CreateRegionMessage,
    ): Promise<StateTransform.Ref[]> {
        const params = msg.params ?? {};
        const structuralColor = this.getStructuralColorThemeFromParams(
            msg.representation ?? undefined,
            params,
        );
        const cleanParams = this.omitStructuralColorKeys(params);
        const refs: StateTransform.Ref[] = [];

        if ((msg as SetRegionRepresentationMessage).user_preset) {
            const userPreset = (msg as SetRegionRepresentationMessage).user_preset || {};
            const { base, rules } = userPreset;
            if (base) {
                const presetRefs = await this.applyRepresentationPreset(componentRef, base, {
                    ...cleanParams,
                    ...(structuralColor.theme ? { theme: structuralColor.theme } : {}),
                });
                await this.includeRegionBoundaryBonds(presetRefs, cleanParams);
                refs.push(...presetRefs);
            }
            if (Array.isArray(rules)) {
                for (const rule of rules) {
                    const type = rule?.representation ?? DEFAULT_GLOBAL_REPRESENTATION;
                    refs.push(...await this.addTypedRegionRepresentation(
                        componentRef,
                        tag,
                        type,
                        (rule?.params ?? cleanParams) as Record<string, unknown>,
                    ));
                }
            }
            return refs;
        }

        const preset = (msg as SetRegionRepresentationMessage).preset;
        if (preset) {
            const presetRefs = await this.applyRepresentationPreset(componentRef, preset, {
                ...cleanParams,
                ...(structuralColor.theme ? { theme: structuralColor.theme } : {}),
            });
            await this.includeRegionBoundaryBonds(presetRefs, cleanParams);
            refs.push(...presetRefs);
            return refs;
        }

        if (typeof msg.representation === "string" && msg.representation !== "inherit") {
            refs.push(...await this.addTypedRegionRepresentation(componentRef, tag, msg.representation, params));
        }
        return refs;
    }

    private async includeRegionBoundaryBonds(refs: StateTransform.Ref[], params: Record<string, unknown>) {
        const update = this.plugin.state.data.build();
        let changed = false;
        for (const ref of refs) {
            const cell = this.plugin.state.data.cells.get(ref);
            const type = (cell?.transform.params as any)?.type;
            if (type?.name !== "ball-and-stick" && type?.name !== "line") continue;
            update.to(ref).update({ type: { ...type, params: { ...type.params, includeParent: params.includeParent ?? true } } });
            changed = true;
        }
        if (changed) await update.commit({ doNotUpdateCurrent: true });
    }

    /**
     * The concrete representation types the whole is actually drawing, deduped by
     * name, each with the whole's own typeParams. Read from `globalReprs` — the
     * representation refs this handler created for the global view — so an inherit
     * region mirrors what the user sees regardless of whether the whole is on a
     * type, a built-in preset or a user preset. (The whole's reps are not tracked as
     * `StructureComponentRef.representations`, so that path reads empty; `globalReprs`
     * is the authoritative source.)
     */
    private wholeRepresentationTypes(atomIndices?: number[]): Array<{ name: string; typeParams: Record<string, unknown> }> {
        const seen = new Set<string>();
        const types: Array<{ name: string; typeParams: Record<string, unknown> }> = [];
        const regionAtomSet = atomIndices ? new Set(atomIndices) : null;
        for (const ref of this.globalReprs) {
            const cell = this.plugin.state.data.cells.get(ref);
            if (!cell) continue;
            if (regionAtomSet) {
                const parentCell = this.plugin.state.data.cells.get(cell.transform.parent);
                const compStructure = parentCell?.obj?.data;
                if (compStructure && !structureOverlapsWithAtomIndices(compStructure, regionAtomSet)) {
                    continue;
                }
            }
            const type = (cell.transform?.params as any)?.type;
            const name = type?.name;
            if (typeof name !== "string" || name === "" || seen.has(name)) continue;
            seen.add(name);
            types.push({ name, typeParams: (type?.params ?? {}) as Record<string, unknown> });
        }
        return types;
    }

    private async addInheritedRegionRepresentations(
        componentRef: StateObjectRef,
        tag: string,
        params: Record<string, unknown> | undefined,
        atomIndices?: number[],
    ): Promise<StateTransform.Ref[]> {
        // Inherit mirrors the whole's *rendered* representation types via
        // component-level addRepresentation. A structure-level preset (built-in or
        // user) cannot be applied to a region component — Mol* rejects it with
        // "Applying structure repr. provider to bad cell", leaving the region with no
        // representation while ownership still masks the whole, i.e. an invisible hole.
        const inheritedTypes = this.wholeRepresentationTypes(atomIndices);
        const resolved = inheritedTypes.length > 0
            ? inheritedTypes
            : [{ name: DEFAULT_GLOBAL_REPRESENTATION, typeParams: {} }];
        const refs: StateTransform.Ref[] = [];
        for (const { name, typeParams } of resolved) {
            refs.push(...await this.addTypedRegionRepresentation(
                componentRef,
                tag,
                name,
                { ...typeParams,
                    ...((name === "ball-and-stick" || name === "line") ? { includeParent: true } : {}),
                    ...(params ?? {}) },
            ));
        }
        return refs;
    }

    async createRegion(msg: CreateRegionMessage) {
        const structure = this.callbacks.getStructure();
        if (!structure) {
            this.pendingRegions.push(msg);
            return;
        }
        const tag = msg.tag ?? "region";
        const atomIndices = Array.isArray(msg.atom_indices)
            ? msg.atom_indices.map(i => (typeof i === "number" ? Math.trunc(i) : Number(i))).filter(i => Number.isFinite(i))
            : [];
        const selection = this.buildSelectionFromAtomIndices(structure, atomIndices);
        const definition: RegionEntry = {
            representations: [], atomIndices, selection: msg.selection,
            hidden: false, enabled: msg.enabled !== false,
            representationState: this.regionStateFromMessage(msg),
            representation: msg.representation, preset: msg.preset,
            userPreset: msg.user_preset, params: { ...(msg.params ?? {}) },
            order: typeof msg.order === "number" ? msg.order : 0,
        };
        if (!selection) {
            if (Array.isArray(msg.atom_indices) && msg.atom_indices.length === 0) {
                // A valid empty result retains its identity and latent style.
                // Membership updates can materialize its component later.
                if (this.regionIndex.has(tag)) return;
                this.regionIndex.set(tag, definition);
                await this.applyComposedTransparency();
                this.callbacks.notify({ event: "region_ack", tag, atom_indices: [], selection: msg.selection });
                return;
            }
            console.warn("[MolSysViewer] create_region missing valid atom indices");
            return;
        }

        try {
            const structureRef = this.callbacks.getLoadedStructure()?.structure;
            if (!structureRef) return;

            const bundle = StructureElement.Bundle.fromSelection(selection);
            const root = this.plugin.state.data.build().to(structureRef);
            const component = root.apply(StateTransforms.Model.StructureComponent, {
                type: { name: "bundle", params: bundle },
                nullIfEmpty: true,
                label: tag,
            });
            await component.commit({ revertOnError: false });
            const componentRef = component.selector.ref;
            
            if (!component.selector.isOk || !componentRef) {
                console.warn("[MolSysViewer] create_region: empty component for", tag);
                return;
            }
            
            const representationState = definition.representationState;
            const representations: StateTransform.Ref[] = [];
            if (representationState === "inherit") {
                representations.push(...await this.addInheritedRegionRepresentations(componentRef, tag, msg.params, atomIndices));
            } else if (representationState === "own") {
                representations.push(...await this.addOwnRegionRepresentations(componentRef, tag, msg));
            }
            
            this.regionIndex.set(tag, {
                ...definition,
                component: componentRef,
                representations,
            });
            if (msg.enabled === false) {
                representations.forEach(ref => setSubtreeVisibility(this.plugin.state.data, ref, true));
            }
            await this.applyComposedTransparency();
            
            this.callbacks.notify({ event: "region_ack", tag, atom_indices: atomIndices, selection: msg.selection });
        } catch (err) {
            console.error("[MolSysViewer] Error creating region", err);
        }
    }

    async setRegionRepresentation(msg: SetRegionRepresentationMessage) {
        const tag = msg.tag ?? "region";
        const entry = this.regionIndex.get(tag);
        if (!entry) return;
        if (!entry.component) {
            this.setRegionRepresentationDefinition(entry, msg);
            await this.applyComposedTransparency();
            return;
        }

        // A simple region stays on its existing component and representation
        // node. This is the same update route as Whole; Movie material tracks
        // must not demolish geometry on each colour/opacity sample.
        const componentRef = StateObjectRef.resolveRef(entry.component);
        const component = componentRef ? this.plugin.state.data.cells.get(componentRef) : undefined;
        if (entry.representationState === "own" && !entry.preset && !entry.userPreset
            && !msg.preset && !msg.user_preset && msg.representation && msg.representation !== "inherit"
            && entry.representations.length === 1 && component?.obj && PluginStateObject.Molecule.Structure.is(component.obj)
            && await this.updateSimpleRepresentation(entry.representations[0], component.obj.data, msg.representation, msg.params, true)) {
            this.setRegionRepresentationDefinition(entry, msg);
            this.transparencyInitialized = false;
            await this.applyComposedTransparency();
            return;
        }

        const structure = this.callbacks.getStructure();
        const structureRef = this.callbacks.getLoadedStructure()?.structure;
        if (!structure || !structureRef) return;

        let nextComponentRef = StateObjectRef.resolveRef(entry.component);
        if (!nextComponentRef || entry.representations.length > 0) {
            // Delete the entire component (cascades to all representation children).
            // Removing only the representation refs with removeParentGhosts:true can
            // silently delete the parent component when it becomes empty, leaving
            // entry.component pointing at a dangling ref that subsequent addRepresentation
            // calls fail against with revertOnError:false — the region then vanishes.
            await this.removeStateObject(entry.component);
            entry.component = undefined as any;
            entry.representations = [];

            // Rebuild the component from the stored atom indices.
            const selection = this.buildSelectionFromAtomIndices(structure, entry.atomIndices);
            if (!selection) return;

            const bundle = StructureElement.Bundle.fromSelection(selection);
            const root = this.plugin.state.data.build().to(structureRef);
            const component = root.apply(StateTransforms.Model.StructureComponent, {
                type: { name: "bundle", params: bundle },
                nullIfEmpty: true,
                label: tag,
            });
            await component.commit({ revertOnError: false });
            nextComponentRef = component.selector?.ref;
            if (!component.selector?.isOk || !nextComponentRef) {
                console.warn("[MolSysViewer] setRegionRepresentation: empty component for", tag);
                return;
            }
            entry.component = nextComponentRef;
        } else {
            entry.representations = [];
        }

        this.setRegionRepresentationDefinition(entry, msg);

        if (entry.representationState === "inherit") {
            entry.representations.push(...await this.addInheritedRegionRepresentations(nextComponentRef, tag, msg.params, entry.atomIndices));
        } else if (entry.representationState === "own") {
            entry.representations.push(...await this.addOwnRegionRepresentations(nextComponentRef, tag, msg));
        }

        const alpha = msg.params?.alpha;
        if ((msg.preset || msg.user_preset) && typeof alpha === "number") {
            await this.applyAlphaToRepresentations(entry.representations, alpha);
        }

        // Restore visibility state.
        if (entry.hidden || !entry.enabled) {
            entry.representations.forEach(ref =>
                setSubtreeVisibility(this.plugin.state.data, ref, true)
            );
        }
        await this.applyComposedTransparency();
    }

    private setRegionRepresentationDefinition(entry: RegionEntry, msg: SetRegionRepresentationMessage) {
        entry.representationState = this.regionStateFromMessage(msg);
        entry.representation = msg.representation;
        entry.preset = msg.preset;
        entry.userPreset = msg.user_preset;
        entry.params = { ...(msg.params ?? {}) };
        if (typeof msg.order === "number") entry.order = msg.order;
    }

    private async addRepresentationsForRegionEntry(entry: RegionEntry, tag: string, componentRef: StateObjectRef) {
        entry.representations = [];
        if (entry.representationState === "inherit") {
            entry.representations.push(...await this.addInheritedRegionRepresentations(componentRef, tag, entry.params, entry.atomIndices));
        } else if (entry.representationState === "own") {
            entry.representations.push(...await this.addOwnRegionRepresentations(componentRef, tag, {
                op: "set_region_representation",
                tag,
                representation: entry.representation,
                preset: entry.preset,
                user_preset: entry.userPreset,
                params: entry.params,
            }));
        }
    }

    private async updateRegionComponentAtomIndices(tag: string, entry: RegionEntry, atomIndices: number[]) {
        const structure = this.callbacks.getStructure();
        const structureRef = this.callbacks.getLoadedStructure()?.structure;
        if (!structure || !structureRef) return;

        entry.atomIndices = [...atomIndices];
        const selection = this.buildSelectionFromAtomIndices(structure, entry.atomIndices);

        if (!selection) {
            if (entry.component) await this.removeStateObject(entry.component);
            entry.component = undefined;
            entry.representations = [];
            await this.applyComposedTransparency();
            return;
        }

        const bundle = StructureElement.Bundle.fromSelection(selection);
        if (entry.component) {
            const update = this.plugin.state.data.build();
            update.to(entry.component).update({
                type: { name: "bundle", params: bundle },
                nullIfEmpty: true,
                label: tag,
            });
            await update.commit({ doNotUpdateCurrent: true });
        } else {
            const component = this.plugin.state.data.build().to(structureRef).apply(
                StateTransforms.Model.StructureComponent,
                {
                    type: { name: "bundle", params: bundle },
                    nullIfEmpty: true,
                    label: tag,
                },
            );
            await component.commit({ revertOnError: false });
            const componentRef = component.selector.ref;
            if (!component.selector.isOk || !componentRef) return;
            entry.component = componentRef;
            await this.addRepresentationsForRegionEntry(entry, tag, componentRef);
            if (entry.hidden || !entry.enabled) {
                entry.representations.forEach(ref => setSubtreeVisibility(this.plugin.state.data, ref, true));
            }
        }
        await this.applyComposedTransparency();
    }

    async setDynamicRegionAtoms(msg: SetDynamicRegionAtomsMessage) {
        const regions = Array.isArray(msg.regions) ? msg.regions : [];
        for (const item of regions) {
            if (typeof item?.tag !== "string") continue;
            const entry = this.regionIndex.get(item.tag);
            if (!entry) continue;
            const atomIndices = Array.isArray(item.atom_indices)
                ? item.atom_indices.map(value => Math.trunc(Number(value))).filter(Number.isFinite)
                : [];
            await this.updateRegionComponentAtomIndices(item.tag, entry, atomIndices);
        }
    }

    async setRegionOrder(msg: SetRegionOrderMessage) {
        const tag = msg.tag ?? "region";
        const entry = this.regionIndex.get(tag);
        if (!entry || typeof msg.order !== "number") return;
        entry.order = msg.order;
        await this.applyComposedTransparency();
    }

    async showRegion(msg: ShowRegionMessage) {
        await this.toggleRegionVisibility(msg.tag, false);
    }

    async showOnlyRegion(msg: ShowRegionMessage) {
        const regionTag = msg.tag ?? "region";
        const entry = this.regionIndex.get(regionTag);
        if (!entry) return;
        if (!entry.enabled) throw new Error("Enable this region before calling show_only().");
        this.showOnlyRegionTag = regionTag;
        if (!msg.restore_only) {
            this.regionIndex.forEach((candidate, tag) => {
                candidate.hidden = tag !== regionTag;
                candidate.representations.forEach(ref =>
                    setSubtreeVisibility(this.plugin.state.data, ref, tag !== regionTag || !candidate.enabled)
                );
            });
            if (entry.representationState === "none") await this.handleShowHideGlobal(false);
        }
        await this.applyComposedTransparency();
    }

    async hideRegion(msg: HideRegionMessage) {
        await this.toggleRegionVisibility(msg.tag, true);
    }

    async setRegionEnabled(msg: SetRegionEnabledMessage) {
        const tag = msg.tag ?? "region";
        const entry = this.regionIndex.get(tag);
        if (!entry) return;
        entry.enabled = msg.enabled;
        if (!entry.enabled && this.showOnlyRegionTag === tag) this.showOnlyRegionTag = undefined;
        entry.representations.forEach(ref =>
            setSubtreeVisibility(this.plugin.state.data, ref, !entry.enabled || !!entry.hidden)
        );
        await this.applyComposedTransparency();
    }

    async setRegionsVisibility(msg: SetRegionsVisibilityMessage) {
        const tags = Array.isArray(msg.tags) ? msg.tags : Array.from(this.regionIndex.keys());
        // Each toggle composes the shared whole mask; do not race its writes.
        for (const tag of tags) await this.toggleRegionVisibility(tag, !!msg.hidden);
    }

    setRegionSummaries(msg: SetRegionSummariesMessage) {
        const regions = Array.isArray(msg.regions) ? msg.regions : [];
        this.regionStyleOptions = {
            representations: Array.isArray(msg.representations)
                ? msg.representations.filter((value): value is string => typeof value === "string")
                : [],
            presets: Array.isArray(msg.presets)
                ? msg.presets.filter((value): value is string => typeof value === "string")
                : [],
        };
        this.backendRegionSummaries = regions
            .filter(item => typeof item?.tag === "string")
            .map(item => ({
                tag: item.tag,
                owner: typeof item.owner === "string" ? item.owner : undefined,
                atom_indices: Array.isArray(item.atom_indices)
                    ? item.atom_indices.filter((value): value is number => typeof value === "number")
                    : [],
                atom_count: typeof item.atom_count === "number"
                    ? item.atom_count
                    : Array.isArray(item.atom_indices) ? item.atom_indices.length : 0,
                selection: typeof item.selection === "string" ? item.selection : undefined,
                hidden: !!item.hidden,
                enabled: item.enabled !== false,
                // Layer membership (Phase 9) must survive the summary mapping,
                // or the Layers subpanel can never group a region under its layer.
                layer: typeof item.layer === "string" ? item.layer : null,
                representation: typeof item.representation === "string" ? item.representation : undefined,
                preset: typeof item.preset === "string" ? item.preset : undefined,
                representation_params: item.representation_params && typeof item.representation_params === "object"
                    ? { ...item.representation_params }
                    : {},
                overlap_tags: Array.isArray(item.overlap_tags)
                    ? item.overlap_tags.filter((value): value is string => typeof value === "string")
                    : [],
                available_attributes: Array.isArray(item.available_attributes)
                    ? item.available_attributes.filter((value): value is string => typeof value === "string")
                    : [],
                ...scaleFields(item.scalar_scale),
                mode: item.mode === "dynamic" ? "dynamic" as const : "static" as const,
                frame_dependent: !!item.frame_dependent,
            }))
            .sort((left, right) => left.tag.localeCompare(right.tag));
    }

    hasFrameDependentDynamicRegions(): boolean {
        return Array.from(this.backendRegionSummaries ?? []).some(region =>
            region.mode === "dynamic" && region.frame_dependent === true
        );
    }

    getRegionStyleOptions(): { representations: string[]; presets: string[] } {
        return {
            representations: [...this.regionStyleOptions.representations],
            presets: [...this.regionStyleOptions.presets],
        };
    }

    setWholeSummary(msg: SetWholeSummaryMessage) {
        this.wholeSummary = {
            representation: typeof msg.representation === "string" ? msg.representation : null,
            preset: typeof msg.preset === "string" ? msg.preset : null,
            params: msg.params && typeof msg.params === "object" ? { ...msg.params } : {},
            visible: msg.visible !== false,
            color_scheme: typeof msg.color_scheme === "string" ? msg.color_scheme : null,
            scene_style_name: typeof msg.scene_style_name === "string" ? msg.scene_style_name : null,
            available_attributes: Array.isArray(msg.available_attributes)
                ? msg.available_attributes.filter((value): value is string => typeof value === "string")
                : [],
            ...scaleFields(msg.scalar_scale),
            color_schemes: Array.isArray(msg.color_schemes)
                ? msg.color_schemes.filter((value): value is string => typeof value === "string")
                : [],
            inheriting_region_count: typeof msg.inheriting_region_count === "number" ? msg.inheriting_region_count : 0,
            none_state_region_count: typeof msg.none_state_region_count === "number" ? msg.none_state_region_count : 0,
            covering_layer_count: typeof msg.covering_layer_count === "number" ? msg.covering_layer_count : 0,
        };
        if (typeof msg.representation_python === "string") {
            this.wholeSummary.representation_python = msg.representation_python;
        }
        if (msg.has_atom_colors) this.wholeSummary.has_atom_colors = true;
        if (msg.composition && typeof msg.composition === "object") {
            this.wholeSummary.composition = { ...(msg.composition as Record<string, number>) };
        }
        if (msg.contains && typeof msg.contains === "object") {
            this.wholeSummary.contains = { ...(msg.contains as Record<string, boolean>) };
        }
        if (typeof msg.session_size_warning === "string") {
            this.wholeSummary.session_size_warning = msg.session_size_warning;
        }
        if (Array.isArray(msg.load_demos)) {
            this.wholeSummary.load_demos = msg.load_demos.filter(value => typeof value === "string" && value.length > 0);
        }
        if (Array.isArray(msg.focus_presets)) {
            this.wholeSummary.focus_presets = msg.focus_presets.filter(value => typeof value === "string");
        }
        if (Array.isArray(msg.focus_overlays)) {
            this.wholeSummary.focus_overlays = msg.focus_overlays.filter(value => typeof value === "string");
        }
    }

    getWholeSummary(): WholeSummary | null {
        if (this.wholeSummary === null) return null;
        const res: WholeSummary = {
            ...this.wholeSummary,
            params: { ...this.wholeSummary.params },
            available_attributes: [...this.wholeSummary.available_attributes],
            ...scaleFields(this.wholeSummary.scalar_scale),
            color_schemes: [...this.wholeSummary.color_schemes],
        };
        if (this.wholeSummary.composition !== undefined) {
            res.composition = { ...this.wholeSummary.composition };
        }
        if (this.wholeSummary.contains !== undefined) {
            res.contains = { ...this.wholeSummary.contains };
        }
        return res;
    }

    isWholeHidden(): boolean {
        return this.requestedGlobalHidden === true;
    }

    hasRegion(tag: string): boolean {
        return this.regionIndex.has(tag);
    }

    isRegionHidden(tag: string): boolean | undefined {
        return this.regionIndex.get(tag)?.hidden;
    }

    /** Only applied frame projections own the membership on a rendering endpoint. */
    getRegionMarkAtoms(tag: string): number[] | undefined {
        return this.regionIndex.get(tag)?.atomIndices;
    }

    async applyRegionOperations(msg: BatchRegionOperationsMessage) {
        const operations = Array.isArray(msg.operations) ? msg.operations : [];
        for (const operation of operations) {
            switch (operation.op) {
                case "create_region":
                    await this.createRegion(operation as unknown as CreateRegionMessage);
                    break;
                case "set_region_representation":
                    await this.setRegionRepresentation(operation as unknown as SetRegionRepresentationMessage);
                    break;
                case "set_region_order":
                    await this.setRegionOrder(operation as unknown as SetRegionOrderMessage);
                    break;
                case "show_region":
                    await this.showRegion(operation as unknown as ShowRegionMessage);
                    break;
                case "show_only_region":
                    await this.showOnlyRegion(operation as unknown as ShowRegionMessage);
                    break;
                case "hide_region":
                    await this.hideRegion(operation as unknown as HideRegionMessage);
                    break;
                case "set_region_enabled":
                    await this.setRegionEnabled(operation as unknown as SetRegionEnabledMessage);
                    break;
                default:
                    console.warn("[MolSysViewer] unsupported batched region op:", operation.op);
                    break;
            }
        }
    }

    async deleteRegion(msg: DeleteRegionMessage) {
        const tag = msg.tag ?? "region";
        const entry = this.regionIndex.get(tag);
        if (!entry) return;
        const refs: Array<StateObjectRef | undefined> = [
            ...entry.representations,
            entry.component,
        ];
        await Promise.all(refs.map(ref => this.removeStateObject(ref)));
        this.regionIndex.delete(tag);
        if (this.showOnlyRegionTag === tag) this.showOnlyRegionTag = undefined;
        await this.applyComposedTransparency();
        this.callbacks.notify({ event: "region_deleted", tag });
    }

    async renameRegion(msg: RenameRegionMessage) {
        const oldTag = msg.tag ?? "region";
        const newTag = msg.new_tag;
        if (!newTag || oldTag === newTag) return;
        const entry = this.regionIndex.get(oldTag);
        if (!entry) return;
        this.regionIndex.delete(oldTag);
        this.regionIndex.set(newTag, entry);
        if (this.showOnlyRegionTag === oldTag) this.showOnlyRegionTag = newTag;
        await this.applyComposedTransparency();
        this.callbacks.notify({ event: "region_renamed", tag: oldTag, new_tag: newTag });
    }

    async createLayer(msg: CreateLayerMessage) {
        const tag = msg.tag ?? "layer";
        this.layerMeta.set(this.taggedKey("layer", tag), { kind: msg.kind, meta: msg.meta });
        this.callbacks.notify({ event: "layer_ack", tag, kind: msg.kind, meta: msg.meta });
    }

    async showLayer(msg: ShowLayerMessage) {
        await this.toggleLayerVisibility(msg.tag, false, msg.kind);
    }

    async hideLayer(msg: HideLayerMessage) {
        await this.toggleLayerVisibility(msg.tag, true, msg.kind);
    }

    async deleteLayer(msg: DeleteLayerMessage, retire?: () => void) {
        const tag = msg.tag ?? "layer";
        const key = this.taggedKey(msg.kind, tag);
        // Handler retirement unregisters refs and prevents later rebuilds.
        // Capture physical nodes before that callback can empty the registry.
        const refs = Array.from(this.tagIndex.get(key) ?? []);
        retire?.();
        await Promise.all(refs.map(ref => this.removeStateObject(ref)));
        this.tagIndex.delete(key);
        this.layerMeta.delete(key);
        this.callbacks.notify({ event: "layer_deleted", tag, kind: msg.kind });
    }

    async setLayerTag(msg: SetLayerTagMessage) {
        const oldTag = msg.tag ?? "layer";
        const newTag = msg.new_tag;
        if (!newTag || oldTag === newTag) return;
        const oldKey = this.taggedKey(msg.kind, oldTag);
        const newKey = this.taggedKey(msg.kind, newTag);
        const refs = this.tagIndex.get(oldKey);
        if (refs) {
            this.tagIndex.delete(oldKey);
            this.tagIndex.set(newKey, refs);
        }
        const meta = this.layerMeta.get(oldKey);
        if (meta) {
            this.layerMeta.delete(oldKey);
            this.layerMeta.set(newKey, meta);
        }
    }

    /**
     * Start tracking whether the user has adjusted the camera. Lazy because
     * `canvas3d` does not exist yet when the handlers are constructed; it is
     * retried until the canvas is available.
     */
    /**
     * Record that a deliberate viewpoint now exists (camera snapshot applied,
     * view focused on a selection, …), so it survives a representation rebuild.
     */
    markIntentionalViewpoint(): void {
        this.intentionalViewpoint = true;
        this.callbacks.onViewpointIntent?.();
    }

    hasIntentionalViewpoint(): boolean {
        return this.intentionalViewpoint;
    }

    ensureCameraInputTracking(): void {
        if (this.cameraInputTracked) return;
        const input = (this.plugin as any).canvas3d?.input;
        if (!input) return;
        this.cameraInputTracked = true;
        const mark = () => this.markIntentionalViewpoint();
        input.drag?.subscribe?.(mark);
        input.wheel?.subscribe?.(mark);
        input.pinch?.subscribe?.(mark);
    }

    /**
     * Whether a captured camera snapshot is worth restoring after a
     * representation swap.
     *
     * Mol*'s `createDefaultSnapshot()` uses `radius: 0`, and any real focus sets
     * `radius = max(r, 0.01)`, so a zero radius means the camera has never framed
     * anything. Restoring that pins the camera to a meaningless view: the
     * structure renders but stays out of sight. It happens when representations
     * are applied before the widget is displayed (replayed through
     * `initial_messages`), where there is no user view to preserve anyway — Mol*
     * should frame the structure instead.
     */
    private shouldRestoreCameraSnapshot(snapshot: { radius?: number } | undefined): boolean {
        return !!snapshot && typeof snapshot.radius === "number" && snapshot.radius > 0;
    }

    /** Params compared to decide whether only the color changed. */
    private representationParamsFingerprint(params?: Record<string, unknown>): string {
        const rest: Record<string, unknown> = {};
        for (const [key, value] of Object.entries(params ?? {})) {
            if (key === "color_scheme" || key === "molstar_color_theme") continue;
            rest[key] = value;
        }
        return JSON.stringify(Object.keys(rest).sort().map(key => [key, rest[key]]));
    }

    /**
     * True when this message keeps the same representation, preset and params,
     * and differs only in the color scheme. Rebuilding the representation for a
     * pure recolor is what made the camera jump and toggled the visibility of
     * atoms the representation cannot draw (e.g. waters under a cartoon).
     */
    private isColorOnlyRepresentationChange(msg: SetWholeRepresentationMessage): boolean {
        const last = this.lastWholeRepresentation;
        if (!last) return false;
        if (msg.user_preset || last.user_preset) return false;
        if ((msg.representation ?? null) !== (last.representation ?? null)) return false;
        if ((msg.preset ?? null) !== (last.preset ?? null)) return false;
        return (
            this.representationParamsFingerprint(msg.params) ===
            this.representationParamsFingerprint(last.params)
        );
    }

    /**
     * Update the color theme of the existing global representations in place.
     * Returns false when it cannot be done, so the caller falls back to the full
     * rebuild.
     */
    private async applyStructuralColorInPlace(msg: SetWholeRepresentationMessage): Promise<boolean> {
        const refs = this.currentGlobalRepresentationRefs();
        if (refs.length === 0) return false;

        const structuralColor = this.getStructuralColorThemeFromParams(
            msg.representation ?? undefined,
            msg.params,
        );
        if (!structuralColor.color) return false;

        const nextTheme = {
            name: structuralColor.color,
            params: structuralColor.colorParams ?? {},
        };

        const update = this.plugin.state.data.build();
        for (const ref of refs) {
            update.to(ref).update(
                StateTransforms.Representation.StructureRepresentation3D,
                (params: any) => {
                    // With per-atom colors active the theme is msv-per-atom; the
                    // structural scheme is its base, so replace the base and keep
                    // the per-atom overlay.
                    params.colorTheme = params.colorTheme?.name === MsvPerAtomColorThemeName
                        ? { name: MsvPerAtomColorThemeName, params: { ...params.colorTheme.params, base: nextTheme } }
                        : nextTheme;
                },
            );
        }
        await update.commit({ doNotUpdateCurrent: true });
        await this.repaintInheritedRegions();
        return true;
    }

    /**
     * Swap the representation *type* on the existing node, without removing it.
     *
     * Contract S9, mechanism A. The rebuild below removes the old representations
     * and then builds the new ones, and `commit()` returns long before the
     * geometry arrives: for 181L's cartoon the scene is empty for up to ~1.25s.
     * That is a blank viewport the user sees, and — before camera authority was
     * taken — the window in which Mol\* collapsed the camera bounds.
     *
     * A representation change does not require a demolition. `type` lives in the
     * same params bag as `colorTheme` on the `StructureRepresentation3D`
     * transform, which is exactly why `applyStructuralColorInPlace` above never
     * flickers. Updating the node keeps the old geometry on screen until the new
     * is ready: **measured at 0 ms empty in every condition tested**, against
     * 20–1020 ms for remove-then-add, and producing an identical scene (bounding
     * radius 31.142038731724032 either way).
     *
     * Returns false — and the caller rebuilds — whenever the *shape of the state
     * tree* would change, because "one node becomes three" cannot be expressed as
     * a parameter edit:
     *
     * - a `preset` or `user_preset` produces one component-plus-representation per
     *   category, a different node set;
     * - more or fewer than one global representation means the current scene did
     *   not come from a plain representation either, so there is no single node
     *   whose params describe the whole.
     */
    private async applyWholeRepresentationInPlace(
        msg: SetWholeRepresentationMessage,
    ): Promise<boolean> {
        if (msg.preset || msg.user_preset) return false;
        if (typeof msg.representation !== "string" || !msg.representation) return false;
        const refs = this.currentGlobalRepresentationRefs();
        if (refs.length !== 1) return false;
        const structure = this.callbacks.getStructure();
        if (!structure) return false;

        if (!await this.updateSimpleRepresentation(refs[0], structure, msg.representation, msg.params)) return false;
        await this.handleShowHideGlobal(false);
        await this.repaintInheritedRegions();
        this.transparencyInitialized = false;
        await this.applyComposedTransparency();
        return true;
    }

    private async updateSimpleRepresentation(ref: StateTransform.Ref, structure: Structure,
        representation: string, params?: Record<string, unknown>, regionBoundary = false): Promise<boolean> {
        const structuralColor = this.getStructuralColorThemeFromParams(representation, params);
        const structuralSize = this.getStructuralSizeThemeFromParams(representation, params);
        const cleanParams = this.omitStructuralColorKeys(params);
        // Retain the region's boundary half-links on updates, as on creation.
        if (regionBoundary && (representation === "ball-and-stick" || representation === "line")
            && cleanParams.includeParent === undefined) cleanParams.includeParent = true;

        let next: any;
        try {
            next = createStructureRepresentationParams(this.plugin, structure, {
                type: representation as any,
                typeParams: this.withActiveSections(cleanParams) as any,
                ...(structuralColor.color ? { color: structuralColor.color } : {}),
                ...(structuralColor.colorParams ? { colorParams: structuralColor.colorParams } : {}),
                ...(structuralSize.size ? { size: structuralSize.size } : {}),
                ...(structuralSize.sizeParams ? { sizeParams: structuralSize.sizeParams } : {}),
            } as any);
        } catch {
            // An unknown representation name reaches Mol* as a throw; let the
            // rebuild path handle it so behaviour does not depend on which path ran.
            return false;
        }
        if (!next?.type?.name) return false;

        const update = this.plugin.state.data.build();
        update.to(ref).update(
            StateTransforms.Representation.StructureRepresentation3D,
            (params: any) => {
                params.type = next.type;
                if (structuralColor.color) {
                    const theme = {
                        name: structuralColor.color,
                        params: structuralColor.colorParams ?? {},
                    };
                    // Keep a live per-atom overlay: it decorates a structural base
                    // rather than replacing it (Contract B.5), so the base is what
                    // changes. Same handling as `applyStructuralColorInPlace`.
                    params.colorTheme = params.colorTheme?.name === MsvPerAtomColorThemeName
                        ? { name: MsvPerAtomColorThemeName, params: { ...params.colorTheme.params, base: theme } }
                        : theme;
                } else if (next.colorTheme) {
                    params.colorTheme = params.colorTheme?.name === MsvPerAtomColorThemeName
                        ? { name: MsvPerAtomColorThemeName, params: { ...params.colorTheme.params, base: next.colorTheme } }
                        : next.colorTheme;
                }
                if (structuralSize.size) {
                    params.sizeTheme = {
                        name: structuralSize.size,
                        params: structuralSize.sizeParams ?? {},
                    };
                } else if (next.sizeTheme) {
                    params.sizeTheme = next.sizeTheme;
                }
            },
        );
        await update.commit({ revertOnError: false, doNotUpdateCurrent: true });

        return true;
    }

    async setWholeRepresentation(msg: SetWholeRepresentationMessage) {
        const structureRef = this.callbacks.getLoadedStructure()?.structure;
        if (!structureRef) return;

        if (this.isColorOnlyRepresentationChange(msg) && await this.applyStructuralColorInPlace(msg)) {
            this.lastWholeRepresentation = { ...msg };
            return;
        }

        // Contract S9 mechanism A: no demolition when a parameter edit will do.
        if (await this.applyWholeRepresentationInPlace(msg)) {
            this.lastWholeRepresentation = { ...msg };
            return;
        }

        // Preserve camera state: removing then re-adding representations can trigger
        // Mol*-internal camera adjustments that leave the orbit minRadius too small,
        // preventing the user from zooming back out.
        this.ensureCameraInputTracking();
        const cameraSnap = this.plugin.canvas3d?.camera.getSnapshot?.();

        const structure = this.callbacks.getStructure();
        const structuralColor = this.getStructuralColorThemeFromParams(
            msg.representation ?? undefined,
            msg.params,
        );
        const structuralSize = this.getStructuralSizeThemeFromParams(
            msg.representation ?? undefined,
            msg.params,
        );
        const cleanParams = this.omitStructuralColorKeys(msg.params);

        // Add before remove (Contract S9 mechanism A, one level up).
        //
        // Removing first is what blanks the viewport: `commit()` returns long
        // before the new geometry arrives, so the scene holds nothing for as long
        // as the build takes — measured at ~760 ms for 181L's cartoon, and that is
        // the *reported* case, the first change after a load, where the node set
        // genuinely changes shape (the loader's preset leaves four global
        // representations behind and they collapse into one) so the in-place path
        // above cannot apply.
        //
        // Holding the old geometry until the new exists costs a brief overlap
        // instead. That is not extra memory over the in-place path — keeping the
        // predecessor until the successor is ready is what "no gap" *means*, and
        // Mol* does exactly the same internally when it updates a node.
        const refsToClear = this.collectBaselineGlobalRepresentationRefs();
        const nextRefs = new Set<StateTransform.Ref>();
        const addPreset = async (preset: string) => {
            const refs = await this.applyRepresentationPreset(structureRef, preset, {
                ...cleanParams, ...(structuralColor.theme ? { theme: structuralColor.theme } : {}),
            });
            refs.forEach(ref => nextRefs.add(ref));
        };
        if (msg.user_preset) {
            const userPreset = msg.user_preset || {};
            const base = userPreset.base as string | undefined;
            const rules = Array.isArray(userPreset.rules) ? userPreset.rules : [];
            if (base) await addPreset(base);
            for (const rule of rules) {
                const atomIndices = Array.isArray(rule?.atom_indices)
                    ? rule.atom_indices.map((i: number | string) => (typeof i === "number" ? Math.trunc(i) : Number(i))).filter((i: number) => Number.isFinite(i))
                    : [];
                if (atomIndices.length === 0) continue;
                
                const structureData = this.callbacks.getStructure();
                if (!structureData) continue;
                
                const selection = this.buildSelectionFromAtomIndices(structureData, atomIndices);
                if (!selection) continue;
                
                const bundle = StructureElement.Bundle.fromSelection(selection);
                const root = this.plugin.state.data.build().to(structureRef);
                const component = root.apply(StateTransforms.Model.StructureComponent, {
                    type: { name: "bundle", params: bundle },
                    nullIfEmpty: true,
                    label: msg.user_preset?.name ?? "global-rule",
                });
                await component.commit({ revertOnError: false });
                const componentRef = component.selector?.ref;
                if (!component.selector?.isOk || !componentRef) continue;
                
                const update = this.plugin.state.data.build();
                const reprType = rule?.representation ?? DEFAULT_GLOBAL_REPRESENTATION;
                const repr = this.plugin.builders.structure.representation.buildRepresentation(
                    update, componentRef,
                    {
                        type: reprType as any,
                        typeParams: this.withActiveSections(rule?.params ?? {}) as any,
                        ...(structuralColor.color ? { color: structuralColor.color as any } : {}),
                        ...(structuralColor.colorParams ? { colorParams: structuralColor.colorParams as any } : {}),
                        ...(structuralSize.size ? { size: structuralSize.size as any } : {}),
                        ...(structuralSize.sizeParams ? { sizeParams: structuralSize.sizeParams as any } : {}),
                    },
                    { tag: "global" }
                );
                await update.commit({ revertOnError: false });
                if (repr?.ref) nextRefs.add(repr.ref);
            }
        } else if (msg.preset) {
            await addPreset(msg.preset);
        } else {
            const update = this.plugin.state.data.build();
            const reprType = msg.representation ?? DEFAULT_GLOBAL_REPRESENTATION;
            const reprParams = createStructureRepresentationParams(
                this.plugin,
                structure,
                {
                    type: reprType as any,
                    typeParams: this.withActiveSections(cleanParams) as any,
                    ...(structuralColor.color ? { color: structuralColor.color } : {}),
                    ...(structuralColor.colorParams ? { colorParams: structuralColor.colorParams } : {}),
                    ...(structuralSize.size ? { size: structuralSize.size } : {}),
                    ...(structuralSize.sizeParams ? { sizeParams: structuralSize.sizeParams } : {}),
                } as any,
            );
            if (structuralColor.color) {
                (reprParams as any).colorTheme = {
                    name: structuralColor.color,
                    params: structuralColor.colorParams ?? {},
                };
            }
            if (structuralSize.size) {
                (reprParams as any).sizeTheme = {
                    name: structuralSize.size,
                    params: structuralSize.sizeParams ?? {},
                };
            }
            const repr = update.to(structureRef).apply(
                StateTransforms.Representation.StructureRepresentation3D,
                reprParams,
                { tags: "global" }
            );
            await update.commit({ revertOnError: false });
            const reprRef = (repr as any)?.ref ?? (repr as any)?.selector?.ref;
            if (reprRef) nextRefs.add(reprRef);
        }
        this.globalReprs.clear();
        nextRefs.forEach(ref => this.globalReprs.add(ref));
        this.lastWholeRepresentation = { ...msg };
        // The new representation is committed; only now does the old one go, so
        // the scene is never without one. Refs the build reused are excluded —
        // removing those would delete what was just created.
        const stillToClear = refsToClear.filter(ref => !this.globalReprs.has(ref));
        if (stillToClear.length > 0) {
            await Promise.all(stillToClear.map(ref => this.removeStateObject(ref)));
        }
        await this.handleShowHideGlobal(false);

        // Restore the camera after the representation swap, but only if the user
        // actually has a viewpoint worth preserving.
        //
        // Restoring unconditionally was wrong: when operations arrive before Mol*
        // has framed the freshly loaded structure (configuring before displaying
        // the widget, or simply running notebook cells faster than the render),
        // the snapshot taken here predates that framing, and writing it back
        // overwrites it — the structure renders but stays out of view, and only a
        // manual "Reset view" recovers it.
        //
        // If the user has not touched the camera there is nothing to preserve, so
        // Mol* is left free to frame the structure.
        if (cameraSnap && this.intentionalViewpoint && this.shouldRestoreCameraSnapshot(cameraSnap)) {
            try {
                await PluginCommands.Camera.SetSnapshot(this.plugin, {
                    snapshot: cameraSnap,
                    durationMs: 0,
                });
            } catch {
                // Non-fatal: if the snapshot restore fails the user just loses their view.
            }
        }
        await this.repaintInheritedRegions();
        this.transparencyInitialized = false;
        await this.applyComposedTransparency();
    }

    async showWhole(msg: ShowWholeMessage) {
        await this.handleShowHideGlobal(false, msg.target ?? "whole");
    }

    async hideWhole(msg: HideWholeMessage) {
        await this.handleShowHideGlobal(true, msg.target ?? "whole");
    }

    async zoom(msg: ZoomMessage, hooks?: CameraIntentApplication) {
        const structure = this.callbacks.getStructure();
        if (!structure) {
            this.pendingZoom = { message: msg, hooks };
            return;
        }

        const atomIndices = Array.isArray(msg.atom_indices)
            ? msg.atom_indices.map(i => (typeof i === "number" ? Math.trunc(i) : Number(i))).filter(i => Number.isFinite(i))
            : [];
        if (atomIndices.length === 0) {
            console.warn("[MolSysViewer] zoom called with empty atom_indices");
            return;
        }

        const selection = this.buildSelectionFromAtomIndices(structure, atomIndices);
        if (!selection) return;

        const loci = StructureSelection.toLociWithSourceUnits(selection);
        this.markIntentionalViewpoint();
        const focus = () => this.plugin.managers.camera.focusLoci(loci, {
            durationMs: msg.options?.duration_ms,
            extraRadius: msg.options?.extra_radius,
            minRadius: msg.options?.min_radius,
        });
        if (this.callbacks.applyCameraNavigation) await this.callbacks.applyCameraNavigation(focus, hooks);
        else focus();
    }

    // Public method to be called by Loader/Controller when structure is ready
    async onStructureLoaded() {
        if (this.pendingZoom) {
            const pending = this.pendingZoom;
            this.pendingZoom = void 0;
            await this.zoom(pending.message, pending.hooks);
        }
        if (this.pendingGlobalOps.length) {
            const ops = [...this.pendingGlobalOps];
            this.pendingGlobalOps.length = 0;
            ops.forEach(op => void this.handleShowHideGlobal(op.hide, op.target));
        }
        if (this.pendingRegions.length) {
            const queued = [...this.pendingRegions];
            this.pendingRegions.length = 0;
            for (const msg of queued) {
                await this.createRegion(msg);
            }
        }
        this.captureInitialGlobalRepresentations();
        if (this.globalReprs.size === 0) {
            await this.ensureDefaultGlobalRepresentation();
        }
        if (this.requestedGlobalHidden !== null) {
            await this.handleShowHideGlobal(this.requestedGlobalHidden, "whole");
        }
    }

    async clearState() {
        this.lastWholeRepresentation = null;
        if (this.tagIndex.size > 0) {
            await Promise.all(Array.from(this.tagIndex.values()).flatMap(set => Array.from(set)).map(ref => this.removeStateObject(ref)));
            this.tagIndex.clear();
        }
        this.regionIndex.clear();
        this.backendRegionSummaries = null;
        this.layerMeta.clear();
        this.focusFadeIndices = undefined;
        this.focusFadeValue = 0;
        this.showOnlyRegionTag = undefined;
        this.transparencyInitialized = false;
        this.previousFadedKey = "";
        this.previousFocusFadeValue = 0;
        this.previousShowOnlyWholeMask = false;
        this.previousRegionOwnershipKey = "";
        this.previousWholeHiddenIndices.clear();
        if (this.globalReprs.size > 0) {
            await Promise.all(Array.from(this.globalReprs).map(ref => this.removeStateObject(ref)));
            this.globalReprs.clear();
        }
    }

    async clearShapesByTag(tag?: string) {
        if (!tag) {
            if (this.tagIndex.size > 0) {
                const allRefs = Array.from(this.tagIndex.values()).flatMap(set => Array.from(set));
                await Promise.all(allRefs.map(ref => this.removeStateObject(ref)));
                this.tagIndex.clear();
            }
            return;
        }
        const refs = this.tagIndex.get(this.taggedKey("shape", tag));
        if (!refs || refs.size === 0) return;
        await Promise.all(Array.from(refs).map(ref => this.removeStateObject(ref)));
        this.tagIndex.delete(this.taggedKey("shape", tag));
    }

    private async handleShowHideGlobal(hide: boolean, target: "whole" | "all" = "whole") {
        if (target === "whole") {
            this.requestedGlobalHidden = hide;
        }
        if (!this.callbacks.getStructure()) {
            this.pendingGlobalOps.push({ hide, target });
            return;
        }
        const refs: StateTransform.Ref[] = [];
        const baselineRefs: StateTransform.Ref[] = [];
        const hierarchy = this.plugin.managers.structure.hierarchy.current;
        const structures = hierarchy?.structures ?? [];

        const regionReprRefs = new Set<string>();
        const hiddenRegionReprRefs = new Set<string>();
        this.regionIndex.forEach(entry => entry.representations.forEach(ref => {
            regionReprRefs.add(ref as any);
            if (entry.hidden || !entry.enabled) hiddenRegionReprRefs.add(ref as any);
        }));

        if (target === "whole") {
            this.globalReprs.forEach(ref => {
                refs.push(ref);
                baselineRefs.push(ref);
            });
            structures.forEach(s => {
                (s.components ?? []).forEach(c =>
                    (c.representations ?? []).forEach(r => {
                        if (!regionReprRefs.has(r.cell.transform.ref)) {
                            refs.push(r.cell.transform.ref);
                            baselineRefs.push(r.cell.transform.ref);
                        }
                    })
                );
            });
            if (refs.length === 0) {
                await this.ensureDefaultGlobalRepresentation();
                this.globalReprs.forEach(ref => {
                    refs.push(ref);
                    baselineRefs.push(ref);
                });
            }
        } else {
            structures.forEach(s => {
                (s.components ?? []).forEach(c => (c.representations ?? []).forEach(r => {
                    if (hiddenRegionReprRefs.has(r.cell.transform.ref)) return;
                    refs.push(r.cell.transform.ref);
                }));
            });
            this.globalReprs.forEach(ref => refs.push(ref));
            this.tagIndex.forEach(set => set.forEach(ref => refs.push(ref)));
            
            this.globalReprs.forEach(ref => baselineRefs.push(ref));
            structures.forEach(s => {
                (s.components ?? []).forEach(c =>
                    (c.representations ?? []).forEach(r => {
                        if (!regionReprRefs.has(r.cell.transform.ref)) baselineRefs.push(r.cell.transform.ref);
                    })
                );
            });
        }

        if (refs.length === 0) return;
        refs.forEach(ref => setSubtreeVisibility(this.plugin.state.data, ref, hide));

        if (target === "all" && !hide && this.requestedGlobalHidden) {
            if (baselineRefs.length === 0) {
                await this.ensureDefaultGlobalRepresentation();
                this.globalReprs.forEach(ref => baselineRefs.push(ref));
            }
            if (baselineRefs.length) {
                baselineRefs.forEach(ref => setSubtreeVisibility(this.plugin.state.data, ref, true));
            } else {
                this.pendingGlobalOps.push({ hide: true, target: "whole" });
            }
        }
    }

    private async toggleRegionVisibility(tag: string | undefined, hide: boolean) {
        const regionTag = tag ?? "region";
        const entry = this.regionIndex.get(regionTag);
        if (!entry) return;
        if (this.showOnlyRegionTag && (!hide || regionTag === this.showOnlyRegionTag)) {
            this.showOnlyRegionTag = undefined;
        }
        entry.hidden = hide;
        entry.representations.forEach(ref => setSubtreeVisibility(this.plugin.state.data, ref, hide || !entry.enabled));
        await this.applyComposedTransparency();
    }

    private async toggleLayerVisibility(tag: string | undefined, hide: boolean, kind: string) {
        const layerTag = tag ?? "layer";
        const key = this.taggedKey(kind, layerTag);
        const managedKind = this.layerMeta.get(key)?.kind ?? kind;
        if ((managedKind === "annotation" || managedKind === "measurement") && this.callbacks.setManagedLayerVisibility) {
            const handled = await this.callbacks.setManagedLayerVisibility(layerTag, managedKind, !hide);
            if (handled) {
                this.pendingLayerVisibility.delete(key);
                return;
            }
        }
        const refs = this.tagIndex.get(key);
        if (!refs || refs.size === 0) {
            this.pendingLayerVisibility.set(key, hide);
            return;
        }
        this.pendingLayerVisibility.delete(key);
        refs.forEach(ref => setSubtreeVisibility(this.plugin.state.data, ref, hide));
    }

    private async ensureDefaultGlobalRepresentation() {
        const structureRef = this.callbacks.getLoadedStructure()?.structure;
        // A requested preset may intentionally produce zero representations.
        if (!structureRef || this.globalReprs.size > 0 || this.lastWholeRepresentation) return;
        try {
            const refs = await this.applyRepresentationPreset(structureRef, "auto", {});
            refs.forEach(ref => this.globalReprs.add(ref));

            if (this.globalReprs.size === 0) {
                const repr = await this.plugin.builders.structure.representation.addRepresentation(
                    structureRef as any,
                    { type: "cartoon" as any },
                    { tag: "global" }
                );
                if (repr?.ref) this.globalReprs.add(repr.ref);
            }
            if (this.requestedGlobalHidden) {
                this.globalReprs.forEach(ref => setSubtreeVisibility(this.plugin.state.data, ref, true));
            }
        } catch (err) {
            console.warn("[MolSysViewer] default global representation failed", err);
        }
    }

    private async repaintInheritedRegions() {
        const inherited = Array.from(this.regionIndex.entries())
            .filter(([, entry]) => entry.representationState === "inherit");
        for (const [tag, entry] of inherited) {
            await this.setRegionRepresentation({
                op: "set_region_representation",
                tag,
                representation: "inherit",
                params: entry.params,
            });
        }
    }

    private collectBaselineGlobalRepresentationRefs(): StateTransform.Ref[] {
        const refs = new Set<StateTransform.Ref>();
        const hierarchy = this.plugin.managers.structure.hierarchy.current;
        const structures = hierarchy?.structures ?? [];

        const regionReprRefs = new Set<string>();
        this.regionIndex.forEach(entry => entry.representations.forEach(ref => {
            regionReprRefs.add(ref as any);
        }));

        this.globalReprs.forEach(ref => refs.add(ref));
        structures.forEach(s => {
            (s.components ?? []).forEach(c =>
                (c.representations ?? []).forEach(r => {
                    const ref = r.cell.transform.ref;
                    if (!regionReprRefs.has(ref)) refs.add(ref);
                })
            );
        });

        return Array.from(refs);
    }

    /**
     * Forget the whole's representations, before a load replaces the structure.
     *
     * `LoaderHandlers` calls this on all four load paths and it used to be wired
     * to a no-op whose comment admitted the question was never settled
     * (`/* handled by state via events usually, but direct call needed? *\/`).
     * It was not: measured across two loads, `globalReprs` kept a ref whose cell
     * no longer existed, and that has two consequences, the second worse than the
     * first.
     *
     * `setSubtreeVisibility` walks the state tree from the ref it is given and
     * throws on one that is gone — `TypeError: Cannot read properties of
     * undefined (reading 'ref')` — so showing or hiding the whole after a second
     * load crashed.
     *
     * And `captureInitialGlobalRepresentations` below adopts the loader preset's
     * representations **only when the set is empty**. A single dead ref therefore
     * kept it permanently non-empty, so the *new* structure's representations
     * were never adopted at all and every read of `globalReprs` went on
     * describing a structure that had been destroyed.
     *
     * Clearing is enough: the load replaces the structure and Mol\* removes its
     * descendants with it. Removing the objects here as well would be redundant
     * surgery in the middle of a load, for cells that are about to go anyway.
     */
    async clearGlobalRepresentations(): Promise<void> {
        this.globalReprs.clear();
        this.lastWholeRepresentation = null;
    }

    private captureInitialGlobalRepresentations() {
        if (this.globalReprs.size > 0) return;
        const refs = this.collectBaselineGlobalRepresentationRefs();
        refs.forEach(ref => this.globalReprs.add(ref));
    }

    private buildSelectionFromAtomIndices(structure: Structure, atomIndices: number[]) {
        if (!Array.isArray(atomIndices) || atomIndices.length === 0) return void 0;
        const selectionBuilder = StructureSelection.LinearBuilder(structure);
        const set = new Set(atomIndices);
        let added = false;

        for (const unit of structure.units) {
            if (!Unit.isAtomic(unit)) continue;
            const elements = unit.elements;
            const elementCount = OrderedSet.size(elements);
            if (elementCount === 0) continue;

            const matched: number[] = [];
            for (let ordinal = 0; ordinal < elementCount; ordinal++) {
                const elementIndex = OrderedSet.getAt(elements, ordinal);
                if (set.has(sourceAtomIndex(unit.model, elementIndex))) matched.push(elementIndex);
            }
            if (matched.length === 0) continue;
            added = true;
            matched.sort((a, b) => a - b);

            const subset =
                matched.length === elementCount
                    ? elements
                    : (SortedArray.ofSortedArray(matched) as StructureElement.Set);
            const childUnit = unit.getChild(subset);
            const subStructure = Structure.create([childUnit], { parent: structure });
            selectionBuilder.add(subStructure);
        }

        return added ? selectionBuilder.getSelection() : void 0;
    }

    private collectRefsFromPreset(result?: { representations?: { [name: string]: StateObjectSelector | undefined } }) {
        const refs: StateTransform.Ref[] = [];
        if (!result?.representations) return refs;
        Object.values(result.representations).forEach(sel => {
            if (sel?.ref) refs.push(sel.ref);
        });
        return refs;
    }

    private async applyAlphaToRepresentations(refs: StateTransform.Ref[], alpha: number) {
        if (refs.length === 0) return;
        const update = this.plugin.state.data.build();
        for (const ref of refs) {
            update.to(ref).update(
                StateTransforms.Representation.StructureRepresentation3D,
                (params: any) => {
                    params.type.params.alpha = alpha;
                },
            );
        }
        await update.commit({ doNotUpdateCurrent: true });
    }

    private async removeStateObject(ref?: StateObjectRef) {
        const resolvedRef = StateObjectRef.resolveRef(ref);
        if (!resolvedRef) return;
        if (!this.plugin.state.data.cells.has(resolvedRef)) return;
        await PluginCommands.State.RemoveObject(this.plugin, {
            state: this.plugin.state.data,
            ref: resolvedRef,
            removeParentGhosts: true,
        });
    }

    // ── Per-atom color mapping ─────────────────────────────────────────────

    async setAtomColors(msg: SetAtomColorsMessage) {
        const atomIndices = Array.isArray(msg.atom_indices) ? msg.atom_indices : [];
        const colorInts = Array.isArray(msg.colors) ? msg.colors : [];
        const replace = msg.replace !== false;
        perAtomColors(this.plugin).set(atomIndices, colorInts, replace);
        await this._applyPerAtomColorTheme();
    }

    async clearAtomColors(msg: ClearAtomColorsMessage) {
        const atomIndices = Array.isArray(msg.atom_indices) ? msg.atom_indices : undefined;
        perAtomColors(this.plugin).clear(atomIndices);
        await this._applyPerAtomColorTheme();
    }

    private perAtomThemeParamsFromCurrent(colorTheme: any) {
        const current = colorTheme?.name && colorTheme.name !== MsvPerAtomColorThemeName
            ? { name: colorTheme.name, params: colorTheme.params ?? {} }
            : colorTheme?.params?.base;
        return {
            name: MsvPerAtomColorThemeName,
            params: {
                revision: perAtomColors(this.plugin).revision,
                base: current ?? { name: "element-symbol", params: {} },
            },
        };
    }

    private restoreBaseThemeParamsFromCurrent(colorTheme: any) {
        if (colorTheme?.name === MsvPerAtomColorThemeName) {
            return colorTheme.params?.base ?? { name: "element-symbol", params: {} };
        }
        return colorTheme ?? { name: "element-symbol", params: {} };
    }

    private currentManagedRepresentationRefs(): StateTransform.Ref[] {
        const refs = new Set<StateTransform.Ref>();
        this.currentGlobalRepresentationRefs().forEach(ref => refs.add(ref));
        this.regionIndex.forEach(entry => entry.representations.forEach(ref => {
            const resolved = StateObjectRef.resolveRef(ref);
            if (resolved && this.plugin.state.data.cells.has(resolved)) refs.add(resolved);
        }));
        const hierarchy = this.plugin.managers.structure.hierarchy.current;
        for (const structure of hierarchy?.structures ?? []) {
            for (const component of structure.components ?? []) {
                for (const representation of component.representations ?? []) {
                    const ref = representation.cell.transform.ref;
                    if (ref && this.plugin.state.data.cells.has(ref)) refs.add(ref);
                }
            }
        }
        return [...refs];
    }

    private async updateManagedRepresentationColorThemes(hasColors: boolean) {
        const refs = this.currentManagedRepresentationRefs();
        if (refs.length === 0) return;
        const update = this.plugin.state.data.build();
        for (const ref of refs) {
            update.to(ref).update(
                StateTransforms.Representation.StructureRepresentation3D,
                (params: any) => {
                    params.colorTheme = hasColors
                        ? this.perAtomThemeParamsFromCurrent(params.colorTheme)
                        : this.restoreBaseThemeParamsFromCurrent(params.colorTheme);
                },
            );
        }
        await update.commit({ doNotUpdateCurrent: true });
    }

    private async _applyPerAtomColorTheme() {
        const hasColors = perAtomColors(this.plugin).size > 0;
        await this.updateManagedRepresentationColorThemes(hasColors);
    }
}

function structureOverlapsWithAtomIndices(structure: any, regionAtomSet: Set<number>): boolean {
    if (!structure || !structure.units) return false;
    for (const unit of structure.units) {
        if (unit.kind !== 0) continue; // atomic unit
        const elements = unit.elements;
        const count = OrderedSet.size(elements);
        for (let i = 0; i < count; i++) {
            if (regionAtomSet.has(OrderedSet.getAt(elements, i))) {
                return true;
            }
        }
    }
    return false;
}
