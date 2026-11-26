---
summary: Resolve region centroid anchors for clipping sections.
issue: MolI/molsysviewer#374
status: open
opened: 2026-11-26
closed:
severity: low
verification: reproduced
area: [scene, regions, clipping]
guard:
normative:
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

A user cannot use the documented projection shortcut for a molecular
selection saved as a region. The course constructs the plane from a
unit-bearing geometric centroid for structure 0. That explicit point
passes. The contract needs to define the frame and ambiguity handling when
scene domains share a tag. Verify a region-based result against an
independently calculated centroid.
