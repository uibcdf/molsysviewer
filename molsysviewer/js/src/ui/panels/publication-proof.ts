import type { StudioActionResult } from "./saved-list-tools";
import type { PanelContext } from "./types";
import { makeButton, makeStyledSelect, studioRequestId } from "./ui-helpers";

const maxInputBytes = 16 * 1024 * 1024;
const maxEncoded = 4 * Math.ceil(maxInputBytes / 3);
const mime = { png: "image/png", svg: "image/svg+xml", pdf: "application/pdf", json: "application/json" } as const;
type Format = keyof typeof mime;

export type PublicationResult = {
    format: Format;
    preview: boolean;
    mime: typeof mime[Format];
    base64: string;
    size_px: [number, number];
    plot_width_mm: number | null;
};

async function readBase64(file: File): Promise<string> {
    return new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = () => {
            const encoded = typeof reader.result === "string" ? reader.result.split(",", 2)[1] : undefined;
            if (encoded) resolve(encoded);
            else reject(Error("A publication input could not be read."));
        };
        reader.onerror = () => reject(Error("A publication input could not be read."));
        reader.readAsDataURL(file);
    });
}

export function publicationProofControls(context: PanelContext) {
    const element = document.createElement("details");
    element.setAttribute("data-molsysviewer-publication-proof", "");
    const summary = document.createElement("summary");
    summary.textContent = "Compose publication proof";
    const form = document.createElement("div");
    Object.assign(form.style, { display: "grid", gap: "6px", marginTop: "6px" });
    element.append(summary, form);
    const status = document.createElement("span");
    status.setAttribute("role", "status");
    const image = document.createElement("img");
    image.setAttribute("alt", "Publication proof preview");
    Object.assign(image.style, { maxWidth: "100%", height: "auto" });
    image.hidden = true;

    let revision = 0;
    let pending: { id: string; revision: number; format: Format; preview: boolean; timer: number } | undefined;

    function invalidate() {
        revision++;
        image.hidden = true;
        image.removeAttribute("src");
        status.textContent = pending ? "Waiting for the previous proof…" : "";
    }

    function control(name: string, input: HTMLElement) {
        const row = document.createElement("label");
        row.textContent = name;
        row.style.display = "grid";
        input.setAttribute("aria-label", name);
        row.append(input);
        form.append(row);
    }

    function file(name: string, vector = false) {
        const input = document.createElement("input");
        input.type = "file";
        input.accept = vector ? ".png,.svg,image/png,image/svg+xml" : ".png,image/png";
        input.addEventListener("change", invalidate);
        control(name, input);
        return input;
    }

    const molecular = file("Molecular PNG");
    const annotations = file("Annotations (PNG or SVG)", true);
    const plot = file("Plot (PNG or SVG)", true);
    const includeAnnotations = document.createElement("input");
    includeAnnotations.type = "checkbox";
    includeAnnotations.checked = true;
    includeAnnotations.addEventListener("change", invalidate);
    control("Include annotations", includeAnnotations);
    const layout = makeStyledSelect([
        { value: "scene", label: "Molecular image" }, { value: "side-by-side", label: "Image beside plot" },
        { value: "stacked", label: "Image above plot" },
    ], "scene", invalidate);
    const paper = makeStyledSelect(["white", "dark", "transparent"], "white", invalidate);
    const width = document.createElement("input");
    Object.assign(width, { type: "number", min: "30", max: "500", step: "0.5", value: "178" });
    width.addEventListener("input", invalidate);
    const ppi = makeStyledSelect(["150", "300", "600"], "300", invalidate);
    const format = makeStyledSelect([
        { value: "png", label: "PNG" }, { value: "svg", label: "SVG" }, { value: "pdf", label: "PDF" },
        { value: "json", label: "Recipe (JSON)" },
    ], "png", () => {});
    control("Layout", layout);
    control("Paper", paper);
    control("Width (mm)", width);
    control("Resolution (ppi)", ppi);
    control("Download format", format);

    function release(message?: string) {
        if (!pending) return;
        clearTimeout(pending.timer);
        pending = undefined;
        previewButton.disabled = downloadButton.disabled = false;
        if (message !== undefined) status.textContent = message;
    }

    async function submit(preview: boolean) {
        if (pending) return;
        const inputs = {
            molecular: molecular.files?.[0],
            annotations: includeAnnotations.checked ? annotations.files?.[0] : undefined,
            plot: layout.value === "scene" ? undefined : plot.files?.[0],
        };
        if (!inputs.molecular) { status.textContent = "Choose the molecular PNG."; return; }
        const files = Object.entries(inputs).filter((pair): pair is [string, File] => !!pair[1]);
        if (files.reduce((sum, [, item]) => sum + 4 * Math.ceil(item.size / 3), 0) > maxEncoded) {
            status.textContent = "Choose up to 16 MiB of publication inputs.";
            return;
        }
        const recipe = { layout: layout.value, paper: paper.value, width_mm: width.valueAsNumber, ppi: Number(ppi.value) };
        if (!Number.isFinite(recipe.width_mm)) { status.textContent = "Enter a paper width."; return; }
        const id = studioRequestId("publication-proof");
        const requestedFormat: Format = preview ? "png" : format.value as Format;
        pending = { id, revision, format: requestedFormat, preview,
            timer: window.setTimeout(() => release("The publication proof took too long. Try again."), 45_000) };
        status.textContent = "Composing…";
        previewButton.disabled = downloadButton.disabled = true;
        try {
            const encoded = await Promise.all(files.map(async ([name, item]) => [name, await readBase64(item)]));
            if (pending?.id !== id) return;
            if (pending.revision !== revision) { release(""); return; }
            context.onAction("compose_publication", { request_id: id, recipe, format: requestedFormat, preview,
                files: Object.fromEntries(encoded) });
        } catch (error) {
            if (pending?.id === id) release(error instanceof Error ? error.message : String(error));
        }
    }

    const previewButton = makeButton("Preview publication", () => void submit(true));
    const downloadButton = makeButton("Download proof", () => void submit(false));
    form.append(previewButton, downloadButton, status, image);
    element.addEventListener("toggle", () => { if (!element.open) invalidate(); });

    return {
        element,
        receive(result: StudioActionResult): boolean {
            if (result.action !== "compose_publication" || pending?.id !== result.request_id) return false;
            const request = pending;
            release("");
            if (request.revision !== revision) return true;
            const proof = result.publication;
            if (!result.ok || !proof || proof.format !== request.format || proof.preview !== request.preview
                || proof.mime !== mime[request.format] || typeof proof.base64 !== "string" || proof.base64.length > maxEncoded
                || !Array.isArray(proof.size_px) || proof.size_px.length !== 2 || !proof.size_px.every(Number.isInteger)) {
                status.textContent = result.error_message || "The publication result could not be read.";
                return true;
            }
            const uri = `data:${proof.mime};base64,${proof.base64}`;
            if (request.preview) {
                image.src = uri;
                image.hidden = false;
            } else {
                const link = document.createElement("a");
                link.href = uri;
                link.download = `molsysviewer-publication.${proof.format}`;
                document.body.append(link);
                link.click();
                link.remove();
            }
            const plotWidth = typeof proof.plot_width_mm === "number" ? ` · plot ${proof.plot_width_mm.toFixed(1)} mm` : "";
            status.textContent = `${proof.size_px.join(" × ")} px · ${width.value} mm at ${ppi.value} ppi${plotWidth}`;
            return true;
        },
    };
}
