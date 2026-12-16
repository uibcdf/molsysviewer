"""Recheck the TcTIM cadence experiment against the original interface."""

import json
import os
import runpy
from hashlib import sha256
from io import BytesIO
from math import isfinite
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pytest
from devtools.benchmarks.rendering_181l_review import TCTIM_RECIPE, summarize_tctim_trace


@pytest.fixture(scope="module")
def comparison():
    if not (root := os.environ.get("MOLSYSVIEWER_RENDERING_DATA")):
        pytest.skip("Select the shared TcTIM interface and cadence studies")
    folder = Path(root) / "qualification/pre-1.0"
    return folder / "2026-12-15-181l-publication/tctim-orbit", folder / "2026-12-16-tctim-cadence-egl"


def _read(path):
    return json.loads(path.read_text())


def test_session_identity_and_scientific_content(comparison):
    import h5py

    import molsysviewer as msv

    source, study = comparison
    assert _read(source / "inputs.json")["scene_sha256"] == _read(study / "inputs.json")["scene_sha256"]
    with ZipFile(source / "interface.msv") as control, ZipFile(study / "interface.msv") as replay:
        assert set(control.namelist()) == set(replay.namelist()) == {"manifest.json", "state.json", "structure.h5msm"}
        assert control.read("manifest.json") == replay.read("manifest.json")
        states = [json.loads(z.read("state.json")) for z in [control, replay]]
        for state in states:
            assert len(state["sources"]["records"]) == 1
            assert state["sources"]["records"][0].pop("source_id")
        assert states[0] == states[1]
        with (
            h5py.File(BytesIO(control.read("structure.h5msm")), "r") as a,
            h5py.File(BytesIO(replay.read("structure.h5msm")), "r") as b,
        ):
            left, right = ["/"], ["/"]
            a.visit(left.append)
            b.visit(right.append)
            assert left == right
            for name in left:
                x, y = a[name], b[name]
                assert type(x) is type(y) and set(x.attrs) == set(y.attrs)
                for key in x.attrs:
                    if (name, key) != ("/", "created_at"):
                        assert np.array_equal(x.attrs[key], y.attrs[key])
                if isinstance(x, h5py.Dataset):
                    assert x.dtype == y.dtype and np.array_equal(x[()], y[()])
    with msv.load_session(study / "interface.msv") as view:
        recipe = runpy.run_path(str(TCTIM_RECIPE))
        observation = recipe["scientific_record"](view, "interface")
        assert observation == _read(source / "inputs.json")["observation"]
        assert recipe["recalculate"](view, observation) < 2e-5


@pytest.mark.parametrize("mode", ["ordinary", "trace", "reuse", "cache", "disabled", "second", "gc"])
def test_replay_keeps_same_view_and_atoms(comparison, mode):
    source, study = comparison
    first = _read(source / "measurements.json")[0]
    png = sha256((source / "interface.png").read_bytes()).hexdigest()
    folder = study / mode
    rows = _read(folder / "measurements.json")
    expected = {"reuse": 30, "gc": 6}.get(mode, 3)
    assert [row["run"] for row in rows] == list(range(1, expected + 1))
    assert _read(folder / "images.json") == {f"tctim-{i}.png": png for i in range(1, expected + 1)}
    peak = _read(folder / "peak.json")
    assert all(
        ((rss == count == 0) or (rss > 0 and count > 0)) and 0 < usage <= peak["peak_bytes"] and free >= 750
        for _, free, rss, count, usage in peak["rows"]
    )
    assert max(row[2] for row in peak["rows"]) > 0
    if mode in ("cache", "second", "disabled"):
        sizes = list(map(int, (folder / "cache-bytes.txt").read_text().split()))
        assert len(sizes) == 4
        if mode == "disabled":
            assert len(set(sizes)) == 1
        else:
            assert min(sizes[1:]) > sizes[0]
    for row in rows:
        assert ("trace" in row) == (mode == "trace")
        for key in (
            "browser",
            "renderer",
            "viewport",
            "dpr",
            "pose",
            "restored",
            "atoms",
            "rate",
            "settings",
            "before",
            "afterCapture",
            "afterOrbit",
        ):
            assert row[key] == first[key]
        assert [(hit["chain"], hit["atom"], hit["attempts"]) for hit in row["picks"]] == [("A", 701, 1), ("B", 2460, 1)]
        assert len(row["intervals"]) == 100 and all(isfinite(v) and v > 0 for v in row["intervals"])
        for key in ("picked", "exported", "orbit", "disposed"):
            if key not in row["samples"]:
                assert mode in {"reuse", "gc"} and key != "disposed" and row["run"] not in (1, 15, 30)
                continue
            sample = row["samples"][key]
            assert sample["rssKiB"] > 0
            assert [p["gpu"] for p in sample["framebuffers"]] == [1]
        if mode in {"reuse", "gc"}:
            assert row["samples"]["removed"] == 0 and row["dom"]["documents"] == 1
            refs = row["samples"]["reachable"]
            assert set(refs) == {"controller", "plugin", "structure", "canvas"}
            if mode == "gc":
                assert not any(refs.values())
                assert row["dom"] == rows[0]["dom"]
            else:
                assert all(row["run"] - index in (0, 1) for live in refs.values() for index in live)


def test_cadence_requires_an_independent_clock_and_matched_draws(comparison):
    _, study = comparison
    rows = _read(study / "trace/measurements.json")
    assert list(map(summarize_tctim_trace, rows)) == _read(study / "cadence.json")
    row = rows[0]
    frame = row["trace"]["frames"][55]
    for key, value, error in (
        ("prior", 0x911D, "fence"),
        ("ns", float("nan"), "GPU query"),
        ("clock", 0, "Nonmonotonic"),
        ("at", frame["enter"], "confirmed draw"),
    ):
        before = frame[key]
        frame[key] = value
        with pytest.raises(ValueError, match=error):
            summarize_tctim_trace(row)
        frame[key] = before
    frame["prior"] = 0x911B
    assert summarize_tctim_trace(row)["pending_at_next_tick"] == 1
