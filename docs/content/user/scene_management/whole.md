# Whole

`Whole` controls the baseline representation for the whole molecular system.

Use it when you want a single default style (for example, cartoon for the full protein).
If you want different representations for different selections, use {doc}`regions`.

## Set a baseline representation

```python
import molsysviewer as msv

view = msv.demo["181L"]

view.whole.set_representation("cartoon")
view.whole.set_representation("ball-and-stick")
view.show()
```

You can also apply a Mol* preset:

```python
view.whole.set_representation(preset="polymer-and-ligand")
```

The whole also owns the baseline structural colour scheme:

```python
view.whole.set_color_scheme("secondary_structure_default")
```

For one uniform color, use the base per-atom color layer:

```python
view.whole.set_color("cornflowerblue")
```

Changing the whole representation updates regions that explicitly inherit from
it (`region.set_representation("inherit")`). Regions with their own
representation keep their own visual state.

## Map a scalar property

Use `set_color_by_property` to keep a supplied measurement with its
colours. In this example the values are illustrative. The first value
belongs to group 2, group 0 has a measured zero and group 1 has no
measurement. All other groups keep the structural theme.

```python
puw = msv.pyunitwizard
view.whole.set_color_by_property(
    puw.quantity([0.2, 0.0, 0.0], "nm"),
    name="RMSF",
    source="Illustrative residue measurements",
    element="residue",
    indices=[2, 0, 1],
    mask=[False, False, True],
    value_range=puw.quantity([0, 4], "angstrom"),
    palette="viridis",
    missing_color="#bdbdbd",
)
scale = view.whole.color_property
assert scale["values"] == [0.2, 0.0, None]
assert scale["element"] == "group"
view.show()
```

Supply one value per distinct, zero-based index in the loaded system.
Choose `atom`, `group` or `residue`. Residues use group indices even
when chains repeat the same residue numbers. A true mask entry, `None`
or NaN marks a missing value. Its original numeric placeholder is discarded.
An omitted index receives no colour from this layer.

An automatic range spans the measured values. A constant series uses
the first palette colour. Give a fixed range to compare systems or
display an entirely missing series. Physical bounds need compatible
units. Unit-free scores such as supplied pLDDT can use `[0, 100]`.
MolSysViewer never treats a B-factor column as confidence automatically.

Open **Studio → Whole** and find **RMSF** in the colour controls.
The legend shows the source, unit, scale and missing-data key. In this
example one of the three mapped groups is missing. Group 0 contributes
a measured zero. Groups outside the mapping do not enter that count.

To compare two structures, set **Minimum** and **Maximum** in the unit
shown on each legend, then choose **Apply range**. For example, 0 to
0.4 nm corresponds to 0 to 4 Å. Use the same palette and missing colour
on both views. Values outside the limits take the nearest endpoint
colour. Equal limits use the first colour. The measurements stay unchanged.
Use Undo to recover the previous range. Editing requires a live Python
session. The Studio legend leaves an existing canvas legend intact.

The experimental `color_property` returns a detached copy of the data,
the unit, the scale and the palette. After extraction, compare `indices`
with `source_indices` to trace surviving rows. Saving an MSV session
or MSVP project preserves the mapping. Replacing the layer with ordinary
colours or resetting it removes the property.

## Hide/show the whole representation

```python
view.whole.hide()
view.whole.show()
```

Hiding the whole hides only the baseline. Regions with their own representation
remain governed by their region visibility. Regions in the base/None state have
no own visual and therefore disappear while the whole is hidden.

## Reset representation and colours

```python
view.whole.reset_representation()
view.whole.reset_colors()
view.reset_all_colors()
```

`whole.reset_representation()` restores the load-time baseline style.
`whole.reset_colors()` clears only the whole/base colour layer and restores the
structural theme underneath region colour layers. Use `view.reset_all_colors()`
when you intentionally want to clear every whole and region colour layer.
