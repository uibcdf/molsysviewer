"""Recheck live Movie requests, matching draws and the 181L contact story offline."""

import json
import math
import re
import sys
from pathlib import Path
from statistics import median

from devtools.benchmarks.opening_baseline import BROWSER_LIMIT, WEBGL_LIMIT, _check_unit_provider, _read, _require

_SOURCE = "aa27b48aaa3a7e8e9db797232db574193473e461765ad24a573fbaf2c4553c2a"
_SEEKS = (1000, 1500, 2000, 2500, 2000, 1500)


def _frame(time):
    _require(0 <= time <= 3000, "Invalid Movie time")
    return 1 if 1500 <= time < 2000 else 2 if 2000 <= time < 2500 else 0


def _row(row, time, context, positions):
    frame = _frame(time)
    distance = context["distances_nm"][frame]
    status = "unevaluated" if frame == 2 else "evaluated"
    count = int(frame == 0)
    _require(
        row["active"] is True
        and 0 < row["request"] <= row["draw"]["at"] <= row["reply"] < math.inf
        and row["frame"] == row["plot"] == row["draw"]["frame"] == frame
        and 0 < row["bytes"] <= WEBGL_LIMIT,
        "Wrong Movie draw or frame",
    )
    _require(
        row["status"] == status and row["count"] == row["links"] == count,
        "Wrong contact coverage",
    )
    _require(
        row["readout"]
        == f"Structure {frame + 1} of 3; index {frame}; frame: {frame} · y: {distance}; H-A distance (nm)"
        and abs(row["distance"] - distance * 10) < 1e-4
        and abs(math.dist(*row["positions"]) - distance * 10) < 1e-4,
        "Wrong plotted or measured distance",
    )
    _require(
        all(math.dist(a, b) < 1e-5 for a, b in zip(row["positions"], positions[frame], strict=True)),
        "Wrong molecular coordinates",
    )


def _native(run, expected):
    actual = run["native"]
    sample = expected["sample"]
    result = expected["interaction"]
    interaction = actual["interaction"]
    _require(
        actual["frame"] == sample["structure_index"] == run["sample"]["structure_index"]
        and actual["plotIndex"] == str(actual["frame"])
        and abs(actual["measurementAngstrom"] - 10 * expected["measurement_nm"]) < 1e-4
        and all(
            math.dist(actual["camera"][axis], sample["camera"][axis]) < 1e-5 for axis in ("position", "target", "up")
        ),
        "Wrong native Movie sample",
    )
    _require(
        interaction["status"] == result["status"]
        and interaction["count"] == result["n_observations"]
        and interaction["observations"] == result["links"]
        and len(interaction["links"]) == len(result["links"]),
        "Wrong native contacts",
    )
    for link, reference in zip(interaction["links"], result["links"], strict=True):
        for key in ("start", "end"):
            _require(math.dist(link[key], [x * 10 for x in reference[key]]) < 1e-5, "Wrong contact endpoint")
    visible = {(v["domain"], v["tag"]): v["visible"] for v in sample["visibility"]}
    observed = run["sample"]
    _require(
        observed["camera"] == sample["camera"]
        and observed["appearance"] == sample["appearance"]
        and all(visible[v["domain"], v["tag"]] == v["visible"] for v in observed["visibility"]),
        "Wrong acknowledged Movie sample",
    )
    _require(
        interaction["visible"] == (visible["interaction", "contacts"] and bool(result["links"]))
        and actual["ligand"]["visible"] == visible["region", "ligand"]
        and actual["pocket"]["visible"] == visible["region", "pocket"]
        and actual["measurementVisible"] == visible["measurement", "candidate-distance"],
        "Wrong Movie visibility",
    )


def _preview(run, context, positions):
    rows = run["rows"]
    _require(bool(rows), "Missing Movie preview")
    times = [0, *(r["nextTime"] for r in rows[:-1])]
    for row, time in zip(rows, times, strict=True):
        _row(row, time, context, positions)
        _require(row["preview"] is True and row["nextFrame"] == _frame(row["nextTime"]), "Wrong preview clock")
    _require(times[-1] == run["sample"]["time_ms"], "Wrong final preview time")
    if run["action"] == "play":
        _require(times == sorted(times) and times[-1] == 3000, "Incomplete playback")
    return dict(times_ms=times, frames=[r["frame"] for r in rows], elapsed_ms=run["end"] - run["start"])


def _stats(values):
    ordered = sorted(values[2:])
    _require(len(ordered) == 100, "Need 100 steady seeks")
    return dict(first=values[:2], median=median(ordered), p95=ordered[94], maximum=ordered[-1])


def _launch(folder):
    command = _read(folder / "command-result.json")
    data = _read(folder / "movie-timing.json")
    metadata = data["metadata"]
    context, origin = metadata["context"], metadata["origin"]
    scene = data["scene"]
    _require(
        command["profile"] == "movie-timing"
        and command["state"] == "completed"
        and command["exit_code"] == command["browser_exit_code"] == 0
        and not command["process_cleanup"]["errors"]
        and not command["process_cleanup"]["survivors"]
        and command["browser_summary"]["movie_story_cases"] == 1
        and 0 < command["peak_bytes"]["browser_rss"] <= BROWSER_LIMIT,
        "Incomplete Movie launch",
    )
    _require(
        context["source"]["sha256"] == _SOURCE
        and context["source_structure_indices"] == [0, 0, 0]
        and context["hydrogen"] == 1547
        and context["acceptor"] == 2619
        and origin["runtime"] == scene["runtime"]
        and scene["viewport"] == [1440, 1100, 1]
        and scene["size"] == [1008, 480]
        and scene["samples"] == "temporal"
        and metadata["recipe"]["duration_ms"] == 3000,
        "Wrong Movie fixture",
    )
    (link,) = metadata["expected"]["1000"]["interaction"]["links"]
    first = [[v * 10 for v in link[key]] for key in ("start", "end")]
    positions = [first, [first[0], [first[1][0] + 100, *first[1][1:]]], first]
    runs = data["runs"]
    _require(
        len(runs) == 104 and data["settled"] == [runs[-1]["sample"]["structure_index"], True, 0], "Unsettled Movie"
    )
    result = {}
    timings = {"round_trip": [], "start_to_request": [], "request_to_draw": [], "draw_to_reply": [], "reply_to_end": []}
    previous = 0
    for i, run in enumerate(runs):
        rows = run["rows"]
        for row in rows:
            _require(previous <= run["start"] <= row["request"] <= row["reply"] <= run["end"] < math.inf, "Wrong order")
        _require(all(a["reply"] <= b["request"] for a, b in zip(rows, rows[1:])), "Overlapping Movie requests")
        previous = run["end"]
        time = run["sample"]["time_ms"]
        if i < 102:
            _require(run["action"] == "seek" and time == _SEEKS[i % 6] and len(rows) == 1, "Wrong seek")
            row = rows[0]
            _require(row["preview"] is False, "Unexpected preview")
            _row(row, time, context, positions)
            timings["round_trip"].append(run["end"] - run["start"])
            timings["start_to_request"].append(row["request"] - run["start"])
            timings["request_to_draw"].append(row["draw"]["at"] - row["request"])
            timings["draw_to_reply"].append(row["reply"] - row["draw"]["at"])
            timings["reply_to_end"].append(run["end"] - row["reply"])
        else:
            _require(run["action"] == ("play" if i == 102 else "pause"), "Wrong playback order")
            result[run["action"]] = _preview(run, context, positions)
        expected = (
            metadata["expected"][str(int(time))] if time in (0, 1000, 1500, 2000, 2500, 3000) else run["expected"]
        )
        _require(expected == run["expected"] and expected["sample"]["time_ms"] == time, "Wrong target")
        _native(run, expected)
    result["seeks_ms"] = {k: _stats([round(v, 3) for v in values]) for k, values in timings.items()}
    result["peaks"] = command["peak_bytes"]
    recipe = metadata["recipe"]
    (record,) = recipe["baseline"]["scene"]["sources"]["records"]
    source_id = record["source_id"]
    _require(re.fullmatch("[a-f0-9]{32}", source_id) and record["n_atoms"] == 2620, "Wrong Movie source")
    # The fixture assigns a fresh source ID at construction. Compare all
    # other fields, including the binding and both index maps, verbatim.
    record["source_id"] = "prepared-source"
    result["source_id"] = source_id
    identity = dict(
        scene=scene,
        context=context,
        recipe=recipe,
        modules=origin["module_sha256"],
        signatures=origin["analysis_signatures"],
        node=command["node_runtime"]["sha256"],
    )
    _check_unit_provider(origin, "pyunitwizard", identity)
    return identity, result


def verify(folders):
    _require(len(folders) == 3 and len({folder.resolve() for folder in folders}) == 3, "Need three fresh launches")
    launches = [_launch(folder) for folder in folders]
    identity = launches[0][0]
    _require(all(sample == identity for sample, _ in launches), "Different Movie inputs")
    _require(len({result["source_id"] for _, result in launches}) == 3, "Repeated source")
    _require(len({tuple(result["seeks_ms"]["round_trip"]["first"]) for _, result in launches}) == 3, "Repeated timing")
    return dict(identity=identity, launches=[result for _, result in launches])


if __name__ == "__main__":
    print(json.dumps(verify([Path(arg) for arg in sys.argv[1:]]), indent=2, allow_nan=False))
