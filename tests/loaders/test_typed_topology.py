"""Acceptance of the experimental static projection and its bounded fallback."""

import numpy as np
import pytest
from molsysviewer.loaders.array_native_molsys import serialize_array_native_molsys

from molsysviewer import demo


def _begin(view, versions, limit=2**20, *, popup=False):
    sent = []
    view.widget.send = lambda content, buffers=None: sent.append((content, buffers))
    capabilities = {"binary_structure_data": [1], "binary_topology": versions, "max_buffer_bytes": limit}
    view._handle_frontend_event({"event": "ready", "capabilities": capabilities})
    if popup:
        view._endpoint_transfers.register("popup", "canvas")
        view._try_send_array_native_molsys(view._current_molecular_projection, target_endpoint_id="popup")
    return next(
        (m, b) for m, b in sent if m["op"] == "structure_data_begin" and bool(m.get("target_endpoint_id")) == popup
    )


@pytest.mark.parametrize("versions", [None, "2", [1], [True, 2.0, "2"], [3]])
def test_missing_or_malformed_capability_keeps_v1(monkeypatch, versions):
    monkeypatch.setenv("MOLSYSVIEWER_EXPERIMENTAL_TYPED_TOPOLOGY", "1")
    with demo["dialanine"] as view:
        begin, buffers = _begin(view, versions)
        assert not buffers
        assert begin["metadata"] == serialize_array_native_molsys(view.molsys).metadata


def test_experiment_needs_both_peers_and_a_fresh_decision_per_endpoint(monkeypatch):
    monkeypatch.delenv("MOLSYSVIEWER_EXPERIMENTAL_TYPED_TOPOLOGY", raising=False)
    with demo["dialanine"] as view:
        assert not _begin(view, [2])[1]
        monkeypatch.setenv("MOLSYSVIEWER_EXPERIMENTAL_TYPED_TOPOLOGY", "1")
        message, buffers = _begin(view, [2])
        assert buffers and all(b.format == "B" and b.contiguous for b in buffers)
        metadata = message["metadata"]
        assert "atoms" not in metadata and "bonds" not in metadata
        header = metadata["topology"]
        assert header["version"] == 2
        assert header["rows"]["group"] < header["rows"]["atom"] == metadata["n_atoms"]
        assert header["rows"]["bond"] == len(view.molsys.chemical_states.get_bonds())
        assert not view._current_molecular_projection.is_materialized
        assert not _begin(view, [2], popup=True)[1]
        assert not _begin(view, [1])[1]


def test_rejected_begin_releases_typed_data_and_recovers_same_system(monkeypatch):
    from molsysviewer._private.smonitor.warnings import StructureStreamFallbackWarning

    monkeypatch.setenv("MOLSYSVIEWER_EXPERIMENTAL_TYPED_TOPOLOGY", "1")
    with demo["dialanine"] as view:
        begin, buffers = _begin(view, [2])
        assert buffers
        sent = []
        view.widget.send = lambda content, buffers=None: sent.append(content)
        identity = {key: begin[key] for key in ("viewer_id", "session_id", "stream_id", "generation")}
        with pytest.warns(StructureStreamFallbackWarning):
            view._handle_frontend_event(
                {"event": "structure_data_error", "error": "Invalid typed topology", **identity}
            )
        assert not view._structure_transfer_manager(None).has_active
        [fallback] = [message for message in sent if message["op"] == "load_molsys_payload"]
        reference = serialize_array_native_molsys(view.molsys)
        assert fallback["payload"]["atoms"] == reference.metadata["atoms"]
        assert fallback["payload"]["bonds"] == reference.metadata["bonds"]


def test_unsupported_topology_keeps_typed_structures_without_narrowing():
    with demo["dialanine"] as view:
        molsys = view.molsys
        bounded = serialize_array_native_molsys(molsys, topology_buffer_limit=1)
        assert "atoms" in bounded.metadata and not bounded.topology_buffers
        molsys.topology.atoms.loc[1, "atom_id"] = str(2**40)
        result = serialize_array_native_molsys(molsys, topology_buffer_limit=2**20)
        assert not result.topology_buffers
        assert result.metadata["atoms"]["atom_id"][1] == 2**40
        np.testing.assert_array_equal(result.arrays[0], bounded.arrays[0])


def test_typed_topology_does_not_guess_an_ambiguous_state():
    import molsysmt as msm

    with demo["dialanine"] as view:
        states = view.molsys.chemical_states
        second = states.append_state()
        states._set_reference_index(None)
        with pytest.raises(msm.StructuralInconsistencyError, match="no reference state"):
            serialize_array_native_molsys(view.molsys, topology_buffer_limit=2**20)
        result = serialize_array_native_molsys(view.molsys, chemical_state=second, topology_buffer_limit=2**20)
        assert result.metadata["topology"]["rows"]["bond"] == 0
        assert states.reference_chemical_state_index is None
