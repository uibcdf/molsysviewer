"""Compare a matched 181L OptiX still against the archived Cycles CPU figure."""

import argparse
import json
from pathlib import Path

import numpy as np
from devtools.benchmarks import rendering_181l as baseline
from devtools.benchmarks import rendering_181l_cycles_figure as figure
from PIL import Image

from molsysviewer import read_figure_evidence

FIGURE = "2026-12-20-181l-cycles-figure"
# Pilot thresholds: check silhouette at half alpha, compare alpha on every
# pixel, and measure tone on the shared opaque region without counting an
# antialiasing edge as a lighting difference.
LIMITS = {
    "half_alpha_iou_min": 0.99,
    "alpha_mae_max": 2.0,
    "opaque_rgb_mae_max": 6.0,
    "opaque_rgb_p99_max": 25,
}


def _matches(cpu, gpu):
    different = {"schema", "device", "png_sha256", "script_sha256"}
    return (
        cpu["schema"] == "molsysviewer.cycles-cpu-still@1"
        and cpu["device"] == "CPU"
        and gpu["schema"] == "molsysviewer.cycles-gpu-still@1"
        and gpu["device"] == "GPU"
        and gpu["gpu"]["backend"] == "OPTIX"
        and gpu["gpu"]["cycles_id"].endswith("_OptiX")
        and gpu["gpu"]["physical"]["pci_address"].rsplit(".", 1)[0] == gpu["gpu"]["pci_slot"]
        and {key: value for key, value in cpu.items() if key not in different}
        == {key: value for key, value in gpu.items() if key not in different | {"gpu"}}
    )


def compare(data, gpu_png, gpu_receipt, *, comparison=None):
    cpu = figure._checked(data, figure.CPU, "181L.png", "render.json")
    bundle = figure._checked(data, FIGURE, "181L-cycles.png", "181L-cycles.msv", "overlay.png")
    archive = read_figure_evidence(bundle / "181L-cycles.png")["observation"]
    reference, accelerated = figure._json(cpu / "render.json"), figure._json(gpu_receipt)
    figure._require(
        archive["render"] == reference and _matches(reference, accelerated),
        "CPU and OptiX do not describe the same 181L render",
    )
    figure._require(
        baseline.digest(cpu / "181L.png") == reference["png_sha256"]
        and baseline.digest(gpu_png) == accelerated["png_sha256"],
        "The producer PNG differs from its receipt",
    )
    left, right = figure._rgba(cpu / "181L.png"), figure._rgba(gpu_png)
    rgb_cpu, rgb_gpu = np.asarray(left, dtype=np.int16), np.asarray(right, dtype=np.int16)
    alpha_cpu, alpha_gpu = rgb_cpu[..., 3], rgb_gpu[..., 3]
    covered_cpu, covered_gpu = alpha_cpu >= 128, alpha_gpu >= 128
    intersection = int(np.count_nonzero(covered_cpu & covered_gpu))
    union = int(np.count_nonzero(covered_cpu | covered_gpu))
    opaque = (alpha_cpu >= 250) & (alpha_gpu >= 250)
    figure._require(union > 0 and opaque.any(), "The matched renders have no common opaque geometry")
    delta = np.abs(rgb_cpu - rgb_gpu)
    tones = delta[opaque, :3]
    metrics = {
        "half_alpha_iou": intersection / union,
        "alpha_mae": float(delta[..., 3].mean()),
        "alpha_changed_pixels": int(np.count_nonzero(delta[..., 3])),
        "opaque_rgb_mae": float(tones.mean()),
        "opaque_rgb_p99": int(np.quantile(tones, 0.99, method="higher")),
        "opaque_pixels_compared": int(np.count_nonzero(opaque)),
        "pixels_with_any_rgba_change": int(np.count_nonzero(np.any(delta, axis=2))),
        "max_abs_rgba_delta": int(delta.max()),
        "cpu_alpha_bounds_px": list(left.getchannel("A").getbbox()),
        "optix_alpha_bounds_px": list(right.getchannel("A").getbbox()),
    }
    overlay = figure._rgba(bundle / "overlay.png")
    figure._require(
        figure._pixels(overlay) == archive["overlay"]["rgba_sha256"], "Changed archived callout and legend layer"
    )
    mat = tuple(archive["comparison"]["background_rgba"])
    cpu_figure = Image.alpha_composite(left, overlay)
    optix_figure = Image.alpha_composite(right, overlay)
    sheet = figure._sheet(
        figure._rgba_after_matting(cpu_figure, mat),
        figure._rgba_after_matting(optix_figure, mat),
        titles=("Cycles CPU", f"Cycles OptiX · {accelerated['gpu']['physical']['name']}"),
    )
    if comparison is not None:
        with comparison.open("xb") as handle:
            sheet.save(handle, format="PNG")
    return {
        "schema": "molsysviewer.181l-cycles-device-comparison@1",
        "device": accelerated["gpu"],
        "source": accelerated["source"],
        "limits": LIMITS,
        "metrics": metrics,
        "passed": (
            metrics["half_alpha_iou"] >= LIMITS["half_alpha_iou_min"]
            and metrics["alpha_mae"] <= LIMITS["alpha_mae_max"]
            and metrics["opaque_rgb_mae"] <= LIMITS["opaque_rgb_mae_max"]
            and metrics["opaque_rgb_p99"] <= LIMITS["opaque_rgb_p99_max"]
        ),
        "cpu_png_sha256": reference["png_sha256"],
        "gpu_png_sha256": accelerated["png_sha256"],
        "compared_overlay_rgba_sha256": archive["overlay"]["rgba_sha256"],
        "sheet_rgba_sha256": figure._pixels(sheet),
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("data", type=Path)
    cli.add_argument("gpu_png", type=Path)
    cli.add_argument("gpu_receipt", type=Path)
    cli.add_argument("--comparison", type=Path)
    args = cli.parse_args()
    measured = compare(args.data, args.gpu_png, args.gpu_receipt, comparison=args.comparison)
    print(json.dumps(measured, sort_keys=True, indent=2))
    if not measured["passed"]:
        raise SystemExit("The matched OptiX still exceeded the comparison limits")
