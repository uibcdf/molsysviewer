(User_Cookbook_Pocket_Surface)=
# Cutting a wall through a selected atom

Place a clipping plane through one atom to inspect an interior. This example
uses dialanine to illustrate the geometry. Replace the example indices with
the lining atoms from your analysis. The point must be in Å.

```python
import molsysviewer as msv
from molsysviewer import pyunitwizard as puw

view = msv.demo["dialanine"]
point = puw.get_value(view.get_coordinates(selection=[8]), to_unit="angstrom")[0, 0]
view.shapes.add_pocket_surface(
    atom_indices=[8, 1, 4],
    scalars=[0.0, 0.5, 1.0],
    color_map="viridis",
    grid={"resolution": 0.5, "smoothness": 1.0},
    clip_plane={"point": point.tolist(), "normal": [0, 0, 1]},
    tag="cut-wall",
)
view
```

The cut removes the side toward positive Z. Reverse the normal to keep that
side. To derive a plane from a mouth, use the atom groups described in
{ref}`User_Pocket_Shapes`.
