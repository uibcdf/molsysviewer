import type { Canvas3D, Canvas3DContext } from "molstar/lib/mol-canvas3d/canvas3d";

/** A collection candidate must keep the same live context through its draw acknowledgement.
 * The outgoing tab and restoration of a visible canvas remain independent.
 */
export async function guardCollectionDraw<T>(context: Canvas3DContext | undefined, parent: AbortSignal,
    draw: (signal: AbortSignal) => Promise<T>): Promise<T> {
    parent.throwIfAborted();
    const error = () => new Error("The collection canvas was lost.");
    if (!context || context.webgl.isContextLost) throw error();
    const lost = new AbortController();
    const signal = AbortSignal.any([parent, lost.signal]);
    const subscription = context.contextLost?.subscribe(() => lost.abort(error()));
    try {
        const result = await draw(signal);
        signal.throwIfAborted();
        // gl.isContextLost() can become true before the browser dispatches the event.
        if (context.webgl.isContextLost) throw error();
        return result;
    } finally {
        subscription?.unsubscribe();
    }
}

/** Read synchronously inside a fresh completed draw, before later state advances.
 * The reader must not change the scene or return an asynchronous operation.
 */
export async function readCanvasDraw<T>(canvas: Canvas3D, read: () => T, timeoutMs = 30000,
    signal?: AbortSignal, ready?: () => boolean): Promise<T> {
    return new Promise<T>((resolve, reject) => {
        let requested = false;
        let settled = false;
        let subscription: { unsubscribe(): void } | undefined;
        let timer: ReturnType<typeof setTimeout> | undefined;
        const finish = (outcome: { value: T } | { error: unknown }) => {
            if (settled) return;
            settled = true;
            if (timer !== undefined) clearTimeout(timer);
            subscription?.unsubscribe();
            signal?.removeEventListener("abort", abort);
            if ("error" in outcome) reject(outcome.error); else resolve(outcome.value);
        };
        const abort = () => finish({ error: new DOMException("Canvas draw wait cancelled.", "AbortError") });
        if (signal?.aborted) { abort(); return; }
        signal?.addEventListener("abort", abort, { once: true });
        timer = setTimeout(() => finish({ error: new Error("Canvas did not finish drawing.") }), timeoutMs);
        try {
            subscription = canvas.didDraw.subscribe(() => {
                if (!requested || settled) return;
                try {
                    if (ready && !ready()) {
                        // A dependency can become ready without changing native
                        // geometry (for example an evaluated-empty result).
                        // Keep the next native draw requested; no extra clock,
                        // fabricated frame or playback pause is introduced.
                        canvas.requestDraw();
                        return;
                    }
                    finish({ value: read() });
                } catch (error) { finish({ error }); }
            });
            if (settled) { subscription.unsubscribe(); return; }
            requested = true;
            canvas.requestDraw();
        } catch (error) {
            finish({ error });
        }
    });
}

/** Request and await a fresh completed draw, ignoring the subject's replayed frame. */
export async function waitForCanvasDraw(canvas: Canvas3D, timeoutMs = 30000, signal?: AbortSignal): Promise<void> {
    await readCanvasDraw(canvas, () => undefined, timeoutMs, signal);
}
