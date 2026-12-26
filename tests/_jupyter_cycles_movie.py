"""Prepare the bounded Cycles Movie case for an actual notebook kernel."""

import asyncio
import importlib
import json
import os
import re
import time
import weakref
from hashlib import file_digest, sha256
from pathlib import Path

import numpy as np
import psutil


def _sha(path):
    with Path(path).open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def notebook_cells(output, expected):
    files = {name: (str(Path(path).resolve()), _sha(path)) for name, path in expected.items()}
    cells = [
        f"""import json, os, runpy
from IPython.display import display

fixture = runpy.run_path({str(Path(__file__).resolve())!r})
view, cycles_movie = fixture['open_prepared']({str(output)!r}, {files!r})
display(view)
if os.environ.get("MOLSYSVIEWER_CYCLES_MOVIE_EXTENDED") == "1":
    display(await cycles_movie("preview_open"))
"""
    ]
    if os.environ.get("MOLSYSVIEWER_CYCLES_MOVIE_EXTENDED") == "1":
        cells.append(f"""from pathlib import Path

preview_retirement = await cycles_movie("preview_retire")
recovery_output = Path({str(output)!r}) / "recovery"
recovery_output.mkdir()
view, cycles_movie = fixture["open_prepared"](recovery_output, {files!r})
display(view)
display(await cycles_movie("preview_open"))
""")
    return cells


def open_prepared(output, expected):
    import imageio_ffmpeg
    from devtools.benchmarks.rendering_181l_cycles_movie import inspect_video, matte
    from molsysviewer._private.cycles_movie_frame import MOVIE_SIZE, SEQUENCE_IDENTITY_REGION
    from molsysviewer.viewer._movie_sampling import _MovieSampling

    import molsysviewer as msv

    base = Path(os.environ["MOLSYSVIEWER_RENDERING_DATA"]) / "qualification/pre-1.0"
    fps = int(os.environ.get("MOLSYSVIEWER_CYCLES_MOVIE_TEST_FPS", "2"))
    selected = {2: "2026-12-20-hed-cycles-movie", 24: "2026-12-20-hed-cycles-24fps"}
    directories = {2: "MOLSYSVIEWER_CYCLES_MOVIE_PREPARED", 24: "MOLSYSVIEWER_CYCLES_MOVIE_PREPARED_24"}
    study = base / selected[fps]
    source = base / selected[2] / "story/story.msv"
    if fps == 2 and "MOLSYSVIEWER_CYCLES_MOVIE_STUDY" in os.environ:
        study = Path(os.environ["MOLSYSVIEWER_CYCLES_MOVIE_STUDY"])
        source = study / "story/story.msv"
    blender = Path(os.environ["MOLSYSVIEWER_181L_BLENDER"]).resolve(strict=True)
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    original = json.loads((study / "video/video.json").read_bytes())
    provenance = json.loads((study / "receipts/producer.json").read_bytes())
    assert _sha(source) == original["manifest"]["source_session_sha256"]
    assert _sha(blender) == provenance["blender_executable_sha256"]
    assert _sha(ffmpeg) == provenance["ffmpeg_executable_sha256"]
    for name, (origin, digest) in expected.items():
        path = Path(importlib.import_module(name).__file__).resolve()
        assert str(path) == origin and _sha(path) == digest, name

    output = Path(output)
    movie_path = output / "hed-cycles.mp4"
    movie_path.write_bytes(b"Retain this previous Movie until a complete render arrives.")
    previous_hash = _sha(movie_path)
    view = msv.load_session(source)
    view.set_dimensions(width="100%", height="720px")
    view.set_controls_visible(True, autohide=False, position=["top", "left"])
    rates = []
    for configured_rate, name in directories.items():
        if name not in os.environ:
            continue
        prepared = Path(os.environ[name])
        packets = (study if configured_rate == fps else base / selected[configured_rate]) / "packets"
        for index in range(_MovieSampling(view.movie.duration_ms, configured_rate).count):
            assert _sha(prepared / f"{index:02d}/packet.json") == _sha(packets / f"{index:02d}.json")
        view.movie.configure_prepared_cycles(
            prepared,
            session_path=source,
            work_dir=output / "films",
            blender_executable=blender,
            fps=configured_rate,
            workers=2 if configured_rate == 24 else 1,
        )
        rates.append(configured_rate)
    owner = view.movie._studio_owner()
    assert owner.state()["prepared_cycles_rates"] == rates
    profile = owner.cycles[fps]
    count = profile.sampling.count
    original_frames = original["manifest"]["frames"]
    expected_cache = {f"{index:02d}": row["film_sha256"] for index, row in enumerate(original_frames)}
    original_scene = view.movie.to_dict()
    monitor = psutil.Process()
    watched = set()
    pane = None
    observed = []
    started = 0

    def observe_image(change):
        if change["new"] and pane.receipt is not None:
            row = pane.receipt
            observed.append(
                {
                    "sample": row["sample"],
                    "time_ms": row["time_ms"],
                    "quality": row["quality"],
                    "size_px": row["observation"]["size_px"],
                    "seconds": time.monotonic() - started,
                    "native_frame": view.player.index,
                    "sha256": sha256(change["new"]).hexdigest(),
                }
            )

    def blender_children():
        children = []
        for process in monitor.children():
            try:
                if process.exe() == str(blender):
                    children.append(process.pid)
            except psutil.NoSuchProcess:
                continue
        watched.update(children)
        return children

    async def decode(path, manifest):
        references = [np.asarray(matte(study / f"video/{index:02d}.png"), dtype=np.int16) for index in range(count)]
        decoded = await inspect_video(
            ffmpeg,
            path,
            profile.sampling,
            references,
            manifest,
            size=MOVIE_SIZE,
            identity_region=SEQUENCE_IDENTITY_REGION if fps == 24 else None,
        )
        # Keep the delivery receipt compact, while the independent inspector
        # checks the reference matrix and all decoded presentation timestamps.
        errors = decoded.get("rgb_mae_by_index")
        if errors is None:
            errors = [row[index] for index, row in enumerate(decoded["rgb_mae_by_reference"])]
        return {"metadata": decoded["metadata"], "pts_seconds": decoded["pts_seconds"], "rgb_mae_by_index": errors}

    async def probe(intent):
        if intent == "identity":
            return {
                "viewer": view.widget.runtime_viewer_id,
                "atoms": int(view.molsys.get_n_atoms()),
                "jupyter_kernel_pid": monitor.pid,
                "modules": expected,
                "path": str(movie_path),
                "runtime_sha256": _sha(Path(msv.__file__).with_name("viewer.js")),
                "session_sha256": _sha(source),
                "previous_sha256": previous_hash,
                "fps": fps,
                "rates": rates,
                "count": count,
                "workers": profile.workers,
                "pts_seconds": original["pts_seconds"],
                "extended": os.environ.get("MOLSYSVIEWER_CYCLES_MOVIE_EXTENDED") == "1",
            }
        if intent == "running":
            for _ in range(120):
                children = blender_children()
                if len(children) == profile.workers:
                    return children
                await asyncio.sleep(0.05)
            return []
        if intent == "cancelled":
            cache = sorted(profile.work.glob("*.png"))
            assert [path.stem for path in cache] == ["00", "01"], cache
            assert not blender_children() and owner.job is None
            assert not list(output.glob(f".{movie_path.name}.movie-*"))
            assert _sha(movie_path) == previous_hash
            assert view.movie.to_dict() == original_scene
            hashes = {path.stem: _sha(path) for path in cache}
            cache[1].write_bytes(b"Corrupt second film to exercise replacement on resume.")
            return {"saved": hashes, "retired_children": sorted(watched), "output_unchanged": True}
        if intent == "complete":
            assert _sha(movie_path) != previous_hash and not blender_children()
            assert view.movie.to_dict() == original_scene and view.player.index == 0
            meta = await asyncio.create_subprocess_exec(
                ffmpeg,
                "-v",
                "error",
                "-i",
                str(movie_path),
                "-f",
                "ffmetadata",
                "-",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await meta.communicate()
            assert meta.returncode == 0, stderr.decode()
            comment = next(
                line.split("=", 1)[1] for line in stdout.decode().splitlines() if line.startswith("comment=")
            )
            manifest = json.loads(re.sub(r"\\(.)", r"\1", comment))
            frames = manifest["frames"]
            assert len(frames) == count
            for actual, reference in zip(frames, original_frames, strict=True):
                assert all(actual[key] == value for key, value in reference["sample"].items())
            assert manifest["rendering"]["engine"] == "Blender Cycles"
            assert manifest["rendering"]["workers"] == profile.workers
            cache = {path.stem: _sha(path) for path in sorted(profile.work.glob("*.png"))}
            assert cache == expected_cache
            decoded = await decode(movie_path, manifest)
            return {"frames": frames, "decoded": decoded, "cache": cache, "sha256": _sha(movie_path)}
        if intent == "python":
            progress = []
            other = output / "hed-python.mp4"
            # Omit the profile on the legacy route to check its API default.
            kwargs = {} if fps == 2 else {"fps": fps}
            result = await view.movie.export_prepared_cycles_async(other, on_progress=progress.append, **kwargs)
            assert [row["frame_index"] for row in progress] == list(range(count))
            assert all(row["frame_reused"] for row in progress) and not blender_children()
            assert result["path"] == str(other) and other.is_file()
            assert view.movie.to_dict() == original_scene and view.player.index == 0
            return {
                "path": str(other),
                "sha256": _sha(other),
                "progress": progress,
                "decoded": await decode(other, result["manifest"]),
            }
        if intent == "encoder_failure":
            previous = _sha(movie_path)
            failed = []

            def interrupt(row):
                if row["frame_index"] == 1:
                    (process,) = [child for child in monitor.children() if child.exe() == ffmpeg]
                    failed.append(process.pid)
                    process.kill()

            try:
                await view.movie.export_prepared_cycles_async(
                    movie_path, fps=fps, overwrite=True, on_progress=interrupt
                )
            except RuntimeError as error:
                assert "Movie encoder" in str(error), str(error)
            else:
                raise AssertionError("An interrupted encoder published an MP4.")
            assert len(failed) == 1 and not psutil.pid_exists(failed[0])
            assert _sha(movie_path) == previous and not list(output.glob(f".{movie_path.name}.movie-*"))
            project = profile.frames[0][1]
            original_project = project.read_bytes()
            project.write_bytes(original_project + b"changed-project")
            try:
                try:
                    await view.movie.export_prepared_cycles_async(movie_path, fps=fps, overwrite=True)
                except ValueError as error:
                    assert "A prepared Cycles input changed" in str(error), str(error)
                else:
                    raise AssertionError("A changed Blender project reused verified films.")
                assert _sha(movie_path) == previous
            finally:
                project.write_bytes(original_project)
            progress = []
            retry = await view.movie.export_prepared_cycles_async(
                movie_path,
                fps=fps,
                overwrite=True,
                on_progress=progress.append,
            )
            assert len(progress) == count and all(row["frame_reused"] for row in progress)
            return {
                "encoder_reaped": True,
                "changed_project_rejected": True,
                "frames_reused": count,
                "decoded": await decode(movie_path, retry["manifest"]),
            }
        if intent == "preview_open":
            nonlocal pane, started
            pane = view.movie.open_prepared_cycles_preview(fps=fps)
            pane.image.observe(observe_image, names="value")
            return pane.widget
        if intent == "preview_start":
            started = time.monotonic()
            return True
        if intent == "preview_scrub":
            # Start a real Blender process, then submit two newer samples.
            old = blender_children()
            if not old:
                for _ in range(200):
                    await asyncio.sleep(0.015)
                    if old := blender_children():
                        break
            assert old
            pane.slider.value = 3
            pane.slider.value = 4
            await pane.wait_idle()
            assert not blender_children() and all(not psutil.pid_exists(pid) for pid in old)
            assert [row["sample"] for row in observed] == [4, 4], observed
            assert [row["quality"] for row in observed] == ["Draft", "Refined"]
            assert all(row["native_frame"] == 2 for row in observed)
            return list(observed)
        if intent == "preview_lifecycle":
            import gc

            assert pane.closed
            await pane.wait_idle()
            initial = monitor.memory_info().rss
            refs = [weakref.ref(pane)]
            for _ in range(30):
                pane = view.movie.open_prepared_cycles_preview(fps=fps)
                refs.append(weakref.ref(pane))
                pane.close()
                await pane.wait_idle()
                assert all(widget.comm is None for widget in pane._widgets)
            owner.cycles_preview = None
            pane = None
            gc.collect()
            assert all(ref() is None for ref in refs) and not blender_children()
            return {"closed": 30, "retained_panes": 0, "rss_before": initial, "rss_after": monitor.memory_info().rss}
        if intent == "preview_retire":
            pane = view.movie.open_prepared_cycles_preview(fps=fps)
            pane.slider.value = 2
            for _ in range(200):
                await asyncio.sleep(0.015)
                if old := blender_children():
                    break
            assert old
            view.close()
            await pane.wait_idle()
            assert pane.closed and not pane.image.value and pane.receipt is None and not blender_children()
            assert all(not psutil.pid_exists(pid) for pid in old)
            return {"viewer": view.widget.runtime_viewer_id, "retired_children": old}
        if intent == "edit":
            view.movie.set_duration(3100)
            for rate in rates:
                try:
                    await view.movie.export_prepared_cycles_async(output / "hed-stale.mp4", fps=rate)
                except ValueError as error:
                    assert "matching prepared" in str(error)
                else:
                    raise AssertionError("Python accepted the prepared projects for a changed timeline.")
            return owner.state()["prepared_cycles_rates"]
        if intent == "preview_recovered":
            await pane.wait_idle()
            assert pane.receipt["quality"] == "Refined" and pane.receipt["sample"] == 0
            assert view.player.index == 0 and not blender_children()
            return pane.receipt["observation"]["png_sha256"]
        raise ValueError(intent)

    return view, probe
