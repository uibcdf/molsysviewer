"""The live card transports opaque keys and leaves scientific results independent."""

import json
import os
import runpy
from pathlib import Path

import pytest

from molsysviewer import AddonSpec, MolSysView, addons, demo, new_view

POINTS = [
    {"key": "saved-run/alpha", "value": 0.85, "label": "Pose A"},
    {"key": "saved-run/beta", "value": 0.85, "label": "Pose B"},
    {"key": "saved-run/empty", "value": 0.0, "label": "Geometry unavailable"},
]


@pytest.fixture
def source():
    addons.register(AddonSpec(name="result-card-control"))
    view = demo["pentalanine"]
    view.addons.enable("result-card-control")
    try:
        yield view
    finally:
        view.close()
        addons.unregister("result-card-control")


def select(view, card_id, key, endpoint="primary"):
    view._handle_frontend_event(
        {
            "event": "result_plot_selected",
            "card_id": card_id,
            "key": key,
            "request_id": "test-request",
            "_result_plot_endpoint_id": endpoint,
        }
    )


def test_point_keys_survive_ties_and_stale_cards_are_ignored(source):
    service = source.addons.manager.result_plots
    events = []
    state = source.export_state()
    index = source.player.index
    first = service.show("result-card-control", POINTS, events.append)
    select(source, first, POINTS[0]["key"])
    select(source, first, POINTS[1]["key"])
    select(source, first, POINTS[2]["key"])
    assert events == [{"card_id": first, "key": point["key"]} for point in POINTS]
    second = service.show("result-card-control", POINTS[::-1], events.append)
    assert first != second
    select(source, first, POINTS[0]["key"])
    select(source, second, "unknown")
    select(source, second, POINTS[0]["key"], "closed-canvas")
    assert len(events) == 3
    source._endpoint_transfers.register("live-canvas", "canvas")
    select(source, second, POINTS[0]["key"], "live-canvas")
    assert events[-1] == {"card_id": second, "key": POINTS[0]["key"]}
    assert source.player.index == index
    assert source.export_state() == state
    assert any(m["op"] == "set_result_plots" for m in source.build_popup_scene_snapshot("canvas"))
    assert not any(m["op"] == "set_result_plots" for m in source.build_popup_scene_snapshot("panel"))
    assert not any(m["op"] == "set_result_plots" for m in source._build_static_export_snapshot())


def test_failed_replacement_retains_card_and_disabling_owner_retires_it(source):
    service = source.addons.manager.result_plots
    events = []
    card = service.show("result-card-control", POINTS, events.append)
    for invalid in ([POINTS[0], POINTS[0]], [{**POINTS[0], "value": float("inf")}], []):
        with pytest.raises(ValueError):
            service.show("result-card-control", invalid, events.append)
    select(source, card, POINTS[1]["key"])
    source.addons.disable("result-card-control")
    select(source, card, POINTS[1]["key"])
    assert events == [{"card_id": card, "key": POINTS[1]["key"]}]
    assert service._message()["cards"] == []
    with pytest.raises(ValueError, match="Enable add-on"):
        service.show("result-card-control", POINTS, events.append)


def test_dense_result_plot_preserves_axis_labels_and_point_keys(source):
    plots = source.addons.manager.result_plots
    points = [
        {"key": f"pose/{index}", "value": 0.5, "label": f"Pose {index}", "x_tick": str(index)}
        for index in range(plots.max_points)
    ]
    events = []
    card = plots.show("result-card-control", points, events.append, x_label="Pose index")
    message = plots._message()["cards"][0]
    assert message["x_label"] == "Pose index"
    assert message["points"] == points
    select(source, card, points[-1]["key"])
    assert events == [{"card_id": card, "key": points[-1]["key"]}]

    with pytest.raises(ValueError, match="ordered result points"):
        plots.show("result-card-control", [*points, POINTS[0]], events.append)
    assert plots._message()["cards"][0]["id"] == card


def test_retiring_a_card_discards_unpresented_child_only(source):
    plots = source.addons.manager.result_plots
    presentations = source.addons.manager.presentations
    independent = presentations.prepare(lambda child: new_view(source.molsys, view=child), title="Other result")
    handles = []

    def inspect(event):
        handle = presentations.prepare(lambda child: new_view(source.molsys, view=child), title=event["key"])
        handles.append((handle, presentations.get(handle)))
        return {"presentation_id": handle}

    card = plots.show("result-card-control", POINTS, inspect)
    select(source, card, POINTS[0]["key"])
    assert not handles[0][1].closed
    source._handle_frontend_event({"event": "result_plot_closed", "card_id": card})
    plots.close(card)
    assert handles[0][1].closed
    assert not presentations.get(independent).closed
    assert not source.closed


def test_card_lifetime_does_not_require_a_molecular_system():
    addons.register(AddonSpec(name="empty-result-card"))
    try:
        view = MolSysView()
        with view:
            view.addons.enable("empty-result-card")
            plots = view.addons.manager.result_plots
            plots.show("empty-result-card", POINTS, lambda event: None)
        assert plots._message()["cards"] == []
    finally:
        addons.unregister("empty-result-card")


@pytest.mark.jupyter_runtime
def test_result_destinations_in_jupyterlab(tmp_path):
    if os.environ.get("MOLSYSVIEWER_JUPYTER_TEST") != "1":
        pytest.skip("Select MOLSYSVIEWER_JUPYTER_TEST=1 for live result plot receiving.")
    runner = runpy.run_path(str(Path(__file__).with_name("_jupyter_live_capture.py")))["run"]
    output = tmp_path / "destinations"
    assert runner(output, profile="result-plot-destinations") == 0, f"Private result diagnostics: {output}"
    assert json.loads((output / "observations.json").read_text()) == {
        "outcome": "passed",
        "blocked_retry": True,
        "late_tab": True,
        "same_handle": True,
        "focus": True,
    }


@pytest.mark.jupyter_runtime
def test_live_independent_result_plot(tmp_path):
    if os.environ.get("MOLSYSVIEWER_JUPYTER_TEST") != "1":
        pytest.skip("Select MOLSYSVIEWER_JUPYTER_TEST=1 for live result plot receiving.")
    runner = runpy.run_path(str(Path(__file__).with_name("_jupyter_live_capture.py")))["run"]
    output = tmp_path / "jupyter-result-plot"
    assert runner(output, profile="result-plots") == 0, f"Private result plot diagnostics: {output}"
    observed = json.loads((output / "observations.json").read_text())
    assert observed == {
        "outcome": "passed",
        "keys": ["saved-q/a", "saved-q/b", "saved-q/no-geometry"],
        "result_plot_activations": 3,
        "unexpected_page_errors": 0,
    }


@pytest.mark.jupyter_runtime
def test_live_result_plot_follows_initiating_notebook_output(tmp_path):
    if os.environ.get("MOLSYSVIEWER_JUPYTER_TEST") != "1":
        pytest.skip("Select MOLSYSVIEWER_JUPYTER_TEST=1 for live result plot receiving.")
    runner = runpy.run_path(str(Path(__file__).with_name("_jupyter_live_capture.py")))["run"]
    output = tmp_path / "jupyter-result-routing"
    assert runner(output, profile="result-plot-routing") == 0, f"Private result routing diagnostics: {output}"
    observed = json.loads((output / "observations.json").read_text())
    assert observed == {
        "outcome": "passed",
        "result_cells": [0, 0, 0, 2, 2, 2],
        "stale_close_ignored": True,
        "stale_window_close_ignored": True,
        "redisplayed": True,
        "unexpected_page_errors": 0,
    }
