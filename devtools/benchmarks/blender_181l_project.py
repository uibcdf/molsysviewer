"""Build or inspect the 181L prototype inside the explicitly selected Blender."""

import argparse
import json
import math
import sys
from hashlib import sha256
from pathlib import Path

import bmesh
import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

FORMAT = "molsysviewer.181l-blender@1"
PACKET_NAME = "MolSysViewer 181L source"
SECTION_NAME = "Structural section · Invert cut"
NORMAL_COMPONENTS = tuple(f"MolSysViewer normal {axis}" for axis in "XYZ")


def collection(name):
    result = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(result)
    return result


def object_in(parent, name, data=None):
    result = bpy.data.objects.new(name, data)
    parent.objects.link(result)
    return result


def material(name, alpha):
    result = bpy.data.materials.new(name)
    result.use_nodes = True
    nodes = result.node_tree.nodes
    shader = nodes.get("Principled BSDF")
    color = nodes.new("ShaderNodeVertexColor")
    color.layer_name = "Mol* color"
    result.node_tree.links.new(color.outputs["Color"], shader.inputs["Base Color"])
    shader.inputs["Roughness"].default_value = 0.72
    shader.inputs["Alpha"].default_value = alpha
    result.diffuse_color = (0.5, 0.5, 0.5, alpha)
    return result


def vectors(mesh):
    coordinates = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
    mesh.vertices.foreach_get("co", coordinates)
    return coordinates.reshape((-1, 3))


def use_custom_normals(mesh):
    if not mesh.polygons:
        return
    normals = np.empty((3, len(mesh.vertices)), dtype=np.float32)
    for name, column in zip(NORMAL_COMPONENTS, normals, strict=True):
        mesh.attributes[name].data.foreach_get("value", column)
    lengths = np.linalg.norm(normals, axis=0)
    np.divide(normals, lengths, out=normals, where=lengths > 0)
    mesh.polygons.foreach_set("use_smooth", np.ones(len(mesh.polygons), dtype=np.bool_))
    mesh.normals_split_custom_set_from_vertices(normals.T.tolist())


def import_mesh(name, arrays, row, packet, paint):
    index = row["index"]
    xyz, normals, faces, colors = (arrays[f"{index}_{key}"] for key in ("positions", "normals", "faces", "colors"))
    basis = np.asarray(packet["world_from_source"], dtype=np.float64)
    positions = (xyz - packet["origin_angstrom"]) @ basis.T / packet["angstrom_per_unit"]
    mesh = bpy.data.meshes.new(name)
    mesh.vertices.add(len(xyz))
    mesh.vertices.foreach_set("co", np.ascontiguousarray(positions.ravel(), dtype=np.float32))
    mesh.loops.add(faces.size)
    mesh.loops.foreach_set("vertex_index", np.ascontiguousarray(faces.ravel(), dtype=np.int32))
    mesh.polygons.add(len(faces))
    mesh.polygons.foreach_set("loop_start", np.arange(0, faces.size, 3, dtype=np.int32))
    mesh.polygons.foreach_set("loop_total", np.full(len(faces), 3, dtype=np.int32))
    mesh.update(calc_edges=True)
    color = mesh.color_attributes.new(name="Mol* color", type="FLOAT_COLOR", domain="POINT")
    color.data.foreach_set("color", colors.ravel().astype(np.float32) / 255)
    for name, values in zip(NORMAL_COMPONENTS, (normals @ basis.T).T, strict=True):
        attr = mesh.attributes.new(name=name, type="FLOAT", domain="POINT")
        attr.data.foreach_set("value", np.ascontiguousarray(values, dtype=np.float32))
    mesh.materials.append(paint)
    use_custom_normals(mesh)
    return mesh


def plane_info(marker):
    return marker.matrix_world.translation, marker.matrix_world.to_3x3() @ Vector((0, 0, 1))


def bisect(original, name, markers, *, invert=False):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    try:
        bm.from_mesh(original)
        for marker in markers:
            point, normal = plane_info(marker)
            keep_negative = (marker["retained_side"] == "negative") != invert
            bmesh.ops.bisect_plane(
                bm,
                geom=[*bm.verts, *bm.edges, *bm.faces],
                dist=1e-7,
                plane_co=point,
                plane_no=normal,
                clear_outer=keep_negative,
                clear_inner=not keep_negative,
            )
        bm.to_mesh(mesh)
    finally:
        bm.free()
    mesh.update()
    mesh.materials.append(original.materials[0])
    use_custom_normals(mesh)
    return mesh


def bake_object(parent, name, original, planes, *, inverted=False, driver_source=None):
    result = object_in(parent, name, bisect(original.data, name, planes, invert=inverted))
    result["source_node"] = original["index"]
    if driver_source is not None:
        for key in ("hide_viewport", "hide_render"):
            driver = result.driver_add(key).driver
            driver.type = "SUM" if not inverted else "SCRIPTED"
            variable = driver.variables.new()
            variable.name = "inverse"
            variable.type = "SINGLE_PROP"
            variable.targets[0].id = driver_source
            variable.targets[0].data_path = '["Invert cut"]'
            if inverted:
                driver.expression = "1 - inverse"
    return result


def camera_in(group, source, location, basis, scale, perspective):
    name = "181L publication camera" if perspective else "181L orthographic check"
    camera = object_in(group, name, bpy.data.cameras.new(name))
    forward = (basis @ Vector(np.asarray(source["target"]) - source["position"])).normalized()
    right = forward.cross(basis @ Vector(source["up"])).normalized()
    up = right.cross(forward)
    camera.location = location(source["position"])
    camera.rotation_euler = Matrix((right, up, -forward)).transposed().to_euler()
    data = camera.data
    data.sensor_fit = "VERTICAL"
    data.clip_start = 0.001
    data.clip_end = 1000.0
    half_fov_tan = math.tan(source["fov"] / 2)
    if perspective:
        data.lens = data.sensor_height / (2 * half_fov_tan)
    else:
        data.type = "ORTHO"
        data.ortho_scale = 2 * math.dist(source["target"], source["position"]) * half_fov_tan / scale
    return camera


def build(input_path, output):
    if output.exists():
        raise FileExistsError(output)
    packet_bytes = input_path.read_bytes()
    packet = json.loads(packet_bytes)
    npz = input_path.with_name("geometry.npz")
    with npz.open("rb") as file:
        if packet["format"] != FORMAT or sha256(file.read()).hexdigest() != packet["geometry_sha256"]:
            raise ValueError("Invalid 181L Blender input or changed mesh payload")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = "181L · frame 0"
    scene.render.resolution_x, scene.render.resolution_y = packet["scene"]["size_px"]
    scene.render.resolution_percentage = 100
    scene.render.filepath = "//"
    scene["Å per Blender unit"] = packet["angstrom_per_unit"]
    scene["World origin in Å"] = packet["origin_angstrom"]
    scene["Frozen format"] = FORMAT
    scene.unit_settings.system = "NONE"
    scene.display.shading.color_type = "VERTEX"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.data.texts.new(PACKET_NAME).write(packet_bytes.decode("ascii"))
    view = packet["scene"]
    scale = packet["angstrom_per_unit"]
    origin = np.asarray(packet["origin_angstrom"])
    basis = Matrix(packet["world_from_source"])

    def location(x):
        return basis @ Vector((np.asarray(x) - origin) / scale)

    cameras = collection("Cameras")
    scene.camera = camera_in(cameras, view["camera"], location, basis, scale, True)
    camera_in(cameras, view["camera"], location, basis, scale, False)
    references = collection("References · source planes and label anchors")
    markers = []
    plane_rows = [view["structure"]["section"], *(m["plane"] for m in view["channel"]["mouths"])]
    for name, plane in zip((SECTION_NAME, "Mouth 1 plane", "Mouth 2 plane"), plane_rows, strict=True):
        marker = object_in(references, name)
        marker.empty_display_type = "ARROWS"
        marker.empty_display_size = 0.18
        marker.location = location(plane["point"])
        marker.rotation_euler = (basis @ Vector(plane["normal"])).to_track_quat("Z", "Y").to_euler()
        marker["retained_side"] = plane["retained_side"]
        marker["scope"] = plane["scope"]
        markers.append(marker)
    section, *mouths = markers
    section["Invert cut"] = False
    section.id_properties_ui("Invert cut").update(
        description="Display the opposite baked structural half. Mouths stay fixed."
    )
    for label in view["labels"]:
        anchor = object_in(references, f"Anchor · {label['presentation']['text']}")
        anchor.location = location(label["anchor_point"])
        anchor.empty_display_size = 0.12
        anchor["source_atoms"] = label["atom_indices"]
    sources = collection("Original geometry · uncropped")
    atom_mesh = bpy.data.meshes.new("Ordered atoms")
    atom_mesh.from_pydata([location(p) for p in packet["coordinates_angstrom"]], [], [])
    atoms = object_in(sources, "Ordered source atoms", atom_mesh)
    atoms.hide_render = True
    atoms.hide_set(True)

    structure = collection("Structure · original side")
    opposite = collection("Structure · inverted side")
    wall = collection("Channel wall · both mouths")
    paint = material("Mol* molecular colors", 1)
    wall_paint = material("OpenCASTp channel wall", view["channel"]["wall"]["opacity"])
    with np.load(npz, allow_pickle=False) as arrays:
        bpy.context.view_layer.update()
        for row in packet["meshes"]:
            is_wall = row["scope"] == "channel-wall"
            title = (
                "Channel 1 wall"
                if is_wall
                else f"{'Structure' if row['owner'] == 'whole' else 'Lining'} {row['index']:02d}"
            )
            original = object_in(
                sources, f"Source · {title}", import_mesh(title, arrays, row, packet, wall_paint if is_wall else paint)
            )
            for key in ("index", "scope", "owner", "representation", "ordinal"):
                original[key] = row[key]
            original.hide_render = True
            original.hide_set(True)
            if is_wall:
                bake_object(wall, title, original, mouths)
            else:
                bake_object(structure, title, original, [section], driver_source=section)
                bake_object(opposite, f"{title} · inverse", original, [section], inverted=True, driver_source=section)
    section.select_set(True)
    bpy.context.view_layer.objects.active = section
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                area.spaces.active.region_3d.view_perspective = "CAMERA"
                area.spaces.active.overlay.show_extras = False
    bpy.ops.wm.save_as_mainfile(filepath=str(output))


def area(mesh, scale):
    return math.fsum(p.area for p in mesh.polygons) * scale**2


def inspect(output):
    embedded = bpy.data.texts[PACKET_NAME].as_string()
    packet = json.loads(embedded)
    scene = bpy.context.scene
    scale = scene["Å per Blender unit"]
    sources = {obj["index"]: obj for obj in bpy.data.objects if "index" in obj}
    atom_positions = vectors(bpy.data.objects["Ordered source atoms"].data)
    section, *mouths = [bpy.data.objects[name] for name in (SECTION_NAME, "Mouth 1 plane", "Mouth 2 plane")]
    wall = bpy.data.objects["Channel 1 wall"]
    original_wall = sources[wall["source_node"]]
    width, height = scene.render.resolution_x, scene.render.resolution_y
    anchors = [bpy.data.objects[f"Anchor · {r['presentation']['text']}"] for r in packet["scene"]["labels"]]
    inverse_basis = np.asarray(packet["world_from_source"])
    point, normal = plane_info(section)

    def project(camera):
        pixels = []
        for anchor in anchors:
            pos = world_to_camera_view(scene, camera, anchor.matrix_world.translation)
            pixels.append([pos.x * width, (1 - pos.y) * height])
        return pixels

    def state(invert):
        section["Invert cut"] = invert
        section.update_tag()
        bpy.context.view_layer.update()
        graph = bpy.context.evaluated_depsgraph_get()
        visible = sorted(
            (obj for obj in bpy.data.objects if "source_node" in obj and not obj.evaluated_get(graph).hide_render),
            key=lambda obj: obj["source_node"],
        )
        shown = {obj.name for obj in bpy.data.objects if "source_node" in obj and obj.visible_get()}
        if shown != {obj.name for obj in visible} or wall not in visible:
            raise ValueError("Viewport and render cut selection disagree")
        results = []
        for obj in visible:
            if obj == wall:
                continue
            mesh = obj.data
            index = obj["source_node"]
            distances = (vectors(mesh) - np.asarray(point)) @ np.asarray(normal)
            wrong = distances < -2e-6 if invert else distances > 2e-6
            results.append(
                {
                    "index": index,
                    "area": area(mesh, scale),
                    "source_area": area(sources[index].data, scale),
                    "wrong_side_vertices": int(np.count_nonzero(wrong)),
                    "faces": len(mesh.polygons),
                }
            )
        return {
            "inverted": invert,
            "indices": [item["index"] for item in results],
            "structure": results,
            "wall": {"area": area(wall.data, scale), "mesh": sha256(vectors(wall.data).tobytes()).hexdigest()},
        }

    if section["Invert cut"]:
        raise ValueError("The file did not reopen in its original cut")
    states = [state(invert) for invert in (False, True, False)]
    wall_areas = {"full": area(original_wall.data, scale), "both_mouths": states[0]["wall"]["area"]}
    for name, retained in zip(("without_mouth_1", "without_mouth_2"), reversed(mouths), strict=True):
        mesh = bisect(original_wall.data, name, [retained])
        wall_areas[name] = area(mesh, scale)
        bpy.data.meshes.remove(mesh)
    source_receipt = []
    for index, obj in sorted(sources.items()):
        vertices = vectors(obj.data)
        normal_at_origin = [obj.data.attributes[name].data[0].value for name in NORMAL_COMPONENTS]
        source_receipt.append(
            {
                **{key: obj[key] for key in ("index", "scope", "owner", "representation", "ordinal")},
                "vertices": len(vertices),
                "triangles": len(obj.data.polygons),
                "samples": (vertices[[0, len(vertices) // 2, -1]] @ inverse_basis * scale).tolist(),
                "normal": normal_at_origin,
            }
        )
    signed = (atom_positions - np.asarray(point)) @ np.asarray(normal)
    lining = packet["scene"]["channel"]["lining"]["atom_indices"]
    receipt = {
        "format": scene["Frozen format"],
        "engine_version": bpy.app.version_string,
        "engine_build": bpy.app.build_hash.decode(),
        "embedded_sha256": sha256(embedded.encode("ascii")).hexdigest(),
        "external_dependencies": sorted(path for path in bpy.utils.blend_paths(packed=False) if path not in {"", "//"}),
        "camera_size": [width, height],
        "angstrom_per_unit": scale,
        "perspective_px": project(scene.camera),
        "orthographic_px": project(bpy.data.objects["181L orthographic check"]),
        "chiral_world": atom_positions[packet["chiral_witness"]].tolist(),
        "anchor_indices": [list(obj["source_atoms"]) for obj in anchors],
        "lining_identities": [
            [str(packet["atoms"][key][index]) for key in ("chain_id", "residue_id", "residue_name", "atom_name")]
            for index in lining
        ],
        "retained_centres": [int(np.count_nonzero(signed < 0)), int(np.count_nonzero(signed >= 0))],
        "planes": [
            {"position": list(p), "normal": list(n), "scope": marker["scope"], "retained_side": marker["retained_side"]}
            for marker in (section, *mouths)
            for p, n in [plane_info(marker)]
        ],
        "wall_alpha": wall.data.materials[0].node_tree.nodes.get("Principled BSDF").inputs["Alpha"].default_value,
        "wall_areas": wall_areas,
        "sources": source_receipt,
        "states": states,
    }
    with output.open("x") as handle:
        json.dump(receipt, handle, sort_keys=True, indent=2, allow_nan=False)
        handle.write("\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    producer = commands.add_parser("build")
    producer.add_argument("packet", type=Path)
    producer.add_argument("project", type=Path)
    receiver = commands.add_parser("inspect")
    receiver.add_argument("receipt", type=Path)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    if args.action == "build":
        build(args.packet, args.project)
    else:
        inspect(args.receipt)
