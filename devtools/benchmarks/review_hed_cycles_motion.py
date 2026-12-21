"""Measure held frames and a matched OIDN control for the 24 fps HED Movie."""

import argparse
import asyncio
import json
import time
from pathlib import Path

import numpy as np
from devtools.benchmarks.rendering_181l import digest, write_json
from devtools.benchmarks.rendering_181l_cycles_movie import matte
from devtools.benchmarks.rendering_hed_cycles_movie import require, verified_film
from molsysviewer._private.cycles_movie_frame import checked_render
from PIL import Image, ImageDraw, ImageFont

CONTROL = range(26, 32)
HOLD_RANGES = (range(12, 24), range(60, 72))


def _producer(folder, packet, index, movie, executable_hash):
    raw, receipt = (movie / f"{index:02d}{suffix}" for suffix in (".rgba.png", ".render.json"))
    checked_render(
        packet,
        raw,
        json.loads(receipt.read_bytes()),
        packet_hash=digest(folder / "packet.json"),
        project_hash=digest(folder / "scene.blend"),
        executable_hash=executable_hash,
    )
    return raw


def _comparison(raw, denoised, reference, previous):
    frames = [np.asarray(matte(image), dtype=np.int16) for image in (raw, denoised, reference)]
    with Image.open(reference) as image:
        mask = np.asarray(image.getchannel("A")) > 127
    signed = [candidate - frames[2] for candidate in frames[:2]]
    error = [float(np.abs(delta[mask]).mean()) for delta in signed]
    variation = None
    if previous is not None:
        old_signed, old_mask = previous
        shared = mask & old_mask
        variation = [
            float(np.abs(now[shared] - old[shared]).mean()) for now, old in zip(signed, old_signed, strict=True)
        ]
    return {"mae": error, "adjacent_residual_mae": variation}, (signed, mask)


def make_sheets(movie, output, variants):
    font = ImageFont.load_default(17)
    moments = (0, 11, 23, 35, 36, 47, 48, 59, 60, 71)
    thumbs = Image.new("RGB", (800, 1250), "#eef2f7")
    for cell, index in enumerate(moments):
        with Image.open(movie / f"{index:02d}.png") as frame:
            thumbs.paste(
                frame.convert("RGB").resize((392, 221), Image.Resampling.LANCZOS),
                (4 + 400 * (cell % 2), 4 + 250 * (cell // 2)),
            )
        ImageDraw.Draw(thumbs).text(
            (12 + 400 * (cell % 2), 230 + 250 * (cell // 2)),
            f"Frame {index + 1:02d} / 72  ·  {index * 1000 / 24:08.3f} ms",
            fill="#1b2f48",
            font=font,
        )
    thumbs.save(output / "timeline.png")

    sheet = Image.new("RGB", (900, 508), "#eef2f7")
    text = ImageDraw.Draw(sheet)
    for column, title in enumerate(("24 samples", "24 samples with OIDN", "96-sample reference")):
        text.text((12 + 300 * column, 9), title, fill="#1b2f48", font=font)
    for row, index in enumerate((26, 31)):
        for column, path in enumerate(variants[index]):
            image = matte(path).crop((150, 20, 540, 335)).resize((284, 230), Image.Resampling.LANCZOS)
            sheet.paste(image, (8 + column * 300, 30 + row * 238))
    sheet.save(output / "denoising.png")


async def run(prepared, blender, movie, output):
    video = json.loads((movie / "video.json").read_bytes())
    require(video["metadata"]["fps"] == 24 and len(video["pts_seconds"]) == 72, "Select the verified 24 fps sequence.")
    output.mkdir()
    denoised, reference = output / "denoised24", output / "raw96"
    denoised.mkdir()
    reference.mkdir()
    executable_hash = digest(blender)
    started = time.monotonic()
    hold = []
    for interval in HOLD_RANGES:
        frames = [video["manifest"]["frames"][index] for index in interval]
        hashes = {item["film_sha256"] for item in frames}
        require(
            len(hashes) == 1, f"A held Cycles image changed between frames {interval.start} and {interval.stop - 1}."
        )
        hold.append({"first_index": interval.start, "last_index": interval.stop - 1, "film_sha256": hashes.pop()})

    rows, previous, variants = [], None, {}
    for index in CONTROL:
        folder = prepared / f"{index:02d}"
        async with asyncio.TaskGroup() as group:
            smooth = group.create_task(verified_film(folder, blender, executable_hash, index, denoised, denoise=True))
            baseline = group.create_task(verified_film(folder, blender, executable_hash, index, reference, samples=96))
        packet, smooth_path, _, smooth_run = smooth.result()
        _, ref_path, _, ref_run = baseline.result()
        direct = _producer(folder, packet, index, movie, executable_hash)
        require(
            digest(direct) == video["manifest"]["frames"][index]["film_sha256"],
            "The raw control differs from the qualified film.",
        )
        variants[index] = (direct, smooth_path, ref_path)
        metrics, previous = _comparison(*variants[index], previous)
        rows.append({"index": index, **metrics, "seconds": [smooth_run["seconds"], ref_run["seconds"]]})

    summary = {
        "input_video_sha256": digest(movie / "HED-cycles.mp4"),
        "comparison_order": ["24-sample raw", "24-sample OIDN"],
        "reference": "96-sample raw, same camera, geometry and seed",
        "mask": "reference alpha above 127, intersected across both frames for adjacent residuals",
        "held": hold,
        "rows": rows,
        "mean_mae": np.mean([row["mae"] for row in rows], axis=0).tolist(),
        "mean_adjacent_residual_mae": np.mean([row["adjacent_residual_mae"] for row in rows[1:]], axis=0).tolist(),
        "seconds": time.monotonic() - started,
    }
    make_sheets(movie, output, variants)
    write_json(output / "motion.json", summary)
    print(json.dumps(summary))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("prepared", "blender", "movie", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    asyncio.run(run(args.prepared, args.blender.resolve(strict=True), args.movie, args.output))
