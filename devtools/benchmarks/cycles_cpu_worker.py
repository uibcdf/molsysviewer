"""Run one isolated Blender 4.5 Cycles CPU still for development."""

import argparse
import asyncio
import json
import math
import os
import shutil
import signal
import subprocess
import tempfile
import zlib
from collections import deque
from contextlib import suppress
from hashlib import file_digest, sha256
from pathlib import Path

from molsysviewer._private.png import SIGNATURE, _validate_canvas, chunks

WORKER = Path(__file__).with_name("blender_cycles_still.py")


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


async def _run(command, work, timeout, on_line):
    env = {
        **os.environ,
        "BLENDER_USER_RESOURCES": str(work / "profile"),
        "TMPDIR": str(work),
        "OMP_NUM_THREADS": "1",
        "OPENBLAS_NUM_THREADS": "1",
    }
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


def _read_result(work, requested):
    try:
        native = json.loads((work / "render.json").read_text())
        if (
            native["schema"] != "molsysviewer.cycles-cpu-still@1"
            or (native["engine"], native["device"]) != ("CYCLES", "CPU")
            or not native["film_transparent"]
            or any(native[key] != requested[key] for key in requested)
        ):
            raise ValueError("Blender reported a different still recipe")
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


async def render_cpu_still(
    blender,
    project,
    out,
    *,
    width=800,
    height=600,
    samples=16,
    seed=181,
    threads=4,
    timeout=120,
    overwrite=False,
    on_line=None,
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
    request = {"size_px": [width, height], "samples": samples, "seed": seed, "threads": threads}
    with tempfile.TemporaryDirectory(prefix=".msv-cycles-", dir=destination.parent) as scratch:
        work = Path(scratch)
        shutil.copyfile(source, work / "input.blend")
        script = work / "blender_cycles_still.py"
        shutil.copyfile(WORKER, script)
        provenance = {
            "executable_sha256": _sha256(executable),
            "project_sha256": _sha256(work / "input.blend"),
            "script_sha256": _sha256(script),
        }
        (work / "request.json").write_text(json.dumps(request, allow_nan=False))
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
                "input.blend",
                "--python",
                str(script),
                "--",
                str(work),
            ],
            work,
            timeout,
            on_line,
        )
        if _sha256(executable) != provenance["executable_sha256"]:
            raise ValueError("The selected Blender executable changed during the render")
        result = _read_result(work, request) | provenance
        image = work / "still.png"
        if overwrite:
            os.replace(image, destination)
        else:
            os.link(image, destination)
        return result


if __name__ == "__main__":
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
    try:
        receipt = asyncio.run(render_cpu_still(**vars(parser.parse_args())))
    except subprocess.CalledProcessError as error:
        parser.exit(1, f"Blender exited with code {error.returncode}\n{error.stderr}\n")
    print(json.dumps(receipt, allow_nan=False, indent=2, sort_keys=True))
