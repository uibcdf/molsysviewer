"""Import a trusted MolSysViewer capture inside an isolated Blender process."""

import json
import math
import sys
from hashlib import file_digest
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector


def basis(values):
    x, y, z = values
    return Vector((x, -z, y))


def clip(obj, sections):
    world = obj.matrix_world
    inverse = world.inverted()
    transpose = world.to_3x3().transposed()
    mesh = bmesh.new()
    try:
        mesh.from_mesh(obj.data)
        for plane in sections:
            normal = basis(plane["normal"]).normalized()
            if plane["invert"]:
                normal.negate()
            bmesh.ops.bisect_plane(
                mesh,
                geom=[*mesh.verts, *mesh.edges, *mesh.faces],
                dist=1e-6,
                plane_co=inverse @ basis(plane["point_angstrom"]),
                plane_no=(transpose @ normal).normalized(),
                clear_outer=True,
            )
        mesh.to_mesh(obj.data)
    finally:
        mesh.free()
    obj.data.update()


def build(packet_path, output):
    packet = json.loads(packet_path.read_text(encoding="utf-8"))
    with packet_path.with_name("structure.glb").open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != packet["geometry_sha256"]:
            raise ValueError("The captured geometry changed before import.")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if bpy.app.version[:2] != (4, 5) or not bpy.app.build_options.cycles:
        raise ValueError("Use Blender 4.5 LTS for this development workflow.")
    if bpy.ops.import_scene.gltf(filepath=str(packet_path.with_name("structure.glb"))) != {"FINISHED"}:
        raise ValueError("Blender did not import the captured structural geometry.")
    scene = bpy.context.scene
    scene.name = "MolSysViewer structural still"
    meshes = [obj for obj in scene.objects if obj.type == "MESH"]
    count = sum(row["instances"] for row in packet["geometry"])
    if len(meshes) != count or len(meshes) != len(scene.objects):
        raise ValueError("The frozen scene did not import the expected native mesh inventory.")
    for obj in meshes:
        if packet["sections"]:
            # glTF nodes can share source meshes. Each clip applies in world space.
            obj.data = obj.data.copy()
            clip(obj, packet["sections"])
    if not any(obj.data.polygons for obj in meshes):
        raise ValueError("The structural sections leave no visible mesh.")

    camera = bpy.data.objects.new("MolSysViewer camera", bpy.data.cameras.new("MolSysViewer camera"))
    scene.collection.objects.link(camera)
    snapshot = packet["camera"]
    camera.location = basis(snapshot["position"])
    direction = basis(snapshot["target"]) - camera.location
    forward = direction.normalized()
    right = forward.cross(basis(snapshot["up"])).normalized()
    if not right.length or not 0 < snapshot["fov"] < math.pi:
        raise ValueError("The captured camera is degenerate.")
    camera.rotation_euler = Matrix((right, right.cross(forward), -forward)).transposed().to_euler()
    camera.data.sensor_fit = "VERTICAL"
    span = 2 * math.tan(snapshot["fov"] / 2)
    if snapshot["mode"] == "orthographic":
        # Mol* defines the vertical extent at the target, in Å.
        camera.data.type = "ORTHO"
        camera.data.ortho_scale = span * direction.length
        if not math.isclose(camera.data.ortho_scale, span * direction.length, rel_tol=1e-6):
            raise ValueError("The captured view exceeds Blender's orthographic scale range.")
    elif snapshot["mode"] == "perspective":
        lens = camera.data.sensor_height / span
        camera.data.lens = lens
        if not math.isclose(camera.data.lens, lens, rel_tol=1e-6):
            raise ValueError("The captured field of view exceeds Blender's lens range.")
    else:
        raise ValueError("Unknown structural camera projection.")
    camera.data.clip_start, camera.data.clip_end = 0.001, 10000.0
    scene.camera = camera
    scene.render.resolution_x, scene.render.resolution_y = packet["size_px"]
    scene.render.resolution_percentage = 100
    scene.render.filepath = "//"
    if "lighting_script_sha256" in packet:
        # Load the packaged rig from the same directory as this worker.
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from blender_cycles_still import light_scene

        light_scene(scene, camera)
        scene.render.engine = "CYCLES"
        scene.cycles.device = "CPU"
        scene.cycles.samples = packet.get("samples", 32)
        scene.render.film_transparent = True
    scene["Å per Blender unit"] = packet["angstrom_per_blender_unit"]
    scene["MolSysViewer structure index"] = packet["structure_index"]
    bpy.data.texts.new("MolSysViewer source").write(packet_path.read_text(encoding="utf-8"))
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(output))


if __name__ == "__main__":
    build(*map(Path, sys.argv[sys.argv.index("--") + 1 :]))
