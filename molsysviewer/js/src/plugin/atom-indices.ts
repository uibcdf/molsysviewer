import type { Model } from "molstar/lib/mol-model/structure/model";
import { Structure, StructureElement, Unit } from "molstar/lib/mol-model/structure";
import { OrderedSet } from "molstar/lib/mol-data/int/ordered-set";
import { SortedArray } from "molstar/lib/mol-data/int/sorted-array";

// Mol* sorts atomic rows into its own group/chain hierarchy. Python and the
// MolSys wire protocol retain the original source axis. The hierarchy is shared
// by trajectory models, so a lazy inverse belongs here, not once per frame.
const inverses = new WeakMap<object, Int32Array>();
const native = (model: Model | undefined): boolean => model?.sourceData?.kind === "mol-viewer:molsysmt";

export function sourceAtomIndex(model: Model, elementIndex: number): number {
    const source = native(model) ? model.atomicHierarchy?.atomSourceIndex : undefined;
    return source ? source.value(elementIndex) : elementIndex;
}

export function modelAtomIndex(model: Model, sourceIndex: number): number | undefined {
    const hierarchy = native(model) ? model.atomicHierarchy : undefined;
    const source = hierarchy?.atomSourceIndex;
    if (!hierarchy || !source) return sourceIndex;
    if (!Number.isInteger(sourceIndex) || sourceIndex < 0 || sourceIndex >= source.rowCount) return undefined;
    if (source.value(sourceIndex) === sourceIndex) return sourceIndex;
    let inverse = inverses.get(hierarchy);
    if (!inverse) {
        inverse = new Int32Array(source.rowCount);
        inverse.fill(-1);
        for (let i = 0; i < source.rowCount; i++) inverse[source.value(i)] = i;
        inverses.set(hierarchy, inverse);
    }
    const index = inverse[sourceIndex];
    return index < 0 ? undefined : index;
}

export function atomIndicesToLoci(structure: Structure, atomIndices: readonly number[]): StructureElement.Loci | null {
    if (!atomIndices.length) return null;
    const target = new Set(atomIndices);
    const elements: StructureElement.Loci["elements"][number][] = [];
    for (const unit of structure.units) {
        if (!Unit.isAtomic(unit)) continue;
        const count = OrderedSet.size(unit.elements);
        const matched: StructureElement.UnitIndex[] = [];
        for (let index = 0; index < count; index++) {
            if (target.has(sourceAtomIndex(unit.model, OrderedSet.getAt(unit.elements, index)))) {
                matched.push(index as StructureElement.UnitIndex);
            }
        }
        if (matched.length) elements.push({ unit, indices: SortedArray.ofSortedArray(matched) });
    }
    return elements.length ? StructureElement.Loci(structure, elements) : null;
}

/** Native label_* columns carry explicit positional axes, not author IDs. */
export function sourceGroupIndex(model: Model, groupIndex: number): number {
    return native(model) && (model.sourceData.data as any)?.has_source_group_indices
        ? model.atomicHierarchy.residues.label_seq_id.value(groupIndex) : groupIndex;
}

export function sourceChainIndex(model: Model, chainIndex: number): number {
    return native(model) && (model.sourceData.data as any)?.has_source_chain_indices
        ? Number(model.atomicHierarchy.chains.label_asym_id.value(chainIndex)) : chainIndex;
}

/** Keep the experimental chain identifier separate from the positional axis. */
export function sourceChainId(model: Model, chainIndex: number): string | undefined {
    // The native builder uses a placeholder when the input omitted this column.
    if (native(model) && (model.sourceData.data as any)?.has_source_chain_ids === false) return undefined;
    return model.atomicHierarchy.chains.auth_asym_id?.value(chainIndex)?.trim() || undefined;
}
