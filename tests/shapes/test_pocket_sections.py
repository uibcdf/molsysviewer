"""A section opens the surrounding structure without editing the pocket."""

import numpy as np
import pytest
from molsysviewer.viewer.panel_actions import dispatch_panel_action

import molsysviewer as msv
from molsysviewer import pyunitwizard as puw


def _fill(view):
    return view.shapes.add_pocket_blob(
        centers=puw.quantity([[1, 2, 3], [3, 4, 5]], "angstrom"),
        radii=puw.quantity([1.0, 3.0], "angstrom"),
        tag="fill",
    )


def test_wall_anchors_use_distinct_current_atoms_in_input_order_and_freeze():
    with msv.demo["pentalanine"] as source, source.extract(structure_indices=[0, 8]) as view:
        wall = view.shapes.add_pocket_surface(atom_indices=[8, 1, 4, 1], tag="wall")
        fill = _fill(view)
        coords = puw.get_value(view.get_coordinates(), to_unit="angstrom")[:, [8, 1, 4]]
        center = coords.mean(axis=1)
        assert not np.allclose(*center)
        view.player.go_to_structure(1)
        np.testing.assert_allclose(puw.get_value(wall.get_coordinates(), to_unit="angstrom"), coords[1])
        section = view.scene.add_section("centroid:wall", "toward:fill")
        delta = [2, 3, 4] - center[1]
        np.testing.assert_allclose(section.get_normal(), delta / np.linalg.norm(delta))
        view.player.go_to_structure(0)
        np.testing.assert_allclose(puw.get_value(section.get_point(), to_unit="angstrom"), center[1])
        np.testing.assert_allclose(puw.get_value(wall.get_center(), to_unit="angstrom"), center[0])
        sent = []
        view._ready = True
        view.widget.send = sent.append
        wall.focus()
        np.testing.assert_allclose(next(m for m in sent if m["op"] == "zoom_to_position")["center"], center[0])
        fill.set_coordinates(puw.quantity([[0, 2, 0], [4, 2, 0]], "angstrom"))
        assert fill.info()["op"] == "add_pocket_blob"
        options = next(item["options"] for item in view.export_state()["shapes"] if item["tag"] == "fill")
        np.testing.assert_allclose(options["centers"], [[0, 2, 0], [4, 2, 0]])
        assert "alpha_spheres" not in options
        cut = view.scene.add_section("centroid:fill", [1, 0, 0])
        np.testing.assert_allclose(puw.get_value(cut.get_point(), to_unit="angstrom"), [2, 2, 0])
        with pytest.raises(ValueError):
            fill.set_coordinates(wall.get_coordinates())
        with pytest.raises(NotImplementedError):
            wall.set_coordinates(fill.get_coordinates())


def test_studio_cut_faces_camera_and_round_trips_independently(tmp_path):
    with puw.context(standard_units=["pm", "ps", "radians"]), msv.demo["dialanine"] as view:
        _fill(view)
        view.regions.add(atom_indices=[0, 1], tag="fill")
        view.active_selection.set([3, 6], syntax="Indices", skip_digestion=True)
        view.scene.add_section([0, 0, 0], [1, 0, 0], tag="prior")
        view.history.clear()
        before = view.export_state()
        view._handle_frontend_event(
            {
                "event": "interaction_context_action",
                "action": "create_section_from_pocket",
                "shape_op": "add_pocket_blob",
                "tag": "fill",
                "camera_forward": [0, -3, -4],
            }
        )
        prior, section = view.scene.sections()
        assert prior.tag == "prior"
        np.testing.assert_allclose(puw.get_value(section.get_point(), to_unit="angstrom"), [2, 3, 4])
        np.testing.assert_allclose(section.get_normal(), [0, 0.6, 0.8])
        after = view.export_state()
        # Automatic section IDs remain reserved after undo or deletion.
        before["tag_high_water_marks"]["section"] += 1
        assert after == {**before, "sections": after["sections"]}
        assert list(view.active_selection.atom_indices) == [3, 6]
        assert view.history.undo() and view.export_state() == before
        assert view.history.redo() and view.export_state() == after
        view.save_session(tmp_path / "cut.msv")
        with msv.load_session(tmp_path / "cut.msv") as restored:
            assert restored.export_state() == after
            restored.scene.sections()[-1].delete()
            assert restored.export_state() == before


def test_invalid_pocket_or_camera_does_not_add_a_plane():
    with msv.demo["dialanine"] as view:
        wall = view.shapes.add_pocket_surface(atom_indices=[8, 1, 4], tag="wall")
        action = dict(
            action="create_section_from_pocket", shape_op="add_pocket_surface", tag="wall", camera_forward=[1, 0, 0]
        )
        before = view.export_state()
        view.history.clear()
        for invalid in (
            {"shape_op": "add_pocket_blob"},
            {"tag": "missing"},
            *({"camera_forward": value} for value in (None, [0, 0, 0], [1, float("nan"), 2], [1], ["3", 2, 1])),
        ):
            with pytest.raises(ValueError):
                dispatch_panel_action(view, {**action, **invalid})
            assert view.export_state() == before
            assert not view.history.can_undo()
        dispatch_panel_action(view, action)
        (section,) = view.scene.sections()
        np.testing.assert_allclose(
            puw.get_value(section.get_point(), to_unit="nm"), puw.get_value(wall.get_center(), to_unit="nm")
        )
        np.testing.assert_allclose(section.get_normal(), [-1, 0, 0])


def test_structure_cut_is_unavailable_in_a_shape_only_scene():
    with msv.MolSysView() as view:
        fill = _fill(view)
        assert view._shape_summary_records()[0]["can_section"] is False
        np.testing.assert_allclose(puw.get_value(fill.get_center(), to_unit="angstrom"), [2, 3, 4])
        with pytest.raises(ValueError, match="loaded molecular system"):
            dispatch_panel_action(
                view,
                dict(
                    action="create_section_from_pocket",
                    shape_op="add_pocket_blob",
                    tag="fill",
                    camera_forward=[0, 0, -1],
                ),
            )
        assert not view.scene.sections()


def test_out_of_range_wall_does_not_clip_a_partial_atom_set():
    with msv.demo["dialanine"] as view:
        view.shapes.add_pocket_surface(atom_indices=[1, 9999], tag="wall")
        with pytest.raises(ValueError, match="lining atom indices"):
            view.scene.add_section("centroid:wall", [0, 1, 0])
        assert not view.scene.sections()


def test_alpha_set_keeps_its_separate_center_storage():
    with msv.demo["dialanine"] as view:
        shape = view.shapes.add_set_alpha_spheres(
            centers=puw.quantity([[1, 2, 3]], "angstrom"),
            radii=puw.quantity([1.0], "angstrom"),
            atom_centers=puw.quantity([[4, 5, 6]], "angstrom"),
            tag="alpha",
        )
        shape.set_coordinates(puw.quantity([[2, 3, 4]], "angstrom"))
        options = view.export_state()["shapes"][0]["options"]
        assert "centers" not in options
        np.testing.assert_allclose(options["alpha_spheres"]["centers"], [[2, 3, 4]])
        np.testing.assert_allclose(options["atom_spheres"]["centers"], [[4, 5, 6]])
        np.testing.assert_allclose(puw.get_value(shape.get_coordinates(), to_unit="angstrom"), [[2, 3, 4]])
