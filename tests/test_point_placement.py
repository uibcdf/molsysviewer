"""Lifetime and authority checks for transient work-plane placement."""

import importlib.util
import json
import os
import runpy
from pathlib import Path

import numpy as np
import pytest

from molsysviewer import AddonSpec, View, addons, demo
from molsysviewer import pyunitwizard as puw


@pytest.fixture
def enabled_addon():
    name = "point-placement-test"
    addons.register(AddonSpec(name=name))
    try:
        yield name
    finally:
        addons.unregister(name)


def start(view, addon, callback, **options):
    view.addons.enable(addon)
    view._handle_frontend_event({"event": "ready", "capabilities": {"point_placement": [1]}})
    return view.addons.manager.point_placement.arm(
        addon, puw.quantity([0.0, 0.0, 0.2], "nm"), [0, 0, 2], callback, **options
    )


def confirmed(view, identifier, **overrides):
    return {
        "event": "point_placement_confirmed",
        "placement_id": identifier,
        "structure_index": view.current_structure_index if view.molsys is not None else None,
        "position": [3.0, -4.0, 2.0],
        "unit": "angstrom",
        **overrides,
    }


@pytest.mark.parametrize("factory", [View, lambda: demo["pentalanine"]], ids=["empty", "loaded"])
def test_confirmation_is_one_shot_and_transient(factory, enabled_addon):
    with factory() as view:
        placements = []
        before = view.export_state()
        if view.molsys is not None:
            view.player.go_to_structure(2)
            before = view.export_state()
        identifier = start(view, enabled_addon, placements.append)
        assert view.export_state() == before
        assert not any(message["op"] == "set_point_placement" for message in view.build_popup_scene_snapshot("canvas"))
        assert not any(message["op"] == "set_point_placement" for message in view._build_static_export_snapshot())
        event = confirmed(view, identifier)
        view._handle_frontend_event(event)
        view._handle_frontend_event(event)
        assert len(placements) == 1
        placed = placements[0]
        assert placed["view"] is view and placed["canvas"] == "primary"
        assert placed["placement_id"] == identifier and placed["structure_index"] == event["structure_index"]
        np.testing.assert_allclose(puw.get_value(placed["position"], to_unit="nm"), [0.3, -0.4, 0.2])
        assert view.export_state() == before


def test_wrong_canvas_or_plane_cannot_confirm_and_closure_releases_draft(enabled_addon):
    with View() as view:
        placements = []
        view._endpoint_transfers.register("canvas-popup:example", "canvas")
        identifier = start(view, enabled_addon, placements.append, canvas="popup")
        view._handle_frontend_event(confirmed(view, identifier))
        assert view._point_placement._draft.identifier == identifier and not placements
        malformed = confirmed(view, identifier, position=[0.0, 0.0, 3.0])
        with pytest.raises(ValueError, match="outside the work plane"):
            view._point_placement._receive(malformed, "canvas-popup:example")
        assert view._point_placement._draft is None and not placements

        placement = view.addons.manager.point_placement
        identifier = start(view, enabled_addon, placements.append, canvas="popup")
        view._handle_frontend_event({"event": "popup_endpoint_closed", "popup_endpoint_id": "canvas-popup:example"})
        view._handle_frontend_event(confirmed(view, identifier, _point_placement_endpoint_id="canvas-popup:example"))
        assert view._point_placement._draft is None and not placements

        first = start(view, enabled_addon, placements.append)
        second = start(view, enabled_addon, placements.append)
        placement.cancel(first)
        assert view._point_placement._draft.identifier == second
        view.addons.disable(enabled_addon)
        view._handle_frontend_event(confirmed(view, second))
        assert view._point_placement._draft is None and not placements


def test_replacement_and_navigation_expire_gestures(enabled_addon):
    with demo["pentalanine"] as view:
        placements = []
        identifier = start(view, enabled_addon, placements.append)
        event = confirmed(view, identifier)
        view.player.go_to_structure(1)
        view._handle_frontend_event(event)
        assert view._point_placement._draft is None and not placements
        identifier = start(view, enabled_addon, placements.append)
        with demo["dialanine"] as replacement:
            view.load(replacement.molsys, mode="replace")
        view._handle_frontend_event(confirmed(view, identifier))
        assert view._point_placement._draft is None and not placements


@pytest.mark.jupyter_runtime
def test_live_point_placement(tmp_path):
    if os.environ.get("MOLSYSVIEWER_JUPYTER_TEST") != "1":
        pytest.skip("Select MOLSYSVIEWER_JUPYTER_TEST=1 for live work-plane placement.")
    runner = runpy.run_path(str(Path(__file__).with_name("_jupyter_live_capture.py")))["run"]
    output = tmp_path / "jupyter-point-placement"
    assert runner(output, profile="point-placement") == 0, f"Private placement diagnostics: {output}"
    assert json.loads((output / "observations.json").read_text()) == {"outcome": "passed", "point_placement_cases": 5}


@pytest.mark.jupyter_runtime
def test_pharmacophore_placement_switches_in_jupyterlab(tmp_path):
    if os.environ.get("MOLSYSVIEWER_JUPYTER_TEST") != "1":
        pytest.skip("Select MOLSYSVIEWER_JUPYTER_TEST=1 for live placement across tabs.")
    if importlib.util.find_spec("molsysviewer_pharmacophoremt") is None:
        pytest.skip("This integration needs the optional PharmacophoreMT add-on.")
    runner = runpy.run_path(str(Path(__file__).with_name("_jupyter_live_capture.py")))["run"]
    output = tmp_path / "placement-tabs"
    assert runner(output, profile="point-placement-tabs") == 0, f"Private placement diagnostics: {output}"
    assert json.loads((output / "observations.json").read_text()) == {"outcome": "passed", "point_placement_cases": 3}
    receipt = json.loads((output / "command-result.json").read_text())
    assert receipt["process_cleanup"]["survivors"] == receipt["process_cleanup"]["errors"] == []
