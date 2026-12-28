"""One mapped scalar series per colour owner, with a frozen palette and scale."""

from copy import deepcopy
from math import isfinite, isnan
from numbers import Integral, Real
from uuid import uuid4

import molsysmt as msm
import numpy as np
from smonitor import signal

from ._private.argdigest import digest
from ._pyunitwizard import puw
from .colors import ContinuousPalette, _scalar_bounds, colors, normalize_color, scalar_to_color_list
from .scene_history import records_scene_history

_SCHEMA = "molsysviewer.scalar-color@1"


def _indices(indices):
    if not isinstance(indices, (list, tuple, np.ndarray, range)) or not len(indices):
        raise ValueError("Supply explicit loaded indices for every scalar row.")
    if any(isinstance(i, bool) or not isinstance(i, Integral) or i < 0 for i in indices):
        raise ValueError("Scalar indices must be nonnegative integers.")
    result = [int(i) for i in indices]
    if len(set(result)) != len(result):
        raise ValueError("Each scalar index must be unique.")
    return result


def _mask(mask, count):
    if (
        not isinstance(mask, (list, tuple, np.ndarray))
        or np.ndim(mask) != 1
        or len(mask) != count
        or any(not isinstance(value, (bool, np.bool_)) for value in mask)
    ):
        raise ValueError("Supply one boolean mask entry per scalar row. True means missing.")
    return [bool(value) for value in mask]


def _groups(molsys):
    return msm.get(molsys, element="atom", group_index=True, skip_digestion=True)


def _membership(molsys, region, element, indices):
    """Use numeric topology indices even when author chain IDs and residue IDs repeat."""
    if molsys is None:
        raise ValueError("Load a molecular system before mapping a property.")
    if region is not None and (region.mode != "static" or region.atom_indices is None):
        raise ValueError("Map a property to a static region with known atoms.")
    if element not in ("atom", "group"):
        raise ValueError("Map a property by atom, group or residue.")
    atoms = range(molsys.get_n_atoms()) if region is None else region.atom_indices
    if element == "atom":
        allowed = atoms if region is None else set(atoms)
        if any(index not in allowed for index in indices):
            raise ValueError("Every scalar index must have atoms in the chosen scope.")
        return [[i] for i in indices]
    groups = _groups(molsys)
    rows = {i: [] for i in indices}
    for atom in atoms:
        index = groups[atom]
        if index in rows:
            rows[index].append(int(atom))
    if not all(rows.values()):
        raise ValueError("Every scalar index must have atoms in the chosen scope.")
    return list(rows.values())


def _quantity_record():
    codec = getattr(puw, "QuantityRecord", None)
    if codec is None:
        raise RuntimeError("Mapped scalar colours require PyUnitWizard with QuantityRecord support.")
    return codec


def _seal(values, unit, field):
    return _quantity_record().from_quantity(puw.quantity(np.asarray(values, dtype=float), unit), field=field)


def _read(data, unit, field):
    codec = _quantity_record()
    from pyunitwizard.record import RecordError

    try:
        record = codec.from_dict(data)
        if record.unit != unit:
            raise ValueError("The scalar property and its scale must declare the same unit.")
        values = puw.get_value(record.to_quantity(field=field, unit=unit), to_unit=unit, value_type=np.ndarray)
    except RecordError as exc:
        raise ValueError("Cannot verify the scalar quantity record.") from exc
    if values.ndim != 1 or values.dtype.kind != "f" or not np.isfinite(values).all():
        raise ValueError("Expected a finite scalar vector.")
    return values.tolist()


def _measured(values, mask, count):
    quantity = puw.is_quantity(values)
    physical = quantity and not puw.check(values, dimensionality={})
    unit = puw.get_unit(values) if physical else "dimensionless"
    raw = puw.get_value(values, to_unit=unit) if quantity else values
    if not isinstance(raw, (list, tuple, np.ndarray, range)) or np.ndim(raw) != 1 or len(raw) != count:
        raise ValueError("Supply one scalar per index.")
    missing = [False] * count if mask is None else _mask(mask, count)
    measured = []
    for i, value in enumerate(raw):
        if value is None or np.ma.is_masked(value):
            missing[i] = True
            continue
        if isinstance(value, bool) or not isinstance(value, Real):
            raise ValueError("Property values must be real numbers or missing.")
        if isnan(value):
            missing[i] = True
        elif not isfinite(value):
            raise ValueError("Infinite property values are invalid.")
        elif not missing[i]:
            measured.append(float(value))
    return measured, missing, unit, physical


def _paint(data, measured, bounds):
    """The ordinary scalar mapper owns clipping, quantization and constant scales."""
    palette = ContinuousPalette(data["palette_name"], data["palette"])
    rgb = scalar_to_color_list(measured, palette=palette, value_range=bounds, skip_digestion=True) if measured else []
    valid = iter(rgb)
    layer = {}
    for row, missing in zip(data["atom_indices"], data["mask"], strict=True):
        color = data["missing_color"] if missing else next(valid)
        layer.update(dict.fromkeys(row, color))
    return layer


def _validate_metadata(data):
    if any(not isinstance(data[key], str) or not data[key].strip() for key in ("name", "source", "unit")):
        raise ValueError("A scalar property needs a name, source and unit.")
    if data["palette_name"] is not None and not isinstance(data["palette_name"], str):
        raise ValueError("Invalid scalar palette name.")
    if (
        not isinstance(data["palette"], list)
        or not data["palette"]
        or any(
            type(color) is not int or not 0 <= color <= 0xFFFFFF for color in [data["missing_color"], *data["palette"]]
        )
    ):
        raise ValueError("Expected a nonempty RGB palette and a missing-data colour.")


def _check_bounds(bounds):
    if len(bounds) != 2 or bounds[0] > bounds[1] or not isfinite(bounds[1] - bounds[0]):
        raise ValueError("Invalid scalar range.")


def describe(data):
    """Return detached magnitudes and masks in the recorded unit."""
    if data is None:
        return None
    result = deepcopy(data)
    unit, name = data["unit"], data["name"]
    measured = _read(data["values"], unit, name + ".values")
    bounds = _read(data["value_range"], unit, name + ".range")
    _check_bounds(bounds)
    missing = _mask(data["mask"], len(data["indices"]))
    if len(measured) != missing.count(False):
        raise ValueError("The mask and stored scalar count disagree.")
    valid = iter(measured)
    result["values"] = [None if absent else next(valid) for absent in missing]
    result["value_range"] = bounds
    return result


def _targets(molsys, element, rows):
    """Follow retained atoms. Never expand to new atoms or merge distinct source rows."""
    if element == "atom":
        if any(len(row) != 1 for row in rows):
            raise ValueError("An atom property must map one atom per row.")
        return _indices([row[0] for row in rows])
    if element != "group":
        raise ValueError("Unknown scalar element.")
    groups = _groups(molsys)
    targets = []
    for row in rows:
        indices = {groups[atom] for atom in row}
        if len(indices) != 1:
            raise ValueError("The mapped atoms no longer belong to one group.")
        targets.append(indices.pop())
    return _indices(targets)


def remap(data, atom_map, molsys):
    """Carry only surviving rows, retaining their original indices and normalization."""
    if atom_map is None:
        return {**data, "indices": _targets(molsys, data["element"], data["atom_indices"])}
    kept, rows = [], []
    for i, atoms in enumerate(data["atom_indices"]):
        retained = [int(atom_map[atom]) for atom in atoms if atom in atom_map]
        if retained:
            kept.append(i)
            rows.append(retained)
    if not rows:
        return None
    mapped = {**data, "indices": _targets(molsys, data["element"], rows), "atom_indices": rows}
    if len(kept) != len(data["indices"]):
        values = describe(data)["values"]
        for key in ("source_indices", "mask"):
            mapped[key] = [data[key][i] for i in kept]
        measured = [values[i] for i in kept if values[i] is not None]
        mapped["values"] = _seal(measured, data["unit"], data["name"] + ".values").to_dict()
    return mapped


def prepare_edit(view, molsys, atom_map, *, append):
    """Detect split and merged groups before committing an edit to the live system."""
    previous = sum(record["n_atoms"] for record in view.load_blocks)
    if atom_map is None and not append and previous != molsys.get_n_atoms():
        # There is no declared correspondence even for the common prefix.
        return {}
    result = {}
    for key, data in view._color_properties.items():
        mapped = remap(data, atom_map, molsys)
        if mapped is not None:
            result[key] = mapped
    return result


def restrict_regions(view, layers):
    """A query re-evaluated after an edit can exclude some retained atoms."""
    owners = {region._color_owner: region for region in view._regions.values()}
    for key, data in list(view._color_properties.items()):
        if key == "whole":
            continue
        region = owners.get(key)
        allowed = set(region.atom_indices) if region is not None else set()
        if allowed.issuperset(layers[key]):
            continue
        layers[key] = {i: rgb for i, rgb in layers[key].items() if i in allowed}
        if layers[key]:
            view._color_properties[key] = remap(data, {i: i for i in layers[key]}, view.molsys)
        else:
            del view._color_properties[key]


def restore(data, layer, molsys, region, atom_map):
    """Verify the scalar record against the stored RGBs before installing either."""
    if not isinstance(data, dict) or data.get("schema") != _SCHEMA:
        raise ValueError("Unsupported scalar colour specification.")
    try:
        if data.keys() != {
            "schema",
            "name",
            "source",
            "element",
            "unit",
            "values",
            "value_range",
            "indices",
            "source_indices",
            "atom_indices",
            "mask",
            "missing_color",
            "palette",
            "palette_name",
        }:
            raise ValueError("Unexpected fields in the scalar colour specification.")
        _validate_metadata(data)
        indices = _indices(data["indices"])
        rows = [_indices(row) for row in data["atom_indices"]]
        if len(rows) != len(indices) or len(_indices(data["source_indices"])) != len(indices):
            raise ValueError("The scalar mapping and its source have different lengths.")
        atoms = _indices([atom for row in rows for atom in row])
        if data["element"] == "atom" and rows != [[i] for i in indices]:
            raise ValueError("Scalar atom indices do not match the row membership.")
        decoded = describe(data)
        values = [value for value in decoded["values"] if value is not None]
        if _paint(data, values, decoded["value_range"]) != layer:
            raise ValueError("Stored scalar values disagree with their colour layer.")
        if atom_map is not None:
            data = remap(data, atom_map, molsys)
            atoms = [atom_map[atom] for atom in atoms]
        if max(atoms) >= molsys.get_n_atoms() or (
            region is not None and (region.mode != "static" or not set(atoms).issubset(region.atom_indices))
        ):
            raise ValueError("Scalar colour outside its owner.")
        if _targets(molsys, data["element"], data["atom_indices"]) != data["indices"]:
            raise ValueError("The loaded group indices differ from the saved property.")
        return data
    except (KeyError, IndexError, TypeError, ValueError, AttributeError, OverflowError) as exc:
        raise ValueError(f"Invalid scalar colour specification. {exc}") from exc


class ScalarColorOwner:
    """The property belongs to the same owner as the per-atom RGB layer."""

    _scale_cache = None

    def _scalar_summary(self):
        """Send Studio the legend, never the observations or their atom mapping."""
        data = self._view._color_properties.get(self._color_owner)
        if data is None:
            self._scale_cache = None
            return {}
        # Installation, recovery and rescaling each install a new sealed pair.
        # Remapping can reuse that pair across a change of molecular revision.
        # Retain only the two bounds and the small legend, never the full series.
        pair = data["value_range"]
        stamp = (self._color_owner, self._view._molecular_projection_revision, data["values"]["digest"])
        cached = self._scale_cache
        if cached is None or cached[0] is not pair or cached[1] != stamp:
            palette = data["palette"]
            preview = (
                palette if len(palette) <= 256 else [palette[round(i * (len(palette) - 1) / 255)] for i in range(256)]
            )
            legend = {
                **{k: data[k] for k in ("name", "source", "unit", "element", "palette_name", "missing_color")},
                "scale_id": uuid4().hex,
                "value_range": _read(pair, data["unit"], data["name"] + ".range"),
                "palette": list(preview),
                "palette_size": len(palette),
                "total": len(data["mask"]),
                "missing": data["mask"].count(True),
            }
            self._scale_cache = pair, stamp, legend
        return {"scalar_scale": deepcopy(self._scale_cache[2])}

    @records_scene_history
    def _rescale_property(self, scale_id, bounds):
        """Change only the scale, in the displayed unit and at the existing layer priority."""
        from ._private.argdigest.argument.value_range import digest_value_range

        current = self._scalar_summary().get("scalar_scale")
        if current is None or current["scale_id"] != scale_id:
            raise ValueError("The scalar scale has changed. Reopen its controls.")
        if not isinstance(bounds, list) or any(type(v) not in (float, int) for v in bounds):
            raise ValueError("Expected two numeric bounds in the displayed unit.")
        bounds = digest_value_range(bounds)
        _check_bounds(bounds)
        view = self._view
        data = view._color_properties[self._color_owner]
        unit, name = data["unit"], data["name"]
        measured = _read(data["values"], unit, name + ".values")
        updated = {**data, "value_range": _seal(bounds, unit, name + ".range").to_dict()}
        view._set_atom_color_layer(self._color_owner, _paint(updated, measured, bounds), scalar=updated)

    @property
    def color_property(self):
        """Return the active scalar colour specification with detached values, or None."""
        if self is not self._view.whole:
            self._assert_current()
        return describe(self._view._color_properties.get(self._color_owner))

    @records_scene_history
    @signal(tags=["color", "property"])
    @digest()
    def set_color_by_property(
        self,
        values,
        *,
        name,
        source,
        element,
        indices,
        mask=None,
        palette="viridis",
        value_range=None,
        missing_color="#bdbdbd",
        skip_digestion=False,
    ):
        """Colour explicitly indexed atoms or groups with an imported scalar property.

        The source label identifies the supplied data. Use loaded atom or group
        indices, including for residues. True in mask, None and NaN mean missing.
        Unlisted elements receive no colour from this layer. Physical values
        need compatible units on any explicit range. This replaces the owner's
        previous colour layer and retains the scale for inspection and recovery.
        """
        view = self._view
        region = None if self is view.whole else self
        indices = _indices(indices)
        members = _membership(view.molsys, region, element, indices)
        measured, missing, unit, physical = _measured(values, mask, len(indices))
        if value_range is None:
            if not measured:
                raise ValueError("Supply an explicit range for an entirely missing property.")
            bounds = min(measured), max(measured)
        else:
            bounds = _scalar_bounds(value_range, unit, physical)
        _check_bounds(bounds)
        resolved = colors.resolve_palette(palette, samples=256, skip_digestion=True)
        data = {
            "schema": _SCHEMA,
            "name": name,
            "source": source,
            "element": element,
            "indices": indices,
            "source_indices": list(indices),
            "atom_indices": members,
            "mask": missing,
            "unit": str(unit),
            "palette": list(resolved.colors),
            "palette_name": resolved.name,
            "missing_color": normalize_color(missing_color, skip_digestion=True),
        }
        _validate_metadata(data)
        series = _seal(measured, unit, name + ".values")
        data["unit"] = series.unit
        data["values"] = series.to_dict()
        data["value_range"] = _seal(bounds, unit, name + ".range").to_dict()
        layer = _paint(data, measured, bounds)
        view._set_atom_color_layer(self._color_owner, layer, bump=region, scalar=data)
