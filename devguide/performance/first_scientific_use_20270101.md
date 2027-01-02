# First scientific use after add-on discovery

**January 1, 2027.** The [HP35 study](hp35_angle_20270101.md)
identified a cost during add-on discovery. Twelve fresh Python
processes now cover the first real scientific operation. Keep
the [physical checks](display_checks_20270101.md) open. These
observations use Python selection and a headless scene.

## Checks and results

| Check | Result |
| --- | --- |
| 1. Source | MolSysViewer `d396080b`, MolSysMT `9c862563` and PharmacophoreMT `12dd65fc`. The receipt checks 2,220 loaded module hashes and the verified Rust member. |
| 2. Import order | Three processes imported MolSysViewer first and three imported the PharmacophoreMT integration first. Each order completed the same workflow. |
| 3. Discovery | Six providers registered in the same order, once each, with zero discovery or lifecycle failures. The only change in the separate factory comparison was `molsysviewer_molsysmt/tools.py`. |
| 4. Selection | Public MolSysMT conversion created benzene. The six atom indices remained selected and all coordinates matched the original 0.14 nm ring. |
| 5. Model | The first ligand operation returned one aromatic disk centered at the origin and associated with the six source atoms. |
| 6. Scene and evaluation | The native model produced a disk outline. The evaluation returned `matched` with all six indices. Removing the overlay left zero shapes. |
| 7. Repeat | A second model, display and evaluation reproduced the first result. Two requests for site centers left one click subscription. |
| 8. Retirement | Disabling the add-on restored the callback count and removed the graphics. Re-enabling and closing left no active runtimes or callbacks. Every view cleared its weak reference after collection. |
| 9. MolSysMT | In six more processes the first and repeated atom count returned six, reused the same tools namespace and rejected a read after closure. |
| 10. Decision | Preserve automatic discovery. Compare the first use as well as the initial view before accepting further deferral. Track [PharmacophoreMT #227](https://git.uibcdf.org/MolI/pharmacophoremt/issues/227) and [MolSysMT #765](https://git.uibcdf.org/MolI/molsysmt/pulls/765). |

## Import order

Each value is a median in ms across three launches. The first
four timing columns start before the first import. The final
columns measure individual intervals. The first use covers
model construction, registration, display and evaluation.
The repeated use begins after removing the first overlay.

| First import | Empty view | Selection | First model | First evaluation | Discovery | Provider entry | First use | Repeat use |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| MolSysViewer | 3,856 | 4,395 | 4,422 | 4,446 | 2,510 | 604 | 51 | 31 |
| PharmacophoreMT integration | 3,823 | 4,326 | 4,350 | 4,371 | 1,839 | <1 | 46 | 33 |

The provider-first import took 1,610 ms before the MolSysViewer
import. A smaller discovery interval includes work already done
by that point. Individual cumulative evaluation times overlapped.
The entry point timing includes transitive imports.

## First MolSysMT query

MolSysMT integrated #765 in `3cfd5f0ae`. The original factory
in the [HP35 provider](hp35_angle_20270101.md) matched the first
parent byte for byte. For this diagnostic we copied the merged
factory into a separate source export and held all other inputs
fixed. The two sides alternated in pairs. The result describes
the factory change on the frozen provider. A full integrated
producer has additional changes and needs its own measurements.

| Factory | Empty view | Selection | Tools namespace | First count | Cumulative through count | Repeat count | Cumulative through evaluation |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Original | 4,178 | 4,757 | 0.3 | 0.9 | 4,758 | 0.6 | 4,813 |
| Deferred | 3,170 | 4,113 | 718 | 1.1 | 4,860 | 0.6 | 4,917 |

The first two and the two cumulative columns start before imports.
The deferred factory moved the expert API import into the first
namespace request. The 102 ms difference through the first count
is within the observed spread of the original trials. The three
paired counts took 4,758 / 4,806, 4,811 / 4,870 and 4,628 / 4,860 ms
respectively. Keep the earlier [181L study](181l_startup_20261216.md)
as a separate workload.

## Replay

Verify the [shared receipt](../development_data.md#january-1-first-scientific-use)
and use `MolI_dev@3.14` from the checkout. Copy the text recipes into
new scratch without the `.txt` suffixes. Replace the retired working
path in `launch.sh`. Run `prepare.py`, then `prepare_candidate.py`
and finally `launch.sh`. Each launcher uses six independent interpreters.
The two launcher invocations ran in distinct PID namespaces, so the
verifier distinguishes the two groups when checking process numbers.
The initial pilot is outside the reported series. The focused local
guard run passed 114 tests and skipped the absent legacy MolSysMT
entry point. Use a fresh comparison against the integrated provider
when evaluating the next startup change.
