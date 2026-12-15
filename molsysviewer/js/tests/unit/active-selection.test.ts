import assert from "node:assert";
import test from "node:test";

import { ActiveSelectionController, groupRange } from "../../src/managers/active-selection";

test("replacement compares atom membership separately from group toggle identity", () => {
    const controller = new ActiveSelectionController();
    const item = { source_kind: "element" as const, element_level: "group" as const,
        group_indices: [0], chain_indices: [0], entity_indices: [0], atom_indices: [0, 1] };
    controller.setItems([item]);
    controller.setItems([{ ...item, atom_indices: [2] }]);
    assert.deepStrictEqual(controller.getCurrentItems()[0].atom_indices, [2]);
    controller.setItems([{ ...item, atom_indices: [0, 1] }], "add");
    assert.deepStrictEqual(controller.getCurrentItems(), [], "Shift still toggles one group");
});

test("replacement preserves a different selected group of the same shape", () => {
    const controller = new ActiveSelectionController();
    const item = { source_kind: "shape" as const, shape_kind: "mesh", tag: "faces",
        group_indices: [], chain_indices: [], entity_indices: [], atom_indices: [0, 1, 2],
        shape_groups: [{ ids: [0], instance: 0 }], entity_ref: { face: 0 } };
    controller.setItems([item]);
    const next = { ...item, atom_indices: [2, 3, 4], shape_groups: [{ ids: [1], instance: 0 }], entity_ref: { face: 1 } };
    controller.setItems([next]);
    assert.deepStrictEqual(controller.getCurrentItems(), [next]);
});

const fullElements = [0, 1, 2, 3, 4];
const residueIndexByAtom = [0, 0, 0, 1, 1];
const residueOffsets = [0, 3, 5];
const chainIndexByAtom = [0, 0, 0, 0, 0];
const labelCompId = ["ALA", "GLY"];
const authSeqId = [1, 2];
const labelAsymId = ["A"];
const labelEntityId = ["1"];

function clickEvent(selectedAtoms: number[], shift = false): any {
    return {
        modifiers: { shift },
        current: {
            loci: selectedAtoms.length === 0 ? null : {
                kind: "element-loci",
                elements: [{
                    unit: {
                        elements: fullElements,
                        model: {
                            id: "model-1",
                            atomicHierarchy: {
                                residueAtomSegments: { index: residueIndexByAtom, offsets: residueOffsets },
                                chainAtomSegments: { index: chainIndexByAtom },
                                atoms: { label_comp_id: { value: (i: number) => labelCompId[residueIndexByAtom[i]] } },
                                residues: { auth_seq_id: { value: (i: number) => authSeqId[i] } },
                                chains: {
                                    label_asym_id: { value: (i: number) => labelAsymId[i] },
                                    label_entity_id: { value: (i: number) => labelEntityId[i] },
                                },
                                index: { getEntityFromChain: (_i: number) => 0 },
                            },
                        },
                    },
                    indices: selectedAtoms.map((atomIndex) => fullElements.indexOf(atomIndex)),
                }],
            },
        },
    };
}

test("chain and entity clicks use the source axis and reject ambiguous or unassigned picks", () => {
    const events: any[] = [];
    const controller = new ActiveSelectionController(msg => events.push(msg));
    const pick = (atoms: number[], shift = false) => {
        const event = clickEvent(atoms, shift);
        const unit = event.current.loci.elements[0].unit;
        unit.kind = 0;
        unit.model.atomicHierarchy.atoms._rowCount = 5;
        unit.model.atomicHierarchy.atomSourceIndex = { value: (i: number) => [2, 4, 0, 1, 3][i] };
        unit.model.sourceData = { kind: "mol-viewer:molsysmt", data: {
            chain_index: [0, 1, 0, 0, 1], residue_index: [1, 2, 1, 0, 3],
            unassigned_scope_atoms: { chain: [3], group: [3] }, entity_index: [8, 8, 8, null, 9],
        } };
        controller.handlePrimaryClick(event);
    };
    controller.pickingLevel = "chain";
    pick([0, 2]);
    assert.deepStrictEqual(events[0].atom_indices, [0, 2]);
    assert.deepStrictEqual(events[0].group_indices, [1]);
    assert.deepStrictEqual(events[0].chain_indices, [0]);
    pick([4]); // Rendered as chain 0, but has no membership.
    pick([0, 1]); // Bond across chains.
    assert.equal(events.length, 1);
    pick([2], true);
    assert.deepStrictEqual(events.at(-1).atom_indices, []);

    controller.pickingLevel = "entity";
    pick([3]);
    assert.deepStrictEqual(events.at(-1).atom_indices, [0, 1, 2]);
    assert.deepStrictEqual(events.at(-1).chain_indices, [0, 1]);
    assert.deepStrictEqual(events.at(-1).entity_indices, [8]);
    pick([0, 1]);
    pick([4]);
    assert.equal(events.length, 3);
    pick([1], true);
    assert.deepStrictEqual(events.at(-1).entity_indices, [8, 9]);
    pick([0], true);
    assert.deepStrictEqual(events.at(-1).atom_indices, [4]);
    controller.handlePrimaryClick(clickEvent([]));
    assert.equal(events.at(-1).source_kind, "empty");
});

test("legacy molecular display labels cannot supply missing chain or entity membership", () => {
    const events: any[] = [];
    const unresolved: string[] = [];
    const controller = new ActiveSelectionController(msg => events.push(msg), level => unresolved.push(level));
    const event = clickEvent([1]);
    const unit = event.current.loci.elements[0].unit;
    unit.kind = 0;
    unit.model.atomicHierarchy.atoms._rowCount = 5;
    unit.model.sourceData = { kind: "mol-viewer:molsysmt", data: {} };
    for (const level of ["chain", "entity"] as const) {
        controller.pickingLevel = level;
        controller.handlePrimaryClick(event);
    }
    assert.deepStrictEqual(events, []);
    assert.deepStrictEqual(unresolved, ["chain", "entity"]);
});

test("ActiveSelectionController replaces, toggles group items with shift, and clears on empty click", () => {
    const events: any[] = [];
    const controller = new ActiveSelectionController((msg) => events.push(msg));

    controller.handlePrimaryClick(clickEvent([1]));
    controller.handlePrimaryClick(clickEvent([3], true));
    controller.handlePrimaryClick(clickEvent([4], true));
    controller.handlePrimaryClick(clickEvent([], true));
    controller.handlePrimaryClick(clickEvent([]));

    assert.deepStrictEqual(events, [
        {
            event: "interaction_active_selection_changed",
            source_kind: "element",
            element_level: "group",
            target_level: "none",
            items: [{
                source_kind: "element",
                element_level: "group",
                atom_indices: [0, 1, 2],
                group_indices: [0],
                chain_indices: [0],
                entity_indices: [0],
                group_name: "ALA 1",
                group_id: 1,
                chain_name: "A",
                entity_name: "1",
            }],
            atom_indices: [0, 1, 2],
            group_indices: [0],
            component_indices: [],
            chain_indices: [0],
            molecule_indices: [],
            entity_indices: [0],
            count_atoms: 3,
            count_groups: 1,
            count_shapes: 0,
            count_annotations: 0,
        },
        {
            event: "interaction_active_selection_changed",
            source_kind: "element",
            element_level: "group",
            target_level: "none",
            items: [
                {
                    source_kind: "element",
                    element_level: "group",
                    atom_indices: [0, 1, 2],
                    group_indices: [0],
                    chain_indices: [0],
                    entity_indices: [0],
                    group_name: "ALA 1",
                    group_id: 1,
                    chain_name: "A",
                    entity_name: "1",
                },
                {
                    source_kind: "element",
                    element_level: "group",
                    atom_indices: [3, 4],
                    group_indices: [1],
                    chain_indices: [0],
                    entity_indices: [0],
                    group_name: "GLY 2",
                    group_id: 2,
                    chain_name: "A",
                    entity_name: "1",
                },
            ],
            atom_indices: [0, 1, 2, 3, 4],
            group_indices: [0, 1],
            component_indices: [],
            chain_indices: [0],
            molecule_indices: [],
            entity_indices: [0],
            count_atoms: 5,
            count_groups: 2,
            count_shapes: 0,
            count_annotations: 0,
        },
        {
            event: "interaction_active_selection_changed",
            source_kind: "element",
            element_level: "group",
            target_level: "none",
            items: [{
                source_kind: "element",
                element_level: "group",
                atom_indices: [0, 1, 2],
                group_indices: [0],
                chain_indices: [0],
                entity_indices: [0],
                group_name: "ALA 1",
                group_id: 1,
                chain_name: "A",
                entity_name: "1",
            }],
            atom_indices: [0, 1, 2],
            group_indices: [0],
            component_indices: [],
            chain_indices: [0],
            molecule_indices: [],
            entity_indices: [0],
            count_atoms: 3,
            count_groups: 1,
            count_shapes: 0,
            count_annotations: 0,
        },
        {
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
        },
    ]);
});

test("ActiveSelectionController supports annotation selections and mixes them with element selections when added", () => {
    const events: any[] = [];
    const controller = new ActiveSelectionController((msg) => events.push(msg));

    controller.setItems([{
        source_kind: "annotation",
        annotation_kind: "label",
        atom_indices: [0, 1, 2],
        group_indices: [0],
        chain_indices: [0],
        entity_indices: [0],
        tag: "notes",
        text: "Catalytic",
    }]);
    controller.setItems([{
        source_kind: "annotation",
        annotation_kind: "label",
        atom_indices: [0, 1, 2],
        group_indices: [0],
        chain_indices: [0],
        entity_indices: [0],
        tag: "notes",
        text: "Catalytic",
    }], "add");
    controller.setItems([{
        source_kind: "element",
        element_level: "group",
        atom_indices: [3, 4],
        group_indices: [1],
        chain_indices: [0],
        entity_indices: [0],
        group_name: "GLY 2",
        group_id: 2,
        chain_name: "A",
        entity_name: "1",
    }], "add");

    assert.deepStrictEqual(events, [
        {
            event: "interaction_active_selection_changed",
            source_kind: "annotation",
            element_level: "none",
            target_level: "annotation",
            items: [{
                source_kind: "annotation",
                annotation_kind: "label",
                atom_indices: [0, 1, 2],
                group_indices: [0],
                chain_indices: [0],
                entity_indices: [0],
                tag: "notes",
                text: "Catalytic",
            }],
            atom_indices: [0, 1, 2],
            group_indices: [0],
            component_indices: [],
            chain_indices: [0],
            molecule_indices: [],
            entity_indices: [0],
            count_atoms: 3,
            count_groups: 1,
            count_shapes: 0,
            count_annotations: 1,
        },
        {
            event: "interaction_active_selection_changed",
            source_kind: "annotation",
            element_level: "none",
            target_level: "annotation",
            items: [{
                source_kind: "annotation",
                annotation_kind: "label",
                atom_indices: [0, 1, 2],
                group_indices: [0],
                chain_indices: [0],
                entity_indices: [0],
                tag: "notes",
                text: "Catalytic",
            }],
            atom_indices: [0, 1, 2],
            group_indices: [0],
            component_indices: [],
            chain_indices: [0],
            molecule_indices: [],
            entity_indices: [0],
            count_atoms: 3,
            count_groups: 1,
            count_shapes: 0,
            count_annotations: 1,
        },
        {
            event: "interaction_active_selection_changed",
            source_kind: "mixed",
            element_level: "group",
            target_level: "mixed",
            items: [
                {
                    source_kind: "annotation",
                    annotation_kind: "label",
                    atom_indices: [0, 1, 2],
                    group_indices: [0],
                    chain_indices: [0],
                    entity_indices: [0],
                    tag: "notes",
                    text: "Catalytic",
                },
                {
                    source_kind: "element",
                    element_level: "group",
                    atom_indices: [3, 4],
                    group_indices: [1],
                    chain_indices: [0],
                    entity_indices: [0],
                    group_name: "GLY 2",
                    group_id: 2,
                    chain_name: "A",
                    entity_name: "1",
                },
            ],
            atom_indices: [0, 1, 2, 3, 4],
            group_indices: [0, 1],
            component_indices: [],
            chain_indices: [0],
            molecule_indices: [],
            entity_indices: [0],
            count_atoms: 5,
            count_groups: 2,
            count_shapes: 0,
            count_annotations: 1,
        },
    ]);
});

test("ActiveSelectionController can rebuild a group-centric selection from atom indices", () => {
    const events: any[] = [];
    const controller = new ActiveSelectionController((msg) => events.push(msg));
    const structure: any = {
        units: [{
            kind: 0,
            elements: fullElements,
            model: {
                id: "model-1",
                atomicHierarchy: {
                    residueAtomSegments: { index: residueIndexByAtom, offsets: residueOffsets },
                    chainAtomSegments: { index: chainIndexByAtom },
                    atoms: { label_comp_id: { value: (i: number) => labelCompId[residueIndexByAtom[i]] } },
                    residues: { auth_seq_id: { value: (i: number) => authSeqId[i] } },
                    chains: {
                        label_asym_id: { value: (i: number) => labelAsymId[i] },
                        label_entity_id: { value: (i: number) => labelEntityId[i] },
                    },
                    index: { getEntityFromChain: (_i: number) => 0 },
                },
            },
        }],
    };

    controller.setFromAtomIndices([3, 4], structure);

    assert.deepStrictEqual(events, [{
        event: "interaction_active_selection_changed",
        source_kind: "element",
        element_level: "group",
        target_level: "none",
        items: [{
            source_kind: "element",
            element_level: "group",
            atom_indices: [3, 4],
            group_indices: [1],
            chain_indices: [0],
            entity_indices: [0],
            group_name: "GLY 2",
            group_id: 2,
            chain_name: "A",
            entity_name: "1",
        }],
        atom_indices: [3, 4],
        group_indices: [1],
        component_indices: [],
        chain_indices: [0],
        molecule_indices: [],
        entity_indices: [0],
        count_atoms: 2,
        count_groups: 1,
        count_shapes: 0,
        count_annotations: 0,
    }]);
});

test("ActiveSelectionController supports explicit subtract and intersect operations", () => {
    const events: any[] = [];
    const controller = new ActiveSelectionController((msg) => events.push(msg));
    const first = {
        source_kind: "element" as const,
        element_level: "group" as const,
        atom_indices: [0, 1, 2],
        group_indices: [0],
        chain_indices: [0],
        entity_indices: [0],
        group_name: "ALA 1",
        group_id: 1,
        chain_name: "A",
        entity_name: "1",
    };
    const second = {
        source_kind: "element" as const,
        element_level: "group" as const,
        atom_indices: [3, 4],
        group_indices: [1],
        chain_indices: [0],
        entity_indices: [0],
        group_name: "GLY 2",
        group_id: 2,
        chain_name: "A",
        entity_name: "1",
    };

    controller.setItems([first, second]);
    controller.setItems([first], "subtract");
    assert.deepStrictEqual(events.at(-1)?.group_indices, [1]);

    controller.setItems([first, second]);
    controller.setItems([first], "intersect");
    assert.deepStrictEqual(events.at(-1)?.group_indices, [0]);

    controller.setItems([], "intersect");
    assert.strictEqual(events.at(-1)?.source_kind, "empty");
});

test("ActiveSelectionController supports shape selections", () => {
    const events: any[] = [];
    const controller = new ActiveSelectionController((msg) => events.push(msg));

    controller.handlePrimaryClick({
        modifiers: { shift: false },
        current: {
            loci: {
                kind: "group-loci",
                groups: [{ ids: [0], instance: 0 }],
                shape: {
                    name: "Pocket Blob",
                    sourceData: {
                        tag: "pocket",
                        atom_indices: [8, 9],
                        __groupAtoms: [[8], [9]],
                        group_indices: [2],
                        chain_indices: [0],
                        entity_indices: [0],
                        __groupEntityRefs: [{ kind: "topomt.tetra", id: 3 }],
                    },
                },
            },
        },
    });

    assert.deepStrictEqual(events, [{
        event: "interaction_active_selection_changed",
        source_kind: "shape",
        element_level: "none",
        target_level: "shape",
        items: [{
            source_kind: "shape",
            shape_kind: "Pocket Blob",
            shape_name: "Pocket Blob",
            tag: "pocket",
            atom_indices: [8],
            group_indices: [2],
            chain_indices: [0],
            entity_indices: [0],
            entity_ref: { kind: "topomt.tetra", id: 3 },
            shape_groups: [{ ids: [0], instance: 0 }],
        }],
        atom_indices: [8],
        group_indices: [2],
        component_indices: [],
        chain_indices: [0],
        molecule_indices: [],
        entity_indices: [0],
        count_atoms: 1,
        count_groups: 1,
        count_shapes: 1,
        count_annotations: 0,
    }]);
});

test("ActiveSelectionController clear emits the empty payload", () => {
    const events: any[] = [];
    const controller = new ActiveSelectionController((msg) => events.push(msg));

    controller.setItems([{
        source_kind: "element",
        element_level: "group",
        atom_indices: [0, 1, 2],
        group_indices: [0],
        chain_indices: [0],
        entity_indices: [0],
        group_name: "ALA 1",
        group_id: 1,
        chain_name: "A",
        entity_name: "1",
    }]);
    controller.clear();

    assert.deepStrictEqual(events.at(-1), {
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
    });
});

test("group ranges keep source order and chain identity across repeated names and interleaved chains", () => {
    const changes: any[] = [];
    const controller = new ActiveSelectionController(selection => changes.push(selection.atom_indices));
    const group = (chain: number, index: number) => ({
        source_kind: "element" as const, element_level: "group" as const, chain_name: "A",
        group_indices: [index], chain_indices: [chain], entity_indices: [0], atom_indices: [index],
    });
    const a = group(0, 4), b = group(0, 8), c = group(0, 1), other = group(1, 5);
    controller.setAllAvailableItems([a, other, b, c]);
    controller.handleItemClick(a, { shift: false, alt: false, rangeStart: c });
    assert.deepStrictEqual(changes, [[4, 8, 1]]);
    controller.handleItemClick(other, { shift: false, alt: false, rangeStart: a });
    assert.strictEqual(changes.length, 1);
    controller.handleItemClick(b, { shift: true, alt: false, rangeStart: a });
    assert.deepStrictEqual(changes.at(-1), [4, 8, 1], "overlap must not toggle previously selected groups");
    controller.handleItemClick(b, { shift: true, alt: false });
    assert.deepStrictEqual(changes.at(-1), [4, 1], "an ordinary Shift click still toggles");
    controller.handleItemClick(a, { shift: false, alt: false });
    controller.handleItemClick(c, { shift: true, alt: true });
    assert.deepStrictEqual(changes.at(-1), [4, 8, 1]);
    const before = changes.length;
    controller.setAllAvailableItems([a, { ...b, available_scopes: { chain: false } }, c]);
    controller.handleItemClick(c, { shift: false, alt: false, rangeStart: a });
    assert.strictEqual(changes.length, before, "a synthetic chain label cannot bridge unassigned membership");
});

test("chainless ranges stay within one displayed molecule and component", () => {
    const [a, b, c] = [0, 1, 2].map(index => ({
        source_kind: "element" as const, element_level: "group" as const,
        group_indices: [index], chain_indices: [0], entity_indices: [0], atom_indices: [index],
        molecule_indices: [0], component_indices: [0], available_scopes: { chain: false, group: true },
    }));
    assert.deepStrictEqual(groupRange([a, b, c], c, a), [a, b, c]);
    for (const change of [
        { molecule_indices: [1] }, { component_indices: [1] }, { molecule_indices: [] },
        { component_indices: [0, 1] }, { available_scopes: { chain: true, group: true } },
        { available_scopes: { chain: false, group: false } },
    ]) {
        assert.deepStrictEqual(groupRange([a, { ...b, ...change }, c], a, c), []);
    }
});
