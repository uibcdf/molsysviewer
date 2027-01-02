# PharmacophoreMT discovery and the first aromatic result

**January 2, 2027. Provider experiment for [PharmacophoreMT #227](https://git.uibcdf.org/MolI/pharmacophoremt/issues/227).**
The [shared receipt](../development_data.md#january-2-pharmacophoremt-discovery)
contains the patch, measurements and replay scripts. The provider
changes were confined to a temporary source export.

## Decision

The prototype brings the first selection forward by about 0.4–0.5 s
in both import orders. The first aromatic result takes almost the
same cumulative time. The first workspace access now pays for most
of the deferred work. Offer the patch for review with that trade-off
and retain the existing registration order.

Discovery needs the provider version. Importing the provider loads
the model dispatcher and validation. Validation reaches screening
and the modeler. Deferring only the dispatcher still loaded the
modeler. The patch defers both public exports and keeps the unit
policy at package import. The add-on resolves its panel, payload
and render exports on demand. Its state factory constructs the
workspace on first access. Cleanup uses a weak reference to the
existing workspace so disabling an unused add-on does not create one.

## Results

Linux, Python 3.14.10 on Ixtlilton. MolSysViewer `9b49270d`,
MolSysMT `cdeb956ec`, PharmacophoreMT `12dd65fc`, PyUnitWizard
`0.29.8+1.g0185077`. Each row is a median of three fresh processes
on CPU 5 with one numerical thread. The clock starts before either
import. The direct path selects six benzene atoms, accesses the
workspace, builds the model, shows it and evaluates the aromatic
match. The second path first queries counts, form and distance as
in the [earlier study](first_scientific_use_20270101.md).

| Path and first import | Variant | Empty view, ms | Selection, ms | Workspace ready, ms | First match, ms |
| --- | --- | ---: | ---: | ---: | ---: |
| Direct, MolSysViewer | Original | 4,173 | 5,133 | 5,134 | 5,439 |
| Direct, MolSysViewer | Deferred | 3,563 | 4,653 | 5,058 | 5,364 |
| Direct, add-on | Original | 4,096 | 5,055 | 5,056 | 5,362 |
| Direct, add-on | Deferred | 3,549 | 4,647 | 5,039 | 5,335 |
| Counts and distance, MolSysViewer | Original | 4,141 | 5,118 | 5,918 | 5,972 |
| Counts and distance, MolSysViewer | Deferred | 3,510 | 4,597 | 5,800 | 5,856 |
| Counts and distance, add-on | Original | 4,090 | 5,043 | 5,829 | 5,882 |
| Counts and distance, add-on | Deferred | 3,586 | 4,679 | 5,875 | 5,934 |

With MolSysViewer first, the direct entry-point interval fell from
995 to 201 ms. With the add-on first, the entry point was already
loaded when discovery began. Direct match times overlap across
variants. The 24 probes checked 2,447 distinct file paths and their
hashes. All loaded six add-ons, preserved the same molecular identity,
matched the six atoms and removed the overlay and subscription.

Four fresh JupyterLab kernels, one per variant and import order, used
Chromium with ANGLE and Mesa llvmpipe. The first request through
the acknowledged draw took 484 → 925 ms with MolSysViewer first
and 534 → 1,026 ms with the add-on first. The live controller
showed the disk mesh with draw count 1,152 on frame zero. The six
selected atoms remained marked and disabling the add-on removed
the mesh. These are individual observations. The 80 integration
tests and 63 dispatch and reference-ligand tests passed.

## Placement and comparison ownership

The placement receiver checked `sys.modules` for the Rust extension
before any operation required it. An empty view reproduced the
missing module with both providers. The [notebook fixture](../../tests/_jupyter_point_placement_tabs.py)
now imports the extension before verifying its origin and digest.
The real tab switch cancelled the draft in A and allowed exactly one
commit in B. The corrected test passed with the original provider.

The [comparison tab action](../../molsysviewer/viewer/panel_actions/comparison_tabs.py)
copies one structure under the source guard and checks membership
again before installation. [Scene restoration](../../molsysviewer/viewer/scene.py)
validates both columns of the explicit map for range and uniqueness.
The [browser controller](../../molsysviewer/js/src/managers/viewer-controller.ts)
converts reference loci to source indices and maps the right column
to the left. The [selection controller](../../molsysviewer/js/src/managers/active-selection.ts)
builds the primary loci. [Python View](../../molsysviewer/viewer/core.py)
owns history and sends the accepted selection back to every endpoint.
The controller retains the original right pick during that projection.

The [comparison browser test](../../molsysviewer/js/tests/e2e/trajectory-comparison.e2e.ts)
checks that an unpaired pick emits no selection. The
[recovery test](../../tests/test_tab_comparison.py) passed in Jupyter
with the original provider after the source tab closed. The restored
181L project retained all 1,441 reversed pairs. Right atom 925 selected
left atom 515 in Python and the browser showed both indices. Another
33 focused selection, comparison and placement cases passed.

## Replay

Use the [verified receipt](../development_data.md#january-2-pharmacophoremt-discovery)
and `MolI_dev@3.14` from the MolSysViewer root. The preparation
requires the sibling repositories and verified Rust wheel. The
temporary test package marker isolates PharmacophoreMT fixtures.

```bash
W=$(mktemp -d /tmp/msv-pharma-XXXXXXXX)
cp "$R"/*.txt "$R/candidate.patch" "$W/"
python -I -B "$W/prepare.py.txt"
taskset -c 5 python -B "$W/direct-batch.py"
taskset -c 5 python -B "$W/batch.py"
python -B "$W/browser.py"
git -C ../pharmacophoremt apply --check "$R/candidate.patch"
```

Compare the new observations with the archived rows and remove the
temporary directory when finished.
