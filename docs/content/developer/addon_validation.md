(Developer_Addon_Validation)=
# Validating a MolSysViewer add-on

Use this guide when your package declares a MolSysViewer add-on. Start with the
[host API and registration guide](addons.md). Keep your scientific API,
installation instructions and workflow examples with your own package.

## Check the integration in each host you advertise

1. Record the MolSysViewer and provider versions, the add-on source revision or
   package build, and the Python environment. In Jupyter check the kernel's
   actual import paths.
2. Check discovery, activation, navigation and cleanup with a small molecular
   example. Use the public add-on API for actions and scene changes. A temporary
   panel with a button that echoes through Python can isolate event routing from
   scientific calculation.
3. Check the first action after opening the panel during scene startup and
   again after the scene has drawn. Verify the visible result. Leave the panel,
   return to it and check that listeners and state belong to the new instance.
   When your integration opens a result window, check that closing the result
   leaves the source view intact.
4. Record where you observed the result. Headless Python, a live notebook,
   Qt WebEngine with CPU rendering, and a native desktop with GPU acceleration
   give different evidence. Qt is an experimental host.

MolSysViewer owns the panel registration, message routing and mount lifetime.
Write panel code against its documented callbacks and return a cleanup function
from your renderer. Keep bridge queue inspection in the test harness. Make your
tests wait for an observable response with a deadline so a slow draw can be
distinguished from a retired or unresponsive panel.

## Qt WebGL2 on Linux without a physical display

Use this procedure to qualify a software-rendered Qt test. It uses an isolated
Xvfb display and a local test page. Install `xvfb`, `xauth` and a matching
`pyside6`, `qt6-webengine` and `qt6-positioning` stack. These profiles were
received with the canonical Qt/PySide6 6.11.2 stack on Linux x86_64. Run the
commands from a MolSysViewer source checkout using the receiving environment's
Python.

The experimental CI lane requests ANGLE's SwiftShader profile. Try that
profile first. The preflight reports the selected renderer and reads an RGBA
pixel from an actual WebGL2 context. Record the observed renderer, which may
differ from the requested one.

```bash
QT_QPA_PLATFORM=xcb \
QTWEBENGINE_CHROMIUM_FLAGS='--use-gl=angle --use-angle=swiftshader --enable-unsafe-swiftshader --disable-gpu-compositing' \
xvfb-run -a python devtools/qt_webgl_preflight.py
```

If the first profile cannot create WebGL2 or you need to test SwiftShader
specifically, try the ANGLE Vulkan backend with an explicit SwiftShader
Vulkan driver manifest (ICD). PharmacophoreMT used
this profile on an authenticated Xvfb host without GLX. Ask the host operator
for an installed ICD and the corresponding shared library. The Chrome path
shown here is an example from the measured host.

```bash
swiftshader_icd=/opt/google/chrome/vk_swiftshader_icd.json
test -r "$swiftshader_icd" && \
QT_QPA_PLATFORM=xcb VK_DRIVER_FILES="$swiftshader_icd" \
QTWEBENGINE_CHROMIUM_FLAGS='--use-gl=angle --use-angle=vulkan --disable-gpu-compositing --enable-unsafe-swiftshader --ignore-gpu-blocklist' \
xvfb-run -a python devtools/qt_webgl_preflight.py --expect-renderer SwiftShader
```

Keep the flags scoped to the isolated test command. Check that the preflight
exits successfully and reads a pixel near `[64, 128, 191, 255]`. Record the Qt
version, platform plugin and actual renderer.
When using an explicit ICD, record its source and the driver build. Resolve a
failed preflight at the graphics boundary before diagnosing a panel.

Run your panel smoke test under the same profile. Check a real action through
the host and one complete provider workflow. On shared machines, use a small
fixture, bound numerical threads and WebEngine resources, and run one software
window test at a time. Record the limits, duration and any relevant failure.

Report a defect in the add-on to its provider. Send shared host defects to
[MolSysViewer's issue tracker](https://git.uibcdf.org/MolI/molsysviewer/issues)
with the versions, a minimal panel and its visible result. The panel-lifetime
regression and the software-profile proposal are recorded in
[MolSysViewer #369](https://git.uibcdf.org/MolI/molsysviewer/issues/369) and
[#23](https://git.uibcdf.org/MolI/molsysviewer/issues/23).
