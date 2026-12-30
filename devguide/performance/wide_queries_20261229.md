# Wide interaction queries and OpenCASTp in JupyterLab

The [scientific study](scientific_20261229.md) left two P5 questions.
A wide selection spent most of its time in MolSysMT membership tests.
OpenCASTp accepted selection changes while a calculation was pending
and discarded the cancelled result. The first live selection was slow
enough to warrant a separate measurement.

## Interaction queries

Keep MolSysViewer at `c64e35f0`. The synthetic series has 62 atoms,
5,000 structures and 22,495 hydrogen-bond occurrences. With a warm
index, changing from six recurring relations to 22,495 distinct ones
raised the public query median from 5.67 to 740.62 ms. The direct
MolSysMT call took 5.71 and 746.46 ms respectively. Each of the three
separate profiles counted 22,495 calls to NumPy `isin`, accounting
for 78.6–79.0% of the profiled time in the distinct case.

MolSysMT integrated [PR #825](https://git.uibcdf.org/MolI/molsysmt/pulls/825)
in `44d1c867`. It batches membership tests over the candidate spans
and reduces by relation. A complete atom axis can use the full set
directly. The [development receipt](https://git.uibcdf.org/MolI/molsysmt/issues/824#issuecomment-22816)
confirms identical bytes for the implementation and its regression
tests in the measured candidate and the integrated tree. MolSysMT
also reported 269 focused tests and 900 comparisons on chained views.

Each column below gives the median across three fresh processes
in milliseconds. Each process ran the cases in table order. The
repeat column uses the median of the next five calls per process.
The first full query on the candidate bypasses index construction.
The first partial query therefore includes the first index build.

| Selection | Base first | Base repeat | Candidate first | Candidate repeat |
| --- | ---: | ---: | ---: | ---: |
| All 62 atoms | 933.483 | 722.323 | 0.891 | 0.519 |
| Within the first 31 | 699.350 | 677.021 | 196.937 | 25.403 |
| Across that boundary | 675.839 | 675.901 | 16.845 | 16.900 |
| Within 31 on five requested frames | 1.291 | 1.039 | 0.860 | 0.817 |
| Atom 0 at frame 0 | 0.841 | 0.850 | 0.698 | 0.749 |

The frame request was `[4999, 3000, 0, 1, 3000]`. Every call passed
the independent occurrence check. Counts and hashes of occurrence
indices, structure indices and evaluated structures matched across
both revisions. The base was `67cffcc13` and the candidate was
`1870b93e`. The separate profiling and notebook runs used
`9c862563` with the same original query implementation.

The MolSysMT interaction tests completed in two batches. The first
reached the time limit after 1,396 completed teardowns. The second
included the interrupted case and the remaining 316. Across 1,713
distinct cases, 1,711 passed and two optional unit cases were skipped.
The separate MolSysViewer selection passed 130 cases, skipped four
and deselected five. Ruff and JavaScript syntax checks passed.
Hosted CI remains pending.

## OpenCASTp with a pending calculation

The `addon-timing` driver at `b053a39c` used OpenCASTp `078140c1`,
181L and three fresh JupyterLab kernels with Chromium and llvmpipe.
The driver holds the provider worker at a gate, selects an atom
and waits for a live capture reply before releasing the calculation.
The native selection matched the requested atom on frame 0 in
each case. The gate gives a deterministic overlap with a pending
operation. It excludes contention from simultaneous scientific work.

| Interval in milliseconds | Median |
| --- | ---: |
| First selection through capture reply | 848.903 |
| Cancellation through caller return | 0.187 |
| Cancelled worker after release | 2769.081 |
| Second selection through capture reply | 71.167 |
| Second worker after release | 2580.748 |
| Second release through accepted return | 2598.246 |
| Python region and sphere publication | 73.763 |
| Browser request through projection and capture reply | 420.900 |

The first selection ranged from 553 to 1,122 ms and the second
from 69 to 78 ms. The first always preceded cancellation. Repeat
with reversed order and a warmed capture to distinguish first use
from cancellation. The projection round trip includes the Python
publication, kernel exchange and draw acknowledgement.

Both workers returned 17 features. The cancelled caller left no
attached result. The second result drew `opencastp:void:1` with the
same 30 atoms in Python and Mol*. The 48 centres and radii matched
the defining tetrahedra. The visible mesh had 46,080 draw indices.
The region and shape disappeared on disable. The frame and molecular
subscription counts went from `[1,1]` to `[0,1]`, back to `[1,1]`
and finally to `[0,0]` on close. All controllers disposed and no
tracked processes survived.

Two setup runs exposed an early subscription check and a scene
change during removal. The driver now reads the public summary
before counting and waits for native removal before freezing the
next scene. A successful setup run also stays outside the sample.
All three measured kernels reported the AnyWidget deprecation
warning for the direct `render` export in OpenCASTp's RegionsPanel.
OpenCASTp [resolved the warning](https://git.uibcdf.org/MolI/opencastp/issues/27#issuecomment-22832)
in `36f73891` and repeated the same control. Physical presentation remains
a separate check.

## Replay

Use the [shared receipt](../development_data.md#december-29-wide-queries-and-opencastp)
from the repository root. Review its scripts before running them.

```bash
set -euo pipefail
data=/fast_data_2/MolI/molsysviewer/local_data
study=qualification/pre-1.0/2026-12-29-p5-query
P="$data/$study"
rg "  $study/SHA256SUMS$" devguide/development_data.sha256 | (cd "$data" && sha256sum -c -)
(cd "$P" && sha256sum --check --quiet SHA256SUMS && python -B verify.py.txt)
```

For fresh observations use the [Studio environment](studio_181l_20261229.md#repeat-the-studio-observation)
with the verified PyUnitWizard 0.29.7 wheel and frozen provider.
Check the revisions and kernel hashes in `inputs.json`. Use a
clean MolSysViewer checkout at the driver commit and an OpenCASTp
source tree at the recorded revision. Run one process at a time.
For the query comparison, prepare two isolated MolSysMT source
trees at the recorded commits with the same verified Rust module.
Keep the Python providers and Recorda fixed. Use fresh output paths.

```bash
export PYTHONPATH="$W/provider:$W/frozen:$PWD"
for pattern in reuse churn; do
    for i in 1 2 3; do
        python -B "$P/query.py.txt" "$pattern" > "$W/$pattern$i.json"
    done
done
for side in control final; do
    for i in 1 2 3; do
        PYTHONPATH="$W/provider:$W/$side:$W/frozen:$PWD" \
            python -B "$P/compare.py.txt" "$W/$side" > "$W/$side$i.json"
    done
done
export PYTHONPATH="$W/provider:$W/frozen:$PWD:$PWD/../opencastp/src"
for i in 1 2 3; do
    python -B tests/_jupyter_live_capture.py --profile addon-timing --output "$W/live$i"
done
```

The notebook checks live module paths and file hashes before
accepting observations. Check the actual runtime and renderer,
then compare the native results and timing distributions against
the receipt. These are development measurements.
