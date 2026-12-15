"""Live Gaussian display edits keep the original scientific inputs."""

from copy import deepcopy

import pytest

import molsysviewer as msv
from molsysviewer import pyunitwizard as puw


def _fill(view):
    return view.shapes.add_pocket_blob(
        centers=puw.quantity([[0, 0, 0], [3, 0, 0]], "angstrom"),
        radii=puw.quantity([1.5, 2.0], "angstrom"),
        values=[1, -1],
        color_map="viridis",
        iso_levels=[0.25, 0.5],
        iso_alphas=[0.4, 0.7],
        tag="fill",
        layer_tag="cavity",
    )


def _wall(view):
    return view.shapes.add_pocket_surface(
        atom_indices=[8, 1, 4],
        scalars=[1, -1, 0],
        grid={"smoothness": 1.2, "radius_offset": 0.3},
        mouth_atom_indices=[[1, 4]],
        tag="wall",
    )


def test_pocket_display_is_one_edit_with_units_and_retains_the_scene(tmp_path):
    with puw.context(standard_units=["pm", "ps", "radians"]), msv.demo["dialanine"] as view:
        with view.attributed_to("cavity-test"):
            shape = _fill(view)
            _wall(view)
        shape.hide()
        before = view.export_state()
        view.history.clear()
        shape.set_pocket_display(grid_spacing="0.06 nm", smoothing=0.75, wireframe=True, wireframe_size=1.5)
        assert view.shapes.resolve(shape.reference) is shape
        assert not shape.info()["visible"]
        expected = deepcopy(before)
        options = next(item["options"] for item in expected["shapes"] if item["tag"] == "fill")
        options.update(resolution=pytest.approx(0.6), smoothing=0.75, wireframe=True, wireframe_size=1.5)
        assert view.export_state() == expected
        after = view.export_state()
        assert view.history.undo()
        assert view.export_state() == before
        assert view.history.redo()
        assert view.export_state() == after
        view.save_session(tmp_path / "filled.msv")
        with msv.load_session(tmp_path / "filled.msv") as restored:
            assert restored.export_state() == after
            fill = restored.shapes.get("fill")
            fill.set_pocket_display(wireframe=False)
            assert fill.info()["pocket_display"]["wireframe"] is False
            fill.set_pocket_display(wireframe=True)
            assert restored.export_state() == after


def test_wall_display_merges_grid_edits_without_replacing_the_mapping():
    with msv.demo["dialanine"] as view:
        wall = _wall(view)
        before = view.export_state()
        wall.set_pocket_display(grid_spacing="0.5 angstrom")
        expected = deepcopy(before)
        grid = expected["shapes"][0]["options"]["grid"]
        grid["resolution"] = pytest.approx(0.5)
        assert view.export_state() == expected
        wall.set_pocket_display(radius_offset="0 pm", smoothing=2)
        grid.update(radius_offset=0.0, smoothness=2.0)
        assert view.export_state() == expected
        assert view.shapes.get("wall") is wall


@pytest.mark.parametrize(
    "edit",
    [
        {"grid_spacing": 0.4},
        {"grid_spacing": "3 ps"},
        {"grid_spacing": "0.2 angstrom"},
        {"grid_spacing": puw.quantity([1, 2], "nm")},
        {"smoothing": float("nan")},
        {"smoothing": 0},
        {"wireframe": 1},
        {"wireframe_size": float("inf")},
        {"wireframe_size": 0.09},
        {"radius_offset": "0.5 angstrom"},
    ],
)
def test_invalid_fill_edit_is_atomic(edit):
    with msv.demo["dialanine"] as view:
        fill = _fill(view)
        view.history.clear()
        before = view.export_state()
        with pytest.raises(ValueError):
            fill.set_pocket_display(**{"wireframe": True, **edit})
        assert view.export_state() == before
        assert not view.history.can_undo()


def test_wall_rejects_fill_controls_and_invalid_grid_edits():
    with msv.demo["dialanine"] as view:
        wall = _wall(view)
        before = view.export_state()
        for edit in ({"wireframe": False}, {"wireframe_size": 1}, {"radius_offset": "-1 nm"}, {"grid_spacing": "0 pm"}):
            with pytest.raises(ValueError):
                wall.set_pocket_display(smoothing=1.8, **edit)
            assert view.export_state() == before


def test_legacy_fill_summary_matches_renderer_defaults_and_floors_without_rewriting_options():
    with msv.demo["dialanine"] as view:
        _fill(view)
        state = view.export_state()
        state["shapes"][0]["options"].update(resolution=0.05, smoothing=None, wireframe_size=0.05)
        view.import_state(state)
        assert view._shape_summary_records()[0]["pocket_display"] == {
            "grid_spacing": {"magnitude": 0.25, "unit": "angstrom"},
            "smoothing": 1.0,
            "wireframe": False,
            "wireframe_size": 0.1,
        }
        assert view.export_state() == state
