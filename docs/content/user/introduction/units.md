# Units

:::{warning}
Use **PyUnitWizard 0.29.7 or later**. Earlier versions could interpret
2 nm as 2 m when given separate values and units with the optional
`quantities` backend. If you used that combination, check each saved
value against its original input in the same unit. Recompute affected
results from those inputs. Upgrading cannot correct saved values.
:::

Many MolSysViewer arguments accept values with units (for example, camera durations or distances).

MolSysViewer is part of the MolSysSuite ecosystem. In MolSysSuite, physical quantities are handled by
PyUnitWizard: a library that lets you pass quantities in many different “forms” (strings, Pint,
OpenMM units, Astropy units, Unyt, …) and converts them behind the scenes to the units and types
MolSysViewer expects.

If you want the full picture of what is supported (all input forms and parsing rules), see the
[PyUnitWizard documentation](https://www.uibcdf.org/pyunitwizard).

## What you can pass

In MolSysViewer, whenever an argument “has units”, you can usually pass:

- A string with a value and a unit, for example `"250 ms"`, `"4 angstroms"`, `"1.2 nm"`.
- A Pint quantity (if you use Pint directly).
- An `openmm.unit` quantity (if you use OpenMM).
- An Astropy quantity/unit (if you use Astropy).
- A Unyt quantity/unit (if you use Unyt).

If the dimensionality is compatible, MolSysViewer will accept it. If it is not compatible (for example, trying to pass
seconds where a distance is expected), you will get a clear error.

## What you get back

When no unit policy is active, MolSysViewer sets these defaults.

- Returned quantities default to the **Pint** form (Pint `Quantity`).
- Standard units are:
  - `nm`, `ps`, `K`, `mole`, `dalton`, `e`,
  - `kJ/mol`, `kJ/(mol*nm)`, `kJ/(mol*nm**2)`, `radians`.

This does not restrict what you can pass as input: you can still provide values in any compatible units.
Standardization only defines what MolSysViewer uses internally and what it returns by default.

**Public output follows these standard units.** The values shown in the Studio panels (distances,
shape radii, clipping-plane points, …) and returned by the public geometry getters are standardized to
the configured length unit — nanometers with the factory configuration. Change the standard unit (see
below) and the public output follows it; nothing is hardcoded to ångströms.

## Customizing the default output quantities

MolSysViewer exposes a few configuration helpers so you can decide what you want to get back by default.
These settings affect how PyUnitWizard standardizes and formats quantities.

See `molsysviewer.config`:

```python
import molsysviewer as msv

msv.config.set_default_quantities_form("pint")
msv.config.set_default_quantities_parser("pint")
msv.config.set_default_standard_units(
    ["nm", "ps", "K", "mole", "amu", "e", "kJ/mol", "kJ/(mol*nm)", "kJ/(mol*nm**2)", "radians"]
)
```

```{note}
MolSysViewer and MolSysMT share the active PyUnitWizard configuration in a Python process.
Set the units once at the start of a notebook. Creating another view preserves that choice.
```

This is also covered in the configuration section of the User Guide.

## A practical example

Some viewer methods accept unit-aware arguments. For example, `view.zoom(...)` uses:

- `duration` (a time, internally converted to milliseconds),
- `extra_radius` and `min_radius` (distances, internally converted to Å).

You can call it like this:

```python
view = msv.demo["181L"]
view.zoom(
    selection="group_name == 'BNZ'",
    duration="0.2 s",
    extra_radius="5 angstroms",
    min_radius="1 nm",
)
```

The units are not decoration: a bare number is refused, for durations as for distances.
`duration=2` does not say whether it means two seconds or two milliseconds, and guessing
is the silent scale error this policy exists to prevent. Where a number alone is
unambiguous the argument's own name says so — `duration_ms=250` is accepted, because
`_ms` is part of the contract.
