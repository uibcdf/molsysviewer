"""Check both 181L cameras throughout the orbit and after the first wall interaction."""

import json
import os
from math import cos, sin, tau
from pathlib import Path
from statistics import median

import pytest
from devtools.benchmarks.rendering_181l import PUBLICATION_CAMERA, REFERENCE, digest
from devtools.benchmarks.rendering_181l_review import summarize_181l_orbit


def _read(path):
    return json.loads(path.read_text())


def _publication_orbit():
    camera = PUBLICATION_CAMERA
    poses = []
    for i in range(-9, 101):
        angle = tau * i / 100
        pose = {"target": camera["target"].copy()}
        for key, origin in (("up", [0, 0, 0]), ("position", camera["target"])):
            x, y, z = (a - b for a, b in zip(camera[key], origin))
            vector = [x * cos(angle) + z * sin(angle), y, z * cos(angle) - x * sin(angle)]
            pose[key] = [a + b for a, b in zip(vector, origin)]
        poses.append(pose)
    return {"poses": poses, "intervals": list(range(100, 0, -1))}


def test_orbit_requires_the_whole_path_even_when_the_final_view_matches():
    row = _publication_orbit()
    assert summarize_181l_orbit(row, PUBLICATION_CAMERA) == {"median_ms": 50.5, "p95_ms": 95, "max_ms": 100}
    for step, key in ((0, "up"), (34, "position"), (59, "target")):
        damaged = _publication_orbit()
        damaged["poses"][step][key][0] += 0.001
        with pytest.raises(ValueError, match=key):
            summarize_181l_orbit(damaged, PUBLICATION_CAMERA)
    with pytest.raises(ValueError, match="Missing"):
        summarize_181l_orbit({**row, "poses": row["poses"][10:]}, PUBLICATION_CAMERA)


@pytest.mark.parametrize("value", [0, -1, True, float("inf"), float("nan")])
def test_invalid_interval_cannot_be_hidden_by_percentile(value):
    row = _publication_orbit()
    row["intervals"][99] = value
    with pytest.raises(ValueError, match="confirmed draw"):
        summarize_181l_orbit(row, PUBLICATION_CAMERA)


@pytest.fixture(scope="module")
def study():
    if not (data := os.environ.get("MOLSYSVIEWER_RENDERING_DATA")):
        pytest.skip("Select the 181L openings, draw and orbit evidence")
    return Path(data) / REFERENCE.parent / "2026-12-17-181l-orbit-egl"


def test_orbit_inputs_and_device(study):
    inputs = _read(study / "inputs.json")
    control = _read(study.parent / "2026-12-16-181l-draw-egl/inputs.json")
    for key in (
        "browser",
        "driver",
        "pci",
        "installed_molstar",
        "harness",
        "imports",
        "provider_check",
        "provider_base",
    ):
        assert inputs[key] == control[key]
    for folder in ("181l-draw", "tctim-cadence"):
        source = f"2026-12-16-{folder}-egl"
        assert inputs["references"][source] == digest(study.parent / source / "SHA256SUMS")
    assert len(inputs["pairs"]) == 12


@pytest.mark.parametrize("view", ["ordinary", "publication"])
@pytest.mark.parametrize("mode", ["plain", "timed"])
@pytest.mark.parametrize("replicate", "abc")
def test_motion_and_first_wall_hover(study, view, mode, replicate):
    target = _read(study.parent / f"2026-12-16-181l-open-egl/{view}-target/result.json")
    name = f"{view}-{mode}-{replicate}"
    assert _read(study / "inputs.json")["pairs"].count(name) == 1
    size = 0
    for cache in ("next", "reuse"):
        folder = study / f"{name}-{cache}"
        row = _read(folder / "result.json")
        assert row["cacheBefore"] == size
        size = row["cacheAfter"]
        assert size > 0
        for key in (
            "browser",
            "info",
            "msv",
            "atomTable",
            "xyz",
            "state",
            "messages",
            "pt",
            "clicked",
            "cut",
            "clips",
            "mouths",
            "applied",
        ):
            assert row[key] == target[key]
        assert row["pt"]["label"] == [82] and row["pt"]["layer"]["count"] == len(row["mouths"]) == 2
        assert row["clicked"] == row["pt"]["lining"] and len(set(row["clicked"])) == 53
        assert len(row["clips"]) == 10 and row["changed"] >= 10
        assert {sample["gpu"] for sample in row["mem"]["framebuffers"]} == {1}
        page = row["page"]
        order = [page[key] for key in ("applied", "pointer", "hit", "mark", "read", "exit", "empty", "clear")]
        assert order == sorted(order)
        orbit = row["orbit"]
        assert page["pointer"] - page["applied"] >= sum(orbit["intervals"])
        assert ("trace" in orbit) == (mode == "timed")
        timings = summarize_181l_orbit(orbit, target["applied"]["pose"])
        assert timings == _read(folder / "metrics.json")
        if mode == "timed":
            frames = orbit["trace"]["frames"]
            intervals = [b["at"] - a["at"] for a, b in zip(frames[10:], frames[11:])]
            assert timings["trace"]["median_ms"]["draw"] == median(intervals) == timings["median_ms"]
            assert timings["trace"]["p95_ms"]["draw"] == sorted(intervals)[94] == timings["p95_ms"]
        original = study.parent / f"2026-12-16-181l-draw-egl/{view}-priorpx-{cache}/draw.png"
        assert row["draw_sha256"] == digest(original)
