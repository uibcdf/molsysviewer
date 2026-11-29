---
summary: Add-ons resolve original logical shapes through scene Undo and Redo.
issue: MolI/molsysviewer#375
status: resolved
opened: 2026-11-26
closed: 2026-11-28
verification: reproduced
area: [addons, shapes, history]
guard: tests/test_shape_references.py::test_studio_history_resolves_original_shapes_after_rename_move_and_delete
normative: docs/content/developer/addons.md#tracking-shapes-through-scene-history
blocked_by: []
supersedes: []
---

# Logical shape references for add-ons

`c762e2d816ab5a60c2aa18b5987a07761fb48195` adds `ShapeHandle.reference`
and `view.shapes.resolve(reference)` as an experimental, live View contract.
The guard checks renamed, moved, deleted and restored shapes alongside an
untouched witness. It checks that retired handles reject edits and that a
later shape with the same tag, owner and layer has its own reference.

The independent PharmacophoreMT `studio_shape_history` check uses the real
panel and Studio history. The add-on follows its restored overlay, focuses
it and changes its visibility. It leaves the same-tag replacement intact.
The [receiving record](../checkpoints.md#pharmacophoremt-exact-source-receiving)
identifies the exact paired sources and the original browser receipt.
