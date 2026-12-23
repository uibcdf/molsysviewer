"""Receive a user-authored structural Movie with native Jupyter, Blender and FFmpeg."""

import asyncio
import json
import os
import runpy
import subprocess
from hashlib import sha256
from pathlib import Path

import numpy as np
import psutil
import pytest
from devtools.benchmarks.rendering_181l_cycles_movie import inspect_video
from molsysviewer.viewer._movie_sampling import _MovieSampling
from PIL import Image

from molsysviewer import load_session


def _digest(path):
    return sha256(path.read_bytes()).hexdigest()


def _blender_children(executable):
    children = set()
    for child in psutil.Process().children():
        try:
            if child.exe() == executable:
                children.add(child.pid)
        except psutil.NoSuchProcess:
            pass
    return children


def _decoded_hashes(ffmpeg, path):
    capture = subprocess.check_output([
        ffmpeg, "-v", "error", "-threads", "1", "-i", str(path), "-map", "0:v:0",
        "-threads", "1", "-fps_mode", "passthrough", "-f", "framehash", "-",
    ], timeout=15, text=True)
    return [line.split(",")[-1].strip() for line in capture.splitlines() if line and not line.startswith("#")]


def _references(films, size):
    images = []
    for film in sorted(films.glob("*.png")):
        with Image.open(film) as rgba:
            white = Image.new("RGBA", size, "white")
            white.alpha_composite(rgba)
            images.append(np.asarray(white.convert("RGB"), dtype=np.int16))
    return images


@pytest.mark.jupyter_runtime
def test_author_structural_movie_then_render_decode_and_resume(tmp_path, monkeypatch):
    selected = os.environ.get("MOLSYSVIEWER_181L_BLENDER")
    if os.environ.get("MOLSYSVIEWER_JUPYTER_TEST") != "1" or not selected:
        pytest.skip("Select native Jupyter receiving and the verified Blender binary.")
    ffmpeg = pytest.importorskip("imageio_ffmpeg").get_ffmpeg_exe()
    assert _digest(Path(ffmpeg)) == "e7e7fb30477f717e6f55f9180a70386c62677ef8a4d4d1a5d948f4098aa3eb99"
    blender = str(Path(selected).resolve(strict=True))
    monkeypatch.setenv("MOLSYSVIEWER_JUPYTER_CYCLES_CASE", "structural-video")
    jupyter = tmp_path / "jupyter"
    run = runpy.run_path(str(Path(__file__).with_name("_jupyter_live_capture.py")))["run"]
    assert run(jupyter, profile="cycles") == 0, f"Native Jupyter diagnostics in {jupyter}"
    witness = json.loads((jupyter / "cycles-notebook.json").read_bytes())
    assert witness["projectsReopened"] == 6
    assert witness["movie"]["size_px"] == [641, 481]
    out = tmp_path / "movie.mp4"
    out.write_bytes(b"Retain previous file until a verified replacement is complete.")
    old = _digest(out)
    options = {
        "projects_path": jupyter / "prepared-movie.zip", "work_dir": tmp_path / "films",
        "blender_executable": blender, "samples": 4, "overwrite": True,
    }

    async def receive(view):
        movie = view.movie
        original, frame = view.export_state(), view.player.index
        after_two = asyncio.Event()

        def two(source):
            if source["frames_written"] == 2:
                after_two.set()

        task = asyncio.create_task(movie.export_cycles_async(out, **options, on_progress=two))
        try:
            async with asyncio.timeout(60):
                await after_two.wait()
                while not (active := _blender_children(blender)):
                    await asyncio.sleep(0.02)
        finally:
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task
        assert all(not psutil.pid_exists(pid) for pid in active)
        assert not _blender_children(blender) and movie._export_job is None
        assert _digest(out) == old
        films, = options["work_dir"].iterdir()
        assert sorted(path.name for path in films.iterdir()) == ["0000.json", "0000.png", "0001.json", "0001.png"]
        retained = [_digest(path) for path in sorted(films.glob("*.png"))]

        resumed = []
        result = await movie.export_cycles_async(out, **options, on_progress=resumed.append)
        assert [row["frame_reused"] for row in resumed] == [True, True, False, False, False, False]
        assert retained == [_digest(films / name) for name in ("0000.png", "0001.png")]
        manifest = result["manifest"]
        assert manifest["source_session_sha256"] == witness["movie"]["session_sha256"]
        assert manifest["composition"]["film_px"] == [641, 481]
        assert manifest["resolution"] == {"width": 642, "height": 482}
        assert [row["structure_index"] for row in manifest["frames"]] == [3, 4, 5, 3, 4, 5]
        assert [row["time_ms"] for row in manifest["frames"]] == list(range(0, 3000, 500))
        assert [row["sections"] for row in manifest["frames"]] == [
            row["capture"]["sections"] for row in witness["movie"]["frames"]
        ]
        assert len({_digest(path) for path in films.glob("*.png")}) == 6
        movie_size = (642, 482)
        sampling = _MovieSampling(3000, 2)
        references = _references(films, movie_size)
        decoded = await inspect_video(ffmpeg, out, sampling, references, manifest, size=movie_size)
        original_frames = _decoded_hashes(ffmpeg, out)
        assert len(original_frames) == len(set(original_frames)) == 6

        uninterrupted = tmp_path / "uninterrupted.mp4"
        clean_options = options | {"work_dir": tmp_path / "clean-films", "overwrite": False}
        clean = []
        await movie.export_cycles_async(uninterrupted, **clean_options, on_progress=clean.append)
        assert [row["frame_reused"] for row in clean] == [False] * 6
        assert _decoded_hashes(ffmpeg, uninterrupted) == original_frames
        assert sorted(_digest(path) for path in (tmp_path / "clean-films").glob("*/*.png")) == sorted(
            _digest(path) for path in films.glob("*.png")
        )

        (films / "0003.png").write_bytes(b"Damaged film")
        repaired = []
        repaired_result = await movie.export_cycles_async(out, **options, on_progress=repaired.append)
        assert [row["frame_reused"] for row in repaired] == [True, True, True, False, True, True]
        assert _decoded_hashes(ffmpeg, out) == original_frames
        repaired_manifest = repaired_result["manifest"]
        assert repaired_manifest | {"job_id": manifest["job_id"]} == manifest
        assert await inspect_video(ffmpeg, out, sampling, references, repaired_manifest, size=movie_size) == decoded
        assert view.export_state() == original and view.player.index == frame
        assert movie._export_job is None and not _blender_children(blender)

        published = _digest(out)
        movie.set_duration(3500)
        with pytest.raises(ValueError, match="intact project ZIP prepared from this Movie"):
            await movie.export_cycles_async(out, **options)
        assert movie._export_job is None and _digest(out) == published
        return {
            "manifest": repaired_manifest, "resumed_job_id": manifest["job_id"],
            "decoded": decoded, "decoded_frame_sha256": original_frames,
            "cancelled_project": 2, "cancelled_blender_pids": sorted(active), "resumed": resumed, "repaired": repaired,
            "clean": clean, "published_sha256": published,
        }

    with load_session(jupyter / "source.msv") as view:
        proof = asyncio.run(receive(view))
    (tmp_path / "video-receiving.json").write_text(json.dumps(proof, indent=2) + "\n", encoding="utf-8")
