# Standalone Development Environment

This document records the currently reproducible development-time environment
recipe for the experimental standalone Qt host. The host is outside the 1.0
support promise and its visible-window observations do not block the 1.0 tag.

It is intentionally narrower than a future supported-host packaging story.

The goal here is:

- make the current Qt host reproducible for development and QA
- keep the recipe explicit
- avoid rediscovering the same conda/pip boundary by trial and error

## Current candidate recipe (2026-09-27)

The standalone host now prefers canonical `PySide6`. It uses
`PySide6_uibcdf` only when the canonical namespace is absent, retaining the
existing UIBCDF packages as a fallback. Do not install both stacks into a
new environment: Qt native libraries and WebEngine resource paths must remain
coherent.

For a deliberate rollback in an existing UIBCDF environment, set
`MOLSYSVIEWER_QT_BINDING=uibcdf`. The default `auto` selects canonical PySide6
if present and selects UIBCDF only when the canonical namespace is absent.
`MOLSYSVIEWER_QT_BINDING=canonical` forces the official binding. A broken
canonical installation does not silently switch to the fallback.

For Linux development and CI, use the matching conda-forge stack:

```bash
mamba install -c conda-forge \
    "pyside6=6.11.2" "qt6-webengine=6.11.2" "qt6-positioning=6.11.2"
```

The coordinated public MolSysMT 0.22.4 / MolSysViewer 0.23.4 pair plus this
stack resolved and passed real WebEngine transport and two-generation payload
smokes in clean Linux Conda environments on Python 3.11, 3.12, 3.13 and 3.14.
The real-window probe reached bridge readiness and completed payload delivery
under Xvfb/SwiftShader; this is not a visible-window rendering certificate.

| Platform | Conda resolution with canonical Qt 6.11.2 | Qt host runtime evidence |
| --- | --- | --- |
| `linux-64` | Solved and installed | Transport and payload smokes on Python 3.11–3.14; native source/window regression on 3.14 (2026-10-29), human confirmation pending |
| `win-64` | Dry-run solved on Python 3.14 | Not run on Windows yet |
| `osx-arm64` | Dry-run solved on Python 3.14 with macOS 14 override | Not run on macOS yet |
| `osx-64` | Outside the supported platform matrix | No support claim or required runtime gate |

Solver success does not confer supported-platform status. The experimental
standalone Qt host is currently runtime-tested on Linux only; Windows and macOS arm64
have solver-only evidence. The support boundary and user-facing wording remain
tracked in `uibcdf/molsysviewer#97`. The suite-wide macOS architecture decision
is tracked in `uibcdf/molsyssuite#59`.

macOS support is currently limited to Apple Silicon (arm64). Intel-based macOS
(x86_64) is not part of the supported platform matrix. Support may be
reconsidered if there is demonstrated user demand.

### Native Linux source observation — 2026-10-29

The existing `molsyssuite@uibcdf_3.14` environment (Python 3.14.7,
canonical PySide6/Qt 6.11.2) now runs visible native windows on the available
Linux desktop and NVIDIA Quadro M2000 (driver 580.178.04, direct OpenGL).
No graphics workaround or package change was introduced. The live-workbench
regression verifies shared authority, camera/PNG replies, native download and
cancellation, fullscreen/Escape, ten 22/62-atom replacements with changed
molecular pixels, three orbit images, and two independent hosts with cleanup.

This is source/runtime evidence, not installed-package qualification or a human
usability certificate. The maintainer's separate ten-replacement confirmation
is now received under `uibcdf/molsysviewer#35`; see the
[human receipt](qt_reload_human_receiving_20261030.json). Windows/macOS native
checks and Qt popout parity remain pending.
The [review receipt](standalone_review_20261029.json) distinguishes this result
from historical Xvfb/software and failed local attempts. Qt remains experimental.

### Historical UIBCDF 6.9.2 recipe (superseded as the default)

The standalone Qt host was **technically complete and packaging-validated**
with the custom 6.9.2 stack.

That recipe was **conda-native** from the `uibcdf` channel. It is a
historical reference, not the current recommendation or the current
6.10.1 local rollback recipe. The latter is documented in
`uibcdf/molsyssuite#52`.

## Supported Development Recipe

### Conda-native recipe (historical fallback)

The full conda family is **5 packages**:

| Package | Version | Build | Role | How it arrives |
|---------|---------|-------|------|----------------|
| `shiboken6-uibcdf` | `6.9.2` | `_3` or newer | Python/C++ bridge | install explicitly |
| `pyside6-essentials-uibcdf` | `6.9.2` | `_3` or newer | Core Qt bindings | install explicitly |
| `pyside6-addons-uibcdf` | `6.9.2` | `_5` or newer | Add-on Qt bindings (includes WebEngine; exposes `QWebEngineUrlScheme.setFlags`) | install explicitly |
| `qt6-positioning-uibcdf` | `6.9.2` | `_0` | Qt Positioning native runtime | auto-pulled as dependency of `addons` |
| `qt6-webengine-uibcdf` | `6.9.2` | `_1` or newer | Qt WebEngine native runtime, resources, locales, activation scripts | auto-pulled as dependency of `addons` |

You only need to name the three Python-binding packages explicitly.
The two Qt native-runtime packages are declared as `run` dependencies of
`pyside6-addons-uibcdf` and are resolved automatically by the solver.

```bash
mamba install -c uibcdf -c conda-forge \
    "shiboken6-uibcdf=6.9.2" \
    "pyside6-essentials-uibcdf=6.9.2" \
    "pyside6-addons-uibcdf=6.9.2"
```

If the solver has trouble (common in complex envs), install all five from direct
file paths instead:

```bash
mamba install -n <env> \
    /path/to/conda-bld/linux-64/shiboken6-uibcdf-6.9.2-*_3.conda \
    /path/to/conda-bld/linux-64/pyside6-essentials-uibcdf-6.9.2-*_3.conda \
    /path/to/conda-bld/linux-64/pyside6-addons-uibcdf-6.9.2-*_3.conda \
    /path/to/conda-bld/linux-64/qt6-positioning-uibcdf-6.9.2-*.conda \
    /path/to/conda-bld/linux-64/qt6-webengine-uibcdf-6.9.2-*.conda
```

### Validation smoke

```python
from PySide6_uibcdf.QtWidgets import (
    QApplication, QFileDialog, QMainWindow, QMessageBox
)
from PySide6_uibcdf.QtWebEngineWidgets import QWebEngineView
print("OK")
```

## What Was Learned

Current package-level fixes also include:

- `qt6-webengine-uibcdf` exports the Qt WebEngine resource paths and Chromium
  sandbox override through conda activation/deactivation scripts.
- `pyside6-addons-uibcdf` exposes `QWebEngineUrlScheme.flags()` and
  `setFlags(...)`, which MolSysViewer needs for fetchable custom schemes.

- A coherent `pip` Qt stack worked in practice as a prototype path.
- Mixing conda `pyside6` + pip `PySide6-Addons` was not reliable.
- The source-built, namespace-separated (`PySide6_uibcdf`) family was
  published to a UIBCDF conda channel. The canonical 6.11.2 stack has since
  passed the Linux clean-environment probes above, so this is no longer the
  only viable path.
- The pip recipe is retained here only as historical context.

## Main Development Environment And Isolated Qt Probes

The earlier Linux Qt checks used `molsyssuite@uibcdf_3.14` with the official
conda-forge 6.11.2 family after a clean Qt-pinned solve and targeted runtime
tests (`uibcdf/molsyssuite#52`). For current development, follow the
[repository instructions](../AGENTS.md). A separate
clean Qt environment remains useful for isolating native-runtime
problems or comparing a newer candidate before changing the shared
environment.

The Qt host spike has different constraints:

- Qt WebEngine availability
- binary compatibility
- Linux platform plugin support

So the supported practice is:

- keep the normal development environment for general MolSysViewer work
- use a clean derived Qt environment to reproduce native-runtime failures

## Ixtlilton visible-window review

On December 14, 2026, the Linux kernel module and `nvidia-smi` both
reported 580.196.07 on Ixtlilton. This checks
the mismatch reported in [Infrastructure #14](https://git.uibcdf.org/MolI/MolI-Infraestructura/issues/14)
on that host at that time. Seat 0 had no active session. Neither display
variable was set in the shell.

In `MolI_dev@3.14` with Python 3.14.10, PySide6, Qt and Qt WebEngine
reported 6.11.2. Embedded Chromium reported 140.0.7339.225. The process
executable, resource pack, locale and xcb plugin were present at the
paths returned by `QLibraryInfo`. The executable and xcb plugin had no
unresolved dynamic libraries. Both tests below collected. No Qt window
was launched.

From the repository root on a visible desktop, record the selected
MolSysViewer and MolSysMT sources or installed artifacts, Qt versions
and driver. Build the test harness in `molsysviewer/js` with
`npm run build:harness`. Keep the tracked helper beside that bundle.
The capture guard uses real minimize and hide transitions. Launch the
desktop or a window manager for the Xorg session before running it.
Run the native checks with the selected interpreter.

```bash
MOLSYSVIEWER_QT_GPU_TEST=1 python -m pytest --receptor=llm -m qt_runtime \
  tests/test_qt_live_workbench.py::test_qt_live_workbench_full_render_gpu \
  tests/test_qt_live_capture.py::test_qt_live_capture_full_render_gpu
```

Check the observed WebGL2 renderer in the capture report. Record the
actual window system, GPU and any skipped or failed controls. Separately
observe whether the molecule opens in frame, rotates and picks the intended
atom. Capture the view, reopen the saved scene and compare the camera and
selection with the original. Keep the human observations separate from
automated results and headless Chrome runs.

The [December 21 installed Qt replay](development_data.md#december-21-installed-qt-workbench-and-capture)
uses the HDMI RTX 2080 Ti with Xorg and a temporary window manager.
The [December 22 installed replay](development_data.md#december-22-contended-camera-replies-in-installed-qt)
also exercises a real camera reply while a worker owns the scene lock.
The manual workflow and selected 1.0 pair still need their own observations.

## Linux Note

For a D-Bus error mentioning an unescaped `@`, use the
[single-launch diagnostic](../docs/content/developer/standalone_surfaces.md#checking-a-d-bus-address-error-on-linux).
The [two-process comparison](pending_bugs/qt_dbus_conda_prefix_address.md#ixtlilton-check-on-december-14)
records the system and session bus results alongside the independent
graphics diagnostics.

On Debian/Ubuntu-like systems, the tested Qt host also needed:

```bash
sudo apt install libxcb-cursor0
```

Without that, the Qt `xcb` platform plugin may fail to initialize.

## What This Recipe Is For

Use this recipe when you need to work on:

- `molsysviewer-qt`
- `python -m molsysviewer.standalone_qt`
- Qt-host behavior
- Qt-host smoke/QA

This recipe is not yet the final answer for:

- conda packaging
- end-user standalone installation
- release distribution

## What Still Remains Open

The remaining standalone environment questions are:

- runtime certification of Windows and macOS ARM
- whether the final supported recipe is conda-only or also includes pip
- how that recipe should be distributed
- whether final release packaging should remain environment-driven or become a
  more app-like distribution

Those remain standalone qualification and distribution questions; the host is
experimental and outside the core `1.0.0` support promise.

They should not block continued host development now that a supported prototype
recipe exists.

## Software-host CI configuration — 2026-10-29

The experimental hosted lane uses Xvfb and ANGLE/SwiftShader for WebGL, with
`--disable-gpu-compositing` to select CPU frame composition. The native pixel
guard exposed missing native-pixmap/dma_buf interoperability on hosted Mesa;
loading correct atom counts alone was insufficient. The local explicit-xcb flow passes all three affected cases. Hosted
40929332143 passes thirteen cases with actual molecular images; the
[review](standalone_review_20261029.md) keeps the original failures.
The job explicitly selects `QT_QPA_PLATFORM=xcb`; earlier local launches
through xvfb-run without recorded QPA are not X11 qualification.

Do not add `QT_QUICK_BACKEND=software` while forcing ANGLE, or disable the GPU
indiscriminately: the inspected Qt 6.11.2 initialization rejects unsupported
SceneGraph/GL combinations, and the fully disabled GL path lost the WebGL
context in the measured probe. The generic option is described in
[Qt's rendering documentation](https://doc.qt.io/qtforpython-6.11/overviews/qtwebengine-features.html#hardware-acceleration);
its suitability for this viewer must still be tested. Native application
defaults and the separate GPU qualification are unchanged.

## Add-on software diagnostics — 2026-11-25

Use the [add-on validation guide](../docs/content/developer/addon_validation.md)
for the headless prerequisites, pixel preflight and panel smoke procedure.
An independent preflight on Linux x86_64 with Qt/PySide6 6.11.2 and Xvfb
returned `[64, 128, 191, 255]` with the normal software flags. It reported
ANGLE over Mesa llvmpipe. With ANGLE's Vulkan backend and the locally supplied
SwiftShader ICD, the same preflight returned the same pixel and identified
SwiftShader. Record the renderer observed by WebGL with each run.

The Vulkan configuration is an opt-in test profile. Host provisioning supplies
the ICD and matching driver library. MolSysViewer owns the preflight, test
procedure and Qt panel lifecycle. Each add-on team owns its representative
workflow and supported hosts. Native GPU, installed packages and the remaining
Qt migration checks retain their own evidence under
[Forgejo #23](https://git.uibcdf.org/MolI/molsysviewer/issues/23).

## Linked Cycles preview in native Qt

Use a prepared 181L or TcTIM Blender project and its exact matching MSV.
The local window exposes its MolSysView as `runtime["view"]`. Load the
session into that view, configure the still producer with
`view.export.configure_cycles_still(project, session_path=session, blender_executable=blender)`,
and call `view.export.open_linked_cycles_preview()` from the Qt application's
running `QtAsyncio.QAsyncioEventLoop`. The host owns that loop for its
whole window lifetime. Load and validate the inputs before offering the
command. The native dock shows live and approved images in separate tabs.
Approve the current verified image and use **Render approved PNG…** to
choose a new output path. The approved object also exposes the async
`render()` method. The Qt pane uses detached CPU drafts.

Closing the dock cancels its current work. Await `preview.wait_closed()`
in applications that close the event loop immediately after closing the
dock. The Qt canvas and its view remain available after the dock closes.

With the recorded prepared inputs and Blender version, run the exact
wheel directly on a visible physical GPU host. Use a separate working
directory, and choose the wheel target before additional development
dependencies on `PYTHONPATH`. The script checks the in-process import
paths against `MSV_QT_CYCLES_EXPECT_ORIGIN`.

```bash
PYTHONPATH="$installed:$provider" MSV_QT_CYCLES_EXPECT_ORIGIN="$installed" \
    MSV_QT_CYCLES_REQUIRE_DESKTOP=1 \
    MOLSYSVIEWER_RENDERING_DATA="$data" MOLSYSVIEWER_181L_BLENDER="$MSV_BLENDER_EXE" \
    "$python" -B "$checkout/tests/_qt_linked_cycles.py" "$work/qt-visible"
```

The receipt records the window-system platform, renderer, atom pick,
camera change, approved PNG, cancellation and reopened scene. The
Ixtlilton offscreen receiver has separate physical GPU evidence.
[Follow-up results](performance/rendering_followup_20261221.md#installed-native-qt-dock)

On Nauta the installed 181L exercise passed with Qt 6.11.2 under
XWayland (`QT_QPA_PLATFORM=xcb`) and hardware WebGL2 on a Quadro M2000.
It verified native input, approval under movement, worker cancellation
and reopening in the same window.
[Nauta results](performance/181l_nauta_desktop_20261221.md#linked-cycles-in-installed-qt)

Ixtlilton also has a verified physical Xorg display on the RTX 2080 Ti
at PCI `0000:03:00.0`. Use the
[hardware replay](development_data.md#december-21-visible-vulkan-on-ixtlilton)
for visible Chromium on that machine. The
[MolI-Infraestructura proposal](https://git.uibcdf.org/MolI/MolI-Infraestructura/pulls/18)
documents the on-demand session and its administrator setup.
