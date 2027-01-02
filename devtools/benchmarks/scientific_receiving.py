"""Check live scientific operation timing against molecular and native evidence."""

import json
import math
import sys
from pathlib import Path
from statistics import median

from devtools.benchmarks.opening_baseline import BROWSER_LIMIT, _check_unit_provider, _read, _require

_STEPS = ("calculate", "attach", "show", "select", "query", "undo", "redo", "edit", "next")
_SOURCE = "dc4059415fd150416d6cfdfee797ed5b92077b8b95e2b5f8ea5aa0cd95acbd98"


def _contacts(source, calculated):
    rows = calculated["rows"]
    _require(
        [r["id"] for r in rows] == list(range(65))
        and [r["frame"] for r in rows] == [0] * 20 + [1] * 25 + [2] * 20
        and calculated["atom"] == rows[0]["roles"]["hydrogen"] == 7,
        "Wrong contact identity",
    )
    for row in rows:
        roles = row["roles"]
        xyz = source["xyz"][row["frame"]]
        _require(
            roles.keys() == {"hydrogen", "donor", "acceptor"}
            and all(type(i) is int and 0 <= i < 62 for i in roles.values())
            and math.dist(xyz[roles["hydrogen"]], xyz[roles["acceptor"]]) <= 0.4,
            "Wrong Buch geometry",
        )
    return rows


def _links(result, native, rows, xyz):
    frame = result["frame"]
    wanted = [] if result["op"] == "edit" else [r for r in rows if r["frame"] == frame]
    status = "unevaluated" if result["op"] == "edit" else "evaluated"
    _require(
        result["status"] == native["status"] == status
        and result["count"] == native["count"] == len(wanted)
        and native["visible"] is bool(wanted)
        and len(result["links"]) == len(native["links"]) == len(wanted),
        "Wrong contact coverage",
    )
    for row, link, rendered in zip(wanted, result["links"], native["links"], strict=True):
        roles = row["roles"]
        _require(
            {p["role"]: p["atom_indices"] for p in link["participants"]} == {k: [v] for k, v in roles.items()}
            and link["measure_units"]["distance"] == "nm",
            "Wrong participants or units",
        )
        for key, role in (("start", "hydrogen"), ("end", "acceptor")):
            position = xyz[roles[role]]
            _require(
                math.dist(link[key], position) < 1e-6 and math.dist(rendered[key], [v * 10 for v in position]) < 1e-4,
                "Wrong native contact endpoint",
            )


def _verify_steps(report):
    source = report["source"]
    rows = report["rows"]
    _require([r["result"]["op"] for r in rows] == list(_STEPS), "Incomplete operations")
    contacts = _contacts(source, rows[0]["result"])
    selected = [i for i, g in enumerate(source["groups"]) if g == source["groups"][7]]
    _require(selected == list(range(6, 16)), "Wrong group expansion")
    query = [
        r["id"]
        for frame in (2, 0)
        for r in contacts
        if r["frame"] == frame and any(i in selected for i in r["roles"].values())
    ]
    _require(rows[4]["result"]["ids"] == query, "Wrong nonconsecutive query")
    previous = 0
    clocks = {}
    for row in rows:
        result = row["result"]
        op = result["op"]
        (elapsed,) = result["timing"].values()
        _require(previous <= row["start"] <= row["end"] < math.inf and 0 < elapsed < math.inf, "Invalid timing")
        previous = row["end"]
        clocks[op] = dict(python_ms=elapsed, round_trip_ms=row["end"] - row["start"])
        if op in ("calculate", "query"):
            continue
        native = row["native"]
        (draw,) = native["captures"]
        frame = 2 if op == "next" else 0
        _require(
            native["active"] is True
            and result["frame"] == native["frame"] == draw["frame"] == frame
            and row["start"] <= draw["request"] <= draw["draw"] <= draw["reply"] <= row["end"],
            "Invalid capture",
        )
        clocks[op]["request_to_draw_ms"] = draw["draw"] - draw["request"]
        wanted = selected if op in ("select", "redo", "edit", "next") else []
        _require(native["marked"] == result["selected"] == wanted, "Wrong selection")
        _require(result["revision"] == (2 if op in ("edit", "next") else 1), "Wrong system revision")
        if op == "undo":
            _require(result["redo"] is True, "Missing redo")
        if op in ("edit", "next"):
            _require(not result["undo"] and not result["redo"], "Stale history")
        xyz = [p.copy() for p in source["xyz"][frame]]
        if op == "edit":
            xyz[7][0] += 1
        _require(
            len(native["xyz"]) == len(xyz) == 62
            and all(math.dist(a, [v * 10 for v in b]) < 1e-4 for a, b in zip(native["xyz"], xyz, strict=True)),
            "Wrong molecular edit",
        )
        if op != "attach":
            _links(result, native, contacts, xyz)
    return clocks


def _launch(folder):
    command = _read(folder / "command-result.json")
    report = _read(folder / "scientific-timing.json")
    source = report["source"]
    _require(
        command["profile"] == "scientific-timing"
        and command["state"] == "completed"
        and command["exit_code"] == command["browser_exit_code"] == 0
        and not command["process_cleanup"]["survivors"]
        and not command["process_cleanup"]["errors"]
        and 0 < command["peak_bytes"]["browser_rss"] <= BROWSER_LIMIT
        and report["closed"] is True,
        "Incomplete scientific launch",
    )
    _require(
        source["frames"] == [0, 8, 3]
        and source["time_ps"] == [10, 90, 40]
        and source["sha256"] == _SOURCE
        and len(source["xyz"]) == 3
        and len(source["groups"]) == 62
        and source["runtime"] == report["scene"]["runtime"]
        and report["scene"]["size"] == [1008, 480],
        "Wrong source",
    )
    identity = dict(
        scene=report["scene"],
        hashes=source["hashes"],
        xyz=source["xyz"],
        groups=source["groups"],
        contacts=report["rows"][0]["result"]["rows"],
        node=command["node_runtime"]["sha256"],
    )
    _check_unit_provider(source, "units", identity)
    return identity, _verify_steps(report)


def verify(folders):
    _require(len(folders) == len({p.resolve() for p in folders}) == 3, "Expected three launches")
    launches = [_launch(folder) for folder in folders]
    identity = launches[0][0]
    _require(all(item == identity for item, _ in launches), "Different scientific inputs")
    samples = [sample for _, sample in launches]
    medians = {op: {key: median(s[op][key] for s in samples) for key in samples[0][op]} for op in _STEPS}
    return dict(identity=identity, samples=samples, medians=medians)


if __name__ == "__main__":
    print(json.dumps(verify([Path(p) for p in sys.argv[1:]]), indent=2, allow_nan=False))
