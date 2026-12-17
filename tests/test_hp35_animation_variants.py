"""Offline checks for HP35 Studio and native rendering with static vertex guards."""

import json
import os
from hashlib import sha256
from pathlib import Path

import pytest


def _read(path):
    return json.loads(path.read_text())


@pytest.fixture(scope="module")
def study():
    if not (root := os.environ.get("MOLSYSVIEWER_RENDERING_DATA")):
        pytest.skip("Select the shared HP35 rendering measurements")
    return Path(root) / "qualification/pre-1.0/2026-12-16-hp35-variants-egl"


_CASES = {
    "ribbon-1": "ribbon",
    "ribbon-2": "ribbon",
    "ribbon-3": "ribbon",
    "space-1": "space",
    "sticks-reverse-1": "sticks-reverse",
    "restore-ribbon": "restore-ribbon",
    "screen-ribbon": "ribbon",
    "moving-ribbon": "ribbon",
    "animation-ribbon": "ribbon",
}
_SHARED_CASES = {
    "ribbon-1": "ribbon",
    "moving-ribbon": "ribbon",
    "animation-ribbon": "ribbon",
    "trace-ribbon": "ribbon",
    "resume-ribbon": "ribbon",
    "restore-ribbon": "restore-ribbon",
    "restore-ribbon-2": "restore-ribbon",
    "timing-restore-ribbon": "restore-ribbon",
    "size-restore-ribbon": "restore-ribbon",
}


@pytest.fixture(scope="module", params=["prior", "current"])
def variant(request):
    return request.param


@pytest.fixture(scope="module")
def shared(study):
    return study.parent / "2026-12-16-shared-programs-egl"


@pytest.mark.parametrize("device", ["cpu", "gpu"])
def test_cached_program_lifetime_on_each_driver(study, shared, device):
    earlier = study.parent / "2026-12-16-tctim-marking-egl"
    native, product = [_read(shared / f"{name}-{device}.json") for name in ("stock", "product")]
    for row in (native, product):
        assert row["device"] == device and not row["errors"]
        assert row["renderer"] == _read(earlier / f"stock-{device}.json")["renderer"]
    assert native["provider"] == "stock" and product["provider"] == "product"
    assert native["observed"] == dict(
        parallel=device == "gpu",
        shared=True,
        pending=True,
        retained=True,
        links=1,
        unusedReady=True,
        reused=True,
        ready=True,
        picked=True,
        remaining=0,
        programs=43,
        undisposed=0,
    )
    assert product["observed"] == dict(native["observed"], links=0, unusedReady=False)
    assert native["images"] == product["images"]
    initial, first, marked, restored = product["images"]
    assert initial != first and initial != marked and marked == restored


@pytest.mark.parametrize("case", _CASES)
def test_studio_replays_the_original_scene(study, variant, case):
    _check_studio(study, study / f"{variant}-{case}", case, _CASES[case])


@pytest.mark.parametrize("case", _SHARED_CASES)
def test_program_scheduling_preserves_hp35(study, shared, case):
    folder = f"current-{case}"
    _check_studio(study, shared / folder, case, _SHARED_CASES[case])
    after = _read(shared / folder / "run-1.json")["browser"]["dock"]
    if _SHARED_CASES[case] == "restore-ribbon":
        states = {s["label"]: s for s in after["preparation"]["states"]}
        assert states["layout"]["at"] < states["open"]["at"] < states["prepared"]["at"]
        for label in ("open", "prepared", "clear", "used", "end"):
            assert states[label]["size"] == states[label]["target"] == [1360, 1080]
    if case in ("trace-ribbon", "resume-ribbon", "animation-ribbon"):
        before = _read(study / folder / "run-1.json")["browser"]["dock"]
        for a, b in zip(before["motion"]["frames"], after["motion"]["frames"], strict=True):
            for key in ("time", "amplitude", "enabled", "digest", "links"):
                assert a[key] == b[key]
        assert before["motion"]["counts"] == after["motion"]["counts"]


def test_early_memory_sample_matches_pending_native_resize(shared):
    def states(name):
        prep = _read(shared / name / "run-1.json")["browser"]["dock"]["preparation"]
        return {state["label"]: state for state in prep["states"]}

    early = states("transient-restore-ribbon")
    controlled = states("current-size-restore-ribbon")
    assert early["open"]["bytes"] != early["prepared"]["bytes"]
    assert controlled["pending"]["target"] == [1364, 1080]
    assert early["open"]["size"] == controlled["pending"]["size"] == [1360, 1080]
    for key in ("counts", "bytes"):
        assert early["open"][key] == controlled["pending"][key] == controlled["wide"][key]
        assert early["prepared"][key] == controlled["open"][key] == controlled["prepared"][key]
    assert (
        _read(shared / "transient-restore-ribbon/images.json")
        == _read(shared / "current-size-restore-ribbon/analysis.json")["images"]
    )


def _check_studio(study, folder, case, style):
    originals = study.parent / "2026-12-16-hp35-warm-egl"
    control = originals / f"integrated-{style}-1"
    actual, expected = (_read(path / "run-1.json") for path in (folder, control))
    assert actual["fixtureFiles"] == expected["fixtureFiles"]
    browser, reference = actual["browser"], expected["browser"]
    assert browser["atoms"] == 104_856 and browser["structures"] == 10
    assert not browser["detached"] and not browser["survivors"]
    for key in ("drawWitnesses", "rendering", "trackedBufferBytes"):
        assert browser[key] == reference[key]
    assert len(browser["revisits"]) == 110
    for row, previous in zip(browser["revisits"], reference["revisits"], strict=True):
        assert row["witness"] == previous["witness"]
    assert len(browser["orbit"]["intervalsMs"]) == 100
    for key in ("camera", "frame", "wholeReprs", "viewport", "webglBytes"):
        assert browser["orbit"][key] == reference["orbit"][key]

    dock = browser["dock"]
    assert dock["count"] == 31_056 and dock["liveStyle"]["frame"] == 6
    for key in ("liveStyle", "after", "geometry"):
        assert dock[key] == reference["dock"][key]
    for row, previous in zip(dock["rows"], reference["dock"]["rows"], strict=True):
        for key in ("phase", "shading", "i", "atoms", "markers", "selected"):
            assert row.get(key) == previous.get(key)
    summary = _read(folder / "analysis.json")
    assert summary["reference"] == control.name
    images = {path.name: path for path in control.glob("*.png")}
    if case in ("screen-ribbon", "moving-ribbon"):
        # This strip hover follows actual canvas marks. The original
        # converged Met1 image differs from the very first overlay.
        images["hover.png"] = originals / "integrated-restore-ribbon-1/again.png"
    assert summary["images"] == {name: sha256(path.read_bytes()).hexdigest() for name, path in images.items()}

    prep = dock["preparation"]
    assert len({p["id"] for p in prep["programs"]}) == 1
    states = {s["label"]: s for s in prep["states"]}
    assert states["open"]["counts"]["program"] == states["start"]["counts"]["program"] + 1
    for key in ("counts", "bytes"):
        assert states["end"][key] == states.get("used", states["clear"])[key]
        if style == "restore-ribbon":
            assert states["open"][key] == states["prepared"][key]
            assert states["clear"][key] == states["used"][key]
    if style == "restore-ribbon":
        assert [r["label"] for r in prep["reports"]] == ["prepared", "used"]
        for report in prep["reports"]:
            assert report["messages"] == ["webgl_context_lost", "webgl_context_restored"]

    before, after = map(int, (folder / "cache-bytes.txt").read_text().split())
    assert (before > 0) == (case == "ribbon-2")
    assert after > 0
    gpu = _read(folder / "gpu-1.json")
    assert gpu["graphics_processes"] == 1
    assert {idx for _, idx, _ in gpu["process_samples"]} == {1}
    assert summary["gpuPeak"] == max(size for _, _, size in gpu["process_samples"])


@pytest.fixture(scope="module")
def pick_targets(study):
    path = study.parent / "2026-12-15-hp35-state-egl/polymer/fixtures/large/metadata.json"
    atoms = _read(path)["atoms"]
    targets = {(682, 510): []}
    for x, chain, group, start in ((1012, "I", 5194, 17739), (1170, "K", 6488, 22108)):
        indices = [i for i, residue in enumerate(atoms["residue_index"]) if residue == group]
        assert indices == list(range(start, start + 20))
        assert all(atoms["residue_name"][i] == "PHE" and atoms["chain_id"][i] == chain for i in indices)
        targets[x, 579] = indices
    return targets


@pytest.mark.parametrize("case", ["screen", "moving"])
def test_real_pointer_reaches_the_current_chain(study, variant, case, pick_targets):
    _check_pointer(study / f"{variant}-{case}-ribbon", case, pick_targets)


def test_program_scheduling_preserves_moving_picks(shared, pick_targets):
    _check_pointer(shared / "current-moving-ribbon", "moving", pick_targets)


def _check_pointer(folder, case, pick_targets):
    dock = _read(folder / "run-1.json")["browser"]["dock"]
    left, top, width, height = dock["geometry"][-1]
    assert (left, top, width, height) == (568, 8, 1360, 1080)
    motion = dock["motion"]
    assert {(x, y): indices for x, y, indices in motion["sync"]} == pick_targets
    a, b, blank = (1012, 579), (1170, 579), (682, 510)
    steps = ([a, b, blank] if case == "moving" else []) + [a, blank, b, blank] * 2 + [b, a, blank, a, b, blank] * 6
    moves = motion["moves"]
    assert [(x, y) for _, x, y in moves] == steps
    # Native hover uses local coordinates. Pointer events use page coordinates.
    times = {}
    for at, serial, x, y, atoms in motion["hits"]:
        start, u, v = moves[serial - 1]
        assert start <= at and (x + left, y + top) == (u, v)
        assert atoms == pick_targets[u, v]
        times.setdefault(serial, at)
    captures = motion["captures"]
    assert len(captures) == (34 if case == "moving" else 32)
    assert [r["serial"] for r in captures] == [
        i + 1 for i, p in enumerate(steps) if p == blank or steps[i + 1] == blank
    ]
    for i, capture in enumerate(captures):
        assert times[capture["serial"]] <= capture["draw"] <= capture["end"]
        if i % 2:
            assert not capture["marked"] and capture["changed"] >= 10
        else:
            assert capture["marked"] == [dict(type="mesh", k=17, marker=1)]
    ms = _read(folder / "analysis.json")["ms"]
    assert ms["firstMark"] == round(captures[0]["draw"] - moves[0][0], 3)
    assert ms["latestMark"] == round(captures[0]["draw"] - moves[captures[0]["serial"] - 1][0], 3)


def test_native_animation_switches_preserve_pixels_and_reuse_programs(study):
    frames = []
    amplitudes = [(0, 0), (1, 0), (2, 0), (0, 0), (0, 1), (1, 1), (0, 0), (1, 0), (0, 0), (0, 1), (1, 1), (0, 0)]
    for build in ("prior", "current"):
        dock = _read(study / f"{build}-animation-ribbon/run-1.json")["browser"]["dock"]
        steps = dock["motion"]["frames"]
        assert [frame["time"] for frame in steps] == list(range(300, 10801, 300))
        frames.append([f["digest"] for f in steps])
        initial = steps[0]["digest"]
        compiled = {(False, False)}
        for index, pair in enumerate(amplitudes):
            first, second, paused = steps[index * 3 : index * 3 + 3]
            assert first["amplitude"] == list(pair)
            assert second["amplitude"] is paused["amplitude"] is None
            assert first["enabled"] and second["enabled"] and not paused["enabled"]
            key = tuple(map(bool, pair))
            assert first["links"] == int(build == "current" and key not in compiled)
            compiled.add(key)
            assert second["links"] == paused["links"] == 0
            assert paused["digest"] == initial
            if any(pair):
                assert first["digest"] != second["digest"]
            else:
                assert first["digest"] == second["digest"] == initial
            for frame in (first, second, paused):
                assert 0 <= frame["update"] <= frame["draw"] <= frame["read"]
        assert dock["motion"]["counts"][6] == dock["motion"]["counts"][-1]
    assert frames[0] == frames[1]


@pytest.mark.parametrize("resume, control, experiment", [(False, "trace", "pilot"), (True, "resume", "resumepilot")])
def test_pending_program_reacquisition(study, shared, resume, control, experiment):
    original = _read(study / "current-animation-ribbon/run-1.json")["browser"]["dock"]
    images = _read(study / "current-animation-ribbon/analysis.json")["images"]
    for root, scenario in ((study, control), (study, experiment), (shared, control)):
        folder = root / f"current-{scenario}-ribbon"
        dock = _read(folder / "run-1.json")["browser"]["dock"]
        assert _read(folder / "analysis.json")["images"] == images
        for key in ("after", "count", "geometry", "liveStyle"):
            assert dock[key] == original[key]
        for row, reference in zip(dock["rows"], original["rows"], strict=True):
            for key in ("phase", "atoms", "markers", "selected"):
                assert row.get(key) == reference.get(key)
        motion = dock["motion"]
        assert [f["digest"] for f in motion["frames"]] == [f["digest"] for f in original["motion"]["frames"]]
        color, marking = motion["submissions"][:3], motion["submissions"][3:]
        assert len(color) == 3
        assert all(s["phase"] == "animation" and s["uses"] > 0 for s in color)
        assert all(s["phase"] == "hover1" and "#define dRenderVariant_marking" in s["defines"] for s in marking)
        wiggle, tumble = "#define dWiggleAnimation", "#define dTumbleAnimation"
        expected = [[wiggle], [tumble], [wiggle, tumble]]
        if scenario == experiment or root == shared:
            expected = [[wiggle]] if resume else []
        assert [[d for d in s["defines"] if d in (wiggle, tumble)] for s in marking] == expected
        assert [s["defines"][0] for s in marking if s["uses"]] == ([wiggle] if resume else [])
        assert [s["uses"] for s in marking if s["uses"]] == ([21] if resume else [])
