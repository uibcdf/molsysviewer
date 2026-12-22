"""Compare lighting with fixed HP35 cartoon geometry, cut and camera."""

import argparse
import asyncio
import json
import shutil
import time
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from devtools.benchmarks.rendering_181l import digest, write_json
from devtools.benchmarks.rendering_hp35_cycles import BLENDER_SHA256
from devtools.benchmarks.rendering_hp35_cycles import run as prepare_reference
from molsysviewer._private.blender_cycles_still import AMBIENT_COLOR, AMBIENT_STRENGTH, LIGHTS, movie_lighting
from molsysviewer._private.cycles_worker import WORKER, _read_result, _run
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

DRIVER = Path(__file__).with_name("blender_hp35_lighting.py").resolve()
TIMES = (0, 3500, 6500)
BACKGROUNDS = {"white": "#ffffff", "navy": "#132239"}
PROFILE_NAMES = {"reference": "Reference", "brighter": "Brighter", "soft-fill": "Soft fill"}


def rigs():
    ambient, energies = movie_lighting({"ambient": 0.75, "diffuse": 0.9})
    return {
        "reference": {"ambient_strength": AMBIENT_STRENGTH, "sun_rig_camera_space": LIGHTS},
        "brighter": {
            "ambient_strength": ambient,
            "sun_rig_camera_space": [
                (name, direction, energy, angle)
                for (name, direction, _, angle), energy in zip(LIGHTS, energies, strict=True)
            ],
        },
        "soft-fill": {
            "ambient_strength": 0.70,
            "sun_rig_camera_space": [
                (name, direction, energy, angle)
                for (name, direction, _, _), energy, angle in zip(
                    LIGHTS, (1.45, 1.35, 1.10), (0.55, 0.58, 0.42), strict=True
                )
            ],
        },
    }


def verify_rig(expected, applied):
    np.testing.assert_allclose(applied["ambient_linear"], AMBIENT_COLOR, atol=1e-6, rtol=0)
    np.testing.assert_allclose(applied["ambient_strength"], expected["ambient_strength"], atol=1e-6, rtol=0)
    for received, requested in zip(applied["sun_rig_camera_space"], expected["sun_rig_camera_space"], strict=True):
        assert received[0] == requested[0]
        axis = np.asarray(requested[1])
        np.testing.assert_allclose(received[1], axis / np.linalg.norm(axis), atol=2e-6, rtol=0)
        np.testing.assert_allclose(received[2:], requested[2:], atol=1e-6, rtol=0)


async def render_variant(blender, project, image, reference, rig):
    requested = {key: reference[key] for key in ("size_px", "samples", "threads", "seed", "denoise")}
    started = time.monotonic()
    with TemporaryDirectory(dir=image.parent, prefix=".cycles-") as staging:
        work = Path(staging)
        staged = work / "sample.blend"
        shutil.copyfile(project, staged)
        write_json(work / "request.json", requested | {"gpu": None})
        write_json(work / "rig.json", rig)
        await _run(
            [
                str(blender),
                "--background",
                "--factory-startup",
                "--disable-autoexec",
                "--offline-mode",
                "--threads",
                str(requested["threads"]),
                "--python-exit-code",
                "71",
                str(staged),
                "--python",
                str(DRIVER),
                "--",
                str(work),
                str(WORKER),
            ],
            work,
            120,
            None,
            None,
        )
        receipt = _read_result(work, requested)
        shutil.copyfile(work / "still.png", image)
    verify_rig(rig, receipt["applied_rig"])
    assert receipt["color"] == reference["color"]
    np.testing.assert_array_equal(receipt["camera_world"], reference["camera_world"])
    return receipt | {"seconds": time.monotonic() - started, "project_sha256": digest(project)}


def luma(rgb):
    srgb = np.asarray(rgb, dtype=np.float64) / 255
    linear = np.where(srgb <= 0.04045, srgb / 12.92, ((srgb + 0.055) / 1.055) ** 2.4)
    return linear @ [0.2126, 0.7152, 0.0722]


def measure(image):
    opaque = image.getchannel("A").point(lambda alpha: 255 if alpha == 255 else 0)
    solid = np.asarray(opaque) > 0
    edge = solid & (np.asarray(opaque.filter(ImageFilter.MinFilter(3))) == 0)
    values = luma(np.asarray(image)[:, :, :3])
    result = {
        "opaque_px": int(solid.sum()),
        "opaque_edge_px": int(edge.sum()),
        "foreground_luminance_p10": float(np.quantile(values[solid], 0.10)),
        "foreground_luminance_median": float(np.median(values[solid])),
    }
    for name, color in BACKGROUNDS.items():
        background = luma(Image.new("RGB", (1, 1), color).getpixel((0, 0)))
        ratios = (np.maximum(values[edge], background) + 0.05) / (np.minimum(values[edge], background) + 0.05)
        result[f"{name}_edge_contrast_p10"] = float(np.quantile(ratios, 0.10))
    return result


def comparison_sheet(images, target, background, crop, *, greyscale=False):
    cell_w, margin = 432, 16
    left, top, right, bottom = crop
    cell_h = round(cell_w * (bottom - top) / (right - left))
    width, height = 3 * cell_w + 4 * margin, 3 * (cell_h + 26) + 3 * margin
    sheet = Image.new("RGB", (width, height), "#edf0f4")
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default(size=17)
    for row, profile in enumerate(PROFILE_NAMES):
        for column, sample in enumerate(TIMES):
            detail = images[profile, sample].crop(crop)
            image = Image.alpha_composite(Image.new("RGBA", detail.size, background), detail)
            if greyscale:
                image = ImageOps.grayscale(image)
            x, y = margin + column * (cell_w + margin), margin + row * (cell_h + 26)
            draw.text((x, y), f"{PROFILE_NAMES[profile]}  /  {sample / 1000:g} s", fill="#243247", font=font)
            sheet.paste(image.resize((cell_w, cell_h), Image.Resampling.LANCZOS), (x, y + 23))
    sheet.save(target)


async def run(prototype, movie, blender, output):
    assert digest(blender) == BLENDER_SHA256
    video = json.loads((movie / "video.json").read_text())
    output.mkdir()
    images, results = {}, []
    profiles = rigs()
    with TemporaryDirectory(dir=output, prefix=".reference-") as staging:
        geometry = Path(staging) / "prepared"
        await prepare_reference(prototype / "native", prototype, blender, geometry)
        baseline = json.loads((geometry / "cycles-observations.json").read_text())["samples"]
        for time_ms, reference in zip(TIMES, baseline, strict=True):
            assert reference["time_ms"] == time_ms
            sample = geometry / f"sample-{time_ms}"
            source = sample / "cycles.png"
            index = time_ms // 500
            assert digest(source) == video["manifest"]["rgba_sha256"][index]
            with Image.open(source) as png:
                images["reference", time_ms] = png.copy()
            results.append(
                {
                    "time_ms": time_ms,
                    "profile": "reference",
                    "metrics": measure(images["reference", time_ms]),
                    "render": reference["render"] | {"seconds": reference["render_seconds"]},
                }
            )
            for name in ("brighter", "soft-fill"):
                image = output / f"{name}-{time_ms}.png"
                receipt = await render_variant(
                    blender, sample / "sample.blend", image, reference["render"], profiles[name]
                )
                with Image.open(image) as png:
                    assert png.mode == "RGBA" and png.size == images["reference", time_ms].size
                    np.testing.assert_array_equal(png.getchannel("A"), images["reference", time_ms].getchannel("A"))
                    assert digest(image) != digest(source)
                    images[name, time_ms] = png.copy()
                results.append(
                    {"time_ms": time_ms, "profile": name, "metrics": measure(images[name, time_ms]), "render": receipt}
                )
    # Share one crop across the entire comparison so framing cannot favor a rig.
    bounds = [images["reference", sample].getchannel("A").getbbox() for sample in TIMES]
    width, height = images["reference", TIMES[0]].size
    crop = [
        max(0, min(box[0] for box in bounds) - 12),
        max(0, min(box[1] for box in bounds) - 12),
        min(width, max(box[2] for box in bounds) + 12),
        min(height, max(box[3] for box in bounds) + 12),
    ]
    for name, background in BACKGROUNDS.items():
        comparison_sheet(images, output / f"{name}.png", background, crop)
    comparison_sheet(images, output / "greyscale.png", BACKGROUNDS["white"], crop, greyscale=True)
    write_json(
        output / "lighting.json",
        {
            "source_session_sha256": video["manifest"]["source"]["session_sha256"],
            "source_movie_sha256": video["video_sha256"],
            "blender_sha256": BLENDER_SHA256,
            "worker_sha256": digest(WORKER),
            "driver_sha256": digest(DRIVER),
            "backgrounds": BACKGROUNDS,
            "comparison_crop_px": crop,
            "profiles": profiles,
            "results": results,
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("prototype", "movie", "blender", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    asyncio.run(
        run(args.prototype.resolve(), args.movie.resolve(), args.blender.resolve(strict=True), args.output.resolve())
    )
