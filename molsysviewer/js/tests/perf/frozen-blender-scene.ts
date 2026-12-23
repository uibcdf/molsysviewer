/** Read native structural geometry from the ordinary exported MolSysViewer canvas. */
import { GlbExporter } from "molstar/lib/extensions/geo-export/glb-exporter";
import { Box3D } from "molstar/lib/mol-math/geometry";
import type { PluginStateObject } from "molstar/lib/mol-plugin-state/objects";
import { SyncRuntimeContext } from "molstar/lib/mol-task/execution/synchronous";
import { readCanvasDraw } from "../../src/managers/canvas-draw";
import type { MolSysViewerController } from "../../src/managers/viewer-controller";
import { clipPlaneRotation } from "../../src/plugin/clip-plane";

export async function capture(controller: MolSysViewerController, expected: {
    atoms: number;
    frame: number;
    sections: {
        point_angstrom: [number, number, number];
        normal: [number, number, number];
        invert: boolean;
    }[];
}) {
    const canvas = controller.plugin.canvas3d;
    if (!canvas) throw new Error("The exported scene has no native canvas.");
    const ready = () => {
        const structure = controller.getStructureData();
        return structure?.elementCount === expected.atoms
            && controller.trajectory.getTrajectoryState().currentFrame === expected.frame
            && !controller.plugin.state.data.behaviors.isUpdating.value && canvas.commitQueueSize.value === 0;
    };
    const camera = await readCanvasDraw(canvas, () => controller.getCameraSnapshot(), 30000, undefined, ready);
    if (!camera || camera.mode !== "perspective") throw new Error("Select a perspective camera.");
    const clips = controller.plugin.managers.structure.component.state.options.clipObjects.objects;
    if (clips.length !== expected.sections.length || clips.some((clip, index) => {
        const section = expected.sections[index];
        return clip.type !== "plane" || clip.invert !== section.invert
            || section.point_angstrom.some((value, axis) => Math.abs(value - clip.position[axis]) > 1e-8)
            || JSON.stringify(clip.rotation) !== JSON.stringify(clipPlaneRotation(section.normal));
    })) throw new Error("The canvas did not receive the saved structural sections.");

    // Keep coordinates in Å in the original scene basis. Blender applies
    // glTF's Y-up to Z-up transform when it imports the self-contained mesh.
    const exporter = new GlbExporter(Box3D());
    const geometry = [];
    const rendered = new Set(canvas.getRenderObjects());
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
                throw new Error(`Unsupported structural object or clipping state: ${object.type}`);
            }
            await exporter.add(object, canvas.webgl, SyncRuntimeContext);
            geometry.push({ type: object.type, instances: values.uInstanceCount.ref.value });
        }
    }
    if (!geometry.length) throw new Error("The canvas has no supported visible structural geometry.");
    if (!ready() || JSON.stringify(camera) !== JSON.stringify(controller.getCameraSnapshot())) {
        throw new Error("The scene changed while reading its native geometry.");
    }
    const bytes = (await exporter.getData()).glb;
    let binary = "";
    for (let i = 0; i < bytes.length; i += 8192) {
        binary += String.fromCharCode(...bytes.subarray(i, i + 8192));
    }
    const { width, height } = canvas.camera.viewport;
    return { camera, geometry, size_px: [width, height], glb: btoa(binary) };
}
