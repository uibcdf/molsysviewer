"""Own the live Studio request for a still from a prepared Blender project."""

import asyncio
import json
import math
import os
import shutil
import tempfile
import time
from hashlib import sha256
from pathlib import Path

from depdigest import dep_digest

from .._private.cycles_still import studio_cycles_still
from .._private.cycles_worker import _UUID, OptixDeviceUnavailable, _sha256, render_still, require_cycles
from .._private.smonitor_emit import emit_suppressed_exception
from ..loaders._source_records import _source_binding
from ..session import load_session
from ._cycles_geometry import (
    _tracked_sections,
    build_structural_project,
    bundle_destination,
    capture_structural_scene,
    stage_bundle,
)
from .visual_capture import (
    _capture_owned_call,
    _scene_key,
    finish_live_capture,
    prepare_live_capture,
    send_live_capture,
    write_captured_state,
)

_CHANGED = "The view differs from the prepared Cycles scene. Reopen the matching session and pause playback."


def _linked_scene(state):
    return _scene_key({**state, "sections": []}, version=2)


@dep_digest("blender")
def _default_executable():
    return Path(shutil.which("blender")).resolve(strict=True)


def cycles_executable(blender_executable):
    executable = (
        _default_executable() if blender_executable is None else Path(blender_executable).expanduser().resolve()
    )
    if not executable.is_file() or shutil.which(executable) is None:
        raise ValueError("Select a runnable Blender 4.5 LTS executable.")
    return executable


def _binding(view, state):
    if view.molsys is None or view._current_molecular_projection is None:
        raise ValueError(_CHANGED)
    projection = view._materialize_molecular_projection(view._current_molecular_projection)
    encoded = json.dumps(projection, sort_keys=True, allow_nan=False).encode()
    return _source_binding(view.molsys, state["structure"]), sha256(encoded).hexdigest()


class CyclesStudio:
    def __init__(self, view, blender_executable, samples, gpu_uuid, *, frozen_geometry=False, output=None):
        if type(frozen_geometry) is not bool:
            raise ValueError("Select whether the project contains frozen structural geometry.")
        if type(samples) is not int or not 1 <= samples <= 4096:
            raise ValueError("Select between 1 and 4096 Cycles samples.")
        if gpu_uuid is not None and (not isinstance(gpu_uuid, str) or not _UUID.fullmatch(gpu_uuid)):
            raise ValueError("Select OptiX with a complete NVIDIA GPU UUID.")
        self.view = view
        self.executable = cycles_executable(blender_executable)
        self.executable_sha256 = _sha256(self.executable)
        self.frozen_geometry = frozen_geometry or output is not None
        self.output = output
        self.samples, self.gpu_uuid = samples, gpu_uuid
        self.phase, self.error = "idle", None
        self.job_id = self.task = self.handle = None

    def bind_project(self, filename, session_path):
        self.project = Path(filename).expanduser().resolve(strict=True)
        source = Path(session_path).expanduser().resolve(strict=True)
        if self.project.suffix.lower() != ".blend" or source.suffix.lower() != ".msv":
            raise ValueError("Select a trusted .blend project and its matching .msv session.")
        self.project_sha256 = _sha256(self.project)
        self.source_sha256 = _sha256(source)
        reference = load_session(source)
        try:
            state = reference.export_state()
            reading = state.get("view", {})
            if reference.molsys is None or reading.get("trajectory_comparison"):
                raise ValueError("This Cycles route requires a prepared molecular scene with one canvas.")
            if not self.frozen_geometry and reference.molsys.structures.n_structures != 1:
                raise ValueError("This Cycles route requires a prepared scene with one structure.")
            self.structure_index = reading["structure_index"]
            self.scene = _scene_key(state, version=2)
            self.binding = _binding(reference, state)
            self.linked_scene = _linked_scene(state)
        finally:
            reference.close()
        if _sha256(source) != self.source_sha256:
            raise ValueError("The source session changed during configuration.")

    def publish(self):
        if self.view._ready and not self.view.closed:
            self.view._transmit_widget_message(
                {
                    "op": "set_studio_cycles_state",
                    "target_endpoint_id": f"widget-host:{self.view._binary_session_id}",
                    "phase": self.phase,
                    "job_id": self.job_id,
                    "device": "OptiX" if self.gpu_uuid else "CPU",
                    "error_message": self.error,
                }
            )

    def start(self, request_id):
        if self.job_id is not None:
            raise ValueError("A Cycles render is already in progress.")
        if not isinstance(request_id, str) or not request_id or len(request_id) > 160:
            raise ValueError("A Cycles render requires a Studio request ID.")
        require_host = getattr(self.view.widget, "_require_async_capture_host", None)
        if callable(require_host):
            require_host()
        self.job_id, self.phase, self.error = request_id, "capturing", None

        def begin():
            self.handle = None
            if self.view.closed or self.job_id != request_id:
                return
            self.task = asyncio.get_running_loop().create_task(self.render())
            self.task.add_done_callback(self.complete)

        try:
            self.handle = self.view.widget._schedule_callback(0, begin)
        except BaseException:
            self.job_id, self.phase = None, "idle"
            raise
        self.publish()

    async def capture(self, *, linked=False, timeout=12):
        if linked and self.frozen_geometry:
            raise ValueError("A linked preview requires a project with editable structural sections.")
        view = self.view
        deadline = time.monotonic() + timeout
        request = None

        def begin_capture():
            nonlocal request
            captured, request = prepare_live_capture(view, timeout=max(1e-9, deadline - time.monotonic()))
            check_key = _linked_scene(captured.state) if linked else _scene_key(captured.state, version=2)
            if captured.protocol_version != 2 or check_key != (self.linked_scene if linked else self.scene):
                raise ValueError(_CHANGED)
            send_live_capture(view, request, protocol_version=captured.protocol_version)
            return captured

        try:
            captured = await _capture_owned_call(view, begin_capture, deadline=deadline)
            reply = await view._frontend_requests.wait(request)

            def freeze_camera():
                state = finish_live_capture(view, captured, reply).state
                reading = state["view"]
                if (
                    reading["structure_index"] != self.structure_index
                    or reading["playback"]["playing"]
                    or (_binding(view, state) != self.binding)
                ):
                    raise ValueError(_CHANGED)
                camera = reading["camera"]
                fov = camera.get("fov")
                if camera.get("mode") != "perspective" or type(fov) not in (int, float) or not 0 < fov < math.pi:
                    raise ValueError("Use a perspective camera for this prepared Cycles project.")
                pose = {key: camera[key] for key in ("position", "target", "up", "mode", "fov")}
                if not linked:
                    return pose
                return {"camera": pose, "sections": _tracked_sections(state)}

            return await _capture_owned_call(view, freeze_camera, deadline=deadline)
        finally:
            if request is not None:
                view._frontend_requests.cancel(request)

    async def render(self):
        if self.output is not None:
            return await self._render_live()
        camera = await self.capture()
        self.phase = "rendering"
        self.publish()
        with tempfile.TemporaryDirectory(prefix="msv-studio-cycles-") as scratch:
            png = Path(scratch) / "still.png"
            observation = await render_still(
                self.executable,
                self.project,
                png,
                samples=self.samples,
                gpu_uuid=self.gpu_uuid,
                live_camera=camera,
                source_session_sha256=self.source_sha256,
                project_sha256=self.project_sha256,
                frozen_structure_index=self.structure_index if self.frozen_geometry else None,
                executable_sha256=self.executable_sha256,
            )
            return studio_cycles_still(png, observation), observation

    async def _render_live(self):
        destination = bundle_destination(self.output)
        await require_cycles(self.executable, expected_sha256=self.executable_sha256)
        captured, packet, mesh = await capture_structural_scene(self.view)
        with tempfile.TemporaryDirectory(dir=destination.parent, prefix=".msv-live-cycles-") as scratch:
            work = Path(scratch)
            session = work / "scene.msv"
            await _capture_owned_call(
                self.view,
                lambda: write_captured_state(self.view, captured, session, kind="session"),
                deadline=time.monotonic() + 12,
            )
            packet.update(session_sha256=_sha256(session), samples=self.samples)
            self.phase = "rendering"
            self.publish()
            project = await build_structural_project(
                self.executable, self.executable_sha256, packet, mesh, work / "build"
            )
            png = work / "still.png"
            observation = await render_still(
                self.executable,
                project,
                png,
                width=packet["size_px"][0],
                height=packet["size_px"][1],
                samples=self.samples,
                gpu_uuid=self.gpu_uuid,
                project_sha256=_sha256(project),
                executable_sha256=self.executable_sha256,
            )
            still = studio_cycles_still(png, observation)
            receipt = work / "render.json"
            receipt.write_text(
                json.dumps({"capture": packet, "render": observation}, allow_nan=False), encoding="utf-8"
            )
            bundle = work / "result.zip"
            await stage_bundle(bundle, [(path, path.name) for path in (project, session, png, receipt)])
            if self.view.closed or self.phase == "cancelling":
                raise asyncio.CancelledError
            os.link(bundle, destination)
            return still, {**observation, "project_bundle": str(destination)}

    def complete(self, task):
        self.task = None
        self.job_id = None
        try:
            still, observation = task.result()
        except asyncio.CancelledError:
            self.phase = "cancelled"
        except Exception as error:
            emit_suppressed_exception("molsysviewer.viewer.CyclesStudio.render", error, context={"phase": self.phase})
            if self.phase == "cancelling":
                self.phase = "cancelled"
                self.publish()
                return
            if self.phase == "capturing":
                self.error = str(error)
            elif isinstance(error, OptixDeviceUnavailable):
                self.error = "The selected OptiX GPU is unavailable. Select an available GPU in Python."
            elif isinstance(error, TimeoutError):
                self.error = "Blender reached the Cycles render time limit."
            else:
                self.error = "Blender did not return a verified Cycles still. Check the project, Blender and device."
            self.phase = "error"
        else:
            if not self.view.closed and self.phase != "cancelling":
                self.view._send_runtime_only({"op": "show_studio_cycles_still", "still": still})
                self.view.export._last_cycles_still_observation = observation
                self.phase = "complete"
            else:
                self.phase = "cancelled"
        self.publish()

    def cancel(self, job_id):
        if self.job_id is None or self.job_id != job_id:
            raise ValueError("This Cycles request has already finished.")
        self.close()
        self.publish()

    def close(self):
        if self.handle is not None:
            self.handle.cancel()
            self.handle = self.job_id = None
            self.phase = "cancelled"
        if self.task is not None and self.phase != "cancelling":
            self.phase = "cancelling"
            self.task.get_loop().call_soon_threadsafe(self.task.cancel)


def cycles_studio_action(view, content):
    owner = content.get("_studio_owner_endpoint_id")
    if owner not in ("primary", f"widget-host:{view._binary_session_id}"):
        raise ValueError("Start or cancel the Cycles render in the embedded Studio.")
    studio = view.export._cycles_studio
    if studio is None:
        raise ValueError("Configure Cycles in Python first.")
    if content["action"] == "cycles_still_cancel":
        studio.cancel(content.get("job_id"))
    else:
        studio.start(content.get("request_id"))
