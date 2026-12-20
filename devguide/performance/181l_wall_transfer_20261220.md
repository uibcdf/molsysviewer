# Direct and GLB transfer of the 181L channel wall

**Phase 3, wall transfer verified on the frozen 181L frame.** Two EGL
launches reproduced the native GLB, direct wall buffers, mapped clip
records and two PNG controls byte for byte. The independent comparison
restores the unshifted world geometry and checks each plane against the
[portable frame](181l_scene_package_20261220.md).
[Evidence and replay](../development_data.md#december-20-181l-wall-transfer)

## Mesh and source mapping

The [browser probe](../../molsysviewer/js/tests/perf/wall-transfer-native.ts)
mounts the archived publication session at frame 0 with its confirmed
camera. It exports only the visible molecular shapes for the whole
structure and lining, plus the channel wall. The export excludes labels,
the editing disc and hidden support geometry. The source archive still
carries Asp10 O and the two mouth anchors.

The direct wall holds **3,448 vertices and 6,904 triangles**. The GLB holds
11 unnamed nodes mapped by export order to 10 structural render objects
and the wall. The sidecar identifies each range by its frozen scene owner,
representation ordinal and render object ordinal. Mol* references are
assigned at runtime and differ between launches. They are deliberately
absent from the persistent mapping.

The [reader](../../devtools/benchmarks/rendering_181l_wall_transfer.py)
undoes the native GLB recentering before comparing coordinates in world Å.
The ordered vertices and faces match. Maximum coordinate error was 0 Å
and the maximum normal error after normalization was 4.1 × 10⁻⁸.
The GLB stored alpha 184/255 with its blended material. The scene retains
the original 0.72 opacity. All 53 lining identities and the projected
chain A Asp10 O at source index 82 matched. The anchor differed by less
than a pixel. The mapping identifies the wall and its lining membership.
It does not assign every tessellation vertex to an individual atom.

## Why the planes travel separately

The structural section applies to all 10 structural objects. Both mouth
planes apply to the wall. Their native positions, orientations and
retained sides match the portable frame. With the structural section
removed, **120,342 of 480,000 pixels changed**. Protein covers part of
the wall in that image. The GLB bytes stayed identical within each launch.
Restoring the structural plane recovered the clipped image and clip records
exactly. Both mouth clips remained active throughout.

The receiver classifies 193,929 structural GLB triangles as retained,
200,562 as removed and 921 as crossing the structural plane. It clips
the wall triangles independently against the mouth planes. The two
geometry routes give the same uncapped wall surface area.

| Wall planes applied | Tessellated area (Å²) |
| --- | ---: |
| Neither | 1,317.745 |
| Both | 818.820 |
| Mouth 2 only | 1,109.094 |
| Mouth 1 only | 1,027.470 |

These areas describe the Mol* display mesh. The OpenCASTp scientific
observation remains the recorded provider result. Both the area
comparison and the native clip records expose a missing plane.
[Negative controls](../../tests/test_181l_wall_transfer.py) also reject
a flipped retained side, a recentering error and a displaced anchor.

## Reproduction and limits

Chrome 159 used WebGL2 through headless ANGLE/EGL on the RTX 2080 Ti
at PCI 03:00.0 with installed Mol* 5.13.1. The service ran for 33.139 s
with a memory peak of 829.2 MiB and zero swap. The receiver and the
compiler check run without a GPU. The offline comparison reproduced
`comparison.json` from shared data. In `MolI_dev@3.14`, 66 focused
transfer, package and session tests and 455 devguide checks passed.
The experiment changed no runtime or renderer bytes.

For the editable project, apply the mapper and package camera under an
explicit Blender unit conversion. Preserve the two wall planes when
inverting the structural section. Verify an off-centre anchor and
handedness after reopening a relocated `.blend`. This experiment supplies
the geometry, clip scopes and comparison controls for that work. The
actual Blender import, material and label realization, and Cycles
rendering remain open.
