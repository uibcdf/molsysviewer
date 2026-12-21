/** Capture a checked Movie draw as native geometry plus vector overlay layers. */
import { GlbExporter } from "molstar/lib/extensions/geo-export/glb-exporter";
import { Box3D } from "molstar/lib/mol-math/geometry";
import { Vec3 } from "molstar/lib/mol-math/linear-algebra";
import { SyncRuntimeContext } from "molstar/lib/mol-task/execution/synchronous";
import { drawMovieOverlays } from "../../src/ui/movie-overlay-composition";

function base64(bytes: Uint8Array) {
    let raw = "";
    for (let i = 0; i < bytes.length; i += 8192) raw += String.fromCharCode(...bytes.subarray(i, i + 8192));
    return btoa(raw);
}

export async function capture(center: [number, number, number]) {
    const c = (window as any).__molsysviewerDocsController;
    const canvas = c.plugin.canvas3d;
    const gl = canvas.webgl.gl;
    const ext = gl.getExtension("WEBGL_debug_renderer_info");
    if (!(gl instanceof WebGL2RenderingContext) || !ext) throw new Error("Missing native WebGL2 identity.");
    const bounds = Box3D.create(Vec3.add(Vec3(), center, [-1, -1, -1]), Vec3.add(Vec3(), center, [1, 1, 1]));
    const exporter = new GlbExporter(bounds);
    const owners = [];
    let node = 0;
    const add = async (owner: string, repr: any) => {
        for (const object of repr.renderObjects) {
            const values = object.values;
            const count = values.uInstanceCount.ref.value;
            if (!object.state.visible || !values.drawCount.ref.value || !count) continue;
            if (!["mesh", "spheres", "cylinders"].includes(object.type) || values.dClipObjectCount.ref.value) {
                throw new Error(`Unsupported native renderable ${owner}/${object.type}`);
            }
            await exporter.add(object, canvas.webgl, SyncRuntimeContext);
            owners.push({ owner, type: object.type, first: node, count });
            node += count;
        }
    };
    const repr = (ref: string) => c.plugin.state.data.cells.get(ref)?.obj?.data.repr;
    for (const owner of ["protein", "pocket", "ligand"]) {
        for (const ref of c.state.regionIndex.get(owner).representations) await add(owner, repr(ref));
    }
    const contact = c.interactions.refs.get("contacts");
    if (contact) await add("contacts", repr(contact));

    const structure = c.getStructureData();
    const coordinates = Array.from({ length: structure.elementCount }) as number[][];
    for (const unit of structure.units) for (const element of unit.elements) {
        const index = unit.model.atomicHierarchy.atomSourceIndex.value(element);
        if (index < 0 || index >= coordinates.length || coordinates[index]) {
            throw new Error("The native frame has duplicate or unmapped atom indices.");
        }
        coordinates[index] = unit.conformation.position(element, [0, 0, 0]);
    }
    if (coordinates.some(row => !row || row.length !== 3)) throw new Error("Native atom coordinates are incomplete.");

    const overlay = c.snapshotMovieOverlays(1024, 576, [
        { kind: "trajectory_plot", tag: "candidate-distance" },
        { kind: "colour_legend", tag: "colour-legend" },
    ]);
    for (const layer of overlay.layers) {
        const box = layer.rendering.view_box;
        const width = 342;
        layer.output = { x: 661, y: layer.kind === "trajectory_plot" ? 206 : 132,
            width, height: Math.round(width * box.height / box.width) };
    }
    const layer = document.createElement("canvas");
    layer.width = 1024;
    layer.height = 576;
    const context = layer.getContext("2d");
    if (!context) throw new Error("No canvas for composing the Movie overlays.");
    await drawMovieOverlays(context, overlay, new AbortController().signal);
    return {
        owners, coordinates, nodeCount: node, center,
        glb: base64((await exporter.getData()).glb),
        overlay, overlayPng: layer.toDataURL("image/png").split(",")[1],
        renderer: String(gl.getParameter(ext.UNMASKED_RENDERER_WEBGL)),
    };
}
