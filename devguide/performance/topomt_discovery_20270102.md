# TopoMT discovery and the first fpocket result

**January 2, 2027. Development experiment for TopoMT review.** The
[discovery study](media_discovery_20270102.md) found overlap between
provider imports. This comparison keeps the discovery order fixed and
changes only three files in a temporary export of TopoMT. The
[shared receipt](../development_data.md#january-2-topomt-discovery)
contains both the measured patch and a lint-clean version for review.

## Decision

The prototype saves about 0.92 s through the first selection on this
workload. It adds about 0.76 s from the first pocket request through
the draw acknowledgement. The end-to-end times overlap across the
three pairs. Offer the change to TopoMT for workflows that use the
viewer without immediately requesting a pocket. Keep the longer
first request visible in the review.

Registration resolves the workbench and export entries. Both import
the payload helper, which used to load TopoMT through PyUnitWizard.
The prototype imports that dependency when converting a value and
loads the DFND selectors when resolving a selection with at least two
atoms. The package resolves its other public helpers on demand and
caches them. The add-on specification, lifecycle and runtime remain
available at discovery. In the three prototype kernels the scientific
`topomt` package first appeared after the selection.

## Measurements

Ixtlilton, Linux, Python 3.14.10, three fresh Jupyter kernels per
variant in alternating pair order. MolSysViewer `6ee5b9af`, MolSysMT
`cdeb956ec`, TopoMT `70572838`, PyUnitWizard `0.29.8+1.g0185077`.
Chromium used ANGLE with Mesa llvmpipe. These observations cover
software rendering in a live notebook.

| Median in ms | Original | Deferred |
| --- | ---: | ---: |
| TopoMT registration | 1,063 | 8 |
| Through empty view and discovery | 3,921 | 3,276 |
| Through loading 3LKF and setting the first selection | 5,224 | 4,302 |
| Imports inside the first pocket request | 0 | 917 |
| Read saved fpocket output | 934 | 810 |
| Attach pocket | 12 | 19 |
| Wait for the live draw and validate the reply | 150 | 155 |
| First request through draw | 1,096 | 1,858 |
| Through first pocket draw, including notebook and browser coordination | 10,075 | 9,927 |

The cumulative clock starts before importing MolSysViewer in the
notebook cell. The first request starts in the kernel after the
browser confirms the initial draw and native selection. The browser
then checks the tagged Mol* state and the active frame. The last row
includes the interval between the two kernel calls. The registration
observer wraps the real registry method and returns its result.

## Checks

All six runs registered the same six add-ons in the same order. Both
panel state builders listed the seven original pockets. The first
contained 76 alpha spheres with the same coordinate and radius digest.
The controller for the exact view showed one live shape on frame zero.
Clearing it removed the shape and preserved atoms 0 and 1. Each
kernel matched the expected module paths and hashes for 13 modules.
The two public surfaces exposed the same 47 names through star import.

The two focused TopoMT files ran 201 cases with five optional engine
skips. The delivery patch removes one extra blank line from the
measured patch. The Python syntax trees match. Ruff and nine focused
controls passed on the delivery copy. The test suite checks the
original sphere coordinates and radii against the emitted payload.

## Replay

Use the [verified receipt](../development_data.md#january-2-topomt-discovery)
with the sibling checkouts and the existing `MolI_dev@3.14` environment.
From the MolSysViewer root, with `R` set as in the inventory, run:

```bash
W=$(mktemp -d /tmp/msv-topomt-XXXXXXXX)
cp "$R"/*.txt "$R/topomt.patch" "$W/"
python -I -B "$W/prepare-replay.py.txt"
python -B "$W/run.py.txt"
git -C ../topomt apply --check "$R/delivery.patch"
```

The preparation extracts the named commits, verifies the Rust wheel
member and applies the measured patch to the temporary copy. Compare
the six JSON observations with the receipt. The final command checks
the proposed patch against the TopoMT checkout. Remove the temporary
directory after review.
