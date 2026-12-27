"""Compare checked HP35 opening series and the separate 181L tab reuse controls.

Run after verifying the three receipt manifests. Always reduce the original
events and pictures again. A timing goal alone cannot change a runtime default.
"""

from __future__ import annotations

import argparse
import json
from hashlib import sha256
from math import isfinite
from pathlib import Path
from statistics import median

from tests._jupyter_async_opening import SESSIONS

from .opening_baseline import SIZES, _read, _require, summarize, summarize_reuse

_SOURCE_MODULES = {
    "molsysmt",
    "molsysmt._rust",
    "molsysviewer",
    "molsysviewer.session",
    "molsysviewer.viewer.collection",
    "molsysviewer.transport._topology_cache",
    "molsysviewer.loaders.array_native_molsys",
    "molsysviewer.loaders._static_topology",
    "molsysviewer.loaders._typed_topology",
}
_INPUTS = "input_sha256_relative_to_pre_1_0"


def _environment(meta, identity):
    _require(meta["runtime"] == identity["runtime"], "Recorded runtime differs from the live widget")
    return {
        **{k: identity[k] for k in ("renderer", "chrome", "node")},
        **{k: identity["modules"][k] for k in ("molsysmt", "molsysmt._rust", "pyunitwizard")},
    }


def _witness(report):
    opened = report["open"]
    native = opened["native"]
    pick = opened["pick"]
    _require(
        pick["model"] == 0
        and len(native["coordinates"]) == 4
        and all(len(p) == 3 and all(isfinite(x) for x in p) for p in native["coordinates"]),
        "Invalid model or atom coordinate",
    )
    return {
        "native": {key: value for key, value in native.items() if key != "viewer_id"},
        # objectId is a local renderer allocation, not an atom identifier.
        "pick": (pick["kind"], pick["model"], pick["id"]["instanceId"], pick["id"]["groupId"]),
        "scene": {key: report["scene"][key] for key in ("width", "height", "camera", "png")},
        "fixed": {key: report["fixed"][key] for key in ("camera", "png")},
    }


def _series(folder, size, summary, *, typed):
    rows = summary["samples"]
    witness = None
    for i, row in enumerate(rows, 1):
        report = _read(folder / f"{size}-{i}" / "observations.json")
        current = _witness(report)
        _require(witness is None or witness == current, f"{size} changed between launches")
        _require(("encode" in row["ms"]) == typed, f"Unexpected topology path in {size}-{i}")
        witness = current
    _require(len(rows) == 3 and witness is not None, "Need three independent openings per size")
    return witness, {
        "draw_ms": [r["ms"]["draw"] for r in rows],
        "pick_ms": [r["ms"]["pick"] for r in rows],
        "median_ms": summary["median_ms"],
        "peak_bytes": {key: max(r["peaks"][key] for r in rows) for key in ("browser_rss", "tree_rss")},
        "kernel_rss": max(r["peak_kernel_rss"] for r in rows),
        "closed_heap": max(r["closed_heap"] for r in rows),
        "objects": max(r["objects"] for r in rows),
        "webgl_bytes": max(r["webgl_bytes"] for r in rows),
    }


def _compare_draws(size, before, after):
    original, baseline = before
    changed, candidate = after
    for key in ("native", "scene", "fixed", "pick"):
        _require(original[key] == changed[key], f"Different {size} {key} witness")
    a, b = baseline["median_ms"]["draw"], candidate["median_ms"]["draw"]
    _require(isfinite(a) and isfinite(b) and min(a, b) > 0, "Missing draw time")
    return {
        "baseline": baseline,
        "candidate": candidate,
        "draw_reduction_percent": round(100 * (1 - b / a), 2),
        "all_candidate_draws_faster": max(candidate["draw_ms"]) < min(baseline["draw_ms"]),
        "target_ms": round(a * 0.7, 3),
        "target_met": 10 * b <= 7 * a,
    }


def _serializers(folder, summary, inputs):
    """Keep the six process measurements separate from the notebook wall clock."""
    modules = dict(summary["identity"]["modules"])
    modules["molsysviewer.transport._topology_cache"] = summary["cache_module"]
    sessions = {n: digest for path, (n, digest) in SESSIONS.items() if inputs.get(path) == digest}
    _require(set(sessions) == set(SIZES.values()), "Unrecognized HP35 sessions")
    processes = set()
    result = {}
    for size, atoms in SIZES.items():
        trials = [_read(folder / f"{size}-{i}.json") for i in range(1, 4)]
        for trial in trials:
            _require(trial["pid"] > 0 and trial["pid"] not in processes, "Duplicate serializer process")
            processes.add(trial["pid"])
            _require(
                trial["n_atoms"] == atoms
                and trial["n_structures"] == 10
                and trial["session"] == sessions[atoms]
                and trial["peak_rss_kib_linux"] > 0,
                f"Inconsistent HP35 {size} input or memory",
            )
            _require(
                _SOURCE_MODULES <= trial["source"].keys() and trial["source"].items() <= modules.items(),
                "Mixed serializer and notebook modules",
            )
        result[size] = {"peak_rss_kib_linux": max(t["peak_rss_kib_linux"] for t in trials)}
        for variant in ("1", "2"):
            rows = [t["samples"][variant] for t in trials]
            _require(
                len({(r["sha256"], r["bytes"]) for r in rows}) == 1
                and len(rows[0]["sha256"]) == 64
                and 0 < rows[0]["bytes"] <= 64 * 1024**2,
                "Changed serializer packet or size",
            )
            times = {}
            for phase in ("uncached_ms", "miss_ms", "hit_ms"):
                values = [r[phase] for r in rows]
                _require(all(isfinite(v) and v > 0 for v in values), "Invalid serializer timing")
                times[phase] = round(median(values), 3)
            result[size]["v" + variant] = dict(times, bytes=rows[0]["bytes"])
    return result


def compare(baseline: Path, candidate: Path, reuse: Path):
    meta, change, cache = [_read(folder / "metadata.json") for folder in (baseline, candidate, reuse)]
    _require(
        change["baseline_sha256sums"] == sha256((baseline / "SHA256SUMS").read_bytes()).hexdigest(),
        "Candidate refers to a different baseline",
    )
    for key in (
        "host",
        "environment",
        "order",
        "python",
        "modules",
        "molstar",
        "node",
        "molsysmt_archive",
        "rust_source",
        "pyunitwizard",
        _INPUTS,
    ):
        _require(meta[key] == change[key], f"Different HP35 {key}")
    reference = summarize(baseline)
    other = summarize(candidate)
    tabs = summarize_reuse(reuse)
    sources = [_environment(m, s["identity"]) for m, s in ((meta, reference), (change, other), (cache, tabs))]
    _require(sources[0] == sources[1] == sources[2], "Mixed providers, browser or renderer")
    _require(
        cache["host"] == meta["host"].split(",")[0]
        and cache["molsysmt_python"] == meta["molsysmt_archive"]
        and cache["molsysmt_native"] == sources[0]["molsysmt._rust"]
        and cache["session_181l"] == meta[_INPUTS]["2026-12-24-collection-181l/reference/181L.msv"],
        "Unmatched tab inputs",
    )
    draws = {
        size: _compare_draws(
            size,
            _series(baseline, size, reference[size], typed=False),
            _series(candidate, size, other[size], typed=True),
        )
        for size in SIZES
    }
    switches = {"baseline": reference["tabs"], "candidate": other["tabs"]}
    switches.update({k: tabs[k] for k in ("v1", "v1-cache", "v2", "v2-cache")})
    return {
        "revisions": [m["molsysviewer"] for m in (meta, change, cache)],
        "environment": sources[0],
        "openings": draws,
        "switches": switches,
        "serialization_only": _serializers(reuse, tabs, meta[_INPUTS]),
        "all_draw_targets_met": all(r["target_met"] for r in draws.values()),
        "all_switch_targets_met": all(r["target_met"] for r in switches.values()),
        "all_switch_budgets_met": all(r["within_budget"] for r in switches.values()),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("baseline", "candidate", "reuse"):
        parser.add_argument(arg, type=Path)
    print(json.dumps(compare(**vars(parser.parse_args())), allow_nan=False, indent=2))
