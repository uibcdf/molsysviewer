"""Run the prepared 181L camera track through Movie, Cycles and FFmpeg."""

import argparse
import asyncio
import fcntl
import io
import json
import math
import os
import re
import time
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from devtools.benchmarks.rendering_181l import PUBLICATION, canonical, digest, verified_directory, write_json
from devtools.benchmarks.rendering_181l_cycles_figure import PROJECT, WALL, _checked
from devtools.benchmarks.rendering_181l_scene_package import REFERENCE
from molsysviewer._private.cycles_movie_frame import camera_world
from molsysviewer._private.cycles_worker import WORKER, render_cpu_still
from molsysviewer.viewer._movie_encoder import encoder, run_encoder_probe
from molsysviewer.viewer._movie_export import _FrameSink
from molsysviewer.viewer._movie_sampling import _MovieSampling
from PIL import Image

from molsysviewer import load_session

SIZE = (640, 480)
DURATION = 3000
LAST_KEY = 2500
FPS = 2
ORBIT_DEGREES = 24
SCHEMA = "molsysviewer.benchmark.181l.cycles-movie@1"


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def orbit(pose, degrees):
    """Analytical world-Y reference for this constant-radius camera track."""
    angle = math.radians(degrees)
    c, s = math.cos(angle), math.sin(angle)
    rotation = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    target = np.asarray(pose["target"])
    return {
        "position": (target + rotation @ (pose["position"] - target)).tolist(),
        "target": target.tolist(),
        "up": (rotation @ pose["up"]).tolist(),
    }


def prepare(data, blender, work, samples):
    """Verify the prepared assets, author a Movie and evaluate the recovered recipe."""
    require(type(samples) is int and 1 <= samples <= 4096, "Invalid Cycles Movie sample count")
    source = verified_directory(data, REFERENCE, publication=True) / f"{PUBLICATION}.msv"
    project = _checked(data, PROJECT, "181L.blend", "inspection.json")
    wall = _checked(data, WALL, "primary/geometry/native.json")
    native = json.loads((wall / "primary/geometry/native.json").read_bytes())
    inspection = json.loads((project / "inspection.json").read_bytes())
    project = project / "181L.blend"
    sampling = _MovieSampling(DURATION, FPS)
    session = work / "movie.msv"
    with load_session(source) as view:
        pose = view.export_state()["view"]["camera"]
        require(pose["mode"] == "perspective" and 0 < pose["fov"] < math.pi, "Expected the published perspective")
        view.movie.set_baseline(DURATION, camera=pose)
        view.movie.add_track(
            {
                "tag": "orbit",
                "target": {"domain": "camera"},
                "property": "pose",
                "keys": [{"time_ms": LAST_KEY, "value": orbit(pose, ORBIT_DEGREES)}],
            }
        )
        recipe = view.movie.to_dict()
        if not session.exists():
            view.save_session(session)
    with load_session(session) as reopened:
        reopened.movie.validate()
        require(reopened.movie.to_dict() == recipe, "The authored Movie recipe changed")
        frames = []
        for index in range(sampling.count):
            at = sampling.time_ms(index)
            sample = reopened.movie.evaluate(at)
            analytical = orbit(pose, ORBIT_DEGREES * at / LAST_KEY)
            expected = camera_world(analytical, native["center"], inspection["angstrom_per_unit"])
            got = camera_world(sample["camera"], native["center"], inspection["angstrom_per_unit"])
            require(
                sample["time_ms"] == at == 500 * index
                and sample["structure_index"] == 0
                and not sample.get("appearance")
                and np.allclose(got, expected, atol=1e-12, rtol=0),
                f"Movie sample {index} differs from the independent orbit or source frame",
            )
            frames.append(
                {
                    "index": index,
                    **sample,
                    "camera": sample["camera"] | {"mode": pose["mode"], "fov": pose["fov"]},
                    "expected_camera_world": expected.tolist(),
                }
            )
    require(len({canonical(f["camera"]) for f in frames}) == sampling.count, "The sampled poses must be distinct")
    return (
        project,
        sampling,
        {
            "schema": SCHEMA,
            "source": {
                "pdb_id": "181L",
                "frame": 0,
                "source_frame": 0,
                "session_sha256": digest(source),
                "embedded_input_sha256": inspection["embedded_sha256"],
            },
            "rendering": {
                "engine": "CYCLES",
                "device": "CPU",
                "size_px": list(SIZE),
                "samples": samples,
                "seed": 181,
                "threads": 4,
                "project_sha256": digest(project),
                "executable_sha256": digest(blender),
                "script_sha256": digest(WORKER),
            },
            "sampling": sampling.record(),
            "composition": {"background_srgb": [255, 255, 255], "dom_overlays": "explicitly-excluded"},
            "movie": recipe,
            "frames": frames,
        },
    )


def check_frame(plan, frame, image, observation):
    source = {key: value for key, value in plan["source"].items() if key != "session_sha256"}
    matrix = np.asarray(observation["camera_world"])
    require(
        all(observation[key] == value for key, value in plan["rendering"].items())
        and observation["source"] == source
        and observation["source_session_sha256"] == plan["source"]["session_sha256"]
        and observation["live_camera"] == frame["camera"]
        and observation["film_transparent"] is True
        and matrix.shape == (4, 4)
        and np.allclose(matrix, frame["expected_camera_world"], atol=2e-6, rtol=0)
        and digest(image) == observation["png_sha256"],
        f"Changed Cycles frame, camera or producer input at sample {frame['index']}",
    )
    with Image.open(image) as layer:
        require(layer.format == "PNG" and layer.mode == "RGBA" and layer.size == SIZE, "Invalid Cycles PNG")
        layer.load()
        require(layer.getchannel("A").getextrema() == (0, 255), "Expected a transparent film with an opaque subject")


class MovieInterrupted(Exception):
    def __init__(self, index, pid):
        super().__init__(f"Cancelled the real Blender render at sample {index}")
        self.index, self.pid = index, pid


async def render_frame(plan, project, blender, frame, directory, interrupt):
    position = frame["index"]
    settings = plan["rendering"]
    interrupted_pid = None
    task = asyncio.current_task()

    def stop_when_sampling(pid, line):
        nonlocal interrupted_pid
        if interrupted_pid is None and re.search(r"\bSample [1-9]\d*/", line):
            interrupted_pid = pid
            task.cancel()

    with TemporaryDirectory(dir=directory, prefix=".frame-") as staged:
        base = Path(staged)
        image = base / "frame.png"
        try:
            observation = await render_cpu_still(
                blender,
                project,
                image,
                width=SIZE[0],
                height=SIZE[1],
                samples=settings["samples"],
                seed=settings["seed"],
                threads=settings["threads"],
                live_camera=frame["camera"],
                source_session_sha256=plan["source"]["session_sha256"],
                project_sha256=settings["project_sha256"],
                on_line=stop_when_sampling if interrupt else None,
            )
        except asyncio.CancelledError:
            if interrupted_pid is None:
                raise
            try:
                os.kill(interrupted_pid, 0)
            except ProcessLookupError:
                raise MovieInterrupted(position, interrupted_pid) from None
            raise RuntimeError("The cancelled Blender process is still alive.") from None
        require(not interrupt, "The interruption control did not observe a real Cycles sample")
        check_frame(plan, frame, image, observation)
        receipt = base / "frame.json"
        write_json(receipt, observation)
        stem = directory / f"{position:08d}"
        os.replace(image, stem.with_suffix(".png"))
        os.replace(receipt, stem.with_suffix(".json"))
    return observation


def matte(path):
    with Image.open(path) as layer:
        return Image.alpha_composite(
            Image.new("RGBA", layer.size, (255, 255, 255, 255)), layer.convert("RGBA")
        ).convert("RGB")


async def inspect_video(executable, path, sampling, references, manifest, *, size=SIZE, identity_region=None):
    import imageio_ffmpeg

    meta = await run_encoder_probe(executable, ["-v", "error", "-i", str(path), "-f", "ffmetadata", "-"], 15)
    value = next(line.split("=", 1)[1] for line in meta.decode().splitlines() if line.startswith("comment="))
    require(json.loads(re.sub(r"\\(.)", r"\1", value)) == manifest, "Encoded video has a different Movie manifest")
    framehash = await run_encoder_probe(
        executable,
        [
            "-v",
            "error",
            "-threads",
            "1",
            "-i",
            str(path),
            "-map",
            "0:v:0",
            "-threads",
            "1",
            "-fps_mode",
            "passthrough",
            "-f",
            "framehash",
            "-",
        ],
        15,
    )
    rows = framehash.decode().splitlines()
    time_base = Fraction(next(row.split()[-1] for row in rows if row.startswith("#tb 0:")))
    pts = [int(row.split(",")[2]) * time_base for row in rows if row and not row.startswith("#")]
    require(
        pts == [Fraction(i, 1) / sampling.rate for i in range(sampling.count)], "Unexpected decoded frame timestamps"
    )

    with_frames = imageio_ffmpeg.read_frames(str(path), input_params=["-threads", "1"], output_params=["-threads", "1"])
    try:
        metadata = next(with_frames)
        scores, full = [], []
        candidates = references if identity_region is None else [ref[identity_region] for ref in references]
        for index, blob in enumerate(with_frames):
            require(index < len(references), "Unexpected additional decoded Movie frame.")
            decoded = np.frombuffer(blob, dtype=np.uint8).reshape(size[1], size[0], 3).astype(np.int16)
            sample = decoded if identity_region is None else decoded[identity_region]
            scores.append([float(np.abs(sample - ref).mean()) for ref in candidates])
            full.append(
                scores[-1][index] if identity_region is None else float(np.abs(decoded - references[index]).mean())
            )
    finally:
        with_frames.close()
    require(
        metadata["size"] == size
        and metadata["fps"] == float(sampling.rate)
        and abs(metadata["duration"] - float(Fraction(sampling.count, 1) / sampling.rate)) <= 0.01
        and len(scores) == sampling.count
        and all(np.argmin(row) == index and full[index] <= 4 for index, row in enumerate(scores)),
        "Decoded frames differ in dimensions, order, duration or image content",
    )
    result = {"metadata": metadata, "pts_seconds": [str(x) for x in pts]}
    if identity_region is None:
        return result | {"rgb_mae_by_reference": scores}
    return result | {"identity_rgb_mae_by_reference": scores, "rgb_mae_by_index": full}


async def encode(
    work, plan, sampling, images, observations, *, size=SIZE, filename="181L-cycles.mp4", identity_region=None
):
    executable, encoder_record = await encoder("mp4", 15, "h264")
    manifest = {**plan, "encoder": encoder_record, "rgba_sha256": [item["png_sha256"] for item in observations]}
    references = [np.asarray(matte(image), dtype=np.int16) for image in images]
    video = work / filename
    with TemporaryDirectory(dir=work, prefix=".encoder-") as directory:
        sink = _FrameSink(Path(directory), "mp4", *size, sampling, manifest, executable)
        try:
            await sink.open(15)
            if not video.exists():
                for index, image in enumerate(images):
                    rgb_png = io.BytesIO()
                    matte(image).save(rgb_png, format="PNG")
                    await sink.append(rgb_png.getvalue(), index, 15)
                await sink.finish(15)
                observed = await inspect_video(
                    executable, sink.path, sampling, references, manifest, size=size, identity_region=identity_region
                )
                os.link(sink.path, video)
            else:
                observed = await inspect_video(
                    executable, video, sampling, references, manifest, size=size, identity_region=identity_region
                )
        finally:
            await sink.close()
    write_json(work / "video.json", {"manifest": manifest, "video_sha256": digest(video), **observed})


async def run(data, blender, work, samples, interrupt_at):
    work.mkdir(exist_ok=True)
    owner = os.open(work, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fcntl.flock(owner, fcntl.LOCK_EX | fcntl.LOCK_NB)
        await run_locked(data, blender, work, samples, interrupt_at)
    finally:
        os.close(owner)


async def run_locked(data, blender, work, samples, interrupt_at):
    start = time.monotonic()
    project, sampling, plan = prepare(data, blender, work, samples)
    stored = work / "plan.json"
    if stored.exists():
        require(stored.read_bytes() == canonical(plan), "Movie render plan changed; use a new output directory.")
    else:
        with TemporaryDirectory(dir=work) as tmp:
            staged = Path(tmp) / "plan.json"
            staged.write_bytes(canonical(plan))
            os.link(staged, stored)
    directory = work / "frames"
    directory.mkdir(exist_ok=True)
    images, observations, ledger = [], [], []
    for frame in plan["frames"]:
        index = frame["index"]
        stem = directory / f"{index:08d}"
        image, receipt = stem.with_suffix(".png"), stem.with_suffix(".json")
        started = time.monotonic()
        status = "reused"
        try:
            observation = json.loads(receipt.read_bytes())
            check_frame(plan, frame, image, observation)
        except (OSError, TypeError, KeyError, ValueError):
            status = "replaced-invalid" if image.exists() or receipt.exists() else "rendered"
            try:
                observation = await render_frame(plan, project, blender, frame, directory, index == interrupt_at)
            except MovieInterrupted as stop:
                print(json.dumps({"outcome": "cancelled", "frame": stop.index, "pid": stop.pid, "earlier": ledger}))
                raise
        ledger.append({"frame": index, "status": status, "seconds": time.monotonic() - started})
        images.append(image)
        observations.append(observation)
    encoding = time.monotonic()
    await encode(work, plan, sampling, images, observations)
    print(
        json.dumps(
            {
                "outcome": "passed",
                "frames": ledger,
                "encoding_seconds": time.monotonic() - encoding,
                "total_seconds": time.monotonic() - start,
            }
        )
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("data", "blender", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--samples", type=int, default=24)
    parser.add_argument("--interrupt-at", type=int, choices=range(6))
    args = parser.parse_args()
    try:
        asyncio.run(run(args.data, args.blender.resolve(strict=True), args.output, args.samples, args.interrupt_at))
    except MovieInterrupted:
        parser.exit(75)
