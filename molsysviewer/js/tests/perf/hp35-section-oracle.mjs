/** Coordinate and native clipping witnesses shared by the two HP35 receivers. */
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFile } from "node:fs/promises";
import { resolve } from "node:path";

export const digest = bytes => createHash("sha256").update(bytes).digest("hex");

export async function readHp35Inputs(study, fixture) {
    const plan = JSON.parse(await readFile(resolve(study, "authoring.json"), "utf8"));
    const manifest = await readFile(resolve(fixture, "SHA256SUMS"), "utf8");
    assert.equal(digest(manifest), plan.fixture_manifest_sha256);
    const sums = manifest.trimEnd().split("\n");
    const metadataBytes = await readFile(resolve(fixture, "metadata.json"));
    assert.ok(sums.includes(`${digest(metadataBytes)}  metadata.json`));
    const metadata = JSON.parse(metadataBytes);
    const source = await readFile(resolve(fixture, "array-0.bin"));
    assert.ok(sums.includes(`${digest(source)}  array-0.bin`));
    const [coordinateArray] = metadata.structural_arrays;
    const atomCount = metadata.n_atoms;
    assert.deepEqual(coordinateArray.shape, [metadata.n_structures, 3, atomCount]);
    assert.equal(source.byteLength, metadata.n_structures * 3 * atomCount * 4);
    // Earlier retained 104,856-atom recipes predate the explicit mesh count.
    const meshCount = plan.cartoon_mesh_count ?? 24;
    const transferBytes = metadata.structural_arrays.reduce((total, array) => total + array.byte_length, 0);
    const expectedCoordinates = index => plan.atom_indices.map(atom => [0, 1, 2].map(axis =>
        source.readFloatLE(4 * ((index * 3 + axis) * atomCount + atom))));
    return { plan, atomCount, meshCount, transferBytes, expectedCoordinates };
}

function within(actual, expected, tolerance, label) {
    assert.equal(actual.length, expected.length, label);
    const error = Math.max(...actual.map((coordinate, axis) => Math.abs(coordinate - expected[axis])));
    assert.ok(error <= tolerance, `${label}: expected ${expected}, received ${actual} (max error ${error})`);
    return error;
}

export function readHp35Native({ indices, viewerId }) {
    const c = viewerId === undefined ? window.__molsysviewerDocsController : window.hp35Controllers.find(
        controller => controller.canvasHost.isConnected && controller.model.get("runtime_viewer_id") === viewerId,
    );
    if (!c) throw new Error("Missing receiving canvas for the requested HP35 widget.");
    const glCanvas = c.plugin.canvas3dContext.canvas;
    if (!glCanvas.isConnected) throw new Error("HP35 canvas is detached.");
    const time = viewerId === undefined ? window.__molsysviewerDocsMovie.state.time_ms : undefined;
    const structure = c.getStructureData();
    const { x, y, z } = structure.models[0].atomicConformation;
    const canvas = c.plugin.canvas3d, gl = canvas.webgl.gl;
    const members = new Set(canvas.getRenderObjects());
    const meshes = [...c.state.globalReprs]
        .flatMap(ref => c.plugin.state.data.cells.get(ref).obj.data.repr.renderObjects)
        .filter(object => object.type === "mesh" && members.has(object) && object.state.visible
            && object.values.drawCount.ref.value > 0);
    const planes = meshes.map(({ values }) => {
        const [qx, qy, qz, qw] = values.uClipObjectRotation.ref.value;
        return {
            count: values.dClipObjectCount.ref.value,
            type: values.uClipObjectType.ref.value[0],
            invert: Boolean(values.uClipObjectInvert.ref.value[0]),
            position: Array.from(values.uClipObjectPosition.ref.value.slice(0, 3)),
            normal: [2 * (qx * qy - qz * qw), 1 - 2 * (qx * qx + qz * qz), 2 * (qy * qz + qx * qw)],
        };
    });
    return {
        time_ms: time, viewer_id: viewerId, frame: c.trajectory.getTrajectoryState().currentFrame,
        ready_frame: c.readMovingVisualState()?.structure_index,
        atom_count: structure.elementCount, coordinates: indices.map(i => [x[i], y[i], z[i]]),
        selection: [...new Set(c.activeSelection.getCurrentItems().flatMap(item => item.atom_indices))].sort((a, b) => a - b),
        sections: c.scene._activeSections.map(row => row.tag), planes,
        renderer: gl.getParameter(gl.getExtension("WEBGL_debug_renderer_info").UNMASKED_RENDERER_WEBGL),
    };
}

export function assertHp35Sample({ plan, atomCount, meshCount, expectedCoordinates }, native, time) {
    const [, expectedFrame] = plan.structure_keys.findLast(([at]) => at <= time);
    assert.match(native.renderer, /NVIDIA/);
    assert.equal(native.frame, expectedFrame);
    assert.equal(native.ready_frame, expectedFrame);
    assert.equal(native.atom_count, atomCount);
    const maximumError = Math.max(...expectedCoordinates(expectedFrame).map((position, i) =>
        within(native.coordinates[i], position, 2e-5, `atom ${plan.atom_indices[i]}`)));
    assert.deepEqual(native.sections, [plan.section_tag]);
    assert.equal(native.planes.length, meshCount, "Expected one visible native cartoon mesh per HP35 copy");
    const fraction = time / plan.duration_ms;
    const [start, stop] = plan.section_endpoints_angstrom;
    const point = start.map((value, axis) => value + fraction * (stop[axis] - value));
    const angle = fraction * Math.atan2(plan.section_normals[1][1], plan.section_normals[1][0]);
    const normal = [Math.cos(angle), Math.sin(angle), 0];
    for (const plane of native.planes) {
        assert.equal(plane.count, 1, "Expected one clip plane per mesh");
        assert.equal(plane.type, 1);
        assert.equal(plane.invert, false);
        within(plane.position, point, 2e-5, "native clip anchor");
        within(plane.normal, normal, 2e-6, "native clip normal");
    }
    assert.deepEqual(native.selection, plan.active_selection);
    return maximumError;
}
