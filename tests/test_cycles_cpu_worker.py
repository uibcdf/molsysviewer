"""Exercise atomic Cycles still output and cancellation of a real Blender job."""

import asyncio
import json
import os
import re
import subprocess
from pathlib import Path

import pytest
from devtools.benchmarks.cycles_cpu_worker import _read_result, render_cpu_still
from molsysviewer._private.blender_cycles_still import movie_lighting
from PIL import Image, ImageChops


@pytest.mark.parametrize(
    ("ambient", "diffuse", "world", "suns"),
    [
        (0.6, 0.6, 0.35, (2.0, 0.75, 1.3)),
        (0.3, 0.6, 0.175, (2.0, 0.75, 1.3)),
        (0.6, 0.9, 0.35, (3.0, 1.125, 1.95)),
        (0.0, 0.0, 0.0, (0.0, 0.0, 0.0)),
    ],
)
def test_movie_lighting_scales_the_ambient_and_directional_rig_independently(ambient, diffuse, world, suns):
    strength, energies = movie_lighting({"ambient": ambient, "diffuse": diffuse})
    assert strength == pytest.approx(world)
    assert energies == pytest.approx(suns)


@pytest.mark.parametrize(
    "lighting",
    [
        {"ambient": 0.6},
        {"ambient": True, "diffuse": 0.6},
        {"ambient": 0.6, "diffuse": float("nan")},
        {"ambient": 0.6, "diffuse": 1.1},
    ],
)
def test_movie_lighting_rejects_incomplete_and_invalid_inputs(lighting):
    with pytest.raises(ValueError, match="ambient and diffuse intensities"):
        movie_lighting(lighting)


def test_missing_selected_blender_preserves_an_existing_output(tmp_path):
    out = tmp_path / "previous.png"
    out.write_bytes(b"previous image bytes")
    with pytest.raises(FileNotFoundError, match="Select the Blender 4.5 LTS executable"):
        asyncio.run(render_cpu_still(tmp_path / "missing", tmp_path / "scene.blend", out, overwrite=True))
    assert out.read_bytes() == b"previous image bytes"
    assert set(tmp_path.iterdir()) == {out}


def test_invalid_png_cannot_become_a_successful_cycles_result(tmp_path):
    request = {"size_px": [200, 150], "threads": 2, "samples": 6, "seed": 181}
    (tmp_path / "render.json").write_text(
        json.dumps(
            request
            | {
                "schema": "molsysviewer.cycles-cpu-still@1",
                "engine": "CYCLES",
                "device": "CPU",
                "film_transparent": True,
            }
        )
    )
    (tmp_path / "still.png").write_bytes(b"\x89PNG\r\n\x1a\n" + bytes(120))
    with pytest.raises(ValueError, match="Invalid Cycles still output"):
        _read_result(tmp_path, request)


@pytest.fixture
def installed_blender_project():
    if not (selected := os.environ.get("MOLSYSVIEWER_181L_BLENDER")):
        pytest.skip("Select a real Blender executable for the optional Cycles CPU gate")
    data = Path(os.environ["MOLSYSVIEWER_RENDERING_DATA"])
    project = data / "qualification/pre-1.0/2026-12-20-181l-editable-blender/181L.blend"
    return Path(selected).resolve(strict=True), project.resolve(strict=True)


def test_real_cycles_cpu_cancels_after_sampling_and_retries(installed_blender_project, tmp_path, monkeypatch):
    executable, project = installed_blender_project
    monkeypatch.setenv("PWD", str(tmp_path.parent))
    out = tmp_path / "still.png"
    config = {"width": 256, "height": 192, "threads": 2, "timeout": 45}

    async def exercise():
        reference = await render_cpu_still(executable, project, out, samples=6, **config)
        assert reference["device"] == "CPU" and reference["samples"] == 6 and reference["film_transparent"]
        assert reference["source"]["pdb_id"] == "181L"
        assert reference["source"]["frame"] == reference["source"]["source_frame"] == 0
        with Image.open(out) as image:
            assert image.size == (256, 192) and image.mode == "RGBA"
            assert image.getchannel("A").getextrema() == (0, 255)
            assert {"File", "Date", "RenderTime", "exif"}.isdisjoint(image.info)
            opaque_reference = image.copy()
        previous = out.read_bytes()
        sampling = asyncio.Event()
        observed = []

        def find_sample(pid, line):
            if re.search(r"\bSample\s+[1-9]\d*/512\b", line) and not observed:
                observed.append(pid)
                sampling.set()

        worker = asyncio.create_task(
            render_cpu_still(executable, project, out, samples=512, overwrite=True, on_line=find_sample, **config)
        )
        started = asyncio.create_task(sampling.wait())
        try:
            done, _ = await asyncio.wait((worker, started), timeout=35, return_when=asyncio.FIRST_COMPLETED)
            if worker in done:
                await worker
            assert observed and worker.cancel()
            with pytest.raises(asyncio.CancelledError):
                await worker
        finally:
            started.cancel()
            if not worker.done():
                worker.cancel()
            await asyncio.gather(started, worker, return_exceptions=True)
        with pytest.raises(ProcessLookupError):
            os.kill(observed[0], 0)
        assert out.read_bytes() == previous
        assert set(tmp_path.iterdir()) == {out}
        retry = await render_cpu_still(executable, project, out, samples=6, overwrite=True, **config)
        assert retry == reference
        with Image.open(out) as image:
            assert ImageChops.difference(opaque_reference.convert("RGB"), image.convert("RGB")).getbbox() is None
            assert ImageChops.difference(opaque_reference.getchannel("A"), image.getchannel("A")).getbbox() is None

    asyncio.run(exercise())


def test_blender_error_and_timeout_retire_staging(installed_blender_project, tmp_path):
    executable, project = installed_blender_project
    invalid = tmp_path / "invalid.blend"
    invalid.write_bytes(b"incomplete native project")
    out = tmp_path / "still.png"
    out.write_bytes(b"previous image bytes")
    with pytest.raises(subprocess.CalledProcessError) as child:
        asyncio.run(render_cpu_still(executable, invalid, out, overwrite=True, threads=1))
    assert "file" in child.value.stderr.lower()
    with pytest.raises(TimeoutError):
        asyncio.run(render_cpu_still(executable, project, out, overwrite=True, threads=1, timeout=0.05))
    assert set(tmp_path.iterdir()) == {invalid, out}
    assert out.read_bytes() == b"previous image bytes"
