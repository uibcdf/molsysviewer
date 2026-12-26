"""Prepare editable Cycles projects at acknowledged times from an authored Movie."""

import json
import os
import tempfile
import time
from pathlib import Path

from .._private.cycles_worker import _sha256, require_cycles
from ._cycles_geometry import (
    build_structural_project,
    bundle_destination,
    require_geometry,
    stage_bundle,
    structural_request,
)
from ._cycles_studio import cycles_executable
from ._movie_endpoint import movie_endpoint
from ._movie_export import _MovieCapture
from ._movie_sampling import _MovieSampling
from ._movie_seek import seek_movie
from .frontend_requests import FrontendRequestError
from .visual_capture import _capture_owned_call, write_captured_state


async def prepare_cycles_movie(movie, path, *, fps, blender_executable, timeout):
    path = bundle_destination(path)
    view = movie._view
    timeline = movie._require_timeline()
    sampling = _MovieSampling(timeline.duration_ms, fps)
    if sampling.count > 120:
        raise ValueError("Choose a lower frame rate or a Movie with at most 120 Blender samples.")
    recipe = timeline.to_dict()
    if any(track["target"]["domain"] == "scene" for track in recipe["tracks"]):
        raise ValueError("The structural Blender profile uses its own lighting rig. Remove scene appearance tracks.")
    if movie_endpoint(view) != "primary":
        raise ValueError("Prepare the Blender Movie on the primary notebook canvas.")
    require_host = getattr(view.widget, "_require_async_capture_host", None)
    if callable(require_host):
        require_host()
    executable = cycles_executable(blender_executable)
    digest = await require_cycles(executable)
    job = None

    def begin():
        nonlocal job
        if movie._timeline is not timeline:
            raise FrontendRequestError(reason="movie_export_superseded")
        require_geometry(view)
        candidate = _MovieCapture(movie, "structural_geometry_capture")
        structural_request(view, candidate.checked_scene(view), movie=True)
        job = candidate
        movie._export_job = job
        movie._studio_runtime_changed()

    try:
        await _capture_owned_call(view, begin, deadline=time.monotonic() + timeout)
        with tempfile.TemporaryDirectory(dir=path.parent, prefix=".msv-movie-cycles-") as scratch:
            work = Path(scratch)
            source = work / "source.msv"
            manifest = {
                "schema": "molsysviewer.cycles-movie-projects@1",
                "sampling": sampling.record(),
                "recipe": recipe,
                "blender_executable_sha256": digest,
                "runtime_sha256": view.widget.runtime_bundle_digest,
                "frames": [],
            }
            members = [(source, source.name)]
            for index in range(sampling.count):
                sample, captured, packet, mesh = await seek_movie(
                    movie,
                    sampling.time_ms(index),
                    timeout=timeout,
                    export_job=job,
                    capture_geometry=True,
                )
                if index == 0:
                    await _capture_owned_call(
                        view,
                        lambda captured=captured: write_captured_state(view, captured, source, kind="session"),
                        deadline=time.monotonic() + timeout,
                    )
                    manifest["session_sha256"] = _sha256(source)
                    manifest["size_px"] = packet["size_px"]
                elif packet["size_px"] != manifest["size_px"]:
                    raise ValueError("Keep the notebook canvas size fixed while preparing Blender samples.")
                packet.update(session_sha256=manifest["session_sha256"], runtime_sha256=manifest["runtime_sha256"])
                project = await build_structural_project(executable, digest, packet, mesh, work / f"{index:04d}")
                member = f"frames/{index:04d}.blend"
                manifest["frames"].append(
                    {
                        "index": index,
                        "time_ms": sample["time_ms"],
                        "path": member,
                        "project_sha256": _sha256(project),
                        "capture": packet,
                    }
                )
                members.append((project, member))
            record = work / "manifest.json"
            record.write_text(json.dumps(manifest, allow_nan=False), encoding="utf-8")
            bundle = work / "result.zip"
            await stage_bundle(bundle, [*members, (record, record.name)])

            def publish():
                job.validate(movie)
                os.link(bundle, path)
                return {"path": str(path), "manifest": manifest, "bytes": path.stat().st_size}

            return await _capture_owned_call(view, publish, deadline=time.monotonic() + timeout)
    finally:
        if job is not None and movie._export_job is job:
            movie._export_job = None
            movie._studio_runtime_changed()
