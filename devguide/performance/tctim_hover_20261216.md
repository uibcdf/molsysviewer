# TcTIM first hover and delayed GPU reads

**Fixed on December 16, 2026.** The [previous orbit](tctim_cadence_20261216.md#first-pick-and-driver-cache)
identified both atoms synchronously. That check warmed the pick buffers
before a user could point at the scene. In a fresh scene the first
real pointer event could return an empty target over the Cα of chain A
His96 and leave the atom unmarked until the pointer moved again.

## Why the first hover vanished

We projected atom 701 from its coordinates with the cookbook camera.
The first browser pointer event reached the canvas at (1066, 590).
In two failed runs a synchronous check at the same location immediately
afterwards still found 701. The structure, pose and frame zero matched.
The paired runs used new Chrome processes, the same scene bytes and
separate NVIDIA cache directories on GPU 1.

Mol* 5.13.1 submits four asynchronous buffer reads and inserts a WebGL
fence. Its [buffer check](https://github.com/molstar/molstar/blob/a4e9cc79415213263090ee47bf380d2a33e0118e/src/mol-canvas3d/passes/pick.ts#L407-L428)
can discard a fence after five pending polls and one frame of elapsed
time, even on a subsequent successful poll. The [pick helper](https://github.com/molstar/molstar/blob/a4e9cc79415213263090ee47bf380d2a33e0118e/src/mol-canvas3d/helper/pick-helper.ts#L183-L191)
then marks the buffer dirty. The hover handler interprets the absent
result as an empty hit. A stationary pointer supplies no new move.

| Empty-cache launch | Before | After |
| --- | --- | --- |
| Two seconds before input | Six pending polls, discarded at 81 ms | Signalled at 198 ms on poll 13 |
| Same delay with early linking | Six pending polls, discarded at 93 ms | Signalled at 193 ms on poll 12 |
| Immediate input | Signalled at 200 ms on poll 3 | Signalled at 462 ms on poll 3 |

The timing is relative to fence creation. The first two rows lost hits
despite shorter elapsed times. In the third row the browser polled less
frequently. The three matched runs with a reused driver cache returned
the correct atom both before and after the change.

The [compatibility modules](../molstar_compatibility.md#build-inventory)
now give an unchanged screen pick a one-second limit on a still
unsignalled fence. That bound covers the observed 462 ms outlier and
limits the lifetime of an unresponsive read. Every poll still uses
zero timeout. A signalled fence can complete immediately regardless
of poll count. A failed wait terminates immediately. A new read starts
with zero accumulated polls. When the scene becomes dirty the ordinary
Mol* lag rule applies. Rays also retain the native lag rule. No forced
draw, synchronous pixel transfer or synthetic pointer retry was added
to the application.

The installed npm 5.13.1 and the matching upstream tag `v5.13.1`
at `a4e9cc794` have the behavior above. The separate inspection checkout
on `master` at `3e4c9b428` [counts elapsed frames](https://github.com/molstar/molstar/blob/3e4c9b428bbad63f6719e007d5468bd69260eebf/packages/graphics/src/canvas3d/passes/pick.ts#L384-L402)
and [resubmits failed reads](https://github.com/molstar/molstar/blob/3e4c9b428bbad63f6719e007d5468bd69260eebf/packages/graphics/src/canvas3d/helper/pick-helper.ts#L237-L249).
The checkout supplied no runtime inputs. Test an official replacement
against the native and molecular cases before retiring both edits.

## Pointer and pixels

The [new test](../../molsysviewer/js/tests/perf/tctim-hover.mjs) first
checks the ordered coordinates of 3,983 atoms. The recovered MSV
reproduced 103 contacts and the same 34 participating residues per
chain. The script waits two seconds after mount for the chosen input
schedule. It projects the two Cα positions without an initial pick,
then alternates between His96 (701), empty canvas and B Thr76 (2460)
at (1046, 601). It requires a trusted pointer event, the original
model, one matching atom from the native hover and a corresponding
mark in a confirmed draw. The first two entries are kept separate.
Each subsequent series has exactly 100 visits and 100 exits.

Every entry changed 419–1,027 pixels in a 41 × 41 block around the
target compared with the same area after clearing the mark. We counted
a change when at least one RGB channel differed by more than 16.
All 918 entries passed, including 306 from an independent replay.
A separate synchronous pick on each chain matched on the first
attempt. All nine 900 × 600 PNGs after clearing
matched the December 15 file byte for byte.

| Series and launch | First A | First B | Revisit median | Revisit p95 | Orbit p95 |
| --- | ---: | ---: | ---: | ---: | ---: |
| First 1 | 2,998.3 | 68.8 | 34.3 | 34.5 | 16.8 |
| First 2 | 543.3 | 52.0 | 34.3 | 67.6 | 16.8 |
| First 3 | 328.7 | 52.3 | 34.3 | 35.1 | 16.8 |
| Repeat 1 | 2,939.5 | 35.3 | 34.3 | 34.7 | 16.8 |
| Repeat 2 | 567.5 | 35.2 | 34.3 | 34.7 | 16.8 |
| Repeat 3 | 319.0 | 51.9 | 34.3 | 34.6 | 16.9 |
| Isolated 1 | 2,975.9 | 52.0 | 34.4 | 67.9 | 16.8 |
| Isolated 2 | 668.5 | 35.7 | 34.3 | 35.2 | 16.8 |
| Isolated 3 | 307.6 | 35.3 | 34.3 | 34.6 | 16.8 |

Times are milliseconds from the DOM pointer handler to the marked
draw callback. The raw records also include event timestamp to dispatch,
time to the hover notification and completion of local pixel readback.
The orbit column uses the existing 100 draw intervals. Each series
started with an empty driver cache and reused it twice. Two of nine
revisit p95 values exceeded 50 ms and all orbit series exceeded 16.7 ms.
Physical presentation and visible Qt remain unmeasured.
The aggregate `throughBothPicksMs` includes the initial two seconds,
102 entries and all exits before the synchronous picks. Compare
individual events across runs. The earlier orbit used no pointer loop.
The driver waits for each marked or cleared draw before moving again.
Test a move to a different atom while the read is pending separately.
Compare the event coordinates with the selected atom before timing
continuous pointer motion.

## Early linking remains experimental

A cold run without prior linking spent 1,331 ms finalizing pick
programs and 992 ms finalizing programs for the first marked draw.
With a call to the public `linkPrograms(["pick", "marking"])` two
seconds before the pointer these times were close to 1 ms each.
Handler to marked draw fell from 2,672 to 454 ms in this single pair.
However, the maximum animation callback gap before the pointer in
the reused-cache run grew from 34 to 258 ms. The timing depends on
other queued work. Keep automatic preparation out of this path.
The [Studio-specific preparation](hp35_preparation_20261216.md)
is unchanged. The [rotation follow-up](tctim_pick_linking_20261216.md)
measured stalls and compared linking on demand with speculative work.
Presentation on a physical display remains open.

## Independent checks

The [native regression](../../molsysviewer/js/tests/e2e/native-picking-readiness-scenarios.ts)
polls a real fence seven times in the issuing task and yields before
checking the result. The first run failed with an empty response for
the visible sphere. The repaired build returned the same object,
instance and group in two independent plugins. A separate diagnostic
withheld the signal or forced a failed wait on real reads. Both ended
cleanly and a subsequent native pick succeeded. Those injected outcomes
are excluded from the native guard.

The first independent replay stopped before Chrome. The scene SHA-256
matched, but a concurrent change in the sibling MolSysMT checkout
affected three imported Python files. We repeated the recipe with an
isolated archive and checked every imported file against the first
measurement. All 645 MolSysViewer files and 1,259 MolSysMT files
matched. Only this last series ran the final harness from `4ea4c07b`.
The first harness also contained a separate fault diagnostic that
TcTIM never invoked. The second omitted that diagnostic and added
failure details. The final harness uses typed mesh parameters and the
Mol* clock in the native sphere test. The runtime policy stayed fixed.

Three ordinary and three publication 181L renders on the final harness
matched the [previous replay](181l_trials_20261216.md) in source hash,
layer geometry, clipping, image settings and RGBA bytes. The publication
layout also matched. Median render times were 683.2 and 655.5 ms,
respectively. The publication path took 775.5 ms with composition.
These are regression checks on CPUs 10–13. Keep the paired performance
study separate.

Use the [shared receipt and replay instructions](../development_data.md#december-16-tctim-hover).
The [offline checks](../../tests/test_tctim_hover.py) also reject a
swapped target, a missing entry, wrong coordinates, absent pixel
changes and invalid timestamps.

## Validation

All 13 TcTIM checks passed against the shared files. The broader
selection included these checks and passed 795 tests covering
compatibility, 181L recovery, capture, camera, Studio, Movie ownership
and the development guide. One Windows memory test skipped on Linux.
Live Jupyter and visible Qt were deselected.

The runtime build, TypeScript source check, 532 JS tests and six
SwiftShader suites passed. The suites covered native picking, source
indices, coordinate edits, group interactions including context
recovery, channel profiles and scene identity. A separate strict
check of the native fixture exposed generic mesh types and timestamps
outside the main TypeScript project. The corrected fixture passed
both strict checking and the native browser test again. Hosted CI
and installed qualification of this change remain open.
