import type { MolSysPayload } from "../plugin/structure";

export const TOPOLOGY_VERSION = 2;

const domains = ["atom", "group", "chain", "molecule", "entity", "component", "bond"] as const;
type Domain = typeof domains[number];
type Ints = Uint8Array | Uint16Array | Uint32Array | Int32Array;
type Column = {
    dtype: "uint8" | "uint16" | "uint32" | "int32";
    values: number;
    validity?: number;
    dictionary?: { offsets: number; utf8: number };
};

export type TopologyDescriptor = {
    version: number;
    endianness: "little";
    rows: Record<Domain, number>;
    columns: Record<string, Column | null>;
};

const types = { uint8: Uint8Array, uint16: Uint16Array, uint32: Uint32Array, int32: Int32Array };
const littleEndian = new Uint8Array(new Uint16Array([1]).buffer)[0] === 1;

function check(condition: unknown, field: string): asserts condition {
    if (!condition) throw new Error(`Invalid typed topology: ${field}`);
}

/** Validate each begin buffer once. DataViews can start at unaligned offsets. */
class Reader {
    private used = new Set<number>();
    private columns = new Set<string>();

    constructor(private header: TopologyDescriptor, private buffers: readonly DataView[]) {}

    private read(index: number, dtype: Column["dtype"], count?: number): Ints {
        const buffer = this.buffers[index];
        check(Number.isInteger(index) && index >= 0 && buffer instanceof DataView && !this.used.has(index),
            "missing or repeated buffer");
        check(buffer.buffer instanceof ArrayBuffer, "expected a local ArrayBuffer");
        this.used.add(index);
        check(typeof dtype === "string" && Object.hasOwn(types, dtype), "integer dtype");
        const View = types[dtype];
        const width = View.BYTES_PER_ELEMENT;
        const length = buffer.byteLength / width;
        check(Number.isInteger(length) && (count === undefined || length === count), "buffer length");
        if (buffer.byteOffset % width !== 0) {
            return new View(buffer.buffer.slice(buffer.byteOffset, buffer.byteOffset + buffer.byteLength));
        }
        return new View(buffer.buffer, buffer.byteOffset, length);
    }

    private dictionary(ref: NonNullable<Column["dictionary"]>, count: number): string[] {
        const offsets = this.read(ref.offsets, "uint32");
        const bytes = this.read(ref.utf8, "uint8") as Uint8Array;
        check(offsets.length >= 2 && offsets.length <= count + 1 && offsets[0] === 0
            && offsets[offsets.length - 1] === bytes.length, "dictionary extent");
        const decoder = new TextDecoder("utf-8", { fatal: true, ignoreBOM: true });
        const words: string[] = [];
        for (let i = 1; i < offsets.length; i++) {
            check(offsets[i - 1] <= offsets[i], "dictionary offsets");
            words.push(decoder.decode(bytes.subarray(offsets[i - 1], offsets[i])));
        }
        return words;
    }

    column(name: string, domain: Domain, kind: "text"): (i: number | null) => string | null;
    column(name: string, domain: Domain, kind?: "int", parent?: Domain): (i: number | null) => number | null;
    column(name: string, domain: Domain, kind = "int", parent?: Domain) {
        const { rows, columns } = this.header;
        const count = rows[domain];
        check(Object.hasOwn(columns, name), name);
        this.columns.add(name);
        const field = columns[name];
        if (field === null) return () => null;
        check(Object.keys(field).every(k => ["values", "dtype", "validity", "dictionary"].includes(k)), name + " descriptor");
        const data = this.read(field.values, field.dtype, count);
        check((field.dictionary !== undefined) === (kind === "text"), name + " logical type");
        const words = kind === "text" ? this.dictionary(field.dictionary!, count) : null;
        const bits = field.validity === undefined ? null : this.read(field.validity, "uint8", Math.ceil(count / 8));
        const valid = (i: number) => !bits || Boolean(bits[i >> 3] & (1 << (i & 7)));
        const bound = words ? words.length : parent ? rows[parent] : undefined;
        // Validate even unreferenced rows, including empty groups and molecules.
        if (bound !== undefined) {
            for (let i = 0; i < count; i++) {
                check(!valid(i) || (data[i] >= 0 && data[i] < bound), name + " index");
            }
        }
        return (i: number | null) => i === null || !valid(i) ? null : words ? words[data[i]] : data[i];
    }

    finish() {
        check(this.columns.size === Object.keys(this.header.columns).length, "unknown column");
        check(this.used.size === this.buffers.length, "unreferenced buffers");
    }
}

function expand<T>(count: number, value: (index: number) => T): T[] {
    const result = new Array<T>(count);
    for (let i = 0; i < count; i++) result[i] = value(i);
    return result;
}

/** Expand once at the existing Mol* adapter boundary, in source atom order. */
export function decodeTypedTopology(
    header: TopologyDescriptor, buffers: readonly DataView[], nAtoms: number,
): Pick<MolSysPayload, "atoms" | "bonds"> {
    check(header?.version === TOPOLOGY_VERSION && header.endianness === "little" && littleEndian, "version or endianness");
    const { rows, columns } = header;
    check(rows && rows.atom === nAtoms && nAtoms > 0 && columns, "atom count");
    for (const domain of domains) {
        check(Number.isSafeInteger(rows[domain]) && rows[domain] >= 0, domain + " count");
    }
    // Never expand a large declared axis backed only by null descriptors.
    // Every materialized atom or entity axis must have at least one byte per row.
    const bytes = buffers.reduce((sum, b) => sum + b.byteLength, 0);
    check(rows.atom <= bytes && (!Object.hasOwn(columns, "entity_types") || rows.entity <= bytes), "row extent");
    const reader = new Reader(header, buffers);
    const atomId = reader.column("atom_id", "atom");
    const atomName = reader.column("atom_name", "atom", "text");
    const symbol = reader.column("element_symbol", "atom", "text");
    const charge = reader.column("formal_charge", "atom");
    const group = reader.column("residue_index", "atom", "int", "group");
    const chain = reader.column("chain_index", "atom", "int", "chain");
    const molecule = reader.column("molecule_id", "atom", "int", "molecule");
    const component = reader.column("component_id", "atom", "int", "component");
    const residueId = reader.column("residue_id", "group");
    const residueName = reader.column("residue_name", "group", "text");
    const groupType = reader.column("group_type", "group", "text");
    const chainId = reader.column("chain_id", "chain", "text");
    const moleculeName = reader.column("molecule_name", "molecule", "text");
    const entity = reader.column("entity_index", "molecule", "int", "entity");
    const entityId = reader.column("entity_id", "entity", "text");
    const componentName = reader.column("component_name", "component", "text");
    const entityType = Object.hasOwn(columns, "entity_types") ? reader.column("entity_types", "entity", "text") : null;
    let bonds: MolSysPayload["bonds"];
    if (rows.bond) {
        const endpoints = (name: string) => {
            const index = reader.column(name, "bond", "int", "atom");
            check(columns[name] && columns[name].validity === undefined, "nullable bond endpoint");
            return expand(rows.bond, i => index(i)!);
        };
        bonds = { indexA: endpoints("indexA"), indexB: endpoints("indexB") };
        if (Object.hasOwn(columns, "order")) {
            const order = reader.column("order", "bond");
            bonds.order = expand(rows.bond, i => order(i) ?? 1);
        }
        if (Object.hasOwn(columns, "type")) {
            const type = reader.column("type", "bond", "text");
            bonds.type = expand(rows.bond, i => type(i) ?? "");
        }
    }
    reader.finish();
    const atomRows = <T>(fn: (i: number) => T) => expand(nAtoms, fn);
    const unassigned = (parent: (i: number) => number | null) => {
        const missing: number[] = [];
        for (let i = 0; i < nAtoms; i++) if (parent(i) === null) missing.push(i);
        return missing.length === nAtoms ? "all" as const : missing;
    };
    const entityIndex = atomRows(i => entity(molecule(i)));
    const atoms: MolSysPayload["atoms"] = {
        atom_id: atomRows(i => atomId(i) ?? i + 1),
        atom_name: atomRows(i => atomName(i) ?? `A${i + 1}`),
        element_symbol: atomRows(i => symbol(i) ?? "C"),
        formal_charge: atomRows(i => charge(i) ?? 0),
        residue_index: atomRows(i => group(i) ?? 0),
        chain_index: atomRows(i => chain(i) ?? 0),
        unassigned_scope_atoms: { group: unassigned(group), chain: unassigned(chain) },
        residue_id: atomRows(i => residueId(group(i)) ?? 1),
        residue_name: atomRows(i => residueName(group(i)) ?? "RES"),
        group_type: atomRows(i => groupType(group(i)) ?? ""),
        chain_id: atomRows(i => chainId(chain(i)) ?? "A"),
        molecule_id: atomRows(i => molecule(i) ?? 0),
        molecule_name: atomRows(i => moleculeName(molecule(i)) ?? "Molecule"),
        entity_index: entityIndex,
        entity_id: atomRows(i => entityId(entityIndex[i]) ?? "1"),
        component_id: atomRows(i => component(i) ?? 0),
        component_name: atomRows(i => componentName(component(i)) ?? "Component"),
    };
    if (entityType && atoms.group_type!.includes("terminal capping")) {
        atoms.entity_types = expand(rows.entity, entityType);
    }
    return { atoms, bonds };
}
