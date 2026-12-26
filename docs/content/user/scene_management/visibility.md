# Visibility

## Hide solvent while keeping the structure

The whole draws the baseline representation. A hidden, enabled region
excludes its atoms from that baseline and hides its own representations.
This works even when you give the region no representation of its own.

```python
import molsysviewer as msv

view = msv.demo["1TCD"]
view.whole.set_representation("ball-and-stick")
waters = view.regions.add(selection='molecule_type=="water"', tag="waters")
waters.hide()
view.show()
```

The water atoms remain in the molecular system. Try the next three calls
one at a time to see how visibility and enablement interact.

```python
waters.disable()   # suspend the region, so the baseline can draw water
waters.enable()    # apply the saved hide request again
waters.show()      # release this region's mask
```

Another enabled, hidden region can still mask some of those same atoms.
A separate region with its own visible representation can draw them
independently. See {doc}`atom_masking` for migration from earlier releases.

## Show only the protein

Hide the baseline and give the protein its own representation. Any other
regions with independent visuals keep their own visibility settings.

```python
protein = view.regions.add(
    selection='molecule_type=="protein"', tag="protein", representation="cartoon"
)
view.whole.hide()
```

To restore the baseline and remove the extra cartoon, run the following.

```python
protein.delete()
view.whole.show()
```

`view.show()` displays a widget. It preserves the visibility settings.

## Toggle drawings

A layer can group shapes independently of the molecular representation.
For example, toggle a pair of illustrative links.

```python
view.shapes.add_links(atom_pairs=[[0, 1], [2, 3]], tag="links", layer_tag="overlay")
view.layers["overlay"].hide()
view.layers["overlay"].show()
```

See {doc}`layers` to rename a group or remove all its members.
