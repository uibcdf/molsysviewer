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

## Physical GPU follow-up on December 15

[The EGL benchmark](https://git.uibcdf.org/MolI/molsysviewer/commit/e824797d4513001a6e75012b2abae8f7504196c3)
reuses both December 11 ten-frame supercells. Keep their original
array-native metadata and binary planes. The displacement is synthetic.
There is no measured time axis. Use the [shared receipts](../development_data.md#december-15-physical-trajectory-measurements)
to repeat the checks without building either supercell.

Each size ran in three fresh Chrome 159.0.8154.58 processes on Ixtlilton,
ANGLE EGL, GeForce RTX 2080 Ti, 580.196.07, Mol* 5.13.1 from npm, Node
24.22.3, CPU affinity 0–7 with a four-CPU quota, 12 GiB service ceiling,
1920 × 1080 and DPR 1. Verify the actual renderer before loading.
The direct [driver](../../molsysviewer/js/tests/perf/representative-scale.perf.ts)
refused a deliberately wrong GPU model. With the GPU variable unset the
small 2,882-atom software control still completed nine draws through
SwiftShader without an orbit. The software and hardware setups differ
in resource limits, viewport and Chrome version. Do not compute a
speedup from the December 11 table.

| Atoms | First draw, s | First visit, ms | Revisit, ms | Revisit command, ms | To spacefill, ms | Orbit p95, ms | Sampled peak RSS, MiB |
| ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: |
| 104,856 | 20.84 | 289.6 | 287.4 | 277.8 | 544.8 | 17.0 / 17.1 / 17.1 | 2,855 |
| 314,568 | 62.41 | 844.5 | 887.1 | 873.3 | 2,038.2 | 17.0 / 17.0 / 16.9 | 5,558 |

The first draw excludes the separately recorded fetch and decode.
Navigation uses the initial representation and the same seven jumps
as above. All table values except the three individual orbit percentiles
are medians of per-launch values. There are five new visits and two
revisits per launch. The median time between command completion and
confirmed draw across those seven jumps was 9.6 and 10.0 ms. The
[offline check](../../devtools/benchmarks/trajectory_orbit.py) reads
the source bytes independently for the three probe atoms on each draw.
Changing both the observed and expected coordinates to the same stale
values fails that check.

Only after the last jump, switch to medium spacefill. Check the native
cell, visibility and render objects on frame 6. Rotate position and up
around the world Y axis. After ten warm-up steps, each of 100 intervals
ends on a fresh idle draw. Check the applied camera, frame and model
identity throughout. The 104,856-atom orbit met the proposed 33.3 ms
application target. These intervals exclude display presentation.

The process-tree RSS sampler reported no missed reads. All five weak
references survived while pinned and cleared after release in every run.
RSS includes shared pages. A separate 250 ms device monitor recorded
GPU 0 free memory, starting near 1,878 MiB and reaching minima of
1,308 and 1,225 MiB. Its stop at 750 MiB was never triggered. These
are shared-device readings. Neither they nor WebGL logical bytes
give a process-specific peak VRAM measurement. The service memory peaks
were 2.1 and 4.7 GiB at most. Size the next stress experiment before
trying a million atoms. Neither the builder nor the browser has a
measured budget at that scale.

### Revisiting confirmed frames

In a separate series at 104,856 atoms, keep the original representation
and run the seven initial jumps. Before switching to spacefill, repeat
9, 5, 0, 1, 9, 4, 6, 0, 5, 6 once to warm the route and ten times for
measurement. The [probe](../../molsysviewer/js/tests/e2e/harness.ts)
measures the one Mol* `Update Tree` task invoked through
`plugin.runTask` during each frame command. It rejects missing or
multiple updates and restores the method before the orbit. The
[handler](../../molsysviewer/js/src/managers/handlers/trajectory-handlers.ts)
sets the model index through this task. The installed Mol* 5.13.1
`mol-state/state.js` includes waiting in the state update queue in
that interval. This measures elapsed time, including asynchronous work.

| Launch | Same model on return | Task p95, ms | Command p95, ms | Confirmed draw p95, ms | Median task share of draw time |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 100 / 100 | 279.0 | 279.4 | 282.7 | 98.6% |
| 2 | 100 / 100 | 294.8 | 295.0 | 298.6 | 98.6% |
| 3 | 100 / 100 | 286.9 | 287.1 | 290.6 | 98.6% |

Each row uses 100 samples. Task, command and draw intervals overlap.
The median gap from command completion to confirmed draw was 3.5 ms
in every launch. The same six source indices were visited repeatedly.
A weak reference to the prior model at each index resolved to the
current object on all 300 returns. Reusing those objects did not bring
the draw p95 below the proposed 100 ms. The matching model alone
does not prove reuse of a structure, representation or GPU geometry.

Next, separate time waiting for the state queue from transform,
representation and geometry updates inside Mol*. Compare the same
route before changing any caching policy. Repeat the longer series at
314,568 atoms separately. Preserve exact source-plane checks, including
the negative control that substitutes coordinates from an earlier draw.
### Reproduce the EGL runs

Verify the shared manifests and select `MolI_dev@3.14` as above. Use
a fresh output directory and a new process per launch. Example from
`molsysviewer/js` on the same qualified host, after setting `out` to
an absolute task directory.

```bash
set -eu
export PW_CHROMIUM_BIN=/usr/bin/google-chrome
export MOLSYSVIEWER_SCALE_FIXTURES=/fast_data_2/MolI/molsysviewer/local_data/qualification/pre-1.0/2026-12-11-scale/fixtures
export MOLSYSVIEWER_SCALE_GPU='GeForce RTX 2080 Ti'
npm run build:harness
./node_modules/.bin/esbuild tests/perf/representative-scale.perf.ts --bundle --platform=node --format=esm \
    --outfile=tests/perf/representative-scale.perf.js --external:playwright --external:chromium-bidi/*
for trial in large xlarge revisits; do
    size="$trial"
    unset MOLSYSVIEWER_SCALE_REVISITS
    if test "$trial" = revisits; then
        size=large
        export MOLSYSVIEWER_SCALE_REVISITS=1
    fi
    export MOLSYSVIEWER_SCALE_MATRIX="$size:10"
    mkdir "${out:?}/$trial"
    for run in 1 2 3; do
        node tests/perf/representative-scale.perf.js > "$out/$trial/run-$run.json"
    done
    python -B ../../devtools/benchmarks/trajectory_orbit.py "$MOLSYSVIEWER_SCALE_FIXTURES" \
        "$size" "$out/$trial" > "$out/$trial/summary.json"
done
```

For the original device monitor, sample `nvidia-smi -i 0 --query-gpu=memory.free --format=csv,noheader,nounits -lms 250`
in parallel with each Node child. The monitor stops with that child.
Check host headroom before every launch. Reject a mismatched physical
device, incomplete samples or an unexpected surviving reference.
The strict standalone TypeScript check of the benchmark entry and
imports still reports 95 pre-existing diagnostics in the harness and
native picking scenarios. The list compared equal before and after
the orbit change, and after ignoring shifted line numbers for the
revisit extension. The esbuild and real browser runs are separate evidence.

The [revisit extension](https://git.uibcdf.org/MolI/molsysviewer/commit/6d406e7d95c08d15dcac880081c66bc591de850f)
and the earlier rendering diagnostics passed the combined source
selection below on Ixtlilton. There were 508 passes and the
Windows-only memory check was skipped. Hosted CI was skipped for
the incremental commits. Use the same development environment from
the repository root.

```bash
export MOLSYSVIEWER_RENDERING_DATA=/fast_data_2/MolI/molsysviewer/local_data
export MOLSYSVIEWER_PUBLICATION="$MOLSYSVIEWER_RENDERING_DATA/qualification/pre-1.0/2026-12-15-181l-publication/publication-egl"
python -B -m pytest --receptor=llm tests/test_rendering_181l.py tests/test_e2e_reliability.py \
    tests/test_reporting_protocol.py tests/test_representative_scale_benchmark.py tests/test_structure_scale_budget.py \
    tests/test_tctim_figure_evidence.py::test_reopened_tctim_matches_geometric_reference_and_rejects_changed_coordinates
```
