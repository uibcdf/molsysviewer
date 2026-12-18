# Progressive lighting in Python on the 181L controls

**Phase 1 step 2 done, December 17, 2026.** [96469495](https://git.uibcdf.org/MolI/molsysviewer/commit/96469495629fffe3d78e10b3e30619db1b52c6d4)
adds opt-in screen-space global illumination (SSGI) for Python stills.
All 57 browser PNGs in 19 controlled triplets matched the
[experiment at 011cdcce](181l_lighting_20261217.md) by SHA-256 on the
same renderer. The [shared data](../development_data.md#december-17-python-illumination)
and [offline checks](../../tests/test_181l_lighting.py) preserve the comparison.
Studio controls and print-size evaluation remain open.

## What the PNG confirms

Use the [notebook example](../../docs/content/user/cookbook/figure_export_workbench.md#try-progressive-lighting-in-python)
or pass the same `illumination` dictionary to [image or figure](../../molsysviewer/exports.py).
Use [FigureSpec](../../molsysviewer/figures.py) for variants and bundles.
Keep this recipe separate from the scientific observation. Omitting
the option on an ordinary recipe leaves the message and image unchanged.

The [renderer](../../molsysviewer/js/src/managers/viewport-image-renderer.ts)
uses the existing image reservation and task for both lit routes.
It waits for image assets and obtains the image pass for the last
time before [applying the settings](../../molsysviewer/js/src/plugin/image-illumination.ts).
The task counts the initial native budget and each subsequent completed
iteration, throttles progress notifications and restores the previous
settings in a finally block. It rejects interruptions, an ordinary
fallback, a changed pass, context loss or missing progress. No provider
code changes are required. The [compatibility guard](../molstar_compatibility.md#build-inventory)
checks four native inputs against the installed npm Mol* 5.13.1. The
upstream tag was `v5.13.1` at `a4e9cc79`. The separate source checkout
on master at `3e4c9b42` supplied no runtime files.

[Python](../../molsysviewer/_private/image_illumination.py) checks the
renderer response against the normalized request before
[writing the PNG](../../molsysviewer/_private/png.py). The JSON iTXt
field `MolSysViewer illumination` records both. For example, a request
for four iterations with denoising can produce this result.

```json
{
  "requested": {"mode": "ssgi", "iterations": 4, "denoise": true},
  "actual": {"mode": "ssgi", "iterations": 4, "denoise": true, "sample_level": 4, "schedule": "ssgi-ramp-v1"}
}
```

The schedule uses one ray per pixel and iteration. The step budget
increases from 16 to 32 by one per iteration. Refinements then increase
from one to four. Setting the native target rate to zero excludes timing
from these decisions. The iteration budget is a power of two from 4 to
256. Only the adapter converts that count to the Mol* exponent.
The sampling level controls native camera jitter during illumination.
The raw browser PNGs use level 2. The Python tests retained the helper's
level 4. Compare like settings on one renderer. The receipt describes
the render. For scientific recovery keep the observation and MSV too.

## Scientific and visual controls

The [probe](../../molsysviewer/js/tests/perf/surface-lighting.ts) uses
the original wall, solid, wireframe and two-level views at 320 × 240.
It observes real Mol* draws. Only the two historical adaptive controls
override the requested illumination on entry to the native read. The
controlled runs use the production option. On each route an ordinary
capture brackets the lit one with a second ordinary capture. The
1,441-atom model, frame zero, live camera, draw pose and interactive
lighting remain fixed. The wall click still yields 53 atoms, with two
mouth clips. The fill clicks return shapes with zero picked atoms.
The label still identifies atom 82. These archived views crop the
protein at the top. Keep the [publication camera and structural cut](181l_publication_20261215.md)
independent for the print comparison.

The four-iteration preview shows dark speckles across the green ribbons.
They remain visible at 16 iterations. The central helix looks smoother
at 64 and 256. On the wall in EGL,
13,981 pixels changed by more than three levels in at least one RGB
channel. At 64 iterations 2,114 pixels still differed by that criterion
from the 256-iteration control. A darker cavity edge alone cannot establish
a molecular boundary. Use the saved geometry to check it.

Each renderer also stopped a 64-iteration task after the second native
iteration with denoising off. A separate negative control temporarily
withheld the required float colour buffer extension. Both cases produced
zero completion records. The second returned `SSGI_UNSUPPORTED`. The next
ordinary PNG, camera, frame and pass settings matched the originals.

## Wall timings

Chrome 159.0.8154.58 ran one benchmark at a time on Ixtlilton with four
CPUs of quota on cores 0–7, 12 GiB memory and zero swap. EGL used the
RTX 2080 Ti at PCI 03:00.0 with driver 580.196.07 and an empty NVIDIA cache.
The measurements include image readback and encoding within the renderer.
They are single observations in execution order within each backend.

| Backend and route | Iterations | Ordinary (ms) | SSGI (ms) | Restored (ms) |
| --- | ---: | ---: | ---: | ---: |
| SwiftShader, no caller signal | 4 | 6477.4 | 5087.2 | 3013.4 |
| SwiftShader, signal | 4 | 3384.8 | 4731.4 | 2974.1 |
| EGL, no caller signal | 4 | 59.2 | 59.1 | 48.5 |
| EGL, signal | 4 | 39.9 | 50.1 | 42.4 |
| EGL, signal | 16 | 40.9 | 1628.6 | 45.6 |
| EGL, signal | 64 | 50.6 | 803.3 | 31.8 |
| EGL, signal | 256 | 37.3 | 509.8 | 21.1 |

The two adaptive EGL controls ran first. The long gaps in the next
16-iteration image began when the budget reached 20 steps for the first
time. At 64 iterations the four gaps of 124–154 ms coincided with the
first uses of 32 steps and refinements 1–4. Mol* implements those
choices as shader defines. At 256 iterations the longest gap was 12.4 ms.
The waiting times are consistent with first use of shader variants.
They do not isolate compiler time. Compare cold and repeated requests
separately before predicting a duration in Studio.

## Python and recovery

The [headless tests](../../tests/test_headless_export_resources.py)
exercise an offscreen Qt timeout, a lit capture, ordinary recovery and
a figure bundle opened in a different process. Each hidden page had
scheduled deletion after its private event loop exited. One page still
existed after each successful request. Delivering the deferred deletion
only to the owned page left zero pending views and removed the profile
shutdown warning. The offscreen Qt 181L control used software rendering.
Both ordinary PNGs had SHA-256 prefix `6524db5c` and the lit PNG
`844d9fb1`. Qt logged unavailable platform OpenGL and Vulkan contexts
and fell back to software. The read-only package test used a disposable
Python Playwright 1.57.0 client with system Chrome 159. It also checked
a transparent lit PNG with denoising off.

The [live Jupyter scenario](../../tests/_jupyter_png.mjs) uses a
different scene at frame 2. It checks a 160 × 120 lit capture, an
ordinary retry, 30 delayed replies delivered during retries, an
independent viewer and a two-frame Movie sharing the canvas. The
[request tests](../../tests/test_image_export_request.py) also exercise
an older frontend with no confirmation and invalid replies. The
existing destination survives every rejected reply. The retained live
check ran on cores 10–15 with four CPUs of quota while the Studio
regression ran on cores 0–7. Use this run for functional checks only.

## Local checks

In `MolI_dev@3.14`, 247 Python checks passed across PNG requests,
recipes, camera intent, Movie ownership, 181L geometry and scientific
recovery including TcTIM. That selection excluded two live markers.
The separate live Jupyter control passed, as did four headless resource
tests and 85 compatibility and build checks. Strict TypeScript checks
covered the runtime, the probe and the changed frontend request tests.
All 535 JS unit tests passed. The saved data passed nine offline checks
alongside 455 documentation and reporting checks. A separate source
reconstruction reproduced the probe and harness hashes with the two
runtime JSON manifests included.

Five selected core browser suites passed together on Chrome 159 with
eight CPUs. These covered `studio-live-capture`, `studio-image-export`,
`moving-capture-lifecycle`, `widget-seam` and `export-replay`. The
sixth suite, `movie-export`, stopped at the Python dependency check
because the development environment lacked the optional Movie encoder.
Running that suite alone with a disposable imageio-ffmpeg 0.6.0 import
directory passed in 88.1 s. FFmpeg 7.0.2-static matched the
[previous binary](181l_interaction_20261215.md#software-checks-on-eight-cpus)
with SHA-256 prefix `e7e7fb30477f`. The check decoded four frames at
1280 × 720 with the embedded recipe and the original 15 s frame deadline.
These are ordinary Studio and Movie regression checks.

## Remaining work

Implement [the Studio panel](../pre_1_0_rendering_work_plan.md#1-progressive-lighting-for-still-images)
using the same option and completion checks. The Python guard currently
prevents sending a lit figure spec to a panel that cannot preserve it.
Retain the check until state, replay and downloaded PNGs carry the
setting. Check both [local downloads](../../molsysviewer/js/src/managers/viewport-image-downloads.ts)
and [detached requests](../../molsysviewer/js/src/managers/studio-image-exports.ts).
The browser owns the download in both cases. The Python PNG writer
cannot add the receipt to those files. Round-trip preset, scale,
background and illumination through the [panel actions](../../molsysviewer/viewer/panel_actions/viewport.py),
[saved state](../../molsysviewer/viewer/state.py) and
[copied Python recipe](../../molsysviewer/figures.py).
Review 2400 × 1800 exports separately. Physical display
validation, hosted CI and installed-artifact qualification remain open.
