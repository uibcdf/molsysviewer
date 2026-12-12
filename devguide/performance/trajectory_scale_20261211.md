# Trajectory scale and frame ownership on December 11, 2026

[MolSysViewer #16](https://git.uibcdf.org/MolI/molsysviewer/issues/16)
covers several distinct costs. This experiment separates a real Mol* draw
from the cost of retrieving one structure. It also checks whether a
disposed controller still owns its molecular data in the benchmark page.
The [shared receipt](../development_data.md#december-11-trajectory-scale-and-kernel-control)
includes inputs, byte hashes, raw timings and memory samples.

## First draw and navigation

The [fixture builder](../../devtools/benchmarks/representative_scale_gate.py)
tiles solvated HP35 into 4 × 3 × 2 and 6 × 4 × 3 supercells. Each has ten
structures with a deterministic x displacement, topology, solvent, ions
and periodic boxes. Time is absent. These are scale fixtures. Do not
interpret the displacement as dynamics. Python used the December 11
development wheels for MolSysViewer `61f37ee0` and MolSysMT `600e76ad4`.
The source harness uses the installed npm Mol* 5.13.1. The separate
Mol* source checkout on master `3e4c9b42` did not supply the bundle.

Three fresh Chrome processes per size ran on Linux with six logical CPUs
available, a 12 GiB memory limit and no swap in the test scope. Chrome
158 used WebGL2 through ANGLE/Vulkan SwiftShader at 1280 × 900 and
device pixel ratio 1. The host was shared. Filesystem and driver caches
may be warm. The initial representation follows the controller default.
The final command requests medium-quality spacefill.

**Timing boundary.** The first pilot at 104,856 atoms reported a median
33.6 ms for a new frame even though the corresponding command median was
4,466.5 ms. A matching model can be observable while geometry is updating.
Do not use those early callbacks as presentation evidence.

The revised [browser check](../../molsysviewer/js/tests/e2e/harness.ts)
starts a fresh draw request after each command resolves. It ignores
the replayed notification, waits for an idle state tree and empty
commit queue, and checks atom count, structure index and exact float32
coordinates for the first, middle and last source atoms inside `didDraw`.
The replacement also requires native spacefill render objects. This is
a conservative time to a confirmed draw. It does not identify the first
pixel shown to a user. The load clock starts after fetch and decode.

The sequence 9, 5, 0, 1, 9, 4, 6 includes two seeded random targets.
The table reports medians of three runs. First visits and revisits use
the per-run medians of five and two jumps respectively.

| Atoms | First draw, s | First visit, s | Revisit, s | Spacefill, s | Longest main-thread task, s |
| --- | ---: | ---: | ---: | ---: | ---: |
| 104,856 | 20.47 | 3.74 | 4.35 | 4.19 | 17.98 |
| 314,568 | 60.48 | 9.98 | 10.67 | 10.89 | 54.73 |

The first-visit command alone took 3.735 and 9.965 s. Most elapsed time
preceded the final draw request. Already visited structures did not yield
faster median draws in either fixture. Profile work within the command
before proposing a cache of renderable models. These runs do not isolate
the contribution of each representation or predict native-GPU latency.

## What survives disposal

The [runner](../../molsysviewer/js/tests/perf/representative-scale.perf.ts)
samples Linux process-tree RSS every 100 ms across Chrome threads.
RSS sums can double-count shared pages and miss short peaks. Renderer
RSS is recorded at the total peak. CDP heap and backing storage are
separate counters. None of these measures hardware VRAM.

The first pair of runs retained the harness's `window.__controller`
reference. The other two pairs measured both with and without that
owner, then detached the root element. All runs used the same browser
harness and draw procedure. The runner change was confined to post-draw
observation. Compare the last two pairs for release of ownership.
Garbage collection ran outside the evaluation that held the controller.

| Atoms | Before, MiB | Peak, MiB | Renderer at peak, MiB | After release, MiB | After page close, MiB |
| --- | ---: | ---: | ---: | ---: | ---: |
| 104,856 | 884 | 3,261 | 2,243 | 1,184 | 864 |
| 314,568 | 889 | 6,536 | 5,461 | 1,160 | 894 |

The first three columns of measurements use all three runs per size.
The two columns after release use the two unpinned runs per size.
Garbage collection with the global owner in place left all five probes
alive. After its removal, the controller, structure, model, x axis and
backing buffer were unreachable in both runs at both sizes, before root
detachment. The coordinate buffers had 12,582,720 and 37,748,160 bytes.
Median backing storage went from 9.26 MiB before controller creation to
34.51 and 89.19 MiB while pinned, then 9.34 MiB after release for each
size. RSS still includes process and allocator costs. The observation
does not resolve the [Jupyter retention question](../pending_bugs/recovered_canvas_initial_structure_observation.md#december-11-installed-development-pair).

## Binary frame window

The [private cache](../../molsysviewer/js/tests/perf/trajectory-window.ts)
and [browser probe](../../molsysviewer/js/tests/perf/trajectory-window-probe.ts)
use a separate page without a Mol* controller. Each miss requests exactly
one frame from each v1 array by HTTP range on loopback. The root manifest
and array hashes are checked before use. Node independently compares the
SHA-256 of every returned coordinate and box buffer with the corresponding
source slice. The local positions map to source indices
8, 6, 4, 2, 0, 9, 7, 5, 3, 1, 8. The second position for source 8
produces a hit before eviction. A final seek reloads that source.

The cache owns up to two frames, including box bytes. The limit excludes
metadata, network responses in flight, other consumers, Python's complete
system and native rendering. Each of three runs per size made 22 range
requests for 11 misses and one hit. Revisiting an evicted frame costs
another read. The total bytes read exceeded the full ten-frame payload.

| Atoms | Full arrays, bytes | Cache limit, bytes | Read, bytes | Miss, ms | Cancel, ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| 104,856 | 12,583,080 | 2,516,616 | 13,841,388 | 18.9 | 0.3 |
| 314,568 | 37,748,520 | 7,549,704 | 41,523,372 | 42.8 | 0.4 |

Miss timings exclude hashing. They are medians of the three per-run
medians. Cancellation measures the median delay from abort after HTTP
headers to rejection, with the response body deliberately held. A
separate source ignores cancellation and completes after replacement.
Its data cannot enter the new cache. The [unit checks](../../molsysviewer/js/tests/unit/trajectory-window.test.ts)
also cover replacement at the same source index, cancellation on a hit,
a missing box, a missing time, time precision and a rejected partial read.
Removing the stale-response check, cache clear or eviction in separate
test copies caused the respective assertions to fail.

## Decision and reproduction

Keep protocol v1 and full `view.molsys` semantics. First profile native
model updates, representation rebuilds and geometry reuse on seeks.
Then test a bounded native model cache with exact atom correspondence,
including edits and repeated indices. The experiment here does not
qualify production streaming, sequential sources or a change to the
[public residency contract](../pending_proposals/post_1.0/structure_windowing_and_lazy_materialization.md).
The [topology adoption targets](../next_tag_0_25.md#topology-transport-decision)
are independent. No replacement codec was measured here.

Verify the [shared directory](../development_data.md#verify-inputs-from-a-clone)
and its inner manifest first. Run from `molsysviewer/js` in the development
environment with installed npm dependencies. Use a fresh process for
each case and repetition. The two modes use the same shared fixture files.
Without the fixture variable the runner calls the Python builder. A
reused manifest retains the original preparation times.

```bash
export MOLSYSVIEWER_SCALE_FIXTURES=/fast_data_2/MolI/molsysviewer/local_data/qualification/pre-1.0/2026-12-11-scale/fixtures
for size in large xlarge
do
    MOLSYSVIEWER_SCALE_MATRIX="${size}:10" npm run bench:representative-scale
    MOLSYSVIEWER_SCALE_MATRIX="${size}:10" MOLSYSVIEWER_SCALE_WINDOW=1 npm run bench:representative-scale
done
```
