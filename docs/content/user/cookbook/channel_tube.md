# Highlight a narrow station

A translucent tube gives context to a single ring. This example uses
illustrative data in Å. Replace the centers, radii and the index of the
narrow station with the ordered output of your analysis.

```python
import molsysviewer as msv
from molsysviewer import pyunitwizard as puw

view = msv.MolSysView()
centers = puw.quantity([[0, 0, 0], [2, 0.5, 0.2], [4, 1, 0.5], [6, 1.5, 1]], "angstrom")
radii = puw.quantity([1.2, 1.0, 0.9, 1.1], "angstrom")
tube = view.shapes.add_channel_tube(
    centers=centers, radii=radii, colors=[0x177E89],
    smoothing_subdivisions=3, radial_segments=32, alpha=0.4, tag="tunnel",
)
index = 2
axis = puw.get_value(centers[index + 1] - centers[index - 1], to_unit="angstrom")
marker = view.shapes.add_rings(
    centers=centers[index:index + 1], normals=[axis.tolist()],
    radii=radii[index:index + 1], colors=[0xD1495B],
    thickness=puw.quantity(0.08, "angstrom"), tag="neck",
)
view.scene.set_legend([("Tunnel", 0x177E89), ("Station 2 · 0.9 Å", 0xD1495B)])
view
```

Use `tube.hide()` to isolate the marker. Its radius is the supplied value
at this sample. Use your analysis tool to determine whether the route is
accessible to a particular probe.

See [channels](../overlays/shapes/channels.md) to show all the sections
or color them by radius.
