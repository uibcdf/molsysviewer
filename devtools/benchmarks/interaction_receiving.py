"""Verify three independent 181L interaction launches before reporting per-launch timings."""

import json
import math
import sys
from pathlib import Path
from statistics import median

from devtools.benchmarks.opening_baseline import BROWSER_LIMIT, WEBGL_LIMIT, _check_unit_provider, _read, _require
from devtools.benchmarks.startup_receiving import sample
from devtools.benchmarks.studio_layers import receive_layers

# Source atom from each fixed target. Expand residue membership using the
# Python topology independently of both native picking and visual selection.
_TARGETS = {"atom": (1290, 1299), "group": (1223, 100)}
_LAYER_TARGETS = {"atom": (1290, 606), "group": (20, 100)}
_LAYER_REPRS = {"atom": ("Ball & Stick", "Molecular Surface"), "group": ("Ball & Stick", "Cartoon")}
_POINTS = {
    "group": ((516, 313), (596, 230)),
    "atom": ((476, 209), (442, 287)),
    "orbit": ((226, 240), (220, 240)),
    "zoom": ((220, 240), (220, 240)),
}
_EVENTS = {"group": "pointerdown", "atom": "pointerdown", "orbit": "pointermove", "zoom": "wheel"}
_STEPS = ("system", "range", "regions")
_FILE = "d6390fe642fa865bb627635b5da136dacccc1b7ba85a331674d8ed86712344fc"


def _selection(level, i, groups, targets=_TARGETS):
    atom = targets[level][i % 2]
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
        and dict(after, position=position, up=before["up"]) == before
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


def _layer_draw(op, row, comparison):
    """The primary draw and a synchronized reference draw can land in either order."""
    motion = op not in _TARGETS
    _require(
        0 < row["bytes"] <= WEBGL_LIMIT
        and row["draw"] <= row["main"]["draw"] <= row["next"]
        and ("reference" in row) == (comparison and motion),
        "Invalid layered draw",
    )
    if motion and comparison:
        ref = row["reference"]
        _require(
            row["input"] <= ref["draw"] < math.inf and ref["camera"] == row["current"],
            "Unverified reference draw",
        )
        return max(row["next"], ref["draw"])
    return row["next"]


def _action(op, rows, groups, previous, last, origin, *, profile="interaction"):
    layers = profile != "interaction"
    comparison = profile == "interaction-comparison"
    stages = ("stamp", "input", "picked", "draw", "next") if op in _TARGETS else ("stamp", "input", "draw", "next")
    for i, row in enumerate(rows):
        x, y = _POINTS[op][i % 2]
        if comparison:
            if op in _TARGETS:
                x -= 252  # Recenter the projection in the left half.
            elif op == "orbit" and i % 2 == 0:
                x -= 3  # Same arc in half the viewport width.
        times = [row.get(k) for k in stages]
        _require(
            row["event"] == _EVENTS[op]
            and row["xy"] == [origin[0] + x, origin[1] + y]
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
            expected = _selection(op, i, groups, _LAYER_TARGETS if layers else _TARGETS)
            representation = "Cartoon" if op == "group" else "Ball & Stick"
            if layers:
                representation = _LAYER_REPRS[op][i % 2]
                sources = expected["atoms"] if representation == "Cartoon" else [_LAYER_TARGETS[op][i % 2]]
                _require(row["sources"] == sources, f"Wrong native {op} source at pick {i + 1}")
            _require(
                row["kind"] == "element-loci"
                and row["representation"] == representation
                and row["selection"] == dict(expected, n=1, marked=expected["atoms"])
                and row["current"] == previous,
                f"Wrong {op} pick {i + 1}",
            )
        else:
            _camera_move(op, i, row)
        last = _layer_draw(op, row, comparison) if layers else row["next"]
        previous = row["current"]
    pairs = [("stamp", "input"), ("input", "draw"), ("input", "next"), ("stamp", "next")]
    if op in _TARGETS:
        pairs.append(("input", "picked"))
    stats = {f"{a}_to_{b}_ms": _stats([round(r[b] - r[a], 3) for r in rows]) for a, b in pairs}
    if comparison and op not in _TARGETS:
        stats["input_to_reference_ms"] = _stats([round(r["reference"]["draw"] - r["input"], 3) for r in rows])
    return stats, previous, last


def _mounts(mounts, first, last, *, close_cell=3):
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
            mount["cell"] == close_cell
            and mount["output"] == original["output"]
            and mount["hasView"]
            and mount["connected"]
            and not mount["sameView"]
            and not mount["sameModel"]
            and last <= mount["start"] <= mount.get("disposed", 0),
            "Unexpected controller lifetime",
        )


def _canvas_actions(folder, report, view, last, profile):
    targets = _TARGETS if profile == "interaction" else _LAYER_TARGETS
    _require(
        isinstance(report["actions"], dict) and report["actions"].keys() == _EVENTS.keys(), "Wrong canvas gestures"
    )
    if profile != "interaction":
        _require(
            all(0 < sum(r.values()) <= WEBGL_LIMIT for r in (report["scene"]["resources"], report["after"])),
            "Canvas WebGL budget",
        )
    groups = None
    for op in targets:
        witness = _read(folder / f"{op}-selection.json")
        axis = witness.pop("group_by_atom")
        _require(
            len(axis) == 1441
            and all(type(g) is int for g in axis)
            and set(axis) == set(range(302))
            and (groups is None or axis == groups),
            "Inconsistent group membership",
        )
        groups = axis
        _require(witness == dict(_selection(op, 101, groups, targets), view=view), f"Wrong kernel {op} selection")
    metrics = {}
    previous = report["scene"]["camera"]
    origin = [math.floor(n) for n in report["cold"]["bounds"][:2]]
    for op in _EVENTS:
        metrics[op], previous, last = _action(
            op, report["actions"][op], groups, previous, last, origin, profile=profile
        )
    return metrics, last, groups


def _studio_events(rows, witness, view, scene, after, last, extra):
    """Check the two overlapping regions against the kernel's source group column."""
    axis = witness["group_by_atom"]
    _require(
        len(axis) == 1441
        and all(type(group) is int for group in axis)
        and set(axis) == set(range(302))
        and all(axis.count(group) == 8 for group in range(3)),
        "Incomplete 181L hierarchy",
    )
    regions = []
    for start, tag in enumerate(("first", "second")):
        atoms = [i for i, group in enumerate(axis) if group in (start, start + 1)]
        _require(len(atoms) == 16, "Unexpected region size")
        regions.append(dict(tag=tag, indices=atoms, component=atoms, visible=["ball-and-stick"]))
    regions.extend(extra)
    _require(scene["regions"] == regions, "Wrong visible region or native component")
    _require(after == dict(scene, bytes=after["bytes"]), "Changed Studio scene")
    _require(
        witness == dict(group_by_atom=axis, view=view, level="group", groups=[1, 2], atoms=regions[1]["indices"]),
        "Wrong final kernel selection",
    )
    marks = [["MET 1", "Regions: first"], ["ASN 2", "Regions: first, second"], ["ILE 3", "Regions: second"]]
    cards = sorted([r["tag"], "false", "true"] for r in regions)
    _require(len(rows) > 0 and len(rows) % (2 * len(_STEPS)) == 0, "Incomplete Studio sequence")
    points = rows[0]["points"]
    _require(
        len(points) == 3
        and all(0 < x < 1440 and 0 < y < 1100 for x, y in points)
        and len({tuple(p) for p in points}) == 3,
        "Invalid System button centres",
    )
    for i, row in enumerate(rows):
        round_index, step = divmod(i, len(_STEPS))
        start, kind = round_index % 2, _STEPS[step]
        times = [row.get(stage) for stage in ("stamp", "down", "up", "ready", "next")]
        _require(
            row["kind"] == kind
            and row["start"] == start
            and row["active"] is True
            and not row.get("timeout")
            and type(row["frame"]) is int
            and row["frame"] == 0
            and all(type(t) in (int, float) and math.isfinite(t) for t in times)
            and last <= times[0]
            and times == sorted(times),
            f"Bad Studio event {i + 1}",
        )
        if kind == "system":
            _require(
                row["count"] == 302 and row["marks"] == marks and row["points"] == points,
                "Wrong hierarchy, drag targets or region marks",
            )
        elif kind == "regions":
            _require(sorted(row["cards"]) == cards, "Missing or disabled region")
        else:
            _require(
                row["preview"] == row["groups"] == [start, start + 1]
                and row["released"] is True
                and row["level"] == "group"
                and row["atoms"] == row["marked"] == regions[start]["indices"],
                f"Wrong region selection at event {i + 1}",
            )
        last = row["next"]
    _require(all(0 < r["bytes"] <= WEBGL_LIMIT for r in (scene, *rows, after)), "Studio WebGL budget")
    return last


def _studio_actions(rows, witness, view, scene, after, last, extra=()):
    last = _studio_events(rows, witness, view, scene, after, last, extra)
    periods = (
        ("stamp", "down"),
        ("down", "up"),
        ("up", "ready"),
        ("ready", "next"),
        ("up", "next"),
        ("down", "next"),
        ("stamp", "next"),
    )
    metrics = {
        kind: {f"{a}_to_{b}_ms": _stats([round(r[b] - r[a], 3) for r in rows[i :: len(_STEPS)]]) for a, b in periods}
        for i, kind in enumerate(_STEPS)
    }
    return metrics, last


def _launch(folder):
    command = _read(folder / "command-result.json")
    inputs = _read(folder / "baseline-inputs.json")
    source = _read(folder / "cold-python.json")
    report = _read(folder / "observations.json")
    cleanup = command["process_cleanup"]
    profile = command["profile"]
    _require(
        profile
        in (
            "interaction",
            "interaction-layers",
            "interaction-comparison",
            "studio-interaction",
            "studio-layers",
            "studio-comparison",
        )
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
    if profile != "interaction":
        # Older interaction receipts already recorded both versions.
        if source["pyunitwizard"] == source["pyunitwizard_metadata"] == "0.29.7":
            identity["pyunitwizard"] = source["pyunitwizard"]
        else:
            _check_unit_provider(source, "pyunitwizard", identity)
        _require(peaks["browser_rss"] <= BROWSER_LIMIT, "Interaction browser RSS budget")
        identity["profile"] = profile
    if profile.startswith("studio-"):
        witness = _read(folder / "region-selection.json")
        extra, identity["layers"] = receive_layers(folder, profile, source, witness["group_by_atom"], report, inputs)
        metrics, last = _studio_actions(
            report["actions"], witness, source["view"], scene, report["after"], cold["ms"]["hit"], extra
        )
        identity["regions"] = scene["regions"]
        identity["points"] = report["actions"][0]["points"]
    else:
        metrics, last, axis = _canvas_actions(folder, report, source["view"], cold["ms"]["hit"], profile)
        if profile != "interaction":
            _, identity["layers"] = receive_layers(folder, profile, source, axis, report, inputs)
    _mounts(report["mounts"], cold["ms"]["create"], last, close_cell=4 if profile.startswith("interaction-") else 3)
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
