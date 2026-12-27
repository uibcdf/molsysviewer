import type { Camera } from "molstar/lib/mol-canvas3d/camera";
import { IlluminationPass } from "molstar/lib/mol-canvas3d/passes/illumination";
import type { PluginContext } from "molstar/lib/mol-plugin/context";
import { Task } from "molstar/lib/mol-task";
import { waitForImageAssets } from "../plugin/image-assets";
import { imageIllumination, illuminatedImage, type ImageIllumination, type IlluminationRecord } from "../plugin/image-illumination";
import { drawMovieOverlays, type MovieOverlaySnapshot } from "../ui/movie-overlay-composition";
import { cameraSyncFingerprint } from "./camera-sync";
import type { SceneHandlers } from "./handlers/scene-handlers";

export type ViewportImageOptions = {
    width?: number;
    height?: number;
    scale?: number;
    transparent?: boolean;
    preset?: string;
    cameraSnapshot?: Camera.Snapshot;
    sampleLevel?: number;
    illumination?: ImageIllumination;
    onIllumination?: (record: IlluminationRecord) => void;
    onIlluminationProgress?: (completed: number) => void;
    signal?: AbortSignal;
    movieOverlays?: MovieOverlaySnapshot;
    nativeViewport?: boolean;
    onSize?: (width: number, height: number) => void;
};

export type ViewportImageResult = string | undefined | {
    success: false;
    error_type: string;
    message: string;
    requested_width: number;
    requested_height: number;
    max_renderbuffer_size?: number;
    max_viewport_width?: number;
    max_viewport_height?: number;
};

type Source = {
    plugin: PluginContext;
    scene: Pick<SceneHandlers, "isDarkMode" | "toggleBackground">;
    getCameraSnapshot(): Camera.Snapshot | undefined;
    setCameraSnapshot(snapshot: Camera.Snapshot, duration: number): Promise<void>;
};

/** One reservation per native screenshot helper, held through restoration even on cancellation. */
export class ViewportImageRenderer {
    private pending = false;
    private readonly lifetime = new AbortController();

    private get closed(): boolean { return this.lifetime.signal.aborted; }

    dispose(): void { this.lifetime.abort(); }

    async render(source: Source, unavailable: boolean, options: ViewportImageOptions = {}, comparison = false): Promise<ViewportImageResult> {
        const width = Number(options.width);
        const height = Number(options.height);
        const scale = Number(options.scale);
        const validScale = Number.isFinite(scale) && scale > 0 ? scale : 1;
        const useCustomResolution = Number.isFinite(width) && width > 0 && Number.isFinite(height) && height > 0;
        const viewportWidth = source.plugin.canvas3d?.webgl.gl.drawingBufferWidth ?? 0;
        const viewportHeight = source.plugin.canvas3d?.webgl.gl.drawingBufferHeight ?? 0;
        const targetWidth = useCustomResolution ? width : viewportWidth;
        const targetHeight = useCustomResolution ? height : viewportHeight;
        const scaledWidth = Math.max(1, Math.round(targetWidth * validScale));
        const scaledHeight = Math.max(1, Math.round(targetHeight * validScale));
        options.onSize?.(scaledWidth, scaledHeight);
        if (unavailable || this.closed) return {
            success: false, error_type: "NoLiveCanvas", message: "PNG export needs its originating molecular canvas.",
            requested_width: scaledWidth, requested_height: scaledHeight,
        };
        if (comparison) return {
            success: false, error_type: "COMPARISON_IMAGE_UNSUPPORTED",
            message: "PNG export needs a single viewport. Open the comparison in a live session and close it first.",
            requested_width: scaledWidth, requested_height: scaledHeight,
        };
        if (this.pending) return {
            success: false, error_type: "IMAGE_EXPORT_BUSY", message: "A canvas image export is already running.",
            requested_width: scaledWidth, requested_height: scaledHeight,
        };
        const gl = source.plugin.canvas3d?.webgl?.gl as WebGLRenderingContext | WebGL2RenderingContext | undefined;
        if (gl) {
            const maxRenderbufferSize = Number(gl.getParameter(gl.MAX_RENDERBUFFER_SIZE));
            const viewportDims = gl.getParameter(gl.MAX_VIEWPORT_DIMS) as ArrayLike<number> | undefined;
            const maxViewportWidth = viewportDims ? Number(viewportDims[0]) : Number.NaN;
            const maxViewportHeight = viewportDims ? Number(viewportDims[1]) : Number.NaN;
            const exceedsRenderbuffer = Number.isFinite(maxRenderbufferSize)
                && (scaledWidth > maxRenderbufferSize || scaledHeight > maxRenderbufferSize);
            const exceedsViewport = Number.isFinite(maxViewportWidth) && Number.isFinite(maxViewportHeight)
                && (scaledWidth > maxViewportWidth || scaledHeight > maxViewportHeight);
            if (exceedsRenderbuffer || exceedsViewport) {
                const limits = [
                    Number.isFinite(maxRenderbufferSize) ? "MAX_RENDERBUFFER_SIZE=" + maxRenderbufferSize : undefined,
                    Number.isFinite(maxViewportWidth) && Number.isFinite(maxViewportHeight) ? "MAX_VIEWPORT_DIMS=" + maxViewportWidth + "x" + maxViewportHeight : undefined,
                ].filter(Boolean).join(", ");
                return {
                    success: false,
                    error_type: "GPU_LIMIT_EXCEEDED",
                    message: "Requested image export size " + scaledWidth + "x" + scaledHeight + "px exceeds WebGL GPU limits" + (limits ? " (" + limits + ")" : "") + ". Reduce width, height, or scale.",
                    requested_width: scaledWidth,
                    requested_height: scaledHeight,
                    max_renderbuffer_size: Number.isFinite(maxRenderbufferSize) ? maxRenderbufferSize : undefined,
                    max_viewport_width: Number.isFinite(maxViewportWidth) ? maxViewportWidth : undefined,
                    max_viewport_height: Number.isFinite(maxViewportHeight) ? maxViewportHeight : undefined,
                };
            }
        }
        const helper = source.plugin.helpers.viewportScreenshot;
        if (!helper) return;
        if (options.illumination !== undefined) {
            options = { ...options, illumination: imageIllumination(options.illumination) };
            const canvas = source.plugin.canvas3d;
            if (!canvas || !IlluminationPass.isSupported(canvas.webgl)) return {
                success: false, error_type: "SSGI_UNSUPPORTED",
                message: "The originating WebGL canvas does not support SSGI illumination.",
                requested_width: scaledWidth, requested_height: scaledHeight,
            };
        }
        const signal = options.signal ? AbortSignal.any([this.lifetime.signal, options.signal]) : this.lifetime.signal;
        signal.throwIfAborted();
        const snapshot = options.cameraSnapshot ? source.getCameraSnapshot() : undefined;
        let appliedCamera: string | undefined;
        const background = source.scene.isDarkMode ? "dark" : "light";
        const target = options.transparent ? undefined : options.preset === "publication-light" ? "light"
            : options.preset === "publication-dark" ? "dark" : undefined;
        const previous = helper.values;
        const sampling = options.sampleLevel === undefined ? undefined : { ...helper.imagePass.props.multiSample };
        this.pending = true;
        try {
            if (target && target !== background) {
                await source.scene.toggleBackground(target);
                signal.throwIfAborted();
            }
            if (options.cameraSnapshot) {
                if (!snapshot || !source.plugin.canvas3d) throw new Error("No live camera for PNG export.");
                await source.setCameraSnapshot(options.cameraSnapshot, 0);
                // Mol* SetSnapshot schedules a reset. A zero-duration reset still
                // needs a commit before ImagePass copies the native camera.
                source.plugin.canvas3d.commit(true);
                const applied = source.getCameraSnapshot();
                if (!applied) throw new Error("The PNG camera is unavailable.");
                appliedCamera = cameraSyncFingerprint(applied);
                for (const key of ["position", "target", "up", "mode", "fov"] as const) {
                    const requested = options.cameraSnapshot[key];
                    if (requested !== undefined && cameraSyncFingerprint(requested) !== cameraSyncFingerprint(applied[key])) {
                        throw new Error("The requested PNG camera was not applied.");
                    }
                }
                signal.throwIfAborted();
            }
            helper.behaviors.values.next({
                ...previous,
                transparent: !!options.transparent,
                format: { name: "png", params: {} },
                resolution: { name: "custom", params: { width: scaledWidth, height: scaledHeight } },
            });
            const pass = helper.imagePass;
            if (sampling && options.sampleLevel !== undefined) pass.setProps({ multiSample: {
                ...sampling, mode: options.sampleLevel === 0 ? "off" : "on", sampleLevel: options.sampleLevel,
            } });
            await waitForImageAssets(pass, [signal]);
            signal.throwIfAborted();
            if (appliedCamera && cameraSyncFingerprint(source.getCameraSnapshot()) !== appliedCamera) {
                throw new Error("The camera changed before PNG export.");
            }
            const uri = options.signal || options.illumination
                ? await this.renderCancellable(source.plugin, options, scaledWidth, scaledHeight, signal)
                : await helper.getImageDataUri();
            signal.throwIfAborted();
            if (appliedCamera && cameraSyncFingerprint(source.getCameraSnapshot()) !== appliedCamera) {
                throw new Error("The camera changed during PNG export.");
            }
            return uri;
        } finally {
            try {
                if (!this.closed) {
                    helper.behaviors.values.next(previous);
                    if (sampling) helper.imagePass.setProps({ multiSample: sampling });
                    if (snapshot && appliedCamera && cameraSyncFingerprint(source.getCameraSnapshot()) === appliedCamera) {
                        await source.setCameraSnapshot(snapshot, 0);
                        source.plugin.canvas3d?.commit(true);
                    }
                    if (!this.closed && target && target !== background) await source.scene.toggleBackground(background);
                }
            } finally { this.pending = false; }
        }
    }

    private async renderCancellable(plugin: PluginContext, options: ViewportImageOptions,
        width: number, height: number, signal: AbortSignal): Promise<string> {
        const helper = plugin.helpers.viewportScreenshot!;
        const task = Task.create(options.nativeViewport || options.onSize || options.illumination ? "Render PNG image" : "Render Movie frame", async ctx => {
            const running = plugin.animationLoop.isAnimating;
            if (running) plugin.animationLoop.stop({ noDraw: true });
            try {
                await ctx.update("Rendering image");
                signal.throwIfAborted();
                const pass = helper.imagePass;
                await pass.updateBackground();
                signal.throwIfAborted();
                const size = options.nativeViewport ? helper.getSizeAndViewport() : { width, height, viewport: undefined };
                const lit = options.illumination
                    ? await illuminatedImage(pass, ctx, size, options.illumination, signal, options.onIlluminationProgress)
                    : undefined;
                const data = lit ? lit.data : await pass.getImageData(ctx, size.width, size.height, size.viewport);
                signal.throwIfAborted();
                if (lit) {
                    if (plugin.canvas3d?.webgl.gl.isContextLost() !== false) throw new Error("Lost WebGL context during SSGI.");
                    options.onIllumination?.(lit.record);
                }
                const canvas = document.createElement("canvas");
                canvas.width = data.width;
                canvas.height = data.height;
                const context = canvas.getContext("2d");
                if (!context) throw new Error("PNG canvas is unavailable.");
                context.putImageData(data, 0, 0);
                if (options.movieOverlays) {
                    await ctx.update("Composing Movie overlays");
                    await drawMovieOverlays(context, options.movieOverlays, signal);
                }
                await ctx.update("Encoding PNG");
                signal.throwIfAborted();
                return canvas.toDataURL("image/png");
            } finally {
                if (running && !this.closed) plugin.animationLoop.start({ immediate: true });
            }
        });
        // Never abort other Mol* tasks running on the same plugin.
        const abort = () => plugin.managers.task.requestAbort(task.id, "Image export cancelled");
        signal.addEventListener("abort", abort, { once: true });
        try { return await plugin.managers.task.run(task, { createNewContext: true }); }
        finally { signal.removeEventListener("abort", abort); }
    }
}
