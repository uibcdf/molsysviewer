"""Exercise local project decisions against an actual Qt WebEngine canvas."""

import hashlib
import json
import sys
import time
from importlib import import_module
from pathlib import Path


def main(output):
    import molsysviewer.standalone_qt as qt

    import molsysviewer as msv

    for name, (expected, digest) in json.loads((output / "origins.json").read_text()).items():
        source = Path(import_module(name).__file__).resolve()
        assert str(source) == expected and hashlib.sha256(source.read_bytes()).hexdigest() == digest, name
    api = qt._import_qt()
    QCoreApplication, QEvent = api["QtCore"].QCoreApplication, api["QtCore"].QEvent
    buttons = api["QMessageBox"].StandardButton
    qt._qt_shell_state_path = lambda: output / "shell-state.json"
    with msv.demo["181L"] as protein:
        runtime = qt.create_standalone_qt0_window(protein.molsys, title="Project review", apply_project_config=False)
    owner, view, window = runtime["viewer"], runtime["view"], runtime["window"]
    web, app = runtime["webview"], runtime["app"]
    guard = window._project_guard
    chrome = window._molsysviewer_chrome

    def wait(predicate):
        deadline = time.monotonic() + 25
        while time.monotonic() < deadline:
            app.processEvents()
            QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
            if predicate():
                return
            time.sleep(0.01)
        raise AssertionError(f"Project close deadline at {stage}. Dialog {guard.dialog!r}")

    def click(which):
        box = guard.dialog
        assert box.isVisible() and box.button(which).isEnabled()
        box.button(which).click()

    def request():
        window._molsysviewer_host_actions["close"].trigger()
        assert guard.dialog.defaultButton() == guard.dialog.button(buttons.Cancel)

    def choose(path):
        click(buttons.Save)
        dialog = guard.dialog
        assert isinstance(dialog, api["QFileDialog"])
        dialog.setDirectory(str(path.parent))
        dialog.selectFile(path.name)
        dialog.accept()

    try:
        stage = "draw"
        window.show()
        bridge = web._molsysviewer_qt_bridge
        wait(lambda: view._ready and bridge.ready and not bridge.queue and bridge.inflight is None)

        def observe():
            result = []
            web.page().runJavaScript(
                """JSON.stringify((() => {const c = window.__molsysviewerDocsController;
                const gl = c?.plugin?.canvas3d?.webgl?.gl;
                if (!gl || c.getStructureData()?.elementCount !== 1441) return null;
                const ext = gl.getExtension("WEBGL_debug_renderer_info");
                return ext && gl.getParameter(ext.UNMASKED_RENDERER_WEBGL);})())""",
                result.append,
            )
            wait(lambda: result)
            return json.loads(result[0]) if result[0] else None

        wait(observe)
        renderer = observe()
        assert app.platformName() not in ("offscreen", "minimal")
        stage = "changes"
        owner.save_project(output / "first.msvp")
        view.movie.add_keyframe(0, structure_index=0)
        wait(chrome.project_marker.isVisible)
        chrome.buttons["close"].click()
        assert "movie" in guard.dialog.informativeText()
        click(buttons.Cancel)
        assert not owner.closed and view.viewer is owner and window.isVisible()
        stage = "stale discard"
        request()
        view.movie.add_keyframe(500, structure_index=0)
        click(buttons.Discard)
        assert "changed" in guard.dialog.text()
        click(buttons.Ok)
        assert not view.closed and owner.project_dirty
        stage = "cancel chooser"
        request()
        click(buttons.Save)
        guard.dialog.reject()
        assert guard.dialog is None and view.viewer is owner and owner.project_dirty
        stage = "save and close"
        path = output / "native.msvp"
        request()
        choose(path)
        wait(lambda: owner.closed or (guard.dialog is not None and guard.dialog.button(buttons.Ok) is not None))
        assert owner.closed and view.closed and path.exists(), guard.dialog.text()
        wait(lambda: not window.isVisible() and not app._molsysviewer_closing_hosts)
        with msv.load_project(path) as reopened:
            restored = reopened.active_view
            assert not reopened.project_dirty and restored.molsys.get_n_atoms() == 1441
            assert restored.camera.get_snapshot()
            assert len(restored.movie.to_dict()["keyframes"]) == 2
        restored.close()
        (output / "native.json").write_text(json.dumps({"platform": app.platformName(), "renderer": renderer}))
    finally:
        if not owner.closed:
            window.close()
            wait(lambda: not window.isVisible() and not app._molsysviewer_closing_hosts)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
