# Opening and tab defaults, December 26

**C5 is verified. Keep the existing defaults.** The optional typed
topology protocol and collection cache remain available to developers.
Neither experimental flag is set for users. All six tab series met the
existing resource and time budgets. All six missed the one-second p95
goal. Both large systems missed the 30% first-draw improvement goal.

The [offline comparison](../../devtools/benchmarks/opening_comparison.py)
replayed twelve HP35 openings, 180 tab switches and six independent
serializer processes from [C1](opening_baseline_20261226.md),
[C2](typed_topology_20261226.md) and [C4](topology_reuse_20261226.md).
The linked reports contain the trial values, providers and commands.
This comparison reuses development measurements on the same host.
It does not certify a release build.

## First display

Each cell below uses three separate JupyterLab kernels per size and
revision. All three C2 draws were faster than the fastest corresponding
C1 draw. The times in seconds start at cell dispatch. C2 combines typed
topology with improvements in session identity handling. The
[isolated preparation measurements](topology_reuse_20261226.md#ten-structure-hp35-sessions)
do not include transport, browser reconstruction or drawing.

| Atoms | C1 median draw | C2 median draw | Reduction | Goal | C1 median hit | C2 median hit |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 104,856 | 15.32 | 13.96 | 8.86% | 10.72 | 15.49 | 14.16 |
| 314,568 | 30.19 | 23.81 | 21.12% | 21.13 | 30.24 | 23.99 |

The maximum observed process-tree RSS rose by 42.46 MiB and 100.10 MiB.
The remaining columns are maxima per series. Heap is the browser
measurement after closing and collection. These peaks can occur at
different times.

| Atoms | Revision | Tree MiB | Browser MiB | Kernel MiB | Heap MiB | WebGL MiB | Objects |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 104,856 | C1 | 2,476.13 | 1,652.12 | 603.76 | 85.99 | 170.97 | 25 |
| 104,856 | C2 | 2,518.59 | 1,652.52 | 601.11 | 85.99 | 170.97 | 25 |
| 314,568 | C1 | 3,322.08 | 2,079.27 | 1,042.36 | 86.34 | 175.41 | 73 |
| 314,568 | C2 | 3,422.18 | 2,025.05 | 1,061.88 | 86.34 | 175.41 | 73 |

The reducer checked the same source sessions, launch order, renderer,
provider identities, atom and frame counts, four coordinate samples,
selection `[5, 15]`, section planes, canvas size, scene and fixed
cameras, and both PNGs. It also checked the first molecular hit's model,
instance and group. A renderer object ID belongs to one allocation.
A hit confirms picking readiness. The sampled coordinates and selection
provide separate atom evidence. Every run passed the existing view and
process disposal checks.

## Returning to a tab

The 30 switches per series gave the following nearest-rank p95 times.
Only the four C4 rows share the same package source and runtime. Read
the other two as earlier measurements.

| Run | Median, ms | p95, ms |
| --- | ---: | ---: |
| C1 | 1,266.00 | 1,869.65 |
| C2 | 1,202.40 | 1,582.02 |
| C4 v1 | 1,288.29 | 1,811.83 |
| C4 v1 with reuse | 1,297.13 | 1,550.27 |
| C4 v2 | 1,300.76 | 1,711.68 |
| C4 v2 with reuse | 1,288.51 | 1,731.61 |

Keep the source-order correction, checked identity reuse and opening
cancellation in the ordinary path. Keep the protocol experiment off
because the combined changes missed the targets and increased peak
tree RSS. Keep the collection experiment off because the first
preparation costs more at the median and the repeated end-to-end
results vary by protocol. A future change of default needs independent
repeats with the same camera, atom, selection, image, pick and disposal
checks on the actual candidate. Cache-hit image and pick equivalence
remain unmeasured. Profile controller construction, staged draws and
replay next time this work is reopened. The previous two-controller trial
exceeded the WebGL budget.

## Replay on Ixtlilton

Use `MolI_dev@3.14` from the repository root. This reads the retained
records without opening a browser or starting a kernel. Verify the
[pinned manifests](../development_data.sha256) before reading the
measurement files. The last command emits the complete comparison.

```bash
set -euo pipefail
data=/fast_data_2/MolI/molsysviewer/local_data
series=()
for case in opening-baseline typed-topology topology-reuse; do
    study=qualification/pre-1.0/2026-12-26-$case
    grep "  $study/SHA256SUMS$" devguide/development_data.sha256 |
        (cd "$data" && sha256sum --check -)
    (cd "$data/$study" && sha256sum --check --quiet SHA256SUMS)
    series+=("$data/$study")
done
python -B -m devtools.benchmarks.opening_comparison "${series[@]}"
```

A valid comparison can report a missed target. Check the target fields
and `all_switch_budgets_met` separately. The comparison refuses
incompatible runs. The [portable tests](../../tests/test_opening_comparison.py)
include faster but incorrect scenes. Separate edits to disposable copies
of the receipts confirmed rejection of a changed host, image, selection,
retained bytes, surviving process, wrong HP35 session and reused
controller. Restoring those records reproduced the original result.
