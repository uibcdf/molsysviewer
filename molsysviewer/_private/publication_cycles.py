"""Render a detached print camera through the existing structural Cycles worker."""

import asyncio
import subprocess
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

from ..viewer._cycles_geometry import _IMPORTER, build_structural_project, structural_receipt, structural_request
from ..viewer._cycles_studio import cycles_executable
from ..viewer.visual_capture import freeze_live_capture
from .cycles_worker import WORKER, _sha256, render_still, require_cycles


def _wait(coroutine):
    # A notebook can already own the calling thread's asyncio loop. Only
    # Blender subprocess work may move off the Qt thread.
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coroutine)
    with ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(asyncio.run, coroutine).result()


@dataclass(frozen=True)
class PrintCycles:
    executable: Path
    digest: str
    importer: str
    worker: str
    samples: int

    @classmethod
    def prepare(cls, executable, samples, expected=None):
        path = cycles_executable(executable)
        digest = _wait(require_cycles(path, expected_sha256=expected))
        return cls(path, digest, _sha256(_IMPORTER), _sha256(WORKER), samples)

    async def _render(self, packet, mesh, output):
        if _sha256(_IMPORTER) != self.importer or _sha256(WORKER) != self.worker:
            raise ValueError("The Cycles scripts changed during composition.")
        project = await build_structural_project(
            self.executable, self.digest, packet, mesh, output.parent / (output.stem + "-build")
        )
        observation = await render_still(
            self.executable,
            project,
            output,
            width=packet["size_px"][0],
            height=packet["size_px"][1],
            samples=self.samples,
            threads=2,
            seed=181,
            project_sha256=_sha256(project),
            executable_sha256=self.digest,
            worker_sha256=self.worker,
        )
        source = observation.get("source") or {}
        if source.get("session_sha256") != packet["session_sha256"] or source.get("frame") != packet["structure_index"]:
            raise ValueError("The Cycles worker rendered a different molecular session or frame.")
        return observation

    def capture(self, view, panel, output, backend):
        w, h = panel["scene_rect_px"][2:]
        captured = freeze_live_capture(view, version=2)
        request = structural_request(view, captured.state)
        backend, result = view._export_image_headless(
            None,
            width_px=w,
            height_px=h,
            camera_snapshot=panel["camera"],
            backend=backend,
            structural_geometry=dict(request, frame=panel["structure_index"]),
        )
        captured.validate(view)
        packet, mesh = structural_receipt(
            view,
            captured,
            {"structural_geometry": result},
            request,
            print_camera=panel["camera"],
        )
        if packet["size_px"] != [w, h]:
            raise ValueError(f"Panel {panel['letter']} needs {w} × {h} px. The viewport gave {packet['size_px']}.")
        packet.update(session_sha256=panel["session_sha256"], samples=self.samples)
        try:
            observation = _wait(self._render(packet, mesh, output))
        except subprocess.CalledProcessError as error:
            reason = "Blender could not prepare or render the structural scene."
            if "leave no visible mesh" in (error.stderr or ""):
                reason = "The sections leave no visible mesh."
            raise RuntimeError(f"Panel {panel['letter']} ({panel['title']!r}) failed. {reason}") from error
        panel["cycles"] = {
            "render": observation,
            "geometry": packet["geometry"],
            "geometry_sha256": packet["geometry_sha256"],
            "importer_sha256": packet["importer_sha256"],
            "sections": packet["sections"],
        }
        return backend
