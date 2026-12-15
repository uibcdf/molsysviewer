(User_Pocket_Shapes)=
# Showing a cavity and its lining

Choose the overlay that matches your input data. Use `add_pocket_blob` to
show a cavity described by sphere centers and radii. Use
`add_pocket_surface` to show a wall around selected atoms of a loaded system.
Both draw isosurfaces of a Gaussian density. Your analysis supplies the
cavity identity, lining atoms and any measured areas (Å²) or volumes (Å³).
Changing a display threshold leaves those measurements unchanged.

## Comparing a solid fill and a wireframe

This example uses three illustrative spheres. Specify lengths with units.
MolSysViewer converts the centers and radii to Å. The grid resolution is
in Å and the density threshold and smoothing factor are dimensionless.
Use `radius_scale` to multiply all supplied radii by the same factor.

```python
import molsysviewer as msv
from molsysviewer import pyunitwizard as puw

view = msv.MolSysView()
centers = puw.quantity([[0, 0, 0], [3, 0, 0], [1.5, 2, 0]], "angstrom")
radii = puw.quantity([2.0, 1.8, 1.5], "angstrom")
geometry = dict(centers=centers, radii=radii, resolution=0.5, smoothing=0.6)
fill = view.shapes.add_pocket_blob(
    **geometry, iso_level=0.25, iso_colors=[0x18A999], alpha=0.45, tag="fill"
)
view
```

Keep the sphere data and threshold fixed. Switch the geometry to lines to
examine the interior. A center number in a pick identifies the contributing
sphere in input order. A fill alone carries no lining atom selection.

```python
fill.hide()
wire = view.shapes.add_pocket_blob(
    **geometry, iso_level=0.25, iso_colors=[0x18A999], wireframe=True, tag="wire"
)
```

## Comparing levels

Give each level one color and one opacity, in threshold order. Supply either
`iso_level` or `iso_levels`. The legend is an explicit part of your scene.
Update it when you change the palette.

```python
wire.hide()
colors = [0x18A999, 0xF6BD60]
layer = view.shapes.add_pocket_blob(
    **geometry,
    iso_levels=[0.25, 0.5],
    iso_colors=colors,
    iso_alphas=[0.45, 0.6],
    tag="nested",
)
view.scene.set_legend([("Iso 0.25", colors[0]), ("Iso 0.5", colors[1])])
```

In development builds after 0.26.0, edit the color and opacity of each
level on the same handle. For example, make the outer surface more
transparent so you can see the inner one through it.

```python
layer.set_colors(["#2255aa", "#66bbff"])
layer.set_alpha([0.35, 0.65])
view.scene.set_legend([("Iso 0.25", 0x2255AA), ("Iso 0.5", 0x66BBFF)])
```

Use `layer.set_alpha(0.7)` or `layer.set_colors("#2255aa")` to apply one
value to every level. In Studio, open **Shapes**, select **Edit** on the
shape and find the threshold in **Style**. Each slider changes just that
level. If the colors come from a property, choose **Set all colours** to
switch to fixed colors before editing an individual level.

The handle returned by `add_set_alpha_spheres()` accepts a single color
and opacity for the supporting spheres. Contact-atom spheres keep their
own appearance.

To color the fill by a property, supply `values` per center and a `color_map`
and omit `iso_colors`. Explicit level colors take priority. See
{doc}`../../cookbook/pocket_blob` for an example.

## Adjusting the grid and switching to wireframe

To see inside an existing fill, switch both levels to wireframe on the
same handle. In development builds after 0.26.0, one call changes the
drawing in one Undo step. The sphere centers, radii, thresholds, colors
and opacities stay in place.

```python
layer.set_pocket_display(
    grid_spacing="0.075 nm", smoothing=0.7, wireframe=True, wireframe_size=1.5
)
layer.set_pocket_display(wireframe=False)
```

In Studio, open **Shapes → Edit → Style**. Change **Fill** to
**Wireframe** to reveal **Line scale**. Confirm a number with Enter or
leave the field to rebuild the surface. A finer grid takes more time
and memory. **Grid spacing** shows the requested spacing in Å.

These ranges apply to live edits. In Python, give lengths explicit units.
Smoothing and line scale are dimensionless.

| Setting | Fill | Wall |
| --- | --- | --- |
| `grid_spacing` | 0.25–20 Å | 0.1–20 Å |
| `smoothing` | 0.1–3. Larger values widen each sphere's Gaussian. | 1–3. Lower values smooth the wall. |
| `wireframe_size` | At least 0.1. The scale persists when you switch back to solid. | Unavailable |
| `radius_offset` | Unavailable | 0–10 Å added to the drawing radius of each atom |

## Coloring a wall by atom

Use the atom indices of your loaded system. This example uses dialanine and
illustrative dimensionless scores to show the mapping. The selected atoms
define the Gaussian density. Each scalar colors the surface associated with
the atom at the same position in the input list, even for unsorted indices.

```python
view = msv.demo["dialanine"]
wall = view.shapes.add_pocket_surface(
    atom_indices=[8, 1, 4],
    scalars=[-1, 1, 0],
    color_map=[0x2255AA, 0xFF8844],
    alpha=0.6,
    tag="wall",
)
view.scene.set_legend([("Score −1", 0x2255AA), ("Score +1", 0xFF8844)])
view.annotations.add("Score −1", atom_indices=[8], tag="low")
view
```

Pass one finite scalar per distinct atom. You can also use a named Mol*
palette such as `"viridis"`. If you supply `iso_colors`, each level uses
its explicit color. A wall pick returns the wall's atom list. Use the
`grid` dictionary to adjust `resolution` and `radius_offset` in Å or the
dimensionless `smoothness` parameter.

The same controls work on walls in development builds after 0.26.0.
Try a fixed color, then undo that change to see the scores again. The
wall keeps its scalar values and atom mapping throughout. Undo restores
the scene, so get the current wall by its tag before editing it again.

```python
wall.set_colors("#2266cc")
view.history.undo()
wall = view.shapes.get("wall")
```

To smooth the wall and expand the drawing radii, adjust the existing
grid. This preserves the order of the atom scores and any mouth planes.
Mol* can increase the requested spacing on large systems. If you omit
`iso_levels` when creating a wall, the default threshold follows the
wall smoothness. Supply explicit levels to keep the thresholds fixed.

```python
wall.set_pocket_display(grid_spacing="0.75 angstrom", smoothing=1.3, radius_offset="0.25 angstrom")
```

## Looking inside a buried pocket

In development builds after 0.26.0, rotate the molecule until you are
looking toward the pocket. In **Studio → Shapes**, edit the wall or
fill and choose **Cut structure here**. This adds a plane through its
center. The plane hides the part of the molecular structure between you
and the plane. It leaves the pocket, its mouth planes and your selection
intact. The button requires a loaded molecular system and a live canvas
connected to Python.

Drag the center handle to move the plane or the rim to rotate it. Use
**Viewport** to invert, hide or remove an individual plane. Each click
adds a separate plane. Undo reverses the last change.

In Python, choose the direction to discard. This example hides the
positive Z side and then restores the full structure.

```python
cut = view.scene.add_section("centroid:wall", [0, 0, 1])
cut.set_invert(True)
cut.delete()
```

The center is the mean of the distinct lining atom positions in the
current structure for a wall, or the unweighted mean of the input sphere
centers for a fill. Use it to position the cut. If a
region shares the tag, supply `wall.get_center()` as the point. Once
created, the plane stays fixed in world coordinates as the trajectory
advances. Saved sessions keep the plane.

## Clipping a mouth

For each group in `mouth_atom_indices`, the plane passes through the
group's centroid. The normal points from the lining centroid toward the
mouth. MolSysViewer clips the outward half-space. A coincident center gives
no direction and contributes no plane.

```python
wall.hide()
clipped = view.shapes.add_pocket_surface(
    atom_indices=[8, 1, 4],
    mouth_atom_indices=[[1, 4]],
    tag="clipped",
)
view.scene.set_legend(None)
```

For a manual cut, supply `clip_plane` with a `point` in Å and a nonzero
`normal`. Mouth groups take priority over a manual cut. See
{doc}`../../cookbook/pocket_surface` for a complete example.

Use the returned handle to hide, show or remove a layer.

```python
clipped.hide()
clipped.show()
clipped.delete()
```

## Inspect the triangles at a mouth

When your analysis provides a triangulation, draw its faces directly.
This example uses two illustrative triplets from dialanine. In a real
session, map the provider's indices to the displayed system first.

```python
mouth = view.shapes.add_triangle_faces(
    atom_triplets=[[8, 1, 4], [4, 1, 2]],
    colors=[0xF6BD60, 0x18A999], alpha=0.6, draw_edges=True,
    entity_refs=[{"mouth": 1, "face": 19}, {"mouth": 1, "face": 2}],
    tag="mouth",
)
```

In development builds after 0.26.0, picking a face returns its three
atom indices and the corresponding `entity_ref`. An edge returns its
two endpoints and the parent face reference. Extracting a subset keeps
complete faces and renumbers their atoms. If you also supply explicit
`vertices`, they define an independent mesh and its triplets do not
select molecular atoms. A clipping plane alone does not determine which
triangles span an opening.
