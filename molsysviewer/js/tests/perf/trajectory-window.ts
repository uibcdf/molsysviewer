/** Private scale experiment. Only the binary frame cache is bounded. */
import {
    ARRAY_NATIVE_PROTOCOL_VERSION, decodeStructuralArraySet,
    type ArrayNativeMolSysMetadata, type StructuralArrayDescriptor,
} from "../../src/messages/array-native-transport";

type Frame = ReturnType<typeof decodeStructuralArraySet>;
type RangeReader = (buffer: number, offset: number, bytes: number, signal: AbortSignal) => Promise<ArrayBuffer>;

export type FrameSource = {
    metadata: Pick<ArrayNativeMolSysMetadata, "protocol_version" | "n_atoms" | "n_structures" | "structural_arrays">;
    // Local positions may repeat or reorder full-source structure indices.
    indices: readonly number[];
    read: RangeReader;
};

function prepare(source: FrameSource, budget: number) {
    const { n_structures: count, n_atoms: atoms, structural_arrays: arrays, protocol_version } = source.metadata;
    if (protocol_version !== ARRAY_NATIVE_PROTOCOL_VERSION || !Number.isSafeInteger(count) || count < 1
        || !Number.isSafeInteger(atoms) || atoms < 1) throw new RangeError("Invalid frame source");
    const indices = Array.from(source.indices);
    if (!indices.length || indices.some(i => !Number.isSafeInteger(i) || i < 0 || i >= count)) {
        throw new RangeError("Invalid source index");
    }
    const descriptors = arrays.map((descriptor): StructuralArrayDescriptor => {
        const bytes = descriptor.byte_length / count;
        if (descriptor.shape[0] !== count || !Number.isSafeInteger(descriptor.byte_length)
            || !Number.isSafeInteger(bytes) || bytes < 1) {
            throw new RangeError("Invalid structural array extent");
        }
        return { ...descriptor, shape: [1, ...descriptor.shape.slice(1)], byte_length: bytes };
    }).sort((a, b) => a.buffer_index - b.buffer_index);
    if (descriptors.some((d, i) => d.buffer_index !== i)) throw new RangeError("Invalid buffer indices");
    const frameBytes = descriptors.reduce((sum, d) => sum + d.byte_length, 0);
    if (!Number.isSafeInteger(budget) || !frameBytes || frameBytes > budget) {
        throw new RangeError("Budget must fit at least one frame");
    }
    return { atoms, indices, descriptors, frameBytes, read: source.read };
}

export class TrajectoryWindow {
    private source: ReturnType<typeof prepare>;
    private readonly cache = new Map<number, Frame>();
    private pending?: AbortController;

    constructor(source: FrameSource, readonly budgetBytes: number) {
        this.source = prepare(source, budgetBytes);
    }

    get residentBytes() { return this.cache.size * this.source.frameBytes; }
    get residentIndices() { return [...this.cache.keys()]; }

    cancel() {
        this.pending?.abort();
        this.pending = undefined;
    }

    replace(source: FrameSource) {
        const next = prepare(source, this.budgetBytes);
        this.cancel();
        this.cache.clear();
        this.source = next;
    }

    /** Consumers borrow a frame. Their own references and network buffers are outside the cache. */
    async seek(position: number) {
        const { indices, descriptors, atoms, frameBytes, read } = this.source;
        const index = indices[position];
        if (!Number.isSafeInteger(position) || index === undefined) throw new RangeError("Invalid local position");
        this.cancel();
        const hit = this.cache.get(index);
        if (hit) {
            this.cache.delete(index);
            this.cache.set(index, hit);
            return { position, index, frame: hit, hit: true };
        }
        const request = this.pending = new AbortController();
        try {
            const buffers = await Promise.all(descriptors.map(async d => {
                const size = d.byte_length;
                const buffer = await read(d.buffer_index, index * size, size, request.signal);
                return new DataView(buffer);
            }));
            // A provider can finish after cancellation, even after a replacement
            // that uses the same source index. Never publish those bytes.
            request.signal.throwIfAborted();
            const frame = decodeStructuralArraySet(descriptors, buffers, atoms, 1);
            while (this.residentBytes + frameBytes > this.budgetBytes) {
                this.cache.delete(this.cache.keys().next().value!);
            }
            this.cache.set(index, frame);
            return { position, index, frame, hit: false };
        } catch (error) {
            request.abort();
            throw error;
        } finally {
            if (this.pending === request) this.pending = undefined;
        }
    }
}
