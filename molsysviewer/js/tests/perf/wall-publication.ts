/** Benchmark-only 800 × 600 layout. Draw vectors again at the requested pixel density. */
import { drawMovieOverlays, type MovieOverlaySnapshot } from "../../src/ui/movie-overlay-composition";

type Point = [number, number];
type Label = { text: string; anchor: Point; end: Point; color: string };

function annotate(ctx: CanvasRenderingContext2D, { text, anchor, end, color }: Label, transparent: boolean) {
    const right = end[0] > anchor[0] ? 1 : -1;
    ctx.save();
    ctx.beginPath();
    ctx.moveTo(...anchor);
    ctx.lineTo(end[0] - 18 * right, end[1]);
    ctx.lineTo(...end);
    ctx.lineJoin = "round";
    ctx.lineCap = "round";
    ctx.lineWidth = 4;
    ctx.strokeStyle = "white";
    ctx.stroke();
    ctx.lineWidth = 1.6;
    ctx.strokeStyle = color;
    ctx.stroke();
    ctx.beginPath();
    ctx.arc(...anchor, 4, 0, 2 * Math.PI);
    ctx.strokeStyle = "white";
    ctx.lineWidth = 2.5;
    ctx.stroke();
    ctx.fillStyle = color;
    ctx.fill();
    ctx.font = "600 20px sans-serif";
    ctx.textAlign = right === 1 ? "left" : "right";
    ctx.textBaseline = "middle";
    const x = end[0] + 9 * right, edge = x + right * ctx.measureText(text).width;
    if (edge < 16 || edge > 784) throw new Error("Clipped publication label");
    // A transparent figure can end up on any paper colour. Keep the type
    // solid at reduced page widths, with a backing only under the caption.
    if (transparent) {
        const projected = text === "Asp10 O";
        ctx.fillStyle = "white";
        ctx.beginPath();
        ctx.roundRect(Math.min(x, edge) - 6, end[1] - 13, Math.abs(edge - x) + 12, projected ? 46 : 26, 5);
        ctx.fill();
        ctx.fillStyle = color;
    }
    ctx.fillText(text, x, end[1]);
    // The frozen structural clip removes the centre of atom 82. Mark its
    // projection explicitly so the dot cannot be read as a visible sphere.
    if (text === "Asp10 O") {
        ctx.font = "15px sans-serif";
        ctx.fillText("projected", x, end[1] + 21);
    }
    ctx.restore();
}

function legend(c: any, expected: string): MovieOverlaySnapshot {
    const snapshot = c.snapshotMovieOverlays(800, 600, [{ kind: "colour_legend", tag: "colour-legend" }]);
    const [layer] = snapshot.layers;
    const svg = new DOMParser().parseFromString(layer.svg, "image/svg+xml");
    if (svg.documentElement.textContent !== expected || expected !== "Channel 1 wall") {
        throw new Error("The exported legend changed");
    }
    // Keep the same print size on both the 800 and 1920 pixel hosts.
    const { width, height } = layer.bounds;
    layer.output = { x: 24, y: 24, width: width * 1.5, height: height * 1.5 };
    if (layer.output.width > 220 || layer.output.height > 60) throw new Error("Unexpected legend bounds");
    return snapshot;
}

/** Check native positions and line origins before replacing the editing graphics for print. */
function inspect(c: any, scene: any, camera: any, density: number) {
    const h = (window as any).Harness;
    const xyz = scene.messages.find((m: any) => m.op === "load_molsys_payload").payload.structures[0].coordinates;
    const project = (v: number[]): Point => {
        const [px, py, z, w] = camera.project([], v);
        const x = px / density, y = py / density;
        if (!(x > 16 && x < 784 && y > 16 && y < 584 && z > 0 && z < 1 && w > 0)) {
            throw new Error("Publication geometry outside the image");
        }
        return [x, 600 - y];
    };
    const [{ ref }] = h.inspectTaggedRefs(c, "shape", scene.tag);
    const mesh = c.plugin.state.data.cells.get(ref).obj.data.repr.getAllLoci()[0].shape.geometry;
    const vertices = mesh.vertexBuffer.ref.value;
    for (let i = 0; i < 3 * mesh.vertexCount; i += 3) project(vertices.subarray(i, i + 3));

    const label = (tag: string, indices: number[], end: Point, color = "#173450"): Label => {
        const spec = c.annotations.getSpec(tag);
        if (JSON.stringify(spec.atom_indices) !== JSON.stringify(indices)) throw new Error("Callout atom mismatch");
        const line = h.inspectAnnotationPresentation(c, tag).find((item: any) => item.kind === "lines");
        const center = [0, 1, 2].map(k => indices.reduce((sum, i) => sum + xyz[i][k], 0) / indices.length);
        if (!line || center.some((v, i) => !(Math.abs(line.lineStart[i] - v) < 1e-4))) {
            throw new Error("Incorrect rendered anchor for " + tag);
        }
        return { text: spec.text, anchor: project(center), end, color };
    };
    return [label("lining", [82], [620, 345], "#a33720"),
        label("mouth-1", scene.mouths[0], [290, 140]), label("mouth-2", scene.mouths[1], [620, 158])];
}

export async function captureWallPublication(c: any, scene: any, options: any, retainNative = false) {
    const density = options.width * options.scale / 800;
    if (![1, 3].includes(density) || options.height * options.scale !== 600 * density) {
        throw new Error("Use the reference or 3× publication dimensions");
    }
    const h = (window as any).Harness, key = scene.legend[0].label;
    const swatch = document.querySelector<HTMLElement>("[data-molsysviewer-legend]")!;
    const old = swatch.style.visibility;
    try {
        swatch.style.visibility = "hidden";
        try { legend(c, key); throw new Error("Missing key was accepted"); }
        catch (error) { if (!(error instanceof Error && error.name === "MovieOverlayUnavailable")) throw error; }
    } finally { swatch.style.visibility = old; }
    const refs = (kind: string, tag: string) => {
        const rows = h.inspectTaggedRefs(c, kind, tag);
        if (rows.length !== 1) throw new Error("Unexpected display geometry for " + tag);
        return c.plugin.state.data.cells.get(rows[0].ref).obj.data.repr;
    };
    const graphics = [refs("shape", "__msv_sgizmo_" + scene.section.tag),
        ...["lining", "mouth-1", "mouth-2"].map(tag => refs("annotation", tag))];
    const visible = () => graphics.every(repr => repr.state.visible && repr.renderObjects.every((o: any) => o.state.visible));
    const capture = async (signal: AbortSignal) => {
        if (!visible()) throw new Error("Missing section disc or callout");
        try {
            for (const repr of graphics) repr.setState({ visible: false });
            if (graphics.some(repr => repr.renderObjects.some((o: any) => o.state.visible))) {
                throw new Error("Editing geometry remained visible");
            }
            return await c.getImageDataUri({ ...options, cameraSnapshot: scene.camera, signal });
        } finally {
            for (const repr of graphics) repr.setState({ visible: true });
            if (!visible()) throw new Error("Display restoration failed");
        }
    };
    const cancel = new AbortController();
    const pending = capture(cancel.signal);
    cancel.abort();
    try { await pending; throw new Error("Cancelled image completed"); }
    catch (error) { if (!(error instanceof Error && error.name === "AbortError")) throw error; }

    const signal = new AbortController().signal;
    const started = performance.now();
    const overlay = legend(c, key);
    const box = overlay.layers[0].output;
    box.x *= density; box.y *= density; box.width *= density; box.height *= density;
    const start = performance.now();
    const base = await capture(signal);
    if (typeof base !== "string") throw new Error(base?.message ?? "Missing publication image");
    const renderMs = performance.now() - start;
    const camera = c.plugin.helpers.viewportScreenshot.imagePass._camera;
    for (const name of ["position", "up", "target", "mode", "fov"]) {
        if (JSON.stringify(camera.state[name]) !== JSON.stringify(scene.camera[name])) throw new Error("Wrong image camera");
    }
    const labels = inspect(c, scene, camera, density);
    const canvas = document.createElement("canvas");
    canvas.width = 800 * density; canvas.height = 600 * density;
    const ctx = canvas.getContext("2d")!;
    const decode = performance.now();
    const image = new Image();
    image.src = base;
    await image.decode();
    if (image.width !== canvas.width || image.height !== canvas.height) throw new Error("Invalid native size");
    ctx.drawImage(image, 0, 0);
    const decodeMs = performance.now() - decode;
    const first = performance.now();
    ctx.save();
    ctx.scale(density, density);
    for (const label of labels) {
        if (!options.transparent && options.preset === "publication-dark") {
            label.color = label.text === "Asp10 O" ? "#ffb39d" : "#cce5ff";
        }
        annotate(ctx, label, options.transparent);
    }
    ctx.restore();
    const labelMs = performance.now() - first;
    const control = performance.now();
    const withoutLegend = canvas.toDataURL();
    const compose = performance.now();
    // Confine SVG edge filtering to the declared integer pixel extent.
    const tile = document.createElement("canvas");
    tile.width = Math.ceil(box.width);
    tile.height = Math.ceil(box.height);
    const tileContext = tile.getContext("2d")!;
    tileContext.translate(-box.x, -box.y);
    await drawMovieOverlays(tileContext, overlay, signal);
    ctx.drawImage(tile, box.x, box.y);
    const legendMs = performance.now() - compose;
    const encode = performance.now();
    const uri = canvas.toDataURL();
    const encodeMs = performance.now() - encode;
    const totalMs = performance.now() - started - (compose - control);
    return { uri, renderMs, totalMs, withoutLegend, decodeMs, labelMs, legendMs, encodeMs,
        ...(retainNative ? { native: base } : {}),
        composition: { labels, ...(density === 1 ? {} : { labelScale: density }),
            legend: box, sectionDisc: false, projectedAtom: 82 } };
}
