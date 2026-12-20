# Editable Blender project for 181L

**The 181L exit check for phase 3 passed.** Blender 4.5.17 LTS
reopened the project in a fresh profile after relocation. The independent
receiver had access to Blender, the project and the inspector. Bubblewrap
withheld network and source access. A separate system call trace also
found no access to the original package, shared data or checkout.
[Project and replay](../development_data.md#december-20-editable-181l-blender-project)

## What the project contains

The [development importer](../../devtools/benchmarks/rendering_181l_blender.py)
uses the previously verified native node mapping for ten structural
meshes and the direct wall buffers for the channel. The project retains
all original meshes, ordered coordinates and bonds, plus named
cameras, materials, plane references and three label anchors. The
`MolSysViewer 181L source` text includes the frozen label and legend
recipes for later composition. These recipes have no rendered glyphs
in this project.

The importer rotates source axes by +90° about X, subtracts the
recorded scene origin and assigns **10 Å to one Blender unit**. The
Asp10 N, CA, C and CB positions preserve signed chirality and scale.
The perspective camera preserved all three native anchor projections
within **0.000060 px** at 800 × 600. A derived orthographic camera
passed an independent analytical projection for the same anchors.
The Blender receiver recovered the 53 lining identities and verified
sampled vertex positions and normals, topology counts and 0.72 wall
opacity. It also compared the plane positions, normals and scopes
with the frozen scene.

In Blender, select **Structural section · Invert cut** in the
Outliner and switch **Invert cut** under the object's Custom
Properties. It selects the other baked structural half in the
viewport and render using built-in drivers. At the fixed section the
source-atom-centre counts were 741 and 700. Structural triangle counts
after bisection were 194,850 and 201,483. Both halves together recovered
the original structural surface areas within 0.000003 Å² per mesh.
Switching back restored the original inspection.

The channel remained on the same mesh throughout. Blender recovered
818.820031 Å² with both mouths applied and a larger wall upon removing
either plane independently. All four wall area controls were within
0.000034 Å² of the offline polygon clip. These areas describe the
display mesh. The scientific OpenCASTp values stay in the source
record. The three fixed plane references and underlying meshes are
editable. Moving a plane requires rebuilding its baked cut. The
[Blender importer](../../devtools/benchmarks/blender_181l_project.py)
constructs uncapped cuts with BMesh.

## Cost and remaining scope

The bounded import took 4.457 s and peaked at 392 MiB. The independent
ordinary reopening took 1.420 s and peaked at 219.4 MiB. The isolated,
ordinary and traced receptions produced byte-identical inspection JSON.
In Linux and `MolI_dev@3.14`, all 67 selected tests passed with the exact
Blender executable, including the relocated project and wrong-scope
negative. There is no Blender dependency in the main package.

The [Molecular Nodes API](https://bradyajohnston.github.io/MolecularNodes/api/reference/Molecule.html)
exposes editable atom data and biological-assembly transforms. It is
a candidate for procedural molecular styles. Receiving that route
still needs a pinned extension, an assembly fixture with explicit
transform and atom mappings, and the same provider wall and overlay
checks. This 181L project carries the tessellated render objects
already present in Mol*.

The next implementation is the optional
[Cycles CPU worker](../pre_1_0_rendering_work_plan.md#4-still-images-with-blender-cycles).
Its render, process cleanup and image comparison remain open.
