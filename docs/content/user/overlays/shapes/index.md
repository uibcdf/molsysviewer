# Shapes

Use shapes to show geometry alongside a molecular system or on an empty canvas.
For example, two sphere centers and radii can describe the same cavity as a set
of discrete spheres or as a smooth envelope. The numbers below are illustrative.

```{toctree}
:hidden:
:maxdepth: 2

spheres
pockets
channels
pharmacophore
anisotropy
links
vectors
meshes
```

## Compare two representations

```python
import molsysviewer as msv
from molsysviewer import pyunitwizard as puw

view = msv.View()
centers = puw.quantity([[0, 0, 0], [3, 0, 0]], "angstrom")
radii = puw.quantity([2.0, 1.8], "angstrom")
spheres = view.shapes.add_set_alpha_spheres(
    centers=centers, radii=radii, color_alpha_spheres=0xff8800,
    alpha_alpha_spheres=0.3, tag="cavity-spheres",
)
view.show()
```

Hide the spheres and draw two contours of a Gaussian field using the same inputs.

```python
spheres.hide()
blob = view.shapes.add_pocket_blob(
    centers=centers, radii=radii,
    iso_levels=[0.08, 0.15], iso_colors=[0x44ccff, 0x003366],
    smoothing=1.0, tag="cavity-blob",
)
```

To compare their boundaries, show the spheres again.

```python
spheres.show()
```

## Choose the geometry

- {doc}`spheres`, {doc}`pockets` and {doc}`channels` show spatial extent.
- {doc}`pharmacophore` and {doc}`anisotropy` encode site properties and orientation.
- {doc}`links` and {doc}`vectors` show connections and displacements.
- {doc}`meshes` accepts custom triangles and tetrahedra.
