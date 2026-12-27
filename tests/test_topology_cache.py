"""Cold and warm deliveries of real molecular systems through the collection owner."""

from copy import deepcopy
from hashlib import sha256

import molsysmt as msm
import pytest
from molsysviewer.loaders import array_native_molsys as wire
from molsysviewer.transport._topology_cache import _TopologyCache

import molsysviewer as msv


@pytest.fixture
def enabled(monkeypatch):
    monkeypatch.setenv("MOLSYSVIEWER_EXPERIMENTAL_TOPOLOGY_CACHE", "1")
    monkeypatch.setenv("MOLSYSVIEWER_EXPERIMENTAL_TYPED_TOPOLOGY", "1")


def _deliver(view, *, typed=False, limit=2**20, endpoint=None):
    sent = []
    view.widget.send = lambda message, buffers=None: sent.append((dict(message), buffers))
    view._frontend_capabilities = {
        "binary_structure_data": [1],
        "binary_topology": [2] if typed else [],
        "max_buffer_bytes": limit,
    }
    if endpoint is not None:
        view._endpoint_transfers.register(endpoint, "canvas")
    assert view._try_send_array_native_molsys(view._current_molecular_projection, target_endpoint_id=endpoint)
    [(begin, buffers)] = [(m, b) for m, b in sent if m["op"] == "structure_data_begin"]
    identity = {k: begin[k] for k in ("viewer_id", "session_id", "stream_id", "generation")}
    if endpoint is not None:
        identity["target_endpoint_id"] = endpoint
    view._handle_frontend_event({"event": "structure_data_begin_ack", **identity})
    for chunk in range(begin["chunk_count"]):
        view._handle_frontend_event({"event": "structure_data_chunk_ack", "chunk_id": chunk, **identity})
    view._handle_frontend_event({"event": "structure_data_complete", **identity})
    assert not view._structure_transfer_manager(endpoint).has_active
    chunks = [tuple(map(bytes, b)) for m, b in sent if m["op"] == "structure_data_chunk"]
    assert len(chunks) == begin["chunk_count"]
    return begin, buffers or [], chunks


def test_collection_reuse_is_opt_in(monkeypatch):
    monkeypatch.delenv("MOLSYSVIEWER_EXPERIMENTAL_TOPOLOGY_CACHE", raising=False)
    with msv.demo["dialanine"] as view, msv.Viewer(view) as owner:
        assert owner._topology_cache is None
        assert _deliver(view)[0]["metadata"] == wire.serialize_array_native_molsys(view.molsys).metadata


@pytest.mark.parametrize("typed", [False, True])
def test_a_b_a_prepares_each_source_once_and_reuses_only_detached_topology(enabled, typed):
    from tests._jupyter_collection_budget import _watch_preparation

    with msv.demo["dialanine"] as a, msv.demo["dialanine"] as b, msv.Viewer(a, b) as owner:
        assert a.molsys is not b.molsys and a.title == b.title
        observer, samples = _watch_preparation(a, b)
        try:
            first, buffers, chunks = _deliver(a, typed=typed)
            expected = deepcopy(first["metadata"])
            binary = tuple(map(bytes, buffers))
            if typed:
                first["metadata"]["topology"]["rows"]["atom"] = -1
                buffers[0].release()
            else:
                first["metadata"]["atoms"]["atom_name"][0] = "corrupt"
            owner.activate_view(b)
            _deliver(b, typed=typed)
            owner.activate_view(a)
            a.title = "Renamed"
            a.annotations.add("site", atom_indices=[1])
            warm, fresh, repeated = _deliver(a, typed=typed)
        finally:
            observer.stop()
        assert warm["metadata"] == expected and tuple(map(bytes, fresh)) == binary
        assert all(buffer.readonly for buffer in fresh)
        assert repeated == chunks and warm["generation"] > first["generation"]
        calls = ["project_topology", "encode_topology"] if typed else ["serialize_static_molsys_payload"]
        assert [sample["calls"] for sample in samples] == [calls, calls, []]
        assert len({sample["sha256"] for sample in samples}) == 1
        cache = owner._topology_cache
        assert cache.info()["entries"] == 2 and cache.info()["bytes"] > 0
        assert not a._current_molecular_projection.is_materialized
        a.close()
        assert cache.info()["entries"] == 1
    assert cache.info()["entries"] == cache.info()["bytes"] == 0


def test_frame_and_new_endpoint_reuse_topology_without_renegotiating_v2(enabled):
    with msv.demo["pentalanine"] as view, msv.Viewer(view) as owner:
        first, _, _ = _deliver(view)
        view.player.go_to_structure(8)
        popup, buffers, _ = _deliver(view, typed=True, endpoint="popup")
        assert not buffers and popup["metadata"] == first["metadata"]
        assert view.player.index == 8
        assert _deliver(view, typed=True)[1]
        assert _deliver(view, typed=True, limit=2**19)[1]
        assert _deliver(view, typed=True)[1]
        info = owner._topology_cache.info()
        assert (info["hits"], info["misses"]) == (2, 3)


def test_coordinate_edit_replacement_and_reset_release_old_bytes(enabled):
    with msv.demo["dialanine"] as view, msv.Viewer(view) as owner:
        cache = owner._topology_cache
        old = view._current_molecular_projection
        begin, _, before = _deliver(view)
        view.set_coordinates(view.get_coordinates() + msm.pyunitwizard.quantity(0.1, "nm"))
        assert cache.info()["bytes"] == 0
        assert view._try_send_array_native_molsys(old)
        assert not view._structure_transfer_manager(None).has_active
        assert cache.info()["bytes"] == 0
        updated, _, after = _deliver(view)
        assert updated["metadata"] == begin["metadata"] and after != before
        previous = view.molsys
        view.load(msv.demo._source("dialanine"), mode="replace")
        assert view.molsys is not previous and cache.info()["bytes"] == 0
        assert _deliver(view)[2] == before
        assert cache.info()["misses"] == 3 and cache.info()["hits"] == 0
        view.reset_viewer()
        assert cache.info()["bytes"] == 0


def test_replaced_provider_domains_cannot_reuse_old_labels_or_bonds(enabled):
    with msv.demo["dialanine"] as view, msv.Viewer(view) as owner:
        first, _, _ = _deliver(view)
        previous = view.molsys.topology
        replacement = previous.copy()
        replacement.atoms.loc[0, "atom_name"] = "ZZ"
        view.molsys.topology = replacement
        assert _deliver(view)[0]["metadata"]["atoms"]["atom_name"][0] == "ZZ"
        assert first["metadata"]["atoms"]["atom_name"][0] != "ZZ"
        states = view.molsys.chemical_states.copy()
        alternate = states.append_state()
        states._set_reference_index(alternate)
        view.molsys.chemical_states = states
        assert "bonds" not in _deliver(view)[0]["metadata"]
        assert "bonds" in first["metadata"]
        states._set_reference_index(0)
        assert _deliver(view)[0]["metadata"]["bonds"] == first["metadata"]["bonds"]
        assert owner._topology_cache.info()["misses"] == 4


def test_managed_provider_edit_quarantines_cache_before_synchronization(enabled):
    with msv.demo["dialanine"] as view, msv.Viewer(view) as owner:
        _deliver(view)
        manager = view.addons.manager.system_edits

        def prepare(target):
            xyz = target.structures.coordinates + msm.pyunitwizard.quantity(0.2, "nm")
            return {"run": lambda: msm.set(target, coordinates=xyz), "changed": True}

        manager.execute(prepare, name="receiving.translation", update_view=False)
        assert owner._topology_cache.info()["bytes"] == 0 and view._current_molecular_projection is None
        manager.synchronize()
        _deliver(view)
        assert owner._topology_cache.info()["misses"] == 2


@pytest.mark.parametrize("by_bytes", [True, False])
def test_lru_bounds_and_move_between_owners(enabled, by_bytes):
    with msv.demo["dialanine"] as a, msv.demo["dialanine"] as b, msv.demo["dialanine"] as c:
        with msv.Viewer(a, b, c) as owner, msv.View() as empty, msv.Viewer(empty) as destination:
            _deliver(a)
            size = owner._topology_cache.info()["bytes"]
            cache = owner._topology_cache = (
                _TopologyCache(max_bytes=2 * size) if by_bytes else _TopologyCache(max_entries=2)
            )
            for view in (a, b, a, c, a):
                _deliver(view)
            assert cache.info() == dict(bytes=2 * size, entries=2, evictions=1, hits=2, misses=3, oversized=0)
            _deliver(b)
            assert cache.info()["evictions"] == 2
            owner.move_view(a, destination)
            assert cache.info()["entries"] == 1
            _deliver(a)
            assert destination._topology_cache.info()["misses"] == 1
            destination.remove_view(a)
            assert destination._topology_cache.info()["bytes"] == 0


@pytest.mark.parametrize("interrupt", ["encode", "hit", "error"])
def test_superseded_delivery_neither_populates_nor_starts_an_obsolete_stream(enabled, monkeypatch, interrupt):
    with msv.demo["dialanine"] as view, msv.Viewer(view) as owner:
        cache = owner._topology_cache
        _deliver(view)
        old = view._current_molecular_projection
        sent = []
        view.widget.send = lambda message, buffers=None: sent.append(message["op"])
        if interrupt != "hit":
            cache.clear()
        target, name = (cache, "_lookup") if interrupt == "hit" else (wire, "serialize_static_molsys_payload")
        original = getattr(target, name)

        def supersede(*args, **kwargs):
            result = original(*args, **kwargs)
            assert result is not None
            view.load(msv.demo._source("pentalanine"), mode="replace")
            if interrupt == "error":
                raise ValueError("obsolete projection")
            return result

        with monkeypatch.context() as patch:
            patch.setattr(target, name, supersede)
            assert view._try_send_array_native_molsys(old)
        assert view._current_molecular_projection is not old
        assert cache.info()["bytes"] == 0 and cache.info()["hits"] == int(interrupt == "hit")
        assert "structure_data_begin" not in sent
        assert not view._structure_transfer_manager(None).has_active
        begin, _, _ = _deliver(view)
        assert begin["metadata"]["n_atoms"] == view.molsys.get_n_atoms()
        assert cache.info()["entries"] == 1


def test_unsupported_typed_projection_does_not_poison_either_variant(enabled):
    with msv.demo["dialanine"] as view, msv.Viewer(view) as owner:
        view.molsys.topology.atoms.loc[1, "atom_id"] = str(2**40)
        for typed in (True, False, True, False):
            begin, binary, chunks = _deliver(view, typed=typed)
            assert begin["metadata"]["atoms"]["atom_id"][1] == 2**40
            assert not binary and chunks
        info = owner._topology_cache.info()
        assert (info["entries"], info["hits"], info["misses"]) == (1, 1, 3)


@pytest.mark.parametrize("typed", [False, True])
def test_oversized_static_data_is_delivered_uncached(enabled, typed):
    with msv.demo["dialanine"] as view, msv.Viewer(view) as owner:
        cache = owner._topology_cache = _TopologyCache(max_bytes=1)
        first, binary, xyz = _deliver(view, typed=typed)
        again, repeated, after = _deliver(view, typed=typed)
        assert first["metadata"] == again["metadata"] and xyz == after
        assert tuple(map(bytes, binary)) == tuple(map(bytes, repeated))
        assert cache.info()["oversized"] == 2 and cache.info()["bytes"] == 0


def test_preparation_receipt_rejects_changed_packets_duplicate_work_and_retention(enabled):
    from devtools.benchmarks.opening_baseline import _preparation

    from tests._jupyter_collection_budget import _watch_preparation

    with msv.demo["dialanine"] as a, msv.demo["dialanine"] as b, msv.Viewer(a, b) as owner:
        cache = owner._topology_cache
        observer, samples = _watch_preparation(a, b)
        try:
            for view in (a, b) * 15 + (a,):
                owner.activate_view(view)
                _deliver(view, typed=True)
        finally:
            observer.stop()
        before = cache.info()
    receipt = dict(preparation=samples, before_close=before, after_close=cache.info())
    assert _preparation(receipt, 2, True)["sha256"] == samples[0]["sha256"]
    for change in ({"sha256": "0" * 64}, {"calls": samples[0]["calls"]}, {"view": "B"}, {"version": 1}):
        altered = samples[:-1] + [dict(samples[-1], **change)]
        with pytest.raises(ValueError, match="preparation 30"):
            _preparation(dict(receipt, preparation=altered), 2, True)
    with pytest.raises(ValueError, match="retention"):
        _preparation(dict(receipt, after_close=before), 2, True)


def test_checked_session_benchmark_compares_both_variants(enabled, tmp_path):
    from devtools.benchmarks.topology_transfer import measure

    session = tmp_path / "sample.msv"
    with msv.demo["dialanine"] as view:
        atoms = view.molsys.get_n_atoms()
        view.save_session(session)
    result = measure(session, sha256(session.read_bytes()).hexdigest(), reuse=True, typed_first=True)
    assert result["n_atoms"] == atoms and result["n_structures"] == 1
    assert list(result["samples"]) == [2, 1]
    assert all(row["bytes"] > 0 for row in result["samples"].values())
