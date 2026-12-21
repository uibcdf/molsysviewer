"""Isolate the Cycles light rig, then receive the 72-sample HED Movie."""

import argparse
import asyncio
import json
import os
import time
from pathlib import Path

import numpy as np
from devtools.benchmarks.rendering_181l import canonical, digest, write_json
from devtools.benchmarks.rendering_181l_cycles_movie import inspect_video, matte
from devtools.benchmarks.rendering_hed_cycles_movie import require, verified_film
from molsysviewer._private.blender_cycles_still import MOVIE_LIGHTING_PROFILE
from molsysviewer._private.cycles_movie_frame import MOVIE_SIZE, SEQUENCE_IDENTITY_REGION, compose
from PIL import Image, ImageDraw, ImageFont

from molsysviewer import load_session

CONTROL_INDEX = 24
CONTROL_LEVELS = {"reference": {"ambient": 0.6, "diffuse": 0.6}, "adjusted": {"ambient": 0.75, "diffuse": 0.9}}


def prepare_pair(prepared, pair):
    """Use the same packet, camera, meshes and overlays for both light levels."""
    source = prepared / f"{CONTROL_INDEX:02d}"
    packet = json.loads((source / "packet.json").read_bytes())
    pair.mkdir()
    for tag, light in CONTROL_LEVELS.items():
        folder = pair / tag
        folder.mkdir()
        for name in ("geometry.npz", "overlay.png"):
            os.link(source / name, folder / name)
        adjusted = packet | {"movie_sample": packet["movie_sample"] | {"lighting": light}}
        (folder / "packet.json").write_bytes(canonical(adjusted))


def _compare_films(old, new):
    def rgba(path):
        with Image.open(path) as image:
            return np.asarray(image, dtype=np.int16)

    a, b = rgba(old), rgba(new)
    require(np.array_equal(a[:, :, 3], b[:, :, 3]), "The molecular silhouette changed when transferring lighting.")
    mask = a[:, :, 3] > 127
    delta = (b[:, :, :3] - a[:, :, :3])[mask]
    return {"foreground_mean_rgb_delta": float(delta.mean()), "foreground_rgb_mae": float(np.abs(delta).mean())}


async def control(pair, blender, fixed, output):
    output.mkdir()
    executable_hash = digest(blender)
    tasks = {}
    async with asyncio.TaskGroup() as group:
        for tag in CONTROL_LEVELS:
            folder = output / tag
            folder.mkdir()
            tasks[tag] = group.create_task(verified_film(pair / tag, blender, executable_hash, CONTROL_INDEX, folder))
    reference, original, old_receipt, _ = tasks["reference"].result()
    adjusted, changed, new_receipt, _ = tasks["adjusted"].result()
    for packet in (reference, adjusted):
        packet["movie_sample"].pop("lighting")
    require(reference == adjusted, "The matched control changed more than the two lighting inputs.")
    require(old_receipt["camera_world"] == new_receipt["camera_world"], "The camera moved during the matched control.")
    require(
        digest(original) == digest(fixed / f"video/{CONTROL_INDEX:02d}.rgba.png"),
        "The calibration point differs from the fixed-light reference.",
    )
    comparison = _compare_films(original, changed)
    require(comparison["foreground_mean_rgb_delta"] > 1, "The independent light change did not brighten the film.")
    sheet = Image.new("RGB", (980, 414), "#eef2f7")
    text = ImageDraw.Draw(sheet)
    for index, (tag, path) in enumerate((("reference", original), ("adjusted", changed))):
        x = index * 490 + 5
        light = CONTROL_LEVELS[tag]
        text.text(
            (x + 4, 8),
            f"Ambient {light['ambient']:.2f}    Diffuse {light['diffuse']:.2f}",
            font=ImageFont.load_default(19),
            fill="#19324a",
        )
        sheet.paste(matte(path).resize((480, 360), Image.Resampling.LANCZOS), (x, 40))
    sheet.save(output / "lighting-pair.png")
    write_json(
        output / "control.json",
        {
            "same_input_except_lighting": True,
            "same_alpha": True,
            **comparison,
            "reference": old_receipt["lighting"],
            "adjusted": new_receipt["lighting"],
        },
    )
    print(json.dumps(comparison), flush=True)


async def qualify(story, prepared, blender, fixed, output):
    import imageio_ffmpeg

    output.mkdir()
    reference = json.loads((fixed / "video/video.json").read_bytes())
    output_frames = output / "frames"
    output_frames.mkdir()
    timings = []
    started = time.monotonic()

    def progress(row):
        timings.append(row | {"seconds": time.monotonic() - started})
        if row["frames_written"] % 12 == 0:
            print(f"Rendered {row['frames_written']}/72 lit films", flush=True)

    with load_session(story) as view:
        movie = view.movie
        recipe = movie.to_dict()
        movie.configure_prepared_cycles(
            prepared, session_path=story, work_dir=output / "cache", blender_executable=blender, fps=24, workers=2
        )
        profile = movie._studio_owner().cycles[24]
        result = await movie.export_prepared_cycles_async(
            output / "HED-cycles-lighting.mp4", fps=24, on_progress=progress
        )
        require(
            movie.to_dict() == recipe and view.player.index == 0, "Rendering changed the source Movie or structure."
        )
    render_seconds = time.monotonic() - started
    manifest = result["manifest"]
    require(
        manifest["rendering"]["light_rig"] == MOVIE_LIGHTING_PROFILE, "The export did not declare the lighting mapping."
    )
    require(len(timings) == 72 and not any(row["frame_reused"] for row in timings), "Expected a fresh 72-frame render.")

    images, compared = [], []
    for index, (sample, old) in enumerate(zip(manifest["frames"], reference["manifest"]["frames"], strict=True)):
        key = f"{index:02d}"
        packet = json.loads((prepared / key / "packet.json").read_bytes())
        decoded_sample = {name: sample[name] for name in old["sample"]}
        require(
            decoded_sample == old["sample"] and packet["overlay_sha256"] == old["overlay_sha256"],
            f"A scientific sample or overlay changed at frame {index + 1}.",
        )
        raw, receipt = profile.work / f"{key}.png", profile.work / f"{key}.json"
        observation = json.loads(receipt.read_bytes())
        composed = output_frames / f"{key}.png"
        labels = compose(prepared / key / "overlay.png", packet, raw, observation, composed)
        require(labels == old["labels"], f"The projected scientific labels changed at frame {index + 1}.")
        fixed_image = fixed / f"video/{key}.png"
        with Image.open(composed) as new_image, Image.open(fixed_image) as original:
            require(
                new_image.crop((650, 0, 1024, 540)).tobytes() == original.crop((650, 0, 1024, 540)).tobytes(),
                f"The composed scientific panel changed at frame {index + 1}.",
            )
        comparison = _compare_films(fixed / f"video/{key}.rgba.png", raw)
        require(index != 0 or digest(raw) == old["film_sha256"], "The baseline Cycles frame changed.")
        compared.append(
            {
                "index": index,
                "time_ms": sample["time_ms"],
                "coverage": sample["coverage"],
                "lighting": observation["lighting"],
                "raw_sha256": digest(raw),
                "png_sha256": digest(composed),
                **comparison,
            }
        )
        images.append(np.asarray(matte(composed), dtype=np.int16))
    held = [row["foreground_mean_rgb_delta"] for row in compared[12:24]]
    require(
        all(b >= a for a, b in zip(held, held[1:])) and held[-1] > held[0] > 0,
        "The measured film response does not follow the ambient ramp on the held scene.",
    )
    path = Path(result["path"])
    video = await inspect_video(
        imageio_ffmpeg.get_ffmpeg_exe(),
        path,
        profile.sampling,
        images,
        manifest,
        size=MOVIE_SIZE,
        identity_region=SEQUENCE_IDENTITY_REGION,
    )
    require(video["pts_seconds"] == reference["pts_seconds"], "The lighting transfer changed the Movie timestamps.")
    evidence = {
        "video_sha256": digest(path),
        "render_seconds": render_seconds,
        "all_science_and_panels_match": True,
        "progress": timings,
        "frames": compared,
        **video,
    }
    write_json(output / "qualification.json", evidence)
    print(
        json.dumps(
            {
                "outcome": "passed",
                "frames": len(compared),
                "render_seconds": render_seconds,
                "held_foreground_delta": [held[0], held[-1]],
                "video_sha256": evidence["video_sha256"],
            }
        ),
        flush=True,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    for action, names in (
        ("prepare-pair", ("prepared", "pair")),
        ("control", ("pair", "blender", "fixed", "output")),
        ("qualify", ("story", "prepared", "blender", "fixed", "output")),
    ):
        command = commands.add_parser(action)
        for name in names:
            command.add_argument(name, type=Path)
    args = parser.parse_args()
    if args.action == "prepare-pair":
        prepare_pair(args.prepared, args.pair)
    elif args.action == "control":
        asyncio.run(control(args.pair, args.blender, args.fixed, args.output))
    else:
        asyncio.run(qualify(args.story, args.prepared, args.blender, args.fixed, args.output))
