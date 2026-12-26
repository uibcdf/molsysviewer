import { sourceAtomIndex, sourceGroupIndex, sourceChainId, sourceChainIndex } from "../plugin/atom-indices";
import type { MolSysSourceData } from "../plugin/structure";
import type { Model } from "molstar/lib/mol-model/structure/model";
import type { ChainIndex } from "molstar/lib/mol-model/structure/model/indexing";
import { Structure, StructureElement, Unit } from "molstar/lib/mol-model/structure";
import { Loci } from "molstar/lib/mol-model/loci";
import { OrderedSet } from "molstar/lib/mol-data/int/ordered-set";
import { SortedArray } from "molstar/lib/mol-data/int/sorted-array";
import { Shape, ShapeGroup } from "molstar/lib/mol-model/shape";
import { indexedEdgePick, type EdgeOrigin, type IndexedEdgePick } from "../shapes/indexed-edge";

export const pickingLevels = ["group", "atom", "chain", "entity"] as const;
export type PickingLevel = typeof pickingLevels[number];

export type ActiveSelectionItem = {
    source_kind: "element";
    element_level: PickingLevel;
    atom_indices: number[];
    group_indices: number[];
    component_indices?: number[];
    chain_indices: number[];
    molecule_indices?: number[];
    entity_indices: number[];
    group_name?: string;
    group_id?: number | string;
    component_name?: string;
    chain_name?: string;
    chain_id?: string;
    molecule_name?: string;
    entity_name?: string;
    available_scopes?: ContextScopeAvailability;
} | {
    source_kind: "annotation";
    annotation_kind: "label";
    atom_indices: number[];
    group_indices: number[];
    component_indices?: number[];
    chain_indices: number[];
    molecule_indices?: number[];
    entity_indices: number[];
    tag?: string;
    text?: string;
    shape_groups?: { ids: number[]; instance: number }[];
} | ({
    source_kind: "shape";
    scene_kind?: "shape" | "measurement" | "interaction";
    shape_kind: string;
    shape_name?: string;
    tag?: string;
    atom_indices: number[];
    group_indices: number[];
    component_indices?: number[];
    chain_indices: number[];
    molecule_indices?: number[];
    entity_indices: number[];
    entity_ref?: unknown;
    shape_groups?: { ids: number[]; instance: number }[];
} & Partial<EdgeOrigin>);

/**
 * The `"element"` variant of {@link ActiveSelectionItem}. The group strip/panel
 * builders only ever produce element items, so the `*_name` fields are
 * legitimately accessible on their results.
 */
export type GroupSelectionItem = Extract<ActiveSelectionItem, { source_kind: "element" }>;
export type SelectionModifiers = { shift: boolean; alt: boolean; rangeStart?: GroupSelectionItem };

/** Inclusive sequence interval in source hierarchy order, including for a reverse gesture. */
export function groupRange(items: GroupSelectionItem[], start: GroupSelectionItem, end: GroupSelectionItem): GroupSelectionItem[] {
    if (start.chain_indices.length !== 1 || end.chain_indices.length !== 1 ||
        start.group_indices.length !== 1 || end.group_indices.length !== 1 ||
        start.chain_indices[0] !== end.chain_indices[0]) return [];
    const chain = start.chain_indices[0];
    const groups = items.filter(item => item.chain_indices.length === 1 && item.chain_indices[0] === chain);
    const first = groups.findIndex(item => item.group_indices[0] === start.group_indices[0]);
    const last = groups.findIndex(item => item.group_indices[0] === end.group_indices[0]);
    if (first < 0 || last < 0) return [];
    const range = groups.slice(Math.min(first, last), Math.max(first, last) + 1);
    if (range.some(item => item.available_scopes?.group === false)) return [];
    // A rendering fallback can put several chainless molecules in the same row.
    // Only extend through unassigned groups within a single molecule and component.
    if (range.some(item => item.available_scopes?.chain === false)) {
        const molecule = range[0].molecule_indices?.[0];
        const component = range[0].component_indices?.[0];
        if (!validIndex(molecule) || !validIndex(component) || range.some(item =>
            item.available_scopes?.chain !== false ||
            item.molecule_indices?.length !== 1 || item.molecule_indices[0] !== molecule ||
            item.component_indices?.length !== 1 || item.component_indices[0] !== component
        )) return [];
    }
    return range;
}

export type ContextScopeAvailability = { group?: boolean; chain?: boolean };
const scopeMembershipCache = new WeakMap<object, { group?: "all" | Set<number>; chain?: "all" | Set<number> }>();

function missingScopes(data: MolSysSourceData) {
    let missing = scopeMembershipCache.get(data);
    if (!missing) {
        missing = {};
        for (const level of ["group", "chain"] as const) {
            const values = data.unassigned_scope_atoms?.[level];
            if (values === "all") missing[level] = "all";
            else if (Array.isArray(values)) missing[level] = new Set(values);
        }
        scopeMembershipCache.set(data, missing);
    }
    return missing;
}

/** Resolve native scope availability without treating Mol* labels as membership. */
export function getContextScopeAvailability(structure: Structure, atomIndices: number[]): ContextScopeAvailability {
    const model = structure.units.find(unit => unit.kind === 0)?.model;
    if (model?.sourceData?.kind !== "mol-viewer:molsysmt") return {};
    const missing = missingScopes(model.sourceData.data as MolSysSourceData);
    const available: ContextScopeAvailability = {};
    for (const level of ["group", "chain"] as const) {
        const unassigned = missing[level];
        if (unassigned !== undefined) available[level] = unassigned !== "all" && atomIndices.some(atom => !unassigned.has(atom));
    }
    return available;
}

export type ActiveSelectionPayload = {
    event: "interaction_active_selection_changed";
    source_kind: "empty" | "element" | "annotation" | "shape" | "mixed";
    target_level: "none" | "annotation" | "shape" | "mixed";
    element_level: "none" | PickingLevel | "mixed";
    items: ActiveSelectionItem[];
    atom_indices: number[];
    group_indices: number[];
    component_indices: number[];
    chain_indices: number[];
    molecule_indices: number[];
    entity_indices: number[];
    count_atoms: number;
    count_groups: number;
    count_shapes: number;
    count_annotations: number;
};

export type ActiveSelectionSetOperation = "replace" | "add" | "subtract" | "intersect";

function validIndex(value: unknown): value is number {
    return typeof value === "number" && Number.isSafeInteger(value) && value >= 0;
}

function entityIndices(model: Model, atoms: number[], chain: ChainIndex): number[] {
    const indices = model.sourceData?.kind === "mol-viewer:molsysmt"
        ? (model.sourceData.data as MolSysSourceData).entity_index : undefined;
    if (indices) return [...new Set(atoms.map(atom => indices[atom]).filter(validIndex))];
    return [model.atomicHierarchy.index.getEntityFromChain(chain)];
}

/** One item per picked chain or entity, including all its atoms in the loaded
 * model. A bond or coarse representation has to identify a single owner. */
function hierarchyPick(loci: StructureElement.Loci, level: "chain" | "entity"): GroupSelectionItem | undefined {
    const model = loci.elements[0]?.unit.model;
    if (!model) return;
    const data = model.sourceData?.kind === "mol-viewer:molsysmt"
        ? model.sourceData.data as MolSysSourceData : undefined;
    const missing = data && missingScopes(data);
    const hierarchy = model.atomicHierarchy;
    const count = hierarchy.atoms._rowCount;
    const chainOf = (atom: number) => {
        if (!data) return hierarchy.chainAtomSegments.index[atom];
        if (missing?.chain === "all" || missing?.chain?.has(atom)) return;
        return data.chain_index?.[atom];
    };
    const entityOf = (atom: number) => data ? data.entity_index?.[atom]
        : hierarchy.index.getEntityFromChain(hierarchy.chainAtomSegments.index[atom]);
    const ownerOf = level === "chain" ? chainOf : entityOf;
    if (data && (level === "chain" ? data.chain_index : data.entity_index)?.length !== count) return;
    let owner: number | undefined;
    for (const { unit, indices } of loci.elements) {
        if (unit.kind !== 0 || unit.model !== model) return;
        for (let i = 0; i < OrderedSet.size(indices); i++) {
            const atom = sourceAtomIndex(model, unit.elements[OrderedSet.getAt(indices, i)]);
            const index = ownerOf(atom);
            if (!validIndex(index) || (owner !== undefined && owner !== index)) return;
            owner = index;
        }
    }
    if (owner === undefined) return;
    const atoms: number[] = [];
    const groups = new Set<number>(), chains = new Set<number>(), entities = new Set<number>();
    const molecules = new Set<number>(), components = new Set<number>();
    // A single pass on the source axis also keeps noncontiguous members in
    // source order and avoids one full structure scan per selected residue.
    for (let atom = 0; atom < count; atom++) {
        if (ownerOf(atom) !== owner) continue;
        atoms.push(atom);
        const chain = chainOf(atom), entity = entityOf(atom);
        const group = data ? data.residue_index?.[atom] : hierarchy.residueAtomSegments.index[atom];
        if (validIndex(group) && missing?.group !== "all" && !missing?.group?.has(atom)) groups.add(group);
        if (validIndex(chain)) chains.add(chain);
        if (validIndex(entity)) entities.add(entity);
        const molecule = data?.molecule_id?.[atom], component = data?.component_id?.[atom];
        if (validIndex(molecule)) molecules.add(molecule);
        if (validIndex(component)) components.add(component);
    }
    return {
        source_kind: "element", element_level: level, atom_indices: atoms,
        group_indices: [...groups], chain_indices: [...chains], entity_indices: [...entities],
        molecule_indices: [...molecules], component_indices: [...components],
    };
}

export function buildGroupItemsFromStructure(structure: Structure): GroupSelectionItem[] {
    // Find the first atomic unit to access the shared model/hierarchy.
    const firstAtomicUnit = structure.units.find((unit) => unit.kind === 0);
    if (!firstAtomicUnit) return [];

    const model = firstAtomicUnit.model;
    const hierarchy = model.atomicHierarchy;
    let atomSite: any = undefined;

    if (model?.sourceData?.kind === "mmCIF") {
        atomSite = (model.sourceData.data as any).db?.atom_site;
    } else if (model?.sourceData?.kind === "mol-viewer:molsysmt") {
        atomSite = model.sourceData.data;
    }

    const residueOffsets = hierarchy.residueAtomSegments.offsets;
    const chainIndexByAtom = hierarchy.chainAtomSegments.index;
    const atoms = hierarchy.atoms;
    const residues = hierarchy.residues;
    const chains = hierarchy.chains;
    const items: GroupSelectionItem[] = [];

    // Safe access to custom hierarchy columns
    const molIdCol = (atomSite as any)?.molsys_molecule_id || (atomSite as any)?.molecule_id;
    const molNameCol = (atomSite as any)?.molsys_molecule_name || (atomSite as any)?.molecule_name;
    const compIdCol = (atomSite as any)?.molsys_component_id || (atomSite as any)?.component_id;
    const compNameCol = (atomSite as any)?.molsys_component_name || (atomSite as any)?.component_name;

    // Collect the set of atom indices that actually appear in the structure
    // (spanning ALL atomic units, not just the first chain).
    const presentAtoms = new Set<number>();
    for (const unit of structure.units) {
        if (unit.kind !== 0) continue; // skip non-atomic units
        const elements = unit.elements;
        const count = OrderedSet.size(elements);
        for (let i = 0; i < count; i++) {
            presentAtoms.add(OrderedSet.getAt(elements, i));
        }
    }

    for (let groupIndex = 0; groupIndex < residueOffsets.length - 1; groupIndex++) {
        const start = residueOffsets[groupIndex];
        const end = residueOffsets[groupIndex + 1];
        if (end <= start) continue;

        // Skip groups whose atoms are not present in this structure (e.g., deleted residues).
        if (!presentAtoms.has(start)) continue;

        const atomIndices: number[] = [];
        for (let atomIndex = start; atomIndex < end; atomIndex++) {
            atomIndices.push(sourceAtomIndex(model, atomIndex));
        }
        const chainIndex = chainIndexByAtom[start];
        const compId = atoms.label_comp_id.value(start);
        const authSeqId = residues.auth_seq_id.value(groupIndex);
        const chainName = chains.label_asym_id.value(chainIndex);
        const chainId = sourceChainId(model, chainIndex);
        const entityName = chains.label_entity_id.value(chainIndex);

        const getValue = (col: any, idx: number) => {
            if (!col) return undefined;
            if (typeof col.value === "function") return col.value(idx);
            return col[idx];
        };

        const molId = getValue(molIdCol, sourceAtomIndex(model, start));
        const molName = getValue(molNameCol, sourceAtomIndex(model, start));
        const compIndex = getValue(compIdCol, sourceAtomIndex(model, start));
        const compName = getValue(compNameCol, sourceAtomIndex(model, start));

        const item: GroupSelectionItem = {
            source_kind: "element",
            element_level: "group",
            atom_indices: atomIndices,
            group_indices: [sourceGroupIndex(model, groupIndex)],
            chain_indices: [sourceChainIndex(model, chainIndex)],
            entity_indices: entityIndices(model, atomIndices, chainIndex),
            group_name: `${compId} ${authSeqId}`,
            group_id: authSeqId,
            chain_name: chainName,
            ...(chainId ? { chain_id: chainId } : {}),
            entity_name: entityName,
            available_scopes: getContextScopeAvailability(structure, atomIndices),
        };
        if (typeof compIndex === "number" && Number.isFinite(compIndex)) item.component_indices = [compIndex];
        if (typeof compName === "string" && compName.trim()) item.component_name = compName;
        if (typeof molId === "number" && Number.isFinite(molId)) item.molecule_indices = [molId];
        if (typeof molName === "string" && molName.trim()) item.molecule_name = molName;
        items.push(item);
    }

    return items;
}

function normalizeToElementLoci(rawLoci: any): any {
    if (StructureElement.Loci.is(rawLoci)) return rawLoci;
    try {
        return Loci.normalize(rawLoci, "element", true);
    } catch {
        return rawLoci;
    }
}

/** A molecular hit resolves to one atom only when its geometry identifies one. */
export function resolveAtomPick(rawLoci: Loci): StructureElement.Loci | undefined {
    const loci = normalizeToElementLoci(rawLoci);
    if (StructureElement.Loci.is(loci) && StructureElement.Loci.size(loci) === 1
        && loci.elements.every(element => Unit.isAtomic(element.unit))) return loci;
}

export function lociToGroupItems(rawLoci: any, restrictToAtomIndices?: Set<number>, level: "atom" | "group" = "group"): GroupSelectionItem[] {
    const loci = normalizeToElementLoci(rawLoci);
    if (!StructureElement.Loci.is(loci)) return [];

    const items: GroupSelectionItem[] = [];
    const seen = new Set<string>();

    for (const lociElement of loci.elements) {
        const unit = lociElement.unit;
        const model = unit.model;
        const hierarchy = model?.atomicHierarchy;
        const modelIndex = hierarchy?.index;
        let atomSite: any = undefined;
        
        if (model?.sourceData?.kind === "mmCIF") {
            atomSite = (model.sourceData.data as any).db?.atom_site;
        } else if (model?.sourceData?.kind === "mol-viewer:molsysmt") {
            atomSite = model.sourceData.data;
        }


        if (!hierarchy || !modelIndex) continue;
        const residueIndexByAtom = hierarchy.residueAtomSegments.index;
        const residueOffsets = hierarchy.residueAtomSegments.offsets;
        const chainIndexByAtom = hierarchy.chainAtomSegments.index;
        const atoms = hierarchy.atoms;
        const residues = hierarchy.residues;
        const chains = hierarchy.chains;

        // Safe access to custom hierarchy columns
        const molIdCol = (atomSite as any)?.molsys_molecule_id || (atomSite as any)?.molecule_id;
        const molNameCol = (atomSite as any)?.molsys_molecule_name || (atomSite as any)?.molecule_name;
        const compIdCol = (atomSite as any)?.molsys_component_id || (atomSite as any)?.component_id;
        const compNameCol = (atomSite as any)?.molsys_component_name || (atomSite as any)?.component_name;

        const size = OrderedSet.size(lociElement.indices);
        for (let i = 0; i < size; i++) {
            const unitIndex = OrderedSet.getAt(lociElement.indices, i);
            const atomIndex = unit.elements[unitIndex];
            const groupIndex = residueIndexByAtom[atomIndex];
            const chainIndex = chainIndexByAtom[atomIndex];
            const key = `${model.id}:${chainIndex}:${level === "atom" ? atomIndex : groupIndex}`;
            if (seen.has(key)) continue;
            seen.add(key);

            const atomIndices: number[] = [];
            const start = level === "atom" ? atomIndex : residueOffsets[groupIndex];
            const end = level === "atom" ? atomIndex + 1 : residueOffsets[groupIndex + 1];
            for (let j = start; j < end; j++) {
                const source = sourceAtomIndex(model, j);
                if (!restrictToAtomIndices || restrictToAtomIndices.has(source)) {
                    atomIndices.push(source);
                }
            }

            const firstAtom = residueOffsets[groupIndex];
            const compId = atoms.label_comp_id.value(firstAtom);
            const authSeqId = residues.auth_seq_id.value(groupIndex);
            const chainName = chains.label_asym_id.value(chainIndex);
            const chainId = sourceChainId(model, chainIndex);
            const entityName = chains.label_entity_id.value(chainIndex);
            const groupName = `${compId} ${authSeqId}`;

            const getValue = (col: any, idx: number) => {
                if (!col) return undefined;
                if (typeof col.value === "function") return col.value(idx);
                return col[idx];
            };

            const molId = getValue(molIdCol, sourceAtomIndex(model, atomIndex));
            const molName = getValue(molNameCol, sourceAtomIndex(model, atomIndex));
            const compIndex = getValue(compIdCol, sourceAtomIndex(model, atomIndex));
            const compName = getValue(compNameCol, sourceAtomIndex(model, atomIndex));

            const item: GroupSelectionItem = {
                source_kind: "element",
                element_level: level,
                atom_indices: atomIndices,
                group_indices: [sourceGroupIndex(model, groupIndex)],
                chain_indices: [sourceChainIndex(model, chainIndex)],
                entity_indices: entityIndices(model, atomIndices, chainIndex),
                group_name: groupName,
                group_id: authSeqId,
                chain_name: chainName,
                ...(chainId ? { chain_id: chainId } : {}),
                entity_name: entityName,
            };
            if (typeof compIndex === "number" && Number.isFinite(compIndex)) item.component_indices = [compIndex];
            if (typeof compName === "string" && compName.trim()) item.component_name = compName;
            if (typeof molId === "number" && Number.isFinite(molId)) item.molecule_indices = [molId];
            if (typeof molName === "string" && molName.trim()) item.molecule_name = molName;
            items.push(item);
        }
    }

    return items;
}

function arrayOfNumbers(value: unknown): number[] {
    return Array.isArray(value)
        ? value.map((item) => (typeof item === "number" ? Math.trunc(item) : Number(item))).filter((item) => Number.isFinite(item))
        : [];
}

function lociToShapeItems(rawLoci: any): ActiveSelectionItem[] {
    const shape = ShapeGroup.isLoci(rawLoci) ? rawLoci.shape : Shape.isLoci(rawLoci) ? rawLoci.shape : null;
    if (!shape) return [];
    const data = (shape.sourceData ?? {}) as Record<string, unknown>;

    let shapeName = shape.name;
    // Default to the whole-shape atoms; narrow to the picked group's own atoms when
    // the shape exposes them (face -> its 3, edge -> 2, tetra -> 4) so clicking a
    // sub-element selects only that simplex, not the entire shape.
    let atomIndices = arrayOfNumbers(data.atom_indices);
    let entityRef: unknown = undefined;
    let edge: IndexedEdgePick | undefined;
    if (ShapeGroup.isLoci(rawLoci) && rawLoci.groups.length > 0) {
        try {
            const groupIdx = OrderedSet.getAt(rawLoci.groups[0].ids, 0);
            edge = indexedEdgePick(data, groupIdx);
            if (typeof shape.getLabel === "function") {
                shapeName = shape.getLabel(groupIdx, 0);
            }
            const perGroup = (data as any).__groupAtoms;
            if (Array.isArray(perGroup) && Array.isArray(perGroup[groupIdx])) {
                atomIndices = arrayOfNumbers(perGroup[groupIdx]);
            }
            const perGroupEntityRefs = (data as any).__groupEntityRefs;
            if (Array.isArray(perGroupEntityRefs) && perGroupEntityRefs[groupIdx] !== undefined) {
                entityRef = perGroupEntityRefs[groupIdx];
            } else if (Array.isArray((data as any).entity_refs) && (data as any).entity_refs[groupIdx] !== undefined) {
                entityRef = (data as any).entity_refs[groupIdx];
            }
        } catch (e) {
            console.warn("[MolSysViewer] Error getting shape group label:", e);
        }
    }

    const item: any = {
        source_kind: "shape",
        shape_kind: typeof data.kind === "string" ? data.kind : shape.name,
        shape_name: shapeName,
        tag: typeof data.tag === "string" ? data.tag : undefined,
        atom_indices: atomIndices,
        group_indices: arrayOfNumbers(data.group_indices),
        chain_indices: arrayOfNumbers(data.chain_indices),
        entity_indices: arrayOfNumbers(data.entity_indices),
        ...(entityRef !== undefined ? { entity_ref: entityRef } : {}),
        ...edge,
        ...(ShapeGroup.isLoci(rawLoci) ? { shape_groups: rawLoci.groups.map(group => ({
            ids: Array.from(OrderedSet.toArray(group.ids)), instance: group.instance,
        })) } : {}),
    };
    // Keep the picked loci alongside the item for persistent shape-group
    // highlighting (consumed by syncVisualSelection). Non-enumerable so it does
    // not leak into the JSON payload sent to Python.
    if (rawLoci) {
        Object.defineProperty(item, "_loci", { value: rawLoci, enumerable: false, configurable: true });
    }
    return [item];
}

function emptyPayload(): ActiveSelectionPayload {
    return {
        event: "interaction_active_selection_changed",
        source_kind: "empty",
        element_level: "none",
        target_level: "none",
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
}

function signature(item: ActiveSelectionItem): string {
    if (item.source_kind === "annotation") {
        return `${item.source_kind}:${item.annotation_kind}:${item.tag ?? ""}:${item.group_indices.join(",")}:${item.chain_indices.join(",")}`;
    }
    if (item.source_kind === "shape") {
        if (item.shape_kind === "pharmacophore" && typeof item.entity_ref === "string") {
            return JSON.stringify(["pharmacophore", item.tag, item.entity_ref]);
        }
        return `${item.source_kind}:${item.scene_kind ?? "shape"}:${item.tag ?? ""}:${item.shape_name ?? item.shape_kind}`;
    }
    if (item.element_level === "atom") return `atom:${item.atom_indices.join(",")}`;
    if (item.element_level === "chain") return `chain:${item.chain_indices.join(",")}`;
    if (item.element_level === "entity") return `entity:${item.entity_indices.join(",")}`;
    return `${item.source_kind}:${item.element_level}:${item.group_indices.join(",")}:${item.chain_indices.join(",")}`;
}

function appendUnique(target: number[], seen: Set<number>, values: number[] | undefined) {
    if (!Array.isArray(values)) return;
    for (const value of values) {
        if (seen.has(value)) continue;
        seen.add(value);
        target.push(value);
    }
}

function buildPayload(items: ActiveSelectionItem[]): ActiveSelectionPayload {
    if (items.length === 0) return emptyPayload();

    const sourceKinds = new Set(items.map((item) => item.source_kind));
    const sourceKind = sourceKinds.size > 1 ? "mixed" : items[0].source_kind;
    const levels = new Set(items.flatMap(item => item.source_kind === "element" ? [item.element_level] : []));

    const atomIndices: number[] = [];
    const groupIndices: number[] = [];
    const componentIndices: number[] = [];
    const chainIndices: number[] = [];
    const moleculeIndices: number[] = [];
    const entityIndices: number[] = [];
    const seenAtoms = new Set<number>();
    const seenGroups = new Set<number>();
    const seenComponents = new Set<number>();
    const seenChains = new Set<number>();
    const seenMolecules = new Set<number>();
    const seenEntities = new Set<number>();

    for (const item of items) {
        appendUnique(atomIndices, seenAtoms, item.atom_indices);
        appendUnique(groupIndices, seenGroups, item.group_indices);
        appendUnique(componentIndices, seenComponents, item.component_indices);
        appendUnique(chainIndices, seenChains, item.chain_indices);
        appendUnique(moleculeIndices, seenMolecules, item.molecule_indices);
        appendUnique(entityIndices, seenEntities, item.entity_indices);
    }

    return {
        event: "interaction_active_selection_changed",
        source_kind: sourceKind,
        element_level: levels.size > 1 ? "mixed" : levels.values().next().value ?? "none",
        target_level:
            sourceKind === "annotation"
                ? "annotation"
                : sourceKind === "shape"
                    ? "shape"
                    : sourceKind === "mixed"
                        ? "mixed"
                        : "none",
        items,
        atom_indices: atomIndices,
        group_indices: groupIndices,
        component_indices: componentIndices,
        chain_indices: chainIndices,
        molecule_indices: moleculeIndices,
        entity_indices: entityIndices,
        count_atoms: atomIndices.length,
        count_groups: groupIndices.length,
        count_shapes: items.filter((item) => item.source_kind === "shape").length,
        count_annotations: items.filter((item) => item.source_kind === "annotation").length,
    };
}

export class ActiveSelectionController {
    pickingLevel: PickingLevel = "group";
    private items: ActiveSelectionItem[] = [];
    private allAvailableItems: GroupSelectionItem[] = [];
    private anchorItem: ActiveSelectionItem | null = null;

    // The original in-memory items (with their non-enumerable shape ``_loci`` refs)
    // for callers that need the live JS objects (e.g. ``syncVisualSelection`` to
    // mark shape-group selections persistently). The JSON payload sent to Python
    // strips ``_loci`` (non-enumerable), so consumers wanting it must read here.
    getCurrentItems(): ActiveSelectionItem[] {
        return this.items;
    }

    constructor(
        private readonly notify?: (msg: any) => void,
        private readonly unresolvedPick?: (level: "chain" | "entity") => void,
    ) {}

    setAllAvailableItems(items: GroupSelectionItem[]): void {
        this.allAvailableItems = items;
    }

    /** The hierarchy as this endpoint derived it, for relaying to a pop-out. */
    getAllAvailableItems(): GroupSelectionItem[] {
        return this.allAvailableItems;
    }

    handlePrimaryClick(ev: any, shapeTarget?: { kind?: string; tag?: string; atom_indices: number[]; entity_ref?: unknown }): void {
        const shift = !!ev?.modifiers?.shift;
        const alt = !!ev?.modifiers?.alt;
        const rawLoci = ev?.current?.loci;
        const loci = normalizeToElementLoci(rawLoci);
        if (this.pickingLevel === "atom" && StructureElement.Loci.is(loci)
            && StructureElement.Loci.size(loci) > 0 && !resolveAtomPick(loci)) return;
        const pickedItems: ActiveSelectionItem[] = lociToShapeItems(ev?.current?.loci);
        if (this.pickingLevel === "chain" || this.pickingLevel === "entity") {
            if (StructureElement.Loci.is(loci) && StructureElement.Loci.size(loci)) {
                const item = hierarchyPick(loci, this.pickingLevel);
                if (!item) {
                    this.unresolvedPick?.(this.pickingLevel);
                    return;
                }
                pickedItems.push(item);
            }
        } else {
            pickedItems.push(...lociToGroupItems(loci, undefined, this.pickingLevel));
        }
        for (const item of pickedItems) {
            if (item.source_kind !== "shape" || !shapeTarget) continue;
            item.tag = shapeTarget.tag;
            item.atom_indices = shapeTarget.atom_indices;
            if (shapeTarget.entity_ref !== undefined) item.entity_ref = shapeTarget.entity_ref;
            if (["shape", "measurement", "interaction"].includes(shapeTarget.kind ?? "")) {
                item.scene_kind = shapeTarget.kind as "shape" | "measurement" | "interaction";
            }
            if (shapeTarget.kind === "annotation") {
                Object.assign(item, { source_kind: "annotation", annotation_kind: "label" });
            }
        }
        
        if (pickedItems.length === 0) {
            if (!shift) {
                this.clear();
                this.anchorItem = null;
            }
            return;
        }

        const current = pickedItems[0]; // Take first pick for simplicity in range logic

        if (shift && alt && this.anchorItem?.source_kind === "element" && this.anchorItem.element_level === "group" && current.source_kind === "element" && current.element_level === "group") {
            // Range selection logic
            const rangeItems = groupRange(this.allAvailableItems, this.anchorItem, current);
            if (rangeItems.length > 0) {
                this.setItems(rangeItems, "add", true);
                // Do not update anchor on range selection to allow expanding the range
                return;
            }
        }

        // Default behavior: single or add/toggle selection
        this.setItems(pickedItems, shift ? "add" : "replace");
        this.anchorItem = current;
    }

    handleItemClick(item: ActiveSelectionItem, modifiers: SelectionModifiers): void {
        const { shift, alt, rangeStart } = modifiers;

        const anchor = rangeStart ?? (shift && alt ? this.anchorItem : null);
        if (anchor?.source_kind === "element" && anchor.element_level === "group" && item.source_kind === "element" && item.element_level === "group") {
            const rangeItems = groupRange(this.allAvailableItems, anchor, item);
            if (rangeItems.length > 0) {
                if (rangeStart) this.anchorItem = rangeStart;
                this.setItems(rangeItems, shift ? "add" : "replace", true);
                return;
            }
        }
        if (rangeStart) return;

        this.setItems([item], shift ? "add" : "replace");
        this.anchorItem = item;
    }

    setItems(items: ActiveSelectionItem[], op: ActiveSelectionSetOperation = "replace", isRange = false): void {
        if (items.length === 0) {
            if (op === "replace" || op === "intersect") this.clear();
            return;
        }
        if (op === "replace") {
            this.applyItems([...items]);
            return;
        }
        if (op === "subtract") {
            const removeKeys = new Set(items.map((item) => signature(item)));
            const next = this.items.filter((item) => !removeKeys.has(signature(item)));
            this.applyItems(next);
            return;
        }
        if (op === "intersect") {
            const keepKeys = new Set(items.map((item) => signature(item)));
            const next = this.items.filter((item) => keepKeys.has(signature(item)));
            this.applyItems(next);
            return;
        }
        const next = [...this.items];
        const indexByKey = new Map(next.map((item, index) => [signature(item), index] as const));
        for (const item of items) {
            const key = signature(item);
            const existingIndex = indexByKey.get(key);
            if (existingIndex !== undefined) {
                if (item.source_kind === "element" && !isRange) {
                    next.splice(existingIndex, 1);
                    indexByKey.clear();
                    next.forEach((candidate, index) => indexByKey.set(signature(candidate), index));
                }
                continue;
            }
            next.push(item);
            indexByKey.set(key, next.length - 1);
        }
        this.applyItems(next);
    }

    clear(): void {
        this.applyItems([]);
    }

    setFromAtomIndices(atomIndices: number[], structure: Structure | null | undefined): void {
        if (!structure || atomIndices.length === 0) {
            this.clear();
            return;
        }
        const target = new Set(atomIndices);
        // Build loci elements across ALL atomic units so that atoms on any chain
        // (e.g. monomer B of a dimer, or the second additively-loaded system) are found.
        const lociElements: { unit: any; indices: any }[] = [];
        for (const unit of structure.units) {
            if (unit.kind !== 0) continue; // skip non-atomic units
            const matched: number[] = [];
            const elements = unit.elements;
            const count = OrderedSet.size(elements);
            for (let i = 0; i < count; i++) {
                if (target.has(sourceAtomIndex(unit.model, OrderedSet.getAt(elements, i)))) matched.push(i);
            }
            if (matched.length > 0) {
                lociElements.push({ unit, indices: SortedArray.ofSortedArray(matched) });
            }
        }
        if (lociElements.length === 0) {
            this.clear();
            return;
        }
        const loci = StructureElement.Loci(structure, lociElements as any);
        const items = lociToGroupItems(loci, target);
        this.setItems(items, "replace");
    }

    private emit(): void {
        this.notify?.(buildPayload(this.items));
    }

    private applyItems(next: ActiveSelectionItem[]): void {
        // Replace selected content, not coarse Shift-toggle identity. Even
        // equal portable picks can carry fresh loci after a geometry update.
        // Undo/redo is owned by the single scene history (Python view.history),
        // which checkpoints on the resulting interaction_active_selection_changed
        // event; this controller no longer keeps its own stack.
        this.items = [...next];
        this.emit();
    }
}
