# Interaction and live capture in rendering phase 0b

Companion to the [181L figure comparison](181l_publication_20261215.md).
These are development checks on Ixtlilton with the same Python, npm,
Chrome and GPU inputs. They leave the public API and rendering defaults
unchanged. The [shared inventory](../development_data.md#december-15-publication-view)
locates the raw measurements.

## Reproduce on a physical GPU

Use the [measurement environment](181l_publication_20261215.md#reproduce-the-measurements)
and separate fresh output directories. The [review driver](../../devtools/benchmarks/rendering_181l_review.py)
requires an explicit hardware match. It rebuilds the test harness. The
gallery uses the local MolSysMT copy of `181l.bcif.gz`, whose compressed
SHA-256 starts with `d6390fe642fa`. Both its ordered atom table and the
coordinate hash agree with those of the archived OpenCASTp scene.

```bash
data=/fast_data_2/MolI/molsysviewer/local_data
for case in hover hover60 gallery reopen reopen-gc reopen-stages polling tctim; do
    python -B devtools/benchmarks/rendering_181l_review.py "$case" "$data" "$PWD/$case" --gpu "GeForce RTX 2080 Ti"
done
```

## Wall highlight

The [browser probe](../../molsysviewer/js/tests/perf/181l-review.mjs) finds a
real hit on the publication wall at pixel (949, 520) of the 1920 × 1080
canvas and alternates it with an empty point. Timing starts on the browser
pointer move. The first interval ends at Mol* hover on the wall representation.
The second ends on the first completed draw with a positive marker average.
The last includes a synchronous 41 × 41 pixel readback at the hit. It
requires a colour difference above 16 levels in at least ten pixels
relative to the cleared draw. The initial series changed at least 559.
The drawing-buffer check is deliberately after the draw timestamp.
Readback incurs synchronization cost. No compositor, monitor or input
hardware timestamp was available.

Three independent launches each contribute 100 measured hovers after
warm-up and a clear between hits. Each cell lists p95 in ms per launch.

| Mol* interaction polling | Pointer to hover | Pointer to marked draw | Pointer through pixel read |
| --- | --- | --- | --- |
| Default | 17.8 / 50.8 / 50.7 | 35.9 / 68.7 / 68.7 | 41.1 / 73.9 / 73.8 |
| 60 Hz | 17.7 / 17.7 / 17.7 | 35.9 / 35.8 / 35.7 | 41.4 / 41.3 / 40.9 |
| Default after tooltip fix | 17.5 / 17.5 / 17.8 | 35.4 / 35.4 / 35.7 | 40.7 / 40.9 / 41.2 |

The median marked draw was 35.3 ms in the three initial default launches. The
per-sample interval from resolved native hit to marked draw had p95
18.2, 18.1 and 18.3 ms. The extra tail already appears before the
hover event. Zero, eleven and eleven of the 100 pointer moves per
launch took over 35 ms just to resolve. The full input-to-draw path
therefore had p95 above 50 ms in two of three launches. The narrower resolved-hit-to-draw
interval stayed within 50 ms in all three launches. In the installed
Mol* 5.13.1 `mol-canvas3d/helper/interaction-events.js`, the helper checks
for completed async pick data on each tick and gates move handling on
elapsed time strictly greater than `1000 / maxFps`. The default is 30.
The `hover60` experiment changes only that setting inside the probe.
The initial default series preceded the explicit rate field in the probe.
The 60 Hz series records the applied rate. Its resolved-hit-to-draw p95
was 18.3, 18.2 and 18.1 ms. Six of 300 moves took over 50 ms to reach the
marked draw, down from 26. Every hit changed at least 559 pixels in both
series. A fresh default series with the tooltip fix produced just seven
moves over 50 ms out of 300 and resolved-hit-to-draw p95 of 17.9, 18.0
and 18.2 ms. This test mounts only once per browser. The change in the
tail cannot be attributed to disposal, and 60 Hz has no demonstrated
advantage over the new default series. The [interleaved trials](#paired-polling-on-181l-and-tctim) below
measure the cost of both settings in motion.

The Python telemetry deduplication in MolSysViewer comes after native
interaction. A readback in headless EGL cannot certify the visible 50 ms
target.

### Paired polling on 181L and TcTIM

The [paired experiment](../../molsysviewer/js/tests/perf/interaction-polling.mjs)
uses the publication scene and the [TcTIM interface](#tctim-interface).
Run `polling` twice into different directories. Each series starts
four independent browsers and reverses the scene order on alternate
launches. Each page tries both rates, with 30 first on launches 1 and
4. A move over the centre and back precedes 30 warm-up frames.
Measure 240 idle animation frames and then four horizontal traversals
at y = 520, between x = 480 and 1440. All 240 pointer moves per trial
reached the page. Verify the applied rate, camera, frame and model
identity. The two input receipts are byte-identical.

Reported values are medians of four launches in each series, shown
as first / repeat. CPU is the sum of Chrome process CPU seconds divided
by the elapsed measurement window, expressed as a percentage of one
logical CPU. Motion lasted about 4.1 seconds. Counts are per window.
A hit is a nonempty representation hover. Several events can hit the
same representation. A draw is the native `didDraw` notification.

| Scene | maxFps | Idle CPU % | Moving CPU % | Hover events | Hits | Draws in motion |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 181L | 30 | 5.75 / 8.25 | 72.39 / 65.43 | 91 / 90 | 63 / 63.5 | 119 / 121.5 |
| 181L | 60 | 5.62 / 5.86 | 72.25 / 71.13 | 155.5 / 154.5 | 109 / 108 | 122 / 124 |
| TcTIM | 30 | 5.38 / 5.75 | 56.18 / 58.39 | 91.5 / 89.5 | 50 / 49.5 | 137 / 137 |
| TcTIM | 60 | 5.88 / 5.62 | 62.02 / 62.82 | 153.5 / 154.5 | 82.5 / 84 | 150.5 / 155 |

**Keep the default at 30.** More hovers did not establish a shorter
time to visible feedback. On TcTIM the median CPU increase was 10.4%
and then 7.6%. Seven of eight paired launches used more CPU at 60.
The proposed 10% investigation threshold was crossed only once.
On 181L the changes were −0.2% and +8.7%. Trial order matters, especially
at idle. All idle windows had zero moves, hovers and draws. Only four
of 64 windows had three valid process-matched NVIDIA SM utilization
samples after discarding the initial report. Keep the incomplete data
as null. GPU cost and physical presentation remain open. Before any
rate change, measure both together with the latency of correctly
highlighted atoms in motion.

### Memory boundaries

The five stages are a blank page, the mounted scene, active highlighting,
an allocated 800 × 600 image inside the native task and controller disposal.
They run outside the timed series. A browser CDP session identifies the
processes. The NVIDIA samples retain only graphics processes belonging to
that launch. Missing process accounting is stored as null. Neither these
snapshots nor the logical WebGL counts measure the exact allocation peak.

| Default wall, medians | Idle | Loaded | Highlight | Image | Disposed |
| --- | ---: | ---: | ---: | ---: | ---: |
| Sum of RSS in MiB | 955 | 1,347 | 1,367 | 1,386 | 1,249 |
| NVIDIA GPU 0 framebuffer in reported MB | 37 | 686 | 782 | 852 | 340 |

### Thirty new controllers in the same host

Recover the checked MSV in Python once. On a single page create a new
controller in the same element for each replay. Apply every message,
wait for the camera and scene, export the publication PNG, dispose the
controller and clear the host. Sample after two animation frames.
This tests browser lifetime. [Independent MSV recovery](181l_publication_20261215.md#read-the-figure)
and the [kernel retry loop](#live-jupyter-capture) are separate checks.
The cycle guard pins the decoded RGBA digest to the exact EGL publication
on this configuration. Compare other drivers using their own baseline.

The diagnostic `reopen-gc` repeats the series separately with CDP garbage
collection after disposal. Weak references track every retired controller,
plugin and native canvas. Before the fix all three went away but the DOM
grew from 32 nodes and 16 listeners after cycle 1 to 61 and 45 after
cycle 30. The host began with 15 listeners. Two empty controllers, two
loaded scenes and two exports on a reused host reproduced one additional
`mousemove` listener each. Every retained registration on that host
originated in [HoverTooltip](../../molsysviewer/js/src/ui/hover-tooltip.ts).

The [regression test](../../molsysviewer/js/tests/e2e/endpoint-lifecycle.e2e.ts)
failed before the fix. A retired tooltip remained attached and moved
after its owner closed. In [88b918e6](https://git.uibcdf.org/MolI/molsysviewer/commit/88b918e61183f4779aa80067b6a3917bf6771aa5)
the controller disposes the tooltip and releases its Mol* subscription.
The same test passed. The six-step probe ended with 15 listeners. All 30
collected replays now have 31 nodes, 15 listeners and zero surviving
tracked objects. Backing storage stayed constant within each series.
V8 used 31.9 MiB at cycle 10 and 32.7 MiB at cycle 30 on both versions.

The first ordinary run after the fix completed 30 browser cycles but
failed the subsequent exact RGBA check at cycle 11. The temporary directory
was already gone at diagnosis. The discrepancy's extent and cause are
unknown. Keep this run failed. The driver now retains divergent images
and all cycle hashes in a separate `failed-181l-*` directory beside the
requested output. It exits with an error without publishing a result.
Compare any recurrence against the original `publication-egl` and
`no-legend.png` before attributing it to molecular drawing or composition.

The [diagnostic change](https://git.uibcdf.org/MolI/molsysviewer/commit/7e55665eb52df897eee51e09e96f43f30028653b)
leaves the pixel criterion unchanged. The next ordinary trial matched
all 30 RGBA digests. The two earlier series and the collected series
after the fix also matched all 30 each. Logical WebGL bytes at capture
were constant within each series. The following are individual samples
after disposal with a single open page.

| Service | Sum of RSS in MiB at 1 / 10 / 20 / 30 | GPU framebuffer MB at 1 / 10 / 20 / 30 |
| --- | --- | --- |
| Original | 1261 / 1425 / 1477 / 1501 | 372 / 363 / 382 / 376 |
| Original with collection | 1070 / 1109 / 1113 / 1133 | 326 / 356 / 371 / 370 |
| Fixed, ordinary retry | 1245 / 1408 / 1399 / 1448 | 343 / 368 / 390 / 381 |
| Fixed with collection | 1073 / 1108 / 1125 / 1131 | 326 / 357 / 368 / 372 |

The listener count demonstrates the specific fix. It does not explain
all retained memory. RSS generally rises after warm-up in both ordinary
runs. Collecting the heap reduces that rise. The GPU process retains
memory after all tracked canvases are gone. Separate renderer RSS and
GPU process caches over longer runs before attributing the residual.

### Locating a divergent PNG

One more ordinary series, `reopen-confirmation`, matched 30 of 30
full images. In [86d3195c](https://git.uibcdf.org/MolI/molsysviewer/commit/86d3195cc8c5780b9698da1cf0049e08a1f6d0ea)
`reopen-stages` also retains the native image from the same pass before
composition. It checks three decoded RGBA digests per cycle. All 30
cycles agreed at all three boundaries. The first verified native image
from this series supplied the new control (`3d0c367e0f12`). The
existing labelled and final images (`3683c37fb3fc`, `982e20a9b2f3`)
remain independently pinned. The extra diagnostic consumes memory
and must be kept separate from ordinary timings.

On a mismatch inspect `first_difference` in `failed.json` and compare
the native pass, the labels and the key in order. Keep the failed
images, inputs and a complete matching cycle when available. The
[tests](../../tests/test_rendering_181l.py) cover a single changed
channel value and an unreadable image, as well as later-stage
changes. No new series recovers the lost pixels from cycle 11.

## Live Jupyter capture

Run on a provisioned checkout with the built runtime, Playwright,
JupyterLab and the active development kernel.

```bash
MOLSYSVIEWER_JUPYTER_TEST=1 PYTHONPATH="$PWD" python -B -m pytest --receptor=llm \
  tests/test_image_export_request.py::test_live_jupyter_png_cancellation_and_recovery
```

[17987d24](https://git.uibcdf.org/MolI/molsysviewer/commit/17987d24022f091dd71452b3f5bcc8c318c6ba87)
exercises two mounted widgets on a single kernel. The kernel verified six
module paths and fingerprints at entry and exit. The run used the runtime before the tooltip fix and took
196.5 s inside the guard. Its 19 tracked processes left no survivors or
cleanup errors. The new evidence is scoped to this checkout.

* The two simultaneous 160 × 120 controls returned distinct decoded
  digests. Dialanine repeated while the other view had a genuine PNG
  reply held in the browser and again after all work.
* Pentalanine stayed on local frame 2 with the same camera. Each of
  30 dark captures was cancelled after rendering, leaving existing bytes
  intact. The old reply was delivered immediately before the new light
  reply. Every retry matched the light control. All 60 request identifiers
  and all 60 revisions were distinct. The shared receipt hashes identifiers
  and omits notebook content and credentials.
* On that same canvas, Movie held the first native image inside the task.
  A new kernel execution confirmed that the job was still running and no
  partial ZIP or progress had appeared. The detached Studio panel refused
  a second capture without starting another pass or downloading anything.
  Releasing the first pass produced two ordered progress records and two
  decodable ZIP frames at 160 × 120. The panel stayed visible and enabled
  with the earlier busy message. A retry through the button downloaded
  one image at 1008 × 480 in 31.6 s. All three native passes agreed on
  endpoint, frame and pose.
* The first attempt failed at Playwright's default 30 s download wait.
  The probe now observes the click and download together with a 120 s
  download bound and allows 360 s for the combined browser profile.
  No request or product deadline changed.

The [Python controls](../../tests/test_image_export_request.py) separately
inject invalid bytes and crossed replies, preserve previous files and
check that retries clear ownership. [Movie tests](../../tests/test_movie_async_ownership.py)
exercise a PNG deadline during contention. The [camera control](../../tests/test_camera_intent_revision.py)
delivers a retired reply before and after the correct one. Keep these
fault injections distinct from the live browser observations.

## TcTIM interface

The [cookbook](../../docs/content/user/cookbook/tctim_interface_figure.py)
uses the MolSysMT copy of 1TCD. Its compressed BCIF digest starts
`6f15f9412a97`. Recompute the 103 interchain Cα contacts at or below
8 Å without periodic boundaries. Save and reload the session. Verify
the report, distance calculation, 34 participating residues on each
chain, ordered atom table and coordinates for all 3,983 atoms on frame
zero. At the applied draw, check all source indices and coordinates in
Mol* to 0.0001 Å, and the requested eye, target and up to 0.00001 per
component. The [probe](../../molsysviewer/js/tests/perf/tctim-orbit.mjs)
uses three Chrome processes, a 1920 × 1080 drawing buffer and DPR 1.

Each native pick projects a reported Cα onto the canvas, starting
with the nearest on each chain. It must return the same source index.
All three launches hit A His96 (701) and B Thr76 (2460) on the first
attempt. The first search took 255.3, 71.2 and 67.9 ms. The second took
0.7–0.8 ms. This includes projection and identification, without a
pointer event. Independent reloading of the retained MSV and geometric
recalculation also passed. The negative controls exchange chain
membership, remove an orbit step and reduce sampling.

| Stage | Result |
| --- | --- |
| Read and parse the prepared local JSON | Medians 1.9 and 15.3 ms |
| Mount, wait for draw and check coordinates | Median 3,149.6 ms |
| File read through both confirmed picks | Median 3,261.7 ms |
| Native image export at 900 × 600 | Median 247.0 ms, same decoded RGBA on all three runs |
| Y orbit after 10 warm-up steps | 100 intervals per launch, p95 16.9 / 16.9 / 16.8 ms |

Each interval ends on a confirmed application draw. All three missed
the proposed 16.7 ms target. The initial clock starts after Python has
prepared the session and Chrome has loaded the harness. It excludes
BCIF conversion and MSV recovery. The pick and orbit preserve the same
structure and camera path. Process RSS across Chrome reached a sampled
1,226 MiB. GPU framebuffer samples rose from 37 MB to 554 after picking
and 659 after export. After disposal they were 214–218 MB. The separate
[peak trace and long reuse test](tctim_cadence_20261216.md) on the
second GPU now cover 30 cycles.

The gray cartoon and orange and blue Cα spheres are visible in the
native image. Parts of the interface are occluded by the foreground
cartoon. Do not count contacts from the image. For inspection use the
MSV and saved report. This PNG is a benchmark of the native image pass,
without the cookbook's embedded evidence. Its settings were current
appearance, opaque background, SMAA, sample level 4, occlusion reuse
off and illumination off. Tests reapply the cookbook's central colour
check and compare the entire RGBA array.

## Default openings and a matched export

[The gallery](../../molsysviewer/js/tests/perf/181l-gallery.mjs) loads the
local BCIF into the installed standalone Mol* 5.13.1 viewer and the
validated MolSysMT payload from that file into MolSysViewer. Network
requests are blocked. Inspect `gallery/{molsysviewer,molstar}-{1920,600}.png`
beside the [composed figure](181l_publication_20261215.md). The openings
retain the native controls and initial camera at DPR 1.

| Outer page | MolSysViewer drawing buffer | Standalone Mol* drawing buffer |
| --- | --- | --- |
| 1920 × 1080 | 1920 × 1080 | 1290 × 910 |
| 600 × 420 | 600 × 420 | 1 × 250 |

At the narrow size the green cartoon is legible in MolSysViewer, with
water sites visible and both sidebars collapsed. In this embedding the
standalone panels occupy almost all the available width. The default
cartoon gives no indication of the OpenCASTp site. It is an untouched
opening without an attached observation.

The first control in `gallery-rejected` left one pixel above the model.
The native radii and drawing buffers also differed. Hiding controls after
creation did not resize both buffers. For the matched task create fresh
hosts, hide standalone controls at creation, build all atoms as ball and
stick by element, and set the camera after the structure reset. Both hosts
report a 1920 × 1080 drawing buffer, a 45° perspective camera from
(36, 18, 92) to (36, 18, 9) Å, Y up, radius 30 and maximum radius 40.
All 1,441 source indices resolve once with maximum error below 0.000002 Å.
Export 800 × 600 opaque PNGs on white, SMAA and level 4 multisampling with
illumination off. Warm up once per host. Time the next data URI.

| Independent Chrome launch | First host | MolSysViewer ms | Standalone Mol* ms |
| --- | --- | ---: | ---: |
| 1 | MolSysViewer | 89.5 | 53.6 |
| 2 | Mol* | 56.6 | 78.4 |
| 3 | MolSysViewer | 88.9 | 55.4 |

The first host was slower in all three launches. Do not rank products
from this series. Each host repeated its own RGB digest. The two images
differ by more than three levels at 352 of 480,000 pixels each time and
share bounds x 217–558, y 124–515. These are comparable structure exports.
Neither host rendered the wall in this task. Next balance run order and
compare repeated exports within each browser before attributing the cost.
PyMOL, ChimeraX and VMD were unavailable on the executable path. Time to
inspect the site, large rotations, independent recovery in other readers,
visible Qt and the [human trials](181l_publication_20261215.md#human-receiving)
remain open.

## Studio and Movie

Build the runtime with `npm run build:runtime` in `molsysviewer/js`. Build
the harness and cases with `npm run build:harness` and `npm run build:e2e:all`.
Select the two entries independently.

```bash
node tests/e2e/e2e-runner.js --lane=core --suites=studio-image-export
node tests/e2e/e2e-runner.js --lane=core --suites=movie-composition
```

**Both selected SwiftShader runs failed** under a four-CPU quota across
CPUs 0–7. The registered Studio run at the changes in `ff4a0d83` exceeded
240 s after the three pixel comparisons and before completing origin
closure. A direct `node tests/e2e/studio-image-export.e2e.js` run on
CPUs 12–15 passed in a 239.9 s service. Movie hit the fixture's 15 s
`seek_movie` renderer deadline on the first 1280 × 720 ZIP, including on
the direct retry. The [eight-CPU check](#software-checks-on-eight-cpus)
below keeps these deadlines and records the two outcomes separately.

For diagnosis only, run the built cases directly via the
[shared browser adapter](../../molsysviewer/js/tests/e2e/e2e-browser.ts)
on CPUs 12–15. Launch a local Playwright Chromium server bound to
127.0.0.1 with Chrome 159, `--use-gl=angle --use-angle=gl-egl --disable-software-rasterizer`.
Check the WebGL2 debug renderer in that browser, require RTX 2080 Ti, and
pass the same server's endpoint in `E2E_WS_ENDPOINT` to each Node child
in turn. Close the server when the two cases finish. Keep the Movie
extra from `pyproject.toml` available to the Python child.

EGL completed the ZIP. The first MP4 attempt failed at the optional
dependency check. A disposable import directory supplied imageio-ffmpeg
0.6.0 with FFmpeg 7.0.2-static (executable SHA-256 starts `e7e7fb30477f`).
The initial Studio comparison also revealed a race. The independent
62-atom witness already displayed frame 1 of 3 while only one of four
representations was ready. It finished loading before the final assertion.
In `e57b332f` the comparison starts after all four representations have
loaded and pending commits and camera transitions have cleared.

**Both direct EGL cases passed** with the complete witness and encoder.
The new pose was applied on local frame 1 after cancelling the held
reply on frame 0. The new PNG differed from the cancelled result at
the same size and matched an independent native export. The opaque popup
and closed-origin checks passed. Movie decoded both formats, verified
the moving cursor, curve, legend and units, refused changed layouts
without replacing the destination, and exported with overlays excluded.

### Software deadlines on four CPUs

The registered Studio trial on CPUs 4–7 completed the assertions for
three decoded images, cancellation and origin closure. The 240 s runner
deadline expired before completion. A development trial overlapped
decoding immutable panel bytes with rendering the reference and closed
the two disconnected Python workers concurrently. It timed out after
the third comparison. Both services used about 14.4 CPU minutes and
peaked at 2.1 GiB. The experiment was removed. There is no evidence
that cleanup alone accounts for this timeout.

For Movie, keep the 15 s renderer deadline in the fixture. The separate
[trace](../../molsysviewer/js/tests/perf/movie-capture-trace.ts) uses
the same Pentalanine overlay fixture, source indices 4999, 0, 73 and
1280 × 720 ZIP. Only this diagnostic allows 55 s per request to observe
where the first one finishes. Start a fresh Chrome for each case.
From `molsysviewer/js` with the development interpreter in `PYTHON`
and Chrome 159 in `PW_CHROMIUM_BIN`, use a four-CPU quota on CPUs
12–15. Rebuild the harness first. Keep the temporary module within
the package so Playwright resolves from the installed dependencies.

```bash
npm run build:harness
scratch=$(mktemp -d ./.movie-trace-XXXXXXXX)
./node_modules/.bin/esbuild tests/perf/movie-capture-trace.ts --platform=node --bundle --format=esm \
    --external:playwright --outfile="$scratch/trace.mjs"
for mode in loaded fence steady; do
    node "$scratch/trace.mjs" "$mode" "$scratch/$mode" > "$scratch/$mode.log" || exit 1
done
```

Compare `frames/00000000.png` through `frames/00000003.png` in each
`trace.zip` by SHA-256 of decoded RGBA. Preserve the trace lines and
digests before disposing of the task directory. The shared receipt
records three exploratory trials and one replay of the consolidated
script (`steady-check`). Corresponding frames were identical throughout.

| First image, ms | Command to dispatch | Image API | readPixels | PNG encoding |
| --- | ---: | ---: | ---: | ---: |
| After overlay setup | 15,387.4 | 15,157.7 | 12,580.6 | 677.9 |
| Idle scene and GPU fence | 15,063.3 | 14,870.0 | 12,774.0 | 655.4 |
| Also wait for a frame with no new draw | 15,382.7 | 14,904.9 | 13,192.4 | 640.9 |
| Repeat the last condition | 15,708.2 | 15,315.6 | 13,541.5 | 555.5 |

These page-clock intervals overlap. Dispatch is the first frontend
`movie_frame` send, before Python receives it. Readback includes
waiting for queued rendering. It cannot isolate the transfer cost.
The installed Mol* 5.13.1 screenshot helper sets 128 occlusion samples
when enabled. The trace records four draws at level 2 with SMAA,
occlusion enabled and no occlusion reuse. Later image calls took
13.1–14.1 s. Waiting for the first scene to settle did not provide
sufficient margin on four CPUs. The
[earlier resource comparison](../pending_proposals/qualify_molstar_5_13_1_pre_1_0.md)
also recorded a first-ZIP timeout at four CPUs.

### Software checks on eight CPUs

**All three selected cases passed** at
[c893ccce](https://git.uibcdf.org/MolI/molsysviewer/commit/c893cccee1448c29b624142409889b659debac1c).
Only guide files and the offline scale test had tracked changes.
Run each entry separately with `--lane=core` as above. Select
`--suites=interactions-geometry` for the third case. These source
observations cover individual SwiftShader runs on Ixtlilton. They leave
the earlier four-CPU failures and hosted qualification separate.

| Case | Service wall time | Suite limit | Peak memory |
| --- | ---: | ---: | ---: |
| Interaction geometry | 248.6 s | 360 s | 2.0 GiB |
| Studio PNG | 153.0 s | 240 s | 2.2 GiB |
| Movie composition | 150.3 s | 300 s | 1.2 GiB |

The service includes runner startup and cleanup. Each used logical CPUs
8–15 with an eight-CPU quota and 4 GiB memory limit. No service used
swap. Studio and Movie disabled swap. Chrome 159.0.8154.58 used the
normal software flags with Mol* 5.13.1. The Movie child had the optional
imageio-ffmpeg 0.6.0 package on its import path and the same FFmpeg
7.0.2-static executable as the EGL comparison. The renderer deadline
remained 15 s. Its recorded MolSysMT native hash agreed with the
independent 181L replays.

* Studio matched the native pixels for the transparent image, the
  changed pose after cancellation and the opaque popup. It passed
  requester isolation, late reply, retry and origin closure.
* Movie checked the decoded ZIP and MP4, playhead, legend, curve, units
  and original indices 4999, 0 and 73. Position, opacity and minimization
  changes protected the destination. Explicit exclusion also passed.
  In the first decoded view the plot overlaps the edge of the molecule.
  This deliberate placement tests overlays and needs separate visual
  review for a publication layout.
* All ten [interaction families](hp35_state_updates_20261215.md#validation-on-ixtlilton)
  passed before and after recovery.

The [shared evidence](../development_data.md#december-15-studio-and-movie-software-checks)
contains the original frame bytes and decoded checks. Both Movie formats
embedded the absolute source path of the local H5MSM file. Review the
source-reference policy before sharing raw Movie exports beyond the host.
No export metadata policy changed in this check.

## Validation scope

After the staged PNG, paired polling and TcTIM changes, 485 tests
passed with the shared bundles present. Run the command below with
the data environment specified in this section. It includes the
separate TcTIM cookbook recovery and the comparison of both sources.

```bash
python -B -m pytest --receptor=llm tests/test_rendering_181l.py tests/test_e2e_reliability.py \
    tests/test_reporting_protocol.py \
    tests/test_tctim_figure_evidence.py::test_reopened_tctim_matches_geometric_reference_and_rejects_changed_coordinates
```

The earlier selected Python run passed 603 tests, with the unrelated live
work-files scenario skipped and five marked cases deselected. The
30-retry notebook test ran separately. The 25 figure tests passed again
after adding the divergent-image control. Reporting and producer precision
passed 448 tests together. These selections overlap.

```bash
export MOLSYSVIEWER_RENDERING_DATA="$data"
export MOLSYSVIEWER_PUBLICATION="$data/qualification/pre-1.0/2026-12-15-181l-publication/publication-egl"
python -B -m pytest --receptor=llm tests/test_camera_intent_revision.py tests/test_image_export_request.py \
    tests/test_movie_async_ownership.py tests/test_rendering_181l.py tests/shapes/test_pocket_sections.py \
    tests/test_reporting_protocol.py tests/test_e2e_reliability.py tests/test_jupyter_live_capture.py \
    -m 'not jupyter_runtime and not qt_runtime'
python -B -m pytest --receptor=llm tests/test_reporting_protocol.py tests/test_figure_bundle_precision.py
```

On the rebuilt runtime, `npm run test:js` passed 532 tests. The source
TypeScript project check `tsc --noEmit` and the registered `--lane=core --suites=endpoint-lifecycle`
passed. Both direct EGL cases passed again. The registered SwiftShader
deadlines above remain unresolved. The incremental commits use `[skip ci]`.
Full hosted, installed and visible-display qualification remain open.

A separate live Jupyter test of the rebuilt runtime passed in 53.1 s.
It observed collection of the retired structure, model, axis and backing
buffer, no retired callbacks, an unchanged witness and a restored active
selection. All 18 tracked processes exited with no cleanup errors.

```bash
MOLSYSVIEWER_JUPYTER_TEST=1 PYTHONPATH="$PWD" python -B -m pytest --receptor=llm \
    tests/test_jupyter_live_capture.py::test_live_jupyter_controller_release
```
