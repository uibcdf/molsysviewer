"""Qualify editable, ordered pentalanine conformers as independent Cycles stills."""

import argparse
import asyncio
import json
import math
import subprocess
import sys
from hashlib import file_digest, sha256
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory

FRAMES = (8, 3, 0)
QUARTET = (14, 16, 18, 24)  # Previous C, Ala N, Ala CA, Ala C (ordered phi).
COLORS = {"C": (0.22, 0.27, 0.35), "H": (0.76, 0.78, 0.83), "N": (0.055, 0.16, 0.8), "O": (0.85, 0.05, 0.03)}
HIGHLIGHT = (0.07, 0.58, 0.38)
BOND_COLOR = (0.31, 0.37, 0.47)
PACKET = "MolSysViewer pentalanine source"
PLOT = "pentalanine-phi"


def dump(file, data):
    file.write_text(json.dumps(data, sort_keys=True, indent=2, allow_nan=False) + "\n")


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def _observation(angles, frames=FRAMES):
    return {
        "schema": "molsysviewer.benchmark.pentalanine-phi@1",
        "source_structures": list(frames),
        "source_atom_indices": list(QUARTET),
        "unit": "degree",
        "values": angles,
    }


def signed_phi(points):
    import numpy as np

    a, b, c = np.moveaxis(np.diff(points, axis=-2), -2, 0)
    first = np.cross(a, b)
    second = np.cross(b, c)
    return np.rad2deg(
        np.arctan2(
            np.sum(np.cross(first, second) * b, axis=-1) / np.linalg.norm(b, axis=-1),
            np.sum(first * second, axis=-1),
        )
    )


def source(session, *, verify_plot=True):
    import molsysmt as msm
    import numpy as np

    from molsysviewer import load_session
    from molsysviewer import pyunitwizard as puw

    with load_session(session) as view:
        mol = view.molsys
        xyz = puw.get_value(msm.get(mol, element="atom", coordinates=True), to_unit="angstrom")
        names, elements, residues, numbers = msm.get(
            mol, element="atom", atom_name=True, atom_type=True, group_name=True, group_id=True
        )
        atoms = list(zip(names, elements, residues, numbers, strict=True))
        if tuple(atoms[index][0] for index in QUARTET) != ("C", "N", "CA", "C"):
            raise ValueError("The saved molecular identities do not describe the intended phi")
        bonds = sorted(sorted(map(int, item)) for item in msm.get(mol, element="bond", bonded_atom_pairs=True))
        if not all(sorted(pair) in bonds for pair in zip(QUARTET, QUARTET[1:])):
            raise ValueError("The ordered phi does not follow the saved covalent topology")
        angles = msm.structure.get_dihedral_angles(mol, dihedral_quartets=[list(QUARTET)])
        angle = signed_phi(xyz[:, QUARTET, :])
        native = puw.get_value(angles, to_unit="degrees")[:, 0]
        if not np.allclose(angle, native, atol=1e-9, rtol=0):
            raise ValueError(f"Independent signed angles differ: {angle} versus {native}")
        frames = FRAMES
        if verify_plot:
            (plot,) = view.trajectory_plot.records()
            (series,) = plot["series"]
            (measurement,) = view.export_state()["measurements"]
            frames = tuple(series["observation"]["source_structures"])
            options = measurement["options"]
            if (
                len(frames) != len(xyz)
                or any(type(frame) is not int or frame < 0 for frame in frames)
                or len(set(frames)) != len(frames)
                or series["observation"] != _observation(angle.tolist(), frames)
                or measurement["tag"] != PLOT
                or measurement["op"] != "add_dihedral_measurement"
                or options["endpoint_atom_indices"] != [[atom] for atom in QUARTET]
                or not np.allclose(options["value_series"], angle, atol=1e-9, rtol=0)
            ):
                raise ValueError("The reopened MSV lost its scientific observation or measurement")
        return {
            "schema": "molsysviewer.benchmark.pentalanine-blender@1",
            "session_sha256": digest(session),
            "source_structures": frames,
            "atoms": atoms,
            "bonds": bonds,
            "coordinates_angstrom": xyz.tolist(),
            "quartet": QUARTET,
            "phi_degrees": angle.tolist(),
            "origin": xyz.mean(axis=(0, 1)).tolist(),
        }


def scene_recipe(session, frames=None):
    """Reuse full scientific provenance and framing for a declared subsequence."""
    complete = source(session)
    positions = {frame: index for index, frame in enumerate(complete["source_structures"])}
    if frames is None:
        return complete
    frames = tuple(frames)
    if (
        not frames
        or any(type(frame) is not int or frame not in positions for frame in frames)
        or len(set(frames)) != len(frames)
    ):
        raise ValueError("Choose distinct source conformers recorded in the prepared MSV.")
    return complete | {
        "source_structures": frames,
        "coordinates_angstrom": [complete["coordinates_angstrom"][positions[frame]] for frame in frames],
        "phi_degrees": [complete["phi_degrees"][positions[frame]] for frame in frames],
    }


def build_project(source, output):
    import bpy
    from mathutils import Vector

    packet = json.loads(source.read_bytes())
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.filepath = "//"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.data.texts.new(PACKET).write(source.read_text())
    # Each conformer is an independent scene. Identical dimensions and camera permit direct comparison.
    origin = Vector(packet["origin"])
    paints = {}
    for tag, color in (COLORS | {"phi": HIGHLIGHT, "bond": BOND_COLOR}).items():
        material = bpy.data.materials.new(tag)
        material.use_nodes = True
        shader = material.node_tree.nodes.get("Principled BSDF")
        shader.inputs["Base Color"].default_value = (*color, 1)
        shader.inputs["Roughness"].default_value = 0.42
        paints[tag] = material

    def put(name, group, indices):
        obj = bpy.context.object
        obj.name = name
        obj["indices"] = list(indices)
        obj.data.materials.append(paints[group])
        for polygon in obj.data.polygons:
            polygon.use_smooth = True
        for collection in list(obj.users_collection):
            collection.objects.unlink(obj)
        scene.collection.objects.link(obj)
        return obj

    for index, (original, coords) in enumerate(
        zip(packet["source_structures"], packet["coordinates_angstrom"], strict=True)
    ):
        if index:
            scene = bpy.data.scenes.new(f"Conformer {original}")
        scene.name = f"Conformer {original}"
        scene["source_structure"] = original
        scene["phi_degrees"] = packet["phi_degrees"][index]
        xyz = [Vector(point) - origin for point in coords]
        # Operators use the window scene. The verified collection is the target scene.
        bpy.context.window.scene = scene
        for atom, (point, identity) in enumerate(zip(xyz, packet["atoms"], strict=True)):
            _, element, _, _ = identity
            radius = 0.16 if element == "H" else 0.30
            bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=radius, location=point)
            put(
                f"{atom:02d} · {' '.join(map(str, identity))}", "phi" if atom in packet["quartet"] else element, (atom,)
            )
        for first, second in packet["bonds"]:
            axis = xyz[second] - xyz[first]
            bpy.ops.mesh.primitive_cylinder_add(
                vertices=16, radius=0.095, depth=axis.length, location=(xyz[first] + xyz[second]) / 2
            )
            obj = put(f"Bond {first:02d}–{second:02d}", "bond", (first, second))
            obj.rotation_euler = axis.to_track_quat("Z", "Y").to_euler()
        lens = bpy.data.cameras.new("Orthographic")
        lens.type = "ORTHO"
        lens.ortho_scale = 19.0
        camera = bpy.data.objects.new("Fixed comparison camera", lens)
        scene.collection.objects.link(camera)
        camera.location = (7, -13, 18)
        camera.rotation_euler = (-camera.location).to_track_quat("-Z", "Y").to_euler()
        scene.camera = camera
        # Keep one conformer per file and reclaim prior geometry as this process goes.
        for previous in list(bpy.data.scenes):
            if previous != scene:
                bpy.data.scenes.remove(previous)
        bpy.ops.outliner.orphans_purge(do_recursive=True)
        # render_still chooses the active scene without a selector.
        bpy.ops.wm.save_as_mainfile(filepath=str(output / f"source-{original}.blend"))


def inspect_project(output):
    import bpy
    from mathutils import Vector

    scene = bpy.context.scene
    packet = json.loads(bpy.data.texts[PACKET].as_string())
    original = scene["source_structure"]
    index = packet["source_structures"].index(original)
    origin = Vector(packet["origin"])
    atoms, bonds = {}, {}
    for obj in scene.objects:
        if obj.type != "MESH":
            continue
        first, *second = obj["indices"]
        material = obj.data.materials[0]
        shader = material.node_tree.nodes.get("Principled BSDF")
        extras = {
            "material": material.name,
            "color": list(shader.inputs["Base Color"].default_value[:3]),
            "facets": len(obj.data.polygons),
        }
        if not second:
            coords = [v.co.length for v in obj.data.vertices]
            atoms[first] = dict(extras, xyz=list(obj.location + origin), radii=[min(coords), max(coords)])
        else:
            z = max(abs(vertex.co.z) for vertex in obj.data.vertices)
            endpoints = [list(obj.matrix_world @ Vector((0, 0, sign * z)) + origin) for sign in (-1, 1)]
            bonds[(first, second[0])] = dict(extras, endpoints=endpoints)
    if len(atoms) != len(packet["atoms"]) or set(bonds) != set(map(tuple, packet["bonds"])):
        raise ValueError("The active scene misses atoms or oriented covalent bonds")
    dump(
        output,
        {
            "source_structure": original,
            "phi_degrees": scene["phi_degrees"],
            "packet_phi": packet["phi_degrees"][index],
            "packet_sha256": sha256(bpy.data.texts[PACKET].as_string().encode()).hexdigest(),
            "atoms": [atoms[atom] for atom in range(len(atoms))],
            "bonds": [[list(pair), bonds[pair]] for pair in sorted(bonds)],
            "camera": scene.camera.data.ortho_scale,
        },
    )


def verify_conformer(native, source, index, packet_sha256):
    """Check the active Blender scene and recompute its own signed dihedral."""
    import numpy as np

    source_frame = source["source_structures"][index]
    xyz = source["coordinates_angstrom"][index]
    angle = source["phi_degrees"][index]
    if native["source_structure"] != source_frame or native["packet_sha256"] != packet_sha256:
        raise ValueError("The reopened blend is registered against another frame or MSV")
    if not math.isclose(angle, native["phi_degrees"], abs_tol=1e-10) or angle != native["packet_phi"]:
        raise ValueError("The retained signed angle differs")
    for atom, (row, identity, coordinates) in enumerate(zip(native["atoms"], source["atoms"], xyz, strict=True)):
        name = "phi" if atom in QUARTET else identity[1]
        radius = 0.16 if identity[1] == "H" else 0.30
        if (
            not np.allclose(row["xyz"], coordinates, rtol=0, atol=2e-6)
            or row["material"] != name
            or not np.allclose(row["color"], HIGHLIGHT if name == "phi" else COLORS[name], atol=1e-7, rtol=0)
            or not np.allclose(row["radii"], radius, atol=2e-7, rtol=0)
            or row["facets"] != 384
        ):
            raise ValueError(f"Changed atom geometry/material in source frame {source_frame}, atom {atom}")
    for pair, (native_pair, outcome) in zip(source["bonds"], native["bonds"], strict=True):
        if (
            pair != native_pair
            or not np.allclose(outcome["endpoints"], [xyz[atom] for atom in pair], rtol=0, atol=3e-6)
            or not np.allclose(outcome["color"], BOND_COLOR, rtol=0, atol=1e-7)
            or outcome["material"] != "bond"
            or outcome["facets"] != 18
        ):
            raise ValueError(f"Changed covalent geometry/material in source frame {source_frame}, pair {pair}")
    measured = float(signed_phi([native["atoms"][atom]["xyz"] for atom in QUARTET]))
    if not math.isclose(measured, angle, abs_tol=5e-5, rel_tol=0):
        raise ValueError(f"Reopened Blender geometry changed the signed angle in source frame {source_frame}")
    return measured


def receive(folder):
    from PIL import Image

    packet_path = folder / "source.json"
    selected = json.loads(packet_path.read_bytes())
    expected = scene_recipe(folder / "pentalanine.msv", selected["source_structures"])
    if selected != json.loads(json.dumps(expected)):
        raise ValueError("Reopened MSV changed the signed observation, atom order or bond topology")
    observed = []
    for index, source_frame in enumerate(expected["source_structures"]):
        stem = f"source-{source_frame}"
        native = json.loads((folder / f"{stem}-inspect.json").read_bytes())
        verify_conformer(native, expected, index, digest(packet_path))
        render = json.loads((folder / f"{stem}-render.json").read_bytes())
        png = folder / f"{stem}.png"
        if (
            render["project_sha256"] != digest(folder / f"{stem}.blend")
            or render["png_sha256"] != digest(png)
            or render["engine"] != "CYCLES"
            or render["device"] != "CPU"
        ):
            raise ValueError("Detached render receipt")
        with Image.open(png) as image:
            if image.size != (640, 480) or image.mode != "RGBA" or image.getchannel("A").getbbox() is None:
                raise ValueError("Missing molecular film")
            observed.append(sha256(image.tobytes()).hexdigest())
    if len(set(observed)) != len(expected["source_structures"]):
        raise ValueError("Two different saved conformers rendered identical pixels")
    return {
        "frames": list(expected["source_structures"]),
        "phi_degrees": expected["phi_degrees"],
        "atoms": len(expected["atoms"]),
        "bonds": len(expected["bonds"]),
        "rgba_sha256": observed,
    }


async def run(blender, folder, *, input_session=None, frames=None):
    if folder.exists():
        raise FileExistsError(folder)
    with TemporaryDirectory(dir=folder.parent, prefix=".pentalanine-cycles-") as staging:
        prepared = Path(staging) / "scenes"
        await _produce(blender, prepared, input_session, frames)
        prepared.rename(folder)


async def _produce(blender, folder, input_session, frames):
    from molsysviewer._private.cycles_worker import render_cpu_still

    from molsysviewer import demo, load_session

    blender = blender.resolve(strict=True)
    if input_session is not None:
        input_session = input_session.resolve(strict=True)
        expected = scene_recipe(input_session, frames)
    else:
        expected = None
        if frames is not None and (
            not frames or any(frame not in FRAMES for frame in frames) or len(set(frames)) != len(frames)
        ):
            raise ValueError("Choose distinct source conformers from the packaged pentalanine control.")
    folder.mkdir()
    session = folder / "pentalanine.msv"
    if input_session is not None:
        copyfile(input_session, session)
        if digest(session) != expected["session_sha256"]:
            raise ValueError("The prepared MSV changed while copying it.")
    else:
        with demo["pentalanine"] as original, original.extract(structure_indices=list(FRAMES)) as narrowed:
            narrowed.save_session(session)
        observation = _observation(source(session, verify_plot=False)["phi_degrees"])
        with load_session(session) as view:
            view.trajectory_plot.show(
                {"Backbone phi (degrees)": observation["values"]}, observations=[observation], tag=PLOT
            )
            view.measurements.add_dihedral(*([index] for index in QUARTET), tag=PLOT)
            view.save_session(session)
    packet = folder / "source.json"
    recipe = scene_recipe(session, frames)
    dump(packet, recipe)
    script = Path(__file__).resolve()
    command = [
        blender,
        "-b",
        "--factory-startup",
        "--disable-autoexec",
        "--offline-mode",
        "-t",
        "2",
        "--python-exit-code",
        "5",
    ]
    subprocess.run([*command, "--python", script, "--", "build", packet, folder], check=True)
    for frame in recipe["source_structures"]:
        stem = f"source-{frame}"
        blend = folder / f"{stem}.blend"
        subprocess.run(
            [*command, blend, "--python", script, "--", "inspect", folder / f"{stem}-inspect.json"], check=True
        )
        receipt = await render_cpu_still(
            blender, blend, folder / f"{stem}.png", width=640, height=480, samples=16, threads=2
        )
        dump(folder / f"{stem}-render.json", receipt)
    # Repeat in a fresh Blender process after all scenes have been independently reopened.
    path = folder / "recovered.png"
    first = f"source-{recipe['source_structures'][0]}"
    repeated = await render_cpu_still(
        blender, folder / f"{first}.blend", path, width=640, height=480, samples=16, threads=2
    )
    if repeated["png_sha256"] != digest(folder / f"{first}.png"):
        raise ValueError("The fresh Cycles process did not reproduce the molecular pixels")
    dump(folder / "recovered-render.json", repeated)
    dump(folder / "verdict.json", receive(folder))


if __name__ == "__main__":
    if "--" in sys.argv:
        action, path, *rest = sys.argv[sys.argv.index("--") + 1 :]
        if action == "build":
            build_project(Path(path), Path(rest[0]))
        elif action == "inspect":
            inspect_project(Path(path))
        else:
            raise ValueError(action)
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("folder", type=Path)
        parser.add_argument("--blender", type=Path)
        parser.add_argument("--session", type=Path, help="Reuse a prepared MSV instead of the packaged demo.")
        parser.add_argument("--frames", type=int, nargs="+", help="Render these source conformers in the stated order.")
        args = parser.parse_args()
        if args.blender is None:
            if args.session is not None or args.frames is not None:
                parser.error("--session and --frames are producer options and require --blender")
            print(receive(args.folder))
        else:
            asyncio.run(run(args.blender, args.folder, input_session=args.session, frames=args.frames))
