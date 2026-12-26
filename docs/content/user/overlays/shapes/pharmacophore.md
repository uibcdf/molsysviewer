# Pharmacophore overlays

Pharmacophore overlays render interaction-site glyphs (spheres, disks, arrows)
at specified positions in the scene. Use them to mark donor/acceptor positions,
hydrophobic patches, aromatic rings, or any other feature type you want to
annotate spatially.

## Quick start

```python
import molsysviewer as msv
from molsysviewer import pyunitwizard as puw

view = msv.View()
centers = puw.quantity([(2.1, 5.3, 0.8), (5.4, 3.1, 2.0), (8.0, 6.0, 1.5)], "angstrom")
kinds = ["aromatic", "hydrophobe", "acceptor"]
layer = view.shapes.add_interaction_sites(
    centers=centers, kinds=kinds,
    directions=[(0, 0, 1), (0, 0, 0), (0, 0, 0)],
    tag="ph4-demo",
)
view.show()
```

## Supported feature kinds

| Kind | Default color | Typical glyph |
|---|---|---|
| `"donor"` | blue | sphere |
| `"acceptor"` | red | sphere |
| `"hydrophobe"` | amber | sphere |
| `"aromatic"` | purple | disk with a supplied normal, otherwise sphere |
| `"positive"` | deep blue | sphere |
| `"negative"` | pink/red | sphere |
| `"metal"` | green | sphere |

Any string is accepted; unknown kinds render in grey (`0xcccccc`).

For an aromatic disk, supply its normal through `directions`. An omitted
direction or zero vector leaves the site spherical. A nonzero direction
on another kind adds a directed marker to its sphere.

## Main entry-point

```python
layer.delete()
layer = view.shapes.add_interaction_sites(
    centers=centers,          # list of (x, y, z) in Ångstroms
    kinds=kinds,              # one str per center
    radii="1.5 angstrom",    # common radius
    directions=None,          # dimensionless normal or marker direction per site
    alphas=0.7,               # float or list — optional
    colors=None,              # hex int list — overrides per-kind defaults
    color_scheme=None,        # named palette — alternative to per-kind defaults
    color_table=None,         # custom {kind: hex_int} mapping
    tag="my-ph4",             # optional label
    layer_tag="overlays",     # optional layer group
    site_keys=None,           # optional unique string per glyph for live picking
)
```

Supply one kind per center. When using per-site radii, directions, opacities
or colors, keep each array in the same order and of the same length as `centers`.

To receive the exact glyph picked in a batch, supply one `site_keys` string
per center. See [the add-on picking example](../../../developer/addons.md#picking-individual-interaction-sites).

## Color control

Three ways to set colors (in decreasing specificity):

1. **`colors`** — one hex integer per feature; ignores kind defaults.
2. **`color_table`** — maps kind strings to hex integers; falls back to built-in palette for missing kinds.
3. **`color_scheme`** — a named palette string (alternative to per-feature control).

```python
# Per-feature colors
view.shapes.add_interaction_sites(
    centers=puw.quantity([[0, 0, 0], [3, 0, 0]], "angstrom"),
    kinds=["donor", "acceptor"],
    colors=[0x0000ff, 0xff0000],
    tag="custom-colors",
)

# Custom kind table
view.shapes.add_interaction_sites(
    centers=puw.quantity([[6, 0, 0]], "angstrom"),
    kinds=["donor"],
    color_table={"donor": 0x00ff88},
    tag="custom-table",
)
```

## Opacity and size

Use `alphas` for per-site opacity from 0 (transparent) to 1 (opaque).
A scalar applies the same opacity to every site.

```python
view.shapes.add_interaction_sites(
    centers=puw.quantity([[0, 0, 0], [3, 0, 0]], "angstrom"),
    kinds=["donor", "acceptor"],
    radii=puw.quantity([1.8, 1.5], "angstrom"),      # individual radii in Å
    alphas=[0.9, 0.6],     # individual alpha values
    tag="styled-sites",
)
```

## Layer visibility

`add_interaction_sites()` returns a `ShapeLayer`. Use it to toggle the overlay
without touching the rest of the scene:

```python
layer.hide()
layer.show()
layer.delete()
```

## Cookbook

- {doc}`../../cookbook/pharmacophore_overlay` — draw three illustrative sites.
