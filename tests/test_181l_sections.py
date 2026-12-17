"""Verify the moving structural sections, the native mixed clips and the recovered views."""

import gzip
import hashlib
import json
import os
from math import sin, tau
from pathlib import Path

import pytest
from devtools.benchmarks.rendering_181l import REFERENCE, digest
from devtools.benchmarks.rendering_181l_review import (
    summarize_181l_orbit,
    summarize_section_motion,
    summarize_section_trace,
)
from devtools.benchmarks.section_timing import section_costs, section_drag, section_waits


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


@pytest.fixture(scope="module")
def interior(study):
    return study.parent / "2026-12-17-181l-interior-egl"


@pytest.fixture(scope="module")
def proxy(study):
    return study.parent / "2026-12-17-181l-proxy-egl"


def test_interior_builds_and_failed_control(study, intervals, interior):
    inputs = _read(interior / "inputs.json")
    for ref in (study, intervals):
        assert inputs["references"][ref.name] == digest(ref / "SHA256SUMS")
        assert inputs["harness"] == _read(ref / "inputs.json")["harness"]
    assert inputs["trial"] != inputs["harness"]
    assert inputs["upstream"] == "30d4104dfdd825e729931370c2bce934a967b86d"
    original = _read(interior / "body-type-control.js.json")
    for mode in ("control", "shared"):
        native = _read(interior / f"body-type-{mode}.js.json")
        assert native == _read(interior / f"body-host-{mode}.js.json")
        assert native == _read(interior / f"caps-type-{mode}.js.json")
        assert native.keys() == original.keys()
        for path, hashes in native.items():
            assert hashes["original"] == original[path]["original"]
            changed = mode == "shared" and path == "lib/mol-gl/shader/cylinders.frag.js"
            assert (hashes["original"] != hashes["consumed"]) == changed
    assert "page.evaluate: Error: GL error" in (interior / "failed.log").read_text()
    assert inputs["failed"] == "publication-control-d-next"
    assert set(inputs["partial"]) == {"draw", "one", "one-moved", "pair", "pair-moved", "inverted"}
    expected = _read(study / "publication-control-a-next/result.json")["images"]
    assert all(expected[k] == sha for k, sha in inputs["partial"].items())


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
        "cpu-body-a",
        "gpu-body-a",
        "gpu-body-b",
        "gpu-body-c",
        "cpu-native",
        "gpu-native",
        "cpu-camera",
        "gpu-camera",
    ],
)
def test_native_mixed_clips_and_recovery(study, intervals, interior, proxy, prefix):
    device = prefix.split("-")[0]
    confirmed = prefix != device
    if "-interval" in prefix:
        folder, pilot = intervals, "once"
    elif "-body" in prefix:
        folder, pilot = interior, "shared"
    elif "-native" in prefix:
        folder, pilot = interior / "sync", "sync"
    elif "-camera" in prefix:
        folder, pilot = proxy, "near"
        prefix = f"{device}-native"
    else:
        folder, pilot = study, "section"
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
    for mode in (pilot,) if pilot in ("sync", "near") else ("control", pilot):
        case = f"{prefix}-{mode}-next"
        row = _read(folder / case / "result.json")
        assert row["provider"] == mode and row["device"] == device
        assert set(row["gpus"]) == ({1} if device == "gpu" else set())
        assert row["errors"] == [] and row["remaining"] == 0
        assert row["first"] == baseline["first"] and row["other"] == baseline["other"]
        assert row["first"] == row["retained"] != row["other"] == row["again"]
        assert row["removed"] is None
        if pilot == "once":
            variants = {
                s["variant"]
                for s in row["trace"]["shaders"]
                if s["interior"] and s["once"] and s["geometry"] == "cylinders"
            }
            expected_variants = {"colorWboit", "pick", "marking", "depth", "emissive", "tracing"}
            assert variants == (expected_variants if mode == "once" else set())
        if pilot != "section":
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
    _check_saved_pair(study, source, pair)


def test_interior_motion_and_recovery(study, interior):
    pairs = _read(interior / "inputs.json")["pairs"]
    assert len(set(pairs)) == 7
    for view in ("ordinary", "publication"):
        assert {f"{view}-shared-a", f"{view}-shared-b"} <= set(pairs)
    for pair in pairs:
        _check_saved_pair(study, interior, pair)


def test_section_removal_during_draw(study, interior):
    source = interior / "sync"
    metadata = _read(source / "inputs.json")
    assert metadata["replica"] == "publication-sync-b"
    assert metadata["partial"] == _read(interior / "inputs.json")["partial"]
    failure = (source / "publication-shared-a-next/service.log").read_text()
    assert "page.evaluate: Error: GL error" in failure and "status=1/FAILURE" in failure
    for pair in ("publication-sync-a", "ordinary-sync-a", metadata["replica"]):
        _check_saved_pair(study, source, pair)
    for pair, count in (("publication-trace-a", 11), ("publication-trace-b", 0)):
        _check_saved_pair(study, source, pair, stress=True)
        log = (source / f"{pair}-next/service.log").read_text()
        assert log.count(" none\n") == 38
        assert log.count("GL-failure") == log.count("none applied 1281 false") == count
        assert log.count("INVALID_VALUE") == count * 18
        assert "pixels differ" not in log and "Verified 93 loaded provider modules" in log


def _check_saved_pair(study, source, pair, *, stress=False, resource_offsets=None):
    view, mode, _ = pair.split("-")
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
        sequence = ["one", "pair", "inverted", "none", "again", "restored"]
        if stress:
            sequence.extend(["inverted", "none", "again"] * 18 + ["restored"])
        assert [s["name"] for s in snapshots] == sequence
        reference = {s["name"]: (s["shader"], s["program"]) for s in control["sections"]["snapshots"]}
        ds, dp = (resource_offsets or {}).get(folder.name, (0, 0))
        if resource_offsets is not None:
            initial = study_data["initial"]
            assert (initial["shader"] - ds, initial["program"] - dp) == reference["one"]
        assert [(s["shader"] - ds, s["program"] - dp) for s in snapshots] == [reference[name] for name in sequence]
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
            if mode == "pace":
                assert 1 <= len(drag["points"]) <= 60
            else:
                assert len(drag["points"]) == 12
            assert drag["points"][-1] != pytest.approx(plane["point"])
            for point in drag["points"]:
                delta = [a - b for a, b in zip(point, plane["point"])]
                along = sum(a * b for a, b in zip(delta, plane["normal"]))
                assert delta == pytest.approx([along * v for v in plane["normal"]], abs=1e-8)


@pytest.mark.parametrize("device", ["gpu", "cpu"])
def test_draw_before_clip_removal_is_committed(interior, device):
    empty = ["uniform1iv", "uniform1iv", "uniform3fv", "uniform4fv", "uniform3fv", "uniformMatrix4fv"]
    for mode, count, error, uploads in (("plain", 0, 1281, empty), ("sync", 1, 0, [])):
        row = _read(interior / f"sync/{device}-between-{mode}-next/result.json")
        assert row["provider"] == mode and row["device"] == device
        assert not row["errors"] and row["remaining"] == 0
        assert row["rows"][-2:] == [
            {"name": "between", "err": error, "uploads": uploads, "count": count},
            {"name": "after", "err": 0},
        ]
        images = {s["name"]: s["png"] for s in row["stages"]}
        assert images["front"] == images["between"] != images["after"] == images["base"]
        for sha in images.values():
            assert digest(interior / "caps" / f"{sha}.png") == sha


@pytest.mark.parametrize("device", ["gpu", "cpu"])
def test_interior_end_caps_and_depth(interior, device):
    def load(mode):
        row = _read(interior / f"{device}-frustum-{mode}-next/result.json")
        assert row["provider"] == mode and row["device"] == device
        assert set(row["gpus"]) == ({1} if device == "gpu" else set())
        assert not row["errors"] and row["remaining"] == 0
        assert len(row["stages"]) == len(row["rows"]) == 13
        return row

    control, shared = load("control"), load("shared")
    combined = _read(interior / f"sync/{device}-end-sync-next/result.json")
    assert combined["rows"] == control["rows"] and combined["stages"] == control["stages"]
    assert not combined["errors"] and combined["remaining"] == 0
    assert control["rows"] == shared["rows"]
    assert control["stages"] == shared["stages"]
    stages = {s["name"]: s for s in shared["stages"]}
    rows = {r["name"]: r for r in shared["rows"]}
    assert len(stages) == 13 and stages.keys() == rows.keys()
    for name, stage in stages.items():
        assert digest(interior / "caps" / f"{stage['png']}.png") == stage["png"]
        if name == "transparent":
            assert rows[name]["alpha"] == 0.45 and stage["front"] is stage["back"] is None
            continue
        for side in ("front", "back"):
            sha = stage[side]["sha"]
            pixels = gzip.decompress((interior / "caps" / f"{sha}.rgba.gz").read_bytes())
            assert len(pixels) == 480 * 360 * 4 and hashlib.sha256(pixels).hexdigest() == sha
            for point, value in zip(rows[name]["points"], stage[side]["values"], strict=True):
                offset = 4 * (int(point[1]) * 480 + int(point[0]))
                assert int.from_bytes(pixels[offset : offset + 4], "little") / 2**32 == value
    # The original vertex shader loses coverage at the tight far limit on both devices.
    assert rows["tight"]["picks"] == [0, 1, 2, None]
    assert rows["tight-near"]["picks"] == [None] * 4
    for a, b in (("tight", "far"), ("tight-near", "near")):
        assert rows[a]["near"] == rows[b]["near"] and rows[a]["far"] < rows[b]["far"]
        assert [p[:2] for p in rows[a]["points"]] == [p[:2] for p in rows[b]["points"]]
    for name in rows.keys() - {"transparent", "tight", "tight-near"}:
        assert rows[name]["picks"] == [0, 1, 2, 3]
    for key in ("front", "back", "png"):
        assert stages["base"][key] == stages["restored"][key]
        assert stages["back"][key] == stages["opaque"][key]
    assert stages["transparent"]["png"] != stages["opaque"]["png"]
    # All four centre rays survive the cut. Off-centre rays can disappear entirely.
    assert stages["front"]["back"]["values"] == stages["base"]["back"]["values"]
    assert stages["back"]["front"]["values"] == stages["base"]["front"]["values"]
    for name, side in (("front", "front"), ("back", "back"), ("near-cut", "front"), ("perspective", "front")):
        projected = [p[2] for p in rows[name]["points"]]
        assert stages[name][side]["values"] == pytest.approx(projected, abs=2e-6)
    assert all(0 < depth < 1e-6 for depth in stages["near"]["front"]["values"])
    assert not rows["hollow"]["solid"] and stages["hollow"]["png"] != stages["front"]["png"]


def test_near_plane_181l_replay(study, interior, proxy):
    inputs = _read(proxy / "inputs.json")
    assert inputs["interior"] == digest(interior / "SHA256SUMS")
    assert inputs["pairs"] == ["ordinary-near-a", "publication-near-a", "publication-near-b"]
    for pair in inputs["pairs"]:
        _check_saved_pair(study, proxy, pair)


@pytest.mark.parametrize("device", ["gpu", "cpu"])
def test_near_plane_coverage_and_true_far_rejection(interior, proxy, device):
    def load(case):
        row = _read(proxy / f"{device}-{case}-next/result.json")
        assert row["device"] == device and row["provider"] == case.split("-")[-1]
        assert set(row["gpus"]) == ({1} if device == "gpu" else set())
        assert not row["errors"] and row["remaining"] == 0
        for stage in row["stages"]:
            for key in ("png", "front", "back"):
                if stage[key] is None:
                    continue
                sha = stage[key] if key == "png" else stage[key]["sha"]
                name = sha + (".png" if key == "png" else ".rgba.gz")
                path = proxy / "buffers" / name
                if not path.exists():
                    path = interior / "caps" / name
                data = path.read_bytes()
                if key != "png":
                    data = gzip.decompress(data)
                    assert len(data) == 480 * 360 * 4
                assert hashlib.sha256(data).hexdigest() == sha
        return row

    current = load("proxy-near")
    baseline = _read(interior / f"sync/{device}-end-sync-next/result.json")
    assert current["stages"][2:] == baseline["stages"][2:]
    assert current["rows"][2:] == baseline["rows"][2:]
    for before, after in zip(baseline["rows"][:2], current["rows"][:2], strict=True):
        assert None in before["picks"]
        assert after == {**before, "picks": [0, 1, 2, 3]}
    images = {s["name"]: s["png"] for s in current["stages"]}
    assert images["tight-near"] == images["near"]
    if device == "gpu":
        assert images["tight"] == images["far"]

    # The box is only a proxy. Actual hits outside the depth range must still disappear.
    original, updated = load("plane-sync"), load("plane-near")
    assert original["rows"] == updated["rows"] and original["stages"] == updated["stages"]
    for index, mode in ((0, "orthographic"), (3, "perspective")):
        opened, cut, restored = updated["rows"][index : index + 3]
        assert opened["mode"] == cut["mode"] == restored["mode"] == mode
        assert (opened["near"], opened["far"], cut["near"], cut["far"]) == (11, 29, 16, 24)
        # In perspective the nearer cylinder overlaps the last centre until it is clipped.
        assert opened["picks"] == restored["picks"] == [0, 1, 2, 3 if index == 0 else 2]
        assert cut["picks"] == [None, 1, None, 3]
        first, middle, last = updated["stages"][index : index + 3]
        for field in ("png", "front", "back"):
            assert first[field] == last[field] != middle[field]
        front, back = (middle[side]["values"] for side in ("front", "back"))
        assert front[0] == back[0] == front[2] == back[2] == back[3] == 0
        assert 0 < front[1] < back[1] < front[3] < 1


def test_section_trace_keeps_delivery_update_and_gpu_time_separate():
    plane = {"point": [0, 0, 0], "normal": [0, 0, 1]}
    rows, frames, events = [], [], []
    for step in range(-10, 101):
        start = (step + 10) * 17
        frames.append(
            dict(
                step=step,
                enter=start + 11,
                at=start + 14,
                leave=start + 16,
                clock=start,
                prior=None if step == -10 else 0x911C,
                ns=7_500_000,
                draws=[start + 14, start + 15],
            )
        )
        if step == -10:
            continue
        point = [0, 0, 0.3 * sin(tau * step / 100)]
        rows.append(dict(i=step, point=point, start=start, sent=start + 8, applied=start + 14, delta=17))
        for key, a, b in (
            ("syncSectionPosition", 0, 8),
            ("_applyClipFromSections", 0, 6),
            ("_repositionHandles", 6, 6),
            ("_updateSectionGizmos", 6, 8),
        ):
            events.append(dict(step=step, key=key, start=start + a, end=start + b))
    trace = {"frames": frames, "events": events}
    result = summarize_section_trace(rows, plane, trace)
    assert result["extra_draws"] == 100
    assert result["p95_ms"] == dict(
        timeline=17,
        draw=17,
        delivery=3,
        update=8,
        wait=3,
        clip=6,
        handles=0,
        discs=2,
        between_ticks=14,
        tick_to_draw=3,
        tail=2,
        gpu=7.5,
    )
    for items, key, value, reason in (
        (frames, "draws", [], "Unmatched"),
        (frames, "ns", 0, "GPU query"),
        (frames, "prior", 0x911D, "fence"),
        (events, "end", float("nan"), "Overlapping"),
        (events, "step", 101, "Unexpected"),
    ):
        old, items[21][key] = items[21][key], value
        with pytest.raises(ValueError, match=reason):
            summarize_section_trace(rows, plane, trace)
        items[21][key] = old
    with pytest.raises(ValueError, match="Missing section"):
        summarize_section_trace(rows, plane, dict(frames=frames, events=events[:-1]))


def test_section_motion_reuses_discs_without_altering_the_cut(study, proxy):
    source = study.parent / "2026-12-17-181l-section-motion-egl"
    inputs = _read(source / "inputs.json")
    assert inputs["proxy"] == digest(proxy / "SHA256SUMS")
    assert set(inputs["pairs"]) == {
        f"{view}-{mode}-{rev}"
        for view in ("publication", "ordinary")
        for mode, rev in (("base", "a"), ("trace", "a"), ("sample", "a"), ("sample", "b"), ("base", "b"))
    } | {"publication-sample-c"}
    for pair in inputs["pairs"]:
        _check_saved_pair(study, source, pair)
        _, mode, revision = pair.split("-")
        for cache in ("next", "reuse"):
            folder = source / f"{pair}-{cache}"
            sections = _read(folder / "result.json")["sections"]
            metrics = _read(folder / "metrics.json")
            if mode == "base":
                assert "observations" not in sections
                continue
            for name, field in (("one", "cut"), ("pair", "second")):
                trace = sections["observations"][name]
                rows = sections["moves"][name]
                timing = summarize_section_trace(rows, sections[field], trace)
                assert metrics["trace"][name] == timing
                assert timing["extra_draws"] == 100
                if mode != "sample":
                    continue
                for frame in trace["frames"][1:]:
                    assert [(s["index"], s["next"]) for s in frame["samples"]] == [(-1, 0), (0, 1)]
                    assert all(s["mode"] == "temporal" and s["level"] == 2 and not s["force"] for s in frame["samples"])
                for row in rows:
                    points = [row["point"]] if name == "one" else [sections["cut"]["point"], row["point"]]
                    for disc, point in zip(row["discs"], points, strict=True):
                        assert disc["drawCount"] == 192
                        assert disc["center"] == pytest.approx([x * 10 for x in point], abs=1e-5)
                per_step = 1 if name == "one" else 2
                for key in ("id", "ref"):
                    identities = [tuple(disc[key] for disc in row["discs"]) for row in rows]
                    if revision == "a":
                        assert len({value for step in identities for value in step}) == per_step * len(rows)
                    else:
                        assert len(set(identities)) == 1
                        assert len(set(identities[0])) == per_step
                for op in ("registerShapeRef", "clearShapesByTag"):
                    expected = per_step * len(rows) if revision == "a" else 0
                    assert sum(e["key"] == op for e in trace["events"]) == expected


def test_section_transactions_and_trusted_drag(study):
    source = study.parent / "2026-12-17-181l-clip-cost-egl"
    inputs = _read(source / "inputs.json")
    assert inputs["motion"] == digest(study.parent / "2026-12-17-181l-section-motion-egl/SHA256SUMS")
    assert inputs["sections"] == digest(study / "SHA256SUMS")
    assert inputs["independent"] == ["publication-upload-d", "publication-base-d"]
    assert set(inputs["pairs"]) == {
        f"{view}-{mode}-{revision}"
        for view in ("ordinary", "publication")
        for revision in "abc"
        for mode in ("base", "upload")
    } | {
        "ordinary-cost-a",
        "ordinary-repeat-a",
        "publication-cost-a",
        "publication-stack-b",
        "publication-stack-c",
        "publication-pace-a",
        "publication-pace-c",
        *inputs["independent"],
    }
    assert len(set(inputs["harness"].values())) == 3
    assert inputs["harness"]["c"] == inputs["harness"]["d"]
    # The archived control missed the absolute resource baseline before
    # motion. Pin the discrepancy, then check every increment independently.
    offsets = {"ordinary-upload-a-next": (-6, -3)}
    for pair in inputs["pairs"]:
        _check_saved_pair(study, source, pair, resource_offsets=offsets)
        _, mode, revision = pair.split("-")
        for cache in ("next", "reuse"):
            folder = source / f"{pair}-{cache}"
            sections = _read(folder / "result.json")["sections"]
            if mode == "base":
                assert not {"timeline", "pointer", "observations"}.intersection(sections)
                continue
            metrics = _read(folder / "metrics.json")
            if mode == "stack":
                assert len(sections["taskProbe"]) == 4
                for task in sections["taskProbe"]:
                    first = task["contexts"][0]
                    assert first[:2] == [0, "Update Tree"]
                    assert first[2] == (revision == "b")
                    assert (first[3] == 0) == (revision == "b")
                    assert [s.count("immediatePromise") for s in task["stacks"]] == ([1] if revision == "b" else [])
            for j, (name, field) in enumerate((("one", "cut"), ("pair", "second"))):
                trace = sections["observations"][name]
                rows = sections["moves"][name]
                timing = summarize_section_trace(rows, sections[field], trace)
                assert metrics["trace"][name] == timing
                assert timing["extra_draws"] == 100
                for frame in trace["frames"][1:]:
                    assert [(s["index"], s["next"]) for s in frame["samples"]] == [(-1, 0), (0, 1)]
                    assert all(s["mode"] == "temporal" and s["level"] == 2 and not s["force"] for s in frame["samples"])
                costs = section_costs(rows, trace, sections["timeline"])
                assert metrics["costs"][name] == costs
                assert len(costs) == 110
                pointer = sections["pointer"][name]
                assert ("passes" in pointer) == (mode != "cost")
                pace = sections["pace"][name] if mode == "pace" else None
                drag = section_drag(pointer, sections["drags"][j], sections["cut"], sections["second"], pace)
                assert metrics["drag"][name] == drag


def test_section_waits_and_independent_service_samples(study):
    source = study.parent / "2026-12-17-181l-waits-egl"
    inputs = _read(source / "inputs.json")
    cost = study.parent / "2026-12-17-181l-clip-cost-egl"
    assert inputs["cost"] == digest(cost / "SHA256SUMS")
    assert inputs["sections"] == digest(study / "SHA256SUMS")
    assert inputs["harness"] == _read(cost / "inputs.json")["harness"]["c"]
    assert inputs["pairs"] == [
        "publication-wide-a",
        "publication-four-a",
        "publication-four-b",
        "publication-wide-b",
        "publication-wide-c",
        "publication-four-c",
    ]
    slow = []
    for pair in inputs["pairs"]:
        _check_saved_pair(study, source, pair, resource_offsets={})
        sampling = _read(source / f"{pair}-next/sampling.json")
        cores = 8 if "-wide-" in pair else 4
        for cache in ("next", "reuse"):
            folder = source / f"{pair}-{cache}"
            s = _read(folder / "result.json")["sections"]
            metrics = _read(folder / "metrics.json")
            waits = section_waits(s, sampling, cores=cores)
            assert waits == metrics["waits"]
            for j, (name, plane) in enumerate((("one", "cut"), ("pair", "second"))):
                trace, rows = s["observations"][name], s["moves"][name]
                assert metrics["trace"][name] == summarize_section_trace(rows, s[plane], trace)
                assert metrics["drag"][name] == section_drag(s["pointer"][name], s["drags"][j], s["cut"], s["second"])
                costs = section_costs(rows, trace, s["timeline"])
                assert metrics["costs"][name] == costs
                for timing, wait in zip(costs, waits[name], strict=True):
                    assert timing["step"] == wait["step"]
                    if timing["elapsed"] > 2000 / 60:
                        assert (name, cache) == ("pair", "next")
                        slow.append({**timing, **wait})
    # Historical counts from this recording only. New runs can differ.
    initial = [r for r in slow if r["step"] <= 0]
    assert len(initial) == 18 and len(slow) == 22
    assert all(r["prior_busy"] and not r["throttled_periods"] for r in initial)
    assert sum(r["throttled_periods"] > 0 for r in slow) == 1
    assert sum(r["gc_overlap"] > 0 for r in slow) == 3


def test_section_waits_reject_unmatched_clocks_and_service(study):
    folder = study.parent / "2026-12-17-181l-waits-egl/publication-wide-a-next"
    s = _read(folder / "result.json")["sections"]
    sampling = _read(folder / "sampling.json")
    with pytest.raises(ValueError, match="quota"):
        section_waits(s, sampling, cores=4)
    with pytest.raises(ValueError, match="quota"):
        section_waits(s, dict(sampling, quota="max 100000"), cores=8)
    with pytest.raises(ValueError, match="host clock"):
        section_waits(s, dict(sampling, samples=sampling["samples"][-10:]), cores=8)
    s["calibration"][0]["pageTime"] += 1
    with pytest.raises(ValueError, match="page and host"):
        section_waits(s, sampling, cores=8)
    sampling["samples"][-1][4] = 0
    with pytest.raises(ValueError, match="went backwards"):
        section_waits(s, sampling, cores=8)


def test_section_timing_rejects_mismatched_browser_evidence(study):
    case = study.parent / "2026-12-17-181l-clip-cost-egl/publication-upload-d-next"
    s = _read(case / "result.json")["sections"]
    pointer = s["pointer"]["pair"]
    args = (s["drags"][1], s["cut"], s["second"])
    with pytest.raises(ValueError, match="Incomplete WebGL drag"):
        section_drag(dict(pointer, passes=[]), *args)
    with pytest.raises(ValueError, match="final cut"):
        section_drag(dict(pointer, centers=pointer["centers"][:1]), *args)
    frame = next(p for p in pointer["passes"] if p["step"] == 2)
    frame["submitted"][0]["positions"][0] += 1
    with pytest.raises(ValueError, match="Mixed structural"):
        section_drag(pointer, *args)
    trace, rows, timeline = s["observations"]["pair"], s["moves"]["pair"], s["timeline"]
    timeline["anchors"][0]["ts"] -= 1000
    with pytest.raises(ValueError, match="clock anchors"):
        section_costs(rows, trace, timeline)
    timeline["anchors"][0]["ts"] += 1000
    next(e for e in trace["events"] if e["key"] == "updateBehavior")["start"] = 0
    with pytest.raises(ValueError, match="component"):
        section_costs(rows, trace, timeline)
