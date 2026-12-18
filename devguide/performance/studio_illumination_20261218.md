# Progressive PNG downloads in Studio

**Phase 1 step 3, December 18, 2026.** [69d4f56e](https://git.uibcdf.org/MolI/molsysviewer/commit/69d4f56ed3e018a68f6dcd9d65bbd85566f12425)
connects the [Python recipe](181l_illumination_api_20261217.md) to
[Studio → Export](../../docs/content/user/viewer/studio.md#downloading-a-view).
Standard remains the default. Selecting Progressive starts at 64 iterations
with denoising. This is a starting value for comparison. Print quality is open.

## What changed

The first detached test failed before rendering. The panel lacked the
figure that Python had already sent to the canvas and HTML.
[One snapshot](../../molsysviewer/viewer/popup_snapshot.py) now supplies
all three. [Workbench checks](../../tests/test_workbench_figure_state.py)
cover old and lit recipes, state and session restore, the generated
Python recipe and independent copies. Changing scale or lighting preserves
the projected background. An ordinary recipe clears prior lighting.

The browser owns these files. [Studio](../../molsysviewer/js/src/managers/studio-png.ts)
checks the renderer's response before inserting the Python-compatible
iTXt record after IHDR. The compressed image bytes stay intact. The
[broker](../../molsysviewer/js/src/managers/studio-image-exports.ts)
correlates interim counts by originating endpoint, request and revision.
Progress never renews the deadline. [Unit tests](../../molsysviewer/js/tests/unit/studio-image-exports.test.ts)
cover timeouts, late replies and missing or inconsistent completion.
Remote worker downloads reject progressive lighting.

## Browser comparison

[Repeat or verify the files](../development_data.md#december-18-studio-lighting)
on Ixtlilton. The [core case](../../molsysviewer/js/tests/e2e/studio-illumination.e2e.ts)
uses real pentalanine with three structures. The optional case opens
the verified original 181L wall. Each run had eight CPUs, a 12 GiB limit
and no swap. Chromium 159.0.8154.58 used SwiftShader and the installed
Mol* 5.13.1. Recorded source runs used the working tree on `908c00bf`
before committing the tested changes. The inner bridges matched frozen
source hashes, including MolSysMT `805061b8` with its recorded version
and native extension. The wall loaded 647 MolSysViewer and 1,218 MolSysMT
modules, pentalanine 646 and 1,230.

Times in seconds from click to browser download event at 520 × 400 and
scale 1. Each row is one ordered sequence. The first download includes
cold work. The four-iteration cases omit denoising to test the switch.
The 64-iteration wall download includes denoising. The final ordinary
download came from the detached panel.

| Scene | First ordinary | Local 64 | Local 4 | Detached 4 | Ordinary again | Peak for run |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Pentalanine | 7.75 | — | 2.78 | 2.17 | 5.88 | 1.4 G |
| 181L wall | 13.03 | 35.48 | 3.57 | 3.45 | 9.60 | 1.6 G |

The original wall clips at the upper edge at this size. Four iterations
leave conspicuous dark speckles on the ribbons. At 64 the grain diminishes
and the shadows around overlapping ribbons remain visible. Against the
ordinary wall, 37,793 of 208,000 pixels changed by more than three levels
in at least one RGB channel at 64. Use the [separate publication view](181l_publication_20261215.md)
for both mouths, the Asp10 O label and the scientific legend.

## Recovery and limits

Both cases passed these checks.

* An oversized request returned `GPU_LIMIT_EXCEEDED`. Withholding the
  float colour-buffer extension produced an explicit unsupported result.
  This simulates missing capability on the tested device.
* Both panels reported completed iterations and cancelled a 256-iteration
  job in progress. Neither cancellation downloaded a file. Retry worked
  on the same canvas and the detached panel's hidden renderer stayed idle.
* Each downloaded PNG passed Pillow verification. The two four-iteration
  files matched byte for byte, as did the first and last ordinary files.
  Only lit files carried the receipt, with `ssgi-ramp-v1` and sample level 4.
  [Offline tests](../../tests/test_181l_lighting.py) independently compare
  decoded RGBA hashes with Chromium and check the native state records.
* Camera, frame, atom and representation counts, drawing buffer,
  animation loop, background and screenshot settings survived capture.
  Python recovered the figure, structure identity, whole representation,
  regions, layers, shapes, sections and annotations.

TypeScript and the focused test type check passed, along with 538 JS
unit tests and 187 scoped Python tests. Two separately hosted Python
cases were deselected. A second Chromium run passed `studio-usability`
in its layout lane, `studio-image-export` and `popup-scene-bootstrap`
in 377.8 seconds. It covered ordinary alpha, popup origin, late replies
and visible retry on a headless page.

These are scoped source checks. The [next comparison](../pre_1_0_rendering_work_plan.md#1-progressive-lighting-for-still-images)
needs a physical GPU at 2400 × 1800 with three backgrounds. Human
interpretation, visible presentation, installed qualification and hosted
CI remain open.
