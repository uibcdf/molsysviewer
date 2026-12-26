"""Receive prepared projects and live Studio builds with real Blender children."""

import asyncio
import csv
import importlib
import importlib.metadata
import json
import os
import shutil
import subprocess
import sys
from hashlib import file_digest
from pathlib import Path
from zipfile import ZipFile

import psutil


def _sha(path):
    with Path(path).open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def _reopen_project(blender, project, capture):
    command = f"""
import bpy
import json
from mathutils import Vector

def basis(values):
    x, y, z = values
    return Vector((x, -z, y))

scene = bpy.context.scene
packet = json.loads(bpy.data.texts["MolSysViewer source"].as_string())
assert packet == {capture!r}
assert scene.render.engine == "CYCLES" and scene.cycles.device == "CPU"
assert (scene.render.resolution_x, scene.render.resolution_y) == tuple(packet["size_px"])
assert scene["MolSysViewer structure index"] == packet["structure_index"]
assert (scene.camera.location - basis(packet["camera"]["position"])).length < 1e-5
assert abs(scene.camera.data.angle_y - packet["camera"]["fov"]) < 1e-6
assert sum(obj.type == "LIGHT" for obj in scene.objects) == 3
assert all(path in {{"", "//"}} for path in bpy.utils.blend_paths(packed=False))
vertices = [
    obj.matrix_world @ vertex.co for obj in scene.objects
    if obj.type == "MESH" and obj.data.polygons for vertex in obj.data.vertices
]
for plane in packet["sections"]:
    normal = basis(plane["normal"]).normalized() * (-1 if plane["invert"] else 1)
    point = basis(plane["point_angstrom"])
    distances = [(vertex - point).dot(normal) for vertex in vertices]
    assert max(distances) < 1e-4 and min(distances) < -0.1
"""
    subprocess.run(
        [
            str(blender),
            "--background",
            "--disable-autoexec",
            "--offline-mode",
            "--threads",
            "2",
            "--python-exit-code",
            "1",
            str(project),
            "--python-expr",
            command,
        ],
        check=True,
        capture_output=True,
        text=True,
        timeout=20,
    )


def _zip_hash(bundle, name):
    with bundle.open(name) as stream:
        return file_digest(stream, "sha256").hexdigest()


def notebook_cells(output, expected):
    origins = {name: (str(Path(path).resolve()), _sha(path)) for name, path in expected.items()}
    return [
        f"""import json, runpy
from IPython.display import display

fixture = runpy.run_path({str(Path(__file__).resolve())!r})
view, cycles = fixture['open_prepared']({origins!r}, {str(output)!r})
display(view)
"""
    ]


def open_prepared(expected, output):
    import molsysviewer as msv

    data = Path(os.environ["MOLSYSVIEWER_RENDERING_DATA"]) / "qualification/pre-1.0"
    case = os.environ.get("MOLSYSVIEWER_JUPYTER_CYCLES_CASE", "181L")
    if case in {"181L", "structural-181l"}:
        source = data / "2026-12-15-181l-publication/publication-egl/181L-publication.msv"
        project = data / "2026-12-20-181l-editable-blender/181L.blend"
        session_sha = "a9d762649ccaf02713dbc59c835cd6fa7e99094cd7434a3e4a4a8a0fa1c82b76"
        project_sha = "a22320442a1e979372684a9259e3ccbce2baba974b591e197dcf77b92179aab4"
    elif case == "1TCD":
        source = data / "2026-12-18-tctim-scalar-egl/distances.msv"
        project = Path(os.environ["MOLSYSVIEWER_JUPYTER_CYCLES_PROJECT"])
        session_sha = "e9342af639459a67fd9abbcdfe65fae574a80fe00e6d789694de71d42d8bad84"
        project_sha = os.environ["MOLSYSVIEWER_JUPYTER_CYCLES_PROJECT_SHA256"]
    elif case in {"frozen", "live", "structural-video", "studio-structural"}:
        frozen = data / "2026-12-22-frozen-still-and-installed-hosts/blender/inverted"
        source, project = frozen / "source.msv", frozen / "scene.blend"
        session_sha = "b23d8bc0acb83aa0e4e301b8de000836b94d5a2dfa2042b4c113ea90b78db3fd"
        project_sha = "404fad413ffdb75aa69f0b91c6aa7c6b297851e3859d31efda45af9e67f447f0"
    else:
        raise ValueError(f"Unknown prepared Cycles scene: {case}")
    blender = Path(os.environ["MOLSYSVIEWER_181L_BLENDER"]).resolve(strict=True)
    hashes = {"session": _sha(source), "blender": _sha(blender)}
    assert hashes == {
        "session": session_sha,
        "blender": "ea081285213e5e608131885fb35d2c5dbf986e7b1ed51c463f466639045a1355",
    }
    if case in {"181L", "1TCD", "frozen"}:
        assert _sha(project) == project_sha
        hashes["project"] = project_sha
    uuid = os.environ.get("MOLSYSVIEWER_181L_OPTIX_UUID")
    missing = "GPU-00000000-0000-0000-0000-000000000000"
    smi = shutil.which("nvidia-smi")
    if smi:
        inventory = subprocess.check_output([smi, "--list-gpus"], text=True, timeout=5)
        assert missing not in inventory
    if uuid:
        assert smi and uuid in inventory, "The supplied physical OptiX device must be visible."

    view = msv.load_session(source)
    if case == "structural-181l":
        # Preserve the publication camera and cut, with an explicit opaque cartoon.
        # The overlapping OpenCASTp region masks the cartoon with local transparency.
        state = view.export_state()
        state.update(annotations=[], shapes=[], layers=[], regions=[])
        state.pop("legend", None)
        view.import_state(state)
        view.whole.set_representation("cartoon", color="#346599")
    width, height = ("641px", "481px") if case in {"structural-video", "studio-structural"} else ("100%", "720px")
    if case == "structural-181l":
        width, height = "480px", "360px"
    view.set_dimensions(width=width, height=height)
    view.set_controls_visible(True, autohide=False, position=["top", "left"])

    output = Path(output)
    still_bundle = output / "prepared-still.zip"
    cancelled_bundle = output / "cancelled-still.zip"

    def configure(device="cpu", *, destination=still_bundle, executable=blender):
        requested = {"cpu": None, "optix": uuid, "unavailable": missing}
        if device == "optix" and not uuid:
            raise ValueError("Select a physical OptiX device for this receiving run.")
        if case in {"live", "structural-181l"}:
            view.export.configure_live_cycles_still(
                destination,
                blender_executable=executable,
                samples=16,
                gpu_uuid=requested[device],
            )
        else:
            view.export.configure_cycles_still(
                project,
                session_path=source,
                blender_executable=blender,
                samples=48 if device == "optix" else 96,
                gpu_uuid=requested[device],
                frozen_geometry=case == "frozen",
            )
        return True

    if case not in {"structural-video", "studio-structural"}:
        configure()
    modules = {}
    for name, (origin, digest) in expected.items():
        path = Path(importlib.import_module(name).__file__).resolve()
        assert str(path) == origin and _sha(path) == digest, (name, path, origin)
        modules[name] = {"path": origin, "sha256": digest}
    kernel = psutil.Process()
    watch = None
    observing = False
    seen_blender, seen_compute = set(), set()

    def blender_children():
        result = []
        for process in kernel.children():
            try:
                if process.exe() == str(blender):
                    result.append(process.pid)
            except psutil.NoSuchProcess:
                continue
        return sorted(result)

    async def monitor(device):
        seen_blender.clear()
        seen_compute.clear()
        while observing:
            children = blender_children()
            seen_blender.update(children)
            if device == "optix" and children:
                command = await asyncio.create_subprocess_exec(
                    smi,
                    "--query-compute-apps=pid,gpu_uuid,used_gpu_memory",
                    "--format=csv,noheader,nounits",
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                )
                result, _ = await command.communicate()
                assert command.returncode == 0, "Could not observe the physical compute inventory."
                rows = csv.reader(result.decode().splitlines(), skipinitialspace=True)
                # Retain only this kernel's Blender process identities.
                for pid, gpu, memory in rows:
                    if pid.isdigit() and int(pid) in children and memory.isdigit():
                        seen_compute.add((int(pid), gpu, int(memory)))
            await asyncio.sleep(0.08)

    async def operation(intent):
        nonlocal observing, watch
        if intent == "identity":
            return {
                "viewer": view.widget.runtime_viewer_id,
                "kernel_pid": kernel.pid,
                "modules": modules,
                "python": sys.version,
                "executable": sys.executable,
                "inputs": hashes,
                "gpu": uuid,
                "runtime_sha256": _sha(Path(msv.__file__).with_name("viewer.js")),
                "jupyterlab": importlib.metadata.version("jupyterlab"),
                "case": case,
                "atom_count": int(view.molsys.get_n_atoms()),
                "camera": view.export_state()["view"]["camera"],
                "structure_index": view.player.index,
            }
        if intent == "state":
            return {
                "children": blender_children(),
                "receipt": view.export.last_cycles_still_observation,
                "pending_requests": len(view._frontend_requests._pending),
                "active_job": view.export._cycles_studio.job_id,
            }
        if intent == "inspect-live-still" and case in {"live", "structural-181l"}:
            with ZipFile(still_bundle) as bundle:
                assert set(bundle.namelist()) == {"scene.blend", "scene.msv", "still.png", "render.json"}
                assert bundle.testzip() is None
                receipt = json.loads(bundle.read("render.json"))
                bundle_hashes = {name: _zip_hash(bundle, name) for name in bundle.namelist()}
                capture, render = receipt["capture"], receipt["render"]
                assert bundle_hashes["scene.blend"] == render["project_sha256"]
                assert bundle_hashes["still.png"] == render["png_sha256"]
                assert bundle_hashes["scene.msv"] == capture["session_sha256"] == render["source"]["session_sha256"]
                _reopen_project(blender, bundle.extract("scene.blend", output), capture)
                reopened = msv.load_session(bundle.extract("scene.msv", output))
                try:
                    state = reopened.export_state()
                    assert state["view"]["camera"] == capture["camera"]
                    assert (
                        reopened.player.index == capture["structure_index"] == (0 if case == "structural-181l" else 3)
                    )
                    assert state["active_selection"] == capture["selection"]
                finally:
                    reopened.close()
            return receipt
        if intent == "configure-live-cancel" and case == "live":
            return configure(destination=cancelled_bundle)
        if intent == "check-live-cancel" and case == "live":
            return not cancelled_bundle.exists() and not list(output.glob(".msv-live-cycles-*"))
        if intent == "configure-invalid-live-still" and case == "structural-181l":
            return configure(destination=cancelled_bundle, executable="/usr/bin/true")
        if intent == "check-invalid-live-still" and case == "structural-181l":
            return not cancelled_bundle.exists() and not list(output.glob(".msv-live-cycles-*"))
        if intent == "prepare-live-movie" and case in {
            "live",
            "structural-video",
            "studio-structural",
            "structural-181l",
        }:
            if case == "studio-structural":
                view.annotations.add(
                    "ALA 2 HB1",
                    atom_indices=[11],
                    offset_mode="world",
                    offset="[0, 3, 0] angstrom",
                    leader_line=True,
                    leader_line_style="solid",
                    tag="tracked-atom",
                    label_style={"color": "#c800cc", "size_em": 0.75},
                )
            sequence = {
                "live": [3, 4],
                "structural-video": [3, 4, 5, 3, 4, 5],
                "studio-structural": [3, 4, 5, 3, 4, 5],
                "structural-181l": [0, 0, 0],
            }[case]
            baseline = await view.movie.capture_baseline_async(500 * len(sequence))
            camera = baseline["baseline"]["camera"]
            view.movie.add_track(
                {
                    "tag": "structure",
                    "target": {"domain": "structure"},
                    "property": "index",
                    "keys": [{"time_ms": 500 * i, "value": frame} for i, frame in enumerate(sequence)],
                }
            )
            position = camera["position"]
            pose = {**camera, "position": [position[0] + 4, *position[1:]]}
            view.movie.add_track(
                {
                    "tag": "camera",
                    "target": {"domain": "camera"},
                    "property": "pose",
                    "keys": [{"time_ms": 0, "value": camera}, {"time_ms": 500 * (len(sequence) - 1), "value": pose}],
                }
            )
            if case in {"structural-video", "studio-structural"}:
                section = baseline["baseline"]["scene"]["sections"][0]
                x, y, z = section["point"]
                view.movie.add_track(
                    {
                        "tag": "swept-cut",
                        "target": {"domain": "section", "tag": section["tag"]},
                        "property": "point",
                        "keys": [{"time_ms": 0, "value": [x, y, z]}, {"time_ms": 2500, "value": [x + 0.12, y, z]}],
                    }
                )
            if case == "studio-structural":
                view.movie.add_track(
                    {
                        "tag": "callout-visible",
                        "target": {"domain": "annotation", "tag": "tracked-atom"},
                        "property": "visible",
                        "keys": [
                            {"time_ms": 0, "value": True},
                            {"time_ms": 1500, "value": False},
                            {"time_ms": 2000, "value": True},
                        ],
                    }
                )
            destination = output / "prepared-movie.zip"
            if case == "structural-181l":
                original = view.export_state()
                try:
                    await view.movie.prepare_cycles_async(destination, fps=2, blender_executable="/usr/bin/true")
                except ValueError as error:
                    assert "Blender did not report its version and Cycles capability" in str(error)
                else:
                    raise AssertionError("Preparation accepted a program without a Cycles capability report.")
                assert view.export_state() == original and view.movie._export_job is None
                assert not destination.exists() and not list(output.glob(".msv-movie-cycles-*"))
                assert not view._frontend_requests._pending
            result = await view.movie.prepare_cycles_async(destination, fps="2/1", blender_executable=blender)
            manifest = result["manifest"]
            with ZipFile(result["path"]) as bundle:
                assert bundle.testzip() is None
                assert json.loads(bundle.read("manifest.json")) == manifest
                assert _zip_hash(bundle, "source.msv") == manifest["session_sha256"]
                for frame in manifest["frames"]:
                    assert _zip_hash(bundle, frame["path"]) == frame["project_sha256"]
                    _reopen_project(blender, bundle.extract(frame["path"], output), frame["capture"])
                reopened = msv.load_session(bundle.extract("source.msv", output))
                try:
                    assert reopened.movie.to_dict() == view.movie.to_dict()
                finally:
                    reopened.close()
            assert view.player.index == sequence[-1] and view.movie._export_job is None
            if case in {"studio-structural", "structural-181l"}:
                view.movie.configure_structural_cycles(
                    result["path"],
                    work_dir=output / "studio-films",
                    blender_executable=blender,
                    samples=4,
                )
            return manifest
        if intent == "structural-movie-complete" and case in {"studio-structural", "structural-181l"}:
            assert not blender_children() and view.movie._export_job is None
            owner = view.movie._studio_owner()
            assert owner.job is None and view.player.index == (0 if case == "structural-181l" else 5)
            return owner.last_output
        if intent == "edit-structural-movie" and case == "studio-structural":
            view.movie.set_duration(3500)
            return view.movie._studio_owner().state()["structural_cycles"]
        if intent in {"cpu", "optix", "unavailable"}:
            return configure(intent)
        if intent == "advance-frozen-structure" and case == "frozen":
            view.set_structure(4)
            return view.player.index
        if intent in {"watch-optix", "watch-unavailable"}:
            assert watch is None
            observing = True
            watch = asyncio.create_task(monitor(intent.removeprefix("watch-")))
            return True
        if intent == "finish-watch":
            assert watch is not None
            observing = False
            try:
                await watch
            finally:
                watch = None
            return {"blender_pids": sorted(seen_blender), "compute": sorted(seen_compute)}
        if intent == "close":
            view.close()
            return view.closed
        raise ValueError(intent)

    return view, operation
