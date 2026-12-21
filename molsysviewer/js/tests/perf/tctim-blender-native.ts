/** Read the actual Mol* cartoon and editable scalar-site geometry for 1TCD. */
import { GlbExporter } from "molstar/lib/extensions/geo-export/glb-exporter";
import { Box3D } from "molstar/lib/mol-math/geometry";
import { SyncRuntimeContext } from "molstar/lib/mol-task/execution/synchronous";

export async function captureTcTIM(scene: any) {
    const h = (window as any).Harness;
    const c = await h.createController("root");
    try {
        for (const message of scene.messages) await c.handleMessage(message, { throwOnError: true });
        const cv = c.plugin.canvas3d;
        const draw = () => h.readCanvasDraw(cv, () => c.getCameraSnapshot(), 30000, undefined,
            () => !c.plugin.state.data.behaviors.isUpdating.value && cv.commitQueueSize.value === 0);
        await c.setCameraSnapshot(scene.camera, 0);
        cv.commit(true);
        const camera = await draw();
        const atomCount = c.getStructureData()?.elementCount;
        const frame = c.trajectory.getTrajectoryState().currentFrame;
        if (atomCount !== 3983 || frame !== 0 || !camera || Object.keys(scene.camera).some(key =>
            JSON.stringify(camera[key]) !== JSON.stringify(scene.camera[key]))) {
            throw new Error("The received TcTIM atom inventory, frame or camera differs from the fixture");
        }
        const data = (ref: string) => c.plugin.state.data.cells.get(ref)?.obj?.data;
        const sites = [];
        for (const chain of ["A", "B"]) {
            const region = c.state.regionIndex.get("interface-" + chain);
            const structure = data(region.component);
            const repr = data(region.representations[0]).repr;
            const [spheres] = repr.renderObjects;
            if (repr.renderObjects.length !== 1 || !spheres.state.visible) {
                throw new Error("Expected one visible scalar representation");
            }
            const sizeFactor = spheres.values.uSizeFactor.ref.value;
            for (const unit of structure.units) for (const element of unit.elements) {
                const location = { kind: "element-location", structure, unit, element };
                const atom = unit.model.atomicHierarchy.atomSourceIndex.value(element);
                const xyz = unit.conformation.position(element, [0, 0, 0]);
                const color = Number(repr.theme.color.color(location, false));
                const radius = repr.theme.size.size(location) * sizeFactor;
                const point = h.projectScenePosition(c, xyz);
                sites.push({ chain, atom, xyz, color, radius, point: [point.x, point.y] });
            }
        }
        const bounds = Box3D.fromSphere3D(Box3D(), cv.boundingSphereVisible);
        const center = bounds.min.map((value, i) => (value + bounds.max[i]) / 2);
        const exporter = new GlbExporter(bounds);
        let exported = 0;
        for (const ref of c.state.globalReprs) for (const object of data(ref).repr.renderObjects) {
            if (!object.state.visible || !object.values.drawCount.ref.value) continue;
            if (object.type !== "mesh" || object.values.dClipObjectCount.ref.value) {
                throw new Error("The reference cartoon requires visible, unclipped native meshes");
            }
            await exporter.add(object, cv.webgl, SyncRuntimeContext);
            exported += object.values.uInstanceCount.ref.value;
        }
        if (!exported) throw new Error("No context geometry was exported");
        const bytes = (await exporter.getData()).glb;
        let binary = "";
        for (let i = 0; i < bytes.length; i += 8192) binary += String.fromCharCode(...bytes.subarray(i, i + 8192));
        const gl = cv.webgl.gl;
        const info = gl.getExtension("WEBGL_debug_renderer_info");
        if (!(gl instanceof WebGL2RenderingContext) || !info) throw new Error("Unidentified WebGL2 context");
        return {
            camera, atomCount, frame, sites, center, exported, canvas: [cv.camera.viewport.width, cv.camera.viewport.height],
            renderer: String(gl.getParameter(info.UNMASKED_RENDERER_WEBGL)), glb: btoa(binary),
        };
    } finally {
        c.dispose();
    }
}
