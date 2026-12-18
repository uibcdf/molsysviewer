import type { ImagePass } from "molstar/lib/mol-canvas3d/passes/image";
import type { RuntimeContext } from "molstar/lib/mol-task";

export type ImageIllumination = { mode: "ssgi"; iterations: number; denoise: boolean };
export type IlluminationRecord = ImageIllumination & { schedule: "ssgi-ramp-v1"; sample_level: number };

export function imageIllumination(value: unknown): ImageIllumination {
    const data = value as Partial<ImageIllumination> | null;
    const count = data?.iterations;
    if (data?.mode !== "ssgi" || typeof data.denoise !== "boolean" || typeof count !== "number"
        || !Number.isInteger(count) || count < 4 || count > 256 || (count & (count - 1)) !== 0
        || Object.keys(data).some(key => !["mode", "iterations", "denoise"].includes(key))) {
        throw new Error("Expected SSGI illumination, a power of two from 4 to 256 iterations and a denoise flag.");
    }
    return { mode: "ssgi", iterations: count, denoise: data.denoise };
}

/** Own the final pass read. Another screenshot helper read would reset illumination.
 * Mol* 5.13.1 reports a maximum before tracing and a completed count after each
 * iteration when shouldUpdate is true. Observe all counts but throttle UI refreshes.
 * An unsupported ordinary fallback or an incomplete pass cannot produce a receipt.
 */
export async function illuminatedImage(
    pass: ImagePass, ctx: RuntimeContext, size: { width: number; height: number; viewport?: Parameters<ImagePass["getImageData"]>[3] },
    requested: ImageIllumination, signal: AbortSignal, onProgress?: (completed: number) => void,
): Promise<{ data: ImageData; record: IlluminationRecord }> {
    const previous = pass.props.illumination;
    const sampling = pass.props.multiSample;
    const settings = {
        ...previous, enabled: true, maxIterations: Math.log2(requested.iterations), denoise: requested.denoise,
        // Zero FPS makes the native time budget unbounded. Steps ramp by one
        // per iteration from 16 to 32, then refinements increase from 1 to 4.
        targetFps: 0, steps: 32, refineSteps: 4, rendersPerFrame: [1, 1] as [number, number],
    };
    let started = false, completed = 0;
    function checkPass() {
        signal.throwIfAborted();
        if (pass.props.illumination !== settings || pass.props.multiSample !== sampling) {
            throw new Error("The image pass changed during SSGI tracing.");
        }
    }
    const progress: RuntimeContext = {
        isSynchronous: ctx.isSynchronous,
        get shouldUpdate() { checkPass(); return true; },
        update(event) {
            checkPass();
            if (!event || typeof event === "string") throw new Error("Missing SSGI tracing progress.");
            if (!started) {
                if (event.max !== requested.iterations) throw new Error("Unexpected SSGI iteration budget.");
                started = true;
                onProgress?.(0);
                return ctx.update({ ...event, current: 0 });
            }
            if (event.current !== completed + 1 || event.max !== undefined) {
                throw new Error("Unexpected SSGI iteration sequence.");
            }
            completed++;
            if (ctx.shouldUpdate || completed === requested.iterations || (onProgress && completed === 1)) {
                onProgress?.(completed);
                return ctx.update(event);
            }
        },
    };
    pass.setProps({ illumination: settings });
    try {
        const data = await pass.getImageData(progress, size.width, size.height, size.viewport);
        checkPass();
        if (completed !== requested.iterations) throw new Error("Mol* did not complete the requested SSGI pass.");
        const record: IlluminationRecord = {
            mode: "ssgi", iterations: completed, denoise: settings.denoise, schedule: "ssgi-ramp-v1",
            sample_level: sampling.mode === "off" ? 0 : sampling.sampleLevel,
        };
        return { data, record };
    } finally {
        pass.setProps({ illumination: previous });
    }
}
