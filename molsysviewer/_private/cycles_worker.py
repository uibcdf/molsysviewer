"""Run an isolated Blender 4.5 Cycles still with CPU or one selected OptiX GPU."""

import argparse
import asyncio
import csv
import json
import math
import os
import re
import shutil
import signal
import subprocess
import tempfile
import zlib
from collections import deque
from contextlib import suppress
from hashlib import file_digest, sha256
from pathlib import Path

from .png import SIGNATURE, _validate_canvas, chunks

WORKER = Path(__file__).with_name("blender_cycles_still.py")
_UUID = re.compile(r"GPU-[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}", re.IGNORECASE)
_PCI = re.compile(r"(?P<domain>[0-9a-f]{4,8}):(?P<slot>[0-9a-f]{2}:[0-9a-f]{2})\.(?P<function>[0-7])", re.IGNORECASE)
_CAPABILITY_PREFIX = "MSVCYCLES_CAPABILITY "
_CAPABILITY_SCRIPT = (
    "import bpy, json; "
    f"print({_CAPABILITY_PREFIX!r} + json.dumps("
    "{'version': list(bpy.app.version), 'cycles': bpy.app.build_options.cycles}))"
)


class OptixDeviceUnavailable(RuntimeError):
    """The selected physical device could not be resolved before starting Blender."""


def _nvidia_device(uuid):
    """Resolve an explicit physical UUID through the host NVIDIA inventory."""
    if not isinstance(uuid, str) or not _UUID.fullmatch(uuid):
        raise ValueError("Select OptiX with a complete NVIDIA GPU UUID")
    try:
        inventory = subprocess.run(
            ["nvidia-smi", f"--id={uuid}", "--query-gpu=uuid,pci.bus_id,name,driver_version", "--format=csv,noheader"],
            check=True,
            capture_output=True,
            text=True,
            timeout=5,
        )
    except (OSError, subprocess.SubprocessError) as error:
        raise OptixDeviceUnavailable(f"OptiX GPU unavailable in the NVIDIA inventory: {uuid}") from error
    rows = list(csv.reader(inventory.stdout.splitlines(), skipinitialspace=True))
    if len(rows) != 1 or len(rows[0]) != 4 or rows[0][0].lower() != uuid.lower():
        raise OptixDeviceUnavailable(f"The NVIDIA inventory did not resolve one physical GPU: {uuid}")
    physical, address, name, driver = rows[0]
    match = _PCI.fullmatch(address)
    if not match:
        raise RuntimeError(f"Unexpected PCI address for the selected OptiX GPU: {address}")
    pci_slot = f"{int(match['domain'], 16):04x}:{match['slot'].lower()}"
    return {"uuid": physical, "pci_address": f"{pci_slot}.{match['function']}", "name": name, "driver": driver}


def _sha256(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


async def _retire(launch):
    try:
        process = await launch
    except OSError:
        return
    if process.returncode is None or not process.stdout.at_eof():
        with suppress(ProcessLookupError):
            os.killpg(process.pid, signal.SIGKILL)
    # Drain the bounded pipe after stopping the isolated process group.
    await asyncio.wait_for(process.communicate(), timeout=3)


async def _run(command, work, timeout, on_line, gpu):
    env = {
        **os.environ,
        "BLENDER_USER_RESOURCES": str(work / "profile"),
        "TMPDIR": str(work),
        "OMP_NUM_THREADS": "1",
        "OPENBLAS_NUM_THREADS": "1",
    }
    if gpu is not None:
        env.update(
            CUDA_DEVICE_ORDER="PCI_BUS_ID",
            CUDA_VISIBLE_DEVICES=gpu["uuid"],
            CUDA_CACHE_PATH=str(work / "cuda-cache"),
            OPTIX_CACHE_PATH=str(work / "optix-cache"),
        )
    launch = asyncio.create_task(
        asyncio.create_subprocess_exec(
            *command,
            cwd=work,
            env=env,
            start_new_session=True,
            stdin=asyncio.subprocess.DEVNULL,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
            limit=32 * 1024,
        )
    )
    finished = False
    tail = deque(maxlen=32)
    try:
        async with asyncio.timeout(timeout):
            process = await asyncio.shield(launch)
            while line := await process.stdout.readline():
                message = line.decode("utf-8", errors="replace").rstrip()
                tail.append(message[:2048])
                if on_line is not None:
                    on_line(process.pid, message)
            code = await process.wait()
            finished = True
            if code:
                raise subprocess.CalledProcessError(code, command[0], stderr="\n".join(tail))
    finally:
        if not finished:
            # Acquire and reap a child even if the request is cancelled during
            # spawn or a second cancellation arrives while retiring the pipe.
            retirement = asyncio.create_task(_retire(launch))
            interrupted = False
            while not retirement.done():
                try:
                    await asyncio.shield(retirement)
                except asyncio.CancelledError:
                    interrupted = True
            retirement.result()
            if interrupted:
                raise asyncio.CancelledError


async def require_cycles(executable, *, expected_sha256=None):
    """Check the selected Blender build before acquiring the canvas or render storage."""
    instruction = "Select a runnable Blender 4.5 LTS executable built with Cycles."
    capability = []

    def observe(_pid, line):
        if line.startswith(_CAPABILITY_PREFIX):
            if capability:
                raise ValueError("Blender returned more than one capability report.")
            capability.append(json.loads(line.removeprefix(_CAPABILITY_PREFIX)))

    try:
        digest = _sha256(executable)
        if expected_sha256 is not None and digest != expected_sha256:
            raise ValueError("The Blender executable changed. Select it again before rendering.")
        with tempfile.TemporaryDirectory(prefix="msv-blender-probe-") as tmp:
            await _run(
                [
                    str(executable),
                    "--background",
                    "--factory-startup",
                    "--disable-autoexec",
                    "--offline-mode",
                    "--threads",
                    "1",
                    "--python-exit-code",
                    "71",
                    "--python-expr",
                    _CAPABILITY_SCRIPT,
                ],
                Path(tmp),
                12,
                observe,
                None,
            )
        if _sha256(executable) != digest:
            raise ValueError("The Blender executable changed during its capability check. Select it again.")
    except (OSError, subprocess.CalledProcessError, json.JSONDecodeError) as error:
        raise ValueError(f"Blender could not complete its capability check. {instruction}") from error
    report = capability[0] if capability else None
    version = report.get("version") if isinstance(report, dict) else None
    if not isinstance(version, list) or len(version) != 3 or any(type(part) is not int for part in version):
        raise ValueError(f"Blender did not report its version and Cycles capability. {instruction}")
    if version[:2] != [4, 5] or report.get("cycles") is not True:
        version_text = ".".join(map(str, version))
        raise ValueError(f"Blender {version_text} does not satisfy the structural Cycles profile. {instruction}")
    return digest


def _read_result(work, requested, gpu=None):
    try:
        native = json.loads((work / "render.json").read_text())
        device, schema = ("CPU", "cpu") if gpu is None else ("GPU", "gpu")
        if (
            native["schema"] != f"molsysviewer.cycles-{schema}-still@1"
            or (native["engine"], native["device"]) != ("CYCLES", device)
            or not native["film_transparent"]
            or any(native[key] != requested[key] for key in requested)
        ):
            raise ValueError("Blender reported a different still recipe")
        if gpu is not None and (
            native["gpu"]["physical"] != gpu
            or native["gpu"]["backend"] != "OPTIX"
            or native["gpu"]["pci_slot"] != gpu["pci_address"].rsplit(".", 1)[0]
            or not native["gpu"]["cycles_id"].endswith("_OptiX")
        ):
            raise ValueError("Blender did not confirm the selected physical OptiX device")
        png = work / "still.png"
        if not 33 < png.stat().st_size <= 5 * math.prod(requested["size_px"]) + 1024 * 1024:
            raise ValueError("Unexpected Cycles PNG size")
        blob = png.read_bytes()
        _validate_canvas(blob, *requested["size_px"], 1)
        if blob[25] != 6:
            raise ValueError("Cycles PNG must be RGBA")
    except (OSError, ValueError, KeyError, TypeError, zlib.error) as error:
        raise ValueError(f"Invalid Cycles still output: {error}") from error
    # Blender stamps text with the scratch path and per-run timings. Keep
    # the image data and color-management chunks byte-for-byte and store
    # the reproducible provenance in the separate render receipt.
    volatile = {b"tEXt", b"iTXt", b"zTXt", b"tIME", b"eXIf"}
    clean = SIGNATURE + b"".join(raw for tag, raw in chunks(blob) if tag not in volatile)
    png.write_bytes(clean)
    return native | {"png_sha256": sha256(clean).hexdigest()}


async def render_still(
    blender,
    project,
    out,
    *,
    width=800,
    height=600,
    samples=16,
    seed=181,
    denoise=False,
    threads=4,
    timeout=120,
    overwrite=False,
    on_line=None,
    gpu_uuid=None,
    live_camera=None,
    live_section=None,
    live_sections=None,
    source_session_sha256=None,
    frozen_structure_index=None,
    project_sha256=None,
    executable_sha256=None,
    worker_sha256=None,
):
    """Render to private staging, retaining any previous image up to publication."""
    if (
        any(
            type(value) is not int or not 1 <= value <= limit
            for value, limit in (
                (width, 4096),
                (height, 4096),
                (samples, 4096),
                (threads, 8),
            )
        )
        or type(seed) is not int
        or type(denoise) is not bool
        or not 0 <= seed <= 2**31 - 1
        or not math.isfinite(timeout)
        or timeout <= 0
    ):
        raise ValueError("Invalid Cycles image, sampling or runtime settings")
    executable = Path(blender).expanduser().resolve()
    if not executable.is_file():
        raise FileNotFoundError(f"Select the Blender 4.5 LTS executable: {executable}")
    if not os.access(executable, os.X_OK):
        raise PermissionError(f"The Blender executable cannot be run: {executable}")
    source = Path(project).resolve(strict=True)
    destination = Path(out).absolute()
    if source.suffix.lower() != ".blend" or destination.suffix.lower() != ".png":
        raise ValueError("Select a .blend project and a .png destination")
    if not overwrite and os.path.lexists(destination):
        raise FileExistsError(destination)
    request = {"size_px": [width, height], "samples": samples, "seed": seed, "threads": threads, "denoise": denoise}
    if live_camera is not None:
        request.update(live_camera=live_camera, source_session_sha256=source_session_sha256)
    if frozen_structure_index is not None:
        if (
            live_camera is None
            or type(frozen_structure_index) is not int
            or not 0 <= frozen_structure_index <= 2**53 - 1
            or live_section is not None
            or live_sections is not None
        ):
            raise ValueError("A frozen structure requires an identified live camera and fixed sections.")
        request["frozen_structure_index"] = frozen_structure_index
    if live_section is not None:
        if live_camera is None:
            raise ValueError("A live section requires an identified live camera and source session.")
        request["live_section"] = live_section
    if live_sections is not None:
        if live_camera is None or live_section is not None:
            raise ValueError("Live sections require one identified camera and one section list.")
        request["live_sections"] = live_sections
    gpu = _nvidia_device(gpu_uuid) if gpu_uuid is not None else None
    with tempfile.TemporaryDirectory(prefix=".msv-cycles-", dir=destination.parent) as scratch:
        work = Path(scratch)
        staged_project = work / "input.blend"
        shutil.copyfile(source, staged_project)
        script = work / "blender_cycles_still.py"
        shutil.copyfile(WORKER, script)
        provenance = {
            "executable_sha256": _sha256(executable),
            "project_sha256": _sha256(staged_project),
            "script_sha256": _sha256(script),
        }
        if project_sha256 is not None and provenance["project_sha256"] != project_sha256:
            raise ValueError("The Blender project changed after configuration.")
        if executable_sha256 is not None and provenance["executable_sha256"] != executable_sha256:
            raise ValueError("The selected Blender executable changed after approval.")
        if worker_sha256 is not None and provenance["script_sha256"] != worker_sha256:
            raise ValueError("The Blender worker changed after approval.")
        (work / "request.json").write_text(json.dumps(request | {"gpu": gpu}, allow_nan=False))
        await _run(
            [
                str(executable),
                "--background",
                "--factory-startup",
                "--disable-autoexec",
                "--offline-mode",
                "--threads",
                str(threads),
                "--python-exit-code",
                "71",
                # Blender can read the launcher's PWD when resolving a relative
                # project name, even though the child has its own working directory.
                str(staged_project),
                "--python",
                str(script),
                "--",
                str(work),
            ],
            work,
            timeout,
            on_line,
            gpu,
        )
        if _sha256(executable) != provenance["executable_sha256"]:
            raise ValueError("The selected Blender executable changed during the render")
        result = _read_result(work, request, gpu) | provenance
        image = work / "still.png"
        if overwrite:
            os.replace(image, destination)
        else:
            os.link(image, destination)
        return result


async def render_cpu_still(blender, project, out, **settings):
    """Keep the original CPU-only development entry point."""
    return await render_still(blender, project, out, gpu_uuid=None, **settings)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("blender", type=Path)
    parser.add_argument("project", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--width", type=int, default=800)
    parser.add_argument("--height", type=int, default=600)
    parser.add_argument("--samples", type=int, default=16)
    parser.add_argument("--seed", type=int, default=181)
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--timeout", type=float, default=120)
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--gpu-uuid", help="Select one physical NVIDIA UUID for Cycles OptiX")
    try:
        receipt = asyncio.run(render_still(**vars(parser.parse_args())))
    except subprocess.CalledProcessError as error:
        parser.exit(1, f"Blender exited with code {error.returncode}\n{error.stderr}\n")
    print(json.dumps(receipt, allow_nan=False, indent=2, sort_keys=True))
