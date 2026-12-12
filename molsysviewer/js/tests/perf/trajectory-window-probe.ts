import { TrajectoryWindow, type FrameSource } from "./trajectory-window";

/** Run independently of the eager controller so its backing arrays cannot serve a cache hit. */
export async function profileTrajectoryWindow(metadataUrl: string, urls: string[]) {
    const metadata: FrameSource["metadata"] = await (await fetch(metadataUrl)).json();
    const count = metadata.n_structures;
    if (count < 4) throw new Error("The window probe needs four or more structures");
    const order = Array.from({ length: count }, (_, i) => i).sort((a, b) => a % 2 - b % 2 || b - a);
    const indices = [...order, order[0]];
    const frameBytes = metadata.structural_arrays.reduce((sum, d) => sum + d.byte_length, 0) / count;
    let requests = 0;
    let received = 0;
    const range = async (buffer: number, offset: number, size: number, signal?: AbortSignal, hold = false) => {
        const end = offset + size - 1;
        const expected = metadata.structural_arrays.find(d => d.buffer_index === buffer)!;
        requests++;
        const response = await fetch(urls[buffer] + (hold ? "?hold" : ""), {
            headers: { Range: `bytes=${offset}-${end}` }, cache: "no-store", signal,
        });
        if (response.status !== 206 ||
            response.headers.get("Content-Range") !== `bytes ${offset}-${end}/${expected.byte_length}`) {
            throw new Error("The source did not return the requested range");
        }
        return response;
    };
    const read: FrameSource["read"] = async (...args) => {
        const bytes = await (await range(...args)).arrayBuffer();
        received += bytes.byteLength;
        return bytes;
    };
    const source = { metadata, indices, read };
    const cache = new TrajectoryWindow(source, 2 * frameBytes);
    const observations = [];
    const positions = [0, 1, count, ...order.map((_, i) => i).slice(2), 0];
    for (const position of positions) {
        const start = performance.now();
        const { index, frame, hit } = await cache.seek(position);
        const ms = performance.now() - start;
        if (index !== indices[position] || hit !== (position === count) || cache.residentBytes > cache.budgetBytes) {
            throw new Error("Invalid window mapping, reuse or residency");
        }
        const hashes: string[] = [];
        for (const descriptor of metadata.structural_arrays) {
            const bytes = frame[descriptor.kind]!;
            if (bytes.buffer.byteLength !== bytes.byteLength) throw new Error("Oversize backing array");
            const digest = await crypto.subtle.digest("SHA-256", bytes.buffer as ArrayBuffer);
            hashes[descriptor.buffer_index] = Array.from(new Uint8Array(digest), b => b.toString(16).padStart(2, "0")).join("");
        }
        observations.push({ position, index, hit, ms, hashes, bytes: cache.residentBytes, resident: cache.residentIndices });
    }
    const traffic = { requests, received };
    const expectAbort = async (operation: Promise<unknown>) => {
        try { await operation; } catch (error) {
            if (error instanceof DOMException && error.name === "AbortError") return;
            throw error;
        }
        throw new Error("A retired request published a frame");
    };

    // Deliver HTTP headers but withhold the body until the browser aborts it.
    let cancelledAt: number | undefined;
    cache.replace({ ...source, read: async (buffer, offset, size, signal) => {
        const response = await range(buffer, offset, size, signal, true);
        const bytes = response.arrayBuffer();
        if (cancelledAt === undefined) {
            cancelledAt = performance.now();
            cache.cancel();
        }
        return bytes;
    } });
    await expectAbort(cache.seek(0));
    const cancellationMs = performance.now() - cancelledAt!;
    if (cancelledAt === undefined || cache.residentBytes) throw new Error("Cancelled request entered cache");

    // This source deliberately completes all its reads after losing ownership.
    cache.replace({ ...source, read: async (buffer, offset, size) =>
        (await range(buffer, offset, size)).arrayBuffer() });
    const late = expectAbort(cache.seek(0));
    cache.replace({ ...source, indices: [indices[1]] });
    const current = await cache.seek(0);
    await late;
    if (current.index !== indices[1] || cache.residentIndices.length !== 1 ||
        cache.residentIndices[0] !== current.index) throw new Error("Stale frame survived source replacement");
    return {
        indices, budgetBytes: cache.budgetBytes, observations, traffic,
        cancellationMs, afterReplacement: cache.residentIndices,
    };
}
