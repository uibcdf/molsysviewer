---
summary: MSVP must keep v1 recipes and explain unsaved work on every affected tab.
issue: MolI/molsysviewer#403
status: partial
opened: 2026-12-26
closed:
severity: high
verification: reproduced
area: [movie, projects]
guard: tests/test_session_movie_recovery.py::test_project_keeps_legacy_movies_in_every_tab
normative:
blocked_by: []
supersedes: []
---

# Movie edits in collection projects · partial

[Forgejo #403](https://git.uibcdf.org/MolI/molsysviewer/issues/403) · [Development plan](../pre_1_0_consolidation_plan.md)

## What
At `0dd6fac9` a saved project reports no changes after adding version-1 keyframes. Saving again silently omits those keys.

```python
import molsysviewer as msv
with msv.demo["pentalanine"] as view:
    project = msv.Viewer(view)
    project.save_project("work.msvp")
    view.movie.add_keyframe(0, structure_index=0)
    view.movie.add_keyframe(500, structure_index=8)
    assert project.project_dirty
```

## How
The project checkpoint and in-flight stamp include only the v2 timeline. MSV documents separate JSON for v1. The project gives no indication that those keys remain outside the file.

## Why
Protect both headless and live saves. Reopening should retain the exact recipe or explicitly refuse an incomplete save before replacing the file. Explain the separate MSV contract. Distinguish changes and omissions per tab on close. Related to #34.

## Progress

MSVP keeps each editable v1 recipe as a declared, digest-checked member. Its edit revision protects in-flight saves, including an update to an existing visibility key. A standalone MSV emits a catalog warning before omitting v1. The [change summary](../../docs/content/developer/public_api.md) identifies affected views and categories. A fresh interpreter recovered all three recipes from a mixed collection. The remaining work is [B3 and B4](../pre_1_0_consolidation_plan.md#b-protect-projects-and-unsaved-work), including visible close decisions and live notebook verification.
