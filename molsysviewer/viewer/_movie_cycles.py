"""Render a frozen, explicitly selected HED Movie through the optional Cycles worker."""

import asyncio
import fcntl
import inspect
import json
import os
import shutil
import time
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

import numpy as np

from .._private.blender_cycles_still import MOVIE_LIGHTING_PROFILE, movie_lighting
from .._private.cycles_movie_frame import BASIS, MOVIE_SIZE, RENDER_SIZE, SAMPLES, checked_render, compose
from .._private.cycles_worker import WORKER, _sha256, render_cpu_still
from .._pyunitwizard import puw
from ..session import load_session
from ._cycles_studio import _default_executable
from ._movie_baseline import check_idle
from ._movie_encoder import encoder
from ._movie_endpoint import check_movie_revision
from ._movie_export import _FrameSink, require_movie_images
from ._movie_playback import _revisions
from ._movie_sampling import _MovieSampling
from ._movie_seek import _matching_pose
from .frontend_requests import FrontendRequestError
from .visual_capture import _capture_owned_call

_FORMAT = "molsysviewer.hed-blender-movie@1"
_TIMEOUT = 30
_PROFILE_COUNTS = {2: 6, 24: 72}


def _json(record):
    return json.dumps(record, sort_keys=True, allow_nan=False).encode()


def _frame(folder, view, index, at, session_hash, sequence_frames):
    raw = (folder / "packet.json").read_bytes()
    packet = json.loads(raw)
    source = packet["scene"]["source"]
    sample = packet["movie_sample"]
    evaluated = view.movie.evaluate(at)
    frame = evaluated["structure_index"]
    coords = puw.get_value(view.get_coordinates(structure_indices=[frame]), to_unit="angstrom")[0]
    visibility = {(row["domain"], row["tag"]): row["visible"] for row in evaluated["visibility"]}
    appearance = {(row["domain"], row["tag"], row["property"]): row["value"] for row in evaluated["appearance"]}
    contacts = view.interactions._frame(view.interactions["contacts"], frame)
    anchor = sample["ligand_label_xyz"]
    label_atoms = view.annotations.info("ligand-label")["atom_indices"]
    distance = sample["measurement_angstrom"]
    distances = puw.get_value(view.measurements.series("candidate-distance"), to_unit="angstrom")
    camera = packet["scene"]["camera"]
    overlay = folder / "overlay.png"
    project = folder / "scene.blend"
    if "lighting" in sample:
        movie_lighting(sample["lighting"])
    if (
        packet["format"] != _FORMAT
        or packet["world_from_source"] != BASIS.tolist()
        or packet["angstrom_per_unit"] != 10
        or packet["scene"]["size_px"] != list(RENDER_SIZE)
        or source != {"pdb_id": "181L", "frame": frame, "source_frame": 0, "session_sha256": session_hash}
        or camera["mode"] != "perspective"
        or not 0 < camera["fov"] < np.pi
        or not _matching_pose(camera, evaluated["camera"])
        or (sample["index"], sample["time_ms"], sample["structure"], sample["plot_cursor"]) != (index, at, frame, frame)
        or sample.get("sequence_frames") != sequence_frames
        or sample["coordinates_sha256"] != sha256(np.asarray(coords, dtype="<f8").tobytes()).hexdigest()
        or (sample["coverage"], sample["count"], sample["links"])
        != (contacts["status"], contacts["n_observations"], contacts["links"])
        or sample["phase"] != appearance.get(("annotation", "phase", "text"))
        or sample["ligand_representation"] != appearance.get(("region", "ligand", "representation"))
        or sample.get("ligand_alpha") != appearance.get(("region", "ligand", "alpha"))
        or ("lighting" in sample and sample["lighting"] != appearance.get(("scene", None, "lighting")))
        or sample["show_contacts"] != (visibility["interaction", "contacts"] and bool(contacts["links"]))
        or (anchor is not None) != visibility["annotation", "ligand-label"]
        or (
            anchor is not None
            and (len(label_atoms) != 1 or not np.allclose(anchor, coords[label_atoms[0]], atol=1e-5, rtol=0))
        )
        or (distance is not None) != visibility["measurement", "candidate-distance"]
        or (distance is not None and not np.isclose(distance, distances[frame], atol=1e-5, rtol=0))
        or _sha256(overlay) != packet["overlay_sha256"]
    ):
        raise ValueError(f"Prepared Cycles inputs do not match the Movie at {at:g} ms.")
    return packet, project, overlay, {"packet_hash": sha256(raw).hexdigest(), "project_hash": _sha256(project)}


class PreparedCyclesMovie:
    def __init__(self, movie, directory, session_path, work_dir, blender_executable, *, fps, workers):
        if type(fps) is not int or fps not in _PROFILE_COUNTS:
            raise ValueError("Choose a prepared Cycles Movie profile at 2 or 24 fps.")
        if type(workers) is not int or workers not in (1, 2):
            raise ValueError("Choose one or two prepared Cycles render workers.")
        view = movie._view
        check_idle(movie)
        movie.validate()
        self.timeline = movie._require_timeline()
        self.workers = workers
        self.sampling = _MovieSampling(movie.duration_ms, fps)
        if self.sampling.count != _PROFILE_COUNTS[fps]:
            raise ValueError(f"The prepared HED profile requires {_PROFILE_COUNTS[fps]} samples at {fps} fps.")
        self.executable = (
            _default_executable() if blender_executable is None else Path(blender_executable).expanduser().resolve()
        )
        if not self.executable.is_file() or shutil.which(self.executable) is None:
            raise ValueError("Select a runnable Blender 4.5 LTS executable.")
        self.executable_hash = _sha256(self.executable)
        self.worker_hash = _sha256(WORKER)
        source = Path(session_path).expanduser().resolve(strict=True)
        if source.suffix.lower() != ".msv":
            raise ValueError("Select the matching trusted .msv session.")
        self.session_hash = _sha256(source)
        with load_session(source) as reference:
            reference.movie.validate()
            if (
                reference.movie.to_dict() != movie.to_dict()
                or reference._source_state_binding() != view._source_state_binding()
            ):
                raise ValueError("Reopen the Movie in the matching prepared session.")
        if _sha256(source) != self.session_hash:
            raise ValueError("The source session changed during configuration.")
        directory = Path(directory).expanduser().resolve(strict=True)
        sequence_frames = self.sampling.count if fps == 24 else None
        self.frames = [
            _frame(
                directory / f"{index:02d}",
                view,
                index,
                self.sampling.time_ms(index),
                self.session_hash,
                sequence_frames,
            )
            for index in range(self.sampling.count)
        ]
        lighting_modes = {"lighting" in packet["movie_sample"] for packet, _, _, _ in self.frames}
        if len(lighting_modes) != 1:
            raise ValueError("All prepared Cycles samples must use the same lighting mapping.")
        self.manifest = {
            "schema": "molsysviewer.movie_export@1",
            "status": "completed",
            "sampling": self.sampling.record(),
            "resolution": dict(zip(("width", "height"), MOVIE_SIZE, strict=True)),
            "rendering": {
                "engine": "Blender Cycles",
                "device": "CPU",
                "samples": SAMPLES,
                "blender_sha256": self.executable_hash,
                "worker_sha256": self.worker_hash,
                "light_rig": MOVIE_LIGHTING_PROFILE if True in lighting_modes else "fixed",
                "film_px": list(RENDER_SIZE),
            },
            "composition": {"source": "prepared-hed", "layers": ["trajectory plot", "legend", "annotations"]},
            "recipe": self.timeline.to_dict(),
            "source_session_sha256": self.session_hash,
            "frames": [packet["movie_sample"] | hashes for packet, _, _, hashes in self.frames],
        }
        self.work = Path(work_dir).expanduser().resolve() / sha256(_json(self.manifest)).hexdigest()

    def available(self, movie):
        return movie._timeline is self.timeline

    async def render(self, movie, path, *, overwrite=False, on_progress):
        if type(overwrite) is not bool:
            raise ValueError("Movie overwrite must be a boolean.")
        if on_progress is not None and not callable(on_progress):
            raise ValueError("Movie on_progress must be synchronous.")
        path = Path(path).expanduser().absolute()
        if path.suffix.lower() != ".mp4":
            raise ValueError("Choose an .mp4 output for the prepared Cycles Movie.")
        if not overwrite and path.exists():
            raise FileExistsError(path)
        if not path.parent.is_dir():
            raise FileNotFoundError(path.parent)
        require_movie_images()
        executable, encoded = await encoder("mp4", _TIMEOUT, "h264")
        await asyncio.to_thread(self._check_inputs)
        view, job, job_id = movie._view, object(), uuid4().hex
        revisions = None

        def begin():
            nonlocal revisions
            check_movie_revision(movie)
            check_idle(movie)
            if not self.available(movie):
                raise ValueError("Configure Cycles again for the edited Movie.")
            movie.validate()
            revisions = _revisions(view)
            movie._export_job = job
            movie._studio_runtime_changed()

        def check():
            if movie._export_job is not job or not self.available(movie) or _revisions(view) != revisions:
                raise FrontendRequestError(reason="movie_export_superseded")

        def progress(index, reused):
            check()
            if on_progress is None:
                return
            value = on_progress(
                {
                    "job_id": job_id,
                    "frame_index": index,
                    "frames_written": index + 1,
                    "total_frames": len(self.frames),
                    "time_ms": self.sampling.time_ms(index),
                    "frame_reused": reused,
                }
            )
            if inspect.isawaitable(value):
                if inspect.iscoroutine(value):
                    value.close()
                raise ValueError("Movie on_progress must be synchronous.")

        try:
            await _capture_owned_call(view, begin, deadline=time.monotonic() + _TIMEOUT)
            self.work.mkdir(parents=True, exist_ok=True)
            lock = os.open(self.work, os.O_RDONLY | os.O_DIRECTORY)
            try:
                try:
                    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError as error:
                    raise ValueError("This prepared Movie already has a render using its work directory.") from error
                with TemporaryDirectory(prefix=f".{path.name}.movie-", dir=path.parent) as stage:
                    directory = Path(stage)
                    manifest = deepcopy(self.manifest) | {"job_id": job_id, "encoder": encoded}
                    manifest["rendering"]["workers"] = self.workers
                    sink = _FrameSink(directory, "mp4", *MOVIE_SIZE, self.sampling, manifest, executable)
                    try:
                        await sink.open(_TIMEOUT)
                        composed = directory / "frame.png"
                        for start in range(0, len(self.frames), self.workers):
                            await _capture_owned_call(view, check, deadline=time.monotonic() + _TIMEOUT)
                            for index, (raw, observation, reused) in enumerate(await self._batch(start), start):
                                packet, _, overlay, _ = self.frames[index]
                                compose(overlay, packet, raw, observation, composed)
                                await sink.append(composed.read_bytes(), index, _TIMEOUT)
                                await _capture_owned_call(
                                    view,
                                    lambda index=index, reused=reused: progress(index, reused),
                                    deadline=time.monotonic() + _TIMEOUT,
                                )
                        await sink.finish(_TIMEOUT)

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
            finally:
                os.close(lock)
        finally:
            if movie._export_job is job:
                movie._export_job = None
                movie._studio_runtime_changed()

    def _check_inputs(self, index=None):
        if _sha256(self.executable) != self.executable_hash or _sha256(WORKER) != self.worker_hash:
            raise ValueError("Blender or its worker changed. Configure the prepared Movie again.")
        frames = self.frames if index is None else (self.frames[index],)
        for packet, project, overlay, hashes in frames:
            if (
                _sha256(project) != hashes["project_hash"]
                or _sha256(project.with_name("packet.json")) != hashes["packet_hash"]
                or _sha256(overlay) != packet["overlay_sha256"]
            ):
                raise ValueError("A prepared Cycles input changed. Configure the prepared Movie again.")

    async def preview_image(self, index, path, *, size, samples):
        await asyncio.to_thread(self._check_inputs, index)
        packet, project, _, hashes = self.frames[index]
        observation = await render_cpu_still(
            self.executable,
            project,
            path,
            width=size[0],
            height=size[1],
            samples=samples,
            threads=4,
            timeout=_TIMEOUT,
            project_sha256=hashes["project_hash"],
        )
        checked_render(
            packet, path, observation, **hashes, executable_hash=self.executable_hash, samples=samples, size=size
        )
        return path.read_bytes(), observation

    async def _batch(self, start):
        if self.workers == 1:
            return [await self._film(start)]
        try:
            async with asyncio.TaskGroup() as group:
                tasks = [
                    group.create_task(self._film(index))
                    for index in range(start, min(start + self.workers, len(self.frames)))
                ]
        except ExceptionGroup as error:
            if len(error.exceptions) == 1:
                raise error.exceptions[0] from None
            raise
        return [task.result() for task in tasks]

    async def _film(self, index):
        packet, project, _, hashes = self.frames[index]
        raw, receipt = self.work / f"{index:02d}.png", self.work / f"{index:02d}.json"
        expected = hashes | {"executable_hash": self.executable_hash}
        try:
            observation = json.loads(receipt.read_bytes())
            checked_render(packet, raw, observation, **expected)
        except (FileNotFoundError, TypeError, KeyError, ValueError):
            pass
        else:
            return raw, observation, True
        with TemporaryDirectory(prefix=".frame-", dir=self.work) as stage:
            png, record = Path(stage) / "film.png", Path(stage) / "receipt.json"
            observation = await render_cpu_still(
                self.executable,
                project,
                png,
                width=RENDER_SIZE[0],
                height=RENDER_SIZE[1],
                samples=SAMPLES,
                threads=4,
                project_sha256=hashes["project_hash"],
            )
            checked_render(packet, png, observation, **expected)
            record.write_bytes(_json(observation))
            os.replace(png, raw)
            os.replace(record, receipt)
        return raw, observation, False
