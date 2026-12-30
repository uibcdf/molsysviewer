---
summary: Sampling marking depth before the conditional preserves the WebGL context on the first 181L selection
issue: MolI/molsysviewer#433
status: resolved
opened: 2026-12-30
closed: 2026-12-30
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

## Resolution

MolSysViewer `00050869` moves the depth lookup before
`uMarkingDepthTest` inside the mask branch of
[the Mol* 5.13.1 adapter](../../molsysviewer/js/scripts/molstar/marking-depth.mjs).
The comparison still runs only when requested. Mol* binds
`emptyDepthTexture` when no depth target is supplied. The build
checks [six native inputs](../../molsysviewer/js/scripts/reviewed-marking-depth.json)
and the exact shader anchor. The change applies to the runtime and
both test bundles. The installed npm package retains its original bytes.

The [diagnostic receipt](../development_data.md#december-30-marking-depth)
records 32 trials with fresh browsers. The observer intercepted the
instanced draw used by Mol* inside `renderMarkingMask`. It found a
linked program, a complete framebuffer, a bound vertex array and
no WebGL error before `drawArraysInstanced(4, 0, 6, 1)`. All four
samplers were bound to textures distinct from the colour target.
The call returned `INVALID_OPERATION` and the context loss event
followed. The mesh failed on `drawElementsInstanced` with two
samplers. Chromium reported `createPipeline` in ANGLE Vulkan,
internal error −13, then restarted its graphics process.

Suppressing the draw or drawing zero vertices preserved the context.
Empty scissor, disabled colour or depth writes, rasterizer discard
and a preceding finish all reproduced the loss. A constant fragment
shader survived. A constant vertex shader failed. Removing the
depth read survived. Changing its coordinates, using explicit LOD
or fetching a texel inside the condition still failed. Moving
the same lookup before the condition survived between two failing
original controls. This localizes the trigger on this host. The
underlying compiler or driver cause remains open.

With the build adapter, six 800 × 600 RGBA captures on llvmpipe
matched the original byte for byte. The two-atom scene held the
camera fixed through selection and clearing. On the RTX, the rear
atom changed 1,656 pixels, the front atom 25,496 and the rear atom
with depth testing disabled 12,395. The two rear captures differed
in 11,479 pixels. Clearing restored the initial image both times.

The Jupyter guard and three independent repetitions passed on
headless Vulkan. Each verified both marked atoms in order, frame
zero, both capture replies, the same 17 cavities, cancellation,
removal and zero subscriptions after close. One repetition ran
with an active worker. The four first marked draws took 181.7,
54.2, 57.1 and 63.9 ms from application. These are observations
with a warm capture, separate from the software baseline below.
The physical display was disconnected.

Two additional 181L notebooks without OpenCASTp captured frame
zero before and after selecting atom 1, verified the native marker
and disposed the controllers. Both reported the RTX renderer.
The first service saw its graphics process but sampled no positive
utilization. A shorter sampling interval caught two positive samples
on the repeat. All six notebooks finished without surviving processes.

The extended guard also compares the full Mol* camera snapshot
after the warm capture with the snapshots after both selections.
Two fresh runs matched across all three observations and closed
cleanly. The first sampled the GPU process between draws. The
repeat captured three positive samples. Use `camera.json` for
these two runs and their driver hashes.

## Original evidence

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

This upstream control uses the unmodified provider. For the
corrected runtime use the Jupyter guard below and the two-atom
pixel control in the [receipt](../development_data.md#december-30-marking-depth).

## Reproduction and acceptance

Use the [isolated P5 environment](../performance/wide_queries_20261229.md#replay)
with MolSysMT `9c862563`, Recorda `90017534`, PyUnitWizard 0.29.7
and OpenCASTp `36f73891`. Use the runtime from `00050869` and
the extended guard. Match the new `inputs.json` against the
imported files and runtime, and `camera.json` against the drivers.
The original failure used the runtime of `b4241250`.
The [P6 Vulkan setup](../performance/vulkan_tabs_20261229.md#replay)
provides the device selector and resource limits. Use Chrome
159.0.8154.58, a fresh scratch directory and one browser at a time.
The monitor was disconnected. Retain the physical presentation
check separately.

```bash
export MOLSYSVIEWER_JUPYTER_TEST=1 MOLSYSVIEWER_ADDON_VULKAN=1
python -B -m pytest --receptor=llm tests/test_jupyter_live_capture.py::test_181l_first_selection_vulkan
```

The original guard failed on the first capture. A successful run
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
The original focused tests passed 159 cases, skipped four and
deselected six. The corrected build passed 164 with two skipped
and six deselected. The separate GPU guard passed. The 32 selected
JavaScript tests and both browser suites for scene contracts and
selection passed. Hosted CI remains pending.
