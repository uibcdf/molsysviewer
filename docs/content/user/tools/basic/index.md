# Basic tools

`molsysviewer.tools.basic` contains broadly useful composition helpers.

This module is limited to pure composition/subsetting helpers that return a new
`View` without mutating the input viewer.

Use `molsysmt.*(view, ...)` for molecular-system reads. Compute molecular
edits with MolSysMT and load the resulting system with `view.load(molsys,
mode="replace")`. Advanced callers can reconcile edits with
`view.apply_system_edit(...)` and explicit index maps. MolSysMT is the native
backend. The optional MolSysMT tools add-on exposes additional workflows in Studio.
See {doc}`../../introduction/molsysmt`.

```{toctree}
:maxdepth: 1

extract.md
copy.md
concatenate_structures.md
merge.md
```
