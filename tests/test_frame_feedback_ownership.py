"""Renderer feedback may arrive on a kernel comm thread during a scene operation."""

import asyncio
import gc
import weakref
from concurrent.futures import ThreadPoolExecutor
from threading import Event, get_ident

import pytest
from molsysviewer.system_edits import SystemEditPendingError
from molsysviewer.viewer.runtime_router import RUNTIME_PROTOCOL_VERSION

import molsysviewer as msv


def _deliver_during_scene_operation(view, *packets):
    # Exercise the actual widget entry point without ipywidgets swallowing a
    # callback exception and sending its traceback to the interactive shell.
    _ = view.widget
    with ThreadPoolExecutor(max_workers=1) as worker, view._system_edits._locked():
        for packet in packets:
            worker.submit(view._handle_inbound_message, packet).result(timeout=5)


async def _drain(view):
    done = asyncio.Event()
    assert view.widget._post_to_owner(done.set)
    await asyncio.wait_for(done.wait(), timeout=5)


def test_feedback_waits_for_unlock_and_notifies_the_owner_in_order():
    async def receive():
        with msv.demo["pentalanine"] as view:
            owner = get_ident()
            seen = []
            view.on_frame_change(lambda event: seen.append((event["frame"], get_ident())))
            view.player.go_to_structure(1)
            seen.clear()
            packet = dict(event="trajectory_frame_changed", frame=2, navigation_revision=view.player._intent_revision)
            _deliver_during_scene_operation(view, packet, {**packet, "frame": 3})
            assert view.player.index == 1 and not seen
            packet["frame"] = 4
            await _drain(view)
            assert seen == [(2, owner), (3, owner)]
            assert view.player.index == 3

    asyncio.run(receive())


@pytest.mark.parametrize("versioned", [True, False])
@pytest.mark.parametrize("newer", ["seek", "feedback", "close", "reload"])
def test_waiting_frame_cannot_overwrite_newer_authority(versioned, newer):
    async def receive():
        with msv.demo["pentalanine"] as view, msv.demo["dialanine"] as witness:
            view.player.go_to_structure(1)
            seen = []
            view.on_frame_change(lambda event: seen.append(event["frame"]))
            packet = dict(event="trajectory_frame_changed", frame=2)
            if versioned:
                packet["navigation_revision"] = view.player._intent_revision
            _deliver_during_scene_operation(view, packet)
            if newer == "close":
                view.close()
            elif newer == "seek":
                view.player.go_to_structure(3)
            elif newer == "feedback":
                view._handle_inbound_message({**packet, "frame": 3})
            else:
                view.load(witness.molsys, mode="replace")
            before = list(seen)
            await _drain(witness)
            assert seen == before
            if newer != "close":
                assert view.player.index == (0 if newer == "reload" else 3)
            assert not view.widget._scheduled_callbacks

    asyncio.run(receive())


def test_busy_scene_still_rejects_unrelated_commands():
    with msv.demo["dialanine"] as view, pytest.raises(SystemEditPendingError):
        _deliver_during_scene_operation(view, {"event": "widget_resize", "height": "700px"})


def test_unbound_widget_rejects_contention_in_the_sender_not_on_unlock():
    with msv.demo["pentalanine"] as view, ThreadPoolExecutor(max_workers=1) as worker:
        with view._system_edits._locked():
            future = worker.submit(view._handle_inbound_message, {"event": "trajectory_frame_changed", "frame": 3})
            with pytest.raises(SystemEditPendingError):
                future.result(timeout=5)
        assert not view.widget._scheduled_callbacks
        assert view.player.index == 0


def test_a_claimed_future_revision_cannot_become_valid_while_waiting():
    async def receive():
        with msv.demo["pentalanine"] as view:
            packet = dict(
                event="trajectory_frame_changed", frame=2, navigation_revision=view.player._intent_revision + 1
            )
            _deliver_during_scene_operation(view, packet)
            view.player.go_to_structure(3)
            await _drain(view)
            assert view.player.index == 3

    asyncio.run(receive())


def test_live_widget_dispatch_releases_the_recovered_view_after_contention(tmp_path):
    async def receive():
        path = tmp_path / "feedback.msv"
        with msv.demo["pentalanine"] as seed:
            seed.save_session(path)
        with msv.load_session(path) as view:
            view.player.play()
            retired = weakref.ref(view)
            revision = view.player._intent_revision
            widget = view.widget
            router = view._runtime_router
            envelope = {
                "protocolVersion": RUNTIME_PROTOCOL_VERSION,
                "viewerId": widget.runtime_viewer_id,
                "sessionId": widget.runtime_session_id,
                "endpointId": router.widget_host_endpoint,
                "targetEndpointId": router.python_endpoint,
                "messageId": "playback-stopped",
                "direction": "event",
                "action": "trajectory_frame_changed",
                "payload": {"event": "trajectory_frame_changed", "frame": 2, "navigation_revision": revision},
            }
            with ThreadPoolExecutor(max_workers=1) as worker, view._system_edits._locked():
                worker.submit(widget._handle_custom_msg, envelope, []).result(timeout=5)
            await _drain(view)
            assert view.player.index == 2 and not view.player.is_playing
        del view
        gc.collect()
        assert retired() is None

    asyncio.run(receive())


@pytest.mark.parametrize("later", ["none", "observation", "intent", "replacement", "close"])
def test_contended_camera_feedback_preserves_the_current_view(tmp_path, later):
    path = tmp_path / "camera.msv"
    initial = {"position": [0, 0, 14], "target": [0, 0, 0], "up": [0, 1, 0]}
    queued = {**initial, "position": [0, 0, 15]}
    newest = {**initial, "position": [0, 0, 16]}
    with msv.demo["pentalanine"] as seed:
        seed.camera.set_snapshot(initial)
        seed.save_session(path)

    # A notebook can receive a comm while its other thread updates the scene.
    # Test the same inbound dispatcher without requiring a running owner loop.
    with msv.load_session(path) as view, ThreadPoolExecutor(max_workers=1) as worker:
        retired = weakref.ref(view)
        assert view.camera.get_snapshot() == initial

        def deliver(target, snapshot):
            target._handle_inbound_message({"event": "camera_snapshot", "snapshot": snapshot})

        with view._system_edits._locked():
            worker.submit(deliver, view, queued).result(timeout=5)
            assert view.camera.get_snapshot() == initial
            queued["position"][2] = 99
            if later == "observation":
                deliver(view, newest)
            elif later == "intent":
                view.camera.set_snapshot(newest)
            elif later == "replacement":
                with msv.demo["dialanine"] as replacement:
                    view.load(replacement.molsys, mode="replace")
            elif later == "close":
                view.close()
        expected = {
            "none": {**initial, "position": [0, 0, 15]},
            "observation": newest,
            "intent": newest,
            "replacement": initial,
            "close": initial,
        }[later]
        assert view.camera.get_snapshot() == expected

    del view
    gc.collect()
    assert retired() is None


def test_explicit_camera_request_can_receive_its_reply_after_unlock():
    snapshot = {"position": [0, 0, 14], "target": [0, 0, 0], "up": [0, 1, 0]}
    with msv.demo["dialanine"] as view, ThreadPoolExecutor(max_workers=2) as worker:
        view._ready = True
        sent = Event()
        original_send = view.widget.send

        def observe(message, buffers=None):
            result = original_send(message, buffers=buffers)
            if message.get("op") == "request_camera_snapshot":
                sent.set()
            return result

        view.widget.send = observe
        with view._system_edits._locked():
            request = worker.submit(view._request_camera_snapshot, 5)
            assert sent.wait(timeout=5)
            worker.submit(view._handle_inbound_message, {"event": "camera_snapshot", "snapshot": snapshot}).result(
                timeout=5
            )
            assert view.camera.get_snapshot() is None
        assert request.result(timeout=5)
        assert view.camera.get_snapshot() == snapshot


def test_camera_feedback_orders_primary_and_reference_observations_independently():
    primary = {"position": [0, 0, 14], "target": [0, 0, 0], "up": [0, 1, 0]}
    old_reference = {**primary, "position": [0, 0, 15]}
    new_reference = {**primary, "position": [0, 0, 16]}
    with msv.demo["pentalanine"] as view, ThreadPoolExecutor(max_workers=1) as worker:
        view.set_trajectory_comparison(2, sync_cameras=False)

        def comparison(snapshot):
            return {
                "snapshot": snapshot,
                "comparison_revision": view._trajectory_comparison_revision,
                "structure_index": 2,
            }

        with view._system_edits._locked():
            worker.submit(
                view._handle_inbound_message,
                {"event": "camera_snapshot", "snapshot": primary, "comparison_camera": comparison(old_reference)},
            ).result(timeout=5)
            view._handle_inbound_message({"event": "camera_snapshot", "comparison_camera": comparison(new_reference)})
        assert view.camera.get_snapshot() == primary
        assert view._last_reference_camera == new_reference
