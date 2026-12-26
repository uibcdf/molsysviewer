---
summary: Direct import and authoring share the v1 validator and strict atomic JSON writer.
issue: MolI/molsysviewer#402
status: resolved
opened: 2026-12-26
closed: 2026-12-26
severity: high
verification: reproduced
area: [movie, export]
guard: tests/test_movie_v1_validation.py
normative:
blocked_by: []
supersedes: []
---

# Editable Movie v1 validation · resolved

[Forgejo #402](https://git.uibcdf.org/MolI/molsysviewer/issues/402) · [Development plan](../pre_1_0_consolidation_plan.md)

## What
With MolSysViewer `0dd6fac9` and Python 3.14, each operation below accepts invalid input.

```python
import molsysviewer as msv
with msv.demo["dialanine"] as view:
    view.movie.add_keyframe(float("nan"), structure_index=0)
    view.movie.save("invalid.json")
    view.movie.from_dict({"molsysmovie_version": 1, "keyframes": [
        {"time_ms": -50, "structure_index": -1, "easing": "bad"}]})
```

## How
A negative-only time check misses nonfinite values. Direct v1 import checks order but skips the stricter field checks used by explicit migration. The writer emits nonstandard JSON.

## Why
Reject invalid input before editing a recipe or replacing a file. Preserve valid partial v1 recipes. Cover construction, loading, standalone saving and explicit migration. Related to #34.

## Resolution

The detached key validator is shared by direct v1 import, the builders and explicit migration. The migration compiler alone applies its extra eligibility rules. A partial editable recipe can still be saved. A failed builder, invalid import or failed atomic replacement leaves the original data available. The existing legacy migration test also passed in Chromium.
