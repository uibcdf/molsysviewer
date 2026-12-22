from molsysviewer.standalone_qt.utils import QtMessageBridge
from molsysviewer.standalone_qt.view_channel import QtViewChannel

from molsysviewer import MolSysView


def test_request_camera_snapshot_sends_message_when_ready(monkeypatch):
    view = MolSysView(debug_js=True)
    view._ready = True  # noqa: SLF001
    sent = []

    view.widget.send = lambda msg: sent.append(msg)  # type: ignore[assignment]

    result = view._request_camera_snapshot(timeout_s=0)  # noqa: SLF001

    assert result is True
    assert sent == [{"op": "request_camera_snapshot"}]


def test_write_html_requests_camera_snapshot_when_ready(monkeypatch, tmp_path):
    view = MolSysView(debug_js=True)
    view._ready = True  # noqa: SLF001
    view.widget.send = lambda _msg: None  # type: ignore[assignment]

    called = {}

    def fake_request():
        called["requested"] = True
        return True

    monkeypatch.setattr(view, "_request_camera_snapshot", fake_request)
    monkeypatch.setattr(view, "_build_lite_html", lambda *args, **kwargs: "HTML")

    outfile = tmp_path / "out.html"
    view.export.html(str(outfile))

    assert called.get("requested") is True


def test_camera_feedback_can_arrive_when_a_connector_registers():
    pose = {"position": [0, 0, 14], "target": [0, 0, 0], "up": [0, 1, 0]}

    class PendingCameraChannel(QtViewChannel):
        def on_msg(self, callback):
            super().on_msg(callback)
            self._dispatch_event({"event": "camera_snapshot", "snapshot": pose})

    with MolSysView(transport=PendingCameraChannel(QtMessageBridge(None, None))) as view:
        assert view.camera.get_snapshot() == pose
