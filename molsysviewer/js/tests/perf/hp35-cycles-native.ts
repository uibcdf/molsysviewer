/** Transfer the visible HP35 cartoon meshes from a saved Movie sample. */
import { GlbExporter } from "molstar/lib/extensions/geo-export/glb-exporter";
import { Box3D } from "molstar/lib/mol-math/geometry";
import { SyncRuntimeContext } from "molstar/lib/mol-task/execution/synchronous";

export async function captureCartoon(controller: any) {
    const canvas = controller.plugin.canvas3d;
    // An origin at zero keeps GLB positions in the same Å basis as the
    // received camera, cut plane and frozen coordinate witnesses.
    const exporter = new GlbExporter(Box3D());
    const canvasObjects = new Set(canvas.getRenderObjects());
    const identity = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1];
    const objects = [];
    for (const ref of controller.state.globalReprs) {
        const { repr } = controller.plugin.state.data.cells.get(ref).obj.data;
        for (const object of repr.renderObjects) {
            const { values } = object;
            if (!canvasObjects.has(object) || !object.state.visible || !values.drawCount.ref.value) continue;
            const transform = values.uClipObjectTransform.ref.value;
            if (object.type !== "mesh" || values.dClipObjectCount.ref.value !== 1
                || Array.from(transform.slice(0, 16)).some((value, i) => value !== identity[i])) {
                throw Error("Expected a visible cartoon mesh with one world-space clip plane");
            }
            const instances = values.uInstanceCount.ref.value;
            objects.push({ instances, draw_count: values.drawCount.ref.value });
            await exporter.add(object, canvas.webgl, SyncRuntimeContext);
        }
    }
    if (objects.length !== 24) throw Error("Expected one cartoon mesh per HP35 copy");
    const bytes = (await exporter.getData()).glb;
    let binary = "";
    for (let i = 0; i < bytes.length; i += 8192) binary += String.fromCharCode(...bytes.subarray(i, i + 8192));
    const { width, height } = canvas.camera.viewport;
    return { glb: btoa(binary), objects, camera: controller.getCameraSnapshot(), size_px: [width, height] };
}
