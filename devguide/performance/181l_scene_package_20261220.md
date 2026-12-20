# Portable 181L publication frame

**Phase 3, single-frame package verified.** The experiment freezes the
[December 15 publication figure](181l_publication_20261215.md) at frame 0
with its original atom indexing. A standalone Python reader can reopen
the archive from another directory with only the standard library.
[Package and reproduction](../development_data.md#december-20-portable-181l-frame)

## What the package carries

| Member | Contents |
| --- | --- |
| `manifest.json` | Format `molsysviewer.frozen-scene`, version 1, required features, member sizes and SHA-256 digests |
| `scene.json` | Source and frame identity, perspective camera, box, structural section, wall recipe and mouth clips, lining, atom anchors and legend |
| `observation.json` | The unmodified scientific observation from the publication PNG, serialized as canonical JSON |
| `atoms.json` and `bonds.json` | The ordered atom table and 1,322 bonds with source indices, order and kind |
| `coordinates.f64le` | The 1,441 ordered positions as consecutive triples of little-endian binary64 numbers in Å |

The [producer](../../devtools/benchmarks/rendering_181l_scene_package.py)
reopens the exact MSV, matches the recorded camera and scientific state,
and verifies the atom and coordinate digests against the PNG observation.
The source occurrence and both index bases are explicit. The format covers
this frozen publication scene. It carries no source path, external
assets, executable code or dependency on an MSV at read time.

## Coordinate and clipping conventions

Positions use the right-handed MolSysViewer world in Å. The archive
records the perspective camera's position, target, up vector and
vertical field of view in radians. It retains the source resolution
of 800 × 600. The structural plane's saved point is converted once
from nm to Å. For the stored plane, the retained side is
`dot(position - point, normal) < 0`. Inverting it keeps the opposite
side including the boundary. This follows the [native convention](../../molsysviewer/js/src/plugin/clip-plane.ts).

The structural cut applies to the molecular representations. Each mouth
clip applies to the channel wall. Derive its point from the corresponding
mouth centroid and its outward normal from the lining centroid towards
that point, as in the [native pocket builder](../../molsysviewer/js/src/shapes/pocket-surface.ts).
The reader recomputes these planes from the portable positions. It checks
the 53 lining identities, both groups of 17 and 10 mouth atoms, and the
chain A Asp10 O label at source index 82. It also binds the cut and camera
to the retained publication observation.

The [reader](../../devtools/benchmarks/portable_scene.py) counts 741 atom
centres on the original retained side and 700 when inverted. These counts
classify positions. Visual clipping also acts on surface and bond
geometry, which is left for the importer comparison.

## Validation and next step

The archive has deterministic member bytes and refuses to replace a
destination. The reader accepts only the expected bounded, uncompressed
members and validates them before parsing the scene. The tests reject
duplicate or missing members, a symlink, an unsupported feature, changed
coordinates, a wrong atom, a missing mouth and an inverted cut claiming
the original observation. A second standalone reader and the reader with
MolSysViewer agree on the recovered scene. The reference comparison also
rejects changed data accompanied by an internally consistent observation.

The wall currently travels as atom membership and Gaussian surface
parameters. The package records which support objects were hidden and
preserves label presentation parameters for later interpretation. Wall
mesh, material and annotation realization remain open. Compare direct
geometry transfer against the Mol* GLB control next. The
[feasibility experiment](../render_quality_vision.md#feasibility-check-on-181l)
produced the same GLB bytes with and without the structural clip. Use that
case to prove that a receiver applies all three explicit planes before
building an editable Blender project.
