---
summary: Retire declared add-on geometry after an accepted change to its molecular input.
issue: MolI/molsysviewer#376
status: resolved
opened: 2026-11-28
closed: 2026-11-28
severity: medium
verification: reproduced
area: [addons, shapes, molecular-edits, replay]
guard: tests/test_coordinate_edits.py::test_molecular_edits_retire_registered_geometry_selectively
normative: docs/content/developer/addons.md#drawing-results-derived-from-molecular-coordinates
blocked_by: []
supersedes: []
---

# Molecular validity for derived add-on shapes

The same-frame coordinate write in [Forgejo #376](https://git.uibcdf.org/MolI/molsysviewer/issues/376)
kept the primary MolSys object and its managed edit status. Those values
could stay unchanged while an OpenCASTp result ceased to match the visible
coordinates. The scene retained both fixed and atom-indexed geometry from
the calculation. Add-on ownership alone could not identify which shapes
depended on the changed molecular input.

`view.shapes.derived_from(structure_indices)` declares the input frames of
new shapes. Coordinate and box edits retire shapes whose declared inputs
intersect the affected frames. General molecular reconciliation retires all
declared shapes. This includes managed synchronization and replacement. An
atomic rejection preserves the original declarations and references. Scene
Undo and Redo recover the dependency with the live reference, and molecular
edits discard the old checkpoints. Independent shapes follow the existing
scene policies. The contract is experimental and independent of panel
mounting. The provider keeps the scientific result and can check its shape
references with `view.shapes.resolve()`.

The Python guard checks both coordinate entry points and box edits against
three non-consecutive source frames. It covers rejection, batch creation,
Undo/Redo, hiding, unaffected frames, replacement, public state and popup
replay. The managed-edit guard also checks an atomic provider rejection and
deferred synchronization. The coordinate-edits Chromium guard observes the
live Mol* shape nodes before and after both partial updates. The scoped source
run passed 666 Python cases, including shapes, managed edits, history, popup
replay, sessions, public API and reporting checks, in `MolI_dev@3.14`.

## Independent OpenCASTp receiving

The 181L BinaryCIF from MolSysMT `853e97600c26e8324c4bc0816558c7e8a8b254d6`
provides 1,289 protein heavy atoms. The receiving adapter used MolSysMT
van der Waals radii and OpenCASTp
`dcf3228c9597351420cd6a3b58b7768f267d2e44` with its serial Python backend,
default probe and literature definition. OpenCASTp produced 22 features.
The adapter selected `opencastp:channel:1`, drew 90 fixed markers at its
simplex centers with a display radius of 0.24 Å, and mapped 21 mouth faces to
original atom triplets. The receiver ran without mounting an add-on panel.

An invalid coordinate request left both references valid. Moving one mouth
atom by 1 Å retired both shapes, preserved the independent sphere and left
the original scientific coordinate bytes unchanged (SHA-256
`3893965758733c568107f14f90ec950216dfc94fc3b95cead2185c2cf90fffcd`).
The provider-side coordinate comparison rejected a redraw from the old result. A new state
export and the canvas replay retained only the independent sphere. Chromium
158.0.8127.36 with WebGL2 observed both removals in the existing scene and
the same surviving sphere when starting a controller from the popup replay.
The Python run took 6.37 seconds and peaked at 383,660 KiB RSS.

The OpenCASTp panel can adopt this public contract and use its own result
state to expose the availability of a fresh overlay. Exact installed-pair
evidence belongs to coordinated candidate qualification.
