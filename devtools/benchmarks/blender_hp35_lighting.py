"""Run a comparison rig in the existing Cycles worker's Blender process."""

import importlib.util
import json
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector


def render(work, worker_path):
    spec = importlib.util.spec_from_file_location("cycles_still_worker", worker_path)
    worker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(worker)
    worker.bpy, worker.Matrix, worker.Vector = bpy, Matrix, Vector

    rig = json.loads((work / "rig.json").read_text())
    worker.LIGHTS = rig["sun_rig_camera_space"]
    worker.AMBIENT_STRENGTH = rig["ambient_strength"]
    worker.render(work)

    scene = bpy.context.scene
    bpy.context.view_layer.update()
    inverse_camera = scene.camera.matrix_world.to_quaternion().inverted()
    lights = bpy.data.collections["MolSysViewer CPU still lights"].objects
    world = scene.world.node_tree.nodes["Background"]
    applied = []
    for name, *_ in worker.LIGHTS:
        obj = lights[name]
        toward = inverse_camera @ (obj.matrix_world.to_quaternion() @ Vector((0, 0, 1)))
        applied.append([name, list(toward), obj.data.energy, obj.data.angle])
    output = work / "render.json"
    receipt = json.loads(output.read_text())
    receipt["applied_rig"] = {
        "ambient_linear": list(world.inputs["Color"].default_value)[:3],
        "ambient_strength": world.inputs["Strength"].default_value,
        "sun_rig_camera_space": applied,
    }
    output.write_text(json.dumps(receipt, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    render(*map(Path, sys.argv[sys.argv.index("--") + 1 :]))
