"""Array-native serialization for materialized MolSys structural data.

This module deliberately stops before transport. It prepares a small
JSON-compatible metadata payload plus contiguous numeric arrays that an
AnyWidget adapter can send as binary buffers.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import molsysmt as msm
import numpy as np

from .._pyunitwizard import puw
from ._chemical_state import require_projection_state
from ._static_topology import _atom_attribute, _state_bonds
from ._typed_topology import UnsupportedTopology, encode_topology, project_topology

ARRAY_NATIVE_PROTOCOL_VERSION = 1


@dataclass(frozen=True)
class ArrayNativeMolSysPayload:
    """Static metadata and ordered binary arrays for one complete MolSys."""

    metadata: dict[str, Any]
    arrays: tuple[np.ndarray, ...]
    # Begin-packet buffers stay separate from structure-major chunks.
    topology_buffers: tuple[memoryview, ...] = ()

    @property
    def buffers(self) -> tuple[memoryview, ...]:
        return tuple(memoryview(array).cast("B") for array in self.arrays)


def _column(
    values: Any,
    n_atoms: int,
    *,
    default: Any,
    cast: type,
) -> list[Any]:
    if values is None:
        if not callable(default):
            return [default] * n_atoms
        return [default(index) for index in range(n_atoms)]
    # Most native getters already supplied the final Python scalars. Keep
    # the connector's list independent. A bool or NumPy scalar still needs
    # conversion, even if it compares equal to the corresponding integer.
    if cast in (int, str):
        if type(values) is np.ndarray and values.dtype == object and values.shape == (n_atoms,):
            # Object arrays preserve the exact scalar types, including missing
            # entries. tolist already detaches the column from the provider.
            if all(type(value) is cast for value in values):
                return values.tolist()
        elif type(values) is list and len(values) == n_atoms:
            if all(type(value) is cast for value in values):
                return values.copy()
            # Atom and group identifiers commonly arrive as decimal strings.
            # Keep int's parsing rules and fall through for per-row defaults.
            if cast is int and all(type(value) is str for value in values):
                try:
                    return list(map(int, values))
                except ValueError:
                    pass
    array = np.asarray(values, dtype=object)
    if array.ndim != 1 or array.shape[0] != n_atoms:
        return [default(index) if callable(default) else default for index in range(n_atoms)]

    output: list[Any] = []
    for index, value in enumerate(array):
        try:
            if value is None:
                raise ValueError
            converted = cast(value)
            if isinstance(converted, float) and not np.isfinite(converted):
                raise ValueError
            output.append(converted)
        except (TypeError, ValueError, OverflowError):
            output.append(default(index) if callable(default) else default)
    return output


def serialize_static_molsys_payload(molsys: Any, n_atoms: int, *, chemical_state: int | None = None) -> dict[str, Any]:
    """Return stable inventory and one state's chemistry for both encoders.

    Stored edges come from ChemicalStates, independently of Topology. Missing
    chemistry or a collection without states contributes no explicit edges;
    this does not assert complete connectivity. An ambiguous reference raises
    instead of selecting a state or inferring chemistry from coordinates.
    """
    require_projection_state(molsys, chemical_state)
    group_indices = _atom_attribute(molsys, "group_index")
    chain_indices = _atom_attribute(molsys, "chain_index")

    def unassigned_atoms(values):
        if values is None:
            return "all"
        array = np.asarray(values, dtype=object).reshape(-1)
        if len(array) != n_atoms:
            return "all"
        missing = [index for index, value in enumerate(array) if value is None]
        return "all" if len(missing) == n_atoms else missing

    atoms = {
        "atom_id": _column(_atom_attribute(molsys, "atom_id"), n_atoms, default=lambda i: i + 1, cast=int),
        "atom_name": _column(_atom_attribute(molsys, "atom_name"), n_atoms, default=None, cast=str),
        "residue_id": _column(_atom_attribute(molsys, "group_id"), n_atoms, default=1, cast=int),
        "residue_name": _column(_atom_attribute(molsys, "group_name"), n_atoms, default="RES", cast=str),
        "chain_id": _column(_atom_attribute(molsys, "chain_id"), n_atoms, default="A", cast=str),
        # `chain_id` and `group_id` are *author* labels, and a bioassembly reuses them:
        # 2BUK's 60 copies all call their chains A-E, so 300 chains arrive under 5 distinct
        # values and 20 700 residues under 345. Mol* groups by the value, so the copies
        # collapsed into one chain's worth of hierarchy and only one could be drawn as
        # cartoon -- while the waters, which are per-atom points needing no hierarchy, all
        # appeared (uibcdf/molsysviewer#64).
        #
        # These two indices are the internal identity mmCIF keeps separate from the author
        # label for exactly this reason. They feed `label_asym_id` and `label_seq_id`; the
        # labels above still feed `auth_*`, which is what a user sees and selects by.
        "chain_index": _column(chain_indices, n_atoms, default=0, cast=int),
        "residue_index": _column(group_indices, n_atoms, default=0, cast=int),
        # Rendering defaults do not declare native molecular membership.
        # Empty lists mean complete membership; "all" avoids an atom-sized
        # list when an entire level is absent. Partial lists remain sparse.
        "unassigned_scope_atoms": {
            "group": unassigned_atoms(group_indices),
            "chain": unassigned_atoms(chain_indices),
        },
        # An entity can span chains. Its display ID and the row Mol* assigns
        # to that ID are independent of the MolSysMT entity index.
        "entity_index": _column(_atom_attribute(molsys, "entity_index"), n_atoms, default=None, cast=int),
        "entity_id": _column(_atom_attribute(molsys, "entity_id"), n_atoms, default="1", cast=str),
        "element_symbol": _column(_atom_attribute(molsys, "atom_type"), n_atoms, default=None, cast=str),
        "formal_charge": _column(
            _atom_attribute(molsys, "formal_charge", chemical_state=chemical_state), n_atoms, default=0, cast=int
        ),
        "molecule_id": _column(_atom_attribute(molsys, "molecule_index"), n_atoms, default=0, cast=int),
        "molecule_name": _column(_atom_attribute(molsys, "molecule_name"), n_atoms, default="Molecule", cast=str),
        "component_id": _column(
            _atom_attribute(molsys, "component_index", chemical_state=chemical_state), n_atoms, default=0, cast=int
        ),
        "component_name": _column(
            _atom_attribute(molsys, "component_name", chemical_state=chemical_state),
            n_atoms,
            default="Component",
            cast=str,
        ),
        "group_type": _column(_atom_attribute(molsys, "group_type"), n_atoms, default="", cast=str),
    }
    # Mol* otherwise infers entity type from the first residue, which can
    # be a terminal cap. Keep the native table in entity-index order, once
    # per topology. Neither author labels nor molecule names are unique.
    if "terminal capping" in atoms["group_type"]:
        types = msm.get(molsys, element="entity", entity_type=True, skip_digestion=True)
        if types is not None:
            atoms["entity_types"] = [value if isinstance(value, str) else None for value in types]

    bonds_frame = _state_bonds(molsys, chemical_state)
    if bonds_frame is None or len(bonds_frame) == 0:
        return {"atoms": atoms}

    bonds: dict[str, Any] = {
        "indexA": np.asarray(bonds_frame["atom1_index"], dtype=np.int64).tolist(),
        "indexB": np.asarray(bonds_frame["atom2_index"], dtype=np.int64).tolist(),
    }
    if "bond_order" in bonds_frame:
        bonds["order"] = _column(
            bonds_frame["bond_order"],
            len(bonds_frame),
            default=1,
            cast=int,
        )
    if "bond_type" in bonds_frame:
        bonds["type"] = _column(
            bonds_frame["bond_type"],
            len(bonds_frame),
            default="",
            cast=str,
        )
    return {"atoms": atoms, "bonds": bonds}


def _wire_array(values: Any, *, dtype: str, shape: tuple[int, ...], name: str) -> np.ndarray:
    array = np.ascontiguousarray(values, dtype=np.dtype(dtype))
    if array.shape != shape:
        raise ValueError(f"{name} must have shape {shape}; received {array.shape}.")
    if not bool(np.isfinite(array).all()):
        raise ValueError(f"{name} must contain only finite values.")
    return array


def _descriptor(
    array: np.ndarray,
    *,
    kind: str,
    units: str,
    buffer_index: int,
    layout: str = "structure-major-c",
) -> dict[str, Any]:
    return {
        "kind": kind,
        "dtype": "float32" if array.dtype == np.dtype("<f4") else "float64",
        "shape": list(array.shape),
        "layout": layout,
        "units": units,
        "endianness": "little",
        "buffer_index": buffer_index,
        "byte_length": array.nbytes,
    }


def serialize_array_native_molsys(
    molsys: Any, *, chemical_state: int | None = None, topology_buffer_limit: int | None = None, _reuse=None
) -> ArrayNativeMolSysPayload:
    """Prepare a complete materialized MolSys without structural nested lists."""

    n_atoms = int(molsys.get_n_atoms())
    structures = molsys.structures
    n_structures = int(structures.n_structures)
    if n_atoms <= 0:
        raise ValueError("Array-native MolSys payload requires at least one atom.")
    if n_structures <= 0 or structures.coordinates is None:
        raise ValueError("Array-native MolSys payload requires structural coordinates.")

    # Planar per structure: all x, then all y, then all z. Mol* wants separate
    # x/y/z axis arrays, so this layout lets the frontend take zero-copy
    # subarray views instead of de-interleaving every frame in a scalar JS loop.
    # The transpose happens once here, vectorized, instead of atoms*structures*3
    # scalar assignments in the browser.
    coordinates = _wire_array(
        np.asarray(puw.get_value(structures.coordinates, to_unit="angstroms")).transpose(0, 2, 1),
        dtype="<f4",
        shape=(n_structures, 3, n_atoms),
        name="coordinates",
    )
    arrays: list[np.ndarray] = [coordinates]
    descriptors = [
        _descriptor(
            coordinates,
            kind="coordinates",
            units="angstrom",
            buffer_index=0,
            layout="structure-planar-c",
        )
    ]

    if structures.box is not None:
        box = _wire_array(
            puw.get_value(structures.box, to_unit="angstroms"),
            dtype="<f4",
            shape=(n_structures, 3, 3),
            name="box",
        )
        descriptors.append(_descriptor(box, kind="box", units="angstrom", buffer_index=len(arrays)))
        arrays.append(box)

    if structures.time is not None:
        time = _wire_array(
            puw.get_value(structures.time, to_unit="ps"),
            dtype="<f8",
            shape=(n_structures,),
            name="time",
        )
        descriptors.append(_descriptor(time, kind="time", units="ps", buffer_index=len(arrays)))
        arrays.append(time)

    reused = _reuse.lookup() if _reuse is not None else None
    if reused is not None:
        require_projection_state(molsys, chemical_state)
        static, topology_buffers = reused
    else:
        topology_buffers = ()
        static = None
        if topology_buffer_limit is not None:
            require_projection_state(molsys, chemical_state)
            try:
                rows, columns = project_topology(molsys, chemical_state)
                topology, topology_buffers = encode_topology(rows, columns, topology_buffer_limit)
                static = {"topology": topology}
            except UnsupportedTopology:
                # Fall back before sending any buffers, retaining typed structures.
                pass
        if static is None:
            static = serialize_static_molsys_payload(molsys, n_atoms, chemical_state=chemical_state)
        if _reuse is not None:
            _reuse.store(static, topology_buffers)
    metadata = {
        "protocol_version": ARRAY_NATIVE_PROTOCOL_VERSION,
        "n_atoms": n_atoms,
        "n_structures": n_structures,
        **static,
        "structural_arrays": descriptors,
    }
    return ArrayNativeMolSysPayload(metadata=metadata, arrays=tuple(arrays), topology_buffers=topology_buffers)
