# First scientific use and optional colour maps

**January 2, 2027.** The [first-use study](integrated_first_use_20270102.md)
identified startup work in several components. This check separates
MolSysViewer palette preparation from the cost of discovering six
add-ons and the first MolSysMT form lookup.

## Input and method

Use Linux, Python 3.14.10, MolSysViewer `79ec5345`, MolSysMT
`b830cb9c6`, PyUnitWizard `0.29.8+1.g0185077`, DepDigest
`0.16.0+2.g00703b0`, Matplotlib 3.11.2, Recorda `90017534`
and PharmacophoreMT `12dd65fc`. The isolated MolSysMT source
uses the verified Rust member of the `b40be6965` wheel. The Rust
sources and build inputs match. The 24 `mmcif` files sit next to
the isolated provider to preserve the import path after opening 181L.
The probes checked 2,252 to 2,261 module files per process. Only
the intended MolSysViewer files differed within each comparison.

Three pairs per system used fresh Python processes, alternating
order and one numerical thread. Each clock starts before the first
import. The probe loads a demo or builds a benzene ring, selects
atoms, counts them through Whole and the bound tools, checks the
form and measures the distance between atoms 0 and 1. Benzene also
exercises aromatic modelling, evaluation, marker subscriptions and
cleanup. Coordinates, ordered identities, selections, distances
and the six add-ons agreed. The distance matched the independent
coordinate calculation in Å.

## Palette decision

The first experiment deferred the Matplotlib catalogue. Importing
the colour registry alone then avoided Matplotlib. The full view
still loaded it through PharmacophoreMT. Median times to the first
distance were 5,380 → 5,950 ms for dialanine, 5,538 → 5,466 ms
for 181L and 5,286 → 5,301 ms for benzene. Retain this experiment
only in the receipt.

The second experiment used CPU 5 for both sides. Keep the existing
registry and sample each of the seven built-in maps once in a batch.
Previously four maps were sampled again when marking them as safe
for colour vision deficiencies. All 13 palettes, scheme names and
safety tags matched. The [colour tests](../../tests/test_colors.py)
compare every sample with the scalar calculation and check the
optional backend and registration conflicts.

| System | View resolved, ms | Empty view, ms | Selection, ms | Tools count, ms | Distance, ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| Dialanine | 1,775 → 1,678 | 3,313 → 3,236 | 4,265 → 4,309 | 5,130 → 5,129 | 5,229 → 5,225 |
| 181L | 1,760 → 1,680 | 3,289 → 3,280 | 4,467 → 4,450 | 5,076 → 5,021 | 5,175 → 5,119 |
| Benzene | 1,722 → 1,660 | 3,295 → 3,219 | 4,093 → 4,019 | 4,749 → 4,645 | 5,032 → 4,937 |

These are cumulative medians. The first benzene evaluation took
5,078 → 4,993 ms. One dialanine baseline took 6,042 ms through
distance. The small sample and variation limit the speed claim.
Keep the simpler batch path for the reduction in duplicate work.
Discovery still takes roughly 1.6 s. Recheck the full interval after
[PharmacophoreMT #227](https://git.uibcdf.org/MolI/pharmacophoremt/issues/227).

The [DepDigest declaration](../../molsysviewer/_depdigest.py) now
lists Matplotlib as optional. The colour registry and the two
map digesters guard their backend imports. Native colours work
without Matplotlib. The static audit found no top-level soft
imports in the package after excluding the JavaScript test tree.
The independent Movie test bridge imports `imageio.v2` at entry.
The audit checks syntax. Review individual Pillow and imageio
operations separately for runtime guards.

## MolSysMT form lookup

The [MolSysMT #833](https://git.uibcdf.org/MolI/molsysmt/issues/833)
repeat held MolSysViewer and the Rust member fixed. Three pairs
compared `b830cb9c6` and `9735a8e5e`, now in MolSysMT main
`cdeb956ec`. The clock starts with 181L loaded and the six
benzene atoms selected. The first call detects the view form.
The next reads all 1,441 atom names.

| MolSysMT | Getters after detection | Detection, ms | Query, ms | Combined, ms |
| --- | ---: | ---: | ---: | ---: |
| `b830cb9c6` | 453 | 275.90 | 2.25 | 282.22 |
| `9735a8e5e` | 0 | 4.07 | 2.77 | 6.93 |

Names and coordinates matched exactly. Both inputs preserved
`IframeMarkup` detection, atom count, getter reuse, missing partial
charge and conversion to MolSys. The revisions also differ in CIF
reading. Judge the adapter by the interval starting after selection.

## Replay

Check the [receipt](../development_data.md#january-2-startup-palettes).
For fresh measurements use a new scratch directory, copy the recipes
without the `.txt` suffix and run from the MolSysViewer checkout.
Run `prepare.py` and `form.py prepare`. Copy the base tree twice
as `candidate` and `batch`. Apply the archived colour module to
the first and the four `batch-*` modules to the second at the paths
listed in `origins.py`. Run `launch.py`, then `launch_batch.py`
and `form.py launch` with `taskset -c 5` for the latter two.
Set OpenBLAS, OMP, MKL and NumExpr thread counts to one. Run
`palettes.py` with the provider and each tree on `PYTHONPATH`
to produce the two catalogue comparisons. Verify origins before
discarding scratch. The focused checks passed 343 cases with one
skip for the absent legacy MolSysMT entry point.
