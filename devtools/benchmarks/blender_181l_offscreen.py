"""Freeze a neutral 181L control and render it with Cycles."""

import json
import math
import runpy
import struct
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

DIRECTION = (0.15, 0.45, -1.0)


def paint(name, colour, opacity):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    nodes = material.node_tree.nodes
    nodes.clear()
    surface = nodes.new("ShaderNodeBsdfDiffuse")
    surface.inputs["Color"].default_value = (*colour, 1)
    transparent = nodes.new("ShaderNodeBsdfTransparent")
    mix = nodes.new("ShaderNodeMixShader")
    mix.inputs[0].default_value = opacity
    output = nodes.new("ShaderNodeOutputMaterial")
    links = material.node_tree.links
    links.new(transparent.outputs[0], mix.inputs[1])
    links.new(surface.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], output.inputs["Surface"])
    return material


def prepare(output, size=(320, 240)):
    scene = bpy.context.scene
    graph = bpy.context.evaluated_depsgraph_get()
    camera = scene.camera
    position = tuple(camera.matrix_world.translation)
    rotation = camera.matrix_world.to_quaternion()
    direction, up = (tuple(rotation @ Vector(axis)) for axis in ((0, 0, -1), (0, 1, 0)))
    fov = math.degrees(2 * math.atan(camera.data.sensor_height / (2 * camera.data.lens)))
    if any(not 1 <= axis <= 4096 for axis in size):
        raise ValueError("Use an offscreen size up to 4096 pixels per axis.")
    collections = [bpy.data.collections[name] for name in ("Structure · original side", "Channel wall · both mouths")]
    meshes = []
    with (output / "scene.bin").open("wb") as file:
        file.write(struct.pack("<10f3I", *position, *direction, *up, fov, *size, len(collections)))
        for collection, colour, opacity in zip(
            collections, ((0.45, 0.50, 0.56), (0.53, 0.27, 0.12)), (1, 0.65), strict=True
        ):
            vertices, faces = [], []
            offset = 0
            material = paint(collection.name, colour, opacity)
            for obj in sorted(collection.objects, key=lambda row: row["source_node"]):
                evaluated = obj.evaluated_get(graph)
                if evaluated.hide_render:
                    raise ValueError("Unexpected inactive mesh in the reference cut.")
                mesh = evaluated.data
                mesh.calc_loop_triangles()
                if not mesh.loop_triangles:
                    continue
                positions = np.asarray([obj.matrix_world @ vertex.co for vertex in mesh.vertices], dtype="<f4")
                indices = np.asarray([triangle.vertices for triangle in mesh.loop_triangles], dtype="<u4")
                vertices.append(positions)
                faces.append(indices + offset)
                offset += len(positions)
                obj.data.materials.clear()
                obj.data.materials.append(material)
                for face in obj.data.polygons:
                    face.use_smooth = False
            triangles = np.concatenate(faces)
            xyz = np.concatenate(vertices)
            file.write(struct.pack("<2I4f", len(xyz), len(triangles), *colour, opacity))
            file.write(xyz.tobytes())
            file.write(triangles.tobytes())
            meshes.append(
                {
                    "collection": collection.name,
                    "vertices": len(xyz),
                    "triangles": len(triangles),
                    "diffuse": colour,
                    "opacity": opacity,
                }
            )
    bpy.data.collections["Structure · inverted side"].hide_render = True
    for obj in scene.objects:
        if obj.type == "LIGHT":
            obj.hide_render = True
    world = bpy.data.worlds.new("Offscreen comparison environment")
    scene.world = world
    world.use_nodes = True
    background = world.node_tree.nodes.get("Background")
    background.inputs["Color"].default_value = (1, 1, 1, 1)
    background.inputs["Strength"].default_value = 0.35
    sun = bpy.data.lights.new("Offscreen comparison sun", type="SUN")
    sun.energy = 0.9
    sun.angle = math.radians(0.25)
    light = bpy.data.objects.new(sun.name, sun)
    scene.collection.objects.link(light)
    light.rotation_euler = Vector(DIRECTION).to_track_quat("-Z", "Y").to_euler()
    scene.render.engine = "CYCLES"
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 8
    scene.cycles.transparent_max_bounces = 8
    scene.cycles.seed = 181
    bpy.ops.wm.save_as_mainfile(filepath=str(output / "common.blend"))
    (output / "geometry.json").write_text(
        json.dumps(
            {
                "camera": {"position": position, "direction": direction, "up": up, "fovy": fov},
                "size": size,
                "meshes": meshes,
            },
            indent=2,
        )
        + "\n"
    )


def render(output, samples, runner, physical_path):
    scene = bpy.context.scene
    scene.cycles.samples = int(samples)
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 2
    physical = json.loads(physical_path.read_bytes()) if physical_path is not None else None
    device = None
    if physical is not None:
        device = runpy.run_path(str(runner), init_globals={"bpy": bpy})["_enable_optix"](scene, physical)
    else:
        scene.cycles.device = "CPU"
    scene.render.filepath = str(output / "image.png")
    start = time.monotonic()
    bpy.ops.render.render(write_still=True)
    (output / "renderer.json").write_text(
        json.dumps(
            {
                "blender": bpy.app.version_string,
                "render_and_save_seconds": time.monotonic() - start,
                "device": scene.cycles.device,
                "physical": device,
                "samples": scene.cycles.samples,
            },
            indent=2,
        )
        + "\n"
    )


if __name__ == "__main__":
    mode, destination, *extra = sys.argv[sys.argv.index("--") + 1 :]
    if mode == "prepare":
        prepare(Path(destination), tuple(map(int, extra)) if extra else (320, 240))
    elif mode == "render":
        samples, runner, *physical = extra
        render(Path(destination), samples, Path(runner), Path(physical[0]) if physical else None)
