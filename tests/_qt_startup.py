"""Repeat the Jupyter startup cases in two successive native Qt windows."""

import json
import os
import sys
import time
from pathlib import Path
from shutil import copyfile

from _jupyter_startup import Launch


def run(output, phase):
    start = time.perf_counter()
    trial = Launch(output, os.environ["MOLSYSVIEWER_STARTUP_CASE"])
    with trial.time("window"):
        import molsysviewer.standalone_qt as qt

        qt._qt_shell_state_path = lambda: output / "shell-state.json"
        runtime = qt.create_standalone_qt0_window(None, apply_project_config=False, width=1440, height=1100)
        app, window, web = runtime["app"], runtime["window"], runtime["webview"]
        view, bridge = runtime["view"], web._molsysviewer_qt_bridge
        window.show()

    def wait(predicate):
        deadline = time.monotonic() + 35
        while time.monotonic() < deadline:
            app.processEvents()
            if result := predicate():
                return result
            time.sleep(0.005)
        raise TimeoutError(f"{phase} {stage}")

    def evaluate(script):
        values = []
        web.page().runJavaScript(script, values.append)
        wait(lambda: values)
        return values[0]

    try:
        stage = "empty window"
        with trial.time("ready"):
            wait(lambda: view._ready and bridge.ready and not bridge.queue and bridge.inflight is None)
        probe = Path(__file__).resolve().parents[1] / "devtools/e2e/startup-pick.js"
        evaluate(probe.read_text(encoding="utf-8"))
        if not evaluate(
            "window.startup = watchStartup(window.__molsysviewerDocsController, "
            "{ms: {dispatch: performance.now()}}); true"
        ):
            raise RuntimeError("Could not install WebEngine startup observer")
        stage = "file to native hit"
        trial.load(view)
        wait(lambda: evaluate("Boolean(window.startup.done || window.startup.error)"))
        trial.times["through_hit_poll"] = (time.perf_counter() - start) * 1000
        trace = json.loads(evaluate("JSON.stringify(window.startup)"))
        if "error" in trace:
            raise RuntimeError(trace["error"])
        if web._molsysviewer_view is not view or not web.isVisible():
            raise ValueError("Wrong native surface")
        stage = "drain bridge"
        wait(lambda: not bridge.queue and bridge.inflight is None)
        trial.finish(phase)
        return dict(trace, platform=app.platformName(), view=view.id)
    finally:
        trial.hooks.close()
        stage = "dispose native window"
        window.close()
        wait(lambda: not window.isVisible() and not app._molsysviewer_closing_hosts)


if __name__ == "__main__":
    output = Path(sys.argv[1])
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    copyfile(sys.argv[2], output / "baseline-inputs.json")
    report = {phase: run(output, phase) for phase in ("cold", "warm")}
    (output / "observations.json").write_text(json.dumps(dict(report, outcome="passed")), encoding="utf-8")
