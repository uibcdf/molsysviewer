"""Verify plot navigation, source times, dynamic membership and both native panes."""

import json
import math
import sys
from pathlib import Path

from devtools.benchmarks.movie_receiving import _stats
from devtools.benchmarks.opening_baseline import BROWSER_LIMIT, WEBGL_LIMIT, _check_unit_provider, _read, _require

_FRAMES = [0, 8, 3, 25, 100, 500, 1000, 1500, 2500, 3500]
_TARGETS = (1, 2, 1, 9, 8, 0)
_SOURCE = "dc4059415fd150416d6cfdfee797ed5b92077b8b95e2b5f8ea5aa0cd95acbd98"


def _coordinates(xyz, reference):
    _require(len(xyz) == len(reference) == 62, "Incomplete pentalanine")
    error = max(math.dist(a, b) for a, b in zip(xyz, reference, strict=True))
    _require(error < 0.0002, "Wrong native coordinates")
    return error


def _row(row, source, index, last, *, targets=_TARGETS):
    frame = targets[index % len(targets)]
    stamp, start, applied, draw, end = (row[k] for k in ("stamp", "input", "applied", "draw", "next"))
    _require(
        last <= stamp <= start <= applied <= draw <= end < math.inf
        and row["active"] is True
        and row["target"] == row["plot"] == row["frame"] == row["kernel"]["index"] == frame
        and row["reference"] == 2
        and row["camera"] == row["partnerCamera"]
        and 0 < row["bytes"] <= WEBGL_LIMIT,
        "Wrong plot navigation or camera",
    )
    coords = source["xyz"][frame]
    atoms = [i for i, p in enumerate(coords) if i and math.dist(coords[0], p) < 4.5]
    _require(
        row["kernel"]["mode"] == "dynamic" and row["kernel"]["atoms"] == row["atoms"] == row["component"] == atoms,
        "Wrong dynamic membership",
    )
    _require(abs(math.dist(coords[0], coords[5]) - source["values"][frame]) < 1e-6, "Wrong plot distance")
    readout = row["readout"]
    time_ps = source["times"][frame]
    _require(
        time_ps == int(time_ps)
        and readout.startswith(f"Structure {frame + 1} of 10; index {frame}; x: {int(time_ps)} · y: ")
        and readout.endswith("; Distance (Å)")
        and float(readout.split(" · y: ")[1].split(";")[0]) == source["values"][frame],
        "Wrong time or distance readout",
    )
    return max(_coordinates(row["xyz"], coords), _coordinates(row["other"], source["xyz"][2]))


def _launch(folder):
    command = _read(folder / "command-result.json")
    data = _read(folder / "trajectory-timing.json")
    source, scene, rows = data["source"], data["scene"], data["rows"]
    _require(
        command["profile"] == "trajectory-timing"
        and command["state"] == "completed"
        and command["exit_code"] == command["browser_exit_code"] == 0
        and not command["process_cleanup"]["errors"]
        and not command["process_cleanup"]["survivors"]
        and data["closed"] is True
        and 0 < command["peak_bytes"]["browser_rss"] <= BROWSER_LIMIT,
        "Incomplete trajectory launch",
    )
    _require(
        source["source"] == _SOURCE
        and source["frames"] == _FRAMES
        and source["atoms"] == 62
        and source["times"] == [10 * (i + 1) for i in _FRAMES]
        and source["budget_ms"] == 1000.0
        and len(source["xyz"]) == 10
        and scene["runtime"] == source["runtime"]
        and scene["size"] == [1008, 480]
        and scene["viewport"] == [1440, 1100, 1]
        and scene["samples"] == "temporal",
        "Wrong trajectory fixture",
    )
    _require(len(rows) == 102, "Incomplete navigation sequence")
    last = worst = 0
    for i, row in enumerate(rows):
        worst = max(worst, _row(row, source, i, last))
        last = row["next"]
    # Older receipts only measured isolated clicks. Keep their coverage explicit.
    rapid = data.get("rapid", [])
    if "rapid" in data:
        _require(len(rapid) == 2, "Incomplete keyboard replay")
        for i, inputs in enumerate(([9, 0, 9, 0, 9], [0, 9, 0, 9, 0])):
            row = rapid[i]
            _require(row["inputs"] == inputs, "Wrong keyboard replay")
            worst = max(worst, _row(row, source, i, last, targets=(9, 0)))
            last = row["next"]
    metrics = {
        f"{a}_to_{b}": _stats([round(r[b] - r[a], 3) for r in rows])
        for a, b in (("stamp", "input"), ("input", "applied"), ("applied", "draw"), ("draw", "next"), ("stamp", "next"))
    }
    identity = dict(
        scene=scene,
        modules=source["hashes"],
        xyz=source["xyz"],
        names=source["names"],
        times=source["times"],
        node=command["node_runtime"]["sha256"],
    )
    _check_unit_provider(source, "units", identity)
    result = dict(metrics_ms=metrics, max_error_angstrom=worst, peaks=command["peak_bytes"])
    if "rapid" in data:
        result["rapid_returns"] = len(rapid)
    return identity, result


def verify(folders):
    _require(len(folders) == 3 and len({p.resolve() for p in folders}) == 3, "Need three launches")
    launches = [_launch(folder) for folder in folders]
    identity = launches[0][0]
    _require(all(item == identity for item, _ in launches), "Mismatched trajectory inputs")
    return dict(identity=identity, launches=[result for _, result in launches])


if __name__ == "__main__":
    print(json.dumps(verify([Path(arg) for arg in sys.argv[1:]]), indent=2, allow_nan=False))
