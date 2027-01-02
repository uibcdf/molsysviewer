# Units and Quantities Policy

Authoritative policy for how MolSysViewer handles physical magnitudes (lengths,
positions, radii, thicknesses, …). Read this before adding or touching any public
method or argument digester that takes a physical magnitude.

Related: [digestion_and_dependencies.md](digestion_and_dependencies.md),
[guiding_principles.md](guiding_principles.md), and the root `PYUNITWIZARD_GUIDE.md`.

## Checking the unit provider

Use [PyUnitWizard 0.29.8 or later](https://git.uibcdf.org/MolI/MolSysSuite/issues/160)
for every backend. In a fresh kernel check `pyunitwizard.__version__`,
`pyunitwizard.__file__` and `importlib.metadata.version("pyunitwizard")`.
Repeat after loading the first structure. For an editable install
verify the underlying revision too. Stop on an unknown version, a
mismatch or an older import. The [installation note](../README.md#installation)
covers the scale error in older `quantities` inputs.

The Python manifest, Conda recipe and development, test, source-pair
and documentation environments require 0.29.8. The latest verified
build on the `uibcdf` channel on December 29, 2026 was 0.29.5.
For development use the [source installation instructions](https://git.uibcdf.org/MolI/pyunitwizard/src/branch/main/docs/content/about/installation.md)
with tag `0.29.8` at `45f60c0c8ff266c5e0a7ba22fdc10198f849275e`
until the channel provides a suitable build. Run the [client probe](../devtools/qualify_length_units.py)
in the actual environment.

### Historical source check on Ixtlilton

The December 29 receipt used PyUnitWizard 0.29.7. Use its original
checkout and inputs only to reproduce that observation. New runs use
the current minimum and record the module and distribution versions.

Use the [Studio receipt](development_data.md#december-29-studio-hierarchy)
after verifying its manifest and contents. Set `S` to the verified
directory and `W` to a new absolute scratch directory.
Start from `MolI_dev@3.14` with the MolSysViewer repository as the
working directory. The local development wheel was built with
`pip wheel --no-deps --no-build-isolation --no-index` from
[tag 0.29.7](https://github.com/uibcdf/pyunitwizard/tree/0.29.7),
commit `9438a918b25ea453e5ccfd63a9b161aa2bf9f1c7`.
All 99 files under `pyunitwizard/` matched the source and the generated
version stamp. This is a development input. Conda qualification remains open.

```bash
test ! -e "$W/provider"
python -B -m pip install --no-index --no-deps --no-compile --target "$W/provider" \
    "$S/pyunitwizard-0.29.7-py3-none-any.whl"
export W
python -B "$S/cohost.py.txt"
export PYTHONPATH="$W/provider:$W/frozen:$PWD"
```

Inspect `cohost.py.txt` first. It copies the installed `mmcif` module
to the same temporary directory and checks every file against the
original. This step is specific to this host. In the tested
`py-mmcif 1.1.1` installation the compiled reader was absent. During
the fallback to `IoAdapterPy`, `IoAdapterCore.py` inserted the parent
of `mmcif` at the front of `sys.path`. With only PyUnitWizard in the
temporary directory, opening 181L changed the selected metadata to
`0.29.5+5.g4b68ca4` while the loaded module still reported 0.29.7.
The first notebook failed its identity check. With the same 24 files
of `mmcif` beside the wheel installation, the real kernel passed the
[suite import check](https://git.uibcdf.org/MolI/MolSysSuite/src/commit/a3a377d70960380c162ca34c65409fb115dc992e/devguide/quantity_boundaries.md#check-a-client-environment)
before and after opening 181L. No shared prefix was edited.

Use the [Studio setup](performance/studio_181l_20261229.md#repeat-the-studio-observation)
for the frozen MolSysMT input under `$W/frozen`. Run the client checks
with the selected provider. The optional `quantities` control needs
that backend in the same process. The receipt used version 0.17.0 in
a separate temporary target. Leave it out of the Studio timings.

```bash
python -B -m pytest --receptor=llm devtools/qualify_length_units.py
```

The [client probe](../devtools/qualify_length_units.py) places real
dialanine section planes. For signed integers, unsigned integers
and floats, the strict comparison below 0.25 nm must include only
249 pm among 249, 250 and 251 pm. Apply the same rule at 0.5 nm
with 4, 5 and 6 Å. Verify 2 nm directly as 2 × 10⁻⁹ m in each backend
before converting the section point back to nm. Record any missing
optional case separately.

## The policy (non-negotiable)

**Physical magnitudes must be PyUnitWizard quantities. Bare numbers are
rejected.** There is **no** "interpret a naked number" policy — not "assume nm",
not "assume angstroms", not a configurable default. A magnitude without units is
an error, surfaced immediately with a teaching message.

Accepted at the public API for a length argument:

```python
view.shapes.add_sphere(center="[1, 2, 3] angstroms", radius="3.5 angstroms")
view.shapes.add_sphere(center=puw.quantity([1, 2, 3], "nm"), radius=puw.quantity(0.35, "nm"))
```

Rejected (raises `ArgumentError`):

```python
view.shapes.add_sphere(center=[1, 2, 3], radius=3.5)   # bare numbers → error
```

## Why (the friction we fixed)

The internal suite unit is **nm** (MolSysMT convention); Mol\* and the wire are
**angstroms**. The old boundary helper `to_wire_angstroms` silently multiplied
bare numbers by 10 ("assume nm"). A user thinking in angstroms who wrote
`radius=3.5` got a 35 Å sphere — a silent ×10 scale error that produced invisible
or giant objects and phantom bug reports. Rejecting bare numbers turns that
silent footgun into an immediate, self-explaining error.

This is **the suite convention**, not a MolSysViewer invention: `molsysmt`'s
`digest_distance`/`digest_coordinates` reject bare numbers the same way, and
`topomt` always feeds the viewer `puw.quantity(...)` and converts explicitly.
MolSysViewer was the outlier; it now conforms.

## How to write it (developer recipe)

### 1. Validate at the public surface with argdigest

A public method that owns a real named signature carries `@digest()`; every
physical-magnitude argument gets a **length digester** in
`molsysviewer/_private/argdigest/argument/<name>.py`:

```python
from .._quantity import digest_length_quantity

def digest_<name>(<name>, caller=None):
    if <name> is None:          # only if the argument is optional
        return None
    return digest_length_quantity(<name>, "<name>", caller=caller)
```

`digest_length_quantity` (in `_private/argdigest/_quantity.py`) delegates the
logic to `puw.ensure_quantity(value, dimensionality={'[L]': 1})` — parse strings,
accept any recognized quantity form, reject bare numbers, require `[L]`
dimensionality, standardize to nm — and re-raises MolSysViewer's own
`ArgumentError` (a `ValueError`) with the argument name and a teaching message.
The digester returns a **standardized nm quantity**.

`ensure_quantity()` already recognizes a quantity in the configured canonical
unit through PyUnitWizard's cheap metadata path. Do not add a `has_unit()` guard
around every use of this helper. An explicit canonical branch belongs only in a
measured hot path that also performs viewer-owned shape or dtype normalization.

Do **not** hand-roll `parse → is_quantity → check → standardize → raise` in each
digester; that is exactly what `puw.ensure_quantity` centralizes.

### 2. Convert to the wire unit explicitly, in the function body

After digestion the value is an nm quantity. Mol\* wants angstroms, so convert
**explicitly and locally** (the topomt pattern) where you build the payload:

```python
options["radius"] = puw.get_value(radius, to_unit="angstroms", value_type=float)
options["center"] = puw.get_value(center, to_unit="angstroms", value_type=list, dtype=float)
```

Use `value_type` / `dtype` (float, list, `np.ndarray`) so you never re-wrap with
`float(...)` or `np.asarray(...)` by hand. There is **no** shared
`to_wire_angstroms` helper any more — it was deleted; do not reintroduce a module
that "assumes nm".

### 3. Respect the `skip_digestion` contract

- Public / surface methods: `skip_digestion=False` (default) → they validate.
- Internal calls to a deeper helper pass `skip_digestion=True` — the arguments
  are already validated/standardized, so re-digesting is wasted work. This mirrors
  molsysmt (public functions default False; internal calls pass True explicitly).
- Full-signature public methods (e.g. `add_sphere`) carry `@digest()` and
  delegate inward with `skip_digestion=True`.
- Thin `*args/**kwargs` forwarders are **not** decorated; they delegate *without*
  forcing skip, so the deeper helper (which owns the real signature + `@digest()`)
  validates on the public path.

## Scalar colors and attribute ranges

`whole` and region scalar coloring accept either unit-free numeric arrays or
PyUnitWizard quantity arrays. Argument digestion and attribute extraction retain
physical units until normalization; do not strip a quantity into a bare list.

- An automatic range comes from the data itself, including physical attributes.
- An explicit range for physical data must carry compatible units: a two-value
  quantity, a quantity string such as `"[0,100] angstrom**2"`, or two compatible
  scalar quantities. Convert the bounds explicitly to the data's unit.
- Bare numeric data are unit-free. Numeric ranges are supported for them;
  physical ranges cannot assign units to bare data. Bare bounds cannot borrow
  units from physical data or from the application's active unit policy.
- Dimensionless quantities, including percentages, convert explicitly to
  dimensionless magnitudes. Numeric and dimensionless quantity ranges are
  compatible with these data.
- Ranges contain two finite, ordered bounds; incompatible dimensions, mixed
  physical/bare bounds and malformed values raise the viewer's `ArgumentError`
  before scene or history mutation.

The Whole and Regions canvas inputs preserve quantity strings for the Python
boundary and PyUnitWizard. Plain numeric pairs remain numeric. Invalid text must
reach validation instead of silently becoming an automatic range. Scene state
and history store the resolved RGB colors, which are unit-free.

With `set_color_by_property`, the owner also keeps the scientific series.
Use PyUnitWizard `QuantityRecord` to store the finite, unmasked magnitudes
and the two bounds in the same declared unit. Bind each record to the
property name and field. Verify both records before using their values.
This opt-in route requires a provider with the record codec. A missing
codec must raise explicitly. Ordinary RGB and attribute colours continue
to work independently.

Keep a boolean mask in row order. True, NaN and `None` mark missing
values. Exclude their placeholders from the stored vector and the scale.
Zero is a measurement. An entirely missing series requires an explicit
range. An automatic constant range selects the first palette colour.
Freeze the resolved palette and bounds through extraction and editing.
The [mapping rules](scene_contracts.md#b6-layer-lifecycle) apply equally
to dimensionless scores and provider quantities. Do not infer confidence
from an arbitrary B-factor field.

`tests/test_scalar_color_units.py` guards equivalent units, a non-default unit
policy, whole/region native attributes, canvas handlers and scene replay.
This contract closes `uibcdf/molsysviewer#98`; it does not introduce a region
scoring or scientific threshold API.

## Hard-won lessons

- **Turning on argdigest digests *all* arguments, not just the one you care
  about.** When you make a public method validate, non-length arguments also flow
  through their digesters. `color`, `alpha` and `tag` therefore had to become
  batch-aware (accept a single value **or** a per-object list). Budget for the
  whole argument set.
- **A strict digester and its body conversion are coupled.** Once a digester
  standardizes an argument to a quantity, any body code that consumed it as a raw
  number (`float(center[0])`, iterating for `.tolist()`) breaks — it must first
  `puw.get_value(..., to_unit="angstroms")`. Change both together.
- **Directions are not lengths.** Arguments like `normals`, unit `vectors`, and
  `*_scale` factors are dimensionless — do **not** give them `[L]` digesters. The
  reliable signal for "this is a length" is: it used to be converted to angstroms
  for the wire.
- **The suite standard is nm, the wire is angstroms — so round-trips lose
  float precision** (angstroms → nm on standardize → angstroms on the wire).
  Tests that assert exact coordinate values should use `pytest.approx`.
- **Error type matters.** `puw.ensure_quantity` raises pyunitwizard's
  `ArgumentError`, which is **not** a `ValueError`. MolSysViewer digesters must
  re-raise the viewer's own `ArgumentError` (a `ValueError`) so
  `pytest.raises(ValueError)` and the local error contract keep working — that
  translation is what `digest_length_quantity` does.

## Upstream helpers (pyunitwizard)

Three helpers were added to PyUnitWizard to support this policy and de-duplicate
the pattern across the whole suite:

- `puw.ensure_quantity(value, dimensionality=None, to_unit=None, standardized=True,
  parser=None, caller=None)` — parse/validate/standardize a quantity; reject bare.
- `puw.has_unit(value, unit)` — return `True`, `False`, or `None` for a cheap
  exact-unit query without extracting the magnitude. `False` does not prove
  dimensional compatibility; `False` and `None` return to general validation at
  an untrusted boundary.
- `puw.get_value(..., value_type=float|int)` — extract a Python scalar (with a
  clear error for non-scalar input), closing the `float(get_value(...))` idiom.

The classification and migration of older quantity digesters is tracked in
[`pending_proposals/consolidate_quantity_digesters_on_pyunitwizard_canonical_paths.md`](archive/consolidate_quantity_digesters_on_pyunitwizard_canonical_paths.md).
