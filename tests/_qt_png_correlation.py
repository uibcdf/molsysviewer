"""Delay a real Mol* reply at the Python end of the Qt channel (#398)."""


def main():
    import base64
    import hashlib
    import io
    import json
    import math
    import sys
    import time
    from pathlib import Path

    import molsysmt as msm
    import molsysviewer.standalone_qt as qt
    import molsysviewer.viewer.core as core
    from PIL import Image

    import molsysviewer as msv

    for module, path, digest in ((core, *sys.argv[1:3]), (msm, *sys.argv[3:5])):
        assert Path(module.__file__).resolve() == Path(path)
        assert hashlib.sha256(Path(path).read_bytes()).hexdigest() == digest

    def pixels(data):
        with Image.open(io.BytesIO(data)) as image:
            assert image.size == (160, 120)
            return image.convert("RGBA").tobytes()

    def decoded(event):
        return pixels(base64.b64decode(event["data_uri"].split(",", 1)[1], validate=True))

    out = Path.cwd()
    qt._qt_shell_state_path = lambda: out / "shell-state.json"
    source = msv.demo["dialanine"]
    runtime = qt.create_standalone_qt0_window(
        source, output_filename=str(out / "shell.html"), apply_project_config=False
    )
    app, window, web = runtime["app"], runtime["window"], runtime["webview"]
    view, bridge = web._molsysviewer_view, web._molsysviewer_qt_bridge
    window.show()
    receive = view._handle_frontend_event
    held, delivered = [], []

    def delay(event, **kwargs):
        if event.get("event") != "image_export":
            return receive(event, **kwargs)
        if not held:
            held.append(event)
            return
        # Both replies have crossed the actual connector. Deliver the expired
        # one first while the second request is waiting inside export.image.
        receive(held[0])
        delivered.append(event)
        if len(delivered) == 1:
            receive(event, **kwargs)

    def evaluate(script):
        results = []
        web.page().runJavaScript(script, results.append)
        deadline = time.monotonic() + 5
        while not results:
            app.processEvents()
            assert time.monotonic() < deadline
            time.sleep(0.01)
        return results[0]

    try:
        deadline = time.monotonic() + 45
        while not (bridge.ready and not bridge.queue and bridge.inflight is None):
            app.processEvents()
            assert time.monotonic() < deadline, bridge.failed_deliveries
            time.sleep(0.01)
        assert view._request_camera_snapshot(timeout_s=5)
        camera = view._last_camera_snapshot
        x, y, z = camera["position"]
        tx, _, tz = camera["target"]
        rotated = dict(camera, position=[tx + z - tz, y, tz - x + tx])
        second = dict(width_px=160, height_px=120, camera_snapshot=camera)
        # Observe the camera at the native pass, independently of Python's
        # requested snapshot. Two distinct requests can otherwise yield one pose.
        assert evaluate("""(() => {
            const c = window.__molsysviewerDocsController, pass = c.plugin.helpers.viewportScreenshot.imagePass;
            const draw = pass.getImageData;
            window.__pngPositions = [];
            pass.getImageData = function(...args) {
                window.__pngPositions.push([...c.getCameraSnapshot().position]);
                return draw.apply(this, args);
            };
            return true;
        })()""")
        reference = decoded(view._request_image_export(**second, timeout_s=20))
        assert len(set(reference)) > 4, "Empty reference image"
        view._handle_frontend_event = delay
        try:
            view._request_image_export(**dict(second, camera_snapshot=rotated), timeout_s=3)
        except TimeoutError:
            pass
        else:
            raise AssertionError("A held reply completed its request")
        assert len(held) == 1, len(held)
        positions = json.loads(evaluate("JSON.stringify(window.__pngPositions)"))
        assert len(positions) == 2
        for received, requested in zip(positions, (camera, rotated), strict=True):
            assert math.dist(received, requested["position"]) < 1e-6, (positions, requested)
        assert decoded(held[0]) != reference
        assert view._request_camera_snapshot(timeout_s=5)
        assert math.dist(view._last_camera_snapshot["position"], camera["position"]) < 1e-6
        output = out / "second.png"
        view.export.image(str(output), **second)
        assert len(delivered) == 1 and pixels(output.read_bytes()) == reference
        output.write_bytes(b"previous result")
        try:
            view.export.image(str(output), **second)
        except TimeoutError:
            pass
        else:
            raise AssertionError("A stale reply replaced a missing reply")
        assert len(delivered) == 2 and output.read_bytes() == b"previous result"
        view._handle_frontend_event = receive
        view.export.image(str(output), **second)
        assert pixels(output.read_bytes()) == reference
        assert not view._image_requests._pending
    finally:
        view._handle_frontend_event = receive
        view.close()
        source.close()
        window.close()
        app.processEvents()


if __name__ == "__main__":
    main()
