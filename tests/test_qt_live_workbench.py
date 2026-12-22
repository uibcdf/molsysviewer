"""The local Qt shell is a live Python workbench, not a static HTML export."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from molsysviewer.standalone_qt import QtMessageBridge, QtViewChannel
from traitlets import TraitError

import molsysviewer as msv


def test_ui_preferences_use_the_same_validators_and_reject_partial_updates():
    bridge = QtMessageBridge(None, None)
    channel = QtViewChannel(bridge)
    with msv.MolSysView(transport=channel) as view:
        view.widget.viewer_mode = "cinema"
        state = bridge.queue[-1]["message"]
        assert state["op"] == "set_host_ui"
        assert state["values"]["viewer_mode"] == "cinema"
        assert any(row[0] == "Ctrl+Shift+D" for row in state["values"]["host_shortcuts"])
        assert "host_shortcuts" not in channel.get_state()
        assert all(message.get("op") != "set_host_ui" for message in view._build_export_messages())
        count = len(bridge.queue)
        channel._dispatch_event({"event": "qt_ui_state", "values": {"viewer_mode": "standard"}})
        assert view.widget.viewer_mode == "standard"
        assert len(bridge.queue) == count  # No preference echo loop.
        with pytest.raises(TraitError):
            channel._dispatch_event(
                {"event": "qt_ui_state", "values": {"viewer_mode": "cinema", "autohide_scope": "other"}}
            )
        assert view.widget.viewer_mode == "standard"
        with pytest.raises(ValueError, match="supported"):
            channel._dispatch_event({"event": "qt_ui_state", "values": {"runtime_session_id": "other"}})


def test_qt_channel_binds_the_actual_scene_owner_identity():
    bridge = QtMessageBridge(None, None)
    channel = QtViewChannel(bridge)
    with msv.demo["dialanine"] as source, msv.MolSysView(transport=channel) as view:
        msv.new_view(source.molsys, view=view)
        assert channel.runtime_viewer_id == view._binary_viewer_id
        assert channel.runtime_session_id == view._binary_session_id
        identities = [entry["message"]["values"] for entry in bridge.queue if entry["message"]["op"] == "set_host_ui"]
        assert identities
        assert all(
            (item["runtime_viewer_id"], item["runtime_session_id"]) == (view._binary_viewer_id, view._binary_session_id)
            for item in identities
        )


def test_qt_channel_identity_is_idempotent_immutable_and_closed_with_its_owner():
    bridge = QtMessageBridge(None, None)
    channel = QtViewChannel(bridge)
    with msv.demo["dialanine"] as other, msv.MolSysView(transport=channel) as view:
        identity = view._binary_viewer_id, view._binary_session_id
        count = len(bridge.queue)
        channel.bind_runtime_identity(*identity)
        assert len(bridge.queue) == count
        with pytest.raises(RuntimeError, match="immutable"):
            channel.bind_runtime_identity(other._binary_viewer_id, other._binary_session_id)
        assert (channel.runtime_viewer_id, channel.runtime_session_id) == identity
    with pytest.raises(RuntimeError, match="closed"):
        channel.bind_runtime_identity(*identity)


@pytest.mark.qt_runtime
def test_qt_addon_panel_lifecycle_full_render_gpu(tmp_path):
    """A late explicit open preserves Echo's backend through a real Qt mount."""
    if not os.environ.get("MOLSYSVIEWER_QT_GPU_TEST"):
        pytest.skip("Set MOLSYSVIEWER_QT_GPU_TEST=1 on a WebGL-capable Qt host.")
    pytest.importorskip("PySide6.QtWebEngineWidgets")
    script = Path(__file__).with_name("_qt_addon_panel_lifecycle.py")
    env = os.environ.copy()
    env["PYTHONPATH"] = os.pathsep.join(filter(None, [str(Path(__file__).resolve().parents[1]), env.get("PYTHONPATH")]))
    for timing in ("early", "settled"):
        result = subprocess.run(
            [sys.executable, str(script), timing, str(tmp_path)],
            env=env,
            text=True,
            capture_output=True,
            timeout=105,
        )
        assert result.returncode == 0, f"{timing}\n{result.stdout}{result.stderr}"


@pytest.mark.qt_runtime
def test_qt_live_workbench_full_render_gpu(tmp_path):
    """Run actual UI actions and ten replacements in an isolated native window."""
    if not os.environ.get("MOLSYSVIEWER_QT_GPU_TEST"):
        pytest.skip("Set MOLSYSVIEWER_QT_GPU_TEST=1 on a WebGL-capable Qt host.")
    pytest.importorskip("PySide6.QtWebEngineWidgets")
    script = Path(__file__).with_name("_qt_live_workbench.py")
    env = os.environ.copy()
    env["MOLSYSVIEWER_QT_PAYLOAD_REF_THRESHOLD"] = "1"
    env["PYTHONPATH"] = os.pathsep.join(filter(None, [str(Path(__file__).resolve().parents[1]), env.get("PYTHONPATH")]))
    try:
        # The visible clear/reload adds two scene transitions. Allow their
        # measured cost here and keep each phase's own readiness deadline.
        result = subprocess.run(
            [sys.executable, str(script), str(tmp_path)], env=env, text=True, capture_output=True, timeout=240
        )
    except subprocess.TimeoutExpired as error:
        output = (error.stdout or b"") + (error.stderr or b"")
        pytest.fail("Qt workbench timed out. Child phases and traceback:\n" + output.decode(errors="replace")[-12000:])
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads((tmp_path / "report.json").read_text())
    assert report["authority"] is True
    assert report["initial_binary_projection"] is True
    assert report["binary_replacements"] == 10
    assert report["all_mode_and_structure_indices"] is True
    assert report["modern_window_chrome"] is True
    assert report["host_shortcut_help"] is True
    assert report["help_keyboard"] is True
    assert report["help_layout"]["font"] >= 13
    assert report["fullscreen_status_details"] is True
    assert report["shared_studio_loading"] is True
    assert report["visible_studio_loading"] is True
    assert report["studio_clear_view_and_reload"] is True
    assert report["native_file_picker_cancelled"] is True
    assert report["native_file_picker_selected"] is True
    assert [
        (item["accept"], item["result"]) for item in report["file_dialog_actions"] if item["phase"] == "finished"
    ] == [
        (False, 0),
        (True, 1),
    ]
    assert sum(item["phase"] == "click" for item in report["file_dialog_actions"]) == 2
    assert report["native_shortcuts"] is True
    if env.get("QT_QPA_PLATFORM") == "xcb":
        assert report["qt_platform"] == "xcb"
    assert report["region_atoms"] == [0, 1]
    assert report["camera_received"] is True
    assert report["camera_contention"] == {"deferred": True, "camera_matches_reply": True}
    assert report["image_received"] is True
    assert report["native_download_and_cancel"] is True
    assert report["fullscreen_roundtrip"] is True
    assert report["movie_frames"] == 3
    assert report["independent_host_and_cleanup"] is True
    assert report["timeout_without_reply"] is True
    assert report["python_mode"] == "cinema"
    assert report["browser_mode"] == "standard"
    assert report["loads"] == [22, 62] * 5
    assert report["failed_deliveries"] == []
