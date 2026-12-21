"""Build or inspect the editable single-frame 1TCD control inside Blender."""

import json
import sys
from hashlib import sha256
from pathlib import Path

import bmesh
import bpy
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Matrix, Vector

FORMAT = "molsysviewer.tctim-blender@1"
PACKET = "MolSysViewer 1TCD source"
PLOT = "TcTIM linked distances.svg"
SITE_KEYS = ("atom", "chain", "residue", "distance", "partner", "color")


def _sha(path):
    return sha256(path.read_bytes()).hexdigest()


def _linear(value):
    return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4


def _srgb(value):
    return round(255 * (12.92 * value if value <= 0.0031308 else 1.055 * value ** (1 / 2.4) - 0.055))


def _shader(identifier, color):
    paint = bpy.data.materials.new(identifier)
    paint.use_nodes = True
    rgb = tuple(_linear(((color >> offset) & 255) / 255) for offset in (16, 8, 0))
    paint.diffuse_color = (*rgb, 1)
    shader = paint.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*rgb, 1)
    shader.inputs["Roughness"].default_value = 0.58
    return paint


def build(source, output):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from blender_181l_project import camera_in, collection, import_mesh, material, object_in

    if output.exists():
        raise FileExistsError(output)
    raw = source.read_text(encoding="ascii")
    packet = json.loads(raw)
    geometry, plot = source.with_name("geometry.npz"), source.with_name("plot.svg")
    if packet["format"] != FORMAT or _sha(geometry) != packet["geometry_sha256"] or _sha(plot) != packet["plot_sha256"]:
        raise ValueError("The 1TCD packet or an associated asset changed")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = "TcTIM · measured 1TCD interface · frame 0"
    scene.render.resolution_x, scene.render.resolution_y = packet["scene"]["size_px"]
    scene.render.resolution_percentage = 100
    scene.render.filepath = "//"
    scene["Å per Blender unit"] = packet["angstrom_per_unit"]
    bpy.context.preferences.filepaths.save_version = 0
    bpy.data.texts.new(PACKET).write(raw)
    bpy.data.texts.new(PLOT).write(plot.read_text(encoding="utf-8"))
    basis, origin, scale = (
        Matrix(packet["world_from_source"]),
        Vector(packet["origin_angstrom"]),
        packet["angstrom_per_unit"],
    )

    def position(xyz):
        return basis @ ((Vector(xyz) - origin) / scale)

    scene.camera = camera_in(collection("Cameras"), packet["scene"]["camera"], position, basis, scale, True)
    scene.camera.name = "TcTIM published perspective"
    context = collection("Native Mol* cartoon")
    paint = material("Mol* cartoon colour", 1)
    with np.load(geometry, allow_pickle=False) as arrays:
        for row in packet["meshes"]:
            name = f"Mol* cartoon {row['index']}"
            item = object_in(context, name, import_mesh(name, arrays, row, packet, paint))
            item["native_mesh_index"] = row["index"]

    sites = {chain: collection(f"Chain {chain} · minimum Cα distances") for chain in "AB"}
    unit = bpy.data.meshes.new("Editable Cα sphere")
    mesh = bmesh.new()
    try:
        bmesh.ops.create_uvsphere(mesh, u_segments=32, v_segments=16, radius=1)
        for face in mesh.faces:
            face.smooth = True
        mesh.to_mesh(unit)
    finally:
        mesh.free()
    unit.materials.append(bpy.data.materials.new("Scalar surface slot"))
    colors = {}
    for row in packet["science"]["sites"]:
        item = object_in(sites[row["chain"]], f"{row['chain']} {row['residue']} CA · atom {row['atom']}", unit)
        for key in SITE_KEYS:
            item[key] = row[key]
        item.location = position(row["xyz"])
        item.scale = (row["radius"] / scale,) * 3
        color = row["color"]
        if color not in colors:
            colors[color] = _shader(f"Viridis {color:06x}", color)
        item.material_slots[0].link = "OBJECT"
        item.material_slots[0].material = colors[color]
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(output))


def inspect(output):
    scene = bpy.context.scene
    raw = bpy.data.texts[PACKET].as_string()
    packet = json.loads(raw)
    source = packet["scene"]["source"]
    scale, basis, origin = (
        scene["Å per Blender unit"],
        Matrix(packet["world_from_source"]),
        Vector(packet["origin_angstrom"]),
    )
    width, height = scene.render.resolution_x, scene.render.resolution_y
    meshes = sorted(
        (
            dict(index=item["native_mesh_index"], vertices=len(item.data.vertices), triangles=len(item.data.polygons))
            for item in scene.objects
            if "native_mesh_index" in item
        ),
        key=lambda row: row["index"],
    )
    items = {item["atom"]: item for item in scene.objects if "atom" in item}
    if len(items) != len([item for item in scene.objects if "atom" in item]):
        raise ValueError("Duplicate editable atom identity")
    sites = []
    for row in packet["science"]["sites"]:
        item = items[row["atom"]]
        point = item.matrix_world.translation
        projection = world_to_camera_view(scene, scene.camera, point)
        shader = item.material_slots[0].material.node_tree.nodes.get("Principled BSDF")
        rgb = shader.inputs["Base Color"].default_value[:3]
        color = sum(_srgb(value) << offset for value, offset in zip(rgb, (16, 8, 0), strict=True))
        site = {key: item[key] for key in SITE_KEYS}
        site.update(
            xyz=list(basis.transposed() @ point * scale + origin),
            radius=item.scale[0] * scale,
            screen=[projection.x * width, (1 - projection.y) * height],
            material_color=color,
        )
        sites.append(site)
    if len(items) != len(sites):
        raise ValueError("Unexpected extra editable sites")
    result = {
        "format": packet["format"],
        "source": source,
        "blender_version": bpy.app.version_string,
        "embedded_sha256": sha256(raw.encode("ascii")).hexdigest(),
        "plot_sha256": sha256(bpy.data.texts[PLOT].as_string().encode()).hexdigest(),
        "contacts": len(packet["science"]["contacts"]),
        "sites": sites,
        "meshes": meshes,
        "angstrom_per_unit": scale,
        "external_dependencies": sorted(path for path in bpy.utils.blend_paths(packed=False) if path not in {"", "//"}),
    }
    output.write_text(json.dumps(result, sort_keys=True, allow_nan=False, indent=2) + "\n")


if __name__ == "__main__":
    action, *paths = sys.argv[sys.argv.index("--") + 1 :]
    if action == "build":
        build(*map(Path, paths))
    elif action == "inspect":
        inspect(*map(Path, paths))
    else:
        raise ValueError(action)
