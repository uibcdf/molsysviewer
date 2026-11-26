---
summary: Project one declared chemical state when opening or recovering a view.
issue: MolI/molsysviewer#367
status: resolved
opened: 2026-11-25
closed: 2026-11-25
verification: reproduced
area: [loading, chemistry, sessions, addons]
guard: tests/test_chemical_state_projection.py
normative: devguide/session_reproducibility.md
blocked_by: []
supersedes: []
---

# Explicit chemical-state projection

PharmacophoreMT needs to show the exact chemistry evaluated for a captured pose.
The original Viewer persisted the alternate state and frame assignment in
H5MSM, but both encoders projected the reference bond graph and charges on
reopening. A source probe reproduced the discrepancy with a 0–2 bond and
formal charge −1 in state 1 and a 0–1 bond with zero charges in state 0.

`new_view()` and `view.load()` accept an explicit state index. The index stays
fixed across loaded frames. `view.chemical_state_index` reports the resolved
index. The projection uses MolSysMT's state-specific bonds, formal charge and
component attributes. Selection inputs retain their existing semantics and
the source's chemistry and frame associations remain intact. The state travels
with the lazy projection to JSON, the array stream and the Qt reference path.
Copies, extracts and rebuilds of the same MolSys keep the chosen state.
Replacing a view defaults to the reference state. Composition of views with
explicit states requires a future correspondence contract.

Version 2 of the session manifest records the explicit index. It rejects a
missing index or an index absent from the recovered H5MSM before replacing a
destination scene. Reference-only sessions use version 1. Scene-only state
imports preserve the destination's chemistry.

The focused guard uses an independent add-on presentation with a nonconsecutive
frame selection, two distinct bond graphs and different charges. It checks
source correspondence, both Python transports, the Qt connector metadata,
copy, extract, session recovery and rejection without replacing the live scene.
Local Chromium with Mol* 5.13.1 and SwiftShader received a native draw for the
reference JSON control and both alternate-state transports after session
recovery. The native model kept the same first-frame coordinates in all three
cases. The control had the 0–1 bond and charges `[0, 0, 0]`; the two alternate
projections had the 0–2 bond and charges `[0, 0, -1]`. The local evidence used
`MolI_dev@3.14` and the MolSysMT development worktree based on `43c5bb18b`.
The adjacent loading, session, Qt connector, scene and API selection passed
373 tests with one opt-in native Movie test skipped. The reporting and
session subset passed 485 tests. The strict Sphinx build passed.
Installed-package qualification remains part of the final candidate gate.

[Forgejo #367](https://git.uibcdf.org/MolI/molsysviewer/issues/367)
