"""Freeze native geometry and construct a self-contained structural Blender project."""

import asyncio
import base64
import binascii
import json
import math
import os
import struct
import time
from pathlib import Path
from zipfile import ZipFile

from .._private.cycles_worker import _run, _sha256
from .frontend_requests import FrontendRequestError
from .visual_capture import (
    _capture_owned_call,
    finish_live_capture,
    live_capture_version,
    prepare_live_capture,
    send_live_capture,
)

_IMPORTER = Path(__file__).parents[1] / "_private" / "blender_frozen_scene.py"
_MAX_GLB = 12 * 1024 * 1024
_UNSUPPORTED = (
    "annotations",
    "measurements",
    "legend",
    "trajectory_plots",
    "shapes",
    "interactions",
    "box_display",
    "figure",
    "focus",
)


def structural_request(view, state, *, movie=False):
    if view.molsys is None or state.get("view", {}).get("trajectory_comparison"):
        raise ValueError("Choose a molecular scene with one canvas.")
    unsupported = [key for key in _UNSUPPORTED if state.get(key) and (key != "annotations" or not movie)]
    if unsupported:
        raise ValueError(f"This structural Blender export cannot transfer {', '.join(unsupported)}.")
    if any(region.get("mode") == "dynamic" for region in state["regions"]):
        raise ValueError("Choose a scene with static regions.")
    sections = []
    for row in _tracked_sections(state):
        if not row.pop("hidden"):
            sections.append(row)
    request = {"version": 1, "atoms": view.molsys.topology.n_atoms, "sections": sections}
    if movie and state.get("annotations"):
        from ._cycles_annotations import annotation_requirements

        request["annotations"] = annotation_requirements(view, state)
    return request


def _tracked_sections(state):
    sections = []
    for row in state["sections"]:
        point = [10 * value for value in row["point"]]
        normal = row["normal"]
        if not all(math.isfinite(value) for value in (*point, *normal)) or math.hypot(*normal) < 1e-10:
            raise ValueError("Select finite structural section coordinates and a nonzero normal.")
        sections.append(
            {
                "tag": row["tag"],
                "point_angstrom": point,
                "normal": normal,
                "invert": row.get("invert", False),
                "hidden": row.get("hidden", False),
            }
        )
    return sections


def require_geometry(view):
    live_capture_version(view, required=2)
    if 1 not in view._frontend_capabilities.get("structural_geometry_capture", []):
        raise FrontendRequestError(
            "Open a live notebook canvas with structural export support.", reason="capture_not_supported"
        )


def _validate_assets(value):
    if isinstance(value, dict):
        if {"uri", "extensions", "extensionsRequired", "extensionsUsed"} & value.keys():
            raise ValueError("The captured mesh must contain only embedded structural assets.")
        for field in value.values():
            _validate_assets(field)
    elif isinstance(value, list):
        for field in value:
            _validate_assets(field)


def _decode_glb(encoded):
    if not isinstance(encoded, str) or len(encoded) > _MAX_GLB // 3 * 4:
        raise ValueError("The captured Blender mesh must fit within 12 MiB.")
    try:
        blob = base64.b64decode(encoded, validate=True)
        if len(blob) < 28 or struct.unpack_from("<4sII", blob) != (b"glTF", 2, len(blob)):
            raise ValueError("Invalid GLB header.")
        length, kind = struct.unpack_from("<I4s", blob, 12)
        if kind != b"JSON" or length % 4 or 28 + length > len(blob):
            raise ValueError("Invalid GLB manifest.")
        binary_size, binary_kind = struct.unpack_from("<I4s", blob, 20 + length)
        if binary_kind != b"BIN\x00" or 28 + length + binary_size != len(blob):
            raise ValueError("Invalid GLB binary payload.")
        document = json.loads(blob[20 : 20 + length])
        if not isinstance(document, dict) or document.get("asset", {}).get("version") != "2.0":
            raise ValueError("Invalid GLB version.")
        _validate_assets(document)
    except (binascii.Error, UnicodeError, AttributeError, RecursionError, ValueError) as error:
        raise ValueError("The canvas did not return a self-contained structural GLB.") from error
    return blob


def structural_receipt(view, captured, reply, requirements, *, print_camera=None):
    result = reply.get("structural_geometry")
    camera = result.get("camera") if isinstance(result, dict) else None
    if not isinstance(camera, dict):
        raise ValueError("The Blender geometry reply lacks a drawn camera.")
    if print_camera is None:
        matched = camera == captured.state["view"]["camera"]
    else:
        # Mol* completes partial poses with viewport-dependent clipping fields.
        matched = all(camera.get(k) == print_camera[k] for k in ("mode", "fov", "position", "target", "up"))
    if not matched:
        raise ValueError("The Blender geometry reply does not match the drawn camera.")
    size = result.get("size_px")
    geometry = result.get("geometry")
    if (
        not isinstance(size, list)
        or len(size) != 2
        or any(type(value) is not int or not 1 <= value <= 4096 for value in size)
        or not isinstance(geometry, list)
        or not geometry
        or any(
            not isinstance(row, dict)
            or row.get("type") not in ("mesh", "spheres", "cylinders")
            or type(row.get("instances")) is not int
            or row["instances"] < 1
            for row in geometry
        )
    ):
        raise ValueError("The captured Blender geometry receipt is invalid.")
    projections = ("perspective",) if print_camera is None else ("perspective", "orthographic")
    if (
        camera.get("mode") not in projections
        or type(camera.get("fov")) not in (float, int)
        or not 0 < camera["fov"] < math.pi
    ):
        raise ValueError("Select a perspective camera for Blender.")
    packet = {
        "format": "molsysviewer.frozen-structural-still@1",
        "scene_key": captured.scene_key,
        "atom_count": requirements["atoms"],
        "structure_index": captured.state["view"]["structure_index"],
        "selection": captured.state["active_selection"],
        "sections": requirements["sections"],
        "angstrom_per_blender_unit": 1,
        "camera": camera,
        "size_px": size,
        "geometry": geometry,
    }
    if "annotations" in requirements:
        from ._cycles_annotations import checked_callouts

        packet["annotations"] = checked_callouts(view, captured, requirements["annotations"], result.get("annotations"))
    return packet, _decode_glb(result.get("glb"))


async def capture_structural_scene(view, *, timeout=30):
    deadline = time.monotonic() + timeout
    request = None

    def begin():
        nonlocal request
        require_geometry(view)
        captured, request = prepare_live_capture(view, timeout=deadline - time.monotonic())
        requirements = structural_request(view, captured.state)
        send_live_capture(view, request, protocol_version=2, structural_geometry=requirements)
        return captured, requirements

    try:
        captured, requirements = await _capture_owned_call(view, begin, deadline=deadline)
        reply = await view._frontend_requests.wait(request)

        def finish():
            finish_live_capture(view, captured, reply)
            return structural_receipt(view, captured, reply, requirements)

        packet, mesh = await _capture_owned_call(view, finish, deadline=deadline)
        packet["runtime_sha256"] = view.widget.runtime_bundle_digest
        return captured, packet, mesh
    finally:
        if request is not None:
            view._frontend_requests.cancel(request)


async def build_structural_project(blender, executable_sha256, packet, mesh, work):
    if _sha256(blender) != executable_sha256:
        raise ValueError("The selected Blender executable changed after configuration.")
    work.mkdir()
    source = work / "structure.glb"
    source.write_bytes(mesh)
    packet["geometry_sha256"] = _sha256(source)
    packet["importer_sha256"] = _sha256(_IMPORTER)
    packet["lighting_script_sha256"] = _sha256(_IMPORTER.with_name("blender_cycles_still.py"))
    recipe = work / "packet.json"
    recipe.write_text(json.dumps(packet, allow_nan=False), encoding="utf-8")
    project = work / "scene.blend"
    await _run(
        [
            str(blender),
            "--background",
            "--factory-startup",
            "--disable-autoexec",
            "--offline-mode",
            "--threads",
            "2",
            "--python-exit-code",
            "1",
            "--python",
            str(_IMPORTER),
            "--",
            str(recipe),
            str(project),
        ],
        work,
        90,
        None,
        None,
    )
    if not project.is_file():
        raise ValueError("Blender did not save the prepared project.")
    if _sha256(blender) != executable_sha256:
        raise ValueError("The selected Blender executable changed during project preparation.")
    return project


async def stage_bundle(stage, members):
    """Build a local bundle before the action's final no-overwrite publication."""

    def write():
        descriptor = os.open(stage, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, "wb") as stream, ZipFile(stream, "w") as archive:
            for filename, member in members:
                archive.write(filename, arcname=member)

    job = asyncio.create_task(asyncio.to_thread(write))
    try:
        await asyncio.shield(job)
    except asyncio.CancelledError:
        # The caller owns the staging directory until the writer releases it.
        while not job.done():
            try:
                await asyncio.shield(job)
            except asyncio.CancelledError:
                continue
            except Exception:
                break
        if not job.cancelled():
            job.exception()
        raise


def bundle_destination(path):
    path = path.expanduser().absolute()
    if path.suffix.lower() != ".zip":
        raise ValueError("Choose a .zip destination for the Blender project bundle.")
    if os.path.lexists(path):
        raise FileExistsError(path)
    if not path.parent.is_dir():
        raise FileNotFoundError(path.parent)
    return path
