# Layers

A layer lets you hide, show or remove several scene objects together. For
example, draw two illustrative links in a single group.

```python
import molsysviewer as msv

view = msv.demo["dialanine"]
links = view.layers.add("links")
first = view.shapes.add_links(atom_pairs=[[0, 1]], tag="first", layer_tag="links")
second = view.shapes.add_links(atom_pairs=[[2, 3]], tag="second", layer_tag="links")
view.show()
```

The `tag` identifies each shape. The shared `layer_tag` places both shapes
in the same layer. Hide the layer to inspect the molecule alone.

```python
links.hide()
links.show()
```

## Rename the group

Renaming the layer keeps the two shape identities intact.

```python
links.set_tag("example-links")
assert first.layer_tag == second.layer_tag == "example-links"
assert first.tag == "first"
```

## Remove the group

Use `links.ungroup()` to keep its members as independent objects.
To remove the layer **and both shapes**, use the following call instead.

```python
links.delete()
```

See {doc}`tags` for removing one shape at a time.
