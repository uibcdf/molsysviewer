# Plot navigation, Movie, collection recovery and cold tabs

**December 31, 2026.** MolSysViewer `c8b9d592` fixes
[#439](../archive/rapid_plot_returns.md). The [shared measurements](../development_data.md#december-31-navigation-and-recovery)
include the failing observations, the trial builds and the corrected
runtime. The development checks ran in Linux with Python 3.14.10
in `MolI_dev@3.14`. Chrome 159.0.8154.58 used headless ANGLE Vulkan
on the RTX 2080 Ti at `0000:03:00.0`. The process samples record GPU
activity on that device. Ixtlilton had no connected monitor.
Physical presentation, visible Qt and the installed 1.0 pair remain open.

## P4. First accepted draw

The [pentalanine input](trajectory_20261229.md#pentalanine-and-the-first-dynamic-region)
uses ten structures in a declared order, the distance from atom 0 to
atom 5, and a second pane fixed at local index 2. On `9e817950` five
native key presses produced positions 9, 0, 9, 0, 9. Both the plot and
the kernel reported 9. Python still held atom 9 in place of atom 11.
`tracebase/sample.json` records the controller, component, coordinates,
kernel, query order and the second observation after 380 ms.

Three changes matter. Reusing only the newest outstanding query
corrected the final membership. In `rapid2` a late update put the range
back at 9 before End, so the browser emitted four changes for five keys.
Protecting the thumb during the pending seek passed `rapid3`. In
`rapid4` a local drawing of 9 still preceded a queued Python visit
to 0. The second observation had caught up. An addressed Studio
verdict now identifies the latest plot navigation before a live
draw is eligible. Offline navigation remains local.

The three fresh runs `burstA`, `burstB`, `burstC` alternated Home and
End five times per sequence. The receiver required all 1,530 trusted
inputs. For each of 306 final positions it checked the first eligible
draw, both sets of 62 native coordinates, the camera pair, plot index,
time in ps and distance in Å. It independently reconstructed the
4.5 Å neighbours, excluding atom 0, then compared them with the
Python region, the renderer and the actual Mol* component. Every
check passed. Median and nearest-rank p95 times from the last
input to the animation callback after that draw were 287.0 / 359.1,
341.8 / 587.2 and 285.6 / 354.4 ms. These are arrival times after
five requests. They do not count the intermediate frames as displayed.

The [standard driver](../../tests/_jupyter_trajectory_timing.mjs)
retains 102 isolated pointer samples per launch. It now checks both
directions by keyboard after timing. The [offline check](../../devtools/benchmarks/trajectory_receiving.py)
reports that coverage separately so old observations still describe
only the samples they contain. All 306 clicks and six additional
keyboard returns passed. Median / p95 from input to the callback
after the verified draw were 128.75 / 149.5, 125.85 / 145.5 and
127.05 / 151.8 ms. The largest coordinate discrepancy was below
0.000002 Å. Both these probes and the sustained
keyboard runs explicitly allow 1,000 ms for dynamic evaluation.

## P4. Movie on the GPU

The [same L99A story](trajectory_20261229.md#movie-on-the-prepared-t4-lysozyme-example) reached all
306 requested times in three fresh kernels. The existing receiver
checked the native draws, contacts, units, camera, captions, analysis
identity, pause and final state. The complete seek includes the
kernel round trip. The preview time is for the three-second story.

| Run | Seek median / p95 (ms) | Preview elapsed (ms) | Acknowledged draws | Draws of structure 1 / 2 |
| --- | ---: | ---: | ---: | ---: |
| A | 670.1 / 919.5 | 3,648.7 | 20 | 5 / 3 |
| B | 727.7 / 965.3 | 4,104.4 | 20 | 3 / 4 |
| C | 639.9 / 844.2 | 4,080.0 | 13 | 1 / 1 |

Both intermediate structures reached an acknowledged draw on all
three runs. The earlier software runs missed both. The renderer clock
can skip samples under load. Keep exact seeking and export for work
that requires every state. Measure presentation and skipped frames on
the connected display before changing preview policy.

## P4. Default budget

The 25 ms limit is unchanged. The six runs below isolate
[MolSysMT #829](https://git.uibcdf.org/MolI/molsysmt/issues/829)
on the same MolSysViewer trial build (`459bfeb5` runtime prefix).
They alternate in order B1, F1, F2, B2, B3, F3. B is the immediate
parent `43e4921f6`. F is `e94d746fe`. The only production files
that differ are the native selector and `structure/get_contacts.py`.
The kernel checked both files and the shared Rust extension. An
offline Cargo dev build from the identical locked sources produced
`c17a31e1c63793f9e330305ca233681c48d15203f5a6393a5cff5894e29a2bbe`.
The other P4 GPU probes use MolSysMT `77bb6c10`, the verified
extension from `3cf36e507`, Recorda `90017534` and PyUnitWizard 0.29.7.

| Trial | Largest timed evaluation in the kernel (ms) | Mode after 102 inputs |
| --- | ---: | --- |
| B1 | 30.63 | Static at index 9 |
| F1 | 9.50 | Dynamic |
| F2 | 9.53 | Dynamic |
| B2 | 23.38 | Dynamic |
| B3 | 27.47 | Static at index 1 |
| F3 | 9.92 | Dynamic |

The fixture prepares a real selection before enabling dynamic mode.
These maxima describe the evaluations inside that running notebook.
The other steps include cache hits. In a frozen run the receiver checks
the membership at the freeze and its persistence on later frames.
Comparing the navigation speed of a frozen region with a live one
would reward doing less work. A further 102 inputs on the corrected
MolSysViewer runtime and `e94d746fe` stayed dynamic, with a 16.00 ms
maximum. The first ever spatial query in a process is a separate cost.

## P3 and P4. Region summaries

The panel now asks MolSysMT about the four supported attributes once
per snapshot. A dynamic update publishes membership and a budget freeze
together. It skips the unchanged Whole summary. A Whole update refreshes
navigation once. No attribute cache survives a snapshot. The Python
measurements used `9e817950` and the changed region and snapshot modules
before the plot changes. Their three file digests match the final kernel.

| Operation | Before (ms) | After (ms) |
| --- | ---: | ---: |
| 181L panel snapshot | 17.748 | 10.383 |
| Dialanine panel snapshot | 14.815 | 8.209 |
| Pentalanine panel snapshot | 14.573 | 8.172 |
| Two cached changes of membership | 20.335 | 1.064 |

Each cell is the median of three process medians in alternating
launch order. Each process measured 22 snapshots per system, excluding
add-ons, and 25 pairs of cached transitions. All 50 projections per
process preserved the atom lists. The count of region summaries
stayed at 50. Whole summaries fell from 50 to zero for that sequence.
These times exclude rendering and scientific cache misses.

## P8. Sixty recoveries and controls

One JupyterLab kernel on `9e817950` completed 60 MSVP cycles, 120
captures and 360 draws. Camera, coordinates, selection, structure
index and pixels agreed across recovery. Native allocation at the
observed captures stayed at 176,975,600 bytes. All 300 monitored
controllers were released, the Python weak references and extra
widgets cleared, and no live canvas remained. Kernel RSS increased
from 418.6 to 427.5 MB. The JS heap was still growing after cycle 30.

Each control uses a separate notebook. The three controls check that
MolSysViewer was absent from the kernel. All display and clear output
twice per cycle. The nested control also creates and removes five
child views per cycle. The table uses the second collected sample
at each checkpoint. Heap values are decimal MB.

| Workload | Nodes at 1 / 30 / 60 | JS heap at 1 / 30 / 60 |
| --- | --- | --- |
| Text | 9,127 / 9,125 / 9,125 | 49.62 / 50.00 / 50.15 |
| Two simple widgets | 9,129 / 9,245 / 9,365 | 50.25 / 52.45 / 54.15 |
| Nested widgets | 9,291 / 9,697 / 10,117 | 50.44 / 54.72 / 58.58 |
| MolSysViewer | 9,821 / 10,227 / 10,647 | 91.59 / 101.44 / 107.19 |

Both nested cases gained 14 nodes per cycle. The last MolSysViewer
check after a minute of idle time found 10,649 nodes and 107.19 MB.
The standalone widget control still reached 300 of 300 child views,
models and communications objects through weak references, and zero of
300 unrelated controls. This reproduces a retention path in the host
without explaining the whole JS heap increase. The nested control has
its own weak-reference instrumentation. Subtracting one trial's bytes
from the other cannot assign ownership. Keep
[#396](https://git.uibcdf.org/MolI/molsysviewer/issues/396) open.
The separate [Mol* cache issue](https://git.uibcdf.org/MolI/molsysviewer/issues/37)
needs its own native control. Compare retained object paths on either
side of a host fix before setting a memory limit.

## P6. Pausing the incoming tab

Six fresh kernels each alternated 30 times between the two 181L
views. The control and the pilot used the same `c8b9d592` runtime
and Mol* 5.13.1. Only the observer differed. On each cold switch
the pilot paused the incoming inert canvas after controller creation
and resumed it immediately before `waitForCollectionDraw`. The
input hashes, four sampled sites, cameras and peak staged WebGL
allocation (603,656,490 bytes) matched. The order below is the
launch order. All values are milliseconds.

| Run | Draw median / p95 | Section median | Disposal to sample p95 | Whole check median / p95 |
| --- | ---: | ---: | ---: | ---: |
| A | 1,021.2 / 1,406.0 | 227.1 | 329.8 | 1,269.3 / 1,657.6 |
| A paused | 934.8 / 1,150.6 | 148.3 | 474.5 | 1,250.6 / 1,720.7 |
| B paused | 836.6 / 1,033.2 | 137.6 | 478.2 | 1,169.9 / 1,584.5 |
| B | 946.2 / 1,750.7 | 216.1 | 444.4 | 1,213.8 / 2,218.1 |
| C | 1,077.1 / 1,352.1 | 226.6 | 430.2 | 1,453.7 / 1,722.6 |
| C paused | 890.2 / 1,178.2 | 141.9 | 484.5 | 1,184.5 / 1,649.7 |

The draw clock starts at the tab click. The whole check starts before
the automation issues the click and includes activation, retirement
of the previous controller and browser sampling. The disposal-to-sample
interval starts after disposal. The quantiles come from separate
distributions and cannot be added.

The pilot improved draw p95 in all three pairs. The active tab changed
in under one second on 30 of 90 control switches and 74 of 90 paused
switches. This is a DOM observation. Even the best paused activation
p95 was 1,057.4 ms. Browser sampling alone cannot explain the miss.
Whole-check p95 worsened in pair A. On the actual switch at that rank,
the control activated at 1,454 ms and took 87 ms from disposal to
sampling. The pilot activated at 1,142.5 ms and took 463 ms after disposal.
Keep the current replay.
The [earlier Movie control](cold_tabs_20261229.md) also needs an
active canvas before the collection requests its draw. Separate
browser observation time from actual readiness and profile first
use of the [native programs](cold_tab_programs_20261230.md) before
changing activation or disposal.

## Replay

Start with the [shared receipt](../development_data.md#december-31-navigation-and-recovery).
Its offline check verifies the native component, both panes, coverage,
failing counterexamples, controller counts, disposal and Movie data.
Keep the historical observations with their original source identities.
The launchers contain paths to retired work directories. Use fresh
scratch for `W`, temp paths, Jupyter state and the individual runs.
Use the site resource limits and one graphics run at a time.

1. Use the [181L setup](cold_tab_work_20261230.md#replay) and
   `tabcontrol.sh.txt` to prepare the frozen providers and check their
   hashes. For P8, export `9e817950` into `mem-driver`. The three drivers
   `mem-driver`, `ctrl-driver` and `nested-driver` each have their own
   `tests/` with the saved Python and JavaScript observers, removing the
   final `.txt`. Link the selected JS dependencies and documentation.
   Run the relevant parts of `idle.sh.txt`, `controls.sh.txt` and
   `nested.sh.txt`. The no-import controls use output names `text`,
   `widgets` and `nested`.
2. For snapshots place `samples.py.txt` under its original Python name
   in scratch and follow `matched.sh.txt`. Use the final region modules
   to repeat the treatment. The original treatment recorded the earlier
   `7b1f714f` bundle. It executed Python without mounting a browser.
3. For the MolSysMT comparison use the two source archives in
   `make829.sh.txt`. Use the environment registry as in
   `make829env.sh.txt` before starting offline Cargo. The initial
   service looked for nalgebra in the default registry and stopped.
   Check the native source diff and both sets of Python module hashes.
   The dev binary may depend on its build path. Identify a rebuilt
   extension by its own digest. `phase.patch.txt` on `9e817950`
   identifies the intermediate source. Rebuild with
   `npm run build:runtime` in `molsysviewer/js`. Run the body of
   `contactseries.sh.txt` with the archived `frame-driver` observers.
4. For the fix use `c8b9d592` with runtime SHA-256
   `55810092990d4f53e190c22f9351bd1afe10c08fb24caa9f05e6354c45e1dcbf`.
   Use `liveverdict.sh.txt` and `follow.sh.txt` for the driver
   commands. Start with the GPU and environment selection after any
   old service waits. `MOLSYSVIEWER_TIMING_VULKAN=1` requires the
   expected Vulkan renderer for `trajectory-timing` and `movie-timing`.
   Use the tracked observers for the isolated clicks and Movie.
   Use the `frame-driver` observers for the 25 ms keyboard run or
   set `MSV_BURST=1` only there for the rapid sequences.
   Run the [software browser control](../../molsysviewer/js/tests/e2e/trajectory-plot.e2e.ts)
   separately as in `localcards.sh.txt`, rebuilding the harness before
   the card lifecycle and trajectory scenarios. The last trajectory
   run in `addressed.sh.txt` also checks the Python request and reply.
5. For the cold tabs use the collection commands in `follow.sh.txt`
   and `resttabs.sh.txt`. Use the tracked observer for `tabA`, `tabB`
   and `tabC`. In a separate export replace just the observer with
   `pause-driver/_jupyter_collection_stages.mjs.txt` under its original
   name in `tests/` for the three paused runs. Check each launch with
   `python -B -m devtools.benchmarks.opening_baseline "$W/$run" --gpu-work`.
   The other cold runs in the receipt are exploratory profiles of
   earlier builds, excluded from the six-run comparison.

The first local selection passed 244 Python tests with four warnings
about overlapping regions and validation of a native option. The two
opt-in molecular story tests skipped in that selection passed separately.
The JupyterLab story verified three exports and nine snapshots, restored
the analysis signatures and closed both views. A further 52 checks of
plot lifecycle, popups, receiving and regions passed, including repeats.
TypeScript, the runtime build and 162 JavaScript tests passed.

The first browser run picked up a previous test harness. Rebuilding
it exposed an incorrect fixture in the popup title test. The Python
process that supplied the data had exited, but the browser was waiting
for Python to move the plot. The local [title](../../molsysviewer/js/tests/e2e/datacard-title-scenarios.ts)
and [keyboard](../../molsysviewer/js/tests/e2e/datacard-lifecycle.e2e.ts)
checks now explicitly select local playback. The [live scenarios](../../molsysviewer/js/tests/e2e/trajectory-plot-authority-scenarios.ts)
require a single identified request per gesture and completion on
the originating surface, including a repeat on the same frame.
Both Chromium scenarios passed on `919cd57c`. Only the tests changed
after `c8b9d592`. Full and hosted suites remain deferred.
