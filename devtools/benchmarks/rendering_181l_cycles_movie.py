"""Run prepared 181L camera and optional section motion through Cycles and FFmpeg."""

import argparse
import asyncio
import fcntl
import io
import json
import math
import os
import re
import time
from copy import deepcopy
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from devtools.benchmarks.rendering_181l import PUBLICATION, canonical, digest, verified_directory, write_json
from devtools.benchmarks.rendering_181l_cycles_figure import PACKAGE, PROJECT, WALL, _checked, _overlay
from devtools.benchmarks.rendering_181l_scene_package import REFERENCE, verify_against_reference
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
CUT_OFFSETS = (-4.0, 6.0)
CUT_ROTATION = 18.0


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


def rotate_normal(normal, degrees):
    """Analytical great-circle reference in a fixed plane through the baseline normal."""
    normal = np.asarray(normal)
    axis = np.eye(3)[np.argmin(np.abs(normal))]
    tangent = axis - np.dot(axis, normal) * normal
    tangent /= np.linalg.norm(tangent)
    angle = math.radians(degrees)
    return (math.cos(angle) * normal + math.sin(angle) * tangent).tolist()


def project_anchors(labels, camera):
    """Project the frozen atom centroids from the evaluated camera in source Å."""
    forward = np.subtract(camera["target"], camera["position"], dtype=float)
    forward /= np.linalg.norm(forward)
    right = np.cross(forward, camera["up"])
    right /= np.linalg.norm(right)
    up = np.cross(right, forward)
    displacement = np.array([label["anchor_point"] for label in labels]) - camera["position"]
    depth = displacement @ forward
    focal = SIZE[1] / (2 * math.tan(camera["fov"] / 2))
    require(np.all(depth > 0), "A label behind the evaluated camera cannot be projected")
    return np.c_[
        SIZE[0] / 2 + focal * (displacement @ right) / depth, SIZE[1] / 2 - focal * (displacement @ up) / depth
    ]


def prepare(data, blender, work, samples, *, animate_section=False, rotate_section=False):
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
    section_plan = None
    if animate_section or rotate_section:
        package = _checked(data, PACKAGE, "181L-scene.zip") / "181L-scene.zip"
        frozen = verify_against_reference(data, package)
        baseline = frozen.scene["structure"]["section"]
        follow = _checked(data, "2026-12-21-rendering-followup", "181L-proof/refinement.json")
        approved = json.loads((follow / "181L-proof/refinement.json").read_bytes())["final"]
        section_plan = {
            "section": baseline,
            "keys": [
                {"time_ms": 0, "offset_angstrom": CUT_OFFSETS[0]},
                {"time_ms": LAST_KEY, "offset_angstrom": CUT_OFFSETS[1]},
            ],
            "wall": approved["section_geometry"]["wall"],
            "labels": frozen.scene["labels"],
            "composition": frozen.observation["composition"],
            "legend": frozen.observation["scene"]["legend"],
            "annotation": frozen.observation["scene"]["annotation"],
            "portable_scene_sha256": digest(package),
        }
        if rotate_section:
            section_plan["normal_rotation_degrees"] = CUT_ROTATION
    with load_session(source) as view:
        state = view.export_state()
        pose = state["view"]["camera"]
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
        if section_plan is not None:
            section = section_plan["section"]
            normal = np.asarray(section["normal"])
            baseline = next(row for row in state["sections"] if row["tag"] == section["id"])
            require(
                np.isclose(np.linalg.norm(normal), 1)
                and np.allclose(np.multiply(baseline["point"], 10), section["point"], atol=1e-12, rtol=0)
                and np.allclose(baseline["normal"], normal, atol=1e-12, rtol=0)
                and not baseline.get("hidden", False)
                and baseline.get("invert", False) == (section["retained_side"] == "nonnegative"),
                "The Movie section differs from the portable scene",
            )
            view.movie.add_track(
                {
                    "tag": "structural-cut",
                    "target": {"domain": "section", "tag": baseline["tag"]},
                    "property": "point",
                    "keys": [
                        {
                            "time_ms": key["time_ms"],
                            "value": ((section["point"] + key["offset_angstrom"] * normal) / 10).tolist(),
                        }
                        for key in section_plan["keys"]
                    ],
                }
            )
            if rotate_section:
                view.movie.add_track(
                    {
                        "tag": "structural-normal",
                        "target": {"domain": "section", "tag": baseline["tag"]},
                        "property": "normal",
                        "keys": [{"time_ms": LAST_KEY, "value": rotate_normal(normal, CUT_ROTATION)}],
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
                and len(sample.get("appearance", [])) == int(section_plan is not None) + int(rotate_section)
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
            if section_plan is not None:
                [first, last] = section_plan["keys"]
                offset = first["offset_angstrom"] + at / last["time_ms"] * (
                    last["offset_angstrom"] - first["offset_angstrom"]
                )
                section = section_plan["section"]
                tracks = {(row["domain"], row["tag"], row["property"]): row["value"] for row in sample["appearance"]}
                point = np.multiply(tracks["section", section["id"], "point"], 10)
                require(
                    np.allclose(point, section["point"] + offset * np.asarray(section["normal"]), atol=1e-12, rtol=0),
                    "The evaluated Movie section differs from the independent translated plane",
                )
                normal = section["normal"]
                if rotate_section:
                    normal = tracks["section", section["id"], "normal"]
                    np.testing.assert_allclose(
                        normal,
                        rotate_normal(section["normal"], CUT_ROTATION * at / LAST_KEY),
                        atol=1e-12,
                        rtol=0,
                    )
                frames[-1].update(
                    offset_angstrom=offset,
                    live_sections=[
                        {
                            "tag": section["id"],
                            "point_angstrom": point.tolist(),
                            "normal": normal,
                            "hidden": False,
                            "invert": section["retained_side"] == "nonnegative",
                        }
                    ],
                    anchors_px=project_anchors(section_plan["labels"], frames[-1]["camera"]).tolist(),
                )
    require(len({canonical(f["camera"]) for f in frames}) == sampling.count, "The sampled poses must be distinct")
    return (
        project,
        sampling,
        {
            "schema": "molsysviewer.benchmark.181l.cycles-section-movie@1" if section_plan else SCHEMA,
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
            **({"section_sequence": section_plan} if section_plan else {}),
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
        and digest(film_path(image) if "live_sections" in frame else image) == observation["png_sha256"],
        f"Changed Cycles frame, camera or producer input at sample {frame['index']}",
    )
    with Image.open(image) as layer:
        require(layer.format == "PNG" and layer.mode == "RGBA" and layer.size == SIZE, "Invalid Cycles PNG")
        layer.load()
        require(layer.getchannel("A").getextrema() == (0, 255), "Expected a transparent film with an opaque subject")
    if "live_sections" in frame:
        geometry = observation["section_geometry"]
        require(
            observation["live_sections"] == frame["live_sections"]
            and geometry["wall"] == plan["section_sequence"]["wall"]
            and len(geometry["structure"]) == 10
            and all(len(margin) == 1 and margin[0] <= 2e-4 for _, _, margin in geometry["structure"])
            and observation["composed_sha256"] == digest(image),
            f"Section, fixed wall or composited PNG changed at sample {frame['index']}",
        )
        draw_labels(plan["section_sequence"], frame, film_path(image), image)


def film_path(png):
    return png.with_name(f"{png.stem}-film.png")


def draw_labels(section, frame, raw, output, *, write=False):
    composition = deepcopy(section["composition"])
    for label, source, point in zip(composition["labels"], section["labels"], frame["anchors_px"], strict=True):
        require(label["text"] == source["presentation"]["text"], "A callout has a different source anchor")
        new = np.asarray(point) * 800 / SIZE[0]
        label["end"] = (np.asarray(label["end"]) + new - label["anchor"]).tolist()
        label["anchor"] = new.tolist()
    history = {"composition": composition, "scene": {key: section[key] for key in ("legend", "annotation")}}
    overlay = _overlay(history, size=SIZE)
    for x, y in frame["anchors_px"]:
        require(0 < x < SIZE[0] - 1 and 0 < y < SIZE[1] - 1, "A projected label left the film")
        require(overlay.getpixel((round(x), round(y)))[3] >= 200, "The composited label missed its projected anchor")
    with Image.open(raw) as film:
        composed = Image.alpha_composite(film, overlay)
    if write:
        composed.save(output)
    else:
        with Image.open(output) as expected:
            require(expected.tobytes() == composed.tobytes(), "A resumed frame has changed scientific annotations")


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
        section = frame.get("live_sections")
        try:
            observation = await render_cpu_still(
                blender,
                project,
                film_path(image) if section else image,
                width=SIZE[0],
                height=SIZE[1],
                samples=settings["samples"],
                seed=settings["seed"],
                threads=settings["threads"],
                live_camera=frame["camera"],
                live_sections=section,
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
        if section:
            draw_labels(plan["section_sequence"], frame, film_path(image), image, write=True)
            observation["composed_sha256"] = digest(image)
        check_frame(plan, frame, image, observation)
        receipt = base / "frame.json"
        write_json(receipt, observation)
        stem = directory / f"{position:08d}"
        if section:
            os.replace(film_path(image), film_path(stem))
        os.replace(image, stem.with_suffix(".png"))
        os.replace(receipt, stem.with_suffix(".json"))
    return observation


def matte(path):
    with Image.open(path) as layer:
        return Image.alpha_composite(
            Image.new("RGBA", layer.size, (255, 255, 255, 255)), layer.convert("RGBA")
        ).convert("RGB")


async def inspect_video(
    executable,
    path,
    sampling,
    references,
    manifest,
    *,
    size=SIZE,
    identity_region=None,
    reference_indices=None,
    caption_region=None,
):
    import imageio_ffmpeg

    indices = tuple(range(len(references))) if reference_indices is None else tuple(reference_indices)
    require(
        len(indices) == sampling.count and all(0 <= index < len(references) for index in indices),
        "Every decoded sample needs an expected reference image.",
    )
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
        scores, full, captions = [], [], []
        candidates = references if identity_region is None else [ref[identity_region] for ref in references]
        caption_candidates = [] if caption_region is None else [ref[caption_region] for ref in references]
        for index, blob in enumerate(with_frames):
            require(index < len(indices), "Unexpected additional decoded Movie frame.")
            decoded = np.frombuffer(blob, dtype=np.uint8).reshape(size[1], size[0], 3).astype(np.int16)
            sample = decoded if identity_region is None else decoded[identity_region]
            scores.append([float(np.abs(sample - ref).mean()) for ref in candidates])
            expected = indices[index]
            if caption_region is not None:
                caption = [float(np.abs(decoded[caption_region] - ref).mean()) for ref in caption_candidates]
                require(
                    np.argmin(caption) == expected and caption[expected] <= 4,
                    f"Decoded caption differs from the expected sample at frame {index}.",
                )
                captions.append(caption)
            full.append(
                scores[-1][expected]
                if identity_region is None
                else float(np.abs(decoded - references[expected]).mean())
            )
    finally:
        with_frames.close()
    require(
        metadata["size"] == size
        and metadata["fps"] == float(sampling.rate)
        and abs(metadata["duration"] - float(Fraction(sampling.count, 1) / sampling.rate)) <= 0.01
        and len(scores) == sampling.count
        and all(np.argmin(row) == indices[index] and full[index] <= 4 for index, row in enumerate(scores)),
        "Decoded frames differ in dimensions, order, duration or image content",
    )
    result = {"metadata": metadata, "pts_seconds": [str(x) for x in pts]}
    if captions:
        result["caption_rgb_mae_by_reference"] = captions
    if identity_region is None:
        return result | {"rgb_mae_by_reference": scores}
    return result | {"identity_rgb_mae_by_reference": scores, "rgb_mae_by_index": full}


async def encode(
    work,
    plan,
    sampling,
    images,
    observations,
    *,
    size=SIZE,
    filename="181L-cycles.mp4",
    identity_region=None,
    caption_region=None,
):
    executable, encoder_record = await encoder("mp4", 15, "h264")
    manifest = {
        **plan,
        "encoder": encoder_record,
        "rgba_sha256": [item.get("composed_sha256", item["png_sha256"]) for item in observations],
    }
    by_image = {image: index for index, image in enumerate(dict.fromkeys(images))}
    references = [np.asarray(matte(image), dtype=np.int16) for image in by_image]
    indices = [by_image[image] for image in images]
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
                    executable,
                    sink.path,
                    sampling,
                    references,
                    manifest,
                    size=size,
                    identity_region=identity_region,
                    reference_indices=indices,
                    caption_region=caption_region,
                )
                os.link(sink.path, video)
            else:
                observed = await inspect_video(
                    executable,
                    video,
                    sampling,
                    references,
                    manifest,
                    size=size,
                    identity_region=identity_region,
                    reference_indices=indices,
                    caption_region=caption_region,
                )
        finally:
            await sink.close()
    write_json(work / "video.json", {"manifest": manifest, "video_sha256": digest(video), **observed})


async def run(data, blender, work, samples, interrupt_at, *, animate_section=False, rotate_section=False):
    work.mkdir(exist_ok=True)
    owner = os.open(work, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fcntl.flock(owner, fcntl.LOCK_EX | fcntl.LOCK_NB)
        await run_locked(
            data, blender, work, samples, interrupt_at, animate_section=animate_section, rotate_section=rotate_section
        )
    finally:
        os.close(owner)


async def run_locked(data, blender, work, samples, interrupt_at, *, animate_section=False, rotate_section=False):
    start = time.monotonic()
    project, sampling, plan = prepare(
        data, blender, work, samples, animate_section=animate_section, rotate_section=rotate_section
    )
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
            status = (
                "replaced-invalid" if image.exists() or receipt.exists() or film_path(image).exists() else "rendered"
            )
            try:
                observation = await render_frame(plan, project, blender, frame, directory, index == interrupt_at)
            except MovieInterrupted as stop:
                print(json.dumps({"outcome": "cancelled", "frame": stop.index, "pid": stop.pid, "earlier": ledger}))
                raise
        ledger.append({"frame": index, "status": status, "seconds": time.monotonic() - started})
        images.append(image)
        observations.append(observation)
    if animate_section or rotate_section:
        faces = [sum(row[1] for row in item["section_geometry"]["structure"]) for item in observations]
        require(
            all(left < right for left, right in zip(faces, faces[1:])), "The section did not reveal additional faces"
        )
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
    parser.add_argument("--animate-section", action="store_true")
    parser.add_argument("--rotate-section", action="store_true", help="Translate and rotate the saved section.")
    args = parser.parse_args()
    try:
        asyncio.run(
            run(
                args.data,
                args.blender.resolve(strict=True),
                args.output,
                args.samples,
                args.interrupt_at,
                animate_section=args.animate_section,
                rotate_section=args.rotate_section,
            )
        )
    except MovieInterrupted:
        parser.exit(75)
