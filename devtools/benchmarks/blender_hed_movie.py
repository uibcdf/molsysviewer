"""Build one self-contained Blender scene per verified HED Movie sample."""

import json
import sys
from hashlib import sha256
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector


def build(work):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from blender_181l_project import camera_in, collection, import_mesh, material, object_in

    for folder in sorted(work.iterdir()):
        project = folder / "scene.blend"
        if project.exists():
            raise FileExistsError(project)
        raw = (folder / "packet.json").read_text("ascii")
        packet = json.loads(raw)
        geometry = folder / "geometry.npz"
        if (
            packet["format"] != "molsysviewer.hed-blender-movie@1"
            or sha256(geometry.read_bytes()).hexdigest() != packet["geometry_sha256"]
        ):
            raise ValueError("Changed prepared HED packet or mesh buffers.")
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.context.preferences.filepaths.save_version = 0
        scene = bpy.context.scene
        index = packet["movie_sample"]["index"]
        scene.name = f"HED Movie sample {index}"
        scene.frame_set(index + 1)
        scene.render.resolution_x, scene.render.resolution_y = packet["scene"]["size_px"]
        scene.render.resolution_percentage = 100
        scene.render.filepath = "//"
        bpy.data.texts.new("MolSysViewer Movie sample").write(raw)
        basis = Matrix(packet["world_from_source"])
        origin, scale = Vector(packet["origin_angstrom"]), packet["angstrom_per_unit"]
        scene.camera = camera_in(
            collection("Camera"),
            packet["scene"]["camera"],
            lambda xyz, basis=basis, origin=origin, scale=scale: basis @ ((Vector(xyz) - origin) / scale),
            basis,
            scale,
            True,
        )
        scene.camera.name = "Movie sample camera"
        groups = {owner: collection(owner) for owner in sorted({row["owner"] for row in packet["meshes"]})}
        with np.load(geometry, allow_pickle=False) as arrays:
            for row in packet["meshes"]:
                name = f"{row['owner']} · {row['index']}"
                paint = material(name, row["alpha"])
                item = object_in(groups[row["owner"]], name, import_mesh(name, arrays, row, packet, paint))
                item["native_node_index"] = row["index"]
        bpy.context.view_layer.update()
        bpy.ops.wm.save_as_mainfile(filepath=str(project))


if __name__ == "__main__":
    build(Path(sys.argv[sys.argv.index("--") + 1]).resolve(strict=True))
