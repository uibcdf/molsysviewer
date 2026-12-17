"""Attribute 181L section edits at the component, browser and WebGL boundaries."""

from bisect import bisect_left, bisect_right
from collections import defaultdict
from itertools import pairwise
from math import isfinite
from statistics import median


def _ordered(times, label):
    if not all(type(t) in (float, int) and isfinite(t) for t in times) or times != sorted(times):
        raise ValueError(f"Invalid {label} timing")


def _duration(event):
    return event["end"] - event["start"]


def _components(events, start, end):
    """Check the nesting before assigning time to any of the Mol* phases."""
    groups = defaultdict(list)
    for event in events:
        groups[event["key"]].append(event)
    clip, options, transaction, commit, focus = (
        groups[k] for k in ("_applyClipFromSections", "options", "dataTransaction", "commit", "updateBehavior")
    )
    params, reps = groups["updateReprParams"], groups["representation"]
    if any(len(g) != 1 for g in (clip, options, transaction, commit, focus)) or len(params) != 5:
        raise ValueError("Incomplete 181L component transaction")
    if [r["label"] for r in reps] != ["0-cartoon", *(f"{i}-ball-and-stick" for i in range(1, 5))]:
        raise ValueError("Wrong 181L representation sequence")
    clip, options, transaction, commit, focus = (g[0] for g in (clip, options, transaction, commit, focus))
    times = [start, clip["start"], options["start"]]
    times.extend(r[k] for r in params for k in ("start", "end"))
    times.extend((transaction["start"], commit["start"]))
    times.extend(r[k] for r in reps for k in ("start", "end"))
    times.extend((commit["end"], focus["start"], focus["end"]))
    times.extend(e["end"] for e in (transaction, options, clip))
    _ordered([*times, end], "component")
    return {
        "clip": _duration(clip),
        "options": _duration(options),
        "parameters": sum(map(_duration, params)),
        "transaction": _duration(transaction),
        "commit": _duration(commit),
        "cartoon": _duration(reps[0]),
        "ball_and_stick": sum(map(_duration, reps[1:])),
        "focus": _duration(focus),
    }


def _by_step(events):
    result = defaultdict(list)
    for event in events:
        result[event["step"]].append(event)
    return result


def section_costs(rows, trace, timeline):
    """Return one row per message, including the ten initial warm-up steps.

    Call after summarize_section_trace. Browser spans are in microseconds,
    anchored to the same page's performance clock. GC is nested in other
    events. Report its overlap separately, never as extra elapsed time.
    """
    anchors = timeline["anchors"]
    offsets = [m["ts"] / 1000 - m["at"] for m in anchors]
    _ordered([m["at"] for m in anchors], "anchor")
    _ordered([m["ts"] for m in anchors], "trace anchor")
    if len(offsets) != 4 or max(offsets) - min(offsets) > 0.25 or len({(m["pid"], m["tid"]) for m in anchors}) != 1:
        raise ValueError("Mismatched Chromium clock anchors")
    origin = median(offsets)
    spans = []
    for span in timeline["spans"]:
        if span["name"] in ("MajorGC", "MinorGC", "HandlePostMessage"):
            a = span["ts"] / 1000 - origin
            _ordered([0, span["dur"]], "browser span")
            spans.append((span, a, a + span["dur"] / 1000))
    groups = _by_step(trace["events"])
    costs = []
    for row, tick in zip(rows, trace["frames"][1:], strict=True):
        i, start, sent = row["i"], row["start"], row["sent"]
        durations = _components(groups[i], start, sent)
        gc = sum(max(0, min(sent, b) - max(start, a)) for s, a, b in spans if s["name"] in ("MajorGC", "MinorGC"))
        posts = [s for s, a, _ in spans if s["name"] == "HandlePostMessage" and start <= a < sent]
        costs.append(
            dict(
                step=i,
                elapsed=row["delta"],
                handler=sent - start,
                wait=tick["enter"] - sent,
                gpu=tick["ns"] / 1e6,
                gc_overlap=gc,
                post_message=len(posts),
                # Entire callback, possibly extending past the message. Never add this to handler time.
                post_off_cpu=sum(max(0, s["dur"] - s["tdur"]) for s in posts) / 1000,
                **durations,
            )
        )
    return costs


def section_waits(sections, sampling, *, cores):
    """Bracket draw intervals with complete cgroup reads from an independent CPU.

    CDP, Node and the sampler use Linux monotonic microseconds. The two
    round trips bound the browser marks on the host. Extend each interval
    by the clock tolerance before selecting the outer samples. An increment
    indicates possible overlap only, never time lost by the renderer.
    """
    if sampling["quota"] != "400000 100000" or sampling["cores"] != list(range(cores)):
        raise ValueError("Unexpected service quota or CPU affinity")
    if sampling["fields"] != [
        "before_us",
        "after_us",
        "usage_us",
        "periods",
        "throttled",
        "throttled_us",
        "pressure_us",
    ]:
        raise ValueError("Unknown service counters")
    samples = sampling["samples"]
    if not samples or any(len(row) != 7 or any(type(v) is not int or v < 0 for v in row) for row in samples):
        raise ValueError("Invalid service sample")
    _ordered([t for row in samples for t in row[:2]], "service reads")
    before, after, *counters = zip(*samples)
    if any(any(a > b for a, b in pairwise(column)) for column in counters):
        raise ValueError("Service counters went backwards")
    marks = sections["calibration"]
    if [m["key"] for m in marks] != ["msv-plane-clockBefore", "msv-plane-clockAfter"]:
        raise ValueError("Missing clock calibration")
    anchors = sections["timeline"]["anchors"]
    _ordered(
        [
            after[0],
            marks[0]["before"],
            marks[0]["ts"],
            marks[0]["after"],
            *(m["ts"] for m in anchors),
            marks[1]["before"],
            marks[1]["ts"],
            marks[1]["after"],
            before[-1],
        ],
        "host clock",
    )
    offsets = [m["ts"] - 1000 * m["at"] for m in anchors]
    offsets.extend(m["ts"] - 1000 * m["pageTime"] for m in marks)
    tolerance = 250
    if len(anchors) != 4 or not all(map(isfinite, offsets)) or max(offsets) - min(offsets) > tolerance:
        raise ValueError("Mismatched page and host clocks")
    origin = median(offsets)
    result = {}
    for name, start, end in (("one", anchors[0], anchors[1]), ("pair", anchors[2], anchors[3])):
        frames = sections["observations"][name]["frames"]
        _ordered([start["at"], *(f["at"] for f in frames), end["at"]], "draw window")
        intervals = []
        for previous, current in pairwise(frames):
            lo = bisect_right(after, origin + previous["at"] * 1000 - tolerance) - 1
            hi = bisect_left(before, origin + current["at"] * 1000 + tolerance)
            if lo < 0 or hi >= len(samples):
                raise ValueError("Uncovered draw interval")
            intervals.append(
                {
                    "step": current["step"],
                    "prior_busy": current["prior"] == 0x911B,  # WebGL TIMEOUT_EXPIRED
                    "prior_gpu_ms": previous["ns"] / 1e6,
                    "throttled_periods": samples[hi][4] - samples[lo][4],
                    "max_gap_us": max(after[i + 1] - before[i] for i in range(lo, hi)),
                }
            )
        result[name] = intervals
    return result


def _matches(actual, expected):
    return len(actual) == len(expected) and all(abs(a - e) < 1e-5 for a, e in zip(actual, expected))


def _check_pacing(inputs, pace):
    sent = pace["sent"]
    _ordered(sent, "paced dispatch")
    if len(sent) != 60 or not 3 <= len(inputs) <= 62:
        raise ValueError("Expected 60 scheduled mouse moves")
    # Chromium can combine consecutive moves before delivering them.
    dx = [e["x"] - pace["x"] for e in inputs]
    if dx[0] != 0 or dx[-2:] != [60, 60] or dx[:-1] != sorted(set(dx[:-1])):
        raise ValueError("Incorrect paced displacement")
    for event, x in zip(inputs, dx):
        if x != int(x) or event["y"] - pace["y"] != x / 2:
            raise ValueError("Off-path pointer event")
        _ordered([event["stamp"], event["at"]], "browser dispatch")
    return [t - (pace["start"] + i * 1000 / 60) for i, t in enumerate(sent)]


def section_drag(pointer, drag, cut, second, pace=None):
    """Match each trusted move to its first temporal pass carrying the requested positions."""
    inputs = pointer["inputs"]
    count = 12 if pace is None else len(inputs) - 2
    if [e["kind"] for e in inputs] != ["pointerdown", *(["pointermove"] * count), "pointerup"]:
        raise ValueError("Incomplete 181L drag")
    notes = pointer["notifications"]
    if [n["kind"] for n in notes] != [
        "scene_history_coalescing_begin",
        *(["section_moved"] * count),
        "scene_history_coalescing_end",
    ]:
        raise ValueError("Wrong drag history")
    steps = list(range(count + 2))
    if [e["step"] for e in inputs] != steps or [n["step"] for n in notes] != steps:
        raise ValueError("Unmatched drag events")
    _ordered([t for e, n in zip(inputs, notes) for t in (e["at"], n["at"])] + [pointer["checked"]], "pointer")
    groups = _by_step(pointer["events"])
    moves = [_components(groups[i], inputs[i]["at"], inputs[i + 1]["at"]) for i in range(1, count + 1)]
    release = inputs[-1]["at"]
    discs = [e for e in pointer["events"] if e["key"] == "_updateSectionGizmos"]
    if len(discs) != 1 or discs[0]["step"] != count + 1:
        raise ValueError("Expected one editing disc update on release")
    _ordered([release, discs[0]["start"], discs[0]["end"], pointer["checked"]], "release")
    fixed, moving = ([], cut) if drag["name"] == "one" else (cut["point"], second)
    positions = [[x * 10 for x in fixed + p] for p in [moving["point"], *drag["points"]]]
    if len(positions) != count + 1 or not _matches(sum(pointer["centers"], []), positions[-1]):
        raise ValueError("Editing discs did not reach the final cut")
    result = dict(
        clip_ms=[r["clip"] for r in moves], discs_ms=_duration(discs[0]), release_ms=pointer["checked"] - release
    )
    if "passes" not in pointer:
        return result
    first = {}
    undrawn = []
    drawn = {event["step"] for event in pointer["draws"]}
    last = 0
    for frame in pointer["passes"]:
        if not -1 <= frame["step"] <= count + 1:
            raise ValueError("Unknown pointer step")
        if frame["step"] < 1:
            continue
        sent = frame["submitted"]
        # Ten uploads can include repeated materials. A render item can
        # retain an older array no longer reachable from the live visuals.
        if len(sent) != 10 or len({r["object"] for r in sent} - {None}) < 6:
            raise ValueError("Incomplete WebGL pass")
        values = sent[0]["positions"]
        if any(not _matches(r["positions"], values) for r in sent):
            raise ValueError("Mixed structural planes in one pass")
        if not _matches(values, positions[last]):
            last += 1
            # At fixed input rate several positions can arrive between
            # draws. Keep each such edit visible in the report, without
            # assigning it the latency of a different position.
            while pace is not None and last < min(frame["step"], count) and not _matches(values, positions[last]):
                if last in drawn:
                    raise ValueError("Missing WebGL position with a recorded draw")
                undrawn.append(last)
                last += 1
            if last > count or last > frame["step"] or not _matches(values, positions[last]):
                raise ValueError("Missing or out-of-order WebGL plane")
            first[last] = frame
    if last != count:
        raise ValueError("Incomplete WebGL drag")
    _ordered([f["at"] for f in first.values()] + [pointer["checked"]], "WebGL")
    delays = []
    for i, frame in first.items():
        _ordered([inputs[frame["step"]]["at"], frame["at"]], "pass")
        delays.append(frame["at"] - inputs[i]["at"])
    if pace is not None:
        result["undrawn"] = undrawn
        result["schedule_error_ms"] = _check_pacing(inputs, pace)
        result["event_to_pass_ms"] = [f["at"] - inputs[i]["stamp"] for i, f in first.items()]
    return dict(**result, first_pass_ms=delays, late=sum(f["step"] > i for i, f in first.items()))
