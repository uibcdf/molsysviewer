"""Run and measure OSPRay and CPU/OptiX Cycles on one cut 181L control."""

import argparse
import asyncio
import json
import os
import statistics
import subprocess
import time
from pathlib import Path

import numpy as np
from molsysviewer._private.cycles_worker import WORKER, _nvidia_device, _run, _sha256
from PIL import Image

BLENDER_SCRIPT = Path(__file__).with_name("blender_181l_offscreen.py")
SAMPLE_COUNTS = (4, 16, 64, 128)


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


def _rgba(path, size):
    with Image.open(path) as image:
        if image.mode != "RGBA" or image.size != size:
            raise ValueError("Unexpected offscreen image format.")
        return np.asarray(image, dtype=np.int16)


async def run(blender, prepared, runner, ospray_libraries, gpu_uuid, output, *, samples, repeats, reference):
    size = tuple(json.loads((prepared / "geometry.json").read_bytes())["size"])
    if len(size) != 2 or any(type(axis) is not int or not 1 <= axis <= 4096 for axis in size):
        raise ValueError("Unexpected prepared offscreen image size.")
    if not samples or not 1 <= repeats <= 10 or any(not 1 <= count <= reference for count in samples):
        raise ValueError("Invalid sample counts, reference or repeats.")
    physical = _nvidia_device(gpu_uuid)
    output.mkdir()
    physical_path = output / "optix-device.json"
    physical_path.write_text(json.dumps(physical))
    study = {"cycles-cpu": [], "cycles-optix": [], "ospray-cpu": []}
    matrix = [(count, trial, engine) for count in samples for trial in range(1, repeats + 1) for engine in study]
    if reference not in samples:
        matrix.extend((reference, 1, engine) for engine in study)
    for samples, trial, engine in matrix:
        rows = study[engine]
        folder = output / engine / (str(samples) if trial == 1 else f"{samples}-r{trial}")
        folder.mkdir(parents=True)
        start = time.monotonic()
        if engine == "ospray-cpu":
            result = await asyncio.to_thread(
                subprocess.run,
                [str(runner), str(prepared / "scene.bin"), str(samples), str(folder / "image.rgba")],
                check=True,
                capture_output=True,
                text=True,
                timeout=180,
                env={**os.environ, "LD_LIBRARY_PATH": str(ospray_libraries)},
            )
            elapsed = time.monotonic() - start
            if result.stderr.strip():
                raise RuntimeError(result.stderr)
            raw = (folder / "image.rgba").read_bytes()
            if len(raw) != size[0] * size[1] * 4:
                raise ValueError("OSPRay returned a short RGBA readback.")
            Image.frombytes("RGBA", size, raw).save(folder / "image.png")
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
                180,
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
                "trial": trial,
                "image": str((folder / "image.png").relative_to(output)),
                "png_sha256": _sha256(folder / "image.png"),
            }
        )
    cpu_reference = _rgba(output / "cycles-cpu" / str(reference) / "image.png", size)
    for name, rows in study.items():
        own = _rgba(output / name / str(reference) / "image.png", size)
        for row in rows:
            image = _rgba(output / row["image"], size)
            row[f"versus_cycles_cpu_{reference}"] = metrics(image, cpu_reference)
            row[f"versus_own_{reference}"] = metrics(image, own)
    medians = {}
    for name, rows in study.items():
        medians[name] = [
            {
                "samples": count,
                "trials": len(trials),
                "seconds": statistics.median(r["elapsed_seconds"] for r in trials),
                "alpha_iou": statistics.median(r[f"versus_cycles_cpu_{reference}"]["alpha_iou"] for r in trials),
                "rgb_mae": statistics.median(r[f"versus_cycles_cpu_{reference}"]["opaque_rgb_mae"] for r in trials),
            }
            for count in sorted({r["samples"] for r in rows})
            if (trials := [r for r in rows if r["samples"] == count])
        ]
    (output / "comparison.json").write_text(
        json.dumps(
            {
                "scene_sha256": _sha256(prepared / "scene.bin"),
                "project_sha256": _sha256(prepared / "common.blend"),
                "blender_sha256": _sha256(blender),
                "ospray_runner_sha256": _sha256(runner),
                "ospray_library_sha256": _sha256(ospray_libraries / "libospray.so"),
                "size_px": size,
                "reference_samples": reference,
                "medians": medians,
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
    parser.add_argument("--samples", nargs="+", type=int, default=SAMPLE_COUNTS)
    parser.add_argument("--repeats", type=int, default=1)
    parser.add_argument("--reference", type=int, default=128)
    args = vars(parser.parse_args())
    asyncio.run(run(**{name: value.resolve() if isinstance(value, Path) else value for name, value in args.items()}))
