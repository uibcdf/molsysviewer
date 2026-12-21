"""Run and measure OSPRay and CPU/OptiX Cycles on one cut 181L control."""

import argparse
import asyncio
import json
import os
import subprocess
import time
from pathlib import Path

import numpy as np
from molsysviewer._private.cycles_worker import WORKER, _nvidia_device, _run, _sha256
from PIL import Image

BLENDER_SCRIPT = Path(__file__).with_name("blender_181l_offscreen.py")
SAMPLE_COUNTS = (4, 16, 64, 128)
SIZE = (320, 240)


def metrics(image, reference):
    alpha, gold = image[:, :, 3], reference[:, :, 3]
    a, b = alpha >= 128, gold >= 128
    if not a.any() or not b.any():
        raise ValueError("An offscreen renderer returned an empty scientific view.")
    keep = (alpha > 245) & (gold > 245)
    if not keep.any():
        raise ValueError("The engine views do not share an opaque molecular structure.")
    return {
        "alpha_iou": float((a & b).sum() / (a | b).sum()),
        "alpha_mae": float(np.abs(alpha - gold).mean()),
        "opaque_rgb_mae": float(np.abs(image[keep, :3] - reference[keep, :3]).mean()),
        "opaque_pixels": int(keep.sum()),
    }


def _rgba(path):
    with Image.open(path) as image:
        if image.mode != "RGBA" or image.size != SIZE:
            raise ValueError("Unexpected offscreen image format.")
        return np.asarray(image, dtype=np.int16)


async def run(blender, prepared, runner, ospray_libraries, gpu_uuid, output):
    physical = _nvidia_device(gpu_uuid)
    output.mkdir()
    physical_path = output / "optix-device.json"
    physical_path.write_text(json.dumps(physical))
    study = {"cycles-cpu": [], "cycles-optix": [], "ospray-cpu": []}
    for samples in SAMPLE_COUNTS:
        for engine, rows in study.items():
            folder = output / engine / str(samples)
            folder.mkdir(parents=True)
            start = time.monotonic()
            if engine == "ospray-cpu":
                result = await asyncio.to_thread(
                    subprocess.run,
                    [str(runner), str(prepared / "scene.bin"), str(samples), str(folder / "image.rgba")],
                    check=True,
                    capture_output=True,
                    text=True,
                    timeout=60,
                    env={**os.environ, "LD_LIBRARY_PATH": str(ospray_libraries)},
                )
                elapsed = time.monotonic() - start
                if result.stderr.strip():
                    raise RuntimeError(result.stderr)
                raw = (folder / "image.rgba").read_bytes()
                if len(raw) != SIZE[0] * SIZE[1] * 4:
                    raise ValueError("OSPRay returned a short RGBA readback.")
                Image.frombytes("RGBA", SIZE, raw).save(folder / "image.png")
                receipt = {"render_seconds": float(result.stdout.strip()), "device": "CPU", "samples": samples}
            else:
                unlocked = physical if engine == "cycles-optix" else None
                selected = [str(physical_path)] if unlocked is not None else []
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
                        "71",
                        str(prepared / "common.blend"),
                        "--python",
                        str(BLENDER_SCRIPT),
                        "--",
                        "render",
                        str(folder),
                        str(samples),
                        str(WORKER),
                        *selected,
                    ],
                    folder,
                    120,
                    None,
                    unlocked,
                )
                elapsed = time.monotonic() - start
                receipt = json.loads((folder / "renderer.json").read_bytes())
            rows.append(
                receipt
                | {
                    "elapsed_seconds": elapsed,
                    "samples": samples,
                    "png_sha256": _sha256(folder / "image.png"),
                }
            )
    reference = _rgba(output / "cycles-cpu" / str(SAMPLE_COUNTS[-1]) / "image.png")
    for name, rows in study.items():
        own = _rgba(output / name / str(SAMPLE_COUNTS[-1]) / "image.png")
        for row in rows:
            image = _rgba(output / name / str(row["samples"]) / "image.png")
            row["versus_cycles_cpu_128"] = metrics(image, reference)
            row["versus_own_128"] = metrics(image, own)
    (output / "comparison.json").write_text(
        json.dumps(
            {
                "scene_sha256": _sha256(prepared / "scene.bin"),
                "project_sha256": _sha256(prepared / "common.blend"),
                "blender_sha256": _sha256(blender),
                "ospray_runner_sha256": _sha256(runner),
                "ospray_library_sha256": _sha256(ospray_libraries / "libospray.so"),
                "engines": study,
            },
            indent=2,
        )
        + "\n"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for argument in ("blender", "prepared", "runner", "ospray_libraries"):
        parser.add_argument(argument, type=Path)
    parser.add_argument("gpu_uuid")
    parser.add_argument("output", type=Path)
    args = vars(parser.parse_args())
    asyncio.run(run(**{name: value.resolve() if isinstance(value, Path) else value for name, value in args.items()}))
