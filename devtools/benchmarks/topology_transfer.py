"""Compare topology preparations for one checked MSV in a disposable workspace."""

from __future__ import annotations

import argparse
import gc
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from time import perf_counter_ns

from molsysviewer.loaders._typed_topology import encode_topology, project_topology
from molsysviewer.loaders.array_native_molsys import serialize_static_molsys_payload

import molsysviewer as msv


def _timed(fn, *args, **kwargs):
    start = perf_counter_ns()
    result = fn(*args, **kwargs)
    return result, (perf_counter_ns() - start) / 1e6


def _compact(value):
    return json.dumps(value, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode()


def _sample(version, view, work):
    system = view.molsys
    selected = view._chemical_state
    if version == 1:
        metadata, project = _timed(
            serialize_static_molsys_payload, system, system.get_n_atoms(), chemical_state=selected
        )
        encode = 0
        buffers = ()
    else:
        projection, project = _timed(project_topology, system, selected)
        (header, buffers), encode = _timed(encode_topology, *projection, 16 * 1024 * 1024)
        metadata = {"topology": header}
    data, compact = _timed(_compact, metadata)
    digest = hashlib.sha256(data)
    for buf in buffers:
        digest.update(buf)
    if work:
        (work / f"v{version}.json").write_bytes(data)
        if version == 2:
            (work / "lengths.json").write_text(json.dumps([b.nbytes for b in buffers]))
            with (work / "columns.bin").open("wb") as stream:
                for buf in buffers:
                    stream.write(buf)
    return {
        "project_ms": project,
        "encode_ms": encode,
        "json_ms": compact,
        "metadata_bytes": len(data),
        "buffer_bytes": sum(b.nbytes for b in buffers),
        "sha256": digest.hexdigest(),
    }


def measure(session, sha256):
    if hashlib.sha256(session.read_bytes()).hexdigest() != sha256:
        raise ValueError("Session checksum differs from the requested input.")
    decoder = Path(__file__).resolve().parents[2] / "molsysviewer/js/tests/perf/topology-transfer.mjs"
    samples = {1: [], 2: []}
    with tempfile.TemporaryDirectory(prefix="msv-topology-") as scratch, msv.load_session(session) as view:
        for iteration in range(3):
            for version in (1, 2) if iteration % 2 == 0 else (2, 1):
                gc.collect()
                sample = _sample(version, view, Path(scratch) if iteration == 0 else None)
                if iteration and sample["sha256"] != samples[version][0]["sha256"]:
                    raise ValueError("Repeated serialization changed topology bytes.")
                samples[version].append(sample)
        result = subprocess.run(
            ["node", str(decoder), scratch], capture_output=True, text=True, env={**os.environ, "TMPDIR": scratch}
        )
        if result.returncode:
            raise RuntimeError(result.stderr)
        return {
            "session": sha256,
            "n_atoms": view.molsys.get_n_atoms(),
            "source": {
                name: [str(path), hashlib.sha256(path.read_bytes()).hexdigest()]
                for name in (
                    "molsysmt",
                    "molsysmt._rust",
                    "molsysviewer",
                    "molsysviewer.loaders.array_native_molsys",
                    "molsysviewer.loaders._static_topology",
                    "molsysviewer.loaders._typed_topology",
                )
                for path in [Path(sys.modules[name].__file__).resolve()]
            },
            "samples": samples,
            "browser": json.loads(result.stdout),
        }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("session", type=Path)
    parser.add_argument("sha256")
    print(json.dumps(measure(**vars(parser.parse_args())), indent=2, allow_nan=False))
