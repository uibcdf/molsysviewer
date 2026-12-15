---
summary: A late PNG reply can be saved by the next Python image export.
issue: MolI/molsysviewer#398
status: resolved
opened: 2026-12-15
closed: 2026-12-15
severity: high
verification: reproduced
area: [export, capture, python]
guard: tests/test_image_export_request.py::test_late_reply_cannot_complete_next_python_png
normative:
blocked_by: []
supersedes: []
---

# A late image reply can complete the next Python export

**Reproduced and resolved on December 15, 2026.** [MolSysViewer #398](https://git.uibcdf.org/MolI/molsysviewer/issues/398)
affected the ordinary live Python PNG path. The severity reflects silent
substitution of a figure. The incidence in normal use is unknown.

## What

On Linux with Python 3.14.10 and PySide6 6.11.2 at
[9b6de8a4](https://git.uibcdf.org/MolI/molsysviewer/commit/9b6de8a4af7fc13bd13e4936cf4ab1849d9a0862),
run this from the repository root in a fresh development interpreter.
The Qt event loop delivers A after its deadline while B is waiting. The
tracked PNG stands in for A's bytes. B receives no reply of its own.
The profiler stops the probe if Python tries to launch another host.

```python
from base64 import b64encode
from pathlib import Path
from tempfile import TemporaryDirectory
import sys

from PIL import Image
from PySide6.QtCore import QCoreApplication, QTimer
import molsysviewer as msv

app = QCoreApplication([])
png = Path("docs/_static/favicon-16x16.png").read_bytes()
late = dict(event="image_export", format="png", width=16, height=16,
            scale=1.0, transparent=False, preset="publication-dark",
            data_uri="data:image/png;base64," + b64encode(png).decode())

def stop_at_fallback(frame, event, arg):
    if event == "call" and frame.f_code.co_name == "_export_image_headless":
        raise RuntimeError("No live reply accepted. Stopping before headless export.")

for width, height in [(640, 480), (16, 16)]:
    with TemporaryDirectory() as tmp, msv.demo["dialanine"] as view:
        view._ready = True
        view._qt_process_events = app.processEvents
        a = view._request_image_export(width_px=16, height_px=16,
                                       preset="publication-dark", timeout_s=0.04)
        assert a is None
        out = Path(tmp) / "second.png"
        sys.setprofile(stop_at_fallback)
        try:
            QTimer.singleShot(120, lambda: view._handle_frontend_event(late))
            view.export.image(str(out), width_px=width, height_px=height,
                              scale=1.0, preset="publication-light")
        finally:
            sys.setprofile(None)
        with Image.open(out) as image:
            image.load()
            print((width, height), image.size, out.read_bytes() == png)
```

| B requested | Saved and decoded | Byte-identical to A |
| --- | --- | --- |
| 640 × 480 light | 16 × 16 | Yes |
| 16 × 16 light | 16 × 16 | Yes |

## How

At the tested revision [core.py](../../molsysviewer/viewer/core.py)
lines 3579–3614 send an ordinary request without a request identifier.
Lines 3566–3577 wait for a new object in a slot shared by callers.
Lines 1954–1956 update it on `image_export`. Lines 4102–4128 accept the
success, and lines 3907–3912 decode the data URI and open the destination
for writing. The [frontend dispatcher](../../molsysviewer/js/src/messages/frontend-requests.ts)
lines 169–198 echoes capture identifiers for detached Studio. Ordinary
Python requests do not have that protection.

## Why

Two exports in sequence can have identical dimensions yet represent
different structures or cameras. A successful return with the wrong
scientific scene is harder to catch than a failed export.

## What was refuted

Serializing the calls leaves A's reply in flight. Checking dimensions
alone misses the second case. The controlled receiver test uses no
canvas, renderer or network. A live rendering delay, a wrong scientific
frame in a real figure and a failure in detached Studio remain unproven.

## Correction and acceptance

The live export uses a per-view [request registry](../../molsysviewer/viewer/frontend_requests.py).
Each request reserves its own scene queue position. Success and failure
must match the endpoint, request ID and capture revision. The live path
retires abandoned requests and reports a timeout. A view without a ready
frontend can still render headlessly. The [PNG writer](../../molsysviewer/_private/png.py)
checks the compressed stream, row filters, dimensions and checksums before
replacing an existing file atomically.

The [Python guard](../../tests/test_image_export_request.py) delivers a
late reply with a valid image of the same size, changes each identity
separately and tests a duplicate. It checks the actual bytes on disk.
Companion cases cover view closure, transport failure, retry, invalid
pixels and the browser's rounding rule.

The [Qt WebEngine control](../../tests/_qt_png_correlation.py) caught a
second cause of visually wrong output during development. The first two
160 × 120 dialanine captures requested positions 90 degrees apart but
both native image passes saw the initial camera. In the installed Mol*
5.13.1, SetSnapshot queues a reset, even at zero duration. Canvas3D
applies it on commit. The corresponding source is
[Mol* v5.13.1](https://github.com/molstar/molstar/blob/v5.13.1/src/mol-canvas3d/canvas3d.ts)
at 03b86e5be. The local reference checkout was master at 3e4c9b428.
The [renderer](../../molsysviewer/js/src/managers/viewport-image-renderer.ts)
now commits the requested camera before reading the pass, checks the
pose and restores the previous camera only while it still owns the pose.

Run `tests/test_image_export_request.py::test_late_real_png_reply_full_render_gpu`
with `MOLSYSVIEWER_QT_GPU_TEST=1` on a Qt WebGL2 host. On Linux with
offscreen Qt and SwiftShader, the two observed positions and decoded
images differed. When A arrived first, B matched its independent reference.
With B withheld, the previous file survived. A fresh request succeeded.
The separate [Studio workflow](../../molsysviewer/js/tests/e2e/studio-image-export.e2e.ts)
checks the primary and detached canvases in Chromium. These are automated
controls. Visible-window review and the [phase 0 baseline](../pre_1_0_rendering_work_plan.md#start-here)
remain separate.

## Jupyter receiving

In JupyterLab 4.6.6 with ipykernel 7.4.0 and anywidget 0.11.0 the
synchronous caller timed out even when the browser sent the correct
reply. The kernel was blocked by its own wait. The live notebook route
is now `await view.export.image_async(...)`. It yields while waiting,
rechecks the captured scene and publishes on the owning thread. It
requires a ready primary widget. The synchronous API still serves
headless and native calls.

With `MOLSYSVIEWER_JUPYTER_TEST=1`, run
`tests/test_image_export_request.py::test_live_jupyter_png_cancellation_and_recovery`.
The [widget guard](../../tests/_jupyter_png.mjs) checks imported files,
controller identity and frame 2 of the reordered pentalanine view.
It holds a rendered dark PNG at the comm boundary, cancels its Python
task and delivers the old result during the next light export. The
previous file survives cancellation and the retry matches an independent
decoded light reference. The harness checks process cleanup.
