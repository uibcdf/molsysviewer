---
summary: Advanced representations for pockets, voids, channels and interfaces.
issue: uibcdf/molsysviewer#59
status: partial
opened: 2026-07-03
closed:
verification: measured
area: [shapes, representations]
guard:
normative:
blocked_by: []
supersedes: []
---

# Proposal: Advanced Visualization Representations for Pockets, Voids, Channels, Interfaces, and Dry Components

**Partial delivery for [Forgejo #20](https://git.uibcdf.org/MolI/molsysviewer/issues/20).**
The [December 11 comparison](../../development_data.md#december-11-surface-and-comparison-replay)
checks four Gaussian representations of the same saved channel. A colored
wall follows the selected atom indices, and a fill follows the contributing
sphere centers. Solid and wireframe fills from §1.2 are available.
On December 15, [the pocket controls](../../../docs/content/user/overlays/shapes/pockets.md)
gained fixed wall colors and independent level styles in Python and Studio.
The [replay probe](../../../molsysviewer/js/tests/e2e/surface-replay.probe.ts)
checks the edited wall and nested fill against the saved camera, the 53
lining atoms and the original mapping. The wall also keeps its two mouth
planes. A provider's solvent-excluded mesh and automatic derivation of
mouth boundaries are separate work.

## Live Gaussian display checks

On December 15, 2026, the [Shapes panel test](../../../molsysviewer/js/tests/e2e/shapes-subpanel.e2e.ts)
sent committed field edits through Python to Mol* in Chromium 159. It
checked two wireframe levels with independent colors and opacities, a
line scale of 1.5 and a separate wall with a grid spacing of 0.5 Å.
The [Python checks](../../../tests/shapes/test_pocket_display.py) include
an active pm policy, validation before mutation, hidden fills and recovery.

The [181L replay](../../development_data.md#december-11-surface-and-comparison-replay)
then used a spacing of 0.75 Å for both shapes. The fill kept its 92
spheres and both levels at 0.25 and 0.5 when switching to lines. The
wall changed from 1,804 to 3,448 vertices with a smoothness of 1.3 and
a radius offset of 0.25 Å. After reopening, the live and restored layers
agreed on geometry kind and counts, color, opacity, size and clip uniforms.
Clicks on the wall returned the same 53 atoms. The camera, provider
measurements and atom mapping stayed fixed. These counts describe this
fixture on Mol* 5.13.1 with SwiftShader. The test compares live and
restored results on the same renderer.

## Structural sections through pockets

The first part of §1.4 is available in development builds after 0.26.0.
[Cut structure here](../../../docs/content/user/overlays/shapes/pockets.md#looking-inside-a-buried-pocket)
uses the existing Section controls. It places a world plane at the
mean of the sphere centers or the distinct lining atoms in the current
structure. It discards the camera side of the surrounding structure.
The user chooses when to cut. Automatic void classification and a plane
that tracks a moving cavity remain proposals.

The [Python checks](../../../tests/shapes/test_pocket_sections.py) cover
two nonconsecutive structures, overlapping region and shape names, a pm
unit policy, undo, redo and reopening. The Shapes panel browser test
checks the direction against the camera and removes both handles on undo.
The 181L probe decodes the clipping uniforms of visible structural objects
after editing and reopening. It checks their plane against the original
input points and camera independently of the wall's two mouth planes.

## Channel and mouth checks

On December 15, 2026, the original smoothed tube stopped at 10.963 Å on
a 12 Å fixture and drew a 1.287 Å radius at the 0.5 Å station. The
[core Chromium check](../../../molsysviewer/js/tests/e2e/channel-profile.e2e.ts)
now measures both values from Mol* mesh vertices and picks the expected
station. [Geometry tests](../../../molsysviewer/js/tests/unit/channel-profile.test.ts)
check intermediate radii, transverse sections and independent rings.
The [Python tests](../../../tests/shapes/test_channel_profile.py) cover
unit conversion, station identities, session recovery and extraction.

Local checks used Chromium 159, SwiftShader and the installed Mol* 5.13.1.
The following checks used separate provider checkouts and are outside CI.

- TopoMT `a70d7c71` supplied the synthetic `straight_tube_narrow_dense`,
  `slab_pore_r4_t6` and `curved_tube_120` paths from its centerline test.
  The local probe passed the skeleton values in nm and explicitly supplied
  station references to both render adapters. All 42, 7 and 62 stations
  matched their tube sections and oriented rings in Å. The check measured
  ring thickness independently of in-plane radius. The provider chooses
  station and edge minima.
- OpenCASTp `848f37c` supplied channel 1 of 181L through its Python backend.
  After saving and reopening the scene, the two mouths retained 8 and 16
  faces. Every face group matched the provider triplet and its vertices
  matched the displayed atoms within 0.0001 Å. MolSysViewer renders the
  supplied triangles. The provider owns their topology and measurements.

The December 15 add-on checks used review branches and a development build
of MolSysViewer. They do not establish released add-on compatibility.

- TopoMT `f7d26bee` forwarded the references itself. Two adjacent stations
  in `branched_tube_y.pdb` share their center and radius. Rejecting all
  repeated points had prevented the whole channel from rendering. The
  mesh now skips that span. The Chromium pointer test above checks the two
  sides separately with tetrahedron IDs 319 and 187. The recovered DFND
  scene supplied 25 path groups, 14 branch groups, 25 profile rings, one
  minimum-radius ring and three mouth rings.
- OpenCASTp `40821ec` supplied 24 indexed faces for the two mouths of
  181L channel 1. The original supporting spheres lacked `layer_tag` in
  their drawing message. Recovery filled it in, changing the exported
  scene. The [support test](../../../tests/shapes/test_alpha_sphere_set.py)
  now checks complete state equality before any edit and exact options
  after history navigation and recovery.
- For each of these 92 groups the [Chromium replay](../../development_data.md#december-15-channel-and-mouth-picks) used
  `Harness.pickShapeGroup` on a reopened scene and compared the click,
  hover and context references to the provider records. It also checked
  the 24 face colors and mapped atom triplets. This exercises Mol* group
  resolution. Screen-space pointer coverage is the smaller fixture above.

These checks cover the variable-radius tubes and ring profiles in §2.1–2.2
and explicit face rendering in §1.1. Chemical classifications, accessibility
thresholds and physical passage through a gate require provider evidence.

## Abstract

We propose a comprehensive visualization design system for molecular topography features in `topomt` and `molsysviewer`. By integrating and adapting representation paradigms from leading platforms (such as CASTp's mouth caps, fpocket's chemical spheres, Caver/MOLE's variable-diameter tubes, HOLE's stacked ring profiles, and P2Rank's surface heatmaps), we aim to provide researchers with a rich visual toolkit to inspect, analyze, and communicate molecular cavity physics.

---

## 1. Wet Components: Pockets and Voids

### 1.1. Pocket Envelopes & Mouth Caps (CASTp Style)
Instead of rendering pockets as raw disjoint tetrahedra, this representation builds a continuous boundary envelope:
*   **Cavity Wall Mesh**: Renders a partial Solvent-Excluded Surface (SES) covering only the pocket-lining atoms. The mesh is bicolored: a warm/saturated color on the inner wall (facing the pocket) and a neutral color on the outer wall (facing the protein interior) to provide depth contrast.
*   **Translucent Mouth Caps**: Traces the boundary faces bordering the external solvent (`OCEAN`) and triangulates them into flat or slightly curved translucent "caps" or "lids" spanning the mouth portal.
*   **Scientific Value**: Clearly separates the interior chamber from the exterior gateway, showing exactly where a ligand enters the pocket.

### 1.2. Wireframe Density Isosurfaces (SurfNet Style)
An alternative to solid volumetric meshes which can block the view of internal ligands or critical residues:
*   **Contour Grid Wireframe**: Computes a volumetric density grid around the pocket's residence spheres and renders it as a clean wireframe isosurface.
*   **Scientific Value**: Provides a transparent envelope showing the overall pocket volume while keeping the pocket-bound ligand and surrounding side chains completely visible.

### 1.3. Chemical Affinity Spheres (fpocket Style)
Instead of painting all residence spheres with a single uniform color:
*   **Local Property Mapping**: Analyzes the physicochemical environment of the atoms lining each residence sphere.
*   **Affinity Color-Coding**: Colors spheres individually:
    *   **Yellow**: Hydrophobic surroundings (favorable for drug binding).
    *   **Blue**: Polar/charged hydrogen-bond acceptors/donors.
    *   **Red/Blue**: Specific electrostatic charges.
*   **Scientific Value**: Creates a visual pharmacophore/druggability map directly within the cavity volume.

### 1.4. Automated Transparency & Slicing for Voids
Voids are entirely encapsulated inside the protein volume and remain hidden under standard Cartoon or Spacefill representations.
*   **Automatic Focus & Clip**: When a void component is displayed, the viewer automatically calculates a dynamic clipping plane (slice) intersecting the void center, or sets the adjacent molecular representations to semi-transparent.
*   **Scientific Value**: Exposes internal cavities immediately without requiring manual camera clipping and transparency adjustments by the user.

---


## 2. Channels and Tunnels

### 2.1. Variable-Diameter Pipe Meshes (Caver/MOLE Style)
Renders the transport pathway as a continuous 3D tube:
*   **Clearance-Bounded Geometry**: The tube's centerline is determined by the Delaunay flow network path, and the tube's radius at each point dynamically matches the local clearance radius ($R_{\text{gate}}$ or $R_{\text{residence}}$).
*   **Bottleneck Highlighting**: The absolute narrowest point of the path (the gate controlling access) is highlighted with a bright red ring or a sphere of the corresponding gate radius.
*   **Scientific Value**: Visually reveals transport bottlenecks and internal chambers in a single, intuitive 3D shape.

### 2.2. Stacked Rings Profile (HOLE Style)
For pores and ion channels where seeing through the channel is crucial:
*   **Orthogonal Stacked Rings**: Renders a series of 2D wireframe circles perpendicular to the channel axis.
*   **Color-Coded Clearance**:
    *   **Green**: Wide regions ($R > 1.15 \text{ \AA}$, admitting water molecules).
    *   **Yellow**: Tight constriction zones (water fits tightly or must de-solvate).
    *   **Red**: Closed bottlenecks ($R < 1.15 \text{ \AA}$).
*   **Scientific Value**: Provides a skeletal wire profile of the pore that does not obstruct the view of the ion-coordinating lining residues.

### 2.3. Flow Streamlines (Dynamic Transportation)
*   **Vector Particles**: Draws small animated arrows or particles flowing along the channel graph edges.
*   **Scientific Value**: Visually illustrates solvent or ion transport directions and the paths of least resistance through the protein.

---

## 3. Interfaces and Dry Components

### 3.1. Contact Separation Sheets
*   **Bicolored Boundary Surface**: Generates a smooth, continuous surface sheet interpolating the contact zone between two interacting macromolecular bodies (e.g., protein-protein or protein-nucleic acid interfaces). The side facing Chain A is colored with Chain A's palette, and the side facing Chain B is colored with Chain B's palette.
*   **Scientific Value**: Explicitly defines the spatial boundary and shape complementarity of the interaction interface.

### 3.2. Hydrophobic Scaffold (Dry Core Skeleton)
*   **Contact Network Cylinder Mesh**: Visualizes the inaccessible dry bank core as a structural scaffold. Renders dark, thick cylinders connecting the centers of mass of packed hydrophobic residues.
*   **Scientific Value**: Represents the mechanical "spine" or folding core that stabilizes the protein's tertiary structure.

### 3.3. Convexity Heatmaps (Ridges and Protrusions)
*   **Curvature Projection**: Rather than adding meshes, projects a topographic curvature heatmap directly onto the protein's molecular surface.
*   **Color Scale**: Maps valleys (concave pockets) to cold colors and ridges (convex protrusions/loops) to hot colors.
*   **Scientific Value**: Yields a clean, non-cluttered visual summary of the protein's surface shape features.

---

## 4. Triangulation Stability & Cosphericity Guard

To guarantee that 3D visual representations remain stable and reproducible across molecular dynamics frames or minor coordinate perturbations:
*   **Coordinate Perturbation**: Applies a tiny, deterministic, simulation-safe coordinate noise (e.g., $10^{-5} \text{ \AA}$) during the Delaunay triangulation stage to break artificial cospheric degeneracies in highly ordered structures (like helices or lattices).
*   **Sliver Filtering**: Automatically identifies and collapses near-flat boundary tetrahedra (slivers) that lack physical volume, preventing them from creating unstable, flickering "bridges" in the 3D meshes.
*   **Scientific Value**: Resolves triangulation flips, ensuring that pocket shapes and mouth boundaries do not fluctuate or jitter between identical/near-identical conformations.

---

## 5. Interactive 2D-3D Trajectory Synchronization (Dynamic Fluctuation Plots)

For trajectory-based pocket breathing and gating analyses:
*   **2D-3D Synchronized Widget**: Embeds an interactive 2D line plot (e.g., using matplotlib, bokeh, or bqplot) directly alongside the 3D MolSysViewer widget in Jupyter. The 2D plot displays pocket volume or gate radius fluctuations over time.
*   **Bidirectional Interactivity**: Clicking or hovering over a time point in the 2D plot instantly updates the 3D viewer to show the corresponding frame and highlights the pocket conformation.
*   **Event Overlay**: Automatically markers key pocket events (like birth, merge, split, or collapse) directly onto the 2D timeline.
*   **Scientific Value**: Accelerates trajectory exploration by letting the quantitative data (volume/clearance) guide visual inspection.

---

## 6. Proposed API & Parameter Integration

We propose extending the `representation` parameter in `show_dfnd_components` to support these modes:

```python
def show_dfnd_components(
    view,
    topography=None,
    *,
    representation: str = 'envelope',  # 'envelope', 'wire_contour', 'affinity_spheres', 'pipe', 'rings', 'contact_sheet', 'scaffold', 'heatmap'
    ...
)
```

The rendering pipelines will map these options to specialized Mol* geometry builders (using meshes, lines, spheres, and color-mapping attributes) via the Jupyter-anywidget bridge.
