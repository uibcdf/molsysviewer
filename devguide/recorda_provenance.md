# Recorda and persisted scientific decisions

**December 29, 2026.** [MolSysViewer #41](https://git.uibcdf.org/MolI/molsysviewer/issues/41)
receives the [MolSysSuite #139 review](https://git.uibcdf.org/MolI/MolSysSuite/issues/139).
The first selection query has source evidence in MolSysMT. Recording
MolSysViewer's own decisions remains pending. Recorda is optional.
MolSysViewer has no public `return_recorda` argument or journal transport.

## Which decision needs a record?

| Public operation | Owner and evidence | Scope to revisit |
| --- | --- | --- |
| Evaluate an atom expression | MolSysMT owns the syntax, element, evaluation and output axis. An explicit `msm.select(..., return_recorda=True)` supplies its operation record. | Repeat when the selection provider, axis or automatic capture policy changes. |
| [Save a selection](../molsysviewer/selections.py) or [define a region](../molsysviewer/regions.py) | MolSysViewer resolves the effective mask, expands elements onto the view's atom axis and accepts or rejects membership. Capture of those decisions is pending. | Start with `view.selections.add` and `add_selection`. Recheck when their recipe, remapping or recording support changes. Include a region whose scope narrows the supplied mask. |
| [Measure](../molsysviewer/measurements.py) | MolSysMT supplies coordinates. MolSysViewer chooses endpoints and computes distance, angle and dihedral series. Recording the policy, method, units, source frames and unavailable samples is pending. | Start with `view.measurements.add_distance` and repeat when endpoint policy, geometry or frame correspondence changes. |
| [Export state](../molsysviewer/viewer/state.py) or [save a session](../molsysviewer/session.py) | MolSysViewer persists the interpretation and the mapping to source atoms and structures. The [session contract](session_reproducibility.md) covers identity and reopening. A journal link and capture of decisions made during export remain pending. | Review when a new interpretation, omission, binding rule or operation reference enters an export. |

Camera motion, drawing, hover and display-only overlays have no independent
scientific decision. Recheck if an interaction starts choosing a population,
measurement method or persisted interpretation. Apply the same distinction
to add-ons using the [ownership rule](core_and_addon_boundary.md). A rendering
receipt describes the image. It cannot establish the origin of a measurement.

## Use the supported provider path

On the tested sources a caller can evaluate a selection once and pass the
resolved indices to the view. Keep the record with the caller. This stores a
fixed selection. Use `add_selection` when the scene needs a query recipe.

```python
indices, operation = msm.select(view.molsys, selection="atom_name=='CA'", return_recorda=True)
alpha = view.selections.add("alpha", atom_indices=list(indices))
```

A normal evaluation on a supplied MolSys inside a session does not
automatically create a selection record at this revision. The explicit
record identifies the MolSysMT operation. The in-memory input has reason
`unsupported_type` without an adapter. The operation alone cannot identify
the view's source, prove that storage succeeded or explain the distance.
Keep the native results and source maps. Never infer an operation ID from
a scene tag or silently rerun a query to collect evidence.

For a future local synchronous operation, apply the
[suite procedure](https://git.uibcdf.org/MolI/MolSysSuite/src/commit/3d88084a46524f04ca07c8c3f56d4162b002cc4a/devguide/recorda_review.md).
Validate the keyword-only boolean before work. Execute once and preserve
the complete native result or exception. Borrow the caller's session and
respect its filters. Only its owner finalizes it. Keep evidence bounded,
with actual child IDs when available. Exclude journal paths, raw molecular
objects and coordinates from shared evidence.

## Reproduce the source check

The [January 1 repeat](performance/speed_decisions_20270101.md#opening-and-first-selection)
verified all three cases after changing how MolSysViewer hashes ordered
identities. It used MolSysViewer `d019f7ae`, MolSysMT `9c862563` and
Recorda `90017534`. The [shared receipt](development_data.md#january-1-speed-and-maintenance)
includes a 2,161-module witness for the test process, including 11
Recorda modules. The decision owner, effective source axes and optional
recording behaviour are unchanged. The earlier source check follows.

On Ixtlilton, Linux x86-64 and Python 3.14 in `MolI_dev@3.14`, use the
[test](../tests/integration/test_recorda_receiving.py) with these sources.

- MolSysViewer package `665d8dbfba3cecab119dbf5014f2575c7cf6b1a3`
- MolSysMT and its add-on `77bb6c10f93a44452addbbd259a6eff5ba447637`
  from the [HP35 source exports](performance/hp35_sender_20261229.md#repeat)
- Recorda `90017534c0d4019111f143f5b25c0301a901bb5a`, with its
  exported `src` directory first for that package

Run from the checkout containing this test. Point `MSV`, `MSM` and
`RECORDA` at the three export roots. Check loaded module origins against
the exports before attributing a result. For a clean source check, copy
the test into the MolSysViewer export and run there so pytest cannot put
a different checkout first.

```bash
export PYTHONPATH="$MSV:$MSM:$RECORDA/src"
cd "$MSV"
python -B -m pytest --receptor=llm tests/integration/test_recorda_receiving.py \
    tests/test_measurements.py tests/test_measurement_geometry_integrity.py \
    tests/test_selections.py tests/test_source_records.py
```

All 79 cases passed, including the three Recorda cases, with zero warnings
or skips. The test process verified 2,064 imported files in MolSysViewer,
MolSysMT and its add-on and 11 Recorda files against the source exports.
This covers development sources only. A skipped optional test leaves the
corresponding provider check open.

- Dialanine produced atom 8. The region restricted the mask to atoms 0 and
  1. Reopening the molecular file preserved their 0.109 nm distance,
  endpoint identities, series, selection and maps for 22 atoms and one
  structure. Reopening the journal by ID recovered the explicit child
  in the caller's operation without either sibling.
- A query with no matches succeeded. Persisting the empty result raised
  the same native error with and without recording. The test's caller
  operation failed. The child query succeeded. Both parents in the tests
  are caller examples, independent of MolSysViewer's own pending support.
- The 181L result retained all 1,441 indices. The record held the count
  and an omission reason. Disabling inputs and outputs preserved identity.
  Excluding the profile returned no ID or events. A non-boolean request
  failed before journal creation. Temporary journals were removed.
