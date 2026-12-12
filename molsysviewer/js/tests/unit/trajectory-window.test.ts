import assert from "node:assert/strict";
import test from "node:test";

import { TrajectoryWindow, type FrameSource } from "../perf/trajectory-window";

function source(indices = [2, 0, 1], withTime = false): FrameSource {
    const buffers = [
        new Float32Array([1, 2, 3, 4, 5, 6, 7, 8, 9]).buffer,
        new Float64Array([0, 1 / 3, 7.5]).buffer,
    ];
    const metadata: FrameSource["metadata"] = {
        protocol_version: 1, n_atoms: 1, n_structures: 3,
        structural_arrays: [{
            kind: "coordinates", dtype: "float32", shape: [3, 3, 1], layout: "structure-planar-c",
            units: "angstrom", endianness: "little", buffer_index: 0, byte_length: 36,
        }],
    };
    if (withTime) metadata.structural_arrays.unshift({
        kind: "time", dtype: "float64", shape: [3], layout: "structure-major-c",
        units: "ps", endianness: "little", buffer_index: 1, byte_length: 24,
    });
    return { metadata, indices, read: async (i, offset, size) => buffers[i].slice(offset, offset + size) };
}

test("the window limits owned bytes and preserves a repeated nonconsecutive source map", async () => {
    const indices = [2, 0, 2, 1];
    const cache = new TrajectoryWindow(source(indices), 25);
    indices.fill(0);
    const first = await cache.seek(0);
    assert.deepEqual([...first.frame.coordinates], [7, 8, 9]);
    assert.equal(first.frame.box, undefined);
    assert.equal(first.frame.time, undefined);
    assert.equal(first.frame.coordinates.buffer.byteLength, 12);
    await cache.seek(1);
    const repeated = await cache.seek(2);
    assert.equal(repeated.index, 2);
    assert.equal(repeated.position, 2);
    assert.equal(repeated.hit, true);
    await cache.seek(3);
    assert.deepEqual(cache.residentIndices, [2, 1]);
    assert.equal(cache.residentBytes, 24);
    assert.equal((await cache.seek(1)).hit, false);
});

test("time keeps float64 precision without a box, including across source replacement", async () => {
    const cache = new TrajectoryWindow(source(), 24);
    await cache.seek(2);
    cache.replace(source([1], true));
    assert.equal(cache.residentBytes, 0);
    const { frame, hit } = await cache.seek(0);
    assert.equal(hit, false);
    assert.deepEqual([...frame.coordinates], [4, 5, 6]);
    assert.equal(frame.time?.[0], 1 / 3);
    assert.equal(frame.box, undefined);
    assert.equal(cache.residentBytes, 20);
});

test("a delayed response cannot replace the same index of a new trajectory", async () => {
    let release!: (bytes: ArrayBuffer) => void;
    const cache = new TrajectoryWindow({
        ...source(), read: () => new Promise(resolve => { release = resolve; }),
    }, 12);
    const old = cache.seek(0);
    cache.replace(source());
    const current = await cache.seek(0);
    release(new Float32Array([10, 11, 12]).buffer);
    await assert.rejects(old, { name: "AbortError" });
    assert.equal((await cache.seek(0)).frame, current.frame);
});

test("a cache hit cancels an in-flight miss, and explicit cancellation is idempotent", async () => {
    const cache = new TrajectoryWindow(source(), 12);
    await cache.seek(0);
    const superseded = cache.seek(1);
    await cache.seek(0);
    await assert.rejects(superseded, { name: "AbortError" });
    const cancelled = cache.seek(2);
    cache.cancel();
    cache.cancel();
    await assert.rejects(cancelled, { name: "AbortError" });
    assert.deepEqual(cache.residentIndices, [2]);
});

test("invalid positions, incomplete bytes and insufficient budgets cannot publish or evict a valid frame", async () => {
    assert.throws(() => new TrajectoryWindow(source(), 11), /Budget/);
    assert.throws(() => new TrajectoryWindow(source([3]), 12), /source index/);
    const input = source();
    const cache = new TrajectoryWindow({
        ...input, read: async (i, offset, bytes, signal) =>
            offset === 0 ? new ArrayBuffer(8) : input.read(i, offset, bytes, signal),
    }, 12);
    await cache.seek(0);
    await assert.rejects(cache.seek(3), /local position/);
    await assert.rejects(cache.seek(1), /byte length/);
    assert.throws(() => cache.replace(source([1], true)), /Budget/);
    assert.deepEqual(cache.residentIndices, [2]);
});
