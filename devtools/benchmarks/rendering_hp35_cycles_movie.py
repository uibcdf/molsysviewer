"""Render and resume the 14 verified HP35 Movie samples in Blender Cycles."""

import argparse
import asyncio
import fcntl
import json
import os
import re
import shutil
import time
from pathlib import Path
from tempfile import TemporaryDirectory

import imageio_ffmpeg
from devtools.benchmarks.rendering_181l import canonical, digest, write_json
from devtools.benchmarks.rendering_181l_cycles_movie import MovieInterrupted, encode
from devtools.benchmarks.rendering_hp35_cycles import (
    BLENDER_SHA256,
    BUILDER,
    WORKER,
    render_sample,
    validate_transfers,
    verify_frame,
)
from molsysviewer.viewer._movie_sampling import _MovieSampling

SIZE = (640, 480)
SCHEMA = "molsysviewer.benchmark.hp35.cycles-movie@1"


def movie_plan(native, movie, blender, samples):
    transferred, video, captures = validate_transfers(native, movie)
    native_samples = transferred["samples"]
    manifest = video["manifest"]
    rate = manifest["sampling"]["fps"]
    sampling = _MovieSampling(manifest["sampling"]["duration_ms"], f"{rate['numerator']}/{rate['denominator']}")
    assert manifest["sampling"] == sampling.record()
    assert len(native_samples) == len(video["progress"]) == len(captures) == sampling.count == 14
    assert digest(blender) == BLENDER_SHA256
    encoder_sha256 = manifest["encoder"]["executable_sha256"]
    assert digest(Path(imageio_ffmpeg.get_ffmpeg_exe()).resolve(strict=True)) == encoder_sha256
    frames = []
    for index, (sample, progress) in enumerate(zip(native_samples, video["progress"], strict=True)):
        assert index == sample["sample_index"] == progress["frame_index"]
        assert sample["time_ms"] == progress["time_ms"] == sampling.time_ms(index)
        assert sample["file"] == f"sample-{int(sample['time_ms'])}.glb"
        assert digest(native / sample["file"]) == sample["geometry_sha256"]
        assert tuple(sample["geometry"]["size_px"]) == SIZE
        witness = sample["native"]
        frames.append(
            {
                "index": index,
                "time_ms": sample["time_ms"],
                "structure_index": witness["frame"],
                "geometry_sha256": sample["geometry_sha256"],
                "camera": sample["geometry"]["camera"],
                "plane": {
                    "point_angstrom": witness["planes"][0]["position"],
                    "normal": witness["planes"][0]["normal"],
                    "retained_side": "negative",
                },
            }
        )
    return (
        sampling,
        native_samples,
        captures,
        {
            "schema": SCHEMA,
            "sampling": sampling.record(),
            "resolution": list(SIZE),
            "recipe": manifest["recipe"],
            "source": {
                "session_sha256": transferred["session_sha256"],
                "bundle_sha256": transferred["runtime_sha256"],
                "molstar_mp4_sha256": video["video_sha256"],
                "native_transfer_sha256": digest(native / "native-cycles-inputs.json"),
            },
            "rendering": {
                "engine": "CYCLES",
                "device": "CPU",
                "samples": samples,
                "threads": 4,
                "seed": 181,
                "executable_sha256": BLENDER_SHA256,
                "worker_sha256": digest(WORKER),
                "builder_sha256": digest(BUILDER),
                "builder_helpers_sha256": digest(BUILDER.with_name("blender_181l_project.py")),
                "receiver_sha256": digest(Path(__file__).with_name("rendering_hp35_cycles.py")),
                "encoder_sha256": encoder_sha256,
            },
            "frames": frames,
        },
    )


def read_frame(folder, frame, plan_sha256, rendering):
    receipt = json.loads((folder / "observation.json").read_bytes())
    packet_file = folder / "scene.json"
    packet = json.loads(packet_file.read_bytes())
    assert receipt["plan_sha256"] == plan_sha256 and receipt["scene_sha256"] == digest(packet_file)
    for key in ("time_ms", "structure_index", "plane", "camera"):
        assert frame[key] == packet[key]
    assert frame["geometry_sha256"] == packet["glb_sha256"]
    still = receipt["render"]
    for key in ("engine", "device", "executable_sha256", "samples", "threads", "seed"):
        assert still[key] == rendering[key]
    assert still["script_sha256"] == rendering["worker_sha256"]
    assert verify_frame(packet, receipt, folder / "cycles.png") == receipt["foreground_pixels"]
    return receipt


async def render_frame(folder, frame, sample, capture, native, blender, plan_sha256, rendering, interrupt):
    interrupted_pid = None
    task = asyncio.current_task()

    def stop_when_sampling(pid, line):
        nonlocal interrupted_pid
        if interrupted_pid is None and re.search(r"\bSample [1-9]\d*/", line):
            interrupted_pid = pid
            task.cancel()

    with TemporaryDirectory(dir=folder.parent, prefix=".frame-") as staging:
        prepared = Path(staging) / "sample"
        prepared.mkdir()
        try:
            receipt = await render_sample(
                prepared,
                native,
                sample,
                capture["native"],
                blender,
                samples=rendering["samples"],
                on_line=stop_when_sampling if interrupt else None,
            )
        except asyncio.CancelledError:
            if interrupted_pid is None:
                raise
            try:
                os.kill(interrupted_pid, 0)
            except ProcessLookupError:
                raise MovieInterrupted(frame["index"], interrupted_pid) from None
            raise RuntimeError("The cancelled Blender process is still alive.") from None
        if interrupt:
            raise RuntimeError("No real Cycles sample was observed for interruption.")
        receipt.update(plan_sha256=plan_sha256, scene_sha256=digest(prepared / "scene.json"))
        write_json(prepared / "observation.json", receipt)
        read_frame(prepared, frame, plan_sha256, rendering)
        for name in ("sample.blend", "builder.log", "blender-geometry.json", "geometry.npz"):
            (prepared / name).unlink()
        if (prepared / "profile").exists():
            shutil.rmtree(prepared / "profile")
        if folder.exists():
            # A validated replacement is ready before removing any invalid contents.
            os.rename(folder, Path(staging) / "superseded")
        os.rename(prepared, folder)
    return receipt


async def run_locked(native, movie, blender, output, samples, interrupt_at):
    started = time.monotonic()
    sampling, native_samples, captures, plan = movie_plan(native, movie, blender, samples)
    if interrupt_at is not None and not 0 <= interrupt_at < sampling.count:
        raise ValueError("The interruption sample is outside the Movie.")
    recipe = output / "plan.json"
    if recipe.exists():
        if canonical(json.loads(recipe.read_bytes())) != canonical(plan):
            raise ValueError("Movie render plan changed; use a new output directory.")
    else:
        with TemporaryDirectory(dir=output, prefix=".plan-") as staging:
            staged = Path(staging) / recipe.name
            write_json(staged, plan)
            os.link(staged, recipe)
    plan_sha256 = digest(recipe)
    directory = output / "frames"
    directory.mkdir(exist_ok=True)
    images, observations, ledger = [], [], []
    for frame, sample, capture in zip(plan["frames"], native_samples, captures, strict=True):
        index = frame["index"]
        folder = directory / f"{index:08d}"
        begin = time.monotonic()
        status = "reused"
        try:
            result = read_frame(folder, frame, plan_sha256, plan["rendering"])
        except (OSError, ValueError, TypeError, KeyError, AssertionError):
            status = "replaced-invalid" if folder.exists() else "rendered"
            try:
                result = await render_frame(
                    folder,
                    frame,
                    sample,
                    capture,
                    native,
                    blender,
                    plan_sha256,
                    plan["rendering"],
                    index == interrupt_at,
                )
            except MovieInterrupted as stop:
                print(
                    json.dumps(
                        {"outcome": "cancelled", "sample": stop.index, "retired_pid": stop.pid, "frames": ledger}
                    )
                )
                raise
        else:
            if index == interrupt_at:
                raise ValueError("Select an unfinished sample for the interruption control.")
        ledger.append({"frame": index, "status": status, "seconds": time.monotonic() - begin})
        images.append(folder / "cycles.png")
        observations.append(result)
    assert len({item["render"]["png_sha256"] for item in observations}) == sampling.count
    await encode(
        output, plan, sampling, images, [item["render"] for item in observations], size=SIZE, filename="hp35-cycles.mp4"
    )
    print(json.dumps({"outcome": "passed", "frames": ledger, "total_seconds": time.monotonic() - started}))


async def run(native, movie, blender, output, samples, interrupt_at):
    if not 1 <= samples <= 4096:
        raise ValueError("Expected 1–4096 Cycles samples per image.")
    output.mkdir(exist_ok=True)
    owner = os.open(output, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fcntl.flock(owner, fcntl.LOCK_EX | fcntl.LOCK_NB)
        await run_locked(native, movie, blender, output, samples, interrupt_at)
    finally:
        os.close(owner)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("native", "movie", "blender", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--samples", type=int, default=16)
    parser.add_argument("--interrupt-at", type=int)
    args = parser.parse_args()
    try:
        asyncio.run(
            run(
                args.native.resolve(),
                args.movie.resolve(),
                args.blender.resolve(strict=True),
                args.output.resolve(),
                args.samples,
                args.interrupt_at,
            )
        )
    except MovieInterrupted:
        parser.exit(75)
