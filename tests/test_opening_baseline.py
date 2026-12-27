"""Replay checks for the large-system and tab baselines without a GPU or site data."""

import ast
import runpy
from pathlib import Path

import pytest
from devtools.benchmarks.opening_baseline import (
    BROWSER_LIMIT,
    WEBGL_LIMIT,
    _check_framing,
    cold_switches,
    phase_times,
)


def _events(offset, *steps):
    # The wall clock is shared, but perf_counter and performance.now are not.
    return [
        {"event": name, "ms": offset + t, "epoch_ms": 100_000 + t, "bytes": nbytes[0] if nbytes else 0}
        for name, t, *nbytes in steps
    ]


@pytest.fixture
def opening():
    return (
        _events(
            8_000,
            ("session_load_start", 10),
            ("h5msm_start", 12),
            ("h5msm_end", 17),
            ("session_load_end", 26),
            ("display", 30),
            ("serialize_start", 40),
            ("serialize_end", 45),
            ("structure_data_begin_send", 46),
            ("structure_data_chunk_send", 55, 4),
            ("structure_data_chunk_send", 65, 2),
        ),
        _events(
            50,
            ("cell_dispatch", 1),
            ("structure_data_begin_received", 52),
            ("structure_data_chunk_received", 58, 4),
            ("structure_data_chunk_received", 71, 2),
            ("native_load_start", 72),
            ("native_load_end", 86),
            ("first_confirmed_draw", 97),
            ("pick_start", 98),
            ("pick_confirmed", 100),
        ),
    )


def test_distinct_clocks_and_nested_costs(opening):
    assert phase_times(*opening, 6) == {
        "setup": 9,
        "load": 16,
        "h5msm": 5,
        "loaded_to_display": 4,
        "display_to_serializer": 10,
        "serialize": 5,
        "send_to_receive": 25,
        "metadata": 6,
        "native": 14,
        "apply_to_draw": 11,
        "draw": 96,
        "draw_to_pick": 3,
        "probe": 2,
        "pick": 99,
    }


def test_typed_topology_times_are_nested_and_correlated(opening):
    kernel, browser = opening
    kernel[3:3] = _events(
        8_000, ("identity_start", 18), ("identity_end", 21), ("identity_start", 22), ("identity_end", 24)
    )
    kernel[10:10] = _events(8_000, ("project_start", 41), ("project_end", 43), ("encode_start", 43), ("encode_end", 44))
    kernel[15].update(topology=2, bytes=10)
    browser[1]["bytes"] = 10
    browser[2:2] = _events(50, ("structure_data_begin_ack", 54))
    phases = phase_times(kernel, browser, 6)
    assert (phases["project"], phases["encode"], phases["begin_to_ack"], phases["identities"]) == (2, 1, 2, 5)
    browser[1]["bytes"] = 9
    with pytest.raises(ValueError, match="Topology byte count"):
        phase_times(kernel, browser, 6)
    browser[1]["bytes"] = 10
    kernel.pop(4)
    with pytest.raises(ValueError, match="session identity"):
        phase_times(kernel, browser, 6)


def test_missing_and_duplicate_events(opening):
    kernel, browser = opening
    with pytest.raises(ValueError, match="pick_confirmed"):
        phase_times(kernel, browser[:-1], 6)
    with pytest.raises(ValueError, match="pick_confirmed"):
        phase_times(kernel, [*browser, browser[-1]], 6)


def test_byte_total_and_chunk_boundaries(opening):
    kernel, browser = opening
    with pytest.raises(ValueError, match="byte count"):
        phase_times(kernel, browser, 5)
    browser[2]["bytes"], browser[3]["bytes"] = 2, 4
    with pytest.raises(ValueError, match="chunks disagree"):
        phase_times(kernel, browser, 6)


@pytest.mark.parametrize("invalid", [float("nan"), -1, 0])
def test_clock_skew_or_pick_before_draw(opening, invalid):
    kernel, browser = opening
    browser[-1]["ms"] = invalid
    with pytest.raises(ValueError, match="Out-of-order"):
        phase_times(kernel, browser, 6)
    browser[-1]["ms"] = 150
    kernel[0]["epoch_ms"] = invalid
    with pytest.raises(ValueError, match="timing"):
        phase_times(kernel, browser, 6)


def test_frame_must_resolve_before_replaying_the_section():
    trace = _events(0, ("native_load_start", 0), ("camera_change", 1), ("native_load_end", 2), ("section_disc", 4))
    trace[1].update(radius=120, target=[1, 2, 3])
    trace[3].update(camera=120, radius=36)
    scene = dict(discRadius=36, lastDraw=10, camera=dict(radius=120, target=[1, 2, 3]))
    fixed = dict(discRadius=36, lastDraw=20)
    _check_framing(trace, scene, fixed)
    with pytest.raises(ValueError, match="section radius"):
        _check_framing(trace, scene, dict(fixed, discRadius=15))
    trace[1]["ms"] = 3
    with pytest.raises(ValueError, match="Unresolved"):
        _check_framing(trace, scene, fixed)


@pytest.fixture
def switches():
    return {
        "draws": [
            dict(name="A" if i % 2 else "B", controllers=i + 2, bytes=12, staged=[5, 7], ms=i + 1) for i in range(30)
        ],
        "retained": 0,
        "kernel": {"peak_rss": 400},
        "heap": {"closed": 200},
    }


def test_nearest_rank_and_distinct_switch_goals(switches):
    stats = cold_switches(switches, BROWSER_LIMIT)
    assert stats["p95_ms"] == 29
    assert stats["median_ms"] == 15.5
    assert stats["target_met"] and stats["within_budget"]
    switches["draws"][0]["ms"] = 1000
    switches["draws"][1]["ms"] = 2000
    slower = cold_switches(switches, BROWSER_LIMIT)
    assert not slower["target_met"] and slower["within_budget"]
    assert not cold_switches(switches, BROWSER_LIMIT + 1)["within_budget"]
    switches["draws"][0].update(bytes=WEBGL_LIMIT + 1, staged=[WEBGL_LIMIT, 1])
    assert not cold_switches(switches, BROWSER_LIMIT)["within_budget"]


@pytest.mark.parametrize(
    "modification",
    [
        {"name": "B"},
        {"controllers": 2},
        {"staged": [12]},
        {"bytes": 11},
        {"ms": float("nan")},
    ],
)
def test_unverified_switch(switches, modification):
    switches["draws"][1].update(modification)
    with pytest.raises(ValueError, match="switch 2"):
        cold_switches(switches, 50)


def test_missing_switches_or_retained_controllers(switches):
    with pytest.raises(ValueError, match="retained"):
        cold_switches(dict(switches, retained=1), 50)
    switches["draws"].pop()
    with pytest.raises(ValueError, match="Missing switches"):
        cold_switches(switches, 50)


def test_source_receiver_cannot_silently_replace_installed_checks(tmp_path, monkeypatch):
    cells = runpy.run_path(str(Path(__file__).with_name("_jupyter_scale_movie.py")))["notebook_cells"]
    for key in ("STUDY", "FIXTURE"):
        monkeypatch.setenv("MOLSYSVIEWER_HP35_" + key, str(tmp_path))
    monkeypatch.delenv("MOLSYSVIEWER_INSTALLED_OBSERVER", raising=False)
    with pytest.raises(KeyError, match="MOLSYSVIEWER_INSTALLED_OBSERVER"):
        cells(tmp_path, {}, trace_mount=True)
    source = cells(tmp_path, {}, trace_mount=True, source=True)[0]
    assert "baseline-inputs.json" in source and "record_loaded" not in source
    for key in ("OBSERVER", "PAIR_RECEIPT"):
        monkeypatch.setenv("MOLSYSVIEWER_INSTALLED_" + key, __file__)
    installed = cells(tmp_path, {}, trace_mount=True)[0]
    assert "checker.record_loaded" in installed and "baseline-inputs.json" not in installed
    for code in (source, installed):
        compile(code, "<HP35 receiver>", "exec", flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT)
