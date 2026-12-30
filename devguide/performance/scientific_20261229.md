# Scientific operations and history in MolSysViewer

**December 29, 2026.** P5 used three independent JupyterLab kernels
and three fresh Python workers per benchmark case on Ixtlilton.
The live runs used the software renderer and a 1008 × 480 canvas.
The [shared records](../development_data.md#december-29-scientific-operations)
retain the raw clocks and scientific checks.

## Pentalanine in a live notebook

The [fixture](../../tests/_jupyter_scientific_timing.py) loads source
frames 0, 8 and 3 at 10, 90 and 40 ps. MolSysMT computes Buch candidates
with a 0.40 nm cutoff and periodic wrapping disabled. The three frames
have 20, 25 and 20 occurrences. The first hydrogen is atom 7. Expanding
its group selects atoms 6 through 15. The query returns five occurrences
from each of frames 2 and 0 in that order.

The [browser probe](../../tests/_jupyter_scientific_timing.mjs) observes
the draw requested by a live visual-state capture after each visual
operation. Its clock includes the wait for that barrier. The kernel
measures only the named operation. The round trip includes the kernel
request, any barrier and the reply. Each entry below is the median
of one observation per launch in ms.

| Action | Python | Capture request to draw | Round trip |
| --- | ---: | ---: | ---: |
| Calculate | 220.3 | – | 345.8 |
| Attach | 1.2 | 8.0 | 111.9 |
| Show | 21.8 | 336.8 | 536.7 |
| Expand selection | 28.4 | 1092.6 | 1203.9 |
| Query | 4.1 | – | 22.0 |
| Undo | 177.2 | 30.7 | 661.9 |
| Redo | 217.3 | 266.7 | 931.1 |
| Edit | 29.3 | 112.9 | 298.9 |
| Seek to index 2 | 3.8 | 480.8 | 599.5 |

Undo removed the selection and Redo restored it. Moving atom 7 by
1 nm along x in frame 0 invalidated that frame and cleared both history
stacks. The active analysis retained coverage of frames 1 and 2.
A second real result computed before the edit was rejected at publication
with the earlier system revision. The detached original remained intact.

The [verifier](../../devtools/benchmarks/scientific_receiving.py)
checks all 62 coordinates at each visual step, the selected structure,
contact endpoints in Å, query identity, coverage and the revision
change. Each launch closed its view and released the process tree.
Investigate the selection barrier and actual presentation on hardware.
The live series used the package before the history optimization.

## Contact density and relation reuse

The [detector](../../devtools/benchmarks/interactions_detector.py)
used the full 5000-frame peptide with the default cutoff and periodic
wrapping. Each run found 2248 occurrences, seven with nonzero image
offsets. The three calculations took 4.84, 4.44 and 4.70 s. The
warm query for one atom across three frames took 0.87, 0.72 and
0.81 ms at the median. Each whole-trajectory atom query returned
234 occurrences in 1.05, 0.98 and 1.16 ms.

The [residency probe](../../devtools/benchmarks/interactions_residency.py)
uses synthetic observations. Both patterns have 22495 occurrences.
The within-selection trajectory query returns all of them. With six
distinct relations its median times were 6.49, 5.28 and 5.58 ms.
With 22495 distinct relations they were 773, 820 and 770 ms.
The single-atom, single-frame query took less than 1 ms in all six
runs. Profile the wide query and its provider separately before
assigning the cost to a component.

## Scene history

The [history probe](../../devtools/benchmarks/scene_history_memory.py)
records 25 public selections with delivery suppressed. The large
case begins with a literal colour on each of 104856 atoms. Its 64 MiB
budget retained 15 entries totalling 64699053 bytes in all six runs.
Clearing the history removed every entry. The ordinary 2882-atom
case retained all 25 entries, totalling 30575 bytes.

| Case | Before in ms | After in ms |
| --- | ---: | ---: |
| Ordinary | 176.3 / 186.9 / 161.3 | 166.8 / 157.2 / 160.4 |
| Literal colours | 46007 / 42213 / 45808 | 30041 / 29724 / 31878 |

The [state exporter](../../molsysviewer/viewer/state.py) now resolves
NumPy once per export and returns built-in scalars directly. The large
case took **34.4% less time** at the median. The final cost was still
about 1.2 s per selection. Retained RSS growth was 130.7–132.0 MiB
before and 129.7–132.0 MiB after. The two diagnostic profiles also
checked Undo, Redo, the full colour mapping and checkpoint sizes.
The profiles used independent source IDs. Keep the separate timings
for export, encoding and decoding as diagnostic observations.

## Replay

Start at the repository root with the [isolated environment](studio_181l_20261229.md#repeat-the-studio-observation)
through the PYTHONPATH export. Use the verified PyUnitWizard 0.29.7
wheel, MolSysMT 9c862563, Recorda 90017534 and the same software
renderer settings. Review the shared scripts before executing them.

```bash
set -euo pipefail
data=/fast_data_2/MolI/molsysviewer/local_data
study=qualification/pre-1.0/2026-12-29-p5-science
P="$data/$study"
rg "  $study/SHA256SUMS$" devguide/development_data.sha256 | (cd "$data" && sha256sum -c -)
(cd "$P" && sha256sum --check --quiet SHA256SUMS)
python -B -m devtools.benchmarks.scientific_receiving "$P"/live{1,2,3} |
    python -B -c 'import json,sys; assert json.load(sys.stdin)==json.load(open(sys.argv[1]))' "$P/summary.json"
PYTHONPATH="$PWD" python -B "$P/challenges.py.txt" "$P" |
    python -B -c 'import json,sys; assert json.load(sys.stdin)==json.load(open(sys.argv[1]))' "$P/challenges.json"
```

For new observations use the driver at 36d240bd with the original
package. Repeat the history workers at 43fcc9ec for the changed
exporter. Use a fresh scratch directory and one worker at a time.

```bash
for i in 1 2 3; do
    for case in ordinary literal-overlay; do
        python -B -m devtools.benchmarks.scene_history_memory --case "$case" --worker
    done
    python -B -m devtools.benchmarks.interactions_detector
    for pattern in reuse churn; do
        python -B -m devtools.benchmarks.interactions_residency --case small --pattern "$pattern"
    done
    python -B tests/_jupyter_live_capture.py --profile scientific-timing --output "$W/live$i"
done
python -B "$P/history.py.txt"
```
