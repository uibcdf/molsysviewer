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
from molsysviewer.loaders.array_native_molsys import serialize_array_native_molsys, serialize_static_molsys_payload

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


def _measure_reuse(view, sha256, *, typed_first=False):
    """Time full preparation on one loaded system, without any renderer or wire time."""
    import resource

    samples = {}
    with msv.View() as other, msv.Viewer(view, other) as owner:
        cache = owner._topology_cache
        if cache is None:
            raise ValueError("Set MOLSYSVIEWER_EXPERIMENTAL_TOPOLOGY_CACHE=1 before running --reuse.")
        for version in (2, 1) if typed_first else (1, 2):
            limit = 16 * 1024 * 1024 if version == 2 else None
            case = samples[version] = {}
            cache.clear()
            for phase in ("uncached", "miss", "hit"):
                if phase == "hit":
                    owner.activate_view(other)
                    owner.activate_view(view)
                gc.collect()
                start = perf_counter_ns()
                request = (
                    None if phase == "uncached" else cache.request(view, view._current_molecular_projection, limit)
                )
                payload = serialize_array_native_molsys(
                    view.molsys, chemical_state=view._chemical_state, topology_buffer_limit=limit, _reuse=request
                )
                case[phase + "_ms"] = (perf_counter_ns() - start) / 1e6
                if payload.metadata.get("topology", {}).get("version", 1) != version:
                    raise ValueError("Requested topology variant was not delivered.")
                digest = hashlib.sha256(_compact(payload.metadata))
                for buffer in (*payload.topology_buffers, *payload.buffers):
                    digest.update(buffer)
                if case.setdefault("sha256", digest.hexdigest()) != digest.hexdigest():
                    raise ValueError("Reactivation changed the molecular payload.")
                del payload, buffer
            case["bytes"] = cache.info()["bytes"]
        before = cache.info()
        if (before["misses"], before["hits"], before["entries"]) != (2, 2, 1):
            raise ValueError(f"Unexpected cache lifetime {before}")
    if cache.info()["bytes"] or cache.info()["entries"]:
        raise ValueError("The closed collection retained topology.")
    return {
        "session": sha256,
        "pid": os.getpid(),
        "n_atoms": view.molsys.get_n_atoms(),
        "n_structures": view.molsys.structures.n_structures,
        "peak_rss_kib_linux": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        "samples": samples,
        "source": {
            name: hashlib.sha256(Path(sys.modules[name].__file__).read_bytes()).hexdigest()
            for name in (
                "molsysmt",
                "molsysmt._rust",
                "molsysviewer",
                "molsysviewer.session",
                "molsysviewer.viewer.collection",
                "molsysviewer.transport._topology_cache",
                "molsysviewer.loaders.array_native_molsys",
                "molsysviewer.loaders._typed_topology",
                "molsysviewer.loaders._static_topology",
            )
        },
    }


def measure(session, sha256, reuse=False, typed_first=False):
    if hashlib.sha256(session.read_bytes()).hexdigest() != sha256:
        raise ValueError("Session checksum differs from the requested input.")
    if reuse:
        with msv.load_session(session) as view:
            return _measure_reuse(view, sha256, typed_first=typed_first)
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
    parser.add_argument(
        "--reuse", action="store_true", help="Compare uncached, first and repeated serialization on Linux."
    )
    parser.add_argument("--typed-first", action="store_true", help="Measure v2 before v1 in --reuse mode.")
    print(json.dumps(measure(**vars(parser.parse_args())), indent=2, allow_nan=False))
