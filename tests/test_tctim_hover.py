"""Verify native TcTIM hover identity, camera, readback and cold-cache controls."""

import json
import os
from hashlib import sha256
from pathlib import Path

import pytest
from devtools.benchmarks.rendering_181l_review import summarize_tctim_hover


def _read(path):
    return json.loads(path.read_text())


@pytest.mark.parametrize(
    "mutation", ["missing", "other_chain", "position", "unchanged", "early_draw", "missing_time", "negative"]
)
def test_measurement_rejects_incomplete_or_unrelated_feedback(mutation):
    points = [(701, 1066, 590), (2460, 1046, 601)]
    picks = [{"atom": atom, "point": {"x": x, "y": y}} for atom, x, y in points]
    rows = [
        dict(atom=atom, x=x, y=y, changed=100, dispatch=1, hover=10, draw=20 + i, readback=30 + i)
        for i, (atom, x, y) in enumerate(points * 51)
    ]
    rows[0].update(draw=3000, readback=3010)
    assert summarize_tctim_hover(rows, picks)["revisit_p95_ms"]["draw"] == 116
    if mutation == "missing":
        rows.pop()
    else:
        rows[4].update(
            {
                "other_chain": {"atom": 2460},
                "position": {"x": 1046},
                "unchanged": {"changed": 0},
                "early_draw": {"draw": 8},
                "missing_time": {"readback": float("nan")},
                "negative": {"dispatch": -1},
            }[mutation]
        )
    with pytest.raises(ValueError):
        summarize_tctim_hover(rows, picks)


@pytest.fixture(scope="module")
def study():
    if not (root := os.environ.get("MOLSYSVIEWER_RENDERING_DATA")):
        pytest.skip("Select the shared TcTIM pointer study")
    folder = Path(root) / "qualification/pre-1.0"
    control = folder / "2026-12-15-181l-publication/tctim-orbit"
    study = folder / "2026-12-16-tctim-hover-egl"
    assert _read(study / "inputs.json")["scene_sha256"] == _read(control / "inputs.json")["scene_sha256"]
    return control, study


@pytest.mark.parametrize("series", ["pointer", "repeat", "replay"])
def test_hover_and_independent_picks_agree_with_the_original_interface(study, series):
    control, root = study
    original = _read(control / "measurements.json")[0]
    folder = root / series
    launches = _read(folder / "measurements.json")
    summary = _read(folder / "summary.json")
    png = sha256((control / "interface.png").read_bytes()).hexdigest()
    assert _read(folder / "images.json") == {f"tctim-{i}.png": png for i in range(1, 4)}
    assert [row["run"] for row in launches] == [1, 2, 3]
    assert summary["pointer"] == [summarize_tctim_hover(row["pointer"], row["picks"]) for row in launches]
    for row in launches:
        for key in ("pose", "rate", "atoms", "viewport", "dpr", "settings", "rgba_sha256"):
            assert row[key] == original[key]
        assert [(p["chain"], p["atom"], p["attempts"]) for p in row["picks"]] == [("A", 701, 1), ("B", 2460, 1)]
        assert len(row["intervals"]) == 100
        assert [x["gpu"] for x in row["samples"]["picked"]["framebuffers"]] == [1]


@pytest.mark.parametrize("before,after", [("plainwait", "steady"), ("linkwait", "linked"), ("idle", "quick")])
def test_gpu_read_results_and_pointer_targets(study, before, after):
    _, root = study
    for name in (before, after):
        folder = root / name
        sizes = list(map(int, (folder / "cache-bytes.txt").read_text().split()))
        assert len(sizes) == 3 and min(sizes[1:]) > sizes[0]
        launches = _read(folder / "measurements.json")
        assert [row["run"] for row in launches] == [1, 2]
        for row in launches:
            witness = row["check"]
            assert witness["target"] == 701 and witness["model"] and witness["frame"] == 0
            assert row["samples"]["framebuffers"][0]["gpu"] == 1
            for k in ("position", "target", "up"):
                assert witness["pose"][k] == row["pose"][k]
            fence = row["waits"][0]
            assert fence["reads"] == 4
            results = [status for _, status in fence["results"]]
            events = row["rows"]
            assert all(r["trust"] and r["pos"] == [r["x"], r["y"]] for r in events)
            assert (events[0]["x"], events[0]["y"]) == (1066, 590)
            if name in ("plainwait", "linkwait") and row["run"] == 1:
                assert results == [0x911B] * 6  # TIMEOUT_EXPIRED
                assert len(events) == 1 and events[0]["kind"] == "empty-loci"
                assert "draw" not in events[0]
                continue
            assert results[-1] in (0x911A, 0x911C)  # ALREADY_SIGNALED or CONDITION_SATISFIED
            if name in ("steady", "linked") and row["run"] == 1:
                assert results[:-1] == [0x911B] * (len(results) - 1) and len(results) > 6
            assert len(events) == 6
            for hit, atom in zip(events[::2], (701, 2460, 701), strict=True):
                assert hit["atoms"] == [{"root": True, "atoms": [atom]}]
                assert hit["start"] <= hit["hover"] <= hit["draw"] <= hit["read"]
                assert max(hit["mark"]) > 0
            assert all(r["kind"] == "empty-loci" for r in events[1::2])


@pytest.mark.parametrize("series", ["reference", "product", "replica", "second", "blankreference", "blankproduct"])
def test_pick_programs_follow_motion_and_preserve_tctim_feedback(study, series):
    control, hover = study
    root = hover.parent / "2026-12-16-tctim-linking-egl"
    inputs = _read(root / "inputs.json")
    assert inputs["scene_sha256"] == _read(control / "inputs.json")["scene_sha256"]
    assert inputs["imports_sha256"] == sha256((hover / "imports.json").read_bytes()).hexdigest()
    product = series in {"product", "replica", "blankproduct"}
    count = 2 if series.startswith("blank") else 3
    assert inputs["series"][series] == {
        "inputs": "product.sha256.txt" if product else "original.sha256.txt",
        "mode": "plain",
        "launches": count,
    }
    folder = root / series
    original = _read(control / "measurements.json")[0]
    png = sha256((control / "interface.png").read_bytes()).hexdigest()
    assert _read(folder / "images.json") == {f"tctim-{i}.png": png for i in range(1, count + 1)}
    rows = _read(folder / "measurements.json")
    assert [r["run"] for r in rows] == list(range(1, count + 1))
    for row in rows:
        for key in ("pose", "rate", "atoms", "viewport", "dpr", "settings"):
            assert row[key] == original[key]
        assert [p["gpu"] for p in row["samples"]["picked"]["framebuffers"]] == [1]
        assert [p["atom"] for p in row["picks"]] == [701, 2460]
        motion = row["motion"]
        assert len(motion["intervals"]) == len(motion["where"]) == 120
        assert min(motion["intervals"]) > 0 and len(row["intervals"]) == 100
        assert motion["beforeInput"] == 0
        start, duration, *_ = next(v for v in motion["finalizes"] if v[2:] == ["pick"])
        links = [at for at, _ in motion["links"] if at < start + duration]
        assert len(links) >= 2 and min(links) >= motion["where"][-1]
        # Use call order, without imposing a hardware-dependent time budget.
        if product:
            assert max(links) <= start
        else:
            assert max(links) > start
        if series.startswith("blank"):
            assert motion["empty"]["links"] == len(links)
            assert motion["empty"]["elapsed"] > 0
            assert [p["atom"] for p in row["pointer"]] == [701, 2460, 701, 2460]
            assert min(p["changed"] for p in row["pointer"]) >= 10
        else:
            assert "empty" not in motion
            summarize_tctim_hover(row["pointer"], row["picks"])


@pytest.mark.parametrize("series", ["control", "product"])
def test_moving_pointer_never_relabels_a_previous_atom(study, series):
    control, hover = study
    root = hover.parent / "2026-12-16-tctim-pointer-egl"
    original = _read(control / "measurements.json")[0]
    assert _read(root / "inputs.json")["scene_sha256"] == _read(control / "inputs.json")["scene_sha256"]
    folder = root / series
    png = sha256((control / "interface.png").read_bytes()).hexdigest()
    assert _read(folder / "images.json") == {f"tctim-{i}.png": png for i in (1, 2)}
    rows = _read(folder / "measurements.json")
    assert [r["run"] for r in rows] == [1, 2]
    a, b, background, outside = (1066, 590), (1046, 601), (80, 540), (20, 20)
    expected = {a: [701], b: [2460], background: [], outside: []}
    for row in rows:
        for key in ("pose", "rate", "atoms", "viewport", "dpr", "settings"):
            assert row[key] == original[key]
        assert [p["gpu"] for p in row["samples"]["picked"]["framebuffers"]] == [1]
        assert [(p["chain"], p["atom"]) for p in row["picks"]] == [("A", 701), ("B", 2460)]
        trace = row["motion"]
        moves = [(x, y) for _, x, y, _ in trace["moves"]]
        assert all(trusted for _, _, _, trusted in trace["moves"])
        assert moves[:13] == [a, b, a, background, a, outside, b, a, b, a, outside, a, background]
        assert moves[13:] == [a, b, background, b, a, background] * 12
        assert [r[1:] for r in trace["reads"]] == [[1, 480, 270]] * 4
        (fence,) = trace["fences"]
        assert trace["moves"][0][0] <= fence[0] <= trace["moves"][1][0]
        # Index each event by the last trusted input, including transient
        # hits superseded by a correct result at the very same pixel.
        matched, stale = set(), []
        for t, serial, x, y, atoms in trace["events"]:
            assert 1 <= serial <= len(moves)
            position = moves[serial - 1]
            assert trace["moves"][serial - 1][0] <= t
            assert (x, y) == ((None, None) if position == outside else position)
            if atoms == expected[position]:
                matched.add(serial)
            else:
                stale.append(serial)
        assert {2, 4, 7, 10, 11, 13} <= matched
        assert all({i, i + 1} <= matched for i in range(15, 86, 3))
        if series == "control":
            assert stale[:3] == [2, 4, 7] and 12 not in matched
        else:
            assert stale == [] and 12 in matched
            summarize_tctim_hover(row["pointer"], row["picks"])


@pytest.fixture(scope="module")
def marking(study):
    control, hover = study
    root = hover.parent / "2026-12-16-tctim-marking-egl"
    inputs = _read(root / "inputs.json")
    assert inputs["scene_sha256"] == _read(control / "inputs.json")["scene_sha256"]
    assert inputs["session_sha256"] == sha256((root / "interface.msv").read_bytes()).hexdigest()
    return root


@pytest.mark.parametrize("series", ["reference", "product", "replica", "second"])
def test_marking_comparison_repeats_the_same_interface(study, marking, series):
    control, _ = study
    inputs = _read(marking / "inputs.json")["series"][series]
    assert inputs["inputs"] == ("product.sha256.txt" if series in ("product", "replica") else "original.sha256.txt")
    _check_interface(control, marking / series)


def test_shared_program_replay_preserves_the_interface(study, marking):
    control, _ = study
    folder = marking.parent / "2026-12-16-shared-programs-egl"
    assert (
        _read(folder / "inputs.json")["native_inputs"]
        == sha256((marking / "stock-inputs.json").read_bytes()).hexdigest()
    )
    comparison = _read(folder / "tctim/session-comparison.json")
    assert comparison["datasets"] == 82 and comparison["h5_objects"] == 128
    assert comparison["references"] == [
        sha256((root / "interface.msv").read_bytes()).hexdigest() for root in (control, marking)
    ]
    _check_interface(control, folder / "tctim")


@pytest.mark.parametrize("name", ["ordinary", "publication"])
def test_shared_program_replay_preserves_181l(marking, name):
    current = marking.parent / "2026-12-16-shared-programs-egl"
    control, result = [_read(root / "181l" / f"{name}-measurements.json") for root in (marking, current)]
    assert len(result["launches"]) == 3
    for run, expected in zip(result["launches"], control["launches"], strict=True):
        for key in ("dpr", "layers", "renderer", "rgba_sha256", "run", "settings", "size", "webglBytes"):
            assert run[key] == expected[key]


def _check_interface(control, folder):
    original = _read(control / "measurements.json")[0]
    sizes = [int(v) for v in (folder / "cache-bytes.txt").read_text().split()]
    assert len(sizes) == 4 and sizes[0] == 0 and min(sizes[1:]) > 0
    png = sha256((control / "interface.png").read_bytes()).hexdigest()
    assert _read(folder / "images.json") == {f"tctim-{i}.png": png for i in (1, 2, 3)}
    rows = _read(folder / "measurements.json")
    assert [r["run"] for r in rows] == [1, 2, 3]
    for row, summary in zip(rows, _read(folder / "analysis.json"), strict=True):
        for key in ("pose", "rate", "atoms", "viewport", "dpr", "settings"):
            assert row[key] == original[key]
        assert [(p["chain"], p["atom"]) for p in row["picks"]] == [("A", 701), ("B", 2460)]
        assert [p["gpu"] for p in row["samples"]["picked"]["framebuffers"]] == [1]
        motion = row["motion"]
        assert motion["mode"] == "quiet" and not motion["stages"] and not motion["programs"]
        assert len(motion["intervals"]) == 120 and len(row["intervals"]) == 100
        summarize_tctim_hover(row["pointer"], row["picks"])
        for key in ("hover", "draw", "readback"):
            assert summary[key] == round(row["pointer"][0][key], 3)
        assert summary["export_ms"] == round(row["renderMs"], 3)


@pytest.mark.parametrize("series", ["stages", "device", "static", "staticgpu"])
def test_marking_diagnostics_separate_identification_from_drawing(marking, series):
    for row in _read(marking / series / "measurements.json"):
        trace = row["motion"]
        assert trace["gpu"] == (series in ("device", "staticgpu"))
        assert [hit[1:] for hit in trace["hits"]] == [
            ["element-loci", 1066, 590],
            ["empty-loci", 80, 540],
            ["element-loci", 1046, 601],
            ["empty-loci", 80, 540],
        ] * 2
        stages = trace["stages"]
        (pick,) = [s for s in stages if s["k"] == "finalizePrograms:pick"]
        (mark,) = [s for s in stages if s["k"] == "finalizePrograms:color,marking,depth"]
        assert pick["t"] <= trace["hits"][0][0] <= mark["t"]
        for name in ("renderMarkingDepth", "renderMarkingMask", "renderSample"):
            (stage,) = [s for s in stages if s["k"] == name]
            assert stage["t"] >= mark["t"]
            if trace["gpu"]:
                assert stage["ns"] >= 0


@pytest.mark.parametrize("device", ["gpu", "cpu"])
def test_animation_variants_match_unmodified_molstar_frames(marking, device):
    stock = _read(marking / f"stock-{device}.json")
    product = _read(marking / f"product-{device}.json")
    assert stock["renderer"] == product["renderer"]
    assert ("2080 Ti" if device == "gpu" else "SwiftShader") in stock["renderer"]
    assert stock["errors"] == product["errors"] == []
    expected = {
        "static": [False, False],
        "wiggle": [True, False],
        "tumble": [False, True],
        "both": [True, True],
        "layer": [True, False],
        "restored": [False, False],
    }
    still = stock["data"][0]["images"][0]
    for name, native, actual in zip(expected, stock["data"], product["data"], strict=True):
        assert native["name"] == actual["name"] == name
        assert native["uniforms"] == [True, True]
        assert actual["uniforms"] == expected[name]
        assert actual["images"] == native["images"]
        first, second, paused = actual["images"]
        assert paused == still
        if any(expected[name]):
            assert first != second
        else:
            assert first == second == still
