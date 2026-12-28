// src/plugin/structure.ts
import { PluginContext } from "molstar/lib/mol-plugin/context";
import { PluginCommands } from "molstar/lib/mol-plugin/commands";
import { PluginStateObject as SO, PluginStateTransform } from "molstar/lib/mol-plugin-state/objects";
import { Task } from "molstar/lib/mol-task";
import { StateObjectRef } from "molstar/lib/mol-state";
import { Column } from "molstar/lib/mol-data/db/column";
import { Table } from "molstar/lib/mol-data/db/table";
import { ParamDefinition as PD } from "molstar/lib/mol-util/param-definition";
import { BasicSchema, createBasic, type BasicData } from "molstar/lib/mol-model-formats/structure/basic/schema";
import { getEntityData } from "molstar/lib/mol-model-formats/structure/basic/entities";
import { Topology } from "molstar/lib/mol-model/structure/topology";
import { Coordinates, Frame } from "molstar/lib/mol-model/structure/coordinates";
import { Model } from "molstar/lib/mol-model/structure/model";
import { Trajectory } from "molstar/lib/mol-model/structure/trajectory";
import { Cell } from "molstar/lib/mol-math/geometry/spacegroup/cell";
import { Vec3 } from "molstar/lib/mol-math/linear-algebra";
import { copyJsonBoxVectors, type BoxVectorTable } from "./box-vectors";

export interface LoadStructureOptions {
    /** Reference to the previous node that must be removed before loading. */
    previous?: StateObjectRef;
}

export interface LoadedStructure {
    /** Detached raw row-vector cells; Cell stores only lengths and angles. */
    boxVectors?: BoxVectorTable;
    /** Reference to the raw-data root node (may not exist in native loads). */
    data?: StateObjectRef;
    /** Reference to the (parsed) trajectory node. */
    trajectory: StateObjectRef<SO.Molecule.Trajectory>;
    /** Optional reference to the structure created by the preset. */
    structure?: StateObjectRef<SO.Molecule.Structure>;
}

export interface MolSysAtomPayload {
    atom_id: number[];
    atom_name?: (string | null)[];
    element_symbol?: (string | null)[];
    // MolSysSuite group_* arrives here as residue_* because this payload is
    // immediately materialized as Mol*/mmCIF atom_site residue columns.
    residue_id?: number[];
    residue_name?: string[];
    group_type?: string[];
    chain_id?: string[];
    chain_index?: number[];
    residue_index?: number[];
    /** Native membership before rendering defaults; absent means unknown. */
    unassigned_scope_atoms?: { group: "all" | number[]; chain: "all" | number[] };
    entity_index?: (number | null)[];
    entity_id?: string[];
    /** Optional MolSysMT entity table, indexed by entity_index, not by label or atom. */
    entity_types?: (string | null)[];
    formal_charge?: number[];
    molecule_id?: number[];
    molecule_name?: string[];
    component_id?: number[];
    component_name?: string[];
}

export interface MolSysStructurePayload {
    /** Lista de coordenadas [[x,y,z], ...] en Å. */
    coordinates: number[][];
    /** Optional box as three vectors in Å. */
    box?: number[][];
    /** Optional frame time. */
    time?: number;
}

export interface MolSysPayload {
    atoms: MolSysAtomPayload;
    structures: MolSysStructurePayload[];
    bonds?: {
        indexA: number[];
        indexB: number[];
        order?: number[];
        type?: string[];
    };
    meta?: Record<string, unknown>;
    time?: {
        delta?: number;
        offset?: number;
        unit?: "ps" | "step";
    };
}

export interface ArrayNativeMolSysPayload {
    atoms: MolSysAtomPayload;
    nAtoms: number;
    nStructures: number;
    coordinates: Float32Array;
    box?: Float32Array;
    time?: Float64Array;
    bonds?: MolSysPayload["bonds"];
    meta?: Record<string, unknown>;
}

// Keep the original source axes for picking. Both transports share these
// columns across the trajectory, even if Mol* sorts or subdivides a chain.
function molSysSourceData({ atoms, meta }: MolSysPayload | ArrayNativeMolSysPayload) {
    return {
        ...meta,
        unassigned_scope_atoms: atoms.unassigned_scope_atoms,
        // Only retain incomplete columns for distinguishing display labels
        // from supplied values on a pick, in the original source order.
        nullable_atom_names: atoms.atom_name?.includes(null) ? atoms.atom_name : undefined,
        nullable_elements: atoms.element_symbol?.includes(null) ? atoms.element_symbol : undefined,
        has_source_group_indices: atoms.residue_index !== undefined,
        has_source_chain_indices: atoms.chain_index !== undefined,
        has_source_chain_ids: atoms.chain_id !== undefined,
        residue_index: atoms.residue_index,
        chain_index: atoms.chain_index,
        entity_index: atoms.entity_index,
        molecule_id: atoms.molecule_id,
        molecule_name: atoms.molecule_name,
        component_id: atoms.component_id,
        component_name: atoms.component_name,
    };
}

export type MolSysSourceData = ReturnType<typeof molSysSourceData>;

async function recyclePreviousNode(plugin: PluginContext, previous?: StateObjectRef) {
    if (!previous) return;
    const builder = plugin.build();
    builder.delete(previous);
    await builder.commit();
}

const InsertMolSysTrajectory = PluginStateTransform.BuiltIn({
    name: "molsysviewer-molsys-trajectory",
    display: { name: "MolSys payload trajectory", description: "Insert trajectory created from MolSys payload" },
    from: SO.Root,
    to: SO.Molecule.Trajectory,
    params: {
        trajectory: PD.Value<Trajectory | undefined>(void 0),
        props: PD.Value<{ label: string; description?: string } | undefined>(void 0),
    },
})({
    apply({ params }) {
        return Task.create("Insert MolSys payload trajectory", async () => {
            return new SO.Molecule.Trajectory(params.trajectory!, params.props);
        });
    },
});

export async function replaceMolSysTrajectory(plugin: PluginContext, loaded: LoadedStructure, trajectory: Trajectory) {
    const ref = StateObjectRef.resolveRef(loaded.trajectory);
    const cell = ref ? plugin.state.data.cells.get(ref) : undefined;
    if (!cell || cell.transform.transformer !== InsertMolSysTrajectory) {
        throw new Error("Coordinate edits require a native MolSys trajectory.");
    }
    const update = plugin.state.data.build();
    update.to(loaded.trajectory).update(InsertMolSysTrajectory, () => ({ trajectory }));
    await plugin.runTask(plugin.state.data.updateTree(update));
}

export async function loadStructureFromString(
    plugin: PluginContext,
    data: string,
    format: string = "pdb",
    label?: string,
    options?: LoadStructureOptions
): Promise<LoadedStructure> {
    await recyclePreviousNode(plugin, options?.previous);

    const raw = await plugin.builders.data.rawData({
        data,
        label: label ?? "Structure from string",
    });

    // parseTrajectory needs the format name: "pdb", "mmcif", etc.
    const trajectory = await plugin.builders.structure.parseTrajectory(raw, format as any);

    // The managed box owns cell visibility. Mol*'s implicit hidden unit cell
    // would still allocate geometry and update its GPU buffers every frame.
    const preset = await plugin.builders.structure.hierarchy.applyPreset(trajectory, "default", { showUnitcell: false });

    return {
        data: raw.ref,
        trajectory: trajectory.ref,
        structure: preset?.structure?.ref,
    };
}

export async function loadStructureFromUrl(
    plugin: PluginContext,
    url: string,
    format?: string,
    label?: string,
    options?: LoadStructureOptions
): Promise<LoadedStructure> {
    await recyclePreviousNode(plugin, options?.previous);

    // Download the structure text from the URL.
    const dataNode = await plugin.builders.data.download(
        { url, isBinary: false, label },
        { state: { isGhost: true } }
    );

    // If the format is not provided, try to infer it from the extension.
    const guessedFormat =
        format ??
        (url.split(".").pop() ?? "pdb"); // "pdb", "cif", "mmcif", etc.

    const trajectory = await plugin.builders.structure.parseTrajectory(
        dataNode,
        guessedFormat as any
    );

    const preset = await plugin.builders.structure.hierarchy.applyPreset(trajectory, "default", { showUnitcell: false });

    return {
        data: dataNode.ref,
        trajectory: trajectory.ref,
        structure: preset?.structure?.ref,
    };
}

export async function loadStructureFromMolSysPayload(
    plugin: PluginContext,
    payload: MolSysPayload,
    label?: string,
    options?: LoadStructureOptions
): Promise<LoadedStructure> {
    await recyclePreviousNode(plugin, options?.previous);
    const trajectory = await createMolSysPayloadTrajectory(plugin, payload, label);
    const builder = plugin.build();
    const trajectoryNode = builder
        .toRoot()
        .insert(InsertMolSysTrajectory, {
            trajectory,
            props: {
                label: label ?? "MolSysMT Trajectory",
                description: `${trajectory.frameCount} model${trajectory.frameCount === 1 ? "" : "s"}`,
            },
        });
    await PluginCommands.State.Update(plugin, {
        state: plugin.state.data,
        tree: builder,
        options: { doNotLogTiming: true },
    });

    const preset = await plugin.builders.structure.hierarchy.applyPreset(trajectoryNode.ref, "default", { showUnitcell: false });
    return {
        boxVectors: copyJsonBoxVectors(payload.structures),
        trajectory: trajectoryNode.ref,
        structure: preset?.structure?.ref,
    };
}

function molSysBasicData(atoms: MolSysAtomPayload, atomSite: BasicData["atom_site"]) {
    const basic = createBasic({ atom_site: atomSite }, true);
    const { entity_types: types, entity_index: indices, entity_id: ids, group_type: groups } = atoms;
    const n = atomSite._rowCount;
    if (!types?.length || indices?.length !== n || ids?.length !== n || groups?.length !== n) return basic;

    // Mol* infers the type from the first component when the entity table
    // is absent. A cap can come first. Only project an unambiguous native
    // peptide/protein with both a cap and an amino acid in this selection.
    const capped = new Set<string>(), amino = new Set<string>();
    const owner = new Map<string, number | null>();
    for (let i = 0; i < n; i++) {
        const id = ids[i], index = indices[i];
        if (!id || (owner.has(id) && owner.get(id) !== index)) {
            owner.set(id, null);
            continue;
        }
        owner.set(id, index);
        if (groups[i] === "terminal capping") capped.add(id);
        if (groups[i] === "amino acid") amino.add(id);
    }
    const polymers = new Set<string>();
    for (const id of capped) {
        const index = owner.get(id);
        if (index == null || !amino.has(id)) continue;
        if (types[index] === "peptide" || types[index] === "protein") polymers.add(id);
    }
    if (!polymers.size) return basic;

    // Preserve Mol*'s row order and its classification of every other
    // entity. With type supplied Mol* scans past a cap for the subtype.
    const { data } = getEntityData(basic);
    const array = Array.from(data.type.toArray(), (type, i) =>
        polymers.has(data.id.value(i)) ? "polymer" : type);
    const entity = Table.ofPartialColumns(BasicSchema.entity, {
        id: data.id,
        type: Column.ofArray({ array, schema: BasicSchema.entity.type }),
    }, data._rowCount);
    return { ...basic, entity };
}

export async function createMolSysPayloadTrajectory(plugin: PluginContext, payload: MolSysPayload, label?: string) {
    if (!payload?.atoms || !payload.structures || payload.structures.length === 0) {
        throw new Error("MolSys payload requires atoms and at least one structure");
    }

    const atomCount = payload.atoms.atom_id.length;
    if (atomCount === 0) {
        throw new Error("MolSys payload did not include atom identifiers");
    }

    const firstStructure = payload.structures[0];
    const atomSite = createAtomSiteTable(payload, atomCount, firstStructure);
    const basic = molSysBasicData(payload.atoms, atomSite);
    const topology = Topology.create(
        label ?? "MolSysMT",
        basic,
        createBondColumns(payload.bonds),
        {
            kind: "mol-viewer:molsysmt",
            name: label ?? "MolSysMT",
            data: molSysSourceData(payload),
        }
    );

    const frames = payload.structures.map((structure, index) => createFrameFromStructure(structure, atomCount, index));
    const delta = payload.time?.delta ?? 1;
    const unit = payload.time?.unit ?? "ps";
    const offset = payload.time?.offset ?? 0;
    const coordinates = Coordinates.create(
        frames,
        { value: delta, unit },
        { value: offset, unit }
    );

    return plugin.runTask(
        Model.trajectoryFromTopologyAndCoordinates(topology, coordinates),
        { useOverlay: false }
    );
}

export async function loadStructureFromArrayNativeMolSys(
    plugin: PluginContext,
    payload: ArrayNativeMolSysPayload,
    label?: string,
    options?: LoadStructureOptions,
): Promise<LoadedStructure> {
    await recyclePreviousNode(plugin, options?.previous);

    const { nAtoms: atomCount, nStructures } = payload;
    if (
        atomCount <= 0 ||
        nStructures <= 0 ||
        payload.atoms.atom_id.length !== atomCount ||
        payload.coordinates.length !== nStructures * atomCount * 3
    ) {
        throw new Error("Array-native MolSys payload dimensions are inconsistent");
    }
    if (payload.box && payload.box.length !== nStructures * 9) {
        throw new Error("Array-native MolSys box dimensions are inconsistent");
    }
    if (payload.time && payload.time.length !== nStructures) {
        throw new Error("Array-native MolSys time dimensions are inconsistent");
    }

    const firstAxes = planarAxisViews(payload.coordinates, atomCount, 0);
    const atomSite = createAtomSiteTableFromAxes(payload, atomCount, firstAxes);
    const basic = molSysBasicData(payload.atoms, atomSite);
    const topology = Topology.create(
        label ?? "MolSysMT",
        basic,
        createBondColumns(payload.bonds),
        {
            kind: "mol-viewer:molsysmt",
            name: label ?? "MolSysMT",
            data: molSysSourceData(payload),
        },
    );

    const frames = new Array<Frame>(nStructures);
    for (let index = 0; index < nStructures; index++) {
        const axes = planarAxisViews(payload.coordinates, atomCount, index);
        frames[index] = {
            elementCount: atomCount,
            time: { value: payload.time?.[index] ?? index, unit: "ps" },
            ...axes,
            cell: createCellFromFlatBox(payload.box, index),
            xyzOrdering: { isIdentity: true },
        };
    }
    const coordinates = Coordinates.create(
        frames,
        { value: 1, unit: "ps" },
        { value: 0, unit: "ps" },
    );
    const trajectory = await plugin.runTask(
        Model.trajectoryFromTopologyAndCoordinates(topology, coordinates),
        { useOverlay: false },
    );

    const builder = plugin.build();
    const trajectoryNode = builder
        .toRoot()
        .insert(InsertMolSysTrajectory, {
            trajectory,
            props: {
                label: label ?? "MolSysMT Trajectory",
                description: `${trajectory.frameCount} model${trajectory.frameCount === 1 ? "" : "s"}`,
            },
        });
    await PluginCommands.State.Update(plugin, {
        state: plugin.state.data,
        tree: builder,
        options: { doNotLogTiming: true },
    });
    const preset = await plugin.builders.structure.hierarchy.applyPreset(trajectoryNode.ref, "default", { showUnitcell: false });
    return {
        // The incoming view can share a much larger coordinate transport blob.
        boxVectors: payload.box?.slice(),
        trajectory: trajectoryNode.ref,
        structure: preset?.structure?.ref,
    };
}

function isPolymerGroupType(groupType: string): boolean {
    const t = groupType.toLowerCase().replace(/[\s_-]/g, "");
    return (
        t.includes("protein") ||
        t.includes("aminoacid") ||
        t.includes("peptide") ||
        t.includes("nucleic") ||
        t.includes("dna") ||
        t.includes("rna") ||
        t.includes("nucleotide")
    );
}

function groupTypesToGroupPDB(groupTypes: string[], atomCount: number): string[] {
    const out = new Array<string>(atomCount);
    for (let i = 0; i < atomCount; i++) {
        out[i] = isPolymerGroupType(groupTypes[i]) ? "ATOM" : "HETATM";
    }
    return out;
}

function createAtomSiteTable(payload: MolSysPayload, atomCount: number, structure: MolSysStructurePayload) {
    return createAtomSiteTableFromAxes(payload, atomCount, splitPositions(structure, atomCount));
}

function createAtomSiteTableFromAxes(
    payload: Pick<MolSysPayload, "atoms" | "meta">,
    atomCount: number,
    axes: { x: Float32Array; y: Float32Array; z: Float32Array },
) {
    const atoms = payload.atoms;
    const ids = ensureNumericArray(atoms.atom_id, atomCount, i => i + 1);
    const names = ensureStringArray(atoms.atom_name, atomCount, i => `A${i + 1}`);
    const elements = ensureStringArray(atoms.element_symbol, atomCount, () => "X");
    const residueIds = ensureNumericArray(atoms.residue_id, atomCount, () => 1);
    const residueNames = ensureStringArray(atoms.residue_name, atomCount, () => "RES");
    const groupTypes = ensureStringArray(atoms.group_type, atomCount, () => "");
    const chainIds = ensureStringArray(atoms.chain_id, atomCount, () => "A");
    // mmCIF keeps two identities per chain and residue, and the difference is the whole
    // of uibcdf/molsysviewer#64. `auth_*` is the author's label -- chain A, residue 12 --
    // which a bioassembly deliberately repeats across its copies. `label_*` is the
    // internal identity, which must not repeat: Mol* groups atoms into chains and
    // residues by the value it finds there, not by where the value changes, so 60 copies
    // labelled A-E collapsed into five chains' worth of hierarchy. Every atom arrived;
    // only one copy could be traced as cartoon.
    //
    // When the producer sends the indices, they carry the internal identity and the
    // labels stay where the user can see them. When it does not -- an older payload, or
    // another producer -- the labels do both jobs, exactly as before.
    const chainIndex = atoms.chain_index ? ensureNumericArray(atoms.chain_index, atomCount, () => 0) : null;
    const residueIndex = atoms.residue_index ? ensureNumericArray(atoms.residue_index, atomCount, () => 0) : null;
    const labelAsymIds = chainIndex ? Array.from(chainIndex, (value: number) => String(value)) : chainIds;
    const entityIds = ensureStringArray(atoms.entity_id, atomCount, () => "1");
    const charges = ensureNumericArray(atoms.formal_charge, atomCount, () => 0);

    const molId = ensureNumericArray(atoms.molecule_id, atomCount, () => 0);
    const molName = ensureStringArray(atoms.molecule_name, atomCount, () => "Molecule");
    const compId = ensureNumericArray(atoms.component_id, atomCount, () => 0);
    const compName = ensureStringArray(atoms.component_name, atomCount, () => "Component");

    const { x, y, z } = axes;

    return Table.ofPartialColumns(BasicSchema.atom_site, {
        id: Column.ofIntArray(ids),
        label_atom_id: Column.ofStringArray(names),
        auth_atom_id: Column.ofStringArray(names),
        type_symbol: Column.ofStringArray(elements),
        label_alt_id: Column.ofConst("", atomCount, Column.Schema.str),
        label_comp_id: Column.ofStringArray(residueNames),
        auth_comp_id: Column.ofStringArray(residueNames),
        label_asym_id: Column.ofStringArray(labelAsymIds),
        auth_asym_id: Column.ofStringArray(chainIds),
        label_entity_id: Column.ofStringArray(entityIds),
        label_seq_id: Column.ofIntArray(residueIndex ?? residueIds),
        auth_seq_id: Column.ofIntArray(residueIds),
        pdbx_PDB_model_num: Column.ofConst(1, atomCount, Column.Schema.int),
        pdbx_PDB_ins_code: Column.ofConst("", atomCount, Column.Schema.str),
        pdbx_formal_charge: Column.ofIntArray(charges),
        occupancy: Column.ofConst(1, atomCount, Column.Schema.float),
        B_iso_or_equiv: Column.ofConst(0, atomCount, Column.Schema.float),
        Cartn_x: Column.ofFloatArray(x),
        Cartn_y: Column.ofFloatArray(y),
        Cartn_z: Column.ofFloatArray(z),
        group_PDB: Column.ofStringArray(groupTypesToGroupPDB(groupTypes, atomCount)),
        // Add custom columns for hierarchy
        // Note: we use names that won't conflict with standard CIF but Mol* can carry
        ["molsys_molecule_id" as any]: Column.ofIntArray(molId),
        ["molsys_molecule_name" as any]: Column.ofStringArray(molName),
        ["molsys_component_id" as any]: Column.ofIntArray(compId),
        ["molsys_component_name" as any]: Column.ofStringArray(compName),
        ["molsys_group_type" as any]: Column.ofStringArray(groupTypes),
    } as any, atomCount);
}

/**
 * Zero-copy per-axis views into the planar coordinate buffer.
 *
 * The wire layout is `structure-planar-c`: per structure, all x, then all y,
 * then all z. Mol* frames want exactly those per-axis arrays, so each is a
 * `subarray` view rather than a fresh allocation — no de-interleaving pass and
 * no second copy of the coordinates. Mol* may reorder a frame's axes in place,
 * which is safe here because each view spans a disjoint range and the buffer is
 * not reused after loading.
 */
function planarAxisViews(
    coordinates: Float32Array,
    atomCount: number,
    structureIndex: number,
): { x: Float32Array; y: Float32Array; z: Float32Array } {
    const base = structureIndex * atomCount * 3;
    return {
        x: coordinates.subarray(base, base + atomCount),
        y: coordinates.subarray(base + atomCount, base + atomCount * 2),
        z: coordinates.subarray(base + atomCount * 2, base + atomCount * 3),
    };
}

function createCellFromFlatBox(box: Float32Array | undefined, structureIndex: number): Cell | undefined {
    if (!box) return undefined;
    const offset = structureIndex * 9;
    const candidate = Cell.fromBasis(
        Vec3.create(box[offset], box[offset + 1], box[offset + 2]),
        Vec3.create(box[offset + 3], box[offset + 4], box[offset + 5]),
        Vec3.create(box[offset + 6], box[offset + 7], box[offset + 8]),
    );
    return candidate.size[0] > 0 && candidate.size[1] > 0 && candidate.size[2] > 0
        ? candidate
        : undefined;
}

function splitPositions(frame: MolSysStructurePayload, atomCount: number) {
    if (!Array.isArray(frame.coordinates) || frame.coordinates.length !== atomCount) {
        throw new Error("MolSys payload coordinates do not match atom count");
    }
    const x = new Float32Array(atomCount);
    const y = new Float32Array(atomCount);
    const z = new Float32Array(atomCount);
    for (let i = 0; i < atomCount; i++) {
        const coords = frame.coordinates[i];
        const cx = coords?.[0];
        const cy = coords?.[1];
        const cz = coords?.[2];
        x[i] = Number.isFinite(cx as number) ? Number(cx) : 0;
        y[i] = Number.isFinite(cy as number) ? Number(cy) : 0;
        z[i] = Number.isFinite(cz as number) ? Number(cz) : 0;
    }
    return { x, y, z };
}

function ensureStringArray(values: (string | null)[] | undefined, length: number, fallback: (index: number) => string) {
    if (Array.isArray(values) && values.length === length) {
        if (!values.includes(null)) return values as string[];
        return values.map((value, i) => value ?? fallback(i));
    }
    const output = new Array<string>(length);
    for (let i = 0; i < length; i++) output[i] = fallback(i);
    return output;
}

function ensureNumericArray(values: number[] | undefined, length: number, fallback: (index: number) => number) {
    if (Array.isArray(values) && values.length === length) {
        // Coerce numeric-looking values accepted by the portable payload.
        const out = new Array<number>(length);
        for (let i = 0; i < length; i++) {
            const v = values[i];
            const n = typeof v === "number" ? v : Number(v);
            out[i] = Number.isFinite(n) ? n : fallback(i);
        }
        return out;
    }
    const output = new Array<number>(length);
    for (let i = 0; i < length; i++) output[i] = fallback(i);
    return output;
}

function createFrameFromStructure(structure: MolSysStructurePayload, atomCount: number, index: number): Frame {
    const { x, y, z } = splitPositions(structure, atomCount);

    let cell: Cell | undefined = void 0;
    if (structure.box && structure.box.length === 3) {
        const [v0, v1, v2] = structure.box;
        if (Array.isArray(v0) && Array.isArray(v1) && Array.isArray(v2) && v0.length === 3 && v1.length === 3 && v2.length === 3) {
            const a = Vec3.create(v0[0], v0[1], v0[2]);
            const b = Vec3.create(v1[0], v1[1], v1[2]);
            const c = Vec3.create(v2[0], v2[1], v2[2]);
            const candidate = Cell.fromBasis(a, b, c);
            // Cell.empty() gives size = (0,0,0); treat it as invalid
            if (candidate.size[0] > 0 && candidate.size[1] > 0 && candidate.size[2] > 0) {
                cell = candidate;
            } else {
                console.warn("[MolSysViewer] box vectors provided but Mol* could not build a valid cell (degenerate basis)");
            }
        }
    }

    return {
        elementCount: atomCount,
        time: { value: structure.time ?? index, unit: "ps" },
        x,
        y,
        z,
        cell,
        xyzOrdering: { isIdentity: true },
    };
}

function createBondColumns(bonds: MolSysPayload["bonds"]): Topology["bonds"] {
    if (!bonds || bonds.indexA.length === 0) {
        return {
            indexA: Column.ofConst(0, 0, Column.Schema.int),
            indexB: Column.ofConst(0, 0, Column.Schema.int),
            order: Column.ofConst(1, 0, Column.Schema.int),
        };
    }
    if (bonds.indexA.length !== bonds.indexB.length) {
        throw new Error("MolSys payload bonds must have matching index arrays");
    }
    const orderValues = bonds.order && bonds.order.length === bonds.indexA.length
        ? bonds.order
        : new Array<number>(bonds.indexA.length).fill(1);
    return {
        indexA: Column.ofIntArray(bonds.indexA),
        indexB: Column.ofIntArray(bonds.indexB),
        order: Column.ofIntArray(orderValues),
    };
}
