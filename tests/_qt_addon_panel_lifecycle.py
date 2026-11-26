"""Run a real Qt Echo add-on during scene startup or after the first render."""

import json
import sys
import time
from pathlib import Path

import molsysviewer as msv


class EchoPanel(msv.AddonPanelWidget):
    read_only_actions = ("echo",)
    _esm = """
    export function render({ model, el }) {
        el.innerHTML = '<button id="qt-echo">Echo</button><output id="qt-echo-output"></output>';
        const receive = message => {
            if (message.echo) el.querySelector('output').textContent = message.echo;
        };
        model.on('msg:custom', receive);
        el.querySelector('button').onclick = () => model.send({type: 'action', id: 'echo', payload: {}});
        return () => model.off('msg:custom', receive);
    }
    """

    def handle_action(self, view, action_id, payload, *, skip_digestion=False):
        assert action_id == "echo"
        self.send({"echo": "Qt bridge response"})


def main(timing, output):
    from PySide6.QtCore import QCoreApplication, QEvent

    from molsysviewer import standalone_qt as qt

    qt._qt_shell_state_path = lambda: output / "shell-state.json"
    with msv.demo["dialanine"] as source:
        runtime = qt.create_standalone_qt0_window(source, discover_addons=False, apply_project_config=False)
    app, window, web = runtime["app"], runtime["window"], runtime["webview"]
    view, bridge = web._molsysviewer_view, web._molsysviewer_qt_bridge

    def wait(predicate, phase, timeout=30):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            app.processEvents()
            if predicate():
                return
            time.sleep(0.01)
        raise AssertionError(
            f"{timing} {phase}: {window.statusBar().currentMessage()}; "
            f"pending={len(bridge.queue)}; active={list(view._active_panel_widgets)}; "
            f"failed={bridge.failed_deliveries}"
        )

    def evaluate(expression):
        result = []
        web.page().runJavaScript("JSON.stringify(" + expression + ")", result.append)
        wait(lambda: result, "JavaScript response", timeout=6)
        return json.loads(result[0]) if isinstance(result[0], str) and result[0] else None

    def click(selector):
        return evaluate(f"""(() => {{
            const element = document.querySelector({json.dumps(selector)});
            if (!element?.getClientRects().length || element.disabled) return false;
            element.click();
            return true;
        }})()""")

    def settled():
        return bridge.ready and not bridge.queue and bridge.inflight is None

    try:
        window.resize(1050, 720)
        window.show()
        wait(lambda: bridge.ready, "bridge startup")
        if timing == "settled":
            wait(settled, "initial render")
        else:
            assert not settled(), "The startup case must queue the open intent before scene delivery completes."

        msv.addons.register(
            msv.AddonSpec(
                "qt-panel-echo",
                workspaces=(msv.AddonWorkspaceSpec(id="qt-panel-echo", title="Echo", entry_panel="echo"),),
                panels=(msv.AddonPanelSpec(id="echo", title="Echo", widget_class="__main__.EchoPanel"),),
            )
        )
        # The one new workspace auto-selects. The queued explicit open must
        # preserve that selection even if its widget mount has yet to arrive.
        view.addons.enable("qt-panel-echo")
        view.set_panel_mode("addons", expanded=True)
        wait(settled, "Echo registration and mount")
        assert evaluate("window.__molsysviewerDocsController.currentWorkspace") == "qt-panel-echo"
        active = view._active_panel_widgets[None]
        assert active[:2] == ("qt-panel-echo", "echo")
        assert click("#qt-echo"), "Echo's control must be visible and enabled"
        wait(
            lambda: evaluate("document.getElementById('qt-echo-output')?.textContent") == "Qt bridge response",
            "visible Echo response",
        )
        assert view._active_panel_widgets[None][2] is active[2]

        view.set_workspace("core")
        wait(settled, "leave the workspace")
        assert not view._active_panel_widgets
        assert evaluate("document.getElementById('qt-echo') === null")

        view.set_workspace("qt-panel-echo")
        wait(settled, "return to the workspace")
        assert view._active_panel_widgets[None][2] is not active[2]
        assert click("#qt-echo")
        wait(
            lambda: evaluate("document.getElementById('qt-echo-output')?.textContent") == "Qt bridge response",
            "Echo response after remount",
        )
        assert not bridge.failed_deliveries
    finally:
        window.close()
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        app.processEvents()


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]))
