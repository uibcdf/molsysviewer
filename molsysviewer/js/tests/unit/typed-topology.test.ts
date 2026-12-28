import assert from "node:assert/strict";
import test from "node:test";

import { decodeTypedTopology, type TopologyDescriptor } from "../../src/messages/typed-topology";

function fixture() {
    const header: TopologyDescriptor = {
        version: 2, endianness: "little",
        rows: { atom: 3, group: 1, chain: 0, molecule: 0, component: 0, entity: 0, bond: 1 },
        columns: {
            atom_id: { dtype: "uint16", values: 0 },
            atom_name: { dtype: "uint8", values: 1, dictionary: { offsets: 2, utf8: 3 }, validity: 4 },
            residue_index: { dtype: "uint8", values: 5, validity: 6 },
            chain_index: null, residue_name: null, residue_id: null, group_type: null,
            chain_id: null, molecule_id: null, molecule_name: null, entity_index: null, entity_id: null,
            component_id: null, component_name: null, element_symbol: null, formal_charge: null,
            indexA: { dtype: "uint8", values: 7 }, indexB: { dtype: "uint8", values: 8 },
        },
    };
    const bytes = (...values: number[]) => new DataView(new Uint8Array(values).buffer);
    const buffers = [
        new DataView(new Uint8Array([9, 0, 0, 0, 1, 1, 1, 9]).buffer, 1, 6),
        bytes(0, 1, 0), new DataView(new Uint32Array([0, 2, 2]).buffer),
        bytes(0xce, 0xb1), bytes(3), bytes(0, 0, 0), bytes(5), bytes(1), bytes(0),
    ];
    return { header, buffers };
}

test("typed topology preserves zero, blank, unaligned views, utf8 and partial membership", () => {
    const { header, buffers } = fixture();
    const { atoms, bonds } = decodeTypedTopology(header, buffers, 3);
    assert.deepEqual(atoms.atom_id, [0, 256, 257]);
    assert.deepEqual(atoms.atom_name, ["α", "", null]);
    assert.deepEqual(atoms.element_symbol, [null, null, null]);
    assert.deepEqual(atoms.unassigned_scope_atoms, { group: [1], chain: "all" });
    assert.deepEqual(bonds, { indexA: [1], indexB: [0] });
});

test("typed topology rejects malformed or ambiguous inputs before model construction", () => {
    const mutations: ((f: ReturnType<typeof fixture>) => void)[] = [
        f => f.header.version++,
        f => f.header.rows.atom++,
        f => f.header.rows.group = 0,
        f => f.header.columns.atom_id!.values = 2,
        f => f.header.columns.indexB!.values = 7,
        f => f.header.columns.indexA = null,
        f => f.header.columns.charge = null,
        f => delete f.header.columns.chain_id,
        f => delete f.header.columns.atom_name!.dictionary,
        f => f.buffers[1].setUint8(0, 2),
        f => f.buffers[2].setUint32(4, 3, true),
        f => f.buffers[3].setUint8(0, 0xff),
        f => f.buffers[4] = new DataView(new ArrayBuffer(0)),
        f => f.buffers[7].setUint8(0, 3),
        f => f.buffers.push(f.buffers[0]),
        f => f.buffers.pop(),
    ];
    for (const change of mutations) {
        const f = fixture();
        change(f);
        assert.throws(() => decodeTypedTopology(f.header, f.buffers, 3), /topology|encoded data/i);
    }
});
