"""Public geometry edits reconcile real trajectories and scientific coverage."""

import molsysmt as msm
import numpy as np
import pytest

import molsysviewer as msv
from molsysviewer import pyunitwizard as puw


@pytest.fixture
def view():
    view = msv.new_view(msv.demo["pentalanine"].molsys, structure_indices=[0, 8, 3], debug_js=True)
    result = msm.Interactions.from_records(
        [
            {
                "structure_index": frame,
                "interaction_type": "hbond",
                "participants": [
                    {"role": role, "atom_indices": [index]}
                    for index, role in enumerate(("donor", "hydrogen", "acceptor"))
                ],
            }
            for frame in range(3)
        ],
        n_atoms=view.molsys.get_n_atoms(),
        n_structures=3,
        evaluated_structure_indices=[0, 1, 2],
        method="coordinate_edit_fixture",
    )
    view.interactions.attach(result, name="contacts", assume_aligned=True)
    view.interactions.add("contacts", tag="hb")
    return view


@pytest.mark.parametrize("method", ["set_coordinates", "partial_coordinates_update"])
def test_coordinate_edits_invalidate_only_edited_structures_and_refresh_projection(view, method):
    before = puw.get_value(view.get_coordinates(), to_unit="nm")
    projected = view.interactions._frame(view.interactions["hb"], 0)
    assert projected["links"]
    revision = view.interactions._system_revision
    values = before[[2, 0], 2:3, :] + np.array([[[1.0, 0.0, 0.0]], [[2.0, 0.0, 0.0]]])
    getattr(view, method)(puw.quantity(values, "nm"), selection=[2], structure_indices=[2, 0])
    after = puw.get_value(view.get_coordinates(), to_unit="nm")
    np.testing.assert_allclose(after[[2, 0], 2:3, :], values)
    np.testing.assert_array_equal(after[1], before[1])
    np.testing.assert_array_equal(after[:, :2], before[:, :2])
    np.testing.assert_array_equal(view.interactions.get_analysis("contacts").evaluated_structure_indices, [1])
    assert view.interactions._system_revision > revision
    assert view.interactions._frame(view.interactions["hb"], 0)["status"] == "unevaluated"
    assert view.interactions._frame(view.interactions["hb"], 0)["links"] == []
    assert not view.history.can_undo()
    projection = view._materialize_molecular_projection(view._current_molecular_projection)
    np.testing.assert_allclose(projection["payload"]["structures"][0]["coordinates"][2], after[0, 2] * 10)
    if method == "partial_coordinates_update":
        message = next(item for item in reversed(view._test_message_log) if item.get("op") == method)
        assert message["structure_indices"] == [2, 0]
        assert message["coordinate_unit"] == "angstrom"
        np.testing.assert_allclose(message["coordinates"], values * 10)


@pytest.mark.parametrize("method", ["set_coordinates", "partial_coordinates_update", "set_box"])
def test_molecular_edits_retire_registered_geometry_selectively(view, method):
    if method == "set_box":
        view.set_box(puw.quantity(4.0 * np.eye(3), "nm"))
    with view.attributed_to("cavity-receiver"):
        independent = view.shapes.add_sphere(tag="independent", layer_tag="cavity")
        with view.shapes.derived_from([2, 0]):
            first, second = view.shapes.add_sphere(
                center="[[0,0,0],[1,0,0]] nm", tag=["first", "second"], layer_tag="cavity"
            )
        with view.shapes.derived_from(1):
            other = view.shapes.add_sphere(tag="other-frame")
        with view.shapes.derived_from("all"):
            whole = view.shapes.add_sphere(tag="all-frames")
    first.hide()
    assert view.history.undo() and view.history.redo()
    for shape in (independent, first, second, other, whole):
        assert view.shapes.resolve(shape.reference) is not None
    view.set_structure(2)
    view.set_structure(0)
    assert not view.shapes.resolve(first.reference).info()["visible"]
    before = view.export_state()
    notifications = []
    view.on_molecular_change(notifications.append)
    with pytest.raises(ValueError):
        getattr(view, method)(puw.quantity([1, 1], "nm"), structure_indices=[0])
    assert view.export_state() == before
    assert not notifications
    assert view.history.can_undo()

    if method == "set_box":
        view.set_box(puw.quantity(5.0 * np.eye(3), "nm"), structure_indices=0)
    else:
        value = view.get_coordinates(selection=[2], structure_indices=0) + puw.quantity([0.1, 0, 0], "nm")
        getattr(view, method)(value, selection=[2], structure_indices=0)

    for shape in (first, second, whole):
        assert view.shapes.resolve(shape.reference) is None
    for shape in (independent, other):
        assert view.shapes.resolve(shape.reference) is view.shapes[shape.tag]
    assert notifications == [{"event": "molecular_changed", "structure_indices": (0,)}]
    assert {row["tag"] for row in view.export_state()["shapes"]} == {"independent", "other-frame"}
    replay = view.build_popup_scene_snapshot("canvas", include_molecular=False)
    assert {row["options"]["tag"] for row in replay if row["op"] == "add_sphere"} == {"independent", "other-frame"}
    assert not view.history.can_undo() and not view.history.can_redo()
    replacement = view.shapes.add_sphere(tag="first")
    assert replacement.reference != first.reference
    with msv.demo["dialanine"] as source:
        view.load(source.molsys, mode="replace")
    assert view.shapes.resolve(other.reference) is None


def test_molecular_changes_notify_the_view_through_load_edit_and_reset(view):
    events = []
    removed_events = []

    def record(event):
        # In a managed reconciliation this reader requires the outer edit to
        # have committed both target and projection.
        status = view.addons.manager.system_edits.get_status()
        events.append((event["structure_indices"], status["state"], view.molsys))
        if view.regions.get("lining") is not None:
            with view.history.suspended():
                view.regions.delete("lining")

    view.on_molecular_change(record)
    view.on_molecular_change(removed_events.append)
    view.set_structure(1)
    view.regions.add([0, 1], tag="retained-region", representation="sticks")
    view.shapes.add_sphere(tag="history-only")
    assert view.history.undo() and view.history.redo()
    assert not events

    view.regions.add([2, 3], tag="lining", representation="sticks")
    target = view.molsys
    edits = view.addons.manager.system_edits
    coordinates = view.get_coordinates() + puw.quantity([0.1, 0, 0], "nm")
    edits.execute(
        lambda molsys: {"changed": True, "run": lambda: msm.set(molsys, coordinates=coordinates)},
        name="reconcile-molecular-input",
        update_view=False,
    )
    assert not events
    view.off_molecular_change(removed_events.append)
    edits.synchronize()
    assert not removed_events
    assert events == [(None, "synchronized", target)]
    assert view.regions.tags() == ["retained-region"]
    assert sum(row.get("op") == "delete_region" and row.get("tag") == "lining" for row in view._test_message_log) == 1
    assert not view.history.can_undo() and not view.history.can_redo()

    view.load(msv.demo["pentalanine"].molsys, mode="replace")
    replacement = view.molsys
    assert replacement is not target
    assert events[-1] == (None, "synchronized", replacement)
    view.reset_viewer()
    assert events[-1] == (None, "synchronized", None)
    view.reset_viewer()
    assert len(events) == 3
    view.off_molecular_change(record)
    view.load(msv.demo["pentalanine"].molsys)
    assert len(events) == 3


def test_load_notification_observes_committed_source_regions():
    with msv.demo["dialanine"] as source, msv.MolSysView() as view:
        events = []
        view.on_molecular_change(
            lambda event: events.append((event, [block["label"] for block in view.load_blocks], view.regions.tags()))
        )
        view.load(source.molsys, label="first")
        view.load(source.molsys, mode="add", label="second")
        notification = {"event": "molecular_changed", "structure_indices": None}
        assert events == [(notification, ["first"], []), (notification, ["first", "second"], ["first", "second"])]


def test_reentrant_molecular_notifications_keep_acceptance_order(view):
    events = []
    coordinates = view.get_coordinates(selection=[0], structure_indices=1) + puw.quantity(0.1, "nm")

    def edit_second_frame(event):
        if event["structure_indices"] == (0,):
            view.partial_coordinates_update(coordinates, selection=[0], structure_indices=1)
        raise RuntimeError("Subscriber error must leave later callbacks runnable")

    view.on_molecular_change(edit_second_frame)
    view.on_molecular_change(lambda event: events.append(event["structure_indices"]))
    initial = view.get_coordinates(selection=[0], structure_indices=0) + puw.quantity(0.1, "nm")
    view.partial_coordinates_update(initial, selection=[0], structure_indices=0)
    assert events == [(0,), (1,)]


def test_close_retires_remaining_molecular_callbacks():
    with msv.demo["dialanine"] as view:
        events = []
        view.on_molecular_change(lambda event: view.close())
        view.on_molecular_change(events.append)
        coordinates = view.get_coordinates(selection=[0], structure_indices=0) + puw.quantity(0.1, "nm")
        view.partial_coordinates_update(coordinates, selection=[0])
        assert view.closed and not events
        assert not view._molecular_change_callbacks and not view._molecular_change_events
        with pytest.raises(RuntimeError, match="closed view"):
            view.on_molecular_change(events.append)


def test_derivation_scope_rejects_invalid_indices_and_creation_after_edit(view):
    for indices in (None, [], True, [False], -1, [3], [0.5]):
        with pytest.raises(ValueError), view.shapes.derived_from(indices):
            pytest.fail("An invalid structure selection opened a derivation scope.")
    with view.shapes.derived_from(0):
        coordinates = view.get_coordinates(selection=[0], structure_indices=0)
        view.partial_coordinates_update(coordinates + puw.quantity(0.1, "nm"), selection=[0])
        with pytest.raises(ValueError, match="input changed"):
            view.shapes.add_sphere(tag="late")
    assert "late" not in view.shapes.tags()


@pytest.mark.parametrize(
    "structures, values",
    [
        ([3], np.zeros((1, 1, 3))),
        ([True], np.zeros((1, 1, 3))),
        ([0.5], np.zeros((1, 1, 3))),
        ([0, 0], np.zeros((2, 1, 3))),
        ([0], np.zeros((1, 2, 3))),
        ([0], np.full((1, 1, 3), np.nan)),
    ],
)
def test_rejected_coordinate_edits_preserve_system_analysis_and_history(view, structures, values):
    before = puw.get_value(view.get_coordinates(), to_unit="nm")
    analysis = view.interactions.get_analysis("contacts")
    state = view.export_state()
    undo = list(view.history._undo)
    with pytest.raises(Exception):
        view.partial_coordinates_update(puw.quantity(values, "nm"), selection=[2], structure_indices=structures)
    np.testing.assert_array_equal(puw.get_value(view.get_coordinates(), to_unit="nm"), before)
    assert view.interactions.get_analysis("contacts") is analysis
    assert view.export_state() == state
    assert view.history._undo == undo


def test_edit_supersedes_pending_native_buffers_before_lazy_fallback(view):
    with view.shapes.derived_from(0):
        retired = view.shapes.add_sphere(tag="affected")
    with view.shapes.derived_from(1):
        retained = view.shapes.add_sphere(tag="unaffected")
    sent = []
    view.widget.send = lambda message, buffers=None: sent.append(dict(message))
    view._handle_frontend_event(
        {"event": "ready", "capabilities": {"binary_structure_data": [1], "max_buffer_bytes": 16 * 1024 * 1024}}
    )
    manager = view._structure_transfer_manager(None)
    old = manager.active
    assert old is not None
    values = puw.get_value(view.get_coordinates(selection=[2], structure_indices=[0]), to_unit="nm") + 1
    view.partial_coordinates_update(puw.quantity(values, "nm"), selection=[2], structure_indices=[0])
    assert manager.active is not old
    assert any(m.get("op") == "structure_data_cancel" for m in sent)
    assert view.shapes.resolve(retired.reference) is None
    assert view.shapes.resolve(retained.reference) is retained
    projection = view._materialize_molecular_projection(view._current_molecular_projection)
    np.testing.assert_allclose(projection["payload"]["structures"][0]["coordinates"][2], values[0, 0] * 10)
