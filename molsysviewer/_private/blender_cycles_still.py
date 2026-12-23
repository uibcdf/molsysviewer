"""Render one trusted, self-contained project inside the selected Blender."""

import json
import math
import os
import re
import sys
from hashlib import sha256
from pathlib import Path

# Directions from the subject toward each light in camera coordinates.
LIGHTS = (
    ("Key", (-0.7, 0.9, 1.0), 2.0, 0.22),
    ("Fill", (0.85, 0.35, 0.9), 0.75, 0.34),
    ("Rim", (0.2, 0.65, -1.0), 1.3, 0.28),
)
AMBIENT_STRENGTH = 0.35
AMBIENT_COLOR = (0.18, 0.18, 0.18)
MOVIE_LIGHTING_PROFILE = "molstar-relative-rig@1"
_REFERENCE_INTENSITY = 0.6
FROZEN_STRUCTURAL_STILL = "molsysviewer.frozen-structural-still@1"
SOURCE_BASIS = [[1, 0, 0], [0, 0, -1], [0, 1, 0]]
SOURCE_TEXTS = {
    "MolSysViewer 181L source": "molsysviewer.181l-blender@1",
    "MolSysViewer 1TCD source": "molsysviewer.tctim-blender@1",
    "MolSysViewer Movie sample": "molsysviewer.hed-blender-movie@1",
    "MolSysViewer source": FROZEN_STRUCTURAL_STILL,
}


def movie_lighting(sample):
    """Scale the calibrated Cycles rig from explicit Movie intensities."""
    if (
        not isinstance(sample, dict)
        or set(sample) != {"ambient", "diffuse"}
        or any(type(value) not in (int, float) or not 0 <= value <= 1 for value in sample.values())
    ):
        raise ValueError("Prepared Movie lighting requires ambient and diffuse intensities in [0, 1].")
    ambient = AMBIENT_STRENGTH * (sample["ambient"] / _REFERENCE_INTENSITY)
    direct = tuple(energy * (sample["diffuse"] / _REFERENCE_INTENSITY) for _, _, energy, _ in LIGHTS)
    return ambient, direct


def light_scene(scene, camera, ambient=AMBIENT_STRENGTH, energies=None):
    import bpy
    from mathutils import Vector

    if energies is None:
        energies = tuple(row[2] for row in LIGHTS)
    bpy.context.view_layer.update()
    camera_rotation = camera.matrix_world.to_quaternion()
    for obj in scene.objects:
        if obj.type == "LIGHT":
            obj.hide_render = True
    rig = bpy.data.collections.new("MolSysViewer CPU still lights")
    scene.collection.children.link(rig)
    applied_lights = []
    for (name, direction, _, angle), energy in zip(LIGHTS, energies, strict=True):
        light = bpy.data.lights.new(name, "SUN")
        light.energy = energy
        light.angle = angle
        obj = bpy.data.objects.new(name, light)
        rig.objects.link(obj)
        obj.rotation_euler = (camera_rotation @ -Vector(direction)).to_track_quat("-Z", "Y").to_euler()
        applied_lights.append((name, direction, light.energy, light.angle))
    scene.world = bpy.data.worlds.new("MolSysViewer neutral environment")
    scene.world.use_nodes = True
    background = scene.world.node_tree.nodes.get("Background")
    background.inputs["Color"].default_value = (*AMBIENT_COLOR, 1.0)
    background.inputs["Strength"].default_value = ambient
    return applied_lights, background


def _enable_optix(scene, requested):
    if os.environ.get("CUDA_VISIBLE_DEVICES") != requested["uuid"]:
        raise RuntimeError("The selected NVIDIA device is not isolated in this Blender process")
    prefs = bpy.context.preferences.addons["cycles"].preferences
    try:
        prefs.compute_device_type = "OPTIX"
    except (TypeError, ValueError) as error:
        raise RuntimeError("OptiX is unavailable in this Blender build and driver") from error
    devices = prefs.get_devices_for_type("OPTIX")
    matches = [device for device in devices if device.type == "OPTIX"]
    if len(matches) != 1:
        raise RuntimeError("Expected exactly one visible OptiX device")
    selected = matches[0]
    pci = re.search(r"_([0-9a-f]{4}:[0-9a-f]{2}:[0-9a-f]{2})_OptiX$", selected.id, flags=re.IGNORECASE)
    if pci is None or pci[1].lower() != requested["pci_address"].rsplit(".", 1)[0]:
        raise RuntimeError(f"OptiX enumerated an unexpected PCI slot: {selected.id}")
    for device in prefs.devices:
        device.use = device.id == selected.id
    scene.cycles.device = "GPU"
    return {
        "backend": prefs.compute_device_type,
        "cycles_id": selected.id,
        "pci_slot": pci[1].lower(),
        "physical": requested,
    }


def apply_live_camera(camera, scene, packet, request):
    snapshot = request["live_camera"]
    if packet["format"] == FROZEN_STRUCTURAL_STILL:
        binding = packet["session_sha256"]
        structure = packet["structure_index"]
        scale = packet["angstrom_per_blender_unit"]
        origin = (0, 0, 0)
        axes = SOURCE_BASIS
        if (
            "frozen_structure_index" not in request
            or type(structure) is not int
            or structure != request["frozen_structure_index"]
            or scene.get("MolSysViewer structure index") != structure
            or scale != 1
        ):
            raise ValueError("The Blender project does not match the requested frozen structure")
    else:
        source = packet["scene"]["source"]
        binding = source["session_sha256"]
        scale = packet["angstrom_per_unit"]
        origin = packet["origin_angstrom"]
        axes = packet["world_from_source"]
        if source["frame"] != 0 or "frozen_structure_index" in request:
            raise ValueError("The prepared Blender project does not match the requested structure")
    if (
        binding != request["source_session_sha256"]
        or scene.frame_current != 1
        or axes != SOURCE_BASIS
        or not math.isfinite(scale)
        or scale <= 0
        or snapshot["mode"] != "perspective"
        or not 0 < snapshot["fov"] < math.pi
    ):
        raise ValueError("The prepared Blender project does not match the frozen perspective scene")
    basis = Matrix(axes)
    position, target, up = (Vector(snapshot[key]) for key in ("position", "target", "up"))
    forward = (basis @ (target - position)).normalized()
    right = forward.cross(basis @ up).normalized()
    if not right.length:
        raise ValueError("The captured camera has no independent viewing and up directions")
    camera.location = basis @ ((position - Vector(origin)) / scale)
    camera.rotation_euler = Matrix((right, right.cross(forward), -forward)).transposed().to_euler()
    camera.data.type = "PERSP"
    camera.data.sensor_fit = "VERTICAL"
    lens = camera.data.sensor_height / (2 * math.tan(snapshot["fov"] / 2))
    camera.data.lens = lens
    if not math.isclose(camera.data.lens, lens, rel_tol=1e-6):
        raise ValueError("Blender could not represent the captured field of view")


def apply_live_sections(packet, sections):
    if packet["format"] == FROZEN_STRUCTURAL_STILL:
        raise ValueError("Regenerate the frozen Blender project to change its structural sections.")
    import bmesh
    import numpy as np

    basis = Matrix(packet["world_from_source"])
    scale = packet["angstrom_per_unit"]
    origin = Vector(packet["origin_angstrom"])
    cuts = []
    for section in sections:
        point = basis @ ((Vector(section["point_angstrom"]) - origin) / scale)
        normal = basis @ Vector(section["normal"])
        if not normal.length or not all(math.isfinite(x) for x in (*point, *normal)):
            raise ValueError("The live section must have a finite point and a nonzero normal.")
        if not section["hidden"]:
            cuts.append((point, normal.normalized() * (-1 if section["invert"] else 1)))

    if packet["format"] == SOURCE_TEXTS["MolSysViewer 181L source"]:
        sources = bpy.data.collections["Original geometry · uncropped"]
        kept = bpy.data.collections["Structure · original side"]
        wall = bpy.data.collections["Channel wall · both mouths"]
        by_node = {obj["index"]: obj.data for obj in sources.objects if obj.get("scope") == "structure"}
        objects = {obj["source_node"]: obj for obj in kept.objects}
        if not by_node or set(objects) != set(by_node) or not wall.objects:
            raise ValueError("The prepared 181L project lacks its original geometry or fixed wall.")
        bpy.data.collections["Structure · inverted side"].hide_render = True
        fixed = {"wall": sorted([obj["source_node"], len(obj.data.polygons)] for obj in wall.objects)}
    elif packet["format"] == SOURCE_TEXTS["MolSysViewer 1TCD source"]:
        objects = {obj["native_mesh_index"]: obj for obj in bpy.data.collections["Native Mol* cartoon"].objects}
        if set(objects) != {row["index"] for row in packet["meshes"]}:
            raise ValueError("The prepared 1TCD project lacks its native structural representations.")
        by_node = {node: obj.data for node, obj in objects.items()}
        sites = sorted([obj["atom"], obj["color"]] for obj in bpy.context.scene.objects if "atom" in obj)
        if sites != sorted([row["atom"], row["color"]] for row in packet["science"]["sites"]):
            raise ValueError("The prepared 1TCD project differs from the measured scalar sites.")
        fixed = {"scalar_sites": sites}
    else:
        raise ValueError("Live section edits require a prepared 181L or 1TCD still.")

    summary = []
    for node, obj in sorted(objects.items()):
        copy = by_node[node].copy()
        world = obj.matrix_world
        local = [
            (world.inverted() @ point, (world.to_3x3().transposed() @ normal).normalized()) for point, normal in cuts
        ]
        bm = bmesh.new()
        try:
            bm.from_mesh(copy)
            for point, normal in local:
                bmesh.ops.bisect_plane(
                    bm,
                    geom=[*bm.verts, *bm.edges, *bm.faces],
                    dist=1e-7,
                    plane_co=point,
                    plane_no=normal,
                    clear_outer=True,
                    clear_inner=False,
                )
            bm.to_mesh(copy)
        finally:
            bm.free()
        copy.update()
        if copy.polygons:
            normals = np.empty((3, len(copy.vertices)), dtype=np.float32)
            for axis, values in zip("XYZ", normals, strict=True):
                copy.attributes[f"MolSysViewer normal {axis}"].data.foreach_get("value", values)
            lengths = np.linalg.norm(normals, axis=0)
            np.divide(normals, lengths, out=normals, where=lengths > 0)
            copy.polygons.foreach_set("use_smooth", np.ones(len(copy.polygons), dtype=np.bool_))
            copy.normals_split_custom_set_from_vertices(normals.T.tolist())
        obj.driver_remove("hide_render")
        obj.hide_render = False
        obj.data = copy
        xyz = np.empty((len(copy.vertices), 3), dtype=np.float32)
        copy.vertices.foreach_get("co", xyz.ravel())
        matrix = np.asarray(world)
        xyz = xyz @ matrix[:3, :3].T + matrix[:3, 3]
        margins = [
            float(np.max((xyz - np.asarray(point)) @ np.asarray(normal) * scale)) if len(xyz) else 0
            for point, normal in cuts
        ]
        if any(margin > 2e-4 for margin in margins):
            raise ValueError("The rebuilt geometry crosses the discarded side of the plane.")
        summary.append([node, len(copy.polygons), margins])
    return {"structure": summary, **fixed}


def render(work):
    if bpy.app.version[:2] != (4, 5):
        raise RuntimeError(f"The Cycles experiment requires Blender 4.5 LTS; received {bpy.app.version_string}")
    if not bpy.app.build_options.cycles:
        raise RuntimeError("The selected Blender build has no Cycles renderer")
    if any(path not in {"", "//"} for path in bpy.utils.blend_paths(packed=False)):
        raise ValueError("The render experiment requires a self-contained Blender project")
    request = json.loads((work / "request.json").read_text())
    scene = bpy.context.scene
    camera = scene.camera
    if camera is None:
        raise ValueError("The Blender project has no active camera")
    embedded = [
        (bpy.data.texts[name], format_name) for name, format_name in SOURCE_TEXTS.items() if name in bpy.data.texts
    ]
    if len(embedded) > 1:
        raise ValueError("The prepared project has ambiguous source scenes")
    stored = packet = None
    if embedded:
        text, format_name = embedded[0]
        stored = text.as_string()
        packet = json.loads(stored)
        if packet["format"] != format_name:
            raise ValueError("The embedded source does not match the prepared project format")
    if "live_camera" in request:
        if packet is None:
            raise ValueError("The Blender project does not carry its source scene")
        apply_live_camera(camera, scene, packet, request)
    section_geometry = None
    if "live_sections" in request:
        section_geometry = apply_live_sections(packet, request["live_sections"])
    elif "live_section" in request:
        section_geometry = apply_live_sections(packet, [request["live_section"]])
        section_geometry["structure"] = [
            [node, faces, margins[0] if margins else 0] for node, faces, margins in section_geometry["structure"]
        ]
    sampled = (
        packet["movie_sample"]
        if packet is not None and packet["format"] == SOURCE_TEXTS["MolSysViewer Movie sample"]
        else {}
    )
    animated = "lighting" in sampled
    # Light a detached copy of the saved scene from the actual camera pose.
    lighting = movie_lighting(sampled["lighting"]) if animated else ()
    applied_lights, background = light_scene(scene, camera, *lighting)

    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    gpu = _enable_optix(scene, request["gpu"]) if request.get("gpu") is not None else None
    scene.cycles.samples = request["samples"]
    scene.cycles.seed = request["seed"]
    scene.cycles.use_animated_seed = False
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.use_denoising = request.get("denoise", False)
    if scene.cycles.use_denoising:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
        scene.cycles.denoising_use_gpu = False
    scene.cycles.time_limit = 0
    scene.cycles.max_bounces = 8
    scene.cycles.transparent_max_bounces = 8
    scene.render.threads_mode = "FIXED"
    scene.render.threads = request["threads"]
    scene.render.resolution_x, scene.render.resolution_y = request["size_px"]
    scene.render.resolution_percentage = 100
    scene.render.use_border = False
    scene.render.use_motion_blur = False
    scene.render.film_transparent = True
    scene.render.use_compositing = False
    scene.render.use_sequencer = False
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_depth = "8"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.filepath = str(work / "still.png")
    scene.display_settings.display_device = "sRGB"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0
    scene.view_settings.gamma = 1

    if bpy.ops.render.render(write_still=True) != {"FINISHED"}:
        raise RuntimeError("Cycles did not finish the requested still")
    source = None
    if packet is not None:
        if packet["format"] == FROZEN_STRUCTURAL_STILL:
            frame = packet["structure_index"]
            source = {"frame": frame, "source_frame": frame, "session_sha256": packet["session_sha256"]}
        else:
            frozen = packet["scene"]["source"]
            source = {key: frozen[key] for key in ("pdb_id", "frame", "source_frame")}
        source["embedded_input_sha256"] = sha256(stored.encode("ascii")).hexdigest()
    receipt = {
        "schema": "molsysviewer.cycles-gpu-still@1" if gpu else "molsysviewer.cycles-cpu-still@1",
        "blender_version": bpy.app.version_string,
        "blender_build": bpy.app.build_hash.decode("ascii"),
        "engine": scene.render.engine,
        "device": scene.cycles.device,
        "camera": camera.name,
        "camera_world": [list(row) for row in camera.matrix_world],
        "blender_frame": scene.frame_current,
        "source": source,
        "size_px": [scene.render.resolution_x, scene.render.resolution_y],
        "threads": scene.render.threads,
        "samples": scene.cycles.samples,
        "seed": scene.cycles.seed,
        "denoise": scene.cycles.use_denoising,
        "adaptive_sampling": scene.cycles.use_adaptive_sampling,
        "bounces": scene.cycles.max_bounces,
        "transparent_bounces": scene.cycles.transparent_max_bounces,
        "film_transparent": scene.render.film_transparent,
        "color": {
            "transform": scene.view_settings.view_transform,
            "look": scene.view_settings.look,
            "display": scene.display_settings.display_device,
            "exposure": scene.view_settings.exposure,
            "gamma": scene.view_settings.gamma,
        },
        "lighting": {
            "sun_rig_camera_space": LIGHTS,
            "ambient_linear": AMBIENT_COLOR,
            "ambient_strength": AMBIENT_STRENGTH,
        },
    }
    if animated:
        receipt["lighting"] = {
            "mapping": MOVIE_LIGHTING_PROFILE,
            "sample": sampled["lighting"],
            "sun_rig_camera_space": applied_lights,
            "ambient_linear": list(background.inputs["Color"].default_value)[:3],
            "ambient_strength": background.inputs["Strength"].default_value,
        }
    if "ligand_alpha" in sampled:
        ligand = bpy.data.collections.get("ligand")
        receipt["ligand_geometry"] = sorted(
            (
                [
                    obj["native_node_index"],
                    len(obj.data.polygons),
                    obj.data.materials[0].node_tree.nodes.get("Principled BSDF").inputs["Alpha"].default_value,
                ]
                for obj in (() if ligand is None else ligand.objects)
            ),
            key=lambda row: row[0],
        )
    if gpu is not None:
        receipt["gpu"] = gpu
    if scene.cycles.use_denoising:
        receipt["denoiser"] = scene.cycles.denoiser
    if "live_camera" in request:
        receipt.update(live_camera=request["live_camera"], source_session_sha256=request["source_session_sha256"])
    if "frozen_structure_index" in request:
        receipt["frozen_structure_index"] = request["frozen_structure_index"]
    if section_geometry is not None:
        receipt["section_geometry"] = section_geometry
        key = "live_sections" if "live_sections" in request else "live_section"
        receipt[key] = request[key]
    (work / "render.json").write_text(json.dumps(receipt, allow_nan=False, sort_keys=True))


def serve(work):
    """Reopen the pinned project for each private CPU preview job."""
    for line in sys.stdin:
        job = line.strip()
        if not job.isascii() or not job.isdecimal():
            raise ValueError("Invalid private Blender preview job.")
        folder = work / job
        bpy.ops.wm.open_mainfile(filepath=str(work / "input.blend"), load_ui=False, use_scripts=False)
        render(folder)
        print(f"MSV_CYCLES done {job}", flush=True)


if __name__ == "__main__":
    import bpy
    from mathutils import Matrix, Vector

    args = sys.argv[sys.argv.index("--") + 1 :]
    if len(args) == 2 and args[1] == "--serve":
        serve(Path(args[0]))
    else:
        render(Path(args[0]))
