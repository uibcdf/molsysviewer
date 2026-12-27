"""Studio comparisons take snapshots from one mounted collection only."""

import json
import os
import runpy
from hashlib import sha256
from pathlib import Path

import numpy as np
import pytest
from molsysviewer.viewer.panel_actions import dispatch_panel_action

import molsysviewer as msv


def _mount(owner):
    output = owner.show()
    tab = {
        "collection_id": output.collection_id,
        "client_id": "reading",
        "mount_id": "active",
        "generation": output.state["generation"],
    }
    for kind in ("mounting", "bind", "mounted"):
        output._route(output, {**tab, "type": kind, "ticket": "initial", "view_id": owner.active_view.id}, [])
    return tab


def _request(view, tab, action="list_comparison_tabs", **details):
    messages = []
    view.widget.send = lambda message, buffers=None: messages.append(message)
    view._ready = True
    dispatch_panel_action(view, {"action": action, "tab": tab, "request_id": "review", **details})
    result = messages[-1]
    assert result["op"] == "studio_action_result" and result["domain"] == "viewport"
    assert result["ok"] and result["action"] == action and result["request_id"] == "review"
    if action == "compare_tab":
        assert [msg["op"] for msg in messages[:-1]] == ["set_trajectory_comparison"]
        return messages[0]["comparison"]
    return result["comparison_tabs"]


def test_compare_by_tab_and_local_structure_keeps_a_detached_reference(tmp_path):
    with (
        msv.demo["dialanine"] as view,
        msv.View() as empty,
        msv.demo["dialanine"] as peer,
        msv.demo["pentalanine"] as seed,
        seed.extract(structure_indices=[0, 8, 3]) as source,
        msv.Viewer(view, empty, peer, source) as owner,
    ):
        peer.title = source.title = "Study"
        source.player.go_to_structure(2)
        tab = _mount(owner)
        rows = _request(view, tab)
        assert [row["label"] for row in rows] == ["Tab 3 · Study", "Tab 4 · Study"]
        assert [row["n_atoms"] for row in rows] == [22, 62]
        assert rows[0]["token"] != rows[1]["token"]
        assert rows[1]["structure_index"] == 2 and rows[1]["n_structures"] == 3
        assert "payload" not in rows[1] and source._widget is None and empty._widget is None
        comparison = _request(view, tab, "compare_tab", token=rows[1]["token"], structure_index=1)
        assert owner.active_view is view and source.player.index == 2 and view.player.index == 0
        assert comparison["structure_index"] == 1 and comparison["sync_cameras"] is False
        ref = comparison["reference"]
        assert ref["atom_pairs"] == [] and ref["label"] == "Tab 4 · Study"
        (structure,) = ref["payload"]["structures"]
        np.testing.assert_allclose(
            structure["coordinates"], msv.pyunitwizard.get_value(seed.get_coordinates(), to_unit="angstroms")[8]
        )
        observation = ref["observation"]
        assert observation["copy_policy"] == "single_structure" and observation["structure_index"] == 1
        assert observation["source_title"] == "Study" and observation["source_tab"] == 4
        assert observation["source_identity"] == source._structure_identity()
        encoded = json.dumps(ref["payload"], separators=(",", ":"), sort_keys=True).encode()
        assert observation["payload_sha256"] == sha256(encoded).hexdigest()
        source.title = "New title"
        source.set_coordinates(msv.pyunitwizard.quantity([1, 2, 3], "nm"), selection=[0], structure_indices=[1])
        source.close()
        assert view.export_state()["view"]["trajectory_comparison"] == comparison
        view.save_session(tmp_path / "frozen.msv")
    with msv.load_session(tmp_path / "frozen.msv") as restored:
        assert restored.export_state()["view"]["trajectory_comparison"] == comparison


def test_comparison_rejects_stale_choices_and_wrong_mounts_without_changing_the_scene():
    with (
        msv.demo["pentalanine"] as seed,
        seed.extract(structure_indices=[0, 8, 3]) as view,
        seed.extract(structure_indices=[8, 3]) as source,
        msv.Viewer(view, source) as owner,
    ):
        view.set_trajectory_comparison(2)
        original = view.export_state()["view"]["trajectory_comparison"]
        tab = _mount(owner)
        for wrong in ({"mount_id": "gone"}, {"client_id": "other"}, {"generation": True}, {"collection_id": "other"}):
            with pytest.raises(ValueError, match="changed"):
                _request(view, {**tab, **wrong})

        def token():
            return _request(view, tab)[0]["token"]

        def rejected(choice, index=0):
            with pytest.raises(ValueError, match="changed|listed range"):
                _request(view, tab, "compare_tab", token=choice, structure_index=index)
            assert view.export_state()["view"]["trajectory_comparison"] == original

        for index in (True, -1, 2, 0.5, "0"):
            rejected(token(), index)
        rejected("foreign")
        stale = token()
        source.player.go_to_structure(1)
        rejected(stale)
        stale = token()
        source.partial_coordinates_update(
            msv.pyunitwizard.quantity([3, 2, 1], "nm"), selection=[0], structure_indices=[0]
        )
        rejected(stale)
        stale = token()
        source.title = "Renamed"
        rejected(stale)
        stale = token()
        owner.remove_view(source)
        assert not _request(view, tab)
        rejected(stale)
        owner.add_view(source)
        rejected(stale)
        stale = token()
        source.close()
        rejected(stale)


@pytest.mark.jupyter_runtime
def test_compare_tabs_in_jupyterlab(tmp_path):
    if os.environ.get("MOLSYSVIEWER_JUPYTER_TEST") != "1":
        pytest.skip("Select MOLSYSVIEWER_JUPYTER_TEST=1 for live collection receiving.")
    runner = runpy.run_path(str(Path(__file__).with_name("_jupyter_live_capture.py")))["run"]
    output = tmp_path / "collection-comparison"
    assert runner(output, profile="collection-comparison") == 0, f"Collection diagnostics in {output}"
    assert json.loads((output / "observations.json").read_text()) == {
        "outcome": "passed",
        "stale_rejected": True,
        "source_closed": True,
        "reference_pick": True,
        "atoms": [22, 62],
        "frame": 8,
    }
