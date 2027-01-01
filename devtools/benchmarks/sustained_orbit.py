"""Check native 181L camera draws during a sustained horizontal drag."""

from itertools import pairwise
from math import ceil, cos, dist, isfinite, sin
from statistics import median

import numpy as np


def _number(value):
    return type(value) in (int, float) and isfinite(value)


def _distribution(values):
    values = sorted(values)
    if not values or any(not isfinite(t) or t < 0 for t in values):
        raise ValueError("Invalid orbit timings")
    return {"median": round(median(values), 3), "p95": round(values[ceil(0.95 * len(values)) - 1], 3)}


def _matches(camera, initial, offset):
    # Mol* rotates both the eye vector and up around the screen vertical.
    # The saved 181L up vector is not perpendicular to its line of sight.
    if camera.keys() != initial.keys() or any(
        not isinstance(vector, list) or len(vector) != 3 or not all(map(_number, vector))
        for vector in (camera.get("position"), camera.get("up"), camera.get("target"))
    ):
        return False
    if dict(camera, position=initial["position"], up=initial["up"]) != initial:
        return False
    target = np.array(initial["target"])
    eye = np.array(initial["position"]) - target
    up = np.array(initial["up"])
    axis = np.cross(np.cross(up, eye), eye)
    norm = np.linalg.norm(axis)
    if not isfinite(norm) or norm <= 0:
        return False
    axis = axis / norm
    # Trackball rotateSpeed 5 and 480 CSS pixels at DPR 1.
    angle = offset / 48

    def rotate(v):
        return v * cos(angle) + np.cross(axis, v) * sin(angle) + axis * np.dot(axis, v) * (1 - cos(angle))

    return dist(camera["position"], target + rotate(eye)) < 1e-5 and dist(camera["up"], rotate(up)) < 1e-6


def summarize_orbit(report, initial):
    """Keep delivery, camera changes and drawing distinct from display presentation."""
    xs = [6 * (12 - abs(i % 24 - 12)) for i in range(121)]
    inputs, draws = report["inputs"], report["draws"]
    size = report["dpr"], report.get("width"), report["height"]
    if (
        not all(map(_number, size))
        or size != (1, 1488, 480)
        or report["commanded"] != xs
        or not all(map(_number, report["commanded"]))
    ):
        raise ValueError("Changed orbit sequence or viewport")
    if report["before"] != initial or not all(_matches(report[key], initial, 0) for key in ("before", "after")):
        raise ValueError("Orbit did not start and finish at the saved camera")
    if any(
        not all(_number(row[k]) for k in ("time", "stamp", "x", "y")) or not 0 <= row["stamp"] <= row["time"]
        for row in inputs
    ) or any(not _number(row["time"]) for row in draws):
        raise ValueError("Invalid orbit event coordinates or clock")
    points = [(row["x"], row["y"]) for row in inputs]
    requested = [(x, 0) for x in xs]
    if "sent" in report:
        # Chromium may combine pointer moves before delivery. Require an
        # ordered subsequence and both endpoints, keeping the counts separate.
        sent = report["sent"]
        if len(sent) != len(xs) - 1 or not all(_number(t) and t >= 0 for t in sent):
            raise ValueError("Incomplete orbit command clock")
        if any(a >= b for a, b in pairwise(sent)):
            raise ValueError("Nonmonotonic orbit command clock")
        remaining = iter(requested[1:-1])
        if (
            len(points) < 3
            or points[0] != requested[0]
            or points[-1] != requested[-1]
            or any(point not in remaining for point in points[1:-1])
        ):
            raise ValueError("Delivered orbit input does not follow the commanded path")
    elif points != requested:
        raise ValueError("Incomplete or misplaced serial orbit input")
    if len(draws) < 2 or draws[-1]["received"] != len(inputs):
        raise ValueError("No final orbit draw")
    last = 1
    delay = []
    for row in draws:
        count = row["received"]
        if type(count) is not int or not last < count <= len(inputs):
            raise ValueError("Invalid input index at draw")
        if inputs[count - 1]["x"] == inputs[last - 1]["x"]:
            raise ValueError("Repeated camera counted as a changed draw")
        if not _matches(row["camera"], initial, inputs[count - 1]["x"]):
            raise ValueError("Unexpected orbit camera")
        if count < len(inputs) and row["time"] > inputs[count]["time"]:
            raise ValueError("Draw preceded by a later input")
        delay.append(row["time"] - inputs[count - 1]["time"])
        last = count
    summary = {
        "commands": len(xs) - 1,
        "moves": len(inputs) - 1,
        "changed_draws": len(draws),
        "input_interval_ms": _distribution(b["time"] - a["time"] for a, b in pairwise(inputs)),
        "delivery_ms": _distribution(row["time"] - row["stamp"] for row in inputs[1:]),
        "draw_interval_ms": _distribution(b["time"] - a["time"] for a, b in pairwise(draws)),
        "latest_input_to_draw_ms": _distribution(delay),
    }
    if "sent" in report:
        summary["command_interval_ms"] = _distribution(b - a for a, b in pairwise(sent))
        summary["elapsed_to_last_command_ms"] = round(sent[-1], 3)
    return summary
