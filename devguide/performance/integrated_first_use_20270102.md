# First scientific use with the integrated MolSysMT factory

**January 2, 2027.** The [previous study](first_scientific_use_20270101.md)
isolated a change in the tools factory. This development check uses two
complete MolSysMT inputs with the same factory. It covers the first
operation, recovery and ownership in Linux with Python 3.14.10.

## Checks and results

| Check | Result |
| --- | --- |
| 1. Inputs | MolSysViewer `d269cca1`, PharmacophoreMT `12dd65fc`, Recorda `90017534` and PyUnitWizard 0.29.7. MolSysMT wheel `b40be6965` and source `e05dac3b3` used the same verified Rust binary. The probes checked 2,255 loaded module files per process. |
| 2. Discovery | Six add-ons, zero discovery or lifecycle errors. The wheel registered MolSysMT first and the source run registered PharmacophoreMT first. Both exposed the same ordered public list and panel IDs, including nine MolSysMT panels. |
| 3. Deferred tools | The first request for `view.addons.molsysmt` loaded `molsysviewer_molsysmt._api`. Subsequent requests reused the namespace. |
| 4. Selection | The six atoms of the benzene ring stayed selected. The first and repeated `tools.basic.get(n_atoms=True)` returned six. |
| 5. Evaluation | Two ligand evaluations matched all six atoms. The aromatic disk was centered at the origin. Removing the first overlay left zero shapes. |
| 6. Lifetime | Two marker requests added one click subscription. Disabling restored the original callback count and removed the shapes. Re-enabling preserved coordinates. Closing rejected further reads and collection cleared the weak reference. |
| 7. 181L | Both import orders passed the integration test. Extracting atoms 1299–1304 yielded a six-atom `View`. Reopening both views from MSVP preserved identity, source binding, coordinates and selection. |
| 8. HP35 | Both sessions recovered ten structures with 104,856 and 314,568 atoms. Coordinates matched the fixtures within 0.00002 Å. Selection [5, 15], section and Movie digests agreed across inputs. |
| 9. JupyterLab | Chrome with software rendering recovered both cameras and all 1,441 reversed pairs. Picking atom 925 on the right selected 515 on the left. Both kernels passed 16 origin checks and cleanup left no surviving processes. |
| 10. Form lookup | Separate measurements isolated the first `msm.get_form(view)` call. The reproduction and compatibility checks are in [MolSysMT #833](https://git.uibcdf.org/MolI/molsysmt/issues/833). |

The same 210 focused tests passed for each input with zero skips.
Each run reported four incompatible-box warnings and four warnings
about dropped `b_factor` and `occupancy`. The scientific records
matched byte for byte.

## First use

Medians in ms from three alternating fresh processes per input.
The clock starts before importing MolSysViewer. The cumulative
selection time includes benzene construction and loading.

| Measurement | Wheel | Source |
| --- | ---: | ---: |
| Empty view, cumulative | 3,332.61 | 3,430.23 |
| Selection, cumulative | 4,293.27 | 4,415.66 |
| First tools request, interval | 754.99 | 764.92 |
| First count, interval | 1.45 | 2.15 |
| First count, cumulative | 5,049.70 | 5,140.34 |
| First evaluation, cumulative | 5,501.57 | 5,706.48 |

In six additional processes, the repeated count took 0.55 ms
for each input. First form detection took 325.62 and 317.27 ms,
then 0.03 and 0.06 ms on repetition. Use `separate_intervals`
for these measurements. The original `medians.repeat_count`
also includes namespace reuse, form detection and version checks.

One independent profile per input measured 338.35 and 457.54 ms
in `catalogue.module_of('molsysviewer.View')`. Ten modules under
`molsysmt.form.molsysviewer_View` appeared during the lookup.
The profiles localize the cost to the adapter load. Attribution to
individual imports requires finer measurements. The two inputs
differ in revision and registration order, so their timings cannot
establish a speedup.

## Reproduction

Start with the [shared receipt](../development_data.md#january-2-integrated-first-use).
For fresh runs, use clean checkouts at the recorded revisions and
a new scratch directory. Copy the text recipes there, remove the
`.txt` suffixes and replace the retired scratch path throughout.
Run from the MolSysViewer checkout in `MolI_dev@3.14`. Use
`prepare.py` to check inputs and install the wheel locally, then
`launch.sh` for the Python runs and focused tests. Run `run.sh`
once with `wheel` and once with `source` in separate bounded
services with four CPUs, 8 GiB and 384 tasks. Use Chrome at
`/usr/bin/google-chrome` with `LIBGL_ALWAYS_SOFTWARE=1`,
`GALLIUM_DRIVER=llvmpipe`, the Mesa EGL vendor and lavapipe ICD.
Run `origins.py` while the inputs still exist, then `verify.py`
to reduce the results. Compare scientific records and test outcomes
independently of elapsed time.

Repeat on the final producers before changing the startup decision.
The [physical display checks](display_checks_20270101.md) remain open.
