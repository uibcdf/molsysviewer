"""Verify the moving structural sections, the native mixed clips and the recovered views."""

import json
import os
from math import sin, tau
from pathlib import Path

import pytest
from devtools.benchmarks.rendering_181l import REFERENCE, digest
from devtools.benchmarks.rendering_181l_review import summarize_181l_orbit, summarize_section_motion


def _read(path):
    return json.loads(path.read_text())


def test_motion_checks_displacement_and_timing_before_the_final_pose():
    plane = {"point": [1, 2, 3], "normal": [0.6, -0.8, 0]}
    rows = []
    time = 20
    for i in range(-9, 101):
        delta = max(1, i)
        shift = 0.30 * sin(tau * i / 100)
        point = [1 + 0.6 * shift, 2 - 0.8 * shift, 3]
        rows.append(dict(i=i, point=point, start=time, sent=time + 0.5, applied=time + delta, delta=delta))
        time += delta
    assert summarize_section_motion(rows, plane) == {"median_ms": 50.5, "p95_ms": 95, "max_ms": 100}
    for key, value, error in (
        ("point", [1, 2, 3], "translation"),
        ("i", 99, "position"),
        ("delta", 0.1, "timing"),
        ("sent", float("nan"), "timing"),
    ):
        damaged = rows.copy()
        damaged[34] = {**rows[34], key: value}
        with pytest.raises(ValueError, match=error):
            summarize_section_motion(damaged, plane)
    with pytest.raises(ValueError, match="warm-ups"):
        summarize_section_motion(rows[10:], plane)
    for bad in ({"normal": [0, 0, 0]}, {"point": [1, 2, float("nan")]}):
        with pytest.raises(ValueError, match="unit normal"):
            summarize_section_motion(rows, {**plane, **bad})


@pytest.fixture(scope="module")
def study():
    if not (root := os.environ.get("MOLSYSVIEWER_RENDERING_DATA")):
        pytest.skip("Select the moving sections and 181L control evidence")
    return Path(root) / REFERENCE.parent / "2026-12-17-181l-sections-egl"


def test_section_providers_and_normalization(study):
    inputs = _read(study / "inputs.json")
    prior = study.parent / "2026-12-17-181l-clip-egl"
    assert inputs["references"][prior.name] == digest(prior / "SHA256SUMS")
    baseline = _read(prior / "inputs.json")
    for key in ("harness", "imports", "provider_check", "molsysmt", "installed_molstar", "pci", "browser", "driver"):
        assert inputs[key] == baseline[key]
    assert len({inputs["harness"], inputs["early"], inputs["trial"]}) == 3
    files = _read(prior / "native-inputs.json")
    for prefix in ("", "verified-"):
        for provider in ("control", "section"):
            native = _read(study / f"{prefix}type-{provider}.js.json")
            host = _read(study / f"{prefix}host-{provider}.js.json")
            handler = host.pop("src/managers/handlers/scene-handlers.ts")
            assert native == host
            assert ("lib/mol-util/clip.js" in native) == bool(prefix)
            assert len(native) == (4 if prefix else 3)
            for path, entry in native.items():
                assert entry["original"] == files[f"node_modules/molstar/{path}"]
            for stamp in (handler, *native.values()):
                assert (stamp["original"] == stamp["consumed"]) == (provider == "control")
    assert 'section dispatch {"cylinders":3,"special":0,"pilot":true,"n":1}' in (study / "early.log").read_text()


@pytest.fixture(scope="module")
def intervals(study):
    return study.parent / "2026-12-17-181l-intervals-egl"


def test_interval_probe_changes_only_common_clip(study, intervals):
    reference = _read(study / "inputs.json")
    inputs = _read(intervals / "inputs.json")
    assert inputs["references"][study.name] == digest(study / "SHA256SUMS")
    for key in ("product", "harness", "imports", "provider_check", "installed_molstar", "browser", "driver"):
        assert inputs[key] == reference[key]
    assert inputs["trial"] not in (reference["trial"], reference["harness"])
    original = _read(study / "verified-type-control.js.json")
    for mode in ("control", "once"):
        native = _read(intervals / f"interval-type-{mode}.js.json")
        assert native == _read(intervals / f"interval-host-{mode}.js.json")
        assert native.keys() == original.keys()
        for path, entry in native.items():
            assert entry["original"] == original[path]["original"]
            changed = mode == "once" and path == "lib/mol-gl/shader/chunks/common-clip.glsl.js"
            assert (entry["consumed"] != entry["original"]) == changed


def _check_native_images(study, stages, expected, confirmed, failed_removal):
    from PIL import Image

    assert [s["name"] for s in stages] == list(expected)
    previous = 0
    for stage in stages:
        name, sha = stage["name"], stage["png"]
        path = study / "images" / f"{sha}.png"
        assert digest(path) == sha
        with Image.open(path) as image:
            assert image.size == (480, 360)
            if failed_removal and name == "none":
                # Preserve the first failed draw as evidence. A fresh replay must match the control.
                assert image.getextrema() == ((0, 0), (0, 0), (0, 0), (255, 255))
                assert sha != expected[name]
            else:
                assert sha == expected[name]
            if confirmed:
                assert stage["serial"] > previous
                previous = stage["serial"]
                assert tuple(stage["corner"]) == image.getpixel((0, image.height - 1))


@pytest.mark.parametrize(
    "prefix",
    [
        "cpu",
        "gpu",
        "cpu-confirmed",
        "gpu-confirmed",
        "cpu-interval",
        "gpu-interval",
        "gpu-interval-b",
        "gpu-interval-c",
    ],
)
def test_native_mixed_clips_and_recovery(study, intervals, prefix):
    device = prefix.split("-")[0]
    confirmed = prefix != device
    interval_probe = "-interval" in prefix
    folder = intervals if interval_probe else study
    baseline = _read(study / f"{device}-control-next/result.json")
    low, high = baseline["first"]["objectId"], baseline["other"]["objectId"]
    assert low != high
    assert [(c["name"], c["low"], c["high"]) for c in baseline["checks"]] == [
        ("sphere", None, high),
        ("inverted", None, high),
        ("pair", low, None),
        ("one", low, None),
        ("restored-one", low, None),
        ("none", low, high),
        ("again", low, high),
        ("restored-again", low, high),
        ("mixed", None, high),
        ("pair-again", low, None),
        ("plain", low, high),
    ]
    expected = {}
    for stage in baseline["stages"]:
        expected[stage["name"]] = stage["png"]
        if confirmed and stage["name"] == "none-clear":
            expected["none-next"] = expected["opaque"]
    assert len(expected) == 36 + int(confirmed)
    assert expected["opaque"] == expected["none"] == expected["none-clear"] == expected["restored-again"]
    assert expected["pair"] == expected["one"] == expected["restored-one"] == expected["pair-again"]
    assert expected["sphere"] == expected["mixed"] != expected["pair"]
    for mode in ("control", "once" if interval_probe else "section"):
        case = f"{prefix}-{mode}-next"
        row = _read(folder / case / "result.json")
        assert row["provider"] == mode and row["device"] == device
        assert set(row["gpus"]) == ({1} if device == "gpu" else set())
        assert row["errors"] == [] and row["remaining"] == 0
        assert row["first"] == baseline["first"] and row["other"] == baseline["other"]
        assert row["first"] == row["retained"] != row["other"] == row["again"]
        assert row["removed"] is None
        if interval_probe:
            variants = {
                s["variant"]
                for s in row["trace"]["shaders"]
                if s["interior"] and s["once"] and s["geometry"] == "cylinders"
            }
            expected_variants = {"colorWboit", "pick", "marking", "depth", "emissive", "tracing"}
            assert variants == (expected_variants if mode == "once" else set())
            assert [c.get("programs") for c in row["checks"]] == [c.get("programs") for c in baseline["checks"]]
        _check_native_images(study, row["stages"], expected, confirmed, case == "gpu-section-next")
        checks = {c["name"]: c for c in row["checks"]}
        assert len(checks) == len(row["checks"]) == 11
        for check, reference in zip(row["checks"], baseline["checks"], strict=True):
            for key in ("name", "low", "high"):
                assert check[key] == reference[key]
            if check["name"].startswith("restored-"):
                continue
            special = mode == "section" and check["name"] in ("one", "pair", "again", "pair-again")
            assert check["specialized"] == [special, special]
            clock = check["clock"]
            times = [clock[k] for k in ("start", "committed", "rendered", "picked", "highlighted")]
            assert times == sorted(times)
        assert checks["sphere"]["programs"] == 43
        assert checks["plain"]["programs"] == (67 if mode == "section" else 55)
        for name, count in (("sphere", 0), ("pair", 3), ("mixed", 3 if mode == "section" else 0)):
            clock = checks[name]["clock"]
            assert (
                sum(
                    op == "linkProgram" and clock["start"] <= start <= clock["highlighted"]
                    for op, start, *_ in row["trace"]["calls"]
                )
                == count
            )


@pytest.mark.parametrize("view", ["ordinary", "publication"])
@pytest.mark.parametrize("mode", ["control", "section", "once"])
def test_saved_msv_motion_and_recovery(study, intervals, view, mode):
    source = intervals if mode == "once" else study
    inputs = _read(source / "inputs.json")
    (pair,) = [name for name in inputs["pairs"] if name.startswith(f"{view}-{mode}-")]
    size = 0
    for cache in ("next", "reuse"):
        folder = source / f"{pair}-{cache}"
        row = _read(folder / "result.json")
        original = _read(study.parent / f"2026-12-17-181l-orbit-egl/{view}-plain-a-{cache}/result.json")
        assert row["cacheBefore"] == size
        size = row["cacheAfter"]
        assert size > 0 and row["changed"] >= 10
        assert {sample["gpu"] for sample in row["mem"]["framebuffers"]} == {1}
        for key in (
            "msv",
            "state",
            "messages",
            "xyz",
            "atomTable",
            "pt",
            "clicked",
            "cut",
            "clips",
            "mouths",
            "applied",
            "info",
            "browser",
        ):
            assert row[key] == original[key]
        study_data = row["sections"]
        assert study_data["cut"] == row["cut"]
        x, y, z = row["cut"]["point"]
        assert study_data["second"] == {
            "tag": "side-cut",
            "point": [x - 0.45, y, z],
            "normal": [1, 0, 0],
            "invert": True,
        }
        assert len(set(row["clicked"])) == 53 and row["pt"]["label"] == [82]
        images = row["images"]
        control = _read(study / f"{view}-control-a-next/result.json")
        assert images == control["images"]
        assert images["draw"] == images["one"] == images["one-moved"] == images["restored"] == original["draw_sha256"]
        assert images["pair"] == images["again"] == images["pair-moved"]
        assert len(set(images.values())) == 4
        for sha in set(images.values()) - {images["draw"]}:
            assert digest(study / "images" / f"{sha}.png") == sha
        specialized = 3 if mode == "section" else 0
        snapshots = study_data["snapshots"]
        assert [s["name"] for s in snapshots] == ["one", "pair", "inverted", "none", "again", "restored"]
        assert [(s["shader"], s["program"]) for s in snapshots] == [
            (s["shader"], s["program"]) for s in control["sections"]["snapshots"]
        ]
        for s in snapshots:
            assert s["start"] <= s["sent"] <= s["applied"]
            assert s["cylinders"] == 3 and s["special"] == (0 if s["name"] == "none" else specialized)
        hover = study_data["hover"]
        assert [s["name"] for s in hover] == ["pair", "again", "restored"]
        assert all(s["pointer"] <= s["hit"] <= s["mark"] for s in hover)
        metrics = _read(folder / "metrics.json")
        assert metrics["orbit"] == summarize_181l_orbit(row["orbit"], original["applied"]["pose"])
        assert [s["name"] for s in study_data["drags"]] == ["one", "pair"]
        for drag, tag, snap in zip(study_data["drags"], ("cut", "second"), snapshots[:2]):
            steps = study_data["moves"][drag["name"]]
            plane = study_data[tag]
            assert metrics[drag["name"]] == summarize_section_motion(steps, plane)
            assert {s["program"] for s in [*steps, drag]} == {snap["program"]}
            assert {s["shader"] for s in [*steps, drag]} == {snap["shader"]}
            assert {s["special"] for s in [*steps, drag]} == {specialized}
            assert len(drag["points"]) == 12 and drag["points"][-1] != pytest.approx(plane["point"])
            for point in drag["points"]:
                delta = [a - b for a, b in zip(point, plane["point"])]
                along = sum(a * b for a, b in zip(delta, plane["normal"]))
                assert delta == pytest.approx([along * v for v in plane["normal"]], abs=1e-8)
