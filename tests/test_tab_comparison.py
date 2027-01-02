"""Studio comparisons take snapshots from one mounted collection only."""

import json
import os
import runpy
from hashlib import sha256
from pathlib import Path

import molsysmt as msm
import numpy as np
import pytest
from molsysviewer._private.exceptions import ArgumentError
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
    if action in {"compare_tab", "update_structure_comparison"}:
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
        (maps,) = observation["source_maps"]
        assert maps["structure_map"]["runs"] == [[0, 0, 1], [8, 1, 1], [3, 2, 1]]
        assert maps["atom_map"]["runs"] == [[0, 0, 62]] and set(maps) == {"atom_map", "structure_map"}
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


def test_edit_reference_preserves_snapshot_camera_and_last_valid_map_on_failure():
    camera = {"position": [17.0, 30.0, 40.0], "target": [2.0, 3.0, 4.0], "up": [0.0, 1.0, 0.0]}
    with msv.demo["dialanine"] as view, msv.demo["pentalanine"] as source:
        with pytest.raises(ValueError, match="independent"):
            view.update_structure_comparison(representation="line")
        view.set_structure_comparison(source.molsys, reference_camera=camera, observation={"origin": "penta"})
        view.update_structure_comparison(reference_atom_pairs=np.array([[3, 10], [1, 5]]))
        view.update_structure_comparison(representation="spacefill")
        before = view.export_state()["view"]["trajectory_comparison"]
        assert before["reference_camera"] == camera
        assert before["reference"]["atom_pairs"] == [[3, 10], [1, 5]]
        assert before["reference"]["representation"] == "spacefill"
        assert before["reference"]["observation"] == {"origin": "penta"}
        revision = view._trajectory_comparison_revision
        for pairs, message in (
            ([[3, 10], [3, 12]], "both use left atom 3"),
            ([[3, 10], [1, 10]], "both use right atom 10"),
            ([[3, 10], [3, 10]], "both use left atom 3"),
            ([[-1, 10]], "left atom -1 outside"),
            ([[1, 62]], "right atom 62 outside"),
        ):
            with pytest.raises(ValueError, match=message):
                view.update_structure_comparison(reference_atom_pairs=pairs, representation="line")
        for pairs in ([[True, 3]], [(1.0, 3)], [{1, 3}], [{1: 2, 3: 4}], [b"12"], "12", [[1, 2, 3]]):
            with pytest.raises(ArgumentError):
                view.update_structure_comparison(reference_atom_pairs=pairs)
        with pytest.raises(ArgumentError):
            view.update_structure_comparison(sync_cameras=1)
        with pytest.raises(ValueError, match="Choose cartoon"):
            view.update_structure_comparison(representation="surface", reference_atom_pairs=[])
        assert view._trajectory_comparison_revision == revision
        assert view.export_state()["view"]["trajectory_comparison"] == before
        view.update_structure_comparison(reference_atom_pairs=[], sync_cameras=True)
        linked = view.export_state()["view"]["trajectory_comparison"]
        assert linked["sync_cameras"] and "reference_camera" not in linked
        assert linked["reference"] == {**before["reference"], "atom_pairs": []}


def test_181l_pairs_and_camera_link_do_not_imply_coordinate_alignment():
    with msv.demo["181L"] as view:
        original = msv.pyunitwizard.get_value(view.get_coordinates(), to_unit="angstroms")[0].copy()
        shifted = msm.structure.translate(view.molsys, translation=msv.pyunitwizard.quantity([1, -2, 0.5], "nm"))
        with msv.new_view(shifted) as source, msv.Viewer(view, source) as owner:
            tab = _mount(owner)
            (choice,) = _request(view, tab)
            copy = _request(view, tab, "compare_tab", token=choice["token"], structure_index=0)
            source.close()
            assert copy["reference"]["atom_pairs"] == []
            assert len(original) == 1441
            view.update_structure_comparison(
                reference_atom_pairs=[(i, i) for i in range(len(original))], sync_cameras=True
            )
            compared = view.export_state()["view"]["trajectory_comparison"]["reference"]
            assert len(compared["atom_pairs"]) == 1441
            assert compared["payload"] == copy["reference"]["payload"]
            np.testing.assert_allclose(compared["payload"]["structures"][0]["coordinates"], original + [10, -20, 5])
            fitted = msm.structure.least_rmsd_fit(shifted, reference_molecular_system=view.molsys, selection_fit="all")
            view.set_structure_comparison(fitted, observation={"method": "molsysmt.structure.least_rmsd_fit"})
            aligned = view.export_state()["view"]["trajectory_comparison"]["reference"]
            np.testing.assert_allclose(aligned["payload"]["structures"][0]["coordinates"], original, atol=1e-5)
            assert aligned["atom_pairs"] == []
            np.testing.assert_array_equal(
                msv.pyunitwizard.get_value(view.get_coordinates(), to_unit="angstroms")[0], original
            )


def test_tctim_chain_pairs_follow_the_declared_permutation_and_reject_stale_studio_edits():
    with msv.demo["1TCD"] as view:
        chain = sorted(int(i) for i in msm.select(view.molsys, selection="chain_index == 1"))
        subset = view.molsys.extract(atom_indices=chain)
        order = list(range(1, len(chain), 2)) + list(range(0, len(chain), 2))
        result = msm.permute_atoms(subset, order, return_report=True)
        assert result["report"]["output_to_source_atom_indices"].tolist() == order
        with msv.new_view(result["molecular_system"]) as source, msv.Viewer(view, source) as owner:
            tab = _mount(owner)
            (choice,) = _request(view, tab)
            copy = _request(view, tab, "compare_tab", token=choice["token"], structure_index=0)
            pairs = [[chain[old], new] for new, old in enumerate(order)]
            revision = view._trajectory_comparison_revision
            settings = dict(comparison_revision=revision, reference_atom_pairs=pairs, representation="line")
            for invalid in (None, True, revision - 1):
                with pytest.raises(ValueError, match="comparison changed"):
                    _request(view, tab, "update_structure_comparison", **{**settings, "comparison_revision": invalid})
            assert view.export_state()["view"]["trajectory_comparison"] == copy
            edited = _request(view, tab, "update_structure_comparison", **settings)
            assert edited["reference"] == {**copy["reference"], "representation": "line", "atom_pairs": pairs}
            primary = msv.pyunitwizard.get_value(view.get_coordinates(), to_unit="angstroms")[0]
            assert (len(primary), len(pairs)) == (3983, 1912)
            left, right = np.array(pairs).T
            coords = np.array(edited["reference"]["payload"]["structures"][0]["coordinates"])
            np.testing.assert_allclose(primary[left], coords[right])
            assert not np.array_equal(primary[chain], coords)
            # Even an identically named replacement at the same frame invalidates the edit.
            (choice,) = _request(view, tab)
            replacement = _request(view, tab, "compare_tab", token=choice["token"], structure_index=0)
            with pytest.raises(ValueError, match="comparison changed"):
                _request(view, tab, "update_structure_comparison", **settings)
            assert view.export_state()["view"]["trajectory_comparison"] == replacement == copy


@pytest.mark.jupyter_runtime
def test_compare_interfaces_in_jupyterlab(tmp_path):
    if os.environ.get("MOLSYSVIEWER_JUPYTER_TEST") != "1":
        pytest.skip("Select MOLSYSVIEWER_JUPYTER_TEST=1 for live interface receiving.")
    runner = runpy.run_path(str(Path(__file__).with_name("_jupyter_live_capture.py")))["run"]
    output = tmp_path / "collection-interfaces"
    assert runner(output, profile="collection-interfaces") == 0, f"Interface diagnostics in {output}"
    assert json.loads((output / "observations.json").read_text()) == {
        "outcome": "passed",
        "stale_rejected": True,
        "comparison_verified": True,
    }


@pytest.mark.jupyter_runtime
def test_compare_tabs_in_jupyterlab(tmp_path):
    if os.environ.get("MOLSYSVIEWER_JUPYTER_TEST") != "1":
        pytest.skip("Select MOLSYSVIEWER_JUPYTER_TEST=1 for live collection receiving.")
    runner = runpy.run_path(str(Path(__file__).with_name("_jupyter_live_capture.py")))["run"]
    output = tmp_path / "collection-comparison"
    assert runner(output, profile="collection-comparison") == 0, f"Collection diagnostics in {output}"
    report = json.loads((output / "observations.json").read_text())
    left, right = report.pop("picked_pair")
    assert 0 <= left < 1441 and left != right and left + right == 1440
    assert report == {
        "outcome": "passed",
        "stale_rejected": True,
        "source_closed": True,
        "reference_pick": True,
        "atoms": [22, 62],
        "frame": 8,
        "pairs": 1441,
        "ambiguous_rejected": True,
        "native_reused": True,
        "copied_pairs": 1441,
        "project_cameras": 2,
        "recovered_pick": True,
    }
