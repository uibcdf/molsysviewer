# Measurements

A measurement draws a distance, angle or dihedral between points in the scene and reports
its value. It is an overlay: it has a tag, it can be hidden and deleted, and it belongs to
a layer.

For a worked example inside a full workflow, see
{doc}`../cookbook/workbench_scientific_workflow`.

## Adding one

Each endpoint is a selection. A distance takes two, an angle three, a dihedral four:

```python
import molsysviewer as msv

view = msv.demo["1TCD"]

view.measurements.add_distance(
    selection_a="atom_index==[0]",
    selection_b="atom_index==[10]",
    tag="d1",
)
```

```python
view.measurements.add_angle(
    selection_a="atom_index==[0]",
    selection_b="atom_index==[10]",
    selection_c="atom_index==[20]",
    tag="a1",
)
```

If you already have the indices, pass `atom_indices_a=[…]` instead of a selection
expression. The two forms are interchangeable and you can mix them between endpoints.

## When an endpoint is more than one atom

A selection that resolves to several atoms is not an error. What happens then is the
**endpoint policy**: it decides which single point the endpoint stands for.

```python
view.measurements.set_endpoint_policy("centroid")
```

Set it per measurement with `endpoint_policy=`, or change the default for the view as
above. `set_representative_atom` refines it per molecule class — `protein`, `nucleic`, `lipid` or
`other` — for example making every protein group measure from its `CA`:

```python
view.measurements.set_representative_atom(target="protein", atom_name="CA")
```

This is the part worth getting right before you read numbers off a picture. A distance
between two residues means nothing until you have said which atoms it runs between.

## Reading the values

`view.measurements.frame_series(tag)` returns one local structure index, value and
status per frame. Distances use angstroms and angles and signed dihedrals use
degrees. A valid zero is numeric. An undefined angle or dihedral has value
`None` and status `undefined-geometry`. Other missing readings distinguish
`missing-coordinates` and a `broken` attachment. The `sources` dictionary
maps each contributing load to runs of `[original_start, local_start, length]`.
Repeated or reordered extractions retain those original indices.

Signed dihedrals follow `molsysmt.structure.get_dihedral_angles` for the same
ordered quartet. MolSysViewer 0.24.0 cached the opposite sign. Opening an MSV
recalculates the measurement from its saved coordinates. For example, the
pentalanine quartet `[0, 5, 9, 18]` on source frame 0 reads +43.210564°,
where the 0.24.0 session stored −43.210564°. When comparing with an old
figure, keep the atom order and the viewer version with the reported value.

```python
reading = view.measurements.frame_series("a1")
view.trajectory_plot.show(reading["values"], tag="angle-trace", y_label="Angle (degree)")
```

In **Studio → Measures → Show Trajectory Series**, the table shows the active
frame and its neighbours. Select a frame number to inspect it. The count
shows how many samples contribute to the mean. Distances and bond angles
use the arithmetic mean. Signed dihedrals use the circular mean, so +179°
and −179° average to half a turn (±180°). **R** is the length of the mean
unit vector. It ranges from zero for cancelling directions to one for
identical directions. Studio shows a dash for the mean if R is at most
10⁻¹² or if all readings are missing.

The plot keeps the values at the time you create it. After a coordinate edit, obtain
a fresh reading and call `trajectory_plot.update` to replace that observation.

```python
view.measurements.info("d1")
view.measurements.records()
```

`info` gives one measurement in full, including the atoms each endpoint resolved to and
whether it is `broken`. The detached records returned by `records()` keep
the series and report the active sample in `options["value"]`. A gap omits
this key. A broken measurement has neither a value nor a usable series.

For a complete trajectory, `series` returns a unit-bearing array. It returns
`None` when any frame lacks a reading. Use `frame_series` to recover the
defined neighbours and the reason for each gap.

```python
view.measurements.series("d1")
```

## Managing

```python
view.measurements.tags()
view.measurements.count()

view.measurements.hide("d1")
view.measurements.show("d1")
view.measurements.set_tag("d1", "catalytic-pair")
view.measurements.delete("catalytic-pair")
view.measurements.clear()
```

`view.measurements.settings()` reports the current endpoint policy and representative
atoms, which is what you want when a value looks wrong and you are not sure which
convention produced it.

## What survives a save

Measurements are part of `view.export_state()`, with their endpoint selections rather than
resolved indices, so they come back with {doc}`../export/state` on a compatible structure.
The endpoint policy and representative atoms travel with them.
