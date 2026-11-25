# MolSysMT

MolSysViewer builds on top of [MolSysMT](https://www.uibcdf.org/molsysmt).

MolSysMT is the part of MolSysSuite that defines what a *molecular system* is, how it can be represented in different forms, and how you can query it. In practice, this is what makes features like selection strings, element levels (atom/group/molecule/...), and structure indexing feel consistent across the suite.

MolSysViewer does not invent its own definition of a molecular system. Instead, it adopts MolSysMT's model and uses it everywhere:

- When you load data, MolSysViewer relies on MolSysMT to interpret topology and structures.
- When you write selections, MolSysViewer relies on MolSysMT to parse and evaluate them.
- When you ask the whole or a region about the system — `view.whole.get(...)`, `view.whole.info(...)`, `view.whole.select(...)`, and their `region` counterparts — you are using MolSysMT concepts through a viewer-oriented API.

## Backend and optional tools

MolSysMT is required for the core viewer, including its native scientific
visualization tools. You do not enable an add-on to load a system or display
supported calculated interactions. Additional molecular preparation, editing
and general analysis tools belong to the scientific library and its add-on
interface. See {doc}`what` for this boundary and {doc}`addons` for current
extension availability. Compatible source checkouts provide the experimental
MolSysMT tools add-on. Its expert Python API follows the MolSysMT module
structure, and selected tools are available in Studio. Check the provider
reference for the tools, scientific limits, and compatibility notes.
[MolSysMT tools reference (source snapshot)](https://github.com/uibcdf/molsysmt/blob/7eb24c4ff403911939f96899dd6fee76ff4c8ef5/docs/content/user/tools/molsysviewer_tools.md)

Direct Python edits of the mutable system held by `view.molsys` do not promise
automatic scene updates. The advanced `view.apply_system_edit(...)` boundary
reconciles an explicitly supplied system and requires appropriate atom maps for
index-changing edits. It currently clears scene Undo/Redo and invalidates
interaction coverage by default. Follow its documented contract; it is not a
molecular Undo or general rollback mechanism.

## Asking MolSysMT questions about a view

The whole and every region expose MolSysMT-backed `get`, `info`, `select`, and `convert`
methods. They take MolSysMT's own argument names, so what you know from `msm` transfers
directly. Predicate functions such as `contains` and `is_composed_of` remain functions in
MolSysMT rather than methods on the view.

### Asking what the system holds

`view.whole.get(...)` reads attributes and `view.whole.info(...)` prints the summary table; a
region answers the same two questions about its own atoms. Two more
answer yes or no, and the difference between them is worth having straight:

```python
import molsysmt as msm
import molsysviewer as msv

view = msv.demo["1TCD"]

msm.contains(view, protein=True)                    # True  — there is protein in it
msm.is_composed_of(view, protein=True)              # False — but it is not *only* protein
msm.is_composed_of(view, protein=True, water=True)  # True  — protein and water is all of it
msm.contains(view, lipid=True)                      # False — no lipid at all
```

`contains` asks *is any of this here*. `is_composed_of` asks *is this all there is*.

### Taking part of it somewhere else

Both narrow a system down; they differ in what you get back.

```python
molsys = view.whole.convert(to_form="molsysmt.MolSys")           # a MolSysMT object
protein = view.extract(selection='molecule_type=="protein"')  # another view
```

`convert` hands the system to MolSysMT in one of its forms, for analysis that has nothing
to do with drawing. `extract` returns **a new `MolSysView`** holding just the selected part
— a second viewer, not a value. Reach for `convert` when you are leaving the viewer, and
for `extract` when you want to keep looking.

Both accept `selection` and `structure_indices`, so either can narrow in space and in time
at once.

## Where to read next

If you are new to these ideas, the best starting point is:

- {doc}`../molecular_system/molecular_system`
- {doc}`../molecular_system/get` — `view.whole.get` in depth
- {doc}`../tools/basic/extract` — `extract` as a scene operation
