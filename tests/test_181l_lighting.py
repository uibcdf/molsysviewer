"""Replay the saved 181L PNG lighting evidence without a browser or display."""

import json
import os
from pathlib import Path

import numpy as np
import pytest
from devtools.benchmarks.rendering_181l import REFERENCE, digest


def _read(path):
    return json.loads(path.read_text())


@pytest.fixture(scope="module")
def lighting():
    if not (root := os.environ.get("MOLSYSVIEWER_RENDERING_DATA")):
        pytest.skip("Select the shared lighting records and original MSVs")
    return Path(root) / REFERENCE.parent / "2026-12-17-181l-lighting"


def _rgb(root, sha):
    from PIL import Image

    path = root / "images" / f"{sha}.png"
    assert digest(path) == sha
    with Image.open(path) as image:
        assert image.size == (320, 240)
        return np.asarray(image.convert("RGB"), dtype=np.int16)


@pytest.mark.parametrize("folder", ["final-sw", "final-egl", "reverse-egl"])
def test_181l_native_passes_and_pixel_recovery(lighting, folder):
    software = folder == "final-sw"
    directory = lighting / folder
    source = Path(os.environ["MOLSYSVIEWER_RENDERING_DATA"]) / "qualification/0.25/visual"
    for mode in ("wall", "solid", "wireframe", "levels"):
        trials = {(route, 4, "repeatable") for route in ("ordinary", "cancellable")}
        if mode == "wall" and not software:
            trials.update((route, 4, "adaptive") for route in ("ordinary", "cancellable"))
            trials.update(("cancellable", n, "repeatable") for n in (16, 64, 256))
        ordinary, lit = set(), set()
        for route, count, policy in trials:
            record = _read(directory / f"{mode}-{route}-{count}-{policy}.json")
            assert (record["mode"], record["route"]) == (mode, route)
            assert record["scene"] == digest(source / f"181L-{mode}.msv")
            assert ("SwiftShader" if software else "RTX 2080 Ti") in record["renderer"]
            assert record["options"]["sampleLevel"] == 2
            settings = record["illumination"]
            assert settings["enabled"] and settings["denoise"]
            assert 2 ** settings["maxIterations"] == count
            assert (settings["targetFps"] == 0) == (policy == "repeatable")
            images = record["images"]
            assert [i["stage"] for i in images] == ["ordinary", "ssgi", "restored"]
            assert [i["ordinary"] for i in images] == [1, 0, 1]
            assert [i["iterations"] for i in images] == [[], list(range(1, count + 1)), []]
            assert all(i["reads"] == 1 and i["ms"] > 0 for i in images)
            before, traced, after = images
            assert before["sha256"] == after["sha256"]
            assert before["rays"] == after["rays"] == []
            ordinary.add(before["sha256"])
            delta = abs(_rgb(lighting, before["sha256"]) - _rgb(lighting, traced["sha256"]))
            assert np.count_nonzero(delta.max(axis=-1) > 3) == record["changed"] > 0
            rays = traced["rays"]
            assert [r["iteration"] for r in rays] == list(range(count))
            assert all(r["rendersPerFrame"] == 1 for r in rays)
            if policy == "repeatable":
                assert [r["steps"] for r in rays] == [min(16 + i, 32) for i in range(count)]
                assert [r["refineSteps"] for r in rays] == [min(4, max(1, i - 15)) for i in range(count)]
                if count == 4:
                    lit.add(traced["sha256"])
        assert len(ordinary) == len(lit) == 1


def test_181l_four_iterations_alone_do_not_determine_pixels(lighting):
    def image(folder, route, policy):
        return _read(lighting / folder / f"wall-{route}-4-{policy}.json")["images"][1]

    first = image("final-egl", "ordinary", "adaptive")
    second = image("final-egl", "cancellable", "adaptive")
    assert [r["steps"] for r in first["rays"]] == [16, 16, 17, 18]
    assert [r["steps"] for r in second["rays"]] == [16, 17, 18, 19]
    assert first["sha256"] != second["sha256"]
    cold = image("reverse-egl", "ordinary", "repeatable")
    for row in (first, cold):
        assert row["rays"][1]["at"] - row["rays"][0]["at"] > 300
    assert (
        np.count_nonzero(abs(_rgb(lighting, first["sha256"]) - _rgb(lighting, second["sha256"])).max(axis=-1) > 3)
        == 3481
    )
    for folder in ("final-egl", "reverse-egl"):
        for route in ("ordinary", "cancellable"):
            assert image(folder, route, "repeatable")["sha256"] == second["sha256"]


def test_181l_egl_wall_convergence_with_reversed_order(lighting):
    series = []
    for folder in ("final-egl", "reverse-egl"):
        trial = lighting / folder
        assert (trial / "cache-bytes.txt").read_text().strip() == "0"
        images = [_read(trial / f"wall-cancellable-{n}-repeatable.json")["images"][1] for n in (4, 16, 64, 256)]
        series.append([image["sha256"] for image in images])
    assert series[0] == series[1]
    *samples, reference = [_rgb(lighting, sha) for sha in series[0]]
    assert [np.count_nonzero(abs(x - reference).max(axis=-1) > 3) for x in samples] == [15217, 10773, 2114]
