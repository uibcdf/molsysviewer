"""Compare protocol v1 with an experimental dictionary/typed-column topology.

Run with the same interpreter as representative_scale_gate.py, for example
`python devtools/benchmarks/topology_projection.py --case large --repeats 5`.
This benchmark has no effect on Viewer transport. It times whole wire encoders
and Python readers and checks every decoded field against the production path.
"""

import argparse
import gc
import json
import statistics
import time
from pathlib import Path

import molsysmt as msm
import numpy as np
import pandas as pd
from molsysviewer.loaders._chemical_state import require_projection_state
from molsysviewer.loaders.array_native_molsys import _column, serialize_static_molsys_payload
from representative_scale_gate import CASE_SPECS, MIB, _current_rss_bytes, _peak_rss_bytes, build_representative_molsys


def compact_json(data):
    return json.dumps(data, separators=(",", ":"), allow_nan=False).encode()


def encode(molsys):
    require_projection_state(molsys, None)
    n_atoms = molsys.get_n_atoms()
    arrays = []
    header = {"version": 2, "atoms": {}, "bonds": {}, "unassigned_scope_atoms": {}}

    def put(values, default, cast):
        source = np.asarray(values)
        missing = pd.isna(source)
        if missing.any():
            source = np.asarray(_column(source, len(source), default=default, cast=cast))
        if cast is str:
            codes, labels = pd.factorize(source)
            column = {"labels": [str(label) for label in labels]}
            data = codes
        else:
            try:
                data = source.astype(np.int64, copy=False)
            except (ValueError, TypeError, OverflowError):
                data = np.array(_column(source, len(source), default=default, cast=int), dtype=np.int64)
            column = {}
        lo, hi = int(data.min(initial=0)), int(data.max(initial=0))
        dtype = next(
            dt
            for dt in ("u1", "i1", "<u2", "<i2", "<u4", "<i4", "<i8")
            if np.iinfo(dt).min <= lo and hi <= np.iinfo(dt).max
        )
        buffer = np.ascontiguousarray(data, dtype=dtype)
        column.update(buffer=len(arrays), dtype=buffer.dtype.str)
        arrays.append(buffer.tobytes())
        return column

    def get(domain, attribute):
        return msm.get(molsys, element=domain, skip_digestion=True, **{attribute: True})

    atoms = header["atoms"]
    for name, attribute, scope in (("residue_index", "group_index", "group"), ("chain_index", "chain_index", "chain")):
        values = get("atom", attribute)
        if values is None:
            values = np.full(n_atoms, None)
        missing = np.flatnonzero(pd.isna(values))
        header["unassigned_scope_atoms"][scope] = "all" if len(missing) == n_atoms else missing.tolist()
        atoms[name] = put(values, 0, int)

    # Gather repeated labels once per scientific domain when all members have
    # that domain. Otherwise use v1's per-atom defaults and retain missing scope.
    for name, domain, attribute, lookup, default, cast in (
        ("atom_id", "atom", "atom_id", None, lambda i: i + 1, int),
        ("atom_name", "atom", "atom_name", None, lambda i: f"A{i + 1}", str),
        ("element_symbol", "atom", "atom_type", None, "C", str),
        ("formal_charge", "atom", "formal_charge", None, 0, int),
        ("residue_id", "group", "group_id", "residue_index", 1, int),
        ("residue_name", "group", "group_name", "residue_index", "RES", str),
        ("group_type", "group", "group_type", "residue_index", "", str),
        ("chain_id", "chain", "chain_id", "chain_index", "A", str),
        ("entity_id", "atom", "entity_id", None, "1", str),
        ("molecule_id", "group", "molecule_index", "residue_index", 0, int),
        ("molecule_name", "atom", "molecule_name", None, "Molecule", str),
        ("component_id", "atom", "component_index", None, 0, int),
        ("component_name", "atom", "component_name", None, "Component", str),
    ):
        if header["unassigned_scope_atoms"].get(domain):
            lookup, domain = None, "atom"
        values = get(domain, attribute)
        if values is None:
            values = np.full(n_atoms, None)
            lookup = None
        atoms[name] = put(values, default, cast)
        if lookup:
            atoms[name]["lookup"] = lookup

    states = molsys.chemical_states
    if states is not None and states.n_chemical_states:
        edges = states.get_bonds(chemical_state="reference")
        if edges is not None and len(edges):
            for name, attr, default, cast in (
                ("indexA", "atom1_index", 0, int),
                ("indexB", "atom2_index", 0, int),
                ("order", "bond_order", 1, int),
                ("type", "bond_type", "", str),
            ):
                if attr in edges:
                    header["bonds"][name] = put(edges[attr], default, cast)
    return compact_json(header), arrays


def decode(wire):
    descriptor, arrays = wire
    header = json.loads(descriptor)

    def column(spec):
        values = np.frombuffer(arrays[spec["buffer"]], dtype=spec["dtype"])
        if "labels" in spec:
            values = np.asarray(spec["labels"], dtype=object)[values]
        return values

    atoms = {name: column(spec) for name, spec in header["atoms"].items()}
    for name, spec in header["atoms"].items():
        if "lookup" in spec:
            atoms[name] = atoms[name][atoms[spec["lookup"]]]
    result = {"atoms": {name: values.tolist() for name, values in atoms.items()}}
    result["atoms"]["unassigned_scope_atoms"] = header["unassigned_scope_atoms"]
    if header["bonds"]:
        result["bonds"] = {name: column(spec).tolist() for name, spec in header["bonds"].items()}
    return result


def compare(case, structures, repeats, output):
    molsys = build_representative_molsys(case, structures)
    n_atoms = molsys.get_n_atoms()
    samples = {"v1": [], "prototype": []}
    baseline = _current_rss_bytes()
    for i in range(repeats):
        order = ("v1", "prototype") if i % 2 == 0 else ("prototype", "v1")
        readings = {}
        for name in order:
            gc.collect()
            start = time.perf_counter()
            wire = compact_json(serialize_static_molsys_payload(molsys, n_atoms)) if name == "v1" else encode(molsys)
            encoded = time.perf_counter()
            readings[name] = json.loads(wire) if name == "v1" else decode(wire)
            decoded = time.perf_counter()
            size = len(wire) if name == "v1" else len(wire[0]) + sum(map(len, wire[1]))
            samples[name].append(
                {"encode_ms": 1000 * (encoded - start), "decode_ms": 1000 * (decoded - encoded), "bytes": size}
            )
            del wire
        assert readings["prototype"] == readings["v1"], "Decoded topology differs from the production projection."
        del readings
    gc.collect()
    result = {
        "case": case,
        "atoms": n_atoms,
        "structures": structures,
        "repeats": repeats,
        "exact_topology": True,
        "samples": samples,
        "median": {
            name: {key: statistics.median(row[key] for row in runs) for key in runs[0]}
            for name, runs in samples.items()
        },
        "process_peak_mib": _peak_rss_bytes() / MIB,
        "retained_after_both_readers_mib": (_current_rss_bytes() - baseline) / MIB,
    }
    if output:
        output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result["median"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=CASE_SPECS, required=True)
    parser.add_argument("--structures", type=int, default=1)
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("--repeats must be positive")
    compare(args.case, args.structures, args.repeats, args.output)
