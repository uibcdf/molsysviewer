---
summary: Include interaction-site geometry in the shape focus bound.
issue: MolI/molsysviewer#371
status: resolved
opened: 2026-11-25
closed: 2026-11-25
severity: medium
verification: reproduced
area: [camera, shapes, addons]
guard: tests/shapes/test_shapes.py::test_shape_focus_uses_physical_bounds_before_and_after_session_restore
normative:
blocked_by: []
supersedes: []
---

# Interaction-site focus bounds

Focusing a filled aromatic disk of radius 15 Å originally sent a 6 Å bound
with 5 Å of padding. The calculation now includes the glyph extent beyond
each center and adds the requested padding to the full batch. The extent uses
the radius and axial half-thickness of the disk, the radius of the fallback
sphere, or the current Mol* cylinder extent of a directed marker.

The regression guard checks the reported disk before and after session
recovery, alongside the sphere and outlined ring controls. The mixed batch
guard includes a directed donor at a larger radius and an aromatic site with
no normal. In a local Chromium/WebGL2 check using the Python messages and
Mol* 5.13.1 with SwiftShader, the single disk had 148 vertices, a maximum
distance of 15.047924 Å and a requested radius of 20.047923 Å. The mixed
batch had 570 vertices, a maximum distance of 50.329935 Å and a requested
radius of 50.332399 Å. Every vertex in both cases projected inside the
800-by-600 viewport and the native clipping interval after the focus draw.
The camera targeted the requested center in both cases.

[Forgejo #371](https://git.uibcdf.org/MolI/molsysviewer/issues/371)
