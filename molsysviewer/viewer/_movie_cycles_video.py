"""Render and resume a structural Movie from its trusted project archive."""

import inspect
import io
import json
import math
import os
import re
import shutil
import time
from contextlib import contextmanager
from hashlib import file_digest, sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4
from zipfile import ZIP_STORED, ZipFile

from depdigest import dep_digest

from .._private.cycles_worker import WORKER, _sha256, render_cpu_still, require_cycles
from ._cycles_annotations import paint_callouts, project_callouts
from ._cycles_studio import cycles_executable
from ._movie_baseline import check_idle
from ._movie_encoder import encoder
from ._movie_endpoint import check_movie_revision
from ._movie_export import _FrameSink, require_movie_images
from ._movie_sampling import _MovieSampling
from ._movie_seek import _matching_pose
from .frontend_requests import FrontendRequestError
from .visual_capture import _capture_owned_call

_TIMEOUT = 120
_PROJECT_FORMAT = "molsysviewer.cycles-movie-projects@1"
_DIGEST = re.compile(r"[0-9a-f]{64}")


def _json(value, *, sort_keys=False):
    return json.dumps(value, allow_nan=False, sort_keys=sort_keys).encode()


def _projects(archive, timeline):
    """Check the producer's archive and bind each project to a Movie sample."""
    try:
        manifest_info = archive.getinfo("manifest.json")
        if manifest_info.file_size > 32 * 1024**2 or manifest_info.compress_type != ZIP_STORED:
            raise ValueError("Invalid Movie project manifest size or compression.")
        manifest = json.loads(archive.read(manifest_info))
        rate = manifest["sampling"]["fps"]
        sampling = _MovieSampling(timeline.duration_ms, f"{rate['numerator']}/{rate['denominator']}")
        frames = manifest["frames"]
        size = manifest["size_px"]
        source = manifest["session_sha256"]
        runtime = manifest["runtime_sha256"]
        preparer = manifest["blender_executable_sha256"]
        if (
            manifest["schema"] != _PROJECT_FORMAT
            or manifest["recipe"] != timeline.to_dict()
            or sampling.record() != manifest["sampling"]
            or not 1 <= len(frames) == sampling.count <= 120
            or len(size) != 2
            or any(type(n) is not int or not 16 <= n <= 4096 for n in size)
            or any(not _DIGEST.fullmatch(value) for value in (source, runtime, preparer))
        ):
            raise ValueError("Invalid structural Movie manifest.")
        names = {"manifest.json", "source.msv"}
        for index, frame in enumerate(frames):
            name = f"frames/{index:04d}.blend"
            names.add(name)
            capture = frame["capture"]
            camera = capture["camera"]
            at = sampling.time_ms(index)
            sample = timeline.evaluate(at)
            if (
                (frame["index"], frame["time_ms"], frame["path"]) != (index, at, name)
                or not _DIGEST.fullmatch(frame["project_sha256"])
                or capture["format"] != "molsysviewer.frozen-structural-still@1"
                or capture["session_sha256"] != source
                or capture["runtime_sha256"] != runtime
                or capture["size_px"] != size
                or capture["angstrom_per_blender_unit"] != 1
                or type(capture["structure_index"]) is not int
                or capture["structure_index"] != sample["structure_index"]
                or camera["mode"] != "perspective"
                or not 0 < camera["fov"] < math.pi
                or not _matching_pose(camera, sample["camera"])
            ):
                raise ValueError(f"Invalid structural project at {at:g} ms.")
        entries = archive.infolist()
        if (
            len(entries) != len(names)
            or set(archive.namelist()) != names
            or any(entry.compress_type != ZIP_STORED or not entry.file_size or entry.flag_bits & 1 for entry in entries)
        ):
            raise ValueError("Unexpected members in the structural Movie archive.")
    except (AttributeError, KeyError, TypeError, ValueError, OverflowError) as error:
        raise ValueError(f"Choose the intact project ZIP prepared from this Movie. {error}") from error
    with archive.open("source.msv") as stream:
        if file_digest(stream, "sha256").hexdigest() != source:
            raise ValueError("The source session in the Movie archive changed.")
    return manifest, sampling


@contextmanager
def _lock_films(work):
    import fcntl

    work.mkdir(parents=True, exist_ok=True)
    descriptor = os.open(work, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        try:
            fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise ValueError("This structural Movie already has a render using its work directory.") from error
        yield
    finally:
        os.close(descriptor)


def _expected_film(frame, rendering):
    capture = frame["capture"]
    index = capture["structure_index"]
    return {
        "schema": "molsysviewer.cycles-cpu-still@1",
        "engine": "CYCLES",
        "device": "CPU",
        "size_px": capture["size_px"],
        "samples": rendering["samples"],
        "threads": rendering["threads"],
        "seed": rendering["seed"],
        "denoise": rendering["denoise"],
        "project_sha256": frame["project_sha256"],
        "executable_sha256": rendering["blender_sha256"],
        "script_sha256": rendering["worker_sha256"],
        "film_transparent": True,
        "source": {
            "frame": index,
            "source_frame": index,
            "session_sha256": capture["session_sha256"],
            "embedded_input_sha256": sha256(_json(capture)).hexdigest(),
        },
    }


class StructuralCyclesMovie:
    """Pin a trusted project archive and renderer for Studio's Movie action."""

    def __init__(self, movie, projects_path, work_dir, blender_executable, samples):
        check_idle(movie)
        if type(samples) is not int or not 1 <= samples <= 4096:
            raise ValueError("Select between 1 and 4096 Cycles samples.")
        self.timeline = movie._require_timeline()
        self.projects_path = Path(projects_path).expanduser().resolve(strict=True)
        self.work_dir = Path(work_dir).expanduser().absolute()
        self.executable = cycles_executable(blender_executable)
        self.samples = samples
        with ZipFile(self.projects_path) as archive:
            projects, sampling = _projects(archive, self.timeline)
        self.approved = sha256(_json(projects)).hexdigest(), _sha256(self.executable)
        self.summary = {
            "fps": str(sampling.rate),
            "size_px": [n + n % 2 for n in projects["size_px"]],
            "callouts": any(row["capture"].get("annotations") for row in projects["frames"]),
        }

    def available(self, movie):
        return self.timeline is movie._timeline

    async def render(self, movie, path, *, overwrite, on_progress):
        if not self.available(movie):
            raise ValueError("Configure the structural Cycles projects for the current Movie.")
        return await export_cycles_video(
            movie,
            Path(path),
            self.projects_path,
            self.work_dir,
            blender_executable=self.executable,
            samples=self.samples,
            overwrite=overwrite,
            on_progress=on_progress,
            approved=self.approved,
        )


def _film_bytes(path, record, expected):
    if any(record.get(name) != value for name, value in expected.items()):
        raise ValueError("The Cycles film receipt does not match the requested Movie sample.")
    with path.open("rb") as stream:
        limit = 5 * math.prod(expected["size_px"]) + 1024**2
        blob = stream.read(limit + 1)
    if not 33 < len(blob) <= limit or sha256(blob).hexdigest() != record.get("png_sha256"):
        raise ValueError("The Cycles film does not match its receipt.")
    return blob


async def _film(archive, work, executable, frame, rendering):
    index = frame["index"]
    png, record = work / f"{index:04d}.png", work / f"{index:04d}.json"
    expected = _expected_film(frame, rendering)
    try:
        with record.open("rb") as stream:
            receipt = json.loads(stream.read(32769))
        _film_bytes(png, receipt, expected)
    except (AttributeError, FileNotFoundError, ValueError):
        pass
    else:
        with archive.open(frame["path"]) as stream:
            if file_digest(stream, "sha256").hexdigest() != frame["project_sha256"]:
                raise ValueError(f"The Blender project for sample {index} changed.")
        return png, receipt, True

    with TemporaryDirectory(prefix=".frame-", dir=work) as scratch:
        stage = Path(scratch)
        project = stage / "scene.blend"
        with archive.open(frame["path"]) as source, project.open("xb") as destination:
            shutil.copyfileobj(source, destination)
        output = stage / "frame.png"
        width, height = expected["size_px"]
        receipt = await render_cpu_still(
            executable,
            project,
            output,
            width=width,
            height=height,
            samples=expected["samples"],
            threads=expected["threads"],
            seed=expected["seed"],
            denoise=expected["denoise"],
            timeout=_TIMEOUT,
            executable_sha256=expected["executable_sha256"],
            worker_sha256=expected["script_sha256"],
            project_sha256=expected["project_sha256"],
        )
        _film_bytes(output, receipt, expected)
        saved = stage / "render.json"
        saved.write_bytes(_json(receipt))
        os.replace(output, png)
        os.replace(saved, record)
    return png, receipt, False


@dep_digest("PIL")
def _opaque_rgb(blob, size, padded, callouts):
    from PIL import Image

    with Image.open(io.BytesIO(blob)) as film:
        if film.format != "PNG" or film.mode != "RGBA" or film.size != tuple(size):
            raise ValueError("Invalid transparent Cycles film.")
        frame = Image.new("RGBA", padded, "white")
        frame.alpha_composite(film)
    if callouts:
        content = frame.crop((0, 0, *size))
        paint_callouts(content, callouts)
        frame.paste(content)
    return frame.convert("RGB").tobytes()


async def export_cycles_video(
    movie,
    path,
    projects_path,
    work_dir,
    *,
    blender_executable,
    samples,
    overwrite,
    on_progress,
    approved=None,
):
    if type(samples) is not int or not 1 <= samples <= 4096 or type(overwrite) is not bool:
        raise ValueError("Select 1–4096 Cycles samples and a boolean overwrite option.")
    if on_progress is not None and not callable(on_progress):
        raise ValueError("Movie on_progress must be synchronous.")
    path = path.expanduser().absolute()
    if path.suffix.lower() != ".mp4":
        raise ValueError("Choose an .mp4 destination for the structural Cycles Movie.")
    if not overwrite and os.path.lexists(path):
        raise FileExistsError(path)
    if not path.parent.is_dir():
        raise FileNotFoundError(path.parent)
    view = movie._view
    timeline = movie._require_timeline()
    executable = cycles_executable(blender_executable)
    require_movie_images()
    ffmpeg, encoded = await encoder("mp4", _TIMEOUT, "h264")
    blender_digest = await require_cycles(executable, expected_sha256=approved[1] if approved is not None else None)
    rendering = {
        "engine": "Blender Cycles",
        "device": "CPU",
        "samples": samples,
        "threads": 4,
        "seed": 181,
        "denoise": False,
        "blender_sha256": blender_digest,
        "worker_sha256": _sha256(WORKER),
    }
    job, job_id = object(), uuid4().hex

    def check():
        if view.closed or movie._export_job is not job or movie._timeline is not timeline:
            raise FrontendRequestError(reason="movie_export_superseded")

    def begin():
        check_movie_revision(movie)
        check_idle(movie)
        if view.closed or movie._timeline is not timeline:
            raise FrontendRequestError(reason="movie_export_superseded")
        timeline.check_binding(view._source_state_binding(), view.export_state(skip_digestion=True))
        movie._export_job = job
        movie._studio_runtime_changed()

    def progress(index, at, count, reused):
        check()
        if on_progress is not None:
            result = on_progress(
                {
                    "job_id": job_id,
                    "frame_index": index,
                    "time_ms": at,
                    "total_frames": count,
                    "frames_written": index + 1,
                    "frame_reused": reused,
                }
            )
            if inspect.isawaitable(result):
                if inspect.iscoroutine(result):
                    result.close()
                raise ValueError("Movie on_progress must be synchronous.")

    try:
        await _capture_owned_call(view, begin, deadline=time.monotonic() + _TIMEOUT)
        with ZipFile(projects_path.expanduser()) as archive:
            projects, sampling = _projects(archive, timeline)
            if approved is not None and (sha256(_json(projects)).hexdigest(), rendering["blender_sha256"]) != approved:
                raise ValueError(
                    "The Cycles input changed. Configure Studio again for this project archive and Blender."
                )
            plan = sha256(_json([projects, rendering], sort_keys=True)).hexdigest()
            work = work_dir.expanduser().absolute() / plan
            with _lock_films(work):
                films = []
                for index, frame in enumerate(projects["frames"]):
                    await _capture_owned_call(view, check, deadline=time.monotonic() + _TIMEOUT)
                    png, receipt, reused = await _film(archive, work, executable, frame, rendering)
                    films.append((png, receipt))
                    await _capture_owned_call(
                        view,
                        lambda i=index, at=frame["time_ms"], reused=reused: progress(i, at, sampling.count, reused),
                        deadline=time.monotonic() + _TIMEOUT,
                    )
                return await _encode(
                    view,
                    check,
                    path,
                    projects,
                    sampling,
                    rendering,
                    films,
                    ffmpeg,
                    encoded,
                    job_id,
                    plan,
                    overwrite,
                )
    finally:
        if movie._export_job is job:
            movie._export_job = None
            movie._studio_runtime_changed()


async def _encode(view, check, path, projects, sampling, rendering, films, ffmpeg, encoded, job_id, plan, overwrite):
    encoder_path = Path(ffmpeg)
    if _sha256(encoder_path) != encoded["executable_sha256"]:
        raise ValueError("FFmpeg changed after the encoder probe.")
    size = projects["size_px"]
    width, height = padded = tuple(n + n % 2 for n in size)
    callouts = [
        project_callouts(row["capture"], record["camera_world"])
        for row, (_, record) in zip(projects["frames"], films, strict=True)
    ]
    manifest = {
        "schema": "molsysviewer.movie_export@1",
        "job_id": job_id,
        "status": "completed",
        "rendering": rendering,
        "encoder": encoded,
        "sampling": sampling.record(),
        "resolution": {"width": width, "height": height},
        "composition": {"source": "structural-cycles", "background": "white", "film_px": size, "layers": []},
        "recipe": projects["recipe"],
        "source_session_sha256": projects["session_sha256"],
        "source_runtime_sha256": projects["runtime_sha256"],
        "project_plan_sha256": plan,
        "project_blender_sha256": projects["blender_executable_sha256"],
        "frames": [
            {
                "index": row["index"],
                "time_ms": row["time_ms"],
                "structure_index": row["capture"]["structure_index"],
                "camera": row["capture"]["camera"],
                "sections": row["capture"]["sections"],
                "project_sha256": row["project_sha256"],
                "film_sha256": receipt["png_sha256"],
            }
            for row, (_, receipt) in zip(projects["frames"], films, strict=True)
        ],
    }
    if any(callouts):
        manifest["composition"]["layers"].append("atom callouts")
        for row, annotations in zip(manifest["frames"], callouts, strict=True):
            row["annotations"] = annotations
    with TemporaryDirectory(prefix=f".{path.name}.movie-", dir=path.parent) as scratch:
        sink = _FrameSink(Path(scratch), "mp4", width, height, sampling, manifest, ffmpeg)
        try:
            await sink.open(_TIMEOUT)
            for row, (png, record), annotations in zip(projects["frames"], films, callouts, strict=True):
                frame = _film_bytes(png, record, _expected_film(row, rendering))
                await sink.append_rgb(_opaque_rgb(frame, size, padded, annotations), _TIMEOUT)
            await sink.finish(_TIMEOUT)
            if _sha256(encoder_path) != encoded["executable_sha256"]:
                raise ValueError("FFmpeg changed while encoding the Movie.")

            def publish():
                check()
                if overwrite:
                    os.replace(sink.path, path)
                else:
                    os.link(sink.path, path)
                return {"path": str(path), "bytes": path.stat().st_size, "manifest": manifest}

            return await _capture_owned_call(view, publish, deadline=time.monotonic() + _TIMEOUT)
        finally:
            await sink.close()
