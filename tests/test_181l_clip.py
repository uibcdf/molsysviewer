"""Check the isolated single-plane experiment against the two 181L controls."""

import json
import os
from pathlib import Path

import pytest
from devtools.benchmarks.rendering_181l import REFERENCE, digest
from devtools.benchmarks.rendering_181l_review import summarize_181l_orbit


def _read(path):
    return json.loads(path.read_text())


@pytest.fixture(scope="module")
def study():
    if not (root := os.environ.get("MOLSYSVIEWER_RENDERING_DATA")):
        pytest.skip("Select the 181L clip experiment and original orbits")
    return Path(root) / REFERENCE.parent / "2026-12-17-181l-clip-egl"


def test_clip_builds_and_inputs(study):
    reference = study.parent / "2026-12-17-181l-orbit-egl"
    inputs = _read(study / "inputs.json")
    baseline = _read(reference / "inputs.json")
    assert inputs["references"][reference.name] == digest(reference / "SHA256SUMS")
    assert inputs["trial"] != inputs["harness"]
    for key in ("harness", "installed_molstar", "imports", "provider_check", "molsysmt", "pci", "driver", "browser"):
        assert inputs[key] == baseline[key]
    assert inputs["native_sources"] == digest(study / "native-inputs.json")
    files = _read(study / "native-inputs.json")
    control = _read(study / "native-control.js.json")
    trial = _read(study / "native-single.js.json")
    assert (
        control.keys()
        == trial.keys()
        == {
            "lib/mol-gl/shader/chunks/common-clip.glsl.js",
            "lib/mol-gl/renderable/cylinders.js",
            "lib/mol-geo/geometry/cylinders/cylinders.js",
        }
    )
    for path, stamps in control.items():
        assert stamps["original"] == stamps["consumed"] == files[f"node_modules/molstar/{path}"]
        assert trial[path]["original"] == stamps["original"] != trial[path]["consumed"]


def _native(study, case):
    folder = study / case
    row = _read(folder / "result.json")
    assert not row["errors"] and row["remaining"] == 0
    assert row["first"] == row["retained"] != row["other"] == row["again"]
    assert row["removed"] is None
    if row["device"] == "gpu":
        assert set(row["gpus"]) == {1} and "2080 Ti" in row["renderer"]
    else:
        assert row["device"] == "cpu" and "SwiftShader" in row["renderer"]
    frames = {stage["name"]: stage["png"] for stage in row["stages"]}
    assert len(frames) == len(row["stages"])
    for sha in set(frames.values()):
        assert digest(study / "images" / f"{sha}.png") == sha
    assert frames["opaque"] == frames["cleared"] == frames["recovered"]
    assert len({frames[k] for k in ("opaque", "crossing", "marked")}) == 3
    return row, frames


@pytest.mark.parametrize("replicate", "abc")
@pytest.mark.parametrize("provider", ["plain", "plane", "single"])
def test_plane_cost_at_identical_pixels(study, replicate, provider):
    name = f"gpu-single-{replicate}-plane" if provider == "single" else f"gpu-{replicate}-{provider}"
    assert _read(study / "inputs.json")["native"].count(name) == 1
    _, original = _native(study, "gpu-a-plain-next")
    size = 0
    for cache in ("next", "reuse"):
        case = f"{name}-{cache}"
        row, frames = _native(study, case)
        assert frames == original
        assert int((study / case / "cache-bytes.txt").read_text()) == size
        size = int((study / case / "after.txt").read_text())
        assert size > 0
        start = [0, "pixel", 0, 0] if provider == "plain" else [1, "pixel", 1, 20]
        assert row["clips"] == [[start] * 2, [[1, "pixel", 1, 0.25]] * 2, [start] * 2]
        clock = row["clock"]
        assert clock["begin"] < clock["ready"] <= clock["pointer"] < clock["hit"] < clock["read"]
        # When starting without a plane, a later crossing needs a second pick program.
        trace = row["trace"]
        for variant, begin, end in (("pick", "pointer", "hit"), ("marking", "hit", "read")):
            matches = []
            for p in trace["programs"]:
                if not clock[begin] <= p.get("firstDraw", -1) <= clock[end]:
                    continue
                shaders = [trace["shaders"][i] for i in p["shaders"]]
                if len(shaders) == 2 and all(s["geometry"] == "cylinders" and s["variant"] == variant for s in shaders):
                    matches.append(p)
                    assert all(s.get("single", False) == (provider == "single") for s in shaders)
            (program,) = matches
            calls = [e for e in trace["calls"] if e[3] == program["id"]]
            (lookup,) = [e for e in calls if e[0] == "getUniformLocation" and e[4] == "uDrawId"]
            assert clock[begin] <= lookup[1] <= lookup[2] <= program["firstDraw"]


@pytest.mark.parametrize("device", ["gpu", "cpu"])
def test_changing_object_type_and_restoring_context(study, device):
    reference, expected = _native(study, f"{device}-control-next")
    trial, images = _native(study, f"{device}-single-next")
    assert images == expected
    assert images["restored-one"] == images["one"] == images["crossing"]
    assert images["restored-again"] == images["again"] == images["opaque"]
    for record in (reference, trial):
        low, high = (record[key]["objectId"] for key in ("first", "other"))
        assert [(r["name"], r["low"], r["high"]) for r in record["checks"]] == [
            ("sphere", None, high),
            ("inverted", None, high),
            ("pair", low, None),
            ("one", low, None),
            ("restored-one", low, None),
            ("none", low, high),
            ("again", low, high),
            ("restored-again", low, high),
        ]
        for check in record["checks"]:
            if "clock" in check:
                name = check["name"]
                assert images[name + "-mark"] != images[name] == images[name + "-clear"]
                clock = check["clock"]
                times = [clock[k] for k in ("start", "committed", "rendered", "picked", "highlighted")]
                assert times == sorted(times)
                if name in ("sphere", "pair"):
                    trace = record["trace"]
                    linked = [
                        trace["programs"][e[3]]
                        for e in trace["calls"]
                        if e[0] == "linkProgram" and times[0] <= e[1] < times[-1]
                    ]
                    # The control can reuse the same one-object programs for the sphere.
                    if name == "sphere" and record is reference:
                        assert not linked
                    else:
                        assert len(linked) == 3
                        shaders = [trace["shaders"][i] for p in linked for i in p["shaders"]]
                        assert len(shaders) == 6 and {s["geometry"] for s in shaders} == {"cylinders"}
                        assert {s["variant"] for s in shaders} == {"colorWboit", "pick", "marking"}
                        assert not any(s["single"] for s in shaders)


@pytest.mark.parametrize("view", ["ordinary", "publication"])
@pytest.mark.parametrize("run", ["plain-d", "narrow-a", "narrow-b", "narrow-c"])
def test_same_msv_cut_and_first_wall_hit(study, view, run):
    reference = study.parent / "2026-12-17-181l-orbit-egl"
    assert _read(study / "inputs.json")["pairs"].count(f"{view}-{run}") == 1
    size = 0
    for cache in ("next", "reuse"):
        original = _read(reference / f"{view}-plain-a-{cache}/result.json")
        case = study / f"{view}-{run}-{cache}"
        row = _read(case / "result.json")
        assert row["cacheBefore"] == size
        size = row["cacheAfter"]
        assert size > 0 and row["changed"] >= 10
        assert {r["gpu"] for r in row["mem"]["framebuffers"]} == {1}
        for key in (
            "msv",
            "messages",
            "state",
            "atomTable",
            "xyz",
            "cut",
            "clips",
            "mouths",
            "clicked",
            "applied",
            "pt",
            "browser",
            "info",
            "draw_sha256",
        ):
            assert row[key] == original[key]
        assert len(set(row["clicked"])) == 53 and row["pt"]["label"] == [82]
        page = row["page"]
        assert page["applied"] < page["pointer"] <= page["hit"] <= page["mark"] <= page["read"] < page["clear"]
        assert "trace" not in row["orbit"]
        metrics = summarize_181l_orbit(row["orbit"], original["applied"]["pose"])
        assert metrics == _read(case / "metrics.json")
