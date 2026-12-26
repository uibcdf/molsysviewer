# Demo systems

MolSysViewer uses the local example systems supplied by MolSysMT.
Each access through `molsysviewer.demo` returns a fresh `View`
already loaded with the system.

```python
import molsysviewer as msv

view = msv.demo["dialanine"]
view.show()
```

The same systems are also accessible as raw file paths via `molsysviewer.systems`
when you need to load them yourself:

```python
path = msv.systems.dialanine.path
view = msv.new_view(path)
```

```{toctree}
:hidden:
:maxdepth: 2

catalog
```
