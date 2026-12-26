(User_Overlays_Shapes_Vectors)=
# Displacement vectors

Displacement vectors render arrows (cylinder + cone) to visualise directions
and magnitudes — for example, normal modes, force vectors, or per-atom
displacements between two structures.

## Minimal example

```python
import molsysviewer as msv
import numpy as np
import pyunitwizard as puw

view = msv.demo["dialanine"]

# Four vectors at explicit origins. Coordinates and magnitudes carry units:
# a bare array is refused rather than assumed to be in Å.
origins = puw.quantity(np.array([[0, 0, 0], [4, 0, 0], [8, 0, 0], [12, 0, 0]], dtype=float), "angstroms")
vectors = puw.quantity(np.array([[0, 0, 3], [0, 0, -2], [1, 1, 2], [-1, 0, 3]], dtype=float), "angstroms")

view.shapes.add_displacement_vectors(
    origins=origins,
    vectors=vectors,
    tag="mode-arrows",
)
view.show()
```

## Using atom positions as origins

```python
# Illustrate a uniform translation of 1 Å along the x axis.
n_atoms = view.whole.get(n_atoms=True)
displacements = puw.quantity(np.tile([1.0, 0, 0], (n_atoms, 1)), "angstrom")

view.shapes.add_displacement_vectors(
    origins=None,
    vectors=displacements,
    atom_indices=list(range(len(displacements))),
    tag="translation",
)
```

## Key options

| Parameter | Default | Description |
|---|---|---|
| `origins` | — | `(n, 3)` origin coordinates, with units. Always passed: use `origins=None` to take the origins from `atom_indices` instead. |
| `vectors` | — | `(n, 3)` displacement vectors, with units. |
| `atom_indices` | `None` | Use current structure coordinates as origins. |
| `length_scale` | `1.0` | Global scale factor applied to vector lengths. |
| `min_length` | `"0.0 nm"` | Vectors shorter than this after scaling are skipped. |
| `max_length` | `None` | If set, normalize so the longest vector equals this value. |
| `color_by` | `None` | `"norm"` — color by vector magnitude; `"component"` — color by a single axis. |
| `palette` | `None` | Color palette name or Matplotlib colormap for continuous coloring. |
| `color_component` | `2` | Axis index (0/1/2) used when `color_by="component"`. |
| `radius_scale` | `0.05` | Arrow shaft radius relative to final length. |
| `tag` | auto | Tag for selective clear/hide. |
| `layer_tag` | `None` | Group tag for batch visibility control. |

## Coloring by norm

```python
view.shapes.add_displacement_vectors(
    origins=origins,
    vectors=vectors,
    color_by="norm",
    palette="RdBu",     # diverging Matplotlib colormap
    tag="colored-arrows",
)
```

## Clearing

```python
view.shapes.clear(tag="mode-arrows")   # remove one set
view.shapes.clear()                     # remove all shapes
```
