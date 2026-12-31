import assert from "node:assert/strict";
import test from "node:test";

import {
    ArrayNativeStreamReceiver,
    bindStreamEventToEndpoint,
} from "../../src/messages/array-native-stream";
import type {
    StructureDataBeginMessage,
    StructureDataChunkMessage,
} from "../../src/messages/array-native-transport";

const identity = {
    viewer_id: "view-a",
    session_id: "session-a",
    stream_id: "structures:main",
};

function begin(generation = 1): StructureDataBeginMessage {
    return {
        op: "structure_data_begin",
        protocol_version: 1,
        ...identity,
        generation,
        chunk_count: 2,
        metadata: {
            protocol_version: 1,
            n_atoms: 2,
            n_structures: 2,
            atoms: { atom_id: [1, 2] },
            structural_arrays: [{
                kind: "coordinates",
                dtype: "float32",
                shape: [2, 3, 2],
                layout: "structure-planar-c",
                units: "angstrom",
                endianness: "little",
                buffer_index: 0,
                byte_length: 12 * 4,
            }],
        },
    };
}

function chunk(
    chunkId: number,
    start: number,
    values: number[],
    generation = 1,
): [StructureDataChunkMessage, DataView[]] {
    const coordinates = new Float32Array(values);
    return [{
        op: "structure_data_chunk",
        protocol_version: 1,
        ...identity,
        generation,
        chunk_id: chunkId,
        structure_start: start,
        structure_count: 1,
        structural_arrays: [{
            kind: "coordinates",
            dtype: "float32",
            shape: [1, 3, 2],
            layout: "structure-planar-c",
            units: "angstrom",
            endianness: "little",
            buffer_index: 0,
            byte_length: coordinates.byteLength,
        }],
    }, [new DataView(coordinates.buffer)]];
}

test("array-native stream assembles contiguous chunks, acknowledges, and releases", async () => {
    const events: Record<string, unknown>[] = [];
    const completed: number[][] = [];
    const receiver = new ArrayNativeStreamReceiver(
        event => events.push(event),
        async (_message, payload) => completed.push([...payload.coordinates]),
    );
    const first = chunk(0, 0, [0, 1, 2, 3, 4, 5]);
    const second = chunk(1, 1, [6, 7, 8, 9, 10, 11]);

    await receiver.handle(begin());
    await receiver.handle(...first);
    await receiver.handle(...second);

    assert.deepEqual(
        events.map(event => event.event),
        [
            "structure_data_begin_ack",
            "structure_data_chunk_ack",
            "structure_data_chunk_ack",
            "structure_data_complete",
        ],
    );
    assert.deepEqual(completed, [[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11]]);
    await assert.rejects(
        receiver.handle(...second),
        /Late array-native chunk has no active generation/,
    );
});

test("array-native acknowledgements preserve popup endpoint identity", async () => {
    const events: Record<string, unknown>[] = [];
    const receiver = new ArrayNativeStreamReceiver(
        event => events.push(event),
        async () => undefined,
    );
    const targetedBegin = begin();
    targetedBegin.target_endpoint_id = "canvas-popup-7";
    const targetedChunk = chunk(0, 0, [0, 1, 2, 3, 4, 5]);
    targetedChunk[0].target_endpoint_id = "canvas-popup-7";

    await receiver.handle(targetedBegin);
    await receiver.handle(...targetedChunk);

    assert.equal(events[0].target_endpoint_id, "canvas-popup-7");
    assert.equal(events[1].target_endpoint_id, "canvas-popup-7");
});

test("array-native receiver accepts successive generations for one endpoint", async () => {
    const completed: number[] = [];
    const receiver = new ArrayNativeStreamReceiver(
        () => undefined,
        async beginMessage => { completed.push(beginMessage.generation); },
    );

    await receiver.handle(begin(1));
    await receiver.handle(...chunk(0, 0, [0, 1, 2, 3, 4, 5], 1));
    await receiver.handle(...chunk(1, 1, [6, 7, 8, 9, 10, 11], 1));
    await receiver.handle(begin(2));
    await receiver.handle(...chunk(0, 0, [12, 13, 14, 15, 16, 17], 2));
    await receiver.handle(...chunk(1, 1, [18, 19, 20, 21, 22, 23], 2));

    assert.deepEqual(completed, [1, 2]);
});

test("the host binds a popup acknowledgement to its authenticated source endpoint", () => {
    assert.deepEqual(
        bindStreamEventToEndpoint(
            { event: "structure_data_begin_ack", target_endpoint_id: "forged-popup" },
            "authenticated-popup",
        ),
        {
            event: "structure_data_begin_ack",
            target_endpoint_id: "authenticated-popup",
        },
    );
});

test("array-native stream rejects duplicate or out-of-order chunks", async () => {
    const events: Record<string, unknown>[] = [];
    const receiver = new ArrayNativeStreamReceiver(
        event => events.push(event),
        async () => undefined,
    );
    const second = chunk(1, 1, [6, 7, 8, 9, 10, 11]);

    await receiver.handle(begin());
    await assert.rejects(
        receiver.handle(...second),
        /Duplicate, out-of-order, or non-contiguous/,
    );
    assert.equal(events.at(-1)?.event, "structure_data_error");
});

test("array-native stream rejects stale generations and cross-viewer replacement", async () => {
    const receiver = new ArrayNativeStreamReceiver(
        () => undefined,
        async () => undefined,
    );
    await receiver.handle(begin(2));

    await assert.rejects(receiver.handle(begin(2)), /Stale array-native generation/);
    await receiver.handle(...chunk(0, 0, [0, 1, 2, 3, 4, 5], 2));
    const foreign = begin(3);
    foreign.viewer_id = "view-b";
    await assert.rejects(
        receiver.handle(foreign),
        /identity does not belong to this endpoint/,
    );
});

test("array-native stream rejects structural array kinds outside the protocol", async () => {
    const receiver = new ArrayNativeStreamReceiver(
        () => undefined,
        async () => undefined,
    );
    const invalid = begin();
    invalid.metadata.structural_arrays[0].kind = "velocities" as "coordinates";

    await assert.rejects(
        receiver.handle(invalid),
        /Unsupported structural array kind velocities/,
    );
});

test("array-native cancellation releases partial arrays and rejects late chunks", async () => {
    const receiver = new ArrayNativeStreamReceiver(
        () => undefined,
        async () => undefined,
    );
    await receiver.handle(begin());
    await receiver.handle({
        op: "structure_data_cancel",
        ...identity,
        generation: 1,
        reason: "replaced",
    });

    await assert.rejects(
        receiver.handle(...chunk(0, 0, [0, 1, 2, 3, 4, 5])),
        /Late array-native chunk has no active generation/,
    );
});

for (const foreign of [
    { viewer_id: "view-b" }, { session_id: "session-b" }, { stream_id: "structures:other" },
    { target_endpoint_id: "popup-b" }, { target_endpoint_id: undefined },
]) {
    test(`array-native foreign ${Object.keys(foreign)[0]}=${Object.values(foreign)[0]} cannot drop a partial popup transfer`, async () => {
        const completed: number[][] = [];
        const relayed: Record<string, unknown>[] = [];
        const receiver = new ArrayNativeStreamReceiver(event => {
            relayed.push(bindStreamEventToEndpoint(event, "popup-a"));
        }, async (_, data) => {
            completed.push([...data.coordinates]);
        });
        const target = { target_endpoint_id: "popup-a" };
        await receiver.handle({ ...begin(), ...target });
        const [first, a] = chunk(0, 0, [0, 1, 2, 3, 4, 5]);
        const [last, b] = chunk(1, 1, [6, 7, 8, 9, 10, 11]);
        await receiver.handle({ ...first, ...target }, a);
        await assert.rejects(receiver.handle({ ...begin(2), ...target, ...foreign }), /does not belong/);
        await receiver.handle({ op: "structure_data_cancel", ...identity, ...target, ...foreign, generation: 1 });
        await assert.rejects(receiver.handle({ ...last, ...target, ...foreign }, b), /identity or generation/);
        await receiver.handle({ ...last, ...target }, b);
        assert.deepEqual(completed, [[0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11]]);
        assert.deepEqual(relayed.map(event => event.event), [
            "structure_data_begin_ack", "structure_data_chunk_ack", "structure_data_chunk_ack", "structure_data_complete",
        ]);
    });
}

test("array-native reports a current load failure once and accepts the next generation", async () => {
    const events: string[] = [];
    const receiver = new ArrayNativeStreamReceiver(event => events.push(String(event.event)), async message => {
        if (message.generation === 1) throw new Error("current load failed");
    });
    await receiver.handle(begin());
    await receiver.handle(...chunk(0, 0, [0, 1, 2, 3, 4, 5]));
    await assert.rejects(receiver.handle(...chunk(1, 1, [6, 7, 8, 9, 10, 11])), /current load failed/);
    assert.deepEqual(events, ["structure_data_begin_ack", "structure_data_chunk_ack",
        "structure_data_chunk_ack", "structure_data_error"]);
    await receiver.handle(begin(2));
    await receiver.handle(...chunk(0, 0, [0, 1, 2, 3, 4, 5], 2));
    await receiver.handle(...chunk(1, 1, [6, 7, 8, 9, 10, 11], 2));
    assert.equal(events.at(-1), "structure_data_complete");
});

for (const action of ["cancel", "replace", "dispose", "dispose and reject"]) {
    test(`array-native ${action} retires outstanding completion even on generation reuse`, async () => {
        const events: string[] = [];
        let release!: () => void;
        const gate = new Promise<void>(resolve => { release = resolve; });
        let loads = 0;
        const receiver = new ArrayNativeStreamReceiver(event => events.push(String(event.event)), async () => {
            if (++loads !== 1) return;
            await gate;
            if (action === "dispose and reject") throw new Error("old load failed");
        });
        await receiver.handle(begin());
        await receiver.handle(...chunk(0, 0, [0, 1, 2, 3, 4, 5]));
        const retired = receiver.handle(...chunk(1, 1, [6, 7, 8, 9, 10, 11]));
        if (action === "cancel") {
            await receiver.handle({ op: "structure_data_cancel", ...identity, generation: 1 });
        } else if (action.startsWith("dispose")) {
            receiver.dispose();
        }
        const next = action.startsWith("dispose") ? 1 : 2;
        if (action !== "cancel") await receiver.handle(begin(next));
        events.length = 0;
        release();
        if (action === "dispose and reject") await assert.rejects(retired, /old load failed/);
        else await retired;
        assert.deepEqual(events, []);
        if (action === "cancel") await receiver.handle(begin(next));
        await receiver.handle(...chunk(0, 0, [0, 1, 2, 3, 4, 5], next));
        await receiver.handle(...chunk(1, 1, [6, 7, 8, 9, 10, 11], next));
        assert.equal(events.at(-1), "structure_data_complete");
        assert.equal(loads, 2);
    });
}
