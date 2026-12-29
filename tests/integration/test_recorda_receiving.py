"""Check what an explicitly recorded provider query can establish about a saved view."""

from inspect import signature
from pathlib import Path
from tempfile import TemporaryDirectory

import molsysmt as msm
import pytest

import molsysviewer as msv
from molsysviewer import pyunitwizard as puw


@pytest.fixture
def provider(tmp_path, monkeypatch):
    recorda = pytest.importorskip("recorda")
    if not hasattr(recorda, "call") or "return_recorda" not in signature(msm.select).parameters:
        pytest.skip("This check needs Recorda call records and MolSysMT selection capture.")
    with TemporaryDirectory(dir=tmp_path) as directory:
        monkeypatch.setenv("RECORDA_JOURNAL_DIR", directory)
        yield recorda, Path(directory)


def test_selection_record_and_saved_distance_have_distinct_evidence(provider):
    recorda, folder = provider
    path = folder / "session.jsonl"
    saved = folder / "pair.msv"
    query = "atom_name=='CA'"
    with msv.demo["dialanine"] as view:
        mol = view.molsys
        ordinary = msm.select(mol, selection=query)
        assert list(ordinary) == [8]
        with pytest.raises(msm.ArgumentError):
            msm.select(mol, selection=query, return_recorda="yes")
        assert not list(folder.glob("*.jsonl"))
        with recorda.session("notebook", path=path) as session:
            msm.select(mol, selection=[0], return_recorda=True)
            assert list(msm.select(mol, selection=query)) == list(ordinary)
            with recorda.call("example.pair", return_recorda=True) as parent:
                indices, child = msm.select(mol, selection=query, return_recorda=True)
                assert type(indices) is type(ordinary) and list(indices) == list(ordinary)
                handle = view.selections.add("alpha", atom_indices=list(indices))
                assert handle.atom_indices == list(indices)
                region = view.regions.add(selection=[0, 1], tag="pair")
                endpoints = list(region.select(mask=[0, 1, 8]))
                assert endpoints == [0, 1]
                view.measurements.add_distance(endpoints[:1], endpoints[1:], tag="distance")
                before = view.export_state()
                view.save_session(saved)
            msm.select(mol, selection=[1], return_recorda=True)

    reopened = recorda.inspect_operation(path, parent.operation_id)
    assert reopened.session_id == child.session_id == session.id
    assert reopened == parent.record and reopened.status == "succeeded"
    assert recorda.inspect_operation(path, child.operation_id) == child
    (op,) = child.operations
    assert op["id"] == child.operation_id and op["parent_id"] == parent.operation_id
    assert op["status"] == "succeeded" and op["profile"] == "molecular_selection"
    assert [event["id"] for event in reopened.operations if event["name"] == "molsysmt.select"] == [op["id"]]
    assert len(session.record.operations) == len(reopened.operations) + 2
    assert op["implementation"]["package"] == "molsysmt"
    assert op["inputs"]["molecular_system"]["reason"] == "unsupported_type"
    assert op["outputs"]["selection_evaluation"] == {"input_syntax": "MolSysMT", "element": "atom"}
    assert op["outputs"]["selection_evaluation_axis"]["indices"] == [8]

    with msv.load_session(saved) as restored:
        assert restored.selections["alpha"].atom_indices == [8]
        assert list(restored.regions["pair"].select()) == [0, 1]
        after = restored.export_state()
        assert after["sources"] == before["sources"]
        (source,) = restored.load_blocks
        assert source["atom_map"]["runs"] == [[0, 0, 22]]
        assert source["structure_map"]["runs"] == [[0, 0, 1]]
        options = after["measurements"][0]["options"]
        for key in ("endpoint_identity", "endpoint_policy", "value_series"):
            assert options[key] == before["measurements"][0]["options"][key]
        value = restored.measurements.info("distance")["value"]
        assert puw.get_value(value, to_unit="nm") == pytest.approx(0.109)


def test_selection_capture_obeys_policy_and_bounds(provider):
    recorda, folder = provider
    with msv.demo["181L"] as view:
        mol = view.molsys
        indices, result = msm.select(mol, return_recorda=True)
        assert len(indices) == 1441
        reopened = recorda.inspect_operation(result.journal_path, result.operation_id)
        assert reopened.operations[0]["outputs"]["selection_evaluation_axis"]["indices"] == {
            "count": len(indices),
            "status": "omitted_by_size",
        }
        policy = recorda.CapturePolicy(inputs=False, outputs=False)
        with recorda.session("limited", path=folder / "limited.jsonl", capture_policy=policy):
            values, retained = msm.select(mol, selection=[0], return_recorda=True)
        assert list(values) == [0]
        (operation,) = recorda.inspect_operation(retained.journal_path, retained.operation_id).operations
        assert operation["inputs"] == operation["outputs"] == {}
        assert operation["capture"]["inputs"] == operation["capture"]["outputs"] == "omitted_by_policy"
        policy = recorda.CapturePolicy(profiles=["sequence_alignment"])
        with recorda.session("excluded", path=folder / "excluded.jsonl", capture_policy=policy):
            values, excluded = msm.select(mol, selection=[0], return_recorda=True)
        assert list(values) == [0]
        assert excluded.status == "excluded_by_policy"
        assert excluded.operation_id is None and excluded.operations == []


def test_empty_provider_result_is_not_a_saved_selection(provider):
    recorda, folder = provider
    path = folder / "rejected.jsonl"
    query = "atom_name=='NO_SUCH_ATOM'"
    with msv.demo["dialanine"] as view:
        with pytest.raises(ValueError, match="non-empty atom indices") as ordinary:
            view.selections.add("empty", atom_indices=[])
        with recorda.session("notebook", path=path):
            with pytest.raises(type(ordinary.value), match="non-empty atom indices"):
                with recorda.call("example.persist", return_recorda=True) as parent:
                    indices, child = msm.select(view.molsys, selection=query, return_recorda=True)
                    assert len(indices) == 0
                    view.selections.add("empty", atom_indices=list(indices))
        assert "empty" not in view.selections
    assert recorda.inspect_operation(path, parent.operation_id).status == "failed"
    assert recorda.inspect_operation(path, child.operation_id).status == "succeeded"
