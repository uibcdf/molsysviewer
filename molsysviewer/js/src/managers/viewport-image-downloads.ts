import { createSecureRuntimeId } from "../messages/popup-channel";
import type { StudioImageOptions, StudioImageResult } from "./studio-image-exports";
import { studioPng } from "./studio-png";
import { imageIllumination, type ImageIllumination, type IlluminationRecord } from "../plugin/image-illumination";
import type { ViewportImageOptions, ViewportImageResult } from "./viewport-image-renderer";

type Pending = { local: AbortController } | { id: string; timer: ReturnType<typeof setTimeout>; illumination?: ImageIllumination };
type Reply = Pick<StudioImageResult, "request_id" | "ok" | "image_data_uri" | "error_message" | "illumination" | "image_progress">;

/** Only the initiating Studio owns the download link and its pending status. */
export class ViewportImageDownloads {
    private pending?: Pending;
    private closed = false;

    constructor(private readonly host: {
        document: Document;
        report(pending: boolean, message: string): void;
        render?(options: ViewportImageOptions): Promise<ViewportImageResult>;
        send?(message: Record<string, unknown>): void;
    }, private readonly timeoutMs = 180_000) {}

    async start(options: StudioImageOptions): Promise<void> {
        if (this.closed || this.pending) return;
        let illumination: ImageIllumination | undefined;
        if (options.illumination !== undefined) {
            try { illumination = imageIllumination(options.illumination); }
            catch { this.host.report(false, "Invalid PNG lighting settings."); return; }
            options = { ...options, illumination };
        }
        this.host.report(true, "Rendering PNG…");
        if (!this.host.render) {
            try {
                if (!this.host.send) throw new Error("Use a canvas to export PNG images.");
                const id = createSecureRuntimeId("png-download");
                const timer = setTimeout(() => this.cancel("PNG export timed out. Please try again."), this.timeoutMs);
                this.pending = { id, timer, illumination };
                this.host.send({ event: "interaction_context_action", action: "download_image", request_id: id, ...options });
            } catch (error) {
                if (this.pending) this.cancel(String(error));
                else this.host.report(false, error instanceof Error ? error.message : String(error));
            }
            return;
        }

        const local = new AbortController();
        this.pending = { local };
        const timer = illumination
            ? setTimeout(() => local.abort("PNG export timed out. Please try again."), this.timeoutMs) : undefined;
        try {
            let actual: IlluminationRecord | undefined;
            const result = await this.host.render({
                ...options, signal: local.signal, nativeViewport: true,
                ...(illumination ? {
                    onIllumination: (record: IlluminationRecord) => { actual = record; },
                    onIlluminationProgress: (count: number) => {
                        if (!local.signal.aborted) this.progress(illumination, count);
                    },
                } : {}),
            });
            if (local.signal.aborted) return;
            if (typeof result !== "string") throw new Error(result?.message ?? "PNG rendering returned no image. Please try again.");
            this.download(studioPng(result, illumination, actual));
        } catch (error) {
            if (!local.signal.aborted) this.host.report(false, error instanceof Error ? error.message : String(error));
        } finally {
            clearTimeout(timer);
            this.pending = undefined;
            if (local.signal.aborted && !this.closed) this.host.report(false, local.signal.reason);
        }
    }

    receive(reply: Reply): void {
        const request = this.pending;
        if (!request || !("id" in request) || reply.request_id !== request.id) return;
        if (reply.image_progress !== undefined) {
            if (request.illumination) this.progress(request.illumination, reply.image_progress);
            return;
        }
        clearTimeout(request.timer);
        this.pending = undefined;
        try {
            if (!reply.ok || !reply.image_data_uri) throw new Error(reply.error_message || "PNG export failed.");
            this.download(studioPng(reply.image_data_uri, request.illumination, reply.illumination));
        } catch (error) { this.host.report(false, error instanceof Error ? error.message : String(error)); }
    }

    cancel(message = "PNG export cancelled."): void {
        const request = this.pending;
        if (!request) return;
        if ("local" in request) {
            // The native renderer must release its helper before the next download.
            request.local.abort(message);
            return;
        }
        this.pending = undefined;
        clearTimeout(request.timer);
        if (!this.closed) this.host.report(false, message);
        try { this.host.send?.({ event: "interaction_context_action", action: "cancel_image_download", request_id: request.id }); }
        catch { /* A closing Studio may already have lost its transport. */ }
    }

    dispose(): void {
        this.closed = true;
        this.cancel();
    }

    private progress(request: ImageIllumination, completed: number): void {
        if (!Number.isInteger(completed) || completed < 0 || completed > request.iterations) return;
        this.host.report(true, completed === request.iterations ? "Encoding PNG…"
            : `Tracing light · ${completed} / ${request.iterations} iterations`);
    }

    private download(uri: string): void {
        const doc = this.host.document, link = doc.createElement("a");
        link.href = uri; link.download = "molsysviewer.png";
        doc.body.appendChild(link);
        try { link.click(); } finally { link.remove(); }
        if (!this.closed) this.host.report(false, "PNG download started.");
    }
}
