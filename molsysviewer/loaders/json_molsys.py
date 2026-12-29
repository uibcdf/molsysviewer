"""Portable JSON payload serialization directly from a materialized MolSys."""

from __future__ import annotations

import sys
from copy import deepcopy
from typing import Any

import numpy as np

from .._pyunitwizard import puw
from .array_native_molsys import serialize_static_molsys_payload

# Bound the extra list storage held during a primary transfer. Scalar
# objects are immutable and shared. Larger inventories rebuild on demand.
_MAX_FALLBACK_LIST_BYTES = 64 * 1024 * 1024


def _fallback_inventory(metadata: dict[str, Any]) -> dict[str, Any] | None:
    def list_bytes(value):
        if isinstance(value, dict):
            return sum(list_bytes(column) for column in value.values())
        return sys.getsizeof(value) if isinstance(value, list) else 0

    if list_bytes(metadata["atoms"]) + list_bytes(metadata.get("bonds")) > _MAX_FALLBACK_LIST_BYTES:
        return None
    return _copy_inventory(metadata)


def _copy_inventory(payload: dict[str, Any]) -> dict[str, Any]:
    """Detach the flat scalar columns emitted by serialize_static_molsys_payload."""
    return {
        name: {
            key: column.copy() if type(column) is list else deepcopy(column) for key, column in payload[name].items()
        }
        for name in ("atoms", "bonds")
        if name in payload
    }


def _copy_json_molsys_message(message: dict[str, Any]) -> dict[str, Any]:
    """Copy this encoder's scalar columns and XYZ rows without visiting every number."""
    payload = message["payload"]
    memo = {id(payload[key]): value for key, value in _copy_inventory(payload).items()}
    for structure in payload["structures"]:
        rows = structure["coordinates"]
        memo[id(rows)] = list(map(list.copy, rows))
    # Keep the normal deep copy for boxes, labels and any other record fields.
    return deepcopy(message, memo)


def _finite_array(
    values: Any,
    *,
    unit: str,
    shape: tuple[int, ...],
    name: str,
) -> np.ndarray:
    array = np.asarray(puw.get_value(values, to_unit=unit), dtype=np.float64)
    if array.shape != shape:
        raise ValueError(f"{name} must have shape {shape}; received {array.shape}.")
    if not bool(np.isfinite(array).all()):
        raise ValueError(f"{name} must contain only finite values.")
    return array


def _structure_records(molsys: Any, n_atoms: int) -> list[dict[str, Any]]:
    structures = molsys.structures
    n_structures = int(structures.n_structures)
    if n_atoms <= 0:
        raise ValueError("JSON MolSys payload requires at least one atom.")
    if n_structures <= 0 or structures.coordinates is None:
        raise ValueError("JSON MolSys payload requires structural coordinates.")

    coordinates = _finite_array(
        structures.coordinates,
        unit="angstroms",
        shape=(n_structures, n_atoms, 3),
        name="coordinates",
    )
    box = None
    if structures.box is not None:
        box = _finite_array(
            structures.box,
            unit="angstroms",
            shape=(n_structures, 3, 3),
            name="box",
        )
    time = None
    if structures.time is not None:
        time = _finite_array(
            structures.time,
            unit="ps",
            shape=(n_structures,),
            name="time",
        )

    structure_records: list[dict[str, Any]] = []
    for index in range(n_structures):
        record: dict[str, Any] = {"coordinates": coordinates[index].tolist()}
        if box is not None:
            record["box"] = box[index].tolist()
        if time is not None:
            record["time"] = float(time[index])
        structure_records.append(record)

    return structure_records


def serialize_json_molsys(molsys: Any, *, chemical_state: int | None = None) -> dict[str, Any]:
    """Build the frontend's portable payload directly from a materialized MolSys."""
    n_atoms = int(molsys.get_n_atoms())
    structures = _structure_records(molsys, n_atoms)
    return {**serialize_static_molsys_payload(molsys, n_atoms, chemical_state=chemical_state), "structures": structures}


def build_json_molsys_message(
    molsys: Any,
    *,
    label: str | None,
    chemical_state: int | None = None,
    _inventory: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Build the complete existing `load_molsys_payload` wire message."""

    if _inventory is None:
        payload = serialize_json_molsys(molsys, chemical_state=chemical_state)
    else:
        payload = {**_inventory, "structures": _structure_records(molsys, int(molsys.get_n_atoms()))}
    return {
        "op": "load_molsys_payload",
        "payload": payload,
        "label": label,
        "multiple_structures": int(molsys.structures.n_structures) > 1,
    }
