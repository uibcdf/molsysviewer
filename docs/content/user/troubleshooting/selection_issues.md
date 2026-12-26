(User_Troubleshooting_SelectionIssues)=
# Selection issues

## Check the result before drawing

MolSysViewer uses the MolSysMT selection language. Check the syntax if
parsing raises an error. If a valid query returns no atoms, check the
names and identifiers in the loaded structure. For example, `chain_name`
is case-sensitive.

```python
import molsysviewer as msv

view = msv.demo["1TCD"]
indices = view.whole.select('chain_name=="A"')
print(len(indices), "atoms in chain A")
```

A group index counts from zero. A group ID from a structure file can have
a different value. See {doc}`../molecular_system/selection`.

## Unexpected matches

Compare a system-wide selection with a more specific expression.

```python
waters = view.whole.select('molecule_type=="water"')
chain_waters = view.whole.select('molecule_type=="water" and chain_name=="A"')
assert set(chain_waters).issubset(waters)
```

## Make a named region

Selecting returns indices. Create a region to keep the selection in the scene.

```python
if len(indices):
    chain = view.regions.add(atom_indices=indices, tag="chain-A", representation="cartoon")
```

To clear the interactive selection in Python and on the canvas, run

```python
view.active_selection.clear()
```

After replacing or editing a system, repeat the query. Atom indices can
change when the topology changes.
