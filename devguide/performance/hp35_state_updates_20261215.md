# HP35 entity identity and repeated seeks on December 15

**A single solvated HP35 has one 605-atom peptide.** It includes both
terminal groups. [45219683](https://git.uibcdf.org/MolI/molsysviewer/commit/452196832d72b935affc16787b24a71c1a85b29a)
passes that identity to Mol* in both MolSys transports. The default
cartoon makes the helices easier to follow. Choose balls and sticks to
inspect the terminal atoms. The peptide retains its full selection in
either style. [The Studio correction](#studio-layout-during-seeks)
brings all three 104,856-atom runs under 100 ms at p95. The plan
sets that [seek target](../pre_1_0_rendering_work_plan.md#speed-and-visual-quality)
at 104,856 atoms. The 314,568-atom runs measure how the same work scales.

## Read the comparison

Verify the [shared data](../development_data.md#december-15-physical-trajectory-measurements).
Open `2026-12-15-hp35-state-egl/peptides/comparison.html` offline to
compare the original PNGs at fixed scale. Switch between the two views
or display them together. The surrounding water still obscures some
detail. We retained the original framing, all water and both ions.

| System | Old polymer / ligand query | Current polymer / ligand query | Opening style |
| --- | ---: | ---: | --- |
| Dialanine | 0 / 10 | 22 / 0 | Balls and sticks in both |
| Pentalanine | 0 / 50 | 62 / 0 | Balls and sticks in both |
| HP35 | 0 / 593 | 605 / 0 | Balls and sticks to cartoon |
| 1TCD control | 3,818 / 0 | 3,818 / 0 | Cartoon in both |

These are source atom counts from the native Mol* queries. In the old
HP35 view the ligand query excluded the 12 atoms of ACE and NME. The
representation labelled Ligand added connected groups and drew all 605.
The old polymer query missed the whole peptide. The 3,762 water atoms
and two ions kept identical membership. All source indices appeared once
and every Cartesian coordinate agreed within 0.0001 Å. The short peptide
PNG pairs were byte identical. The 900 × 600 pixel captures used the same
camera position, target and up vector. The opening camera also agreed.

### Cause and scope

MolSysMT already identified the entity as a peptide. Both browser paths
supplied `atom_site.label_entity_id` without the entity table. Mol*
5.13.1 infers the type of each such entity from the first component in
`mol-model-formats/structure/basic/entities.js`. ACE gave
`non-polymer`. Supplying the polymer type lets Mol* continue past the
cap to infer the subtype `polypeptide(L)` in all three examples.

The [payload contract](../../docs/content/developer/protocol_and_payloads.md#molsys-payload-schema-python--js)
and [shared builder](../../molsysviewer/js/src/plugin/structure.ts)
use the native type and membership. The renderer preserves Mol*'s row
order and other entity types. A cap name alone supplies no evidence.
The change leaves the Python API, atom order, bonds, coordinates and
explicit styles intact. Old payloads without the source type keep their
previous inference. A new export from a materialized MolSys can supply it.

The [browser regression](../../molsysviewer/js/tests/e2e/array-native-load.e2e.ts)
compares both transports, permutes the entity table, checks absent,
nonpeptide and ambiguous assignments and opens a real saved MSV with
explicit balls and sticks. It reads the native hierarchy and rendered
cells. The [Python checks](../../tests/loaders/test_json_molsys.py)
compare all atom assignments with MolSysMT.

## What takes time

The [first revisit series](trajectory_scale_20261211.md#revisiting-confirmed-frames)
found the same models on return. One more launch with the previous
compilation on `3bf1ec48` confirmed 100 of 100 model identities, 278.4 ms
draw p95 and 98.6% median task share. An earlier attempt failed before
Chrome launched because of the socket path length. The retry used
`TMPDIR=/tmp`. A pilot without component labels was excluded.

[819840b2](https://git.uibcdf.org/MolI/molsysviewer/commit/819840b2e8393c28e61b65a41dd40afdf9d8ce36)
observes the data state queue, update boundaries and each cell's
processing-to-ok interval. [29eb6cdd](https://git.uibcdf.org/MolI/molsysviewer/commit/29eb6cdd1160ce2b6847f05e41242f4db7971bcf)
adds separate CPU sampling. The application ships neither observer.
The installed npm package is Mol* 5.13.1, corresponding to upstream
`v5.13.1` at `a4e9cc794`. The separate source checkout on `master`
at `3e4c9b428` supplied no runtime code.

The 24 and 72 copies arise solely from tiling the solvated system for
the [scale benchmark](trajectory_scale_20261211.md#physical-gpu-follow-up-on-december-15).
For each size a fresh build with the current encoder reproduced the
original coordinate and box buffers byte for byte. All earlier metadata
agreed after removing the two additional entity fields. These are ten
structures with synthetic drift. They do not measure molecular dynamics.

The next table precedes the Studio fix. Each timing cell gives three
fresh launches in order. Each launch warmed up with 10 seeks, then
measured 100 more. The p95 uses rank 95 per launch. Other
columns are medians in ms. Component selection precedes the representation
update. The intervals include any intervening browser work. Do not add
separate percentiles or interpret them as CPU time.

| Atoms and opening | Confirmed draw p95 | Structure from model | Peptide component | Peptide representation | Water representation |
| --- | --- | --- | --- | --- | --- |
| 104,856 previous | 285.8 / 286.9 / 286.3 | 0.2 / 0.2 / 0.2 | 11.6 / 11.5 / 11.1 | 212.3 / 213.7 / 209.2 | 31.8 / 29.6 / 31.6 |
| 104,856 polymer | 274.1 / 264.1 / 279.5 | 0.2 / 0.2 / 0.2 | 0.4 / 0.4 / 0.4 | 211.3 / 206.1 / 211.8 | 31.2 / 29.8 / 31.0 |
| 314,568 previous | 901.1 / 864.4 / 877.6 | 0.5 / 0.4 / 0.4 | 34.9 / 33.8 / 33.6 | 650.8 / 637.5 / 639.3 | 99.0 / 95.7 / 102.1 |
| 314,568 polymer | 769.5 / 801.3 / 809.8 | 0.4 / 0.4 / 0.4 | 0.9 / 1.0 / 1.0 | 595.6 / 619.2 / 637.1 | 95.0 / 99.4 / 99.0 |

The original and new openings differ in membership and style. The new
component avoids the connected-ligand query. The lower observed p95
does not establish a faster renderer at equal visual settings. The
subsequent orbit always uses the separate medium spacefill control.
The previous 314,568-atom series had orbit p95 of 16.8, 55.6 and 58.6 ms.
Keep the outliers. A confirmed draw does not measure physical presentation.

All 1,200 timed returns reused the model, all three representations
and their render object IDs. Each representation changed geometry version
on every return. The measured queue depth was zero and activation p95 was
0.1 ms in each launch. The median sampled browser process tree RSS peaks
were 2,847 and 6,072 MiB before, 2,877 and 5,957 MiB after. The lowest
device-wide free memory sample across the twelve launches was 1,226 MiB.
This measure includes other processes. No tracked weak references survived
the disposal checks. With the polymer identity in place, the spacefill
orbit p95 values were 17.2, 17.0 and 17.5 ms for 104,856 atoms and 16.9 ms
in all three larger runs.

The [observer](../../molsysviewer/js/tests/perf/trajectory-tree.ts) reads
the private queue depth in this Mol* version immediately before dispatch.
Activation includes dispatch and bounds queue waiting from above.
The `isUpdating` and cell events reflect serial processing in
`mol-state/state.js`. The same representation and render object IDs can
survive a geometry change. Mol*'s `GeometryState` tracks geometry versions
in `mol-repr/representation.js` and `units-visual.js` checks conformation
before updating geometry. IDs alone cannot establish GPU buffer reuse.

## Independent CPU profiles

In two additional 104,856-atom launches the Chrome DevTools Protocol
profiler ran over only the 100 warmed returns. The verifier rejects
these launches in a matched timing series. Counts include a function
once per sampled stack, even for recursive calls. Stacks overlap.

| Stack | Previous | Current |
| --- | ---: | ---: |
| All samples | 26,336 | 24,331 |
| Unattributed `(program)` | 17,379 | 17,367 |
| `createIntraUnitBondLines` | 2,562 | 2,392 |
| `createIntraUnitBondCylinderImpostors` | 2,069 | 1 |
| `createPolymerTraceMesh` | 0 | 1,427 |

The identifiable geometry work changed as expected. About two thirds
of the samples lack a named JavaScript stack. Keep these samples in
the denominator. The component interval alone cannot assign the
missing time to tessellation, WebGL or the GPU.

## Studio layout during seeks

**Fixed in [c893ccce](https://git.uibcdf.org/MolI/molsysviewer/commit/c893cccee1448c29b624142409889b659debac1c).**
The elapsed interval originally implicated the first representation.
A separate DevTools timeline found that Chrome also performed layout
and paint while that update was pending. With the corrected entity
metadata at 104,856 atoms, 99 layout events had a median of 125.0 ms.
The median of 100 rendering lifecycle events was 190.8 ms. These times
overlap. We retained complete-duration events of at least 0.5 ms,
thread labels and the trace completion status. No reported data loss.
The panel was translated off screen. Its 244,054 descendants still
participated in layout.

A temporary CSS control hid the panel for 30 seeks, then just the group
strips for 30. Excluding each changeover, median confirmed draws fell
from 255.8 to 61.7 and 63.8 ms and returned to 267.7 ms on restoration.
A diagnostic callback in that first control held the controller after
disposal. Exclude it from retention and matched results. A second probe
released its hooks and found no survivors. The group panel's layout
containment alone left a 255.7 ms median. The mutation observer saw
a text change inside a Studio tab at each step.

`InteractionsPanel.setFrame` refreshes the interaction summary.
Setting `textContent` on the unchanged count replaced its text node.
The [badge setter](../../molsysviewer/js/src/ui/group-panel.ts) now
writes only a changed value. The full hierarchy stays mounted. No
CSS overrides, hidden controls, skipped scientific refreshes or new
caches are involved. In a standards-mode pentalanine page, three steps
with the old compiled code replaced the zero counter three times, both
open and closed. The new code replaced it zero times. Both bundle hashes
matched the respective timed series. The [periodic interaction regression](../../molsysviewer/js/tests/e2e/interactions-subpanel-scenarios.ts)
checks the change from zero to one, stable text node identity across
seeks, confirmed native frame and expected geometry in original and
restored scenes.

| Atoms | Before fix, draw p95 (ms) | After fix, draw p95 (ms) | After fix, median peptide update (ms) | After fix, median water update (ms) |
| --- | --- | --- | --- | --- |
| 104,856 | 274.1 / 264.1 / 279.5 | 81.0 / 78.1 / 79.6 | 19.8 / 20.0 / 20.0 | 30.9 / 31.3 / 31.9 |
| 314,568 | 769.5 / 801.3 / 809.8 | 227.3 / 244.1 / 229.7 | 57.8 / 58.4 / 58.0 | 96.3 / 106.2 / 102.4 |

These six launches used the same polymer fixtures, automatic styles,
GPU and route as the six immediately before the fix. The median of the
three draw p95 values fell 71.0% for the smaller case and 71.3% for the
larger one. Each of the 600 returns retained model and render object IDs
and changed geometry versions. There were no tracked survivors. The
median sampled browser process tree RSS peaks were 2,819 and 5,269 MiB.
The spacefill orbit p95 values were 16.8 / 16.9 / 17.2 ms and
16.9 / 17.0 / 16.9 ms. All three 104,856-atom runs met the proposed
33.3 ms orbit target. None reached the 16.7 ms stretch target.

The independent trace at 104,856 atoms repeated 100 rendering lifecycles.
Their median fell from 190.8 to 4.1 ms. The second trace had no layout
or paint event above the 0.5 ms recording threshold. The first had
99 layout and 198 paint events. These results apply to this Chrome
route with the panel collapsed. The separate pentalanine check verifies
DOM identity with the panel expanded without making a timing claim.

## Water lines and points

One separate launch on [fbdff68c](https://git.uibcdf.org/MolI/molsysviewer/commit/fbdff68c3a9e1db4b1c197c182f5f395064a858b)
kept the original automatic style and all 314,568 atoms. The 270,864
water atoms use two visuals. After ten warm-up steps, their serial
updates took **80.5 ms for intra-unit bond lines and 10.4 ms for
element points** at the median of 100 returns. The water cell took
91.65 ms at the median. The median of the per-step line fractions
was 88.0%. These intervals include browser work during the update.
Use the three launches without the per-visual probe above for comparisons.

The disposable harness timed each active child around
`createOrUpdate(...).runInContext(runtime)` in the installed
`mol-repr/representation.js`. The probe recorded the visual name,
atom count and times relative to the same state task. It changed
neither the installed package nor the application. The
[test](../../tests/test_representative_scale_benchmark.py) requires
each pair of intervals to fit within the water update. All load,
navigation, style and 110 revisit witnesses agreed with the first
verified Studio control. No tracked references survived. The
diagnostic uses a distinct schema excluded from matched timing series.

The [December 16 comparison](hp35_studio_20261216.md#water-geometry)
separates line geometry construction in
`mol-repr/structure/visual/bond-intra-unit-line.js` and
`visual/util/link.js` from the remaining visual update. Keep the
full solvent and check colors, geometry, ownership and picking before
considering reuse. [First mount and expansion](hp35_studio_20261216.md#first-mount-and-expansion)
now have separate measurements. The unchanged badge leaves the size
of the hierarchy intact. Measure
physical presentation on a separate route.

## Reproduce

Use the [original host safeguards and build commands](trajectory_scale_20261211.md#reproduce-the-egl-runs)
in `MolI_dev@3.14`. Pick the recorded revision for each compilation.
Verify the shared manifests before opening the files. The observer
and verifier use the original ten-frame order and compare the first,
middle and last atom at every draw with the source float32 plane.
The [paired test](../../tests/test_representative_scale_benchmark.py)
also checks the full binary planes, topology, entity membership and
atom counts across all copies.

For the old opening, run the harness from `819840b2` and use
`2026-12-11-scale/fixtures`. For the new opening use `45219683`
and `2026-12-15-hp35-state-egl/polymer/fixtures`. Repeat on `c893ccce`
with the very same polymer fixtures to measure the Studio change. Set
`MOLSYSVIEWER_SCALE_FIXTURES` to the absolute fixture root, select
the same named GPU and set `out` to a new absolute output directory.
Run from `molsysviewer/js` after building the harness and benchmark.

```bash
set -eu
export MOLSYSVIEWER_SCALE_REVISITS=1 MOLSYSVIEWER_SCALE_STAGES=1
unset MOLSYSVIEWER_SCALE_CPU_PROFILE
for size in large xlarge; do
    export MOLSYSVIEWER_SCALE_MATRIX="$size:10"
    mkdir "${out:?}/$size"
    for i in 1 2 3; do
        node tests/perf/representative-scale.perf.js > "$out/$size/run-$i.json"
    done
    python -B ../../devtools/benchmarks/trajectory_orbit.py "$MOLSYSVIEWER_SCALE_FIXTURES" \
        "$size" "$out/$size" > "$out/$size/summary.json"
done
```

To collect a separate CPU profile, build on `29eb6cdd` with the old
fixtures or on `45219683` with the new ones. Use `large:10` with both
switches above and set `MOLSYSVIEWER_SCALE_CPU_PROFILE` to an unused
absolute file name. Run one process into its own result directory.
From either shared `cpu/` directory run
`python -B summarize.py.txt | diff - counts.json`.

The paired PNG probe uses the installed dependency and the normal
component-cache build plugin at `45219683`. Copy `peptides/*.txt` into
a disposable directory, stripping the final `.txt` from each file.
Export its absolute path as `W`. From the checkout root run
`PYTHONPATH="$PWD" python -B "$W/source.py"`, then from
`molsysviewer/js` run `PW_CHROMIUM_BIN=/usr/bin/google-chrome node "$W/compare.mjs"`.
The `auto` control omits the optional type column. The `polymer` case
uses the complete new payload without overriding any native method.
Both use the automatic opening style. Compare `selections.json` and
the PNGs. The controller checks source indices and coordinates before
each export. Keep the independent native controls and the browser
suite separate from human visual receiving.

For the browser timelines use the full harness at each revision,
`45219683` and `c893ccce`. The diagnostic source in
`diagnostics/trace-build.py.txt` emits a temporary TypeScript entry
from `molsysviewer/js` with `W` pointing to disposable scratch.
Bundle its standard input from `tests/perf` with esbuild's TypeScript
loader, Node platform and ESM format, keeping the resolved Playwright
entry external. Run the temporary entry from `molsysviewer/js` with the
same switches as CPU sampling. Its profile file receives the filtered
timeline. Recount events in either `timeline/` with the same
`summarize.py.txt` command as above. The CSS controls used separate
callbacks in place of that trace. Never include them with timed launches.

For the pentalanine mutation control copy both `mutation` scripts without
their final `.txt` into `W`. Copy `before.sha256.txt` and `after.sha256.txt`
to `$W/auto/compiled.sha256` and `$W/badge/compiled.sha256`, respectively.
Use the same Python and Node working directories as for the PNG probe.
The script compares the production source on `c893ccce` with a build
that reads only the badge module from `45219683`. Both builds must
match the independently recorded harness hashes.

For the [water diagnostic](../development_data.md#december-15-hp35-water-diagnostic)
verify the source checksums from `molsysviewer/js`. Copy
`build.mjs.txt` and `observer.py.txt` into empty scratch as
`build.mjs` and `observer.py`. Export the absolute scratch path as
`W`. Keep the physical GPU, polymer fixture root and safeguards
above. The driver resolves Playwright from the current package, so
the compiled driver digest depends on the absolute checkout path.

```bash
export MOLSYSVIEWER_SCALE_MATRIX=xlarge:10
export MOLSYSVIEWER_SCALE_REVISITS=1 MOLSYSVIEWER_SCALE_STAGES=1
unset MOLSYSVIEWER_SCALE_CPU_PROFILE
node --input-type=module < "$W/build.mjs"
python -B "$W/observer.py" water 1 1
```

Use `MOLSYSVIEWER_RENDERING_DATA` set to the shared root and run
`python -B -m pytest --receptor=llm tests/test_representative_scale_benchmark.py`
from the checkout root to check the saved evidence. This passed 11
tests with the Windows-only memory API check skipped.

## Validation on Ixtlilton

The two original 181L references and all six follow-up directories
[reopened independently](181l_publication_20261215.md). The latter
six also passed the producer fingerprint check. At `c893ccce` three
fresh EGL launches of each view reproduced their respective decoded
RGBA digests. The new MSV and PNG pairs passed independent verification.
Ordinary median render time was 368.7 ms. Publication median total time
was 446.0 ms including the key and callouts. Both scientific identities,
the 53 lining atoms, both mouths, fixed cut and projected Asp10 O were
checked again. Blind human reading remains open.

Source checks used the same development environment and shared roots
as the [earlier combined selection](trajectory_scale_20261211.md#reproduce-the-egl-runs).
The following selections overlap. Keep their counts separate.

* 99 passed for loaders, chemical-state projection, active selections,
  session bundles, loading, geometry and scene identities. The tests
  emitted four incompatible-box and four dropped-attribute warnings.
* 575 passed across 181L, TcTIM, pocket sections, reporting, browser
  reliability, structure budgets, camera intent, PNG and Movie ownership.
  The opt-in Qt and live-kernel checks were skipped. A restricted run
  first timed out waiting for a cross-thread Movie pause. Its reply
  future had completed and the scene lock was free. An independent
  Python socket-pair send failed with EPERM, including on the asyncio
  wake-up socket. The same send and test selection passed on the host
  without changing Movie or its deadlines.
* 467 passed for representative scale, guide links and architecture,
  reporting and browser fixture cleanup. The Windows-only process
  memory API check was skipped.
* The TypeScript project check, runtime build and unit bundle passed.
  The independent strict check of the benchmark and its test imports
  kept the 95 pre-existing diagnostics of `3bf1ec48`. The two modified
  browser test entries passed their separate strict checks. Real
  Chromium checks covered array loading, HP35 recovery, repeated chain
  labels, permuted source indices, group selection and label badges.
* The periodic checks and all ten interaction families passed on the
  original and restored scenes. The direct test took 401.4 s with a
  quota that changed from two to four CPUs. The registered
  `interactions-geometry` case on eight CPUs took 247.0 s within its
  360 s limit. The service peaked at 2 GiB with zero swap usage.

Hosted CI and the complete release matrix remain outstanding.
