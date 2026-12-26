---
summary: MSVP must keep v1 recipes and explain unsaved work on every affected tab.
issue: MolI/molsysviewer#403
status: resolved
opened: 2026-12-26
closed: 2026-12-26
severity: high
verification: reproduced
area: [movie, projects]
guard: tests/test_session_movie_recovery.py::test_project_keeps_legacy_movies_in_every_tab
normative:
blocked_by: []
supersedes: []
---

# Movie edits in collection projects · resolved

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

## Resolution

[Project storage](https://git.uibcdf.org/MolI/molsysviewer/commit/2a7ce15d76ab8befcf9af7d996802fa039dfd18a)
keeps v1 recipes in declared, digest-checked members. A single MSV warns
before omitting v1. The [regression test](../../tests/test_session_movie_recovery.py)
adds editable v1 keys to molecular, empty and shape-only views. It checks
that the project becomes dirty and that reopening returns the original
recipes. This catches both parts of the initial silent loss.

[Close controls](https://git.uibcdf.org/MolI/molsysviewer/commit/e9f598acdb826457f5aed6105fd321cbba3e5a70)
show the affected tabs and omissions. Both local hosts review the
current project before acting. The [decision tests](../../tests/test_project_close.py)
reject a replayed confirmation, a change in a hidden view, a lost
renderer and a file that appears during capture. The [live checks](../pre_1_0_consolidation_plan.md#project-close-and-recovery-b3-and-b4)
exercise JupyterLab and Qt. Clearing browser output or explicitly closing
a Python object remains outside interactive close decisions.
