---
summary: A camera-free MSV clears old Movie keys and camera state even when the destination already has a renderer command queued.
issue: MolI/molsysviewer#401
status: resolved
opened: 2026-12-26
closed: 2026-12-26
severity: high
verification: reproduced
area: [sessions, movie, camera]
guard: tests/test_session_movie_recovery.py::test_reused_session_matches_fresh_open_and_second_save
normative:
blocked_by: []
supersedes: []
---

# Full session replacement · resolved

[Forgejo #401](https://git.uibcdf.org/MolI/molsysviewer/issues/401) · [Development plan](../pre_1_0_consolidation_plan.md)

## What
On Linux and Python 3.14 at `0dd6fac9`, a single-structure MSV opened into an existing view kept the previous system's animation, including structure 8. A previously applied camera could also be written back into an MSV that originally had none.

```python
import molsysviewer as msv
with msv.demo["dialanine"] as source:
    source.save_session("one.msv")
with msv.demo["pentalanine"] as target:
    target.movie.add_keyframe(0, structure_index=0)
    target.movie.add_keyframe(500, structure_index=8)
    target.camera.set_snapshot(dict(mode="orthographic", position=[0,0,50], target=[0,0,0], up=[0,1,0]))
    msv.load_session("one.msv", view=target)
    assert target.movie.keyframes == []
    assert target.camera.get_snapshot() is None
```

## How
The no-recipe branch only clears the v2 timeline. The state importer applies a recorded camera when present and otherwise retains the previous snapshot.

## Why
Test the same file in a fresh and reused view, including a second save. Preserve the old work if validation rejects the incoming session. Cover explicit replacements and legacy session metadata.

## Resolution

After isolated preflight, full MSV replacement now restores the title or its historical default and clears absent Movie state through the manager. The camera reset supersedes queued navigation. The regression compares a fresh open, a reused view and a second save. A damaged input leaves the previous recipe, snapshot and command intact.
