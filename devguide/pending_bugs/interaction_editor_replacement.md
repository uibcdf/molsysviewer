---
summary: Studio keeps editing an interaction set from a previous system.
issue: MolI/molsysviewer#411
status: partial
opened: 2026-12-26
closed:
severity: medium
verification: reproduced
area: [studio, interactions]
guard: molsysviewer/js/tests/unit/group-panel.test.ts
normative: devguide/studio_interaction_contract.md
blocked_by: []
supersedes: []
---

# Interaction editor after replacement

In [BindingMT receiving](https://git.uibcdf.org/MolI/bindingmt/issues/76)
leave a 3PTB interaction filter open and replace the saved study with the
181L p-xylene ensemble. The empty inventory was correct. The form still
offered to apply the previous set's filter. Shared list reconciliation did
not own the interaction form.

The branch for [#411](https://git.uibcdf.org/MolI/molsysviewer/issues/411)
checks the set, analysis and existing Python system revision even when
Studio is hidden. The three editor cases failed on `e9d18615`. The
GroupPanel tests now cover removal, replacement with a reused tag and a
changed analysis. The system revision test in `tests/test_interactions_scene.py`
separates frame changes from loads. Review the new form on a live system
replacement before closing.
