import { makeButton, makeStyledSelect } from "../../src/ui/panels/ui-helpers";

type Size = readonly [number, number];
type Rect = readonly [number, number, number, number];
type Layout = "scene" | "side-by-side" | "stacked";
type Paper = "white" | "dark" | "transparent";
const maxPixels = 24_000_000;
const maxSide = 8192;

function checkSize(width: number, height: number) {
    if (!Number.isInteger(width) || !Number.isInteger(height) || width < 1 || height < 1
        || width > maxSide || height > maxSide || width * height > maxPixels) {
        throw Error("Choose a smaller PNG or a lower print resolution.");
    }
}

export function publicationLayout(scene: Size, plot: Size | undefined, layout: Layout, widthMm: number, dpi: number) {
    if (!Number.isFinite(widthMm) || widthMm < 30 || widthMm > 500 || ![150, 300, 600].includes(dpi)) {
        throw Error("Choose a paper width from 30 to 500 mm and a listed resolution.");
    }
    checkSize(...scene);
    if (plot) checkSize(...plot);
    if (layout !== "scene" && !plot) throw Error("Choose the plot PNG for a two-panel layout.");
    const width = Math.round(widthMm * dpi / 25.4);
    const margin = Math.round(width * 0.03);
    const inner = width - 2 * margin;
    const sceneRatio = scene[0] / scene[1];
    const plotRatio = plot ? plot[0] / plot[1] : 1;
    let sceneRect: Rect = [margin, margin, inner, Math.round(inner / sceneRatio)];
    let plotRect: Rect | undefined;
    if (layout === "side-by-side") {
        const sceneWidth = Math.round((inner - margin) * sceneRatio / (sceneRatio + plotRatio));
        const plotWidth = inner - margin - sceneWidth;
        sceneRect = [margin, margin, sceneWidth, Math.round(sceneWidth / sceneRatio)];
        plotRect = [2 * margin + sceneWidth, margin, plotWidth, Math.round(plotWidth / plotRatio)];
    } else if (layout === "stacked") {
        plotRect = [margin, 2 * margin + sceneRect[3], inner, Math.round(inner / plotRatio)];
    }
    const height = Math.max(sceneRect[1] + sceneRect[3], plotRect ? plotRect[1] + plotRect[3] : 0) + margin;
    checkSize(width, height);
    if (sceneRect[2] < 1 || sceneRect[3] < 1 || (plotRect && (plotRect[2] < 1 || plotRect[3] < 1))) {
        throw Error("The paper settings leave no space for a panel.");
    }
    return { width, height, scene: sceneRect, plot: plotRect };
}

const pngSignature = [137, 80, 78, 71, 13, 10, 26, 10];

async function pngBitmap(file: Blob) {
    const bytes = new Uint8Array(await file.slice(0, 24).arrayBuffer());
    if (!pngSignature.every((b, i) => bytes[i] === b) || String.fromCharCode(...bytes.slice(12, 16)) !== "IHDR") {
        throw Error("Choose a PNG file.");
    }
    const header = new DataView(bytes.buffer);
    checkSize(header.getUint32(16), header.getUint32(20));
    return createImageBitmap(file);
}

async function pngAtResolution(blob: Blob, dpi: number) {
    const bytes = new Uint8Array(await blob.arrayBuffer());
    const resolution = new Uint8Array(21);
    const view = new DataView(resolution.buffer);
    view.setUint32(0, 9);
    resolution.set([112, 72, 89, 115], 4); // pHYs
    const pixelsPerMeter = Math.round(dpi / 0.0254);
    view.setUint32(8, pixelsPerMeter);
    view.setUint32(12, pixelsPerMeter);
    resolution[16] = 1;
    let crc = -1;
    for (const byte of resolution.subarray(4, 17)) {
        crc ^= byte;
        for (let bit = 0; bit < 8; bit++) crc = (crc >>> 1) ^ (crc & 1 ? 0xedb88320 : 0);
    }
    view.setUint32(17, (crc ^ -1) >>> 0);
    const chunks: BlobPart[] = [bytes.slice(0, 33), resolution];
    const contents = new DataView(bytes.buffer);
    for (let offset = 33; offset + 12 <= bytes.length;) {
        const end = offset + 12 + contents.getUint32(offset);
        if (end > bytes.length) throw Error("The browser returned an incomplete PNG.");
        if (contents.getUint32(offset + 4) !== 0x70485973) chunks.push(bytes.subarray(offset, end));
        offset = end;
    }
    return new Blob(chunks, { type: "image/png" });
}

export function publicationProofControls() {
    const root = document.createElement("details");
    root.setAttribute("data-molsysviewer-publication-proof", "");
    const summary = document.createElement("summary");
    summary.textContent = "Compose publication proof";
    root.append(summary);
    const form = document.createElement("div");
    Object.assign(form.style, { display: "grid", gap: "6px", marginTop: "6px" });
    root.append(form);
    const preview = document.createElement("canvas");
    preview.style.maxWidth = "100%";
    preview.style.height = "auto";
    preview.hidden = true;
    preview.setAttribute("aria-label", "Publication proof preview");
    const status = document.createElement("span");
    status.setAttribute("role", "status");
    let revision = 0;
    let ready: Blob | undefined;

    function clear() {
        revision++;
        ready = undefined;
        status.textContent = "";
        preview.hidden = true;
        preview.width = preview.height = 1;
        download.disabled = true;
    }

    function control(name: string, input: HTMLElement) {
        const row = document.createElement("label");
        row.textContent = name;
        row.style.display = "grid";
        input.setAttribute("aria-label", name);
        row.append(input);
        form.append(row);
    }

    function file(name: string) {
        const input = document.createElement("input");
        input.type = "file";
        input.accept = ".png,image/png";
        input.addEventListener("change", clear);
        control(name, input);
        return input;
    }

    const film = file("Molecular PNG");
    const annotations = file("Transparent annotations PNG");
    const quantitative = file("Plot PNG");
    const includeAnnotations = document.createElement("input");
    includeAnnotations.type = "checkbox";
    includeAnnotations.checked = true;
    includeAnnotations.addEventListener("change", clear);
    control("Include annotations", includeAnnotations);

    const layout = makeStyledSelect([
        { value: "scene", label: "Molecular image" }, { value: "side-by-side", label: "Image beside plot" },
        { value: "stacked", label: "Image above plot" },
    ], "scene", clear);
    const paper = makeStyledSelect(["white", "dark", "transparent"], "white", clear);
    const width = document.createElement("input");
    Object.assign(width, { type: "number", min: "30", max: "500", step: "0.5", value: "178" });
    width.addEventListener("input", clear);
    const dpi = makeStyledSelect(["150", "300", "600"], "300", clear);
    control("Layout", layout);
    control("Paper", paper);
    control("Width (mm)", width);
    control("Resolution (ppi)", dpi);

    async function compose() {
        clear();
        const current = revision;
        const inputs = [film.files?.[0], includeAnnotations.checked ? annotations.files?.[0] : undefined,
            layout.value === "scene" ? undefined : quantitative.files?.[0]];
        if (!inputs[0]) {
            status.textContent = "Choose the molecular PNG.";
            return;
        }
        const options = { layout: layout.value as Layout, paper: paper.value as Paper,
            widthMm: width.valueAsNumber, dpi: Number(dpi.value) };
        status.textContent = "Composing…";
        composeButton.disabled = true;
        const decoded = await Promise.allSettled(inputs.map(input => input ? pngBitmap(input) : undefined));
        const images = decoded.map(result => result.status === "fulfilled" ? result.value : undefined);
        const canvas = document.createElement("canvas");
        try {
            if (current !== revision) return;
            const error = decoded.find(result => result.status === "rejected");
            if (error?.status === "rejected") throw error.reason;
            const [scene, overlay, plot] = images;
            if (!scene) throw Error("The molecular PNG is unavailable.");
            if (overlay && (overlay.width !== scene.width || overlay.height !== scene.height)) {
                throw Error("The annotation layer must match the dimensions of the molecular PNG.");
            }
            const geometry = publicationLayout([scene.width, scene.height], plot && [plot.width, plot.height],
                options.layout, options.widthMm, options.dpi);
            canvas.width = geometry.width;
            canvas.height = geometry.height;
            const ctx = canvas.getContext("2d", { colorSpace: "srgb" });
            if (!ctx) throw Error("This browser could not allocate the publication canvas.");
            if (options.paper !== "transparent") {
                ctx.fillStyle = options.paper === "white" ? "#ffffff" : "#101827";
                ctx.fillRect(0, 0, canvas.width, canvas.height);
            }
            ctx.drawImage(scene, ...geometry.scene);
            if (overlay) ctx.drawImage(overlay, ...geometry.scene);
            if (plot && geometry.plot) ctx.drawImage(plot, ...geometry.plot);
            const blob = await new Promise<Blob | null>(resolve => canvas.toBlob(resolve, "image/png"));
            if (!blob) throw Error("This browser could not encode the publication canvas.");
            const proof = await pngAtResolution(blob, options.dpi);
            if (current === revision) {
                ready = proof;
                const previewScale = Math.min(1, 1000 / canvas.width, 1000 / canvas.height);
                preview.width = Math.max(1, Math.round(canvas.width * previewScale));
                preview.height = Math.max(1, Math.round(canvas.height * previewScale));
                preview.getContext("2d")?.drawImage(canvas, 0, 0, preview.width, preview.height);
                preview.hidden = false;
                download.disabled = false;
                const plotWidth = geometry.plot ? ` · plot ${(geometry.plot[2] / geometry.width * options.widthMm).toFixed(1)} mm` : "";
                status.textContent = `${geometry.width} × ${geometry.height} px · ${options.widthMm} mm at ${options.dpi} ppi${plotWidth}`;
            }
        } catch (error) {
            if (current === revision) status.textContent = error instanceof Error ? error.message : String(error);
        } finally {
            canvas.width = canvas.height = 1;
            for (const image of images) image?.close();
            composeButton.disabled = false;
        }
    }

    const download = makeButton("Download proof PNG", () => {
        if (!ready) return;
        const url = URL.createObjectURL(ready);
        const link = document.createElement("a");
        link.href = url;
        link.download = "molsysviewer-publication.png";
        document.body.append(link);
        link.click();
        link.remove();
        window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    });
    download.disabled = true;
    root.addEventListener("toggle", () => { if (!root.open) clear(); });
    const composeButton = makeButton("Preview publication", () => void compose());
    form.append(composeButton, download, status, preview);
    return root;
}
