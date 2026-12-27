"""Pick on a saved, reversed reference using a native Qt mouse event."""

import hashlib
import json
import sys
import time
from importlib import import_module
from pathlib import Path


def main(output):
    import molsysviewer.standalone_qt as qt
    from PySide6.QtCore import QPoint, Qt
    from PySide6.QtTest import QTest

    import molsysviewer as msv
    from _comparison_session import save_pair

    for name, (expected, digest) in json.loads((output / "origins.json").read_text()).items():
        source = Path(import_module(name).__file__).resolve()
        assert str(source) == expected and hashlib.sha256(source.read_bytes()).hexdigest() == digest, name
    session = output / "reordered.msv"
    save_pair(session)
    qt._qt_shell_state_path = lambda: output / "shell-state.json"
    runtime = qt.create_standalone_qt0_window(None, apply_project_config=False)
    app, window, web = runtime["app"], runtime["window"], runtime["webview"]
    view = runtime["view"]
    bridge = web._molsysviewer_qt_bridge

    def wait(predicate):
        deadline = time.monotonic() + 25
        while time.monotonic() < deadline:
            app.processEvents()
            if result := predicate():
                return result
            time.sleep(0.01)
        raise AssertionError(f"Native comparison deadline at {stage}")

    def evaluate(expression):
        result = []
        web.page().runJavaScript(
            "JSON.stringify((c => (" + expression + "))(window.__molsysviewerDocsController))", result.append
        )
        wait(lambda: result)
        return json.loads(result[0]) if result[0] else None

    try:
        stage = "empty native window"
        window.show()
        wait(lambda: view._ready and bridge.ready and not bridge.queue and bridge.inflight is None)
        stage = "restore MSV into that window"
        assert msv.load_session(session, view=view) is view
        assert web._molsysviewer_view is view and view.widget.runtime_viewer_id == view.id
        wait(lambda: not bridge.queue and bridge.inflight is None)
        probe = Path(__file__).resolve().parents[1] / "devtools/e2e/comparison-hit.js"
        web.page().runJavaScript(probe.read_text())
        stage = "native reference draw"
        hit = wait(lambda: evaluate("window.referenceHit(c)"))
        scene = evaluate("""(() => {
            const main = c.plugin.canvas3d, pane = c.comparison.pane, gl = main.webgl.gl;
            const ext = gl.getExtension("WEBGL_debug_renderer_info");
            return {renderer: ext && gl.getParameter(ext.UNMASKED_RENDERER_WEBGL),
                authority: c.hasPythonAuthority(), shared: main.webgl === pane.webgl,
                atoms: [c.getStructureData().elementCount, c.comparison.structure.elementCount],
                poses: [main.camera, pane.camera].map(cam => cam.position.map((v,i) => Math.round(v - cam.target[i]))),
                pairs: c.comparison.settings.reference.atom_pairs};
        })()""")
        assert scene["shared"] and scene["authority"] and scene["atoms"] == [22, 22], scene
        assert scene["poses"] == [[0, 0, 32], [30, 0, 0]], scene
        assert scene["pairs"] == [[21 - i, i] for i in range(22)]
        stage = "native click"
        assert not list(view.active_selection.atom_indices)
        QTest.mouseClick(web.focusProxy(), Qt.MouseButton.LeftButton, pos=QPoint(hit["x"], hit["y"]))
        (left,) = wait(lambda: list(view.active_selection.atom_indices))
        detail = evaluate("c.groupPanel.viewportPanel.pickDetail")
        assert detail == f"Right {21 - left} · Left {left}", detail
        report = {
            "platform": app.platformName(),
            "renderer": scene["renderer"],
            "left": int(left),
            "right": 21 - int(left),
        }
        (output / "native.json").write_text(json.dumps(report))
    finally:
        stage = "dispose native owners"
        window.close()
        wait(lambda: not window.isVisible() and not app._molsysviewer_closing_hosts)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
