"""Studio routes explicit loading intentions through real public scientific input."""

from copy import deepcopy

import molsysmt as msm
import numpy as np
import pytest
from molsysviewer.viewer.panel_actions import dispatch_panel_action

import molsysviewer as msv
from molsysviewer import pyunitwizard as puw


@pytest.fixture
def sources(tmp_path):
    source = msm.extract(
        msv.demo["pentalanine"].molsys,
        selection=list(range(10)),
        structure_indices=[0, 8, 3],
        to_form="molsysmt.MolSys",
    )
    msm.set(source, time=None, box=None)
    paths = []
    for index in range(4):
        item = msm.copy(source)
        msm.set(item, coordinates=puw.quantity(puw.get_value(item.structures.coordinates, to_unit="nm") + index, "nm"))
        path = tmp_path / f"source-{index}.h5msm"
        msm.h5msm.write(item, str(path))
        paths.append(str(path))
    return paths


def _view():
    view = msv.new_view(debug_js=True)
    view._ready = True
    sent = []
    view.widget.send = sent.append
    return view, sent


def _request(source, **kwargs):
    return {
        "action": "load_systems",
        "request_id": "request-1",
        "molecular_system": source,
        "mode": "add",
        "multiple": False,
        "structure_indices": [0],
        **kwargs,
    }


def test_load_choices_are_catalogue_keys_on_empty_widget_and_popups():
    with msv.MolSysView() as view:
        sent = []
        view.widget.send = sent.append
        view._handle_frontend_event({"event": "ready"})
        for messages in [sent, view.build_popup_scene_snapshot("canvas"), view.build_popup_scene_snapshot("panel")]:
            summary = next(msg for msg in messages if msg["op"] == "set_whole_summary")
            assert summary["load_demos"] == list(msv.demo)
        assert view.molsys is None
        assert view.load_blocks == []


@pytest.mark.parametrize("key", list(msv.demo))
def test_studio_demo_is_the_bundled_source_even_when_named_like_a_pdb_id(key):
    with msv.MolSysView() as view:
        dispatch_panel_action(view, _request({"demo": key}, label=key))
        (source,) = view.load_blocks
        assert source["label"] == key
        assert source["origin"]["reference"] == str(msv.demo._source(key))
        assert view.player.n_structures == 1
        assert source["structure_map"]["runs"] == [[0, 0, 1]]


def test_studio_demo_add_replace_append_and_pair_keep_exact_indices(sources):
    with msv.MolSysView() as view, msv.demo["pentalanine"] as original:
        demo = {"demo": "pentalanine"}
        dispatch_panel_action(view, _request([sources[0], {"demo": "dialanine"}], multiple=True, labels=["A", "B"]))
        assert [record["n_atoms"] for record in view.load_blocks] == [10, 22]
        assert [record["label"] for record in view.load_blocks] == ["A", "B"]
        dispatch_panel_action(view, _request(demo, mode="replace", structure_indices=[0, 8]))
        dispatch_panel_action(view, _request(demo, mode="append_structures", structure_indices=[3]))
        expected = puw.get_value(original.get_coordinates(), to_unit="nm")[[0, 8, 3]]
        np.testing.assert_allclose(puw.get_value(view.get_coordinates(), to_unit="nm"), expected)
        dispatch_panel_action(
            view,
            _request(demo, mode="add", selection=[1, 3], structure_indices=[0, 8, 3], structure_pairing="by_index"),
        )
        assert view.load_blocks[-1]["structure_map"]["runs"] == [[0, 0, 1], [8, 1, 1], [3, 2, 1]]
        np.testing.assert_allclose(puw.get_value(view.get_coordinates(), to_unit="nm")[:, -2:], expected[:, [1, 3]])


def test_batch_and_progressive_panel_paths_have_equivalent_science_and_regions(sources):
    batch, sent = _view()
    dispatch_panel_action(batch, _request(sources, multiple=True, labels=["A", "A", "C", "D"]))
    assert sent[-1] == {
        "op": "system_load_result",
        "request_id": "request-1",
        "ok": True,
        "n_atoms": 40,
        "n_structures": 1,
        "n_sources": 4,
    }
    progressive, _ = _view()
    for index, source in enumerate(sources):
        dispatch_panel_action(progressive, _request(source, label=["A", "A", "C", "D"][index]))
        assert len(progressive.regions) == (0 if index == 0 else index + 1)
    np.testing.assert_array_equal(
        puw.get_value(batch.get_coordinates(), to_unit="nm"), puw.get_value(progressive.get_coordinates(), to_unit="nm")
    )
    assert len(batch.load_blocks) == len(batch.regions) == 4
    assert [record["label"] for record in batch.load_blocks] == ["A", "A", "C", "D"]


def test_panel_frame_selectors_and_pairing_preserve_order(sources):
    view, _ = _view()
    dispatch_panel_action(
        view,
        _request(
            sources[:2],
            multiple=True,
            structure_pairing="by_index",
            selection=[[0, 2], [1, 3]],
            structure_indices=[[2, 0], [1, 2]],
        ),
    )
    assert view.molsys.get_n_atoms() == 4 and view.player.n_structures == 2
    assert view.load_blocks[0]["structure_map"]["runs"] == [[2, 0, 1], [0, 1, 1]]
    assert view.load_blocks[1]["structure_map"]["runs"] == [[1, 0, 2]]


def test_replace_and_append_are_explicit_scientific_operations(sources):
    view, sent = _view()
    dispatch_panel_action(view, _request(sources[:2], multiple=True))
    dispatch_panel_action(view, _request(sources[2], mode="replace"))
    assert view.molsys.get_n_atoms() == 10 and len(view.load_blocks) == 1 and len(view.regions) == 0
    dispatch_panel_action(view, _request(sources[2], mode="append_structures", structure_indices=[1, 2]))
    assert view.player.n_structures == 3
    assert sent[-1]["n_sources"] == 1


def test_complementary_amber_files_remain_one_system():
    files = [
        str(msm.systems["pentalanine"]["pentalanine.prmtop"]),
        str(msm.systems["pentalanine"]["pentalanine.inpcrd"]),
    ]
    view, sent = _view()
    dispatch_panel_action(view, _request(files, multiple=False, label="complementary", selection=list(range(10))))
    assert view.molsys.get_n_atoms() == 10 and len(view.load_blocks) == 1 and not view.regions
    assert sent[-1]["n_sources"] == 1


@pytest.mark.parametrize(
    "kwargs",
    [
        {"multiple": "true"},
        {"mode": "auto"},
        {"mode": "unknown"},
        {"molecular_system": []},
        {"molecular_system": [None]},
        {"molecular_system": 1},
        {"molecular_system": {"demo": "missing"}},
        {"molecular_system": {"demo": ["dialanine"]}},
        {"molecular_system": {"demo": "dialanine", "path": "other.pdb"}},
        {"molecular_system": [{"demo": "dialanine"}, "other.pdb"]},
        {"molecular_system": [{"demo": "dialanine"}, {"demo": "missing"}], "multiple": True},
        {"request_id": ""},
        {"structure_indices": [True]},
        {"structure_indices": [0.5]},
        {"multiple": True, "structure_indices": "all"},
        {"multiple": True, "mode": "append_structures"},
        {"multiple": True, "labels": ["too few"]},
    ],
)
def test_rejected_studio_intent_reports_failure_and_preserves_the_active_scene(sources, kwargs):
    view, sent = _view()
    dispatch_panel_action(view, _request(sources[0]))
    before, system = deepcopy(view.export_state()), view.molsys
    old_messages = list(view._test_message_log)
    with pytest.raises(Exception):
        dispatch_panel_action(view, _request(sources[1:3], **kwargs))
    assert view.molsys is system and view.export_state() == before
    # Runtime acknowledgments never enter the molecular/scene replay journal.
    assert view._test_message_log == old_messages
    assert sent[-1]["op"] == "system_load_result" and sent[-1]["ok"] is False


@pytest.mark.parametrize("selection", ["all", [0, 1]])
@pytest.mark.parametrize("structure_indices", ["all", [0], [2, 0]])
def test_partial_h5msm_domains_follow_provider_composition(sources, tmp_path, selection, structure_indices):
    """Compose only through the provider; unsupported versions preserve the view."""
    from molsysmt._private.smonitor.exceptions import MultipleMolecularSystemsError

    source = msm.convert(str(sources[0]), to_form="molsysmt.MolSys")
    topology = str(tmp_path / "topology.h5msm")
    structures = str(tmp_path / "structures.h5msm")
    msm.h5msm.write_layers(topology, topology=source.topology)
    msm.h5msm.write_layers(structures, structures=source.structures)
    view = msv.new_view(msv.demo["dialanine"].molsys, structure_indices=[0])
    original = view.molsys
    original_state = view.export_state()
    try:
        try:
            expected = msm.convert(
                [topology, structures],
                to_form="molsysmt.MolSys",
                selection=selection,
                structure_indices=structure_indices,
            )
        except MultipleMolecularSystemsError:
            with pytest.raises(MultipleMolecularSystemsError):
                view.load(
                    [topology, structures], selection=selection, structure_indices=structure_indices, mode="replace"
                )
            assert view.molsys is original
            assert view.export_state() == original_state
        else:
            view.load([topology, structures], selection=selection, structure_indices=structure_indices, mode="replace")
            np.testing.assert_array_equal(
                puw.get_value(view.get_coordinates(), to_unit="nm"),
                puw.get_value(expected.structures.coordinates, to_unit="nm"),
            )
            assert view.molsys.get_n_atoms() == expected.get_n_atoms()
            assert len(view.load_blocks) == 1 and len(view.regions) == 0
    finally:
        view.close()


def test_later_missing_file_cannot_partially_load_a_batch(sources):
    view, sent = _view()
    dispatch_panel_action(view, _request(sources[0]))
    before, system = deepcopy(view.export_state()), view.molsys
    with pytest.raises(Exception):
        dispatch_panel_action(view, _request([sources[1], sources[2] + ".missing"], multiple=True))
    assert view.molsys is system and view.export_state() == before
    assert sent[-1]["ok"] is False


def test_real_frontend_event_reports_failure_and_allows_a_later_retry(sources):
    view, sent = _view()
    bad = _request(sources[:2], multiple=True, labels=["bad"])
    view._handle_frontend_event({"event": "interaction_context_action", **bad})
    assert view.molsys is None
    assert any(message.get("op") == "system_load_result" and not message["ok"] for message in sent)
    assert sent[-1]["op"] == "backend_error_occurred"
    good = _request(sources[:2], multiple=True, labels=["A", "B"], request_id="retry")
    view._handle_frontend_event({"event": "interaction_context_action", **good})
    assert view.molsys.get_n_atoms() == 20 and sent[-1]["ok"] is True


def test_clear_view_requires_confirmation_for_current_system_and_clears_history(sources):
    view, sent = _view()
    with view:
        dispatch_panel_action(view, _request(sources[0]))
        old_revision = next(
            message["system_revision"] for message in reversed(sent) if message["op"] == "set_trajectory_summary"
        )
        dispatch_panel_action(view, _request(sources[1], mode="replace"))
        revision = next(
            message["system_revision"] for message in reversed(sent) if message["op"] == "set_trajectory_summary"
        )
        assert revision != old_revision and revision == view._molecular_projection_revision
        view.partial_coordinates_update(puw.quantity([[1.0, 2.0, 3.0]], "nm"), selection=[0])
        edited_revision = next(
            message["system_revision"] for message in reversed(sent) if message["op"] == "set_trajectory_summary"
        )
        assert edited_revision != revision and edited_revision == view._molecular_projection_revision
        view.annotations.add("before", atom_indices=[0], tag="note")
        view.annotations.set_text("note", "after")
        assert view.history.undo()
        assert view.history.can_undo() and view.history.can_redo()
        state = view.export_state()
        system = view.molsys
        intent = {"action": "clear_view", "request_id": "clear", "_studio_owner_endpoint_id": "popup"}
        for confirmed, stamp in [(False, edited_revision), (True, old_revision), (True, revision), (True, True)]:
            with pytest.raises(ValueError):
                dispatch_panel_action(view, {**intent, "confirmed": confirmed, "system_revision": stamp})
            assert sent[-1]["target_endpoint_id"] == "popup" and sent[-1]["ok"] is False
            assert view.molsys is system and view.export_state() == state
            assert view.history.can_undo() and view.history.can_redo()

        sent.clear()
        dispatch_panel_action(view, {**intent, "confirmed": True, "system_revision": edited_revision})
        assert sent[-1] == {
            "op": "studio_action_result",
            "action": "clear_view",
            "domain": "load",
            "request_id": "clear",
            "target_endpoint_id": "popup",
            "ok": True,
        }
        assert any(message["op"] == "clear_all" and not message["awaiting_structure"] for message in sent)
        assert view.molsys is None and not view.load_blocks and view.annotations.count() == 0
        assert not view.history.can_undo() and not view.history.can_redo()
        dispatch_panel_action(view, _request(sources[2]))
        assert view.molsys.get_n_atoms() == 10 and view.annotations.count() == 0
