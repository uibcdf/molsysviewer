(User_Overlays_Shapes_Links)=
# Links (networks)

Links render cylinders connecting pairs of points or atoms — useful for
interaction networks, hydrogen-bond graphs, or custom connectivity overlays.

## Minimal example — atom pairs

```python
import molsysviewer as mv

view = mv.demo["1TCD"]

# Connect atom 10 to atom 42, and atom 55 to atom 78
view.shapes.add_links(
    atom_pairs=[[10, 42], [55, 78]],
    color=0x4499ff,
    tag="hbond-network",
)
view
```

## Explicit coordinate pairs

```python
# Provide start/end coordinates directly (Å)
pairs = [
    [[0, 0, 0], [5, 0, 0]],
    [[5, 0, 0], [5, 5, 0]],
]
view.shapes.add_links(
    coordinate_pairs=mv.pyunitwizard.quantity(pairs, "angstroms"),
    radius="0.15 nm",
    color=0xff8800,
    alpha=0.7,
    tag="custom-links",
)
```

## Per-link colors and radii

```python
view.shapes.add_links(
    atom_pairs=[[10, 42], [55, 78], [100, 130]],
    color=[0xff0000, 0x00ff00, 0x0000ff],
    radius=mv.pyunitwizard.quantity([0.1, 0.2, 0.15], "nm"),
    tag="colored-links",
)
```

## Key options

| Parameter | Default | Description |
|---|---|---|
| `atom_pairs` | `None` | List of `[i, j]` atom-index pairs. Uses current structure coordinates. |
| `atom_index_space` | `None` | Declared axis of the submitted pairs. Existing calls use displayed indices. |
| `entity_refs` | `None` | One JSON object per atom pair. With no explicit space, the pairs use `"viewer_local"`. |
| `coordinate_pairs` | `None` | Quantity with shape `(n, 2, 3)` and explicit length units. |
| `structure_coordinate_pairs` | `None` | Per-structure arrays of coordinate pairs in Å, or `None` to hide a frame. |
| `radius` | `"0.2 nm"` | Cylinder radius (scalar or one per link). |
| `color` | `0x4499ff` | Hex color (scalar or one per link). |
| `alpha` | `1.0` | Global transparency (0–1). |
| `color_by` | `None` | `"link"`, `"pocket"`, or `"chain"` for categorical coloring. |
| `tag` | auto | Tag for selective clear/hide. |
| `layer_tag` | `None` | Group tag for batch visibility control. |

## Clearing

```python
view.shapes.clear(tag="hbond-network")
view.shapes.clear()
```

## Identifying a picked link

If two models use the same residue numbers, attach a separate reference
to each pair. You can then recover the model and the original endpoints
even when a selection changes the displayed atom numbers.
This support is available on the development branch after 0.26.0.

```python
import molsysviewer as mv
from molsysviewer.shape_adapters import add_indexed_edges

with mv.demo["dialanine"] as seed:
    view = mv.new_view(seed.molsys, selection=[2, 5, 10, 12])

edges = mv.IndexedEdgeGeometry(
    coordinates=(),
    atom_pairs=((2, 5), (12, 10)),
    atom_index_space="source",
    unit="nm",
    refs=({"model": "A", "residue": 7}, {"model": "B", "residue": 7}),
)
add_indexed_edges(view, edges, radius="0.02 nm", tag="contacts")

def inspect_link(event):
    if event.get("kind") == "shape" and event.get("tag") == "contacts":
        print(event["entity_ref"], event["atom_index_space"],
              event["source_atom_pair"], event["atom_indices"])

view.on_click(inspect_link)
view
```

Clicking the second cylinder reports model B, source pair `[12, 10]`
and displayed indices `[3, 2]`, in endpoint order. The reference contains
only the metadata you supplied. You can also read the last click with
`view.get_last_click_event()`. A whole-layer selection has no unique edge.

- Use `"source"` or `"molecular_system"` for the atom axis recorded for
  one input before selection. Missing endpoints and ambiguous mappings
  raise an error before the layer is added.
- Use `"viewer_local"` for the current displayed indices, including a
  system assembled from several inputs. Store the original model and
  atom identifiers in the reference if you need them.
- Supply one JSON object per pair. Saving a session and reopening the
  `.msv` file preserves the references. Register callbacks again on the
  reopened view. Extracting a subset removes links that lose an endpoint
  and keeps the references and styles aligned with the remaining pairs.
- This identity applies to atom pairs. Coordinate-only links and
  `structure_coordinate_pairs` do not support per-edge references.

## Trajectory-aware links

Use one list of coordinate pairs in Å per structure. In this example
the link moves between the first two structures and disappears in the third.

```python
import molsysviewer as mv

with mv.demo["pentalanine"] as seed:
    view = mv.new_view(seed.molsys, structure_indices=[0, 1, 2])

view.shapes.add_links(
    structure_coordinate_pairs=[
        [[[0, 0, 0], [5, 0, 0]]],
        [[[0, 0, 0], [5, 5, 0]]],
        None,
    ],
    tag="dynamic-links",
)
view
```
