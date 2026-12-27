import type { SceneState } from "../group-panel";
import type { StudioCyclesState, StudioCyclesStill } from "../../messages/viewer-messages";
import { isPngDataUri } from "../../managers/studio-png";
import type { ImageIllumination } from "../../plugin/image-illumination";
import { BasePanel } from "./base-panel";
import { PanelContext } from "./types";
import { WorkFileControls } from "./work-file-controls";
import { StudioPythonCopy } from "./python-copy";
import { publicationProofControls } from "./publication-proof";
import type { StudioActionResult } from "./saved-list-tools";
import { makeButton, makeCheckboxRow, makeSectionHeader, makeStyledSelect, studioRequestId } from "./ui-helpers";

function card(): HTMLDivElement {
    const element = document.createElement("div");
    Object.assign(element.style, {
        display: "flex", flexDirection: "column", gap: "7px", padding: "10px",
        borderRadius: "6px", border: "1px solid rgba(255,255,255,0.08)",
        background: "rgba(255,255,255,0.035)",
    });
    return element;
}

/**
 * Studio → Export subpanel: publication-quality output (PNG figure presets,
 * multi-scale rendering and self-contained browser HTML views).
 */
export class ExportPanel extends BasePanel {
    readonly key = "export";
    private state: SceneState = {};
    private imagePending = false;
    private imageMessage = "";
    private imageSource: "local" | "associated" | "unavailable" = "local";
    private cyclesStill?: { image: HTMLImageElement; receipt: StudioCyclesStill };
    private cyclesDecode?: HTMLImageElement;
    private cyclesError = "";
    private cyclesState?: StudioCyclesState;
    private cyclesRequest?: string;
    private cyclesActionError = "";
    private workFiles: WorkFileControls;
    private readonly pythonCopy: StudioPythonCopy;
    private publication?: ReturnType<typeof publicationProofControls>;

    updateOpeningProgress(message: import("../../messages/viewer-messages").OpeningProgress): void {
        this.workFiles.updateOpeningProgress(message);
    }
    setSystemLoaded(loaded: boolean): void { this.workFiles.setSystemLoaded(loaded); }
    setSessionSizeWarning(message: string): void { this.workFiles.setSessionSizeWarning(message); }
    override updateStudioAction(result: StudioActionResult): void {
        if (this.publication?.receive(result)) return;
        if (result.request_id === this.cyclesRequest && this.cyclesRequest) {
            this.cyclesRequest = undefined;
            this.cyclesActionError = result.ok ? "" : result.error_message || "Cycles request failed.";
            this.scheduleRender();
            return;
        }
        if (this.pythonCopy.update(result)) return;
        super.updateStudioAction(result);
        if (this.workFiles.updateResult(result)) this.onRestoreComplete?.();
    }

    setCyclesState(state: StudioCyclesState): void {
        this.cyclesState = state;
        this.scheduleRender();
    }

    private requestCycles(cancel: boolean): void {
        const job = this.cyclesState?.job_id;
        if (this.cyclesRequest || (cancel ? !job : job)) return;
        const requestId = studioRequestId("cycles-still");
        this.cyclesRequest = requestId;
        this.cyclesActionError = "";
        this.ctx.onAction(cancel ? "cycles_still_cancel" : "cycles_still_start",
            { request_id: requestId, ...(cancel ? { job_id: job } : {}) });
        this.scheduleRender();
    }

    setImageResult(pending: boolean, message: string): void {
        this.imagePending = pending; this.imageMessage = message;
        const button = this.host?.querySelector<HTMLButtonElement>('[data-molsysviewer-export-image]');
        if (button) button.disabled = pending || this.imageSource === "unavailable";
        const cancel = this.host?.querySelector<HTMLButtonElement>('[data-molsysviewer-cancel-image]');
        if (cancel) cancel.style.display = pending ? "" : "none";
        const status = this.host?.querySelector('[data-molsysviewer-export-image-status]');
        if (status) status.textContent = message;
    }

    setImageSource(source: "local" | "associated" | "unavailable"): void {
        this.imageSource = source;
        if (source === "unavailable") this.imageMessage = "Use a canvas to export PNG images.";
        this.scheduleRender();
    }

    async receiveCyclesStill(receipt: StudioCyclesStill): Promise<void> {
        this.cyclesDecode?.removeAttribute("src");
        this.cyclesDecode = undefined;
        this.cyclesError = "";
        if (!receipt || !isPngDataUri(receipt.image_data_uri)
            || receipt.image_data_uri.length > 12 * 1024 * 1024
            || !Array.isArray(receipt.size_px) || receipt.size_px.length !== 2
            || !receipt.size_px.every(n => Number.isInteger(n) && n > 0 && n <= 4096)
            || typeof receipt.camera !== "string" || typeof receipt.device !== "string"
            || typeof receipt.image_sha256 !== "string" || !/^[a-f0-9]{64}$/.test(receipt.image_sha256)
            || !Array.isArray(receipt.camera_world) || receipt.camera_world.length !== 4
            || !receipt.camera_world.every(row => Array.isArray(row) && row.length === 4 && row.every(Number.isFinite))) {
            this.cyclesError = "Invalid Cycles still.";
            this.scheduleRender();
            return;
        }
        const image = document.createElement("img");
        this.cyclesDecode = image;
        image.alt = "Cycles render from the captured camera";
        image.src = receipt.image_data_uri;
        Object.assign(image.style, {
            width: "100%", height: "auto", maxHeight: "min(52vh, 440px)", objectFit: "contain",
            background: "#f8f8f8", borderRadius: "4px",
        });
        try {
            await image.decode();
            if (this.cyclesDecode !== image) return;
            if (image.naturalWidth !== receipt.size_px[0] || image.naturalHeight !== receipt.size_px[1]) {
                throw new Error("Unexpected Cycles preview size.");
            }
            this.cyclesStill?.image.removeAttribute("src");
            this.host?.querySelector("[data-molsysviewer-cycles-still]")?.remove();
            this.cyclesStill = { image, receipt };
        } catch {
            if (this.cyclesDecode !== image) return;
            this.cyclesError = "Studio could not display the Cycles PNG.";
            image.removeAttribute("src");
        }
        this.cyclesDecode = undefined;
        this.scheduleRender();
    }

    clearCyclesStill(): void {
        if (!this.cyclesDecode && !this.cyclesStill && !this.cyclesError) return;
        this.cyclesDecode?.removeAttribute("src");
        this.cyclesStill?.image.removeAttribute("src");
        this.cyclesDecode = undefined;
        this.cyclesStill = undefined;
        this.cyclesError = "";
        this.host?.querySelector("[data-molsysviewer-cycles-still]")?.remove();
    }

    constructor(private readonly ctx: PanelContext, private readonly hasAuthority = true,
        private readonly onRestoreComplete?: () => void) {
        super();
        this.workFiles = new WorkFileControls(ctx, hasAuthority);
        this.pythonCopy = new StudioPythonCopy(ctx, "copy_figure_python", "export", "Python figure recipe");
    }

    setScene(state: SceneState): void {
        this.state = { ...state };
        this.scheduleRender();
    }

    setImageDimensions(width: number, height: number): void {
        if (this.state.imageWidth === width && this.state.imageHeight === height) return;
        this.state.imageWidth = width; this.state.imageHeight = height;
        // A resize can arrive between pointer-down and click. Update this readout
        // in place so it cannot remove the download button under the pointer.
        const readout = this.host?.querySelector('[data-molsysviewer-export-dimensions]');
        if (readout) readout.textContent = this.figureReadout();
    }

    private figureReadout(): string {
        const scale = this.state.figureScale ?? 2.0;
        const width = this.state.imageWidth ?? 0, height = this.state.imageHeight ?? 0;
        const dimensions = this.imageSource === "associated" ? "Size follows the originating canvas"
            : this.imageSource === "unavailable" ? "Use a canvas to export"
            : width > 0 && height > 0 ? `${Math.max(1, Math.round(width * scale))} × ${Math.max(1, Math.round(height * scale))} px` : "Dimensions available in the canvas";
        return `${scale}× Scale · ${dimensions} · ${(this.state.figurePreset || "publication-light").includes("dark") ? "Dark Preset" : "Light Preset"}`;
    }

    protected paint(): void {
        if (!this.host) return;
        this.host.replaceChildren();

        // 1. Section Header & Global Status Card
        this.host.appendChild(makeSectionHeader("Export"));
        this.host.appendChild(this.renderGlobalStatusCard());

        if (this.cyclesState || this.cyclesStill || this.cyclesError) this.host.appendChild(this.renderCyclesCard());

        // 2. Publication Figures & Images Section
        this.host.appendChild(makeSectionHeader("Publication Figures & Images"));
        this.host.appendChild(this.renderFigureCard());
        if (this.hasAuthority) {
            this.publication ??= publicationProofControls(this.ctx);
            this.host.appendChild(this.publication.element);
        }

        // 3. Data & Standalone Views Section
        this.host.appendChild(makeSectionHeader("HTML view"));
        this.host.appendChild(this.renderDataCard());
        this.host.appendChild(makeSectionHeader("Save and restore work"));
        this.host.appendChild(this.workFiles.root);
    }

    private renderCyclesCard(): HTMLDivElement {
        const result = card();
        result.dataset.molsysviewerCyclesStill = "";
        result.appendChild(makeSectionHeader("Cycles still"));
        if (this.cyclesState) {
            const { device, phase, job_id } = this.cyclesState;
            result.dataset.molsysviewerCyclesPhase = phase;
            const start = makeButton(`Render with Cycles (${device})`, () => this.requestCycles(false));
            start.dataset.molsysviewerCyclesStart = "";
            start.disabled = !!(this.cyclesRequest || job_id);
            result.appendChild(start);
            if (job_id && phase !== "cancelling") {
                const cancel = makeButton("Cancel Cycles render", () => this.requestCycles(true));
                cancel.dataset.molsysviewerCyclesCancel = "";
                cancel.disabled = !!this.cyclesRequest;
                result.appendChild(cancel);
            }
            const descriptions = {
                idle: "", capturing: "Capturing the live camera…", rendering: "Rendering in Blender…",
                cancelling: "Cancelling the render…", cancelled: "Render cancelled.",
                complete: "Render complete.", error: this.cyclesState.error_message || "Cycles render failed.",
            };
            const message = this.cyclesActionError || descriptions[phase];
            if (message) {
                const status = document.createElement("div");
                status.setAttribute("role", "status");
                status.textContent = message;
                result.appendChild(status);
            }
        }
        if (this.cyclesError) {
            const status = document.createElement("div");
            status.setAttribute("role", "status");
            status.textContent = this.cyclesError;
            result.appendChild(status);
        }
        if (this.cyclesStill) {
            const { image, receipt } = this.cyclesStill;
            result.dataset.molsysviewerCyclesSha256 = receipt.image_sha256;
            const info = document.createElement("div");
            info.dataset.molsysviewerCyclesDevice = "";
            info.style.fontSize = "11px";
            info.textContent = `${receipt.device} · ${receipt.size_px.join(" × ")} px`;
            const camera = document.createElement("div");
            camera.dataset.molsysviewerCyclesCamera = "";
            camera.style.fontSize = "11px";
            const source = [receipt.source, Number.isInteger(receipt.source_frame) ? `source frame ${receipt.source_frame}` : null]
                .filter(Boolean).join(" · ");
            camera.textContent = `Captured camera · ${receipt.camera}${source ? ` · ${source}` : ""}`;
            const details = document.createElement("details");
            const title = document.createElement("summary");
            title.textContent = "Captured camera transform in Blender coordinates";
            const transform = document.createElement("pre");
            transform.dataset.molsysviewerCyclesTransform = "";
            transform.textContent = receipt.camera_world.map(row => row.join("  ")).join("\n");
            transform.style.overflow = "auto";
            details.append(title, transform);
            const download = document.createElement("a");
            download.href = receipt.image_data_uri;
            download.download = "molsysviewer-cycles.png";
            download.textContent = "Download Cycles PNG";
            Object.assign(download.style, { color: "#adbfff", fontSize: "11px", alignSelf: "flex-start" });
            result.append(info, camera, image, details, download);
        }
        if (this.cyclesStill || this.cyclesError) {
            result.appendChild(makeButton("Dismiss Cycles still", () => this.clearCyclesStill()));
        }
        return result;
    }

    private renderGlobalStatusCard(): HTMLDivElement {
        const globalCard = card();
        Object.assign(globalCard.style, { marginBottom: "10px" });

        const row = document.createElement("div");
        Object.assign(row.style, {
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            width: "100%",
        });

        const info = document.createElement("div");
        Object.assign(info.style, {
            display: "flex",
            alignItems: "center",
            gap: "6px",
            fontSize: "11px",
            color: "rgba(244,244,245,0.75)",
        });

        const dot = document.createElement("span");
        Object.assign(dot.style, {
            width: "6px",
            height: "6px",
            borderRadius: "999px",
            background: "#34d399",
            boxShadow: "0 0 6px rgba(52,211,153,0.4)",
            flexShrink: "0",
        });
        info.appendChild(dot);
        const textSpan = document.createElement("span");
        textSpan.textContent = this.figureReadout();
        textSpan.setAttribute("data-molsysviewer-export-dimensions", "true");
        info.style.flexWrap = "wrap";
        info.appendChild(textSpan);
        row.appendChild(info);

        globalCard.appendChild(row);
        return globalCard;
    }

    private renderFigureCard(): HTMLDivElement {
        const figureCard = card();
        Object.assign(figureCard.style, { marginBottom: "10px", gap: "8px" });

        const currentPreset = this.state.figurePreset || "publication-light";
        const currentScale = typeof this.state.figureScale === "number" ? this.state.figureScale : 2.0;
        const currentVariants = this.state.figureVariants || ["dark", "transparent"];
        const isTransparent = this.state.figureBackground !== undefined
            ? this.state.figureBackground === "transparent" : currentVariants.includes("transparent");

        const lighting = this.state.figureIllumination;
        const updateFigureSpec = (preset: string, scale: number, trans: boolean,
            illumination: ImageIllumination | null = lighting ?? null) => {
            const variants = ["dark"];
            if (trans) variants.push("transparent");
            // The projected recipe replaces this card. Do not render the old
            // selection between a control change and the Python reply.
            if (this.hasAuthority) {
                if (!this.imagePending && this.imageSource !== "unavailable") this.setImageResult(false, "");
                downloadButton.disabled = true;
            }
            this.ctx.onAction("set_figure_spec", {
                figure_preset: preset,
                figure_scale: scale,
                figure_variants: variants,
                // Lighting and scale must preserve a background chosen in Python.
                ...(preset === currentPreset && trans === isTransparent && this.state.figureBackground
                    ? { figure_background: this.state.figureBackground } : {}),
                ...(illumination ? { figure_illumination: illumination } : {}),
            });
        };

        // Preset selector
        const presetRow = document.createElement("div");
        Object.assign(presetRow.style, { display: "flex", justifyContent: "space-between", alignItems: "center" });
        const presetLabel = document.createElement("span");
        presetLabel.textContent = "Style Preset";
        Object.assign(presetLabel.style, { fontSize: "11px", color: "rgba(244,244,245,0.8)" });
        const presetSelect = makeStyledSelect(["Light", "Dark"],
            currentPreset.includes("dark") ? "Dark" : "Light", (val) => {
                const presetVal = val === "Dark" ? "publication-dark" : "publication-light";
                updateFigureSpec(presetVal, currentScale, isTransparent);
            },
        );
        presetRow.appendChild(presetLabel);
        presetSelect.setAttribute("aria-label", "Style Preset");
        presetRow.appendChild(presetSelect);
        figureCard.appendChild(presetRow);

        // Resolution Scale dropdown
        const scaleRow = document.createElement("div");
        Object.assign(scaleRow.style, { display: "flex", justifyContent: "space-between", alignItems: "center" });
        const scaleLabel = document.createElement("span");
        scaleLabel.textContent = "Resolution Scale";
        Object.assign(scaleLabel.style, { fontSize: "11px", color: "rgba(244,244,245,0.8)" });
        const scales = [...new Set([1, 2, 3, 4, currentScale])].sort((a, b) => a - b);
        const scaleSelect = makeStyledSelect(scales.map(scale => ({ value: String(scale), label: `${scale}×` })), String(currentScale), (val) => {
            const scaleVal = parseFloat(val);
            updateFigureSpec(currentPreset, scaleVal, isTransparent);
        });
        scaleRow.appendChild(scaleLabel);
        scaleSelect.setAttribute("aria-label", "Resolution Scale");
        scaleRow.appendChild(scaleSelect);
        figureCard.appendChild(scaleRow);

        // Transparency checkbox
        figureCard.appendChild(makeCheckboxRow("Transparent Background", isTransparent, (checked) => {
            updateFigureSpec(currentPreset, currentScale, checked);
        }));

        const changeLighting = (option: ImageIllumination | null) =>
            updateFigureSpec(currentPreset, currentScale, isTransparent, option);
        const selectSetting = (name: string, choices: { value: string; label: string }[], value: string,
            change: (value: string) => void) => {
            const row = document.createElement("label");
            Object.assign(row.style, { display: "flex", alignItems: "center", justifyContent: "space-between",
                fontSize: "11px", flexWrap: "wrap", gap: "4px" });
            row.textContent = name;
            const select = makeStyledSelect(choices, value, change);
            select.setAttribute("aria-label", name);
            select.disabled = !this.hasAuthority;
            row.appendChild(select);
            figureCard.appendChild(row);
        };
        selectSetting("Lighting", [{ value: "standard", label: "Standard" }, { value: "ssgi", label: "Progressive (SSGI)" }],
            lighting?.mode ?? "standard", mode => changeLighting(mode === "ssgi"
                ? { mode, iterations: 64, denoise: true } : null));
        if (lighting) {
            selectSetting("Iterations", [4, 8, 16, 32, 64, 128, 256].map(n => ({ value: String(n), label: String(n) })),
                String(lighting.iterations), value => changeLighting({ ...lighting, iterations: Number(value) }));
            const denoise = makeCheckboxRow("Denoise", lighting.denoise,
                checked => changeLighting({ ...lighting, denoise: checked }));
            if (!this.hasAuthority) denoise.querySelector("input")!.disabled = true;
            figureCard.appendChild(denoise);
            const hint = document.createElement("div");
            Object.assign(hint.style, { fontSize: "11px", lineHeight: "1.4", color: "rgba(244,244,245,0.78)" });
            hint.textContent = "More iterations reduce grain and take longer. Try 4 at 1× for a quick preview.";
            figureCard.appendChild(hint);
        }

        if (this.hasAuthority) figureCard.appendChild(this.pythonCopy.controls("figure"));

        // Action Buttons
        const downloadRow = document.createElement("div");
        Object.assign(downloadRow.style, { display: "flex", flexDirection: "column", gap: "6px", marginTop: "4px" });

        const downloadButton = makeButton("Download PNG Image", () => {
            this.ctx.onAction("download_image");
        });
        downloadButton.setAttribute("data-molsysviewer-export-image", "true");
        downloadButton.disabled = this.imagePending || this.imageSource === "unavailable";
        downloadButton.style.padding = "6px 10px";
        downloadButton.style.fontSize = "11px";
        downloadButton.style.fontWeight = "600";
        const imageStatus = document.createElement("div"); imageStatus.setAttribute("data-molsysviewer-export-image-status", "true");
        imageStatus.setAttribute("role", "status"); imageStatus.style.fontSize = "11px"; imageStatus.textContent = this.imageMessage;
        downloadRow.appendChild(imageStatus);

        downloadRow.appendChild(downloadButton);
        if (this.imageSource !== "unavailable") {
            const cancel = makeButton("Cancel PNG", () => this.ctx.onAction?.("cancel_image_download", {}));
            cancel.setAttribute("data-molsysviewer-cancel-image", "true");
            cancel.style.display = this.imagePending ? "" : "none";
            downloadRow.appendChild(cancel);
        }
        figureCard.appendChild(downloadRow);

        return figureCard;
    }

    private renderDataCard(): HTMLDivElement {
        const dataCard = card();
        Object.assign(dataCard.style, { marginBottom: "10px", gap: "8px" });

        const htmlRow = document.createElement("div");
        Object.assign(htmlRow.style, { display: "flex", flexDirection: "column", gap: "6px" });
        const htmlLabel = document.createElement("span");
        htmlLabel.textContent = "Download a self-contained browser view. Scene editing requires a live Python session.";
        Object.assign(htmlLabel.style, { fontSize: "10px", color: "rgba(244,244,245,0.56)" });

        const htmlButton = makeButton("Download HTML View", () => {
            this.ctx.onAction("export_html");
        });
        htmlButton.setAttribute("data-molsysviewer-export-html", "true");
        htmlButton.disabled = !this.hasAuthority;
        if (!this.hasAuthority) htmlButton.title = "HTML export requires a live Python session.";
        htmlButton.style.padding = "5px 10px";
        htmlButton.style.fontSize = "11px";

        htmlRow.appendChild(htmlLabel);
        htmlRow.appendChild(htmlButton);
        dataCard.appendChild(htmlRow);

        return dataCard;
    }
}
