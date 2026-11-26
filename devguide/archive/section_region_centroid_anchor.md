---
summary: Resolve region centroid anchors for clipping sections.
issue: MolI/molsysviewer#374
status: resolved
opened: 2026-11-26
closed: 2026-11-26
severity: low
verification: reproduced
area: [scene, regions, clipping]
guard: tests/test_state_sections.py
normative: devguide/scene_contracts.md
blocked_by: []
supersedes: []
---

# Region centroid anchors for clipping sections

[Forgejo #374](https://git.uibcdf.org/MolI/molsysviewer/issues/374) records a
discrepancy found in the executable course review.

## What

`SceneManager.add_section` lists regions as supported targets for
`point="centroid:<tag>"`. This call rejects an existing region.

```python
import molsysviewer as msv

with msv.demo["1TCD"] as view:
    view.regions.add(selection="group_index==10", tag="section_anchor")
    view.scene.add_section(
        point="centroid:section_anchor", normal=[0, 0, 1], tag="group_section"
    )
```

The fresh Jupyter kernel reports
`ValueError: No scene object found with tag 'section_anchor'.`
The source is MolSysViewer `9d540078` with MolSysMT `853e9760` and Python
3.14 in `MolI_dev@3.14`.

## How

[`_get_object_centroid_nm`](../../molsysviewer/scene.py) searches the scene
object registry. A region is stored in the separate region registry.
`toward:<tag>` uses the same lookup and needs its own check when addressed.

## Why

A user could not use the documented projection shortcut for a molecular
selection saved as a region. The first course revision passed by constructing
the plane from a unit-bearing geometric centroid for structure 0.

## Resolution — 2026-11-26

The tag resolver checks both registries and refuses an ambiguous tag. It
captures one current structure index for both region references. Dynamic
regions are evaluated for that structure. The plane stores the resolved
Cartesian point and unit normal. Playback and state recovery retain the
resolved geometry.

The [guard](../../tests/test_state_sections.py) fails three cases before the
fix. Two cannot resolve either region. The third silently resolves the shared
tag to a sphere. The corrected guard independently averages raw coordinates
from two pentalanine structures, compares directions, checks the fixed plane
after navigation and round-trip recovery, and rejects an empty dynamic region
and an ambiguous tag without changing the scene. A unique sphere anchor still
produces its previous coordinates.

The Python selection passes 103 cases on MolSysViewer `44847391` plus the
fix, with MolSysMT `853e9760` in `MolI_dev@3.14`. The reworked Unit 19
runs all four cells in an isolated kernel with verified provider origins.
The existing `scene-contracts` suite passes all eight native scenarios in
Chromium 143 with software WebGL2, including the restored clipping plane
and dynamic membership over three structures. The new region lookup has
direct Python coverage. The browser suite covers the shared renderer path
for resolved plane geometry.
