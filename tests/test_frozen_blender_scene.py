"""Receive a freshly edited MolSysViewer session in an independent Blender reader."""

import asyncio
import json
import os
import shutil
import subprocess
from hashlib import sha256
from pathlib import Path

import pytest
from devtools.benchmarks.rendering_frozen_blender import render
from molsysviewer._private.cycles_worker import render_still

from molsysviewer import demo


def test_frozen_blender_still_preserves_the_saved_camera_selection_and_cut(tmp_path):
    if not (selected := os.environ.get("MSV_BLENDER_EXE")):
        pytest.skip("Set MSV_BLENDER_EXE to run the real Blender receiving.")
    blender = Path(selected).resolve(strict=True)
    node = shutil.which("node")
    assert node is not None
    session = tmp_path / "cut.msv"
    camera = {
        "mode": "perspective",
        "position": [8, 11, 40],
        "target": [8, 11, 0],
        "up": [0, 1, 0],
        "fov": 0.7853981633974483,
        "radius": 15,
        "radiusMax": 15,
        "fog": 15,
        "clipFar": True,
        "minNear": 1,
        "minFar": 0,
    }
    with demo["pentalanine"] as view:
        view.whole.set_representation("ball_and_stick")
        view.set_structure(3)
        view.active_selection.set([9, 11, 13])
        view.scene.add_section([0.8, 1.1, 0], [1, 0, 0], invert=True, tag="half")
        view.camera.set_snapshot(camera)
        view.save_session(session)

    result = tmp_path / "result"
    asyncio.run(render(session, result, node=Path(node), blender=blender, samples=4))
    receipt = json.loads((result / "render.json").read_text(encoding="utf-8"))
    assert receipt["scene"]["atom_count"] == 62
    assert receipt["scene"]["structure_index"] == 3
    assert receipt["scene"]["selection"]["atom_indices"] == [9, 11, 13]
    assert receipt["scene"]["camera"]["position"] == camera["position"]
    assert receipt["render"]["size_px"] == [800, 600]
    assert (result / "still.png").is_file()

    received = tmp_path / "received.blend"
    (result / "scene.blend").rename(received)
    check = """
import json
import bpy

scene = bpy.context.scene
source = json.loads(bpy.data.texts["MolSysViewer source"].as_string())
assert source["selection"]["atom_indices"] == [9, 11, 13]
assert scene["MolSysViewer structure index"] == 3
assert tuple(scene.camera.location) == (8, -40, 11)
assert abs(scene.camera.data.angle_y - source["camera"]["fov"]) < 1e-6
mesh = [obj for obj in scene.objects if obj.type == "MESH" and obj.data.polygons]
assert len(mesh) == 2
kept = [(obj.matrix_world @ vertex.co).x for obj in mesh for vertex in obj.data.vertices]
assert 8 - 1e-5 <= min(kept) <= 8 + 1e-5
assert max(kept) > 10
"""
    subprocess.run(
        [
            str(blender),
            "--background",
            "--disable-autoexec",
            "--threads",
            "2",
            "--python-exit-code",
            "1",
            str(received),
            "--python-expr",
            check,
        ],
        check=True,
        capture_output=True,
        text=True,
        timeout=40,
    )

    refused = tmp_path / "wrong-frame.png"
    with pytest.raises(subprocess.CalledProcessError) as error:
        asyncio.run(
            render_still(
                blender,
                received,
                refused,
                live_camera=camera,
                source_session_sha256=sha256(session.read_bytes()).hexdigest(),
                frozen_structure_index=4,
            )
        )
    assert "does not match the requested frozen structure" in error.value.stderr
    assert not refused.exists()
