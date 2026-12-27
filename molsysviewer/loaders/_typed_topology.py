"""Experimental topology v2 for the begin packet of an array-native stream.

This is a display projection. Row positions are stable MolSys indices. A
chain can split a group, and a molecule can own atoms without groups, so
neither relation can be reconstructed from residue or author labels.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import molsysmt as msm
import numpy as np

from ._static_topology import _atom_attribute, _state_bonds

TOPOLOGY_VERSION = 2


class UnsupportedTopology(ValueError):
    """The bounded v2 representation cannot express this input. Use v1."""


@dataclass
class _Writer:
    limit: int
    buffers: list[memoryview] = field(default_factory=list)

    def add(self, values) -> int:
        data = memoryview(values).cast("B")
        if data.nbytes > self.limit:
            raise UnsupportedTopology("Topology column exceeds the negotiated buffer limit.")
        self.buffers.append(data)
        return len(self.buffers) - 1

    def column(self, values, count, *, strings=False, bound=None):
        """Keep null distinct from zero, a blank label and an omitted field."""
        if values is None:
            return None
        if len(values) != count:
            raise UnsupportedTopology("Topology column does not cover its row domain.")
        if not count:
            return None
        # Codes are assigned in first occurrence order. No sorting of rows.
        descriptor = {}
        if strings:
            codes = {}
            encoded = np.empty(count, dtype=np.int64)
            for i, value in enumerate(values):
                encoded[i] = -1 if value is None else codes.setdefault(str(value), len(codes))
            if not codes:
                return None
            words = [key.encode("utf-8") for key in codes]
            offsets = np.cumsum([0, *map(len, words)], dtype=np.uint64)
            if offsets[-1] > np.iinfo(np.uint32).max:
                raise UnsupportedTopology("Topology dictionary is too large.")
            descriptor["dictionary"] = {"offsets": self.add(offsets.astype("<u4")), "utf8": self.add(b"".join(words))}
            valid = encoded >= 0
        else:
            # Work in signed wide integers before choosing a lossless wire
            # width. IDs outside the supported range stay on the v1 path.
            try:
                encoded = np.asarray(np.asarray(values, dtype=object), dtype=np.int64)
                valid = None
            except (TypeError, ValueError, OverflowError):
                encoded = np.zeros(count, dtype=np.int64)
                valid = np.ones(count, dtype=bool)
                for i, value in enumerate(values):
                    try:
                        number = int(value)
                    except (TypeError, ValueError, OverflowError):
                        valid[i] = False
                    else:
                        if not -(2**31) <= number < 2**32:
                            raise UnsupportedTopology("Topology integer exceeds 32 bits.")
                        encoded[i] = number
            if encoded.ndim != 1:
                raise UnsupportedTopology("Expected a flat topology column.")

        if valid is not None and not valid.all():
            if not valid.any():
                return None
            descriptor["validity"] = self.add(np.packbits(valid, bitorder="little"))
            encoded[~valid] = 0
        low, high = int(encoded.min()), int(encoded.max())
        if bound is not None and (low < 0 or high >= bound):
            raise UnsupportedTopology("Topology index outside its parent domain.")
        if low < -(2**31) or high >= (2**31 if low < 0 else 2**32):
            raise UnsupportedTopology("Topology integer exceeds 32 bits.")
        dtype = "<i4" if low < 0 else "u1" if high <= 255 else "<u2" if high <= 65535 else "<u4"
        return {**descriptor, "dtype": np.dtype(dtype).name, "values": self.add(encoded.astype(dtype))}


def project_topology(molsys, chemical_state):
    """Read topology at its native domains before encoding any columns."""
    topology = molsys.topology
    if topology is None:
        raise UnsupportedTopology("Missing topology inventory.")

    # MolSysMT's parent lookups map table keys. A permuted or non-unique
    # index cannot safely be replaced by positional addressing.
    for frame in (topology.groups, topology.chains, topology.molecules, topology.entities):
        if not np.array_equal(frame.index, np.arange(len(frame))):
            raise UnsupportedTopology("Non-positional topology table.")

    def column(frame, name):
        return frame[name].to_numpy(dtype=object, na_value=None)

    def chemistry(name):
        return _atom_attribute(molsys, name, chemical_state=chemical_state)

    has_state = molsys.chemical_states is not None and molsys.chemical_states.n_chemical_states > 0
    component_names = None
    if has_state:
        selector = {} if chemical_state is None else {"chemical_state": chemical_state}
        component_names = msm.get(molsys, element="component", component_name=True, skip_digestion=True, **selector)
    bonds = _state_bonds(molsys, chemical_state)
    rows = {
        "atom": len(topology.atoms),
        "group": len(topology.groups),
        "chain": len(topology.chains),
        "molecule": len(topology.molecules),
        "entity": len(topology.entities),
        "component": 0 if component_names is None else len(component_names),
        "bond": 0 if bonds is None else len(bonds),
    }
    # (row domain, values, dictionary encoded, optional parent domain)
    columns = {
        "atom_id": ("atom", _atom_attribute(molsys, "atom_id"), False, None),
        "atom_name": ("atom", _atom_attribute(molsys, "atom_name"), True, None),
        "element_symbol": ("atom", _atom_attribute(molsys, "atom_type"), True, None),
        "formal_charge": ("atom", chemistry("formal_charge"), False, None),
        "residue_index": ("atom", column(topology.atoms, "group_index"), False, "group"),
        "chain_index": ("atom", column(topology.atoms, "chain_index"), False, "chain"),
        "molecule_id": ("atom", _atom_attribute(molsys, "molecule_index"), False, "molecule"),
        "component_id": ("atom", chemistry("component_index"), False, "component"),
        "residue_id": ("group", column(topology.groups, "group_id"), False, None),
        "residue_name": ("group", column(topology.groups, "group_name"), True, None),
        "group_type": ("group", column(topology.groups, "group_type"), True, None),
        "chain_id": ("chain", column(topology.chains, "chain_id"), True, None),
        "molecule_name": ("molecule", column(topology.molecules, "molecule_name"), True, None),
        "entity_index": ("molecule", column(topology.molecules, "entity_index"), False, "entity"),
        "entity_id": ("entity", column(topology.entities, "entity_id"), True, None),
        "component_name": ("component", component_names, True, None),
    }
    if "terminal capping" in columns["group_type"][1]:
        types = msm.get(molsys, element="entity", entity_type=True, skip_digestion=True)
        if types is not None:
            columns["entity_types"] = ("entity", [v if isinstance(v, str) else None for v in types], True, None)
    if rows["bond"]:
        for key, source in (("indexA", "atom1_index"), ("indexB", "atom2_index")):
            columns[key] = ("bond", np.asarray(bonds[source], dtype=np.int64), False, "atom")
        if "bond_order" in bonds:
            columns["order"] = ("bond", bonds["bond_order"], False, None)
        if "bond_type" in bonds:
            columns["type"] = ("bond", bonds["bond_type"], True, None)
    return rows, columns


def encode_topology(rows, columns, limit: int) -> tuple[dict[str, Any], tuple[memoryview, ...]]:
    writer = _Writer(limit)
    encoded = {
        name: writer.column(values, rows[domain], strings=strings, bound=rows.get(parent))
        for name, (domain, values, strings, parent) in columns.items()
    }
    total = sum(buffer.nbytes for buffer in writer.buffers)
    if total < rows["atom"] or "entity_types" in encoded and total < rows["entity"]:
        raise UnsupportedTopology("Insufficient data to bound the decoded row axes.")
    header = {"version": TOPOLOGY_VERSION, "endianness": "little", "rows": rows, "columns": encoded}
    return header, tuple(writer.buffers)
