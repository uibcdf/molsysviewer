---
summary: The first 181L selection loses the WebGL context in headless JupyterLab on ANGLE Vulkan
issue: MolI/molsysviewer#433
status: open
opened: 2026-12-30
closed:
severity: medium
verification: reproduced
area: [jupyter, selection, capture, rendering]
guard: tests/test_jupyter_live_capture.py::test_181l_first_selection_vulkan
normative:
blocked_by: []
supersedes: []
---

# First 181L selection and WebGL loss

[Forgejo #433](https://git.uibcdf.org/MolI/molsysviewer/issues/433)
tracks the first selection on the headless RTX 2080 Ti on Ixtlilton.
A live canvas should keep the marked atom and satisfy a capture on
the same endpoint. The observed selection produced a marked draw,
then the context was lost before the capture completed.

## Evidence

The [P5 selection study](../performance/selection_section_20261229.md)
measured the combined interval. The driver at `8a76d987` now observes
the incoming command, its application, the first completed Mol* draw
with the requested atom and a selection marker, and the corresponding
capture reply. It neither requests an extra frame nor changes the
selection. The page and kernel use separate monotonic clocks.
A draw callback does not establish physical presentation.

Three independent llvmpipe sessions with OpenCASTp, an initial warm
capture and a held worker produced these medians in milliseconds.

| Interval | First atom 1 | Second atom 0 |
| --- | ---: | ---: |
| Python selection call | 19.235 | 11.632 |
| Browser receipt through application | 3.8 | 1.6 |
| Applied through first marked draw | 1021.0 | 21.5 |
| Applied through receipt of capture request | 13.6 | 15.7 |
| Capture draw through outgoing reply | 1.8 | 0.7 |
| Kernel wait for reply | 1026.443 | 50.240 |

In all six selections the first marked draw was also the capture
draw. The request arrived before that draw. The main delay on
software was between applying the first selection and drawing it.
The captured reply itself took less than 3 ms to send after the draw.
The [shared receipt](../development_data.md#december-30-first-mark)
holds the original per-run times and verified native selections.

Six headless Vulkan controls gave the following outcomes. All logged
a program linkage warning and `GL_CONTEXT_LOST_KHR`. The GPU process
was observed on the dedicated device within each service. All tests
released their owned processes.

| Control | Observation |
| --- | --- |
| Selection clock | Marked draw 135.1 ms after application. Request followed 15.6 ms later. Lost context with no reply. |
| Original driver | The first native surface check found an inactive surface. |
| Program inspection | Two compute programs returned false link status, including a marking variant with SSAO. Capture timed out. |
| Occlusion disabled | First capture after selection timed out. |
| 181L without OpenCASTp | First capture after selection timed out. |
| Regression guard | Marked draw 137.6 ms after application. Request followed 26.9 ms later. Lost context and capture timeout. |

The program inspection sampled link status at the first location
lookup. It returned empty logs. The first browser warning named
`getAttribLocation` on an unlinked program. These observations
leave the cause and the responsible layer open. Disabling occlusion
did not prevent the failure. The uninstrumented run and the bare
181L case reproduce it independently of the timing hooks and add-on.

The first observer threw from the outgoing message callback. The
final observer records the outcome and checks it after the native
send. A setup error in the bare driver led to an aborted launch.
The corrected notebook was compiled before running the bare test.
The software timing pilot predates the final reply checks.
These attempts are excluded from the reported observations.

## Minimal reproduction

The [December 30 receipt](../development_data.md#december-30-minimal-marking-case)
covers two independent reductions. In a notebook without OpenCASTp,
selecting one atom in the complete 181L scene lost the context
21 ms after the first marked draw. The same happened with a single
atom extracted from the in-memory MolSys. That scene had one
render object. Neither case requested a second capture. Starting
without a warm capture reproduced the loss for both sizes. With
no selection, the complete scene retained its context. With
material colouring, the single selected atom retained its context.

The [minimal native entry](../../molsysviewer/js/tests/perf/first-mark-native.ts)
and [browser driver](../../molsysviewer/js/tests/perf/first-mark-native.mjs)
at `1e65816a` use an unmodified Mol* 5.13.1 package. The browser
receives a single synthetic carbon in a spacefill representation.
The probe uses neither MolSysViewer nor Jupyter. The browser
selected the atom and reported a marked draw in both modes.
With the marking pass, the WebGL loss event followed 8.2 ms later.
With material colouring the context survived the 1.5 s observation
period. The driver writes the evidence before failing the guard.
The marker buffer and draw callback establish the marking attempt.
They do not establish pixel equivalence of the two styles.

| Diagnostic change in a fresh native scene | Context lost |
| --- | --- |
| Original marking pass | Yes |
| SMAA, FXAA or antialiasing off | Yes in each case |
| Chromium Vulkan feature disabled, ANGLE Vulkan retained | Yes |
| Skip the layer update | No |
| Keep the mask, omit edge and overlay rendering and composition | Yes |
| Omit only `renderMarkingMask` | No |
| Omit depth rendering or pass no depth texture to the mask | Yes |
| Disable the depth pass through native settings | Yes |
| Use a mesh instead of the sphere impostor | Yes |

The controls isolate the triggering path to the mask draw in
`MarkingPass.updateLayer`. They do not identify a faulty shader
or driver. The trace saw a marking draw before the edge, overlay
and compositing calls. All reported a live context on entry.
The context event arrived asynchronously. The mask-only control
lost the context without the later linkage warnings, so those
warnings alone cannot explain the initial failure. The diagnostic
omissions change the image and stay outside the product.

### Run the one-atom guard

Use the same [headless device settings](../performance/vulkan_tabs_20261229.md#replay)
and the verified PCI probe. From the checkout, use the installed
npm dependencies and a fresh scratch directory `W`. The builder
verifies the source hashes of all 1,034 native modules. The driver
requires the actual ANGLE Vulkan renderer on the RTX 2080 Ti.
Check the browser GPU process against the service and PCI device.
The expected failure on this host is `Marking pass lost its context`.

```bash
node molsysviewer/js/scripts/build-molstar-probe.mjs \
    molsysviewer/js/tests/perf/first-mark-native.ts \
    "$PWD/molsysviewer/js/node_modules/molstar" "$W/probe.js" 5.13.1 iife Native
node molsysviewer/js/tests/perf/first-mark-native.mjs "$W/probe.js" "$W/result.json"
```

Use the single atom to inspect the framebuffer, shader and draw
state inside `renderMarkingMask`. Check the actual context event
and retain the material control. An eventual correction must also
pass the Jupyter guard with the intended visual effect.

## Reproduction and acceptance

Use the [isolated P5 environment](../performance/wide_queries_20261229.md#replay)
with MolSysMT `9c862563`, Recorda `90017534`, PyUnitWizard 0.29.7
and OpenCASTp `36f73891`. Use the MolSysViewer driver above and the
runtime of `b4241250`. Match `inputs.json` against the imported files.
The [P6 Vulkan setup](../performance/vulkan_tabs_20261229.md#replay)
provides the device selector and resource limits. Use Chrome
159.0.8154.58, a fresh scratch directory and one browser at a time.
The monitor was disconnected. Retain the physical presentation
check separately.

```bash
export MOLSYSVIEWER_JUPYTER_TEST=1 MOLSYSVIEWER_ADDON_VULKAN=1
python -B -m pytest --receptor=llm tests/test_jupyter_live_capture.py::test_181l_first_selection_vulkan
```

The guard currently fails on the first capture. A successful run
must keep the Vulkan renderer and context, observe both requested
atoms on frame zero, match both replies and dispose all controllers.
Compare the original 181L and the case without the add-on. Keep
the selected atom, camera, marker appearance and reply identity
through a first selection and a repeated selection. Track context
loss separately from ordinary request latency. The minimal native
guard above reproduces the loss outside the notebook.

For the software baseline use the [P5 replay](../performance/selection_section_20261229.md#repeat)
with `MOLSYSVIEWER_ADDON_REVERSE=1`, `MOLSYSVIEWER_ADDON_WARM=1`,
`MOLSYSVIEWER_ADDON_ACTIVE=0` and `MOLSYSVIEWER_ADDON_VULKAN=0`.
Use the existing `addon-timing` profile in three fresh kernels.
The focused tests passed 159 cases, skipped four and deselected six.
The failing GPU guard was run separately. Hosted CI is pending.
