(User_Cookbook_Pocket_Blob)=
# Coloring a cavity fill by sphere

Use a scalar per center to compare parts of a cavity. These three spheres
and dimensionless scores are illustrative. Keep the scores in the same
order as the centers. Each surface group takes its color from the strongest
Gaussian contributor.

```python
import molsysviewer as msv
from molsysviewer import pyunitwizard as puw

view = msv.MolSysView()
view.shapes.add_pocket_blob(
    centers=puw.quantity([[0, 0, 0], [3, 0, 0], [1.5, 2, 0]], "angstrom"),
    radii=puw.quantity([2.0, 1.8, 1.2], "angstrom"),
    iso_level=0.25,
    smoothing=0.6,
    values=[0.0, 0.5, 1.0],
    color_map=[0x2255AA, 0xFF8844],
    tag="scores",
)
view.scene.set_legend([("Score 0", 0x2255AA), ("Score 1", 0xFF8844)])
view
```

Set `wireframe=True` to draw the same field as lines. For uniform colors
per threshold, use `iso_colors` as shown in {ref}`User_Pocket_Shapes`.
