# Anisotropy ellipsoids/disks

Draw two illustrative ellipsoids with different orientations and axis lengths.
The second uses a cyclic permutation of the principal axes.

```python
import molsysviewer as msv

from molsysviewer import pyunitwizard as puw

view = msv.View()
view.shapes.add_anisotropy_ellipsoids(
    centers=puw.quantity([[0, 0, 0], [4, 0, 0]], "angstrom"),
    eigenvalues=[[3,2,1],[2,1.5,0.8]],
    eigenvectors=[
        [[1,0,0],[0,1,0],[0,0,1]],
        [[0,1,0],[0,0,1],[1,0,0]],
    ],
    scale=1.0,
    max_eccentricity=5.0,
    color_mode="anisotropy",
    tag="ellipsoid-demo",
)
view.show()
```

## Adjust the appearance

- Provide either `eigenvalues` + `eigenvectors`, or `tensors`, or `principal_directions` (disks).
- `scale`: global scaling of axes.
- `max_eccentricity`: clamp to avoid extreme shapes.
- `color_mode`: `"anisotropy"` (default) or a custom color map via `color_map`/`colors`.
- `values`: optional per-center scalar to drive coloring.
- `alpha`: transparency for the glyphs.

See {doc}`../overlays/shapes/anisotropy` for the input formats and {doc}`../export/index` to share the scene.
