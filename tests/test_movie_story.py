"""Receive an explicit molecular story without conflating controls with simulation."""

import asyncio
import json
import os
import subprocess
from pathlib import Path
from runpy import run_path

import numpy as np
import pytest
from devtools.benchmarks.movie_receiving import _frame, _row, _stats
from devtools.benchmarks.trajectory_receiving import _row as check_trajectory
from molsysviewer._pyunitwizard import puw
from molsysviewer.interactions import _analysis_signature

import molsysviewer as msv
from tests._movie_story import ANALYSIS, DEFAULT_ANALYSIS, TIMES, make_story_view


def test_movie_timing_tracks_edges_and_keeps_first_two_seeks():
    assert [_frame(t) for t in (0, 1499.99, 1500, 1999.99, 2000, 2499.99, 2500, 3000)] == [0, 0, 1, 1, 2, 2, 0, 0]
    assert _stats([1000, 900, *range(100)]) == {"first": [1000, 900], "median": 49.5, "p95": 94, "maximum": 99}
    with pytest.raises(ValueError, match="steady"):
        _stats(list(range(101)))


def test_movie_timing_needs_the_draw_and_the_correct_empty_contact_state():
    positions = [[[0, 0, 0], [3, 0, 0]], [[0, 0, 0], [103, 0, 0]], [[0, 0, 0], [3, 0, 0]]]
    context = {"distances_nm": [0.3, 10.3, 0.3]}
    row = dict(
        active=True,
        request=1,
        draw={"at": 2, "frame": 2},
        reply=3,
        frame=2,
        plot=2,
        bytes=10,
        status="unevaluated",
        count=0,
        links=0,
        positions=positions[2],
        distance=3,
        readout="Structure 3 of 3; index 2; frame: 2 · y: 0.3; H-A distance (nm)",
    )
    _row(row, 2000, context, positions)
    for change in (
        {"status": "evaluated"},
        {"plot": 0},
        {"draw": {"at": 0, "frame": 2}},
        {"draw": {"at": 2, "frame": 0}},
        {"positions": positions[1]},
        {"distance": 0.3},
        {"readout": "stale"},
        {"links": 1},
        {"active": False},
    ):
        with pytest.raises(ValueError):
            _row(dict(row, **change), 2000, context, positions)


def test_plot_navigation_keeps_the_source_time_and_reference_frame():
    xyz = [[i, 0, 0] for i in range(62)]
    other = [[i, 0, 1] for i in range(62)]
    source = dict(xyz=[xyz, xyz, other], values=[5, 5, 5], times=[10.0, 90.0, 40.0])
    atoms = [1, 2, 3, 4]
    row = dict(
        stamp=1,
        input=2,
        applied=3,
        draw=4,
        next=5,
        active=True,
        target=1,
        plot=1,
        frame=1,
        kernel=dict(index=1, mode="dynamic", atoms=atoms),
        reference=2,
        camera={},
        partnerCamera={},
        bytes=1,
        atoms=atoms,
        component=atoms,
        xyz=xyz,
        other=other,
        readout="Structure 2 of 10; index 1; x: 90 · y: 5; Distance (Å)",
    )
    assert check_trajectory(row, source, 0, 0) == 0
    for change in (
        dict(other=xyz),
        dict(component=[1]),
        dict(kernel=dict(index=1, mode="dynamic", atoms=[1, 2, 3, 5])),
        dict(applied=5),
        dict(readout=row["readout"].replace("90", "20")),
    ):
        with pytest.raises(ValueError):
            check_trajectory(dict(row, **change), source, 0, 0)


def test_story_uses_native_candidates_explicit_controls_and_evaluated_coverage(tmp_path):
    view, context = make_story_view()
    with view:
        recipe = view.movie.to_dict()
        result = view.interactions.get_analysis(ANALYSIS)
        before = _analysis_signature(result)
        default_before = _analysis_signature(view.interactions.get_analysis(DEFAULT_ANALYSIS))
        coordinates = puw.get_value(view.get_coordinates(), to_unit="nm").copy()
        assert context["controls"][1].startswith("synthetic")
        assert context["calculation"]["distance_threshold_nm"] == 0.4
        assert 0.23 < context["distances_nm"][0] <= 0.4
        assert context["distances_nm"][1] > 5
        for frame, evaluated, count in [(0, [0], result.n_interactions), (1, [1], 0), (2, [], 0)]:
            rows = result.query(structure_indices=[frame]).to_dict()
            assert rows["evaluated_structure_indices"].tolist() == evaluated
            assert len(rows["occurrence_indices"]) == count
        samples = {at: view.movie.evaluate(at) for at in TIMES}
        assert [samples[at]["structure_index"] for at in TIMES] == [0, 0, 0, 1, 2, 0]
        view.save_session(tmp_path / "story.msv")
        with msv.load_session(tmp_path / "story.msv") as restored:
            assert restored.movie.to_dict() == recipe
            assert _analysis_signature(restored.interactions.get_analysis(ANALYSIS)) == before
            assert _analysis_signature(restored.interactions.get_analysis(DEFAULT_ANALYSIS)) == default_before
            assert {at: restored.movie.evaluate(at) for at in TIMES} == samples
            np.testing.assert_array_equal(puw.get_value(restored.get_coordinates(), to_unit="nm"), coordinates)
            assert restored.trajectory_plot.records()[0]["series"][0]["observation"] == context
        html = asyncio.run(view.movie.export_async(tmp_path / "story.html"))
        assert html["manifest"]["recipe"] == recipe
        assert html["manifest"]["composition"]["source_context"]["plots"][0]["series"][0]["observation"] == context
        assert _analysis_signature(result) == before
        np.testing.assert_array_equal(puw.get_value(view.get_coordinates(), to_unit="nm"), coordinates)


@pytest.mark.skipif(
    os.environ.get("MOLSYSVIEWER_MOVIE_BROWSER_TEST") != "1",
    reason="Select the real molecular-story browser receiving explicitly.",
)
def test_native_integrated_molecular_movie():
    subprocess.run(
        ["node", "tests/e2e/movie-story.e2e.js"],
        cwd=Path(__file__).parents[1] / "molsysviewer/js",
        check=True,
        timeout=360,
    )


@pytest.mark.jupyter_runtime
def test_live_jupyter_movie_story(tmp_path):
    if os.environ.get("MOLSYSVIEWER_JUPYTER_TEST") != "1":
        pytest.skip("Select MOLSYSVIEWER_JUPYTER_TEST=1 for the actual Jupyter Movie story.")
    output = tmp_path / "jupyter-movie-story"
    run = run_path(str(Path(__file__).with_name("_jupyter_live_capture.py")))["run"]
    assert run(output, profile="movie-story") == 0, f"Private Movie story diagnostics: {output}"
    receipt = json.loads((output / "command-result.json").read_text())
    assert receipt["browser_summary"]["movie_story_cases"] == 3
    observed = json.loads((output / "movie-story-observations.json").read_text())
    assert observed["both_views_closed"]
    assert len(observed["exports"]) == 3
    assert len(observed["snapshots"]) == 9
    assert (
        observed["restored"]["origin"]["analysis_signatures"] == observed["metadata"]["origin"]["analysis_signatures"]
    )
    assert receipt["process_cleanup"]["survivors"] == receipt["process_cleanup"]["errors"] == []
    assert not (output / "settings.json").exists()
    assert not (output / "config/jupyter_server_config.py").exists()
