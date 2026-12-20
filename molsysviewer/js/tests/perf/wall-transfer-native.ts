/** Browser-side observations for the frozen 181L transfer experiment. */
import { Box3D } from "molstar/lib/mol-math/geometry";
import { GlbExporter } from "molstar/lib/extensions/geo-export/glb-exporter";
import { SyncRuntimeContext } from "molstar/lib/mol-task/execution/synchronous";

const identity = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1];

function base64(bytes: Uint8Array) {
    let binary = "";
    for (let i = 0; i < bytes.length; i += 8192) binary += String.fromCharCode(...bytes.subarray(i, i + 8192));
    return btoa(binary);
}

function encoded(values: Float32Array | Uint32Array) {
    return base64(new Uint8Array(values.buffer, values.byteOffset, values.byteLength));
}

function sameArray(left: ArrayLike<number>, right: ArrayLike<number>) {
    if (left.length !== right.length) return false;
    for (let i = 0; i < left.length; i++) if (left[i] !== right[i]) return false;
    return true;
}

function planes(object: any) {
    const v = object.values;
    return Array.from({ length: v.dClipObjectCount.ref.value }, (_, i) => {
        if (v.uClipObjectType.ref.value[i] !== 1
            || !sameArray(v.uClipObjectTransform.ref.value.slice(i * 16, (i + 1) * 16), identity)) {
            throw new Error("Expected a world-space native plane");
        }
        const [x, y, z, w] = v.uClipObjectRotation.ref.value.slice(i * 4, i * 4 + 4);
        return {
            point: Array.from(v.uClipObjectPosition.ref.value.slice(i * 3, i * 3 + 3)),
            normal: [2 * (x * y - z * w), 1 - 2 * (x * x + z * z), 2 * (y * z + x * w)],
            invert: Boolean(v.uClipObjectInvert.ref.value[i]),
        };
    });
}

type ObjectRange = {
    scope: string; owner: string; representation: number; ordinal: number;
    kind: string; first: number; count: number; planes: ReturnType<typeof planes>;
};

export async function captureTransfer(fixture: any) {
    const harness = (window as any).Harness;
    const c = await harness.createController("root");
    try {
        const cv = c.plugin.canvas3d!, gl = cv.webgl.gl;
        const debug = gl.getExtension("WEBGL_debug_renderer_info");
        if (!(gl instanceof WebGL2RenderingContext) || !debug) throw new Error("Unidentified WebGL2 context");
        const renderer = String(gl.getParameter(debug.UNMASKED_RENDERER_WEBGL));
        if (!/RTX 2080 Ti/.test(renderer) || /swiftshader|llvmpipe|software/i.test(renderer)) {
            throw new Error("Unexpected renderer " + renderer);
        }
        const draw = () => harness.readCanvasDraw(cv, () => c.getCameraSnapshot(), 30000, undefined,
            () => !c.plugin.state.data.behaviors.isUpdating.value && cv.commitQueueSize.value === 0);
        for (const message of fixture.messages) await c.handleMessage(message, { throwOnError: true });
        const section = fixture.messages.find((m: any) => m.op === "set_sections");
        if (section?.sections.length !== 1 || c.getStructureData()?.elementCount !== 1441) {
            throw new Error("181L publication structure or section missing");
        }
        const repr = (ref: string) => c.plugin.state.data.cells.get(ref)?.obj?.data.repr;
        const oneShape = (tag: string) => {
            const refs = harness.inspectTaggedRefs(c, "shape", tag);
            if (refs.length !== 1) throw new Error("Expected one registered shape for " + tag);
            return repr(refs[0].ref);
        };
        const hideSectionDisc = () => oneShape("__msv_sgizmo_" + section.sections[0].tag).setState({ visible: false });
        hideSectionDisc();
        await c.setCameraSnapshot(fixture.camera, 0);
        cv.commit(true);
        await draw();
        const wall = oneShape(fixture.wallTag);
        const [wallObject] = wall.renderObjects;
        const [locus] = wall.getAllLoci();
        const mesh = locus.shape.geometry;
        if (wall.renderObjects.length !== 1 || mesh.kind !== "mesh" || !wallObject.state.visible
            || !sameArray(wallObject.values.aTransform.ref.value.slice(0, 16), identity)
            || wallObject.values.uInstanceCount.ref.value !== 1) {
            throw new Error("Expected one visible untransformed native wall mesh");
        }
        const positions = mesh.vertexBuffer.ref.value.slice(0, mesh.vertexCount * 3);
        const normals = mesh.normalBuffer.ref.value.slice(0, mesh.vertexCount * 3);
        const triangles = mesh.indexBuffer.ref.value.slice(0, mesh.triangleCount * 3);
        const vertices = { positions: encoded(positions), normals: encoded(normals), triangles: encoded(triangles) };
        const region = (c.state as any).regionIndex.get(fixture.region);
        const component = c.plugin.state.data.cells.get(region.component)?.obj?.data;
        const lining: number[] = component.units.flatMap((unit: any) => Array.from(unit.elements,
            (i: any) => unit.model.atomicHierarchy.atomSourceIndex.value(i)));
        const bounds = Box3D.fromSphere3D(Box3D(), cv.boundingSphereVisible);
        const center = bounds.min.map((x, i) => (x + bounds.max[i]) / 2);

        const exportStage = async () => {
            const camera = await draw();
            if (!camera || c.trajectory.getTrajectoryState().currentFrame !== 0
                || Object.entries(fixture.camera).some(([k, value]) =>
                    JSON.stringify((camera as any)[k]) !== JSON.stringify(value))) {
                throw new Error("The native camera or frame changed");
            }
            const exporter = new GlbExporter(bounds);
            const ranges: ObjectRange[] = [];
            let first = 0;
            const add = async (object: any, scope: string, owner: string, representation: number, ordinal: number) => {
                const { values } = object;
                if (!object.state.visible || !values.drawCount.ref.value || !values.uInstanceCount.ref.value) return;
                const count = values.uInstanceCount.ref.value;
                await exporter.add(object, cv.webgl, SyncRuntimeContext);
                ranges.push({ scope, owner, representation, ordinal, kind: object.type, first, count,
                    planes: planes(object) });
                first += count;
            };
            const groups: [string, Iterable<string>][] = [
                ["whole", (c.state as any).globalReprs], [fixture.region, region.representations],
            ];
            for (const [owner, refs] of groups) {
                for (const [representation, ref] of Array.from(refs).entries()) {
                    for (const [ordinal, object] of repr(ref).renderObjects.entries()) {
                        await add(object, "structure", owner, representation, ordinal);
                    }
                }
            }
            await add(wallObject, "channel-wall", fixture.wallTag, 0, 0);
            const uri = await c.getImageDataUri({
                width: 800, height: 600, cameraSnapshot: fixture.camera, scale: 1, preset: "current",
                signal: new AbortController().signal,
            });
            if (typeof uri !== "string" || !uri.startsWith("data:image/png;base64,")) throw new Error("No native PNG");
            return { glb: (await exporter.getData()).glb, ranges, png: uri.split(",")[1] };
        };
        const original = await exportStage();
        await c.handleMessage({ ...section, sections: [] }, { throwOnError: true });
        const uncut = await exportStage();
        await c.handleMessage(section, { throwOnError: true });
        hideSectionDisc();
        const restored = await exportStage();
        if (!(sameArray(original.glb, uncut.glb) && sameArray(original.glb, restored.glb))) {
            throw new Error("Changing the structural cut changed the native GLB");
        }
        if (original.png === uncut.png || original.png !== restored.png) throw new Error("Native clip negative or restoration failed");
        if (JSON.stringify(original.ranges) !== JSON.stringify(restored.ranges)) throw new Error("Clip records did not restore");
        const anchor = harness.projectScenePosition(c, fixture.anchor);
        return {
            renderer, center, lining, anchor, vertices, glb: base64(original.glb),
            clippedPng: original.png, uncutPng: uncut.png, clipped: original.ranges, uncut: uncut.ranges,
            identicalGlb: true, restoredPng: true,
        };
    } finally { c.dispose(); }
}
