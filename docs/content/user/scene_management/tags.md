# Tags

Give each object a short name that you can reuse later. Each registry
tracks its own names. For example, a shape tag identifies the drawing,
and a layer tag names the group that controls it.

## Name two shapes in a shared layer

```python
import molsysviewer as msv

view = msv.demo["181L"]
view.shapes.add_links(atom_pairs=[[0, 1]], tag="edge-a", layer_tag="edges")
view.shapes.add_links(atom_pairs=[[2, 3]], tag="edge-b", layer_tag="edges")
view.show()
```

Toggle the group or clear just one drawing.

```python
view.layers["edges"].hide()
view.layers["edges"].show()
view.shapes.clear(tag="edge-a")
```

Use `view.shapes.clear()` to remove all shapes. See {doc}`layers` to rename
or remove a group.

## Name a region

```python
site = view.regions.add(selection='group_name=="BNZ"', tag="ligand", representation="ball-and-stick")
assert view.regions["ligand"] is site
site.hide()
```

A region tag names a structural selection. See {doc}`visibility` for the
effect of hiding the region on the molecular representation.
