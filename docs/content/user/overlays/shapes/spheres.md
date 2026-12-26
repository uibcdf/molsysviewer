# Spheres

Supply the center and radius as lengths. Here the origin and the radius are in ångströms.

```python
import molsysviewer as msv
from molsysviewer import pyunitwizard as puw

view = msv.View()
sphere = view.shapes.add_sphere(
    center=puw.quantity([0, 0, 0], "angstrom"), radius="3 angstrom",
    color=0x00ff00, alpha=0.4, tag="demo",
)
view.show()
```

## A set of alpha spheres

The orange spheres have individual radii. The optional blue markers share a
radius and use a separate array of positions.

```python
sphere.hide()
view.shapes.add_set_alpha_spheres(
    centers=puw.quantity([[0, 0, 0], [4, 0, 0]], "angstrom"),
    radii=puw.quantity([2.0, 1.5], "angstrom"),
    atom_centers=puw.quantity([[0, 0, 0], [4, 0, 0]], "angstrom"),
    atom_radius="0.8 angstrom",
    color_alpha_spheres=0xff8800, alpha_alpha_spheres=0.3,
    color_atoms=0x0055ff, alpha_atoms=0.6, tag="alpha-demo",
)
```
