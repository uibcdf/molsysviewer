"""Receive one frozen HP35 cartoon and its world-space cut inside Blender."""

import json
import math
import sys
from hashlib import file_digest
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector


def build(folder):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from blender_181l_project import (
        bisect,
        camera_in,
        collection,
        import_mesh,
        material,
        object_in,
        plane_info,
        vectors,
    )

    raw = (folder / "scene.json").read_text()
    packet = json.loads(raw)
    geometry = folder / "geometry.npz"
    with geometry.open("rb") as stream:
        assert file_digest(stream, "sha256").hexdigest() == packet["geometry_sha256"]
    assert packet["format"] == "molsysviewer.hp35-section-cycles-probe@1"
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = f"HP35 · Movie sample {packet['time_ms']} ms"
    bpy.context.preferences.filepaths.save_version = 0
    scene.render.resolution_x, scene.render.resolution_y = packet["size_px"]
    scene.render.resolution_percentage = 100
    scene.render.filepath = "//"
    bpy.data.texts.new("HP35 Movie source").write(raw)
    basis = Matrix(packet["world_from_source"])
    origin = Vector(packet["origin_angstrom"])
    scale = packet["angstrom_per_unit"]

    def location(point):
        return basis @ ((Vector(point) - origin) / scale)

    scene.camera = camera_in(collection("Camera"), packet["camera"], location, basis, scale, True)
    scene.camera.name = scene.camera.data.name = "HP35 Movie camera"
    source = collection("Uncut native cartoons")
    clipped = collection("Sectioned cartoons")
    paint = material("Mol* cartoon colour", 1)
    cut = packet["plane"]
    marker = object_in(collection("Movie section"), "HP35 animated plane", None)
    marker.location = location(cut["point_angstrom"])
    marker.rotation_euler = (basis @ Vector(cut["normal"])).to_track_quat("Z", "Y").to_euler()
    marker["retained_side"] = "negative"
    bpy.context.view_layer.update()
    applied_point, applied_normal = plane_info(marker)
    point = np.asarray(marker.location)
    normal = np.asarray(basis @ Vector(cut["normal"]))
    rows = []
    with np.load(geometry, allow_pickle=False) as arrays:
        for row in packet["meshes"]:
            label = f"HP35 cartoon {row['index']:02d}"
            original = import_mesh(label, arrays, row, packet, paint)
            original_object = object_in(source, label, original)
            original_object.hide_render = True
            original_object.hide_viewport = True
            cut_mesh = bisect(original, label + " cut", [marker])
            object_in(clipped, label + " cut", cut_mesh)
            retained = vectors(cut_mesh)
            maximum = float(np.max((retained - point) @ normal)) * scale if len(retained) else 0.0
            rows.append(
                {
                    "index": row["index"],
                    "input_vertices": len(original.vertices),
                    "retained_faces": len(cut_mesh.polygons),
                    "retained_area_angstrom2": sum(face.area for face in cut_mesh.polygons) * scale**2,
                    "max_discarded_side_angstrom": maximum,
                }
            )
    assert len(rows) == 24 and max(row["max_discarded_side_angstrom"] for row in rows) < 2e-4
    assert any(row["retained_faces"] > 0 for row in rows)
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(folder / "sample.blend"))
    (folder / "blender-geometry.json").write_text(
        json.dumps(
            {
                "time_ms": packet["time_ms"],
                "structure_index": packet["structure_index"],
                "geometry": rows,
                "camera_world": [list(row) for row in scene.camera.matrix_world],
                "camera_fov_y": 2 * math.atan(scene.camera.data.sensor_height / (2 * scene.camera.data.lens)),
                "plane": {
                    "point_angstrom": list(origin + scale * (basis.transposed() @ applied_point)),
                    "normal": list(basis.transposed() @ applied_normal.normalized()),
                    "retained_side": marker["retained_side"],
                },
                "blender": bpy.app.version_string,
            },
            indent=2,
        )
        + "\n"
    )


if __name__ == "__main__":
    build(Path(sys.argv[sys.argv.index("--") + 1]).resolve(strict=True))
