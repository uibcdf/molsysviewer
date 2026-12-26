# Anisotropy (ellipsoids)

Anisotropy ellipsoids overlay oriented glyphs at atom or residue positions.
They are commonly used to show B-factor anisotropy tensors (from X-ray
crystallography) or normal-mode displacement ellipsoids from an elastic network
model.

## Quick start

```python
from molsysviewer import View, pyunitwizard as puw

view = View()
# Three illustrative sites with synthetic eigenvalues and rotated axes.
centers = puw.quantity([(0, 0, 0), (5, 0, 0), (10, 0, 0)], "angstrom")
eigenvalues = [[3.0, 1.5, 0.8], [2.5, 1.2, 0.6], [4.0, 2.0, 1.0]]
eigenvectors = [
    [[1, 0, 0], [0, 1, 0], [0, 0, 1]],
    [[0.8, 0.6, 0], [-0.6, 0.8, 0], [0, 0, 1]],
    [[0, 1, 0], [-1, 0, 0], [0, 0, 1]],
]

layer = view.shapes.add_anisotropy_ellipsoids(
    centers=centers,
    eigenvalues=eigenvalues,
    eigenvectors=eigenvectors,
    scale=1.5,
    color_mode="anisotropy",
    alpha=0.7,
    tag="ellipsoids-demo",
)
view.show()
```

## API

```python
layer.delete()
layer = view.shapes.add_anisotropy_ellipsoids(
    centers=centers,              # (x, y, z) per ellipsoid in Å
    eigenvalues=eigenvalues,      # [[λ1, λ2, λ3], ...] — drives axis lengths
    eigenvectors=eigenvectors,    # [[[v1x,v1y,v1z],[v2...],[v3...]], ...]
    tensors=None,                 # 3×3 matrix per site — alternative to eigen*
    principal_directions=None,    # simplified: one direction per site
    scale=1.0,                    # uniform scale factor
    max_eccentricity=5.0,         # clamps axis-length ratio
    color_mode="anisotropy",      # "anisotropy", "value", or None
    colors=None,                  # hex int per ellipsoid — overrides color_mode
    color_map=None,               # palette for value-based coloring
    values=None,                  # float per ellipsoid — drives value coloring
    alpha=0.7,
    tag="ellipsoids",
    layer_tag="anisotropy",
    name=None,
)
```

## Input modes

You can provide anisotropy in three equivalent forms:

| Parameter | Format | Typical source |
|---|---|---|
| `eigenvalues` + `eigenvectors` | diagonalized form | ANM/NMA output |
| `tensors` | 3×3 matrices | crystallographic U tensors |
| `principal_directions` | one vector per site | simplified directional indicator |

## Color modes

| `color_mode` | What drives the color |
|---|---|
| `"anisotropy"` | ratio of largest to smallest eigenvalue |
| `"value"` | per-site scalar passed via `values=` |
| `None` | single flat color (from `colors[0]` or palette default) |

```python
# Color by an illustrative per-site scalar
layer.delete()
b_factors = [10.0, 18.0, 25.0]
layer = view.shapes.add_anisotropy_ellipsoids(
    centers=centers,
    eigenvalues=eigenvalues,
    eigenvectors=eigenvectors,
    color_mode="value",
    values=b_factors,
    color_map=[0x0000ff, 0xffffff, 0xff0000],
    tag="bfactor-colored",
)
```

## Eccentricity clamping

Very elongated ellipsoids are clamped at `max_eccentricity` so the overlay
stays readable even for highly anisotropic sites:

```python
layer.delete()
layer = view.shapes.add_anisotropy_ellipsoids(
    centers=centers,
    eigenvalues=eigenvalues,
    eigenvectors=eigenvectors,
    max_eccentricity=3.0,   # limit the longest-to-shortest ratio
    tag="clamped",
)
```

## Layer visibility

```python
layer.hide()
layer.show()
layer.delete()
```

## Cookbook

- {doc}`../../cookbook/anisotropy_ellipsoids` — compare two orientations.
