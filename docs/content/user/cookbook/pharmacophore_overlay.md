# Pharmacophore overlay

Draw three illustrative interaction sites. The aromatic site has a normal along
Z, so you can see its disk turn edge-on as you rotate the view.

```python
import molsysviewer as msv

from molsysviewer import pyunitwizard as puw

view = msv.View()
view.shapes.add_interaction_sites(
    centers=puw.quantity([[0, 0, 0], [3, 0, 0], [6, 0, 0]], "angstrom"),
    kinds=["aromatic", "hydrophobe", "acceptor"],
    directions=[[0, 0, 1], [0, 0, 0], [0, 0, 0]],
    alphas=[0.5, 0.4, 0.6],
    tag="ph4-demo",
)
view.show()
```

## Adjust the appearance

- `radii`: glyph size (single value or per feature).
- `directions`: optional for arrows/disks; one per feature if needed.
- `colors`: override standard palette; otherwise defaults per kind.
- `alphas`: transparency per feature or a single float.
- Combine with pockets or channels in the same scene using tags.

See {doc}`../overlays/shapes/pharmacophore` for site options and {doc}`../export/index` to share the scene.
