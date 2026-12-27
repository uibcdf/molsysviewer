---
summary: Studio keeps editing an interaction set from a previous system.
issue: MolI/molsysviewer#411
status: resolved
opened: 2026-12-26
closed: 2026-12-26
severity: medium
verification: reproduced
area: [studio, interactions]
guard: molsysviewer/js/tests/unit/group-panel.test.ts
normative: devguide/studio_interaction_contract.md
blocked_by: []
supersedes: []
---

# Interaction editor after replacement · resolved

[Forgejo #411](https://git.uibcdf.org/MolI/molsysviewer/issues/411) · [PR #412](https://git.uibcdf.org/MolI/molsysviewer/pulls/412) · [Integration #413](https://git.uibcdf.org/MolI/molsysviewer/issues/413)

## What

Studio could report zero sets while still offering to edit a set from
a previous system. No saved data mutation was observed.

## How

Edit the hydrophobic set of reordered 3PTB, filter for `hydrogen_bond`
and leave the form open. Reuse the same View for the retained study and
both benzene entries, then switch to geometry-only p-xylene. Return to
Studio after visiting poses 1, 4 and 1.

## Why

Shared list reconciliation did not own the interaction form. A tag alone
can also refer to a different analysis after a reload.

## Resolution

The summary carries the system revision. The form releases its fields
and staged atom selections when the set disappears or changes owner,
even while hidden. A detached input cannot restore its old text through
focus recovery. The three editor cases in the guard distinguish replacement,
removal and a changed analysis from normal frame and filter updates.
`tests/test_interactions_scene.py::test_interaction_editor_system_revision_survives_frames_but_changes_on_reload`
checks the Python revision boundary.

The [integrated JupyterLab run](../development_data.md#december-26-bindingmt-notebook-receiving)
kept the five stored contacts during filtering. The p-xylene study had
no sets or layers. Studio showed a closed blank creation form and no
action to apply the previous edit.
