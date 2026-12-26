---
summary: The projection getter recognises the flat native Mol* camera snapshot.
issue: MolI/molsysviewer#404
status: resolved
opened: 2026-12-26
closed: 2026-12-26
severity: medium
verification: reproduced
area: [camera, sessions]
guard: tests/test_session_movie_recovery.py::test_native_camera_mode_survives_msv_and_msvp
normative:
blocked_by: []
supersedes: []
---

# Native camera projection · resolved

[Forgejo #404](https://git.uibcdf.org/MolI/molsysviewer/issues/404) · [Development plan](../pre_1_0_consolidation_plan.md)

## What
At `0dd6fac9` on Python 3.14, both native projection modes read back as None.

```python
import molsysviewer as msv
with msv.demo["dialanine"] as view:
    for mode in ("orthographic", "perspective"):
        view.camera.set_snapshot(dict(mode=mode, position=[0,0,50], target=[0,0,0], up=[0,1,0]))
        assert view.camera.get_snapshot()["mode"] == mode
        assert view.camera.mode == mode
```

## How
The getter looks inside a nested camera object. Mol* 5.13.1 emits mode at the top level.

## Why
Users need to reproduce projection settings across figures, sessions and projects. Test both modes, older snapshots and the absent-camera case.

## Resolution

The native top-level mode takes precedence. Older nested records still work. A camera with no snapshot has no reported mode. The guard checks both projection modes through MSV and MSVP.
