(User_Troubleshooting_Performance)=
# Performance

## Slow rendering

Start with a cartoon for the protein and use detailed representations only
where you need to inspect atoms.

```python
import molsysviewer as msv

view = msv.demo["1TCD"]
view.whole.set_representation("cartoon")
view.show()
```

If solvent is irrelevant to the question, create a separate system without
water. Check the atom count before using it. Positions in an index list from
the original system can change in the smaller system.

```python
import molsysmt as msm

trimmed = msm.remove(view.molsys, selection='molecule_type=="water"', to_form="molsysmt.MolSys")
assert msm.get(trimmed, n_atoms=True) < view.whole.get(n_atoms=True)
view_B = msv.new_view(trimmed)
```

## Large trajectories

Choose a subset of structures at load time, or increase the playback stride.
This example loads the first 100 structures and advances by ten at each
step. All 100 remain available for inspection.

```python
trajectory = msv.systems.pentalanine.path
view_A = msv.new_view(trajectory, structure_indices=list(range(100)))
assert view_A.player.n_structures == 100
view_A.player.set_step_size(10)
```

For playback and export settings, see {doc}`../movie/playback` and {doc}`../movie/export`.

## Overlay complexity

Toggle a group of shapes without recreating it. Clear the shapes when you
are finished with them.

```python
view.shapes.add_links(atom_pairs=[[0, 1], [2, 3]], tag="example", layer_tag="links")
view.layers["links"].hide()
view.layers["links"].show()
view.shapes.clear()
```

For a Gaussian pocket blob, try a coarser grid during exploration. Check
small features again at the intended final resolution. The following
synthetic example uses the blob's numeric grid setting.

```python
from molsysviewer import pyunitwizard as puw

overlay = msv.View()
overlay.shapes.add_pocket_blob(
    centers=puw.quantity([[0, 0, 0], [4, 0, 0]], "angstrom"),
    radii=puw.quantity([3, 3], "angstrom"), resolution=2.0, tag="coarse",
)
```

## HTML export file size

For a set of pages, share the runtime in a local directory. Distribute that
directory alongside the HTML files and preserve their relative paths.

```python
from pathlib import Path

Path("_static").mkdir(exist_ok=True)
view.export.html("figure.html", shared_runtime="_static")
```
