"""Use a prepared scene and observe real Blender children from the kernel."""

import asyncio
import csv
import importlib
import importlib.metadata
import os
import shutil
import subprocess
import sys
from hashlib import file_digest
from pathlib import Path

import psutil


def _sha(path):
    with Path(path).open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def notebook_cells(output, expected):
    origins = {name: (str(Path(path).resolve()), _sha(path)) for name, path in expected.items()}
    return [f"""import json, runpy
from IPython.display import display

fixture = runpy.run_path({str(Path(__file__).resolve())!r})
view, cycles = fixture['open_prepared']({origins!r})
display(view)
"""]


def open_prepared(expected):
    import molsysviewer as msv

    data = Path(os.environ["MOLSYSVIEWER_RENDERING_DATA"]) / "qualification/pre-1.0"
    case = os.environ.get("MOLSYSVIEWER_JUPYTER_CYCLES_CASE", "181L")
    if case == "181L":
        source = data / "2026-12-15-181l-publication/publication-egl/181L-publication.msv"
        project = data / "2026-12-20-181l-editable-blender/181L.blend"
        session_sha = "a9d762649ccaf02713dbc59c835cd6fa7e99094cd7434a3e4a4a8a0fa1c82b76"
        project_sha = "a22320442a1e979372684a9259e3ccbce2baba974b591e197dcf77b92179aab4"
    elif case == "1TCD":
        source = data / "2026-12-18-tctim-scalar-egl/distances.msv"
        project = Path(os.environ["MOLSYSVIEWER_JUPYTER_CYCLES_PROJECT"])
        session_sha = "e9342af639459a67fd9abbcdfe65fae574a80fe00e6d789694de71d42d8bad84"
        project_sha = os.environ["MOLSYSVIEWER_JUPYTER_CYCLES_PROJECT_SHA256"]
    elif case == "frozen":
        frozen = data / "2026-12-22-frozen-still-and-installed-hosts/blender/inverted"
        source, project = frozen / "source.msv", frozen / "scene.blend"
        session_sha = "b23d8bc0acb83aa0e4e301b8de000836b94d5a2dfa2042b4c113ea90b78db3fd"
        project_sha = "404fad413ffdb75aa69f0b91c6aa7c6b297851e3859d31efda45af9e67f447f0"
    else:
        raise ValueError(f"Unknown prepared Cycles scene: {case}")
    blender = Path(os.environ["MOLSYSVIEWER_181L_BLENDER"]).resolve(strict=True)
    hashes = {"session": _sha(source), "project": _sha(project), "blender": _sha(blender)}
    assert hashes == {
        "session": session_sha,
        "project": project_sha,
        "blender": "ea081285213e5e608131885fb35d2c5dbf986e7b1ed51c463f466639045a1355",
    }
    uuid = os.environ.get("MOLSYSVIEWER_181L_OPTIX_UUID")
    missing = "GPU-00000000-0000-0000-0000-000000000000"
    smi = shutil.which("nvidia-smi")
    if smi:
        inventory = subprocess.check_output([smi, "--list-gpus"], text=True, timeout=5)
        assert missing not in inventory
    if uuid:
        assert smi and uuid in inventory, "The supplied physical OptiX device must be visible."

    view = msv.load_session(source)
    view.set_dimensions(width="100%", height="720px")
    view.set_controls_visible(True, autohide=False, position=["top", "left"])

    def configure(device="cpu"):
        requested = {"cpu": None, "optix": uuid, "unavailable": missing}
        if device == "optix" and not uuid:
            raise ValueError("Select a physical OptiX device for this receiving run.")
        view.export.configure_cycles_still(
            project, session_path=source, blender_executable=blender,
            samples=48 if device == "optix" else 96, gpu_uuid=requested[device], frozen_geometry=case == "frozen",
        )
        return True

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
                    smi, "--query-compute-apps=pid,gpu_uuid,used_gpu_memory", "--format=csv,noheader,nounits",
                    stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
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
                "viewer": view.widget.runtime_viewer_id, "kernel_pid": kernel.pid, "modules": modules,
                "python": sys.version, "executable": sys.executable, "inputs": hashes, "gpu": uuid,
                "runtime_sha256": _sha(Path(msv.__file__).with_name("viewer.js")),
                "jupyterlab": importlib.metadata.version("jupyterlab"),
                "case": case, "atom_count": int(view.molsys.get_n_atoms()),
                "camera": view.export_state()["view"]["camera"],
                "structure_index": view.player.index,
            }
        if intent == "state":
            return {
                "children": blender_children(), "receipt": view.export.last_cycles_still_observation,
                "pending_requests": len(view._frontend_requests._pending),
                "active_job": view.export._cycles_studio.job_id,
            }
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
