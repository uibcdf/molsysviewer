---
summary: State recovery can attach an annotation to a different atom when a missing name matches a declared string.
issue: MolI/molsysviewer#424
status: resolved
opened: 2026-12-27
closed: 2026-12-28
severity: high
verification: reproduced
area: [state, annotations, recovery]
guard: tests/test_state_structure_identity.py::test_missing_atom_label_and_declared_nan_are_distinct_identities
normative:
blocked_by: []
supersedes: []
---

# Distinguishing missing and declared atom labels

[Forgejo #424](https://git.uibcdf.org/MolI/molsysviewer/issues/424)
was reproduced independently of [the portable export](missing_atom_attributes.md).
At `b6fce67b` two copies of dialanine differed at atom 1, one with
an absent name and one with the literal `nan`. The state reader
converted both to the same string. Their topology and source bindings
matched and an annotation crossed without warning. Reversing the
transfer and changing the type instead of the name exposed the same
fingerprint problem. All four cases failed the new guard.

The [identity tests](../../tests/test_state_structure_identity.py)
check distinct fingerprints and source bindings, a warning on transfer,
an unresolved anchor when names differ, the established four-field
match when only the element differs, and same-system MSV recovery.
The [session checks](../../tests/test_session_bundle.py) replay the
old shared fingerprints and refuse three independent inconsistencies
in the manifest, source binding and Movie baseline.

On Linux with Python 3.14.10 and MolSysMT `865997f7`, three original
archives written before the change reopened with their own annotations.
The two with Movie retained the baseline camera at 125 ms. Saving and
opening fresh copies repeated each result. Importing the detached old
state onto the explicitly named system left its ambiguous anchor
unresolved. See the [compatibility contract](../session_reproducibility.md#nullable-atom-labels).

The final focused checks passed 1,008 distinct pytest cases. They
covered 184 state, session, Movie, project and integration cases, a
[Chromium selection and recovery run](../../tests/test_source_atom_indices.py),
341 API and contract checks and 482 guide and record checks. The five
standalone legacy-session controls also occur in the group of 184.
The 10 warnings concerned box mismatches and dropped attributes during
MolSysMT composition. Both 181L import orders ran in fresh processes.
Import checks matched the recorded inputs across 2,856 module paths.
The original three-structure H5MSM from #423 also retained its three
structures, atom records and selection of indices 0 and 2 through MSV.
These are development source checks before G5.
