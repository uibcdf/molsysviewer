"""Prepare the bounded Cycles Movie case for an actual notebook kernel."""

import asyncio
import importlib
import json
import os
import re
from hashlib import file_digest
from pathlib import Path

import numpy as np
import psutil


def _sha(path):
    with Path(path).open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def notebook_cells(output, expected):
    files = {name: (str(Path(path).resolve()), _sha(path)) for name, path in expected.items()}
    return [
        f"""import json, runpy
from IPython.display import display

fixture = runpy.run_path({str(Path(__file__).resolve())!r})
view, cycles_movie = fixture['open_prepared']({str(output)!r}, {files!r})
display(view)
"""
    ]


def open_prepared(output, expected):
    import imageio_ffmpeg
    from devtools.benchmarks.rendering_181l_cycles_movie import inspect_video, matte

    import molsysviewer as msv

    study = Path(os.environ["MOLSYSVIEWER_RENDERING_DATA"]) / "qualification/pre-1.0/2026-12-20-hed-cycles-movie"
    prepared = Path(os.environ["MOLSYSVIEWER_CYCLES_MOVIE_PREPARED"])
    source = study / "story/story.msv"
    blender = Path(os.environ["MOLSYSVIEWER_181L_BLENDER"]).resolve(strict=True)
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    original = json.loads((study / "video/video.json").read_bytes())
    provenance = json.loads((study / "receipts/producer.json").read_bytes())
    assert _sha(source) == original["manifest"]["source_session_sha256"]
    assert _sha(blender) == provenance["blender_executable_sha256"]
    assert _sha(ffmpeg) == provenance["ffmpeg_executable_sha256"]
    for index in range(6):
        assert _sha(prepared / f"{index:02d}/packet.json") == _sha(study / f"packets/{index:02d}.json")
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
    view.movie.configure_prepared_cycles(
        prepared,
        session_path=source,
        work_dir=output / "films",
        blender_executable=blender,
    )
    owner = view.movie._studio_owner()
    original_scene = view.movie.to_dict()
    monitor = psutil.Process()
    watched = set()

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
            }
        if intent == "running":
            for _ in range(120):
                if blender_children():
                    break
                await asyncio.sleep(0.05)
            return blender_children()
        if intent == "cancelled":
            cache = sorted(owner.cycles.work.glob("*.png"))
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
            references = [np.asarray(matte(study / f"video/{index:02d}.png"), dtype=np.int16) for index in range(6)]
            decoded = await inspect_video(
                ffmpeg, movie_path, owner.cycles.sampling, references, manifest, size=(1024, 576)
            )
            frames = manifest["frames"]
            assert [row["structure"] for row in frames] == [0, 0, 0, 1, 2, 0]
            assert [(row["coverage"], row["count"]) for row in frames[3:5]] == [("evaluated", 0), ("unevaluated", 0)]
            assert manifest["rendering"]["engine"] == "Blender Cycles"
            cache = {path.stem: _sha(path) for path in sorted(owner.cycles.work.glob("*.png"))}
            return {"manifest": manifest, "decoded": decoded, "cache": cache, "sha256": _sha(movie_path)}
        if intent == "python":
            progress = []
            other = output / "hed-python.mp4"
            result = await view.movie.export_prepared_cycles_async(other, on_progress=progress.append)
            assert [row["frame_index"] for row in progress] == list(range(6))
            assert all(row["frame_reused"] for row in progress) and not blender_children()
            assert result["path"] == str(other) and other.is_file()
            assert view.movie.to_dict() == original_scene and view.player.index == 0
            return {"path": str(other), "sha256": _sha(other), "progress": progress}
        if intent == "edit":
            view.movie.set_duration(3100)
            try:
                await view.movie.export_prepared_cycles_async(output / "hed-stale.mp4")
            except ValueError as error:
                assert "matching prepared" in str(error)
            else:
                raise AssertionError("Python accepted the prepared projects for a changed timeline.")
            return owner.state()["prepared_cycles"]
        raise ValueError(intent)

    return view, probe
