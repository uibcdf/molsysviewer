"""Check WebGL2 and a pixel in a local Qt WebEngine window."""

import argparse
import json
import sys

_READ_PIXEL = """
JSON.stringify((() => {
    const canvas = document.createElement('canvas');
    canvas.width = canvas.height = 4;
    document.body.appendChild(canvas);
    const gl = canvas.getContext('webgl2');
    if (!gl) return {error: 'Qt WebEngine could not create WebGL2.'};
    const extension = gl.getExtension('WEBGL_debug_renderer_info');
    const renderer = gl.getParameter(extension ? extension.UNMASKED_RENDERER_WEBGL : gl.RENDERER);
    gl.clearColor(0.25, 0.5, 0.75, 1);
    gl.clear(gl.COLOR_BUFFER_BIT);
    const pixel = new Uint8Array(4);
    gl.readPixels(2, 2, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, pixel);
    return {renderer, pixel: [...pixel], error_code: gl.getError()};
})())
"""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expect-renderer", help="Require this text in the reported renderer.")
    args = parser.parse_args()

    from PySide6.QtCore import QTimer, qVersion
    from PySide6.QtWebEngineWidgets import QWebEngineView
    from PySide6.QtWidgets import QApplication

    app = QApplication([])
    window = QWebEngineView()
    observation = None

    def receive(value):
        nonlocal observation
        if isinstance(value, str) and value:
            observation = json.loads(value)
        app.quit()

    def read_pixel(loaded):
        if loaded:
            window.page().runJavaScript(_READ_PIXEL, receive)
        else:
            receive('{"error": "Qt WebEngine could not load the probe page."}')

    window.loadFinished.connect(read_pixel)
    window.resize(320, 200)
    window.setHtml("<!doctype html><title>Qt WebGL2 preflight</title><body></body>")
    window.show()
    QTimer.singleShot(15000, app.quit)
    app.exec()
    window.close()

    if observation is None:
        print("Qt WebEngine gave no pixel result within 15 seconds.", file=sys.stderr)
        return 1
    print(json.dumps({"qt_version": qVersion(), "qpa": app.platformName(), **observation}))
    if "error" in observation or observation["error_code"] != 0:
        return 1
    expected = (64, 128, 191, 255)
    if any(abs(actual - wanted) > 1 for actual, wanted in zip(observation["pixel"], expected, strict=True)):
        print(f"Expected an RGBA pixel of {expected} within one value per channel.", file=sys.stderr)
        return 1
    if args.expect_renderer and args.expect_renderer.casefold() not in observation["renderer"].casefold():
        print(f"Expected a renderer containing {args.expect_renderer!r}.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
