"""Verify three independent 181L interaction launches before reporting per-launch timings."""

import json
import math
import sys
from pathlib import Path
from statistics import median

from devtools.benchmarks.opening_baseline import _read, _require
from devtools.benchmarks.startup_receiving import sample

# Source atom from each fixed target. Expand residue membership using the
# Python topology independently of both native picking and visual selection.
_TARGETS = {"atom": (1290, 1299), "group": (1223, 100)}
_POINTS = {
    "group": ((516, 313), (596, 230)),
    "atom": ((476, 209), (442, 287)),
    "orbit": ((226, 240), (220, 240)),
    "zoom": ((220, 240), (220, 240)),
}
_EVENTS = {"group": "pointerdown", "atom": "pointerdown", "orbit": "pointermove", "zoom": "wheel"}
_FILE = "d6390fe642fa865bb627635b5da136dacccc1b7ba85a331674d8ed86712344fc"


def _selection(level, i, groups):
    atom = _TARGETS[level][i % 2]
    group = groups[atom]
    atoms = [atom] if level == "atom" else [j for j, g in enumerate(groups) if g == group]
    return dict(level=level, groups=[group], atoms=atoms)


def _camera_move(op, i, row):
    before, after = row["initial"], row["current"]
    target = before["target"]
    position = before["position"]
    start = math.dist(position, target)
    end = math.dist(after["position"], target)
    _require(
        len(position) == 3
        and start > 0
        and math.isfinite(start)
        and after["target"] == target
        and math.dist(after["up"], before["up"]) < 1e-6,
        "Changed camera pivot or orientation",
    )
    if op == "orbit":
        # A horizontal six-pixel drag at the startup scale rotates 0.125 radians.
        angle = -0.125 if i % 2 == 0 else 0.125
        x, y, z = (p - t for p, t in zip(position, target, strict=True))
        expected = [x * math.cos(angle) + z * math.sin(angle), y, z * math.cos(angle) - x * math.sin(angle)]
    else:
        _require(row["delta"] in (-12, 12), "Unexpected wheel increment")
        scale = 1 + math.copysign(0.14, row["delta"])
        expected = [scale * (p - t) for p, t in zip(position, target, strict=True)]
    moved = [p - t for p, t in zip(after["position"], target, strict=True)]
    _require(math.dist(moved, expected) < 1e-5 and math.isfinite(end), f"Unexpected {op} displacement")


def _stats(series):
    """The first two events warm the two directions or targets. Preserve them separately."""
    _require(len(series) == 102, "Expected two introductory and 100 steady inputs")
    steady = sorted(series[2:])
    return dict(first=series[:2], median=median(steady), p95=steady[94], maximum=steady[-1])


def _action(op, rows, groups, previous, last, origin):
    stages = ("stamp", "input", "picked", "draw", "next") if op in _TARGETS else ("stamp", "input", "draw", "next")
    for i, row in enumerate(rows):
        point = _POINTS[op][i % 2]
        times = [row.get(k) for k in stages]
        _require(
            row["event"] == _EVENTS[op]
            and row["xy"] == [a + b for a, b in zip(origin, point, strict=True)]
            and row["active"] is True
            and type(row["frame"]) is int
            and row["frame"] == 0
            and all(type(t) in (int, float) and math.isfinite(t) for t in times)
            and last <= times[0]
            and times == sorted(times),
            f"Unverified {op} input or draw {i + 1}",
        )
        _require(row["initial"] == previous, f"Camera changed between {op} inputs")
        if op in _TARGETS:
            expected = _selection(op, i, groups)
            _require(
                row["kind"] == "element-loci"
                and row["representation"] == ("Cartoon" if op == "group" else "Ball & Stick")
                and row["selection"] == dict(expected, n=1, marked=expected["atoms"])
                and row["current"] == previous,
                f"Wrong {op} pick {i + 1}",
            )
        else:
            _camera_move(op, i, row)
        last, previous = row["next"], row["current"]
    pairs = [("stamp", "input"), ("input", "draw"), ("input", "next"), ("stamp", "next")]
    if op in _TARGETS:
        pairs.append(("input", "picked"))
    stats = {f"{a}_to_{b}_ms": _stats([round(r[b] - r[a], 3) for r in rows]) for a, b in pairs}
    return stats, previous, last


def _mounts(mounts, first, last):
    """A close-time remount must never replace the timed canvas or outlive cleanup."""
    _require(1 <= len(mounts) <= 2, "Invalid controller count")
    original = mounts[0]
    _require(
        original["cell"] == 0
        and original["hasView"]
        and original["connected"]
        and original["output"] == 0
        and original["start"] == first
        and original.get("disposed", 0) >= last,
        "Wrong interaction controller",
    )
    for mount in mounts[1:]:
        _require(
            mount["cell"] == 3
            and mount["output"] == original["output"]
            and mount["hasView"]
            and mount["connected"]
            and not mount["sameView"]
            and not mount["sameModel"]
            and last <= mount["start"] <= mount.get("disposed", 0),
            "Unexpected controller lifetime",
        )


def _launch(folder):
    command = _read(folder / "command-result.json")
    inputs = _read(folder / "baseline-inputs.json")
    source = _read(folder / "cold-python.json")
    report = _read(folder / "observations.json")
    cleanup = command["process_cleanup"]
    _require(
        command["profile"] == "interaction"
        and command["state"] == "completed"
        and command["exit_code"] == command["browser_exit_code"] == 0
        and not cleanup["survivors"]
        and not cleanup["errors"]
        and report["outcome"] == "passed"
        and not report["page_errors"],
        "Incomplete run or cleanup",
    )
    cold, scene = report["cold"], report["scene"]
    _require(
        source["case"] == "181l"
        and not source["preloaded"]
        and source["sha256"] == _FILE
        and len(source["names"]) == 1441
        and scene["view"] == source["view"]
        and scene["runtime"] == inputs["runtime"]
        and scene["camera"] == cold["camera"]
        and scene["samples"] == "temporal"
        and cold["viewport"] == [1440, 1100, 1]
        and cold["buffer"] == [1008, 480],
        "Wrong input or scene",
    )
    startup = sample("jupyter", source, cold)
    groups = None
    for op in _TARGETS:
        witness = _read(folder / f"{op}-selection.json")
        axis = witness.pop("group_by_atom")
        _require(len(axis) == 1441 and (groups is None or axis == groups), "Inconsistent group membership")
        groups = axis
        _require(witness == dict(_selection(op, 101, groups), view=source["view"]), f"Wrong kernel {op} selection")
    metrics = {}
    previous, last = scene["camera"], cold["ms"]["hit"]
    origin = [math.floor(n) for n in cold["bounds"][:2]]
    for op in _EVENTS:
        metrics[op], previous, last = _action(op, report["actions"][op], groups, previous, last, origin)
    _mounts(report["mounts"], cold["ms"]["create"], last)
    identity = dict(
        runtime=inputs["runtime"],
        modules={k: v[1] for k, v in inputs["modules"].items()},
        node=command["node_runtime"]["sha256"],
        chrome=report["chrome"],
        renderer=cold["renderer"],
        camera=scene["camera"],
        representations=cold["representations"],
    )
    peaks = command["peak_bytes"]
    _require(all(peaks[k] > 0 for k in ("tree_rss", "browser_rss", "samples")), "Missing memory samples")
    return identity, source["view"], dict(startup=startup, peaks=peaks, actions=metrics)


def verify(folders):
    """Compare like scenes. Retain each series separately."""
    _require(len(folders) == 3, "Expected three independent launches")
    launches = [_launch(folder) for folder in folders]
    identity = launches[0][0]
    _require(all(i == identity for i, _, _ in launches), "Mismatched interaction inputs")
    _require(len({view for _, view, _ in launches}) == 3, "Repeated view")
    return dict(identity=identity, launches=[summary for _, _, summary in launches])


if __name__ == "__main__":
    print(json.dumps(verify([Path(x) for x in sys.argv[1:]]), indent=2, allow_nan=False))
