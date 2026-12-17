# TcTIM hover identity during pointer movement

**December 16, 2026.** A slow first hover could label the interface of
one chain with an atom from the other. We reproduced the mismatch with
the official renderer on a fixed sphere and with the previous MolSysViewer
build on the TcTIM dimer. The [compatibility entry](../molstar_compatibility.md#build-inventory)
now keeps the result tied to the current screen pixel.

## What failed

The [Mol* 5.13.1 interaction helper](https://github.com/molstar/molstar/blob/a4e9cc79415213263090ee47bf380d2a33e0118e/src/mol-canvas3d/helper/interaction-events.ts)
requests an asynchronous pick at the last sampled position. On the next
tick it can emit that result with the newest position before it samples
the move. Leaving clears a previous hit but can keep a pending read
and the old sampling coordinates. A modifier change can also publish
the previous hit immediately. A check of just the final hover misses
the wrong intermediate assignment.

We built the [native fixture](../../molsysviewer/js/tests/e2e/native-picking-readiness-scenarios.ts)
against the installed npm package with the explicit provider builder.
The consumed manifest matched all 1,034 native inputs. We inspected
the corresponding source tag `a4e9cc794` and the development checkout
on `master` at `3e4c9b428` separately. The latter has a distinct
pending click path. We did not build or qualify that checkout.

With SwiftShader, hold the rendered frame fixed after verifying the
centre sphere and empty corner. Use real Chromium pointer events and
advance the native interaction clock once to issue the centre pick.
Move to the corner before consuming the result. Stock Mol* emitted a
sphere and then an empty result at the corner. Leaving the viewport
between the two positions gave the same error. Returning to the exact
centre after an established hit emitted only the clear. Pressing Shift
after moving away also put a sphere at the corner. The repaired build
passed all four cases and the core suite checks drag and key release.

The [screen adapter](../../molsysviewer/js/scripts/molstar/hover-target.mjs)
waits for the next allowed sample on movement and replaces the pending
pixel query before consuming it. The [native pick helper](https://github.com/molstar/molstar/blob/a4e9cc79415213263090ee47bf380d2a33e0118e/src/mol-canvas3d/helper/pick-helper.ts)
already reads the full viewport. A clean scene reuses its buffers. Exit
invalidates the previous query and forces a fresh sample on return.
Starting a drag drops the hover query. A modifier update on a moving
or unresolved target travels with the next result. Keep synchronous
clicks, ray selection, pointer lock, the Python API and scene data
independent of this screen fix.

## Molecular verification

Chrome 159 on Ixtlilton used ANGLE gl-egl and GPU 1, an RTX 2080 Ti
at PCI `03:00.0`. We rebuilt the [frozen TcTIM inputs](../development_data.md#december-16-tctim-hover)
and checked actual imports before measuring. The camera, frame zero
and 3,983 source atoms matched. Chain A His96 (701) projected at
(1066, 590) and chain B Thr76 (2460) at (1046, 601). A later synchronous
pick confirmed both indices in every run.

First hold the animation loop between native ticks. Start identification
on A. After the four GPU reads and a fence, move to B before the next
poll. Observe the real signal, then advance the loop. This schedules
a pending result deterministically even if the GPU has already finished.
Repeat with a move to empty space, an intervening overlay, a return
to A before sampling, and departure and return at the same pixel.
Then resume the normal loop for 24 pairs of consecutive mouse moves
per launch, alternating the destination and clearing between pairs.
Check every emitted position and atom against the last trusted input.

| Two processes per build | Previous `a01893c7` | Revised `a77b1228` |
| --- | ---: | ---: |
| Wrong atom over B, empty space or after the overlay | 6 of 6 | 0 of 6 |
| Missed hits after returning to the same pixel | 2 of 2 | 0 of 2 |
| Pairs with a transient mismatch at normal cadence | 1 of 48 | 0 of 48 |
| Correct final destinations at normal cadence | 48 of 48 | 48 of 48 |
| Median time from last move to correct hover, ms | 18.15 / 18.30 | 18.25 / 18.20 |
| Orbit p95 after export, ms | 16.8 / 16.8 | 16.8 / 16.9 |

The first process started with an empty shader cache and the next
reused it. The revised first change used only the original four
480 × 270 reads and one fence through resolution. The earlier trace
stops counting reads at the first signal. One incidental mismatch
in the live control shows the problem can occur. Its frequency in
everyday use is unknown.
Manual ticks and shader setup preclude interpreting the controlled
first result as an interactive latency.

After this sequence we made 102 separate visits per revised process.
All 204 hits had the correct atom and at least 419 changed pixels in
the 41 × 41 sample. The median of the last 100 visits in each run was
34.3 ms from input handler to marked draw. The two p95 values were
34.6 and 35.2 ms. The control used four extra visits per process.
All four cleared PNG files matched the original bytes. Visual inspection
showed the blue and orange interface without a residual mark.
The 16.7 ms orbit target remains open.

## Recovery and regression checks

Replaying the shared recipe from an empty directory reproduced
the scene, 1,904 imported files, browser driver, observer, GPU
launcher and native controls byte for byte. In two fresh processes
all 48 additional pairs and 204 visits passed. There were no stale
events. The two median revisit draw times were 34.3 and 34.5 ms.
The exports again matched the original PNG. This is a second replay
on the same machine.

All three ordinary and three publication renders of 181L recovered
the expected source, clipping, geometry, settings and RGBA hashes.
The ordinary median render took 548.5 ms and the publication render
565.7 ms. The composed publication median was 680.2 ms. These are
regression checks on cores 10–13 with concurrent software checks on
other cores. Visual review confirmed both mouth callouts, the wall
legend and the projected Asp10 O annotation. Keep the original
structural plane and the observation fixed.

One initial SwiftShader run passed the pointer checks, then exhausted
the two-second polling window in the independent two-plugin test.
The test checked the clock before it looked at the result. A separate
trace recorded a 1,882 ms animation callback delay followed by an
already completed GPU read. This trace does not establish the exact
delay in the failed run. The test now polls the actual result before
deciding whether it may schedule another callback. The original
polling budgets and outer suite deadline still apply. A failed read
cannot satisfy the sphere identity check. Run the cold two-plugin
control before loading the fixed-frame pointer fixture.

The development runtime, source and strict fixture type checks,
532 JS tests and five SwiftShader suites passed. The suites covered
native picking, context menus, source indices, dock interaction and
channel profiles. The [shared replay](../development_data.md#december-16-tctim-pointer-movement)
and [offline tests](../../tests/test_tctim_hover.py) preserve the
comparison. All 21 TcTIM checks passed. The broader Python selection
passed 810 checks and failed the clean-checkout link check before
this report was staged. After staging, all 455 checks in the affected
documentation and reporting files passed. That gives 811 distinct
passes across the two runs. One Windows memory check skipped on
Linux. Live Jupyter and visible Qt were deselected. Optional Python
runtime type checking with `beartype` was unavailable. Hosted CI,
installed qualification and independent human review remain open.

## Next measurement

Time the first marked draw after the [120-step orbit](tctim_pick_linking_20261216.md#matched-build-comparison).
Separate shader linking, marking geometry, shading and GPU completion.
Keep the initial and reused caches separate. Compare the first requested
export after clearing the mark with a fresh export in another process.
Check source identity, changed pixels and camera before attributing a
speed difference. Neither a completed draw nor a readback establishes
presentation on a physical display.

The [first marking study](tctim_marking_20261216.md) completed the
browser measurements and compared both export orders on December 16.
