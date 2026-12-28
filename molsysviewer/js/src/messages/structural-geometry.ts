/** Read the native meshes of one completed structural draw in Å. */
import { GlbExporter } from "molstar/lib/extensions/geo-export/glb-exporter";
import { Box3D } from "molstar/lib/mol-math/geometry";
import type { PluginStateObject } from "molstar/lib/mol-plugin-state/objects";
import { SyncRuntimeContext } from "molstar/lib/mol-task/execution/synchronous";
import { readCanvasDraw } from "../managers/canvas-draw";
import type { MolSysViewerController } from "../managers/viewer-controller";
import { clipPlaneRotation } from "../plugin/clip-plane";

export type StructuralGeometryController = Pick<MolSysViewerController,
    "plugin" | "getStructureData" | "getCameraSnapshot" | "trajectory">
    & Partial<Pick<MolSysViewerController, "annotations">>;

export type StructuralGeometryRequest = {
    atoms: number;
    frame: number;
    /** Only a detached print scene can request a different projection. */
    projection?: "perspective" | "orthographic";
    annotations?: { tag: string; atom_index: number; text: string }[];
    sections: {
        point_angstrom: [number, number, number];
        normal: [number, number, number];
        invert: boolean;
    }[];
};

class StructuralGeometryUnsupported extends Error {
    override name = "StructuralGeometryUnsupported";
}

class StructuralGeometryLimit extends Error {
    override name = "StructuralGeometryLimit";
}

export async function captureStructuralGeometry(controller: StructuralGeometryController,
    expected: StructuralGeometryRequest, timeout = 30000, signal?: AbortSignal) {
    const canvas = controller.plugin.canvas3d;
    if (!canvas) throw new Error("The exported scene has no native canvas.");
    const ready = () => {
        const structure = controller.getStructureData();
        return structure?.elementCount === expected.atoms
            && controller.trajectory.getTrajectoryState().currentFrame === expected.frame
            && !controller.plugin.state.data.behaviors.isUpdating.value && canvas.commitQueueSize.value === 0;
    };
    const camera = await readCanvasDraw(canvas, () => controller.getCameraSnapshot(), timeout, signal, ready);
    const projection = expected.projection ?? "perspective";
    if (!camera || camera.mode !== projection) {
        throw new StructuralGeometryUnsupported(`Select a ${projection} camera.`);
    }
    const clips = controller.plugin.managers.structure.component.state.options.clipObjects.objects;
    if (clips.length !== expected.sections.length || clips.some((clip, index) => {
        const section = expected.sections[index];
        return clip.type !== "plane" || clip.invert !== section.invert
            || section.point_angstrom.some((value, axis) => Math.abs(value - clip.position[axis]) > 1e-8)
            || JSON.stringify(clip.rotation) !== JSON.stringify(clipPlaneRotation(section.normal));
    })) throw new Error("The canvas did not receive the saved structural sections.");
    let annotations;
    if (expected.annotations !== undefined) {
        if (!controller.annotations?.isGeometryCurrent()) throw new Error("The atom callouts are not current.");
        annotations = controller.annotations.captureAtomCallouts(expected.annotations);
    }

    // Keep coordinates in Å in the original scene basis. Blender applies
    // glTF's Y-up to Z-up transform when it imports the self-contained mesh.
    const exporter = new GlbExporter(Box3D());
    const geometry = [];
    const rendered = new Set(canvas.getRenderObjects());
    const tree = controller.plugin.state.data.tree;
    const { width, height } = canvas.camera.viewport;
    let drawBudget = 0;
    for (const cell of controller.plugin.state.data.cells.values()) {
        // The probe and the exported page have separate Mol* module
        // instances. A StateObject class identity check cannot cross them.
        if (!cell.obj || cell.state.isHidden || cell.transform.transformer.id !== "ms-plugin.structure-representation-3d") {
            continue;
        }
        const representation = cell.obj as PluginStateObject.Molecule.Structure.Representation3D;
        for (const object of representation.data.repr.renderObjects) {
            const values = object.values;
            if (!rendered.has(object) || !object.state.visible || !values.drawCount.ref.value) continue;
            if (!["mesh", "spheres", "cylinders"].includes(object.type)
                || values.dClipObjectCount.ref.value !== expected.sections.length) {
                throw new StructuralGeometryUnsupported(`Unsupported structural object or clipping state: ${object.type}`);
            }
            // Mol* chooses glTF's BLEND mode from uniform alpha only.
            if (values.dTransparency.ref.value && values.uAlpha.ref.value >= 1) {
                throw new StructuralGeometryUnsupported("Local transparency would become opaque in the Blender mesh.");
            }
            drawBudget += values.drawCount.ref.value * values.uInstanceCount.ref.value;
            if (drawBudget > 1_500_000) {
                throw new StructuralGeometryLimit("The native structure exceeds the Blender geometry export budget.");
            }
            signal?.throwIfAborted();
            await exporter.add(object, canvas.webgl, SyncRuntimeContext);
            geometry.push({ type: object.type, instances: values.uInstanceCount.ref.value });
        }
    }
    if (!geometry.length) throw new StructuralGeometryUnsupported("The canvas has no supported visible structural geometry.");
    const bytes = (await exporter.getData()).glb;
    signal?.throwIfAborted();
    if (!ready() || tree !== controller.plugin.state.data.tree
        || width !== canvas.camera.viewport.width || height !== canvas.camera.viewport.height
        || JSON.stringify(camera) !== JSON.stringify(controller.getCameraSnapshot())) {
        throw new Error("The scene changed while reading its native geometry.");
    }
    if (bytes.length > 12 * 1024 * 1024) throw new StructuralGeometryLimit("The native Blender mesh exceeds 12 MiB.");
    let binary = "";
    for (let i = 0; i < bytes.length; i += 8192) {
        binary += String.fromCharCode(...bytes.subarray(i, i + 8192));
    }
    return { camera, geometry, size_px: [width, height], glb: btoa(binary),
        ...(annotations === undefined ? {} : { annotations }) };
}
