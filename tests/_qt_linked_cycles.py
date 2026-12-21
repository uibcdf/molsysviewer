"""Real Qt linked Cycles receiving, with a separate onscreen acceptance lane."""

import asyncio
import hashlib
import importlib
import json
import os
import sys
from pathlib import Path


def sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


async def exercise(runtime, qt, out, source, project, blender):
    import psutil

    from molsysviewer import load_session

    app, window, web = (runtime[key] for key in ("app", "window", "webview"))
    desktop = not app.platformName().startswith(("offscreen", "minimal"))
    view, bridge = runtime["view"], web._molsysviewer_qt_bridge
    core = qt["QtCore"]
    QTest = importlib.import_module(f"{core.__name__.split('.')[0]}.QtTest").QTest
    pane = None

    async def wait(predicate, failure, timeout=30):
        try:
            async with asyncio.timeout(timeout):
                while not predicate():
                    await asyncio.sleep(0.04)
        except TimeoutError as error:
            details = pane._presentation.status.text() if pane is not None else "waiting for frontend"
            raise AssertionError(f"{failure}: {details}") from error

    async def js(expression):
        answer = asyncio.get_running_loop().create_future()
        web.page().runJavaScript("JSON.stringify(" + expression + ")", answer.set_result)
        async with asyncio.timeout(4):
            return json.loads(await answer)

    def child_pids():
        found = set()
        for process in psutil.Process().children(recursive=True):
            try:
                if Path(process.exe()).samefile(blender):
                    found.add(process.pid)
            except (OSError, psutil.Error):
                pass
        return found

    try:
        load_session(source, view=view)
        window.show()
        await wait(lambda: view._ready and not bridge.queue and bridge.inflight is None, "Qt frontend readiness")
        view.export.configure_cycles_still(project, session_path=source, blender_executable=blender)
        pane = view.export.open_linked_cycles_preview()
        presentation = pane._presentation
        assert pane.widget.isVisible()
        await wait(lambda: pane.receipt is not None and pane.receipt["quality"] == "Refined", "linked draft", 55)
        presentation.approve_button.click()
        approval = pane.approved
        assert approval is not None and presentation.tabs.isTabEnabled(1)
        target = out / "approved.png"
        approved_render = presentation.render_approved(target, width_px=800, samples=24)
        camera = await js("window.__molsysviewerDocsController.getCameraSnapshot()")
        rect = await js("""(() => {
            const r = document.querySelector('canvas').getBoundingClientRect();
            return [r.x, r.y, r.width, r.height];
        })()""")
        x, y, width, height = rect
        window.activateWindow()
        web.setFocus()
        target_widget = web.focusProxy() or web
        button, modifiers = core.Qt.MouseButton.LeftButton, core.Qt.KeyboardModifier.NoModifier
        start = core.QPoint(round(x + width * 0.51), round(y + height * 0.65))
        QTest.mouseMove(target_widget, start)
        await asyncio.sleep(0.06)
        QTest.mousePress(target_widget, button, modifiers, start)
        for step in range(1, 11):
            end = start + core.QPoint(step * 5, step * 3)
            QTest.mouseMove(target_widget, end, 3)
            await asyncio.sleep(0.025)
        QTest.mouseRelease(target_widget, button, modifiers, end)
        await asyncio.sleep(0.15)
        changed = await js("window.__molsysviewerDocsController.getCameraSnapshot()")
        gesture_changed_camera = changed["position"] != camera["position"] or changed["up"] != camera["up"]
        if not gesture_changed_camera:
            assert not desktop, "The visible Qt native drag must rotate 181L"
            moved = {**camera, "position": [camera["position"][0] + 9, *camera["position"][1:]]}
            view.camera.set_snapshot(moved)
        (section,) = view.scene.sections()
        point = view.export_state()["sections"][0]["point"]
        section.set_point([point[0], point[1], point[2] + 0.3])
        receipt = await approved_render
        assert receipt["live_camera"] == approval.recipe["camera"]
        assert receipt["live_sections"] == approval.recipe["sections"]
        assert receipt["approved_preview"]["png_sha256"] == approval.preview_sha256 == pane.approved.preview_sha256
        assert sha(target) == receipt["png_sha256"]
        await wait(
            lambda: pane.receipt is not None and pane.receipt["revision"] > approval.revision, "new live revision", 55
        )
        observed = await pane._studio.capture(linked=True)
        assert observed["camera"] != approval.recipe["camera"]
        assert observed["sections"] != approval.recipe["sections"]
        details = await js("""(() => {
            const canvas = window.__molsysviewerDocsController?.plugin?.canvas3d;
            const gl = canvas?.webgl?.gl;
            const ext = gl?.getExtension('WEBGL_debug_renderer_info');
            return {renderer: ext ? gl.getParameter(ext.UNMASKED_RENDERER_WEBGL) : null,
                webgl2: gl instanceof WebGL2RenderingContext,
                userAgent: navigator.userAgent};
        })()""")
        assert details["webgl2"] and "NVIDIA" in details["renderer"], details
        point = await js("""(() => {
            const c = window.__molsysviewerDocsController, canvas = document.querySelector('canvas');
            const r = canvas.getBoundingClientRect(), g = c.plugin.canvas3d;
            for (let y = 30; y < r.height - 30; y += 9) {
                for (let x = 30; x < r.width - 30; x += 9) {
                    const rectX = Math.round(r.x + x), rectY = Math.round(r.y + y);
                    if (document.elementFromPoint(rectX, rectY) !== canvas) continue;
                    const hit = g.getLoci(g.identify([rectX - r.left, rectY - r.top])?.id);
                    if (hit.loci.kind !== 'element-loci') continue;
                    const { unit, indices } = hit.loci.elements[0];
                    const local = typeof indices === 'number'
                        ? new Int32Array(new Float64Array([indices]).buffer)[0] : indices[0];
                    return {x: rectX, y: rectY, atom: unit.model.atomicHierarchy.atomSourceIndex.value(unit.elements[local])};
                }
            }
            return null;
        })()""")
        assert point, "No directly pickable atom on the Qt WebEngine canvas"
        picked = []
        view.on_click(picked.append)
        QTest.mouseClick(target_widget, button, modifiers, core.QPoint(point["x"], point["y"]))
        try:
            await wait(lambda: bool(picked), "native atom click", timeout=2)
        except AssertionError:
            if desktop:
                raise
        if picked:
            assert picked[-1]["kind"] == "structure" and point["atom"] in picked[-1]["atom_indices"], (point, picked)
        view.off_click(picked.append)
        window.grab().save(str(out / "qt-dock.png"))
        cancelled = out / "cancelled.png"
        pending = presentation.render_approved(cancelled, width_px=1600, samples=512)
        await wait(lambda: child_pids() or pending.done(), "Blender worker spawn")
        children = child_pids()
        assert children and not pending.done(), "The approval worker must be alive at close"
        pane.widget.close()
        await pane.wait_closed()
        assert pending.cancelled() and not cancelled.exists() and not child_pids()
        assert pane.closed and window.isVisible() and not view.closed
        await wait(lambda: not bridge.queue and bridge.inflight is None, "navigation after dock close")
        load_session(source, view=view)
        await wait(lambda: view._ready and not bridge.queue and bridge.inflight is None, "reopened Qt scene")
        restored = pane = view.export.open_linked_cycles_preview()
        await wait(lambda: restored.receipt is not None, "draft after reopening", 45)
        restored_pose = restored.approve().recipe
        assert restored_pose["sections"] == approval.recipe["sections"]
        assert len(restored_pose["camera"]["position"]) == 3
        restored.close()
        await restored.wait_closed()
        assert not child_pids()
        return {
            "platform": app.platformName(),
            "details": details,
            "approved": receipt,
            "changed": observed,
            "native_pick": {"expected_atom": point["atom"], "event": picked[-1] if picked else None},
            "native_drag_changed_camera": gesture_changed_camera,
            "closed_worker_pids": sorted(children),
            "dock_only_closed": True,
            "reopened": restored_pose,
            "qt": qt["QtCore"].qVersion(),
        }
    finally:
        if pane is not None:
            pane.close()
            await pane.wait_closed()
        window.close()
        for _ in range(10):
            await asyncio.sleep(0.04)
            if bridge._closed:
                break
        assert view.closed and bridge._closed


def main(out):
    require_desktop = os.environ.get("MSV_QT_CYCLES_REQUIRE_DESKTOP") == "1"
    if require_desktop:
        platform = os.environ.get("QT_QPA_PLATFORM", "")
        assert not platform.startswith(("offscreen", "minimal")), "An active Qt desktop is required."
        if sys.platform.startswith("linux"):
            assert os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"), "An active Qt desktop is required."

    import molsysmt

    import molsysviewer
    from molsysviewer import standalone_qt as host

    out.mkdir()
    host._qt_shell_state_path = lambda: out / "shell-state.json"
    data = Path(os.environ["MOLSYSVIEWER_RENDERING_DATA"]) / "qualification/pre-1.0"
    source = data / "2026-12-15-181l-publication/publication-egl/181L-publication.msv"
    project = data / "2026-12-20-181l-editable-blender/181L.blend"
    blender = Path(os.environ["MOLSYSVIEWER_181L_BLENDER"]).resolve(strict=True)
    assert sha(source) == "a9d762649ccaf02713dbc59c835cd6fa7e99094cd7434a3e4a4a8a0fa1c82b76"
    assert sha(project) == "a22320442a1e979372684a9259e3ccbce2baba974b591e197dcf77b92179aab4"
    assert sha(blender) == "ea081285213e5e608131885fb35d2c5dbf986e7b1ed51c463f466639045a1355"
    qt = host._import_qt()
    binding = qt["QtCore"].__name__.split(".")[0]
    runtime = host.create_standalone_qt0_window(
        None, output_filename=str(out / "shell.html"), apply_project_config=False, width=1210, height=750
    )
    app = runtime["app"]
    if require_desktop:
        assert not app.platformName().startswith(("offscreen", "minimal")), "An active Qt desktop is required."
    app.setQuitOnLastWindowClosed(False)
    loop = importlib.import_module(f"{binding}.QtAsyncio").QAsyncioEventLoop(app)
    try:
        result = loop.run_until_complete(exercise(runtime, qt, out, source, project, blender))
    finally:
        loop.close()
    root = Path(molsysviewer.__file__).resolve().parent
    files = (
        root / "__init__.py",
        root / "viewer.js",
        root / "standalone_qt/cycles_preview.py",
        Path(molsysmt.__file__).resolve(),
        Path(importlib.import_module("molsysmt._rust").__file__).resolve(),
    )
    result["imports"] = {str(path): sha(path) for path in files}
    expected = os.environ.get("MSV_QT_CYCLES_EXPECT_ORIGIN")
    if expected:
        assert root == Path(expected, "molsysviewer").resolve()
    (out / "report.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
