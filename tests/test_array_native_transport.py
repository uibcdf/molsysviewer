from __future__ import annotations

import molsysviewer.viewer.core as viewer_core
import numpy as np
import pytest
from molsysviewer.demo import demo
from molsysviewer.loaders.array_native_molsys import serialize_array_native_molsys
from molsysviewer.transport.transfer import structure_chunks


def _capture_widget_send(view):
    sent: list[tuple[dict, list[memoryview]]] = []

    def send(message, buffers=None):
        sent.append((dict(message), list(buffers or [])))

    view.widget.send = send  # type: ignore[method-assign]
    return sent


@pytest.mark.parametrize("endpoint", [None, "popup-review"])
@pytest.mark.parametrize("boundary", ["begin", "chunk", "cancel", "fallback", "rejected_begin"])
def test_reentrant_replacement_keeps_the_new_transfer_and_never_queues_old_json(endpoint, boundary):
    with demo["dialanine"] as view:
        view._frontend_capabilities = {"binary_structure_data": [1], "max_buffer_bytes": 16 * 1024 * 1024}
        if endpoint:
            view._endpoint_transfers.register(endpoint, "canvas")
        projection = view._current_molecular_projection
        sent = []
        replaced = []

        def start():
            return view._try_send_array_native_molsys(projection, target_endpoint_id=endpoint)

        def send(message, buffers=None):
            op = message["op"]
            sent.append(op)
            if boundary == "rejected_begin" and message.get("generation") == 1 and op == "structure_data_begin":
                raise RuntimeError("begin forwarded before rejection")
            if message.get("generation") == 1 and op == "structure_data_" + (
                "cancel" if boundary in {"fallback", "rejected_begin"} else boundary
            ):
                replaced.append(start())
                if boundary in {"begin", "chunk"}:
                    raise RuntimeError("retired connector failed after handing off")

        view.widget.send = send
        assert start()
        manager = view._structure_transfer_manager(endpoint)
        if boundary == "chunk":
            view._handle_binary_structure_event({**manager.active.begin_message, "event": "structure_data_begin_ack"})
        elif boundary == "fallback":
            view._fallback_binary_structure_stream("connector rejected", target_endpoint_id=endpoint)
        elif boundary == "cancel":
            assert start()
        assert replaced == [True]
        assert manager.active is not None and manager.active.generation == 2
        assert not view._endpoint_transfers.state(endpoint).deferred
        assert "load_molsys_payload" not in sent and not projection.is_materialized
        second = manager.active
        for event in ("structure_data_begin_ack", "structure_data_chunk_ack", "structure_data_complete"):
            view._handle_binary_structure_event({**second.begin_message, "event": event, "chunk_id": 0})
        assert second.release_count == 1 and not manager.has_active


@pytest.mark.parametrize("abandon", ["replacement", "fallback"])
def test_completed_nested_load_does_not_restore_the_superseded_sender(abandon):
    with demo["dialanine"] as view:
        view._frontend_capabilities = {"binary_structure_data": [1], "max_buffer_bytes": 16 * 1024 * 1024}
        projection = view._current_molecular_projection
        manager = view._structure_transfer_manager(None)
        sent = []

        def send(message, buffers=None):
            sent.append((message["op"], message.get("generation")))
            if sent[-1] == ("structure_data_cancel", 1):
                assert view._try_send_array_native_molsys(projection)
                second = manager.active
                for event in ("structure_data_begin_ack", "structure_data_chunk_ack", "structure_data_complete"):
                    view._handle_binary_structure_event({**second.begin_message, "event": event, "chunk_id": 0})

        view.widget.send = send
        assert view._try_send_array_native_molsys(projection)
        if abandon == "replacement":
            assert view._try_send_array_native_molsys(projection)
        else:
            view._fallback_binary_structure_stream("rejected by connector")
        assert sent == [
            ("structure_data_begin", 1),
            ("structure_data_cancel", 1),
            ("structure_data_begin", 2),
            ("structure_data_chunk", 2),
        ]
        assert not manager.blocks_scene and not projection.is_materialized


@pytest.mark.parametrize("endpoint", [None, "popup-review"])
def test_forwarded_begin_failure_cancels_before_json_and_releases_scene(endpoint):
    with demo["dialanine"] as view:
        view._frontend_capabilities = {"binary_structure_data": [1], "max_buffer_bytes": 16 * 1024 * 1024}
        if endpoint:
            view._endpoint_transfers.register(endpoint, "canvas")
        sent = []

        def send(message, buffers=None):
            sent.append(message)
            if message["op"] == "structure_data_begin":
                view._send_widget_message({"op": "set_trajectory_frame", "index": 0}, defer_for_endpoint=endpoint)
                raise RuntimeError("begin forwarded before rejection")

        view.widget.send = send
        with pytest.warns(RuntimeWarning, match="connector failed while starting"):
            assert view._try_send_array_native_molsys(view._current_molecular_projection, target_endpoint_id=endpoint)
        assert [m["op"] for m in sent] == [
            "structure_data_begin",
            "structure_data_cancel",
            "load_molsys_payload",
            "set_trajectory_frame",
        ]
        assert all(m.get("target_endpoint_id") == endpoint for m in sent[:3])
        assert not view._structure_transfer_manager(endpoint).blocks_scene


@pytest.mark.parametrize("interrupt", ["return", "raise"])
def test_default_sender_discards_a_superseded_projection_during_serialization(monkeypatch, interrupt):
    with demo["dialanine"] as view:
        view._frontend_capabilities = {"binary_structure_data": [1], "max_buffer_bytes": 16 * 1024 * 1024}
        sent = _capture_widget_send(view)
        original = viewer_core.serialize_array_native_molsys
        old = view._current_molecular_projection

        def replace(*args, **kwargs):
            payload = original(*args, **kwargs)
            view.load(demo._source("pentalanine"), mode="replace")
            if interrupt == "raise":
                raise ValueError("retired serializer")
            return payload

        with monkeypatch.context() as patch:
            patch.setattr(viewer_core, "serialize_array_native_molsys", replace)
            assert view._try_send_array_native_molsys(old)
        assert view._try_send_array_native_molsys(old)
        assert not sent and not view._structure_transfer_manager(None).has_active
        assert view._try_send_array_native_molsys(view._current_molecular_projection)
        assert sent[-1][0]["metadata"]["n_atoms"] == view.molsys.get_n_atoms()


def test_replacement_releases_old_buffers_before_serialization_and_preserves_scene_order(monkeypatch):
    with demo["dialanine"] as view:
        view._frontend_capabilities = {"binary_structure_data": [1], "max_buffer_bytes": 16 * 1024 * 1024}
        sent = _capture_widget_send(view)
        projection = view._current_molecular_projection
        assert view._try_send_array_native_molsys(projection)
        first = view._structure_transfer_manager(None).active
        view._send_widget_message({"op": "set_trajectory_frame", "index": 0})
        send = view.widget.send

        def on_cancel(message, buffers=None):
            send(message, buffers)
            if message["op"] == "structure_data_cancel":
                view._send_widget_message({"op": "set_trajectory_frame", "index": 1})

        view.widget.send = on_cancel
        original = viewer_core.serialize_array_native_molsys
        observed = []

        def prepare(*args, **kwargs):
            observed.append((first.release_count, first.payload is None, sent[-1][0]["op"]))
            return original(*args, **kwargs)

        monkeypatch.setattr(viewer_core, "serialize_array_native_molsys", prepare)
        assert view._try_send_array_native_molsys(projection)
        assert observed == [(1, True, "structure_data_cancel")]
        assert [msg["op"] for msg, _ in sent] == [
            "structure_data_begin",
            "structure_data_cancel",
            "structure_data_begin",
        ]
        for event in ("structure_data_begin_ack", "structure_data_chunk_ack", "structure_data_complete"):
            view._handle_binary_structure_event({**sent[2][0], "event": event, "chunk_id": 0})
        assert [msg["index"] for msg, _ in sent if msg["op"] == "set_trajectory_frame"] == [0, 1]


def test_chunk_boundaries_preserve_array_metadata_and_zero_copy_bytes():
    with demo["dialanine"] as view:
        single = view.molsys.structures.copy()
        for _ in range(4):
            view.molsys.structures.append_structures(single, skip_digestion=True)
        payload = serialize_array_native_molsys(view.molsys)
        frame = max(a.nbytes // 5 for a in payload.arrays)
        assert not structure_chunks(payload, frame - 1)
        chunks = structure_chunks(payload, 2 * frame)
        assert [(msg["structure_start"], msg["structure_count"]) for msg, _ in chunks] == [(0, 2), (2, 2), (4, 1)]
        for i, (array, full) in enumerate(zip(payload.arrays, payload.metadata["structural_arrays"], strict=True)):
            assert b"".join(buffers[i] for _, buffers in chunks) == array.tobytes()
            assert full["shape"] == list(array.shape)
            for msg, buffers in chunks:
                assert np.shares_memory(buffers[i].obj, array)
                assert msg["structural_arrays"][i] == {
                    **full,
                    "shape": [msg["structure_count"], *array.shape[1:]],
                    "byte_length": buffers[i].nbytes,
                }


def test_popup_json_fallback_precedes_its_scene_even_while_primary_stream_is_active():
    from molsysviewer._private.smonitor.warnings import StructureStreamFallbackWarning

    with demo["dialanine"] as view:
        view._ready = True
        view._frontend_capabilities = {"binary_structure_data": [1], "max_buffer_bytes": 16 * 1024 * 1024}
        view._endpoint_transfers.register("popup-review", "canvas")
        sent = []

        def send(message, buffers=None):
            if message.get("op") == "structure_data_begin" and message.get("target_endpoint_id") == "popup-review":
                raise RuntimeError("The popup connector rejected its begin packet.")
            sent.append(dict(message))

        view.widget.send = send
        with pytest.warns(StructureStreamFallbackWarning):
            view._deliver_transport_message(view._current_molecular_projection)
        assert view._structure_transfer_manager(None).has_active
        assert not view._structure_transfer_manager("popup-review").has_active
        assert any(
            message["op"] == "load_molsys_payload" and message.get("target_endpoint_id") == "popup-review"
            for message in sent
        )
        view._send_runtime_only({"op": "set_trajectory_frame", "index": 0})
        assert [message["op"] for message in sent if message.get("target_endpoint_id") == "popup-review"] == [
            # The connector can reject after forwarding the begin packet.
            "structure_data_cancel",
            "load_molsys_payload",
            "set_trajectory_frame",
        ]


def test_anywidget_binary_capability_never_builds_the_json_fallback(monkeypatch):
    view = demo["dialanine"]
    json_builds: list[int] = []
    original_build = viewer_core.build_json_molsys_message

    def recording_build(*args, **kwargs):
        json_builds.append(1)
        return original_build(*args, **kwargs)

    monkeypatch.setattr(viewer_core, "build_json_molsys_message", recording_build)
    sent = _capture_widget_send(view)
    recorded_load = next(
        message
        for message in view._test_message_log  # noqa: SLF001
        if message.get("op") == "load_molsys_payload"
    )

    view._handle_frontend_event(
        {  # noqa: SLF001
            "event": "ready",
            "capabilities": {
                "binary_structure_data": [1],
                "max_buffer_bytes": 16 * 1024 * 1024,
            },
        }
    )

    begin, begin_buffers = next(item for item in sent if item[0].get("op") == "structure_data_begin")
    assert begin["metadata"]["n_atoms"] == view.molsys.get_n_atoms()
    assert begin["metadata"]["n_structures"] == view.molsys.structures.n_structures
    assert view.widget.runtime_viewer_id == begin["viewer_id"]
    assert view.widget.runtime_session_id == begin["session_id"]
    assert begin_buffers == []
    assert not any(message.get("op") == "structure_data_chunk" for message, _ in sent)

    view._handle_frontend_event(
        {  # noqa: SLF001
            "event": "structure_data_begin_ack",
            "viewer_id": begin["viewer_id"],
            "session_id": begin["session_id"],
            "stream_id": begin["stream_id"],
            "generation": begin["generation"],
        }
    )
    binary_message, buffers = next(item for item in sent if item[0].get("op") == "structure_data_chunk")
    assert binary_message["structure_count"] == view.molsys.structures.n_structures
    assert buffers
    assert all(buffer.format == "B" and buffer.contiguous for buffer in buffers)
    view._handle_frontend_event(
        {  # noqa: SLF001
            "event": "structure_data_chunk_ack",
            "viewer_id": begin["viewer_id"],
            "session_id": begin["session_id"],
            "stream_id": begin["stream_id"],
            "generation": begin["generation"],
            "chunk_id": binary_message["chunk_id"],
        }
    )
    view._handle_frontend_event(
        {  # noqa: SLF001
            "event": "structure_data_complete",
            "viewer_id": begin["viewer_id"],
            "session_id": begin["session_id"],
            "stream_id": begin["stream_id"],
            "generation": begin["generation"],
        }
    )
    assert json_builds == []
    assert not recorded_load.is_materialized
    assert recorded_load in view._test_message_log  # noqa: SLF001
    assert all(
        message.get("op") not in {"structure_data_begin", "structure_data_chunk"}
        for message in view._test_message_log  # noqa: SLF001
    )
    view.close()
    assert not recorded_load.is_materialized
    assert json_builds == []


def test_anywidget_without_binary_capability_builds_json_once(monkeypatch):
    view = demo["dialanine"]
    json_builds: list[int] = []
    original_build = viewer_core.build_json_molsys_message

    def recording_build(*args, **kwargs):
        json_builds.append(1)
        return original_build(*args, **kwargs)

    monkeypatch.setattr(viewer_core, "build_json_molsys_message", recording_build)
    sent = _capture_widget_send(view)

    view._handle_frontend_event({"event": "ready"})  # noqa: SLF001

    assert any(message.get("op") == "load_molsys_payload" for message, _ in sent)
    assert all(message.get("op") != "structure_data_begin" for message, _ in sent)
    assert json_builds == [1]
    view.close()


def test_close_releases_json_projection_while_the_molecular_source_remains_available():
    with demo["dialanine"] as view:
        source = view.molsys
        projection = view._current_molecular_projection
        sent = _capture_widget_send(view)
        view._handle_frontend_event({"event": "ready"})
        delivered = next(message["payload"] for message, _ in sent if message["op"] == "load_molsys_payload")
        assert projection.is_materialized

    assert view.molsys is source
    assert not projection.is_materialized
    # A late explicit read must not pin another coordinate copy on a retired view.
    rebuilt = projection.materialize()["payload"]
    assert rebuilt == delivered
    assert not projection.is_materialized


def test_json_delivery_is_independent_across_clients_source_and_export():
    import numpy as np
    from molsysviewer.loaders.json_molsys import serialize_json_molsys

    import molsysviewer as msv

    with demo["dialanine"] as original:
        system = original.molsys.copy()
    system.structures.box = msv.pyunitwizard.quantity(np.eye(3)[None, :, :] * 3, "nm")

    with msv.new_view(system) as view:
        expected = serialize_json_molsys(view.molsys)
        sent = _capture_widget_send(view)
        view._endpoint_transfers.register("popup-review", "canvas")
        view._deliver_transport_message(view._current_molecular_projection)
        first, second = [msg["payload"] for msg, _ in sent if msg["op"] == "load_molsys_payload"]
        assert first == second == expected
        first["structures"][0]["coordinates"][0][0] += 10
        first["structures"][0]["box"][0][0] += 10
        first["atoms"]["atom_name"][0] = "changed"
        first["atoms"]["unassigned_scope_atoms"]["group"].append(0)
        first["bonds"]["indexA"].clear()

        assert second == expected
        assert view._current_molecular_projection.materialize()["payload"] == expected
        assert serialize_json_molsys(view.molsys) == expected
        exported = next(msg for msg in view._build_export_messages() if msg["op"] == "load_molsys_payload")
        assert exported["payload"] == expected


def test_anywidget_binary_transport_limit_keeps_oversized_payload_on_json_fallback(monkeypatch):
    view = demo["dialanine"]
    sent = _capture_widget_send(view)
    binary_calls = []
    original = viewer_core.serialize_array_native_molsys

    def record_build(*args, **kwargs):
        binary_calls.append(1)
        return original(*args, **kwargs)

    monkeypatch.setattr(viewer_core, "serialize_array_native_molsys", record_build)

    view._handle_frontend_event(
        {  # noqa: SLF001
            "event": "ready",
            "capabilities": {
                "binary_structure_data": [1],
                "max_buffer_bytes": 1,
            },
        }
    )

    assert any(message.get("op") == "load_molsys_payload" for message, _ in sent)
    assert all(message.get("op") != "structure_data_begin" for message, _ in sent)
    assert not binary_calls
    view.close()


@pytest.mark.parametrize("reason", ["unchanged", "replaced", "chemical_state", "over_limit"])
def test_rejected_transfer_reuses_only_its_own_unmodified_inventory(monkeypatch, reason):
    from molsysviewer.loaders import json_molsys

    if reason == "over_limit":
        monkeypatch.setattr(json_molsys, "_MAX_FALLBACK_LIST_BYTES", 1)
    with demo["dialanine"] as view:
        sent = _capture_widget_send(view)
        view._handle_frontend_event(
            {"event": "ready", "capabilities": {"binary_structure_data": [1], "max_buffer_bytes": 1 << 20}}
        )
        begin = next(msg for msg, _ in sent if msg["op"] == "structure_data_begin")
        identity = {key: begin[key] for key in ("viewer_id", "session_id", "stream_id", "generation")}
        view._handle_frontend_event({"event": "structure_data_begin_ack", **identity})
        begin["metadata"]["atoms"]["atom_name"][0] = "corrupted"
        begin["metadata"]["atoms"]["unassigned_scope_atoms"]["chain"].append(0)
        begin["metadata"]["bonds"]["indexA"].clear()
        if reason == "replaced":
            replacement = view.molsys.topology.copy()
            replacement.atoms.loc[0, "atom_name"] = "changed"
            view.molsys.topology = replacement
        elif reason == "chemical_state":
            states = view.molsys.chemical_states
            states._set_reference_index(states.append_state())
        expected = json_molsys.serialize_json_molsys(view.molsys)
        original = json_molsys.serialize_static_molsys_payload
        builds = []

        def record_build(*args, **kwargs):
            builds.append(1)
            return original(*args, **kwargs)

        monkeypatch.setattr(json_molsys, "serialize_static_molsys_payload", record_build)
        with pytest.warns(RuntimeWarning, match="using JSON fallback"):
            view._handle_frontend_event({"event": "structure_data_error", "error": "rejected", **identity})
        [delivered] = [msg["payload"] for msg, _ in sent if msg["op"] == "load_molsys_payload"]
        assert delivered == expected
        assert len(builds) == int(reason != "unchanged")


def test_anywidget_stream_sends_one_bounded_chunk_per_ack_and_releases_on_completion():
    view = demo["dialanine"]
    molsys = view.molsys
    one_structure = molsys.structures.copy()
    for _ in range(4):
        molsys.structures.append_structures(one_structure, skip_digestion=True)
    payload = serialize_array_native_molsys(molsys)
    bytes_per_structure = payload.arrays[0].nbytes // 5
    sent = _capture_widget_send(view)
    view._ready = True  # noqa: SLF001
    view._frontend_capabilities = {  # noqa: SLF001
        "binary_structure_data": [1],
        "max_buffer_bytes": bytes_per_structure * 2,
    }
    recorded_load = next(
        message
        for message in view._test_message_log  # noqa: SLF001
        if message.get("op") == "load_molsys_payload"
    )
    view._deliver_transport_message(recorded_load)  # noqa: SLF001
    begin = next(message for message, _ in sent if message["op"] == "structure_data_begin")
    assert begin["chunk_count"] == 3

    identity = {
        "viewer_id": begin["viewer_id"],
        "session_id": begin["session_id"],
        "stream_id": begin["stream_id"],
        "generation": begin["generation"],
    }
    view._handle_frontend_event(
        {  # noqa: SLF001
            "event": "structure_data_begin_ack",
            **identity,
        }
    )
    assert [message["chunk_id"] for message, _ in sent if message["op"] == "structure_data_chunk"] == [0]

    for chunk_id in range(3):
        view._handle_frontend_event(
            {  # noqa: SLF001
                "event": "structure_data_chunk_ack",
                "chunk_id": chunk_id,
                **identity,
            }
        )
        chunk_ids = [message["chunk_id"] for message, _ in sent if message["op"] == "structure_data_chunk"]
        assert chunk_ids == list(range(min(chunk_id + 2, 3)))

    assert view._structure_transfer_manager(None).active is not None  # noqa: SLF001
    view._handle_frontend_event(
        {  # noqa: SLF001
            "event": "structure_data_complete",
            **identity,
        }
    )
    assert view._structure_transfer_manager(None).active is None  # noqa: SLF001
    view.close()


def test_anywidget_stream_rejects_foreign_ack_without_advancing():
    view = demo["dialanine"]
    sent = _capture_widget_send(view)
    view._handle_frontend_event(
        {  # noqa: SLF001
            "event": "ready",
            "capabilities": {
                "binary_structure_data": [1],
                "max_buffer_bytes": 16 * 1024 * 1024,
            },
        }
    )
    begin = next(message for message, _ in sent if message["op"] == "structure_data_begin")

    with pytest.warns(RuntimeWarning, match="another endpoint or generation"):
        view._handle_frontend_event(
            {  # noqa: SLF001
                "event": "structure_data_begin_ack",
                "viewer_id": "another-view",
                "session_id": begin["session_id"],
                "stream_id": begin["stream_id"],
                "generation": begin["generation"],
            }
        )

    assert not any(message.get("op") == "structure_data_chunk" for message, _ in sent)
    view.close()


def test_anywidget_stream_connector_failure_releases_buffers_and_falls_back_to_json():
    view = demo["dialanine"]
    sent: list[dict] = []

    def send(message, buffers=None):
        if message.get("op") == "structure_data_chunk":
            raise OSError("comm closed")
        sent.append(dict(message))

    view.widget.send = send  # type: ignore[method-assign]
    view._handle_frontend_event(
        {  # noqa: SLF001
            "event": "ready",
            "capabilities": {
                "binary_structure_data": [1],
                "max_buffer_bytes": 16 * 1024 * 1024,
            },
        }
    )
    begin = next(message for message in sent if message["op"] == "structure_data_begin")

    with pytest.warns(RuntimeWarning, match="connector failed while sending chunk"):
        view._handle_frontend_event(
            {  # noqa: SLF001
                "event": "structure_data_begin_ack",
                "viewer_id": begin["viewer_id"],
                "session_id": begin["session_id"],
                "stream_id": begin["stream_id"],
                "generation": begin["generation"],
            }
        )

    assert view._structure_transfer_manager(None).active is None  # noqa: SLF001
    assert any(message.get("op") == "load_molsys_payload" for message in sent)
    view.close()
