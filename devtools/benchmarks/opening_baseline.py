"""Reduce three independent HP35 launches per size and 30 cold 181L switches."""

from __future__ import annotations

import argparse
import json
from hashlib import sha256
from itertools import pairwise
from math import ceil, isfinite
from pathlib import Path
from statistics import median

from packaging.version import Version

SIZES = {"large": 104_856, "xlarge": 314_568}
SWITCHES = 30
WEBGL_LIMIT = 1_171_167_496
BROWSER_LIMIT = 2_802_560 * 1024
COLD_LIMIT_MS = 7732.12
REQUIRED_MODULES = {
    "molsysmt",
    "molsysmt._rust",
    "pyunitwizard",
    "molsysviewer",
    "molsysviewer.widget",
    "molsysviewer.session",
    "molsysviewer.viewer.core",
    "molsysviewer.viewer.collection",
    "molsysviewer.viewer.collection_presentation",
}


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _check_unit_provider(record, key, identity):
    """Replay the original 0.29.7 receipts and verify both versions for new runs."""
    units = record[key]
    if units == "0.29.7" and "pyunitwizard_metadata" not in record:
        return
    _require(
        "pyunitwizard_metadata" in record
        and Version(record["pyunitwizard_metadata"]) == Version(units) >= Version("0.29.8"),
        "Unverified kernel PyUnitWizard",
    )
    identity["pyunitwizard"] = units


def _read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _one(events, name):
    matches = [e for e in events if e["event"] == name]
    _require(len(matches) == 1, f"Expected one {name}, found {len(matches)}")
    return matches[0]


def _identity_ms(kernel):
    """Count complete, disjoint identity checks nested inside the session load."""
    events = [e for e in kernel if e["event"] in {"identity_start", "identity_end"}]
    _require(
        events
        and [e["event"] for e in events] == ["identity_start", "identity_end"] * (len(events) // 2)
        and _one(kernel, "session_load_start")["ms"] <= events[0]["ms"] <= events[-1]["ms"]
        <= _one(kernel, "session_load_end")["ms"],
        "Invalid session identity intervals",
    )
    return sum(b["ms"] - a["ms"] for a, b in zip(events[::2], events[1::2], strict=True))


def phase_times(kernel, browser, expected_bytes):
    """Use monotonic time per process and same-host epoch time across processes."""
    sent = [e["bytes"] for e in kernel if e["event"] == "structure_data_chunk_send"]
    received = [e for e in browser if e["event"] == "structure_data_chunk_received"]
    _require(sent and all(n > 0 for n in sent) and sum(sent) == expected_bytes, "Unexpected structure byte count")
    _require(sent == [e["bytes"] for e in received], "Transfer chunks disagree")
    sent_at = _one(kernel, "structure_data_begin_send")
    metadata = _one(browser, "structure_data_begin_received")
    for events in (kernel, browser):
        stamps = [e["ms"] for e in events]
        _require(all(isfinite(t) for t in stamps) and stamps == sorted(stamps), "Out-of-order events")
    load = _one(kernel, "session_load_start")
    loaded = _one(kernel, "session_load_end")
    h5_start = _one(kernel, "h5msm_start")
    h5_end = _one(kernel, "h5msm_end")
    display = _one(kernel, "display")
    serialize = _one(kernel, "serialize_start")
    serialized = _one(kernel, "serialize_end")
    dispatch = _one(browser, "cell_dispatch")
    native = _one(browser, "native_load_start")
    applied = _one(browser, "native_load_end")
    draw = _one(browser, "first_confirmed_draw")
    pick = _one(browser, "pick_start")
    hit = _one(browser, "pick_confirmed")
    _require(
        load["ms"]
        <= h5_start["ms"]
        < h5_end["ms"]
        <= loaded["ms"]
        <= display["ms"]
        <= serialize["ms"]
        < serialized["ms"]
        <= sent_at["ms"]
        <= next(e["ms"] for e in kernel if e["event"] == "structure_data_chunk_send")
        and dispatch["ms"]
        <= metadata["ms"]
        <= received[0]["ms"]
        <= received[-1]["ms"]
        <= native["ms"]
        < applied["ms"]
        <= draw["ms"]
        <= pick["ms"]
        <= hit["ms"],
        "Inconsistent load, serialization, transfer, draw or pick order",
    )
    phases = {
        "setup": load["epoch_ms"] - dispatch["epoch_ms"],
        "load": loaded["ms"] - load["ms"],
        "h5msm": h5_end["ms"] - h5_start["ms"],
        "loaded_to_display": display["ms"] - loaded["ms"],
        "display_to_serializer": serialize["ms"] - display["ms"],
        "serialize": serialized["ms"] - serialize["ms"],
        "send_to_receive": received[-1]["epoch_ms"] - sent_at["epoch_ms"],
        "metadata": metadata["epoch_ms"] - sent_at["epoch_ms"],
        "native": applied["ms"] - native["ms"],
        "apply_to_draw": draw["ms"] - applied["ms"],
        "draw": draw["ms"] - dispatch["ms"],
        "draw_to_pick": hit["ms"] - draw["ms"],
        "probe": hit["ms"] - pick["ms"],
        "pick": hit["ms"] - dispatch["ms"],
    }
    if sent_at.get("topology", 1) == 2:
        ack = _one(browser, "structure_data_begin_ack")
        _require(sent_at["bytes"] > 0 and sent_at["bytes"] == metadata["bytes"], "Topology byte count differs")
        _require(metadata["ms"] <= ack["ms"] <= received[0]["ms"], "Invalid topology acknowledgement")
        phases["begin_to_ack"] = ack["ms"] - metadata["ms"]
        for step in ("project", "encode"):
            start = _one(kernel, step + "_start")["ms"]
            end = _one(kernel, step + "_end")["ms"]
            _require(serialize["ms"] <= start < end <= serialized["ms"], "Invalid topology subphase")
            phases[step] = end - start
        _require(_one(kernel, "project_end")["ms"] <= _one(kernel, "encode_start")["ms"], "Overlap")
        phases["identities"] = _identity_ms(kernel)
    _require(all(isfinite(v) and v >= 0 for v in phases.values()), "Invalid timing or unsynchronised clocks")
    _require(phases["metadata"] <= phases["send_to_receive"] and phases["h5msm"] <= phases["load"], "Invalid subphase")
    return {k: round(v, 3) for k, v in phases.items()}


def _check_framing(events, scene, fixed):
    """Require the native molecular fit before a queued scene can replace it."""
    start = _one(events, "native_load_start")["ms"]
    end = _one(events, "native_load_end")["ms"]
    fits = [event for event in events if event["event"] == "camera_change" and event.get("radius", 0) > 0]
    disc = _one(events, "section_disc")
    _require(
        len(fits) == 1
        and start <= fits[0]["ms"] <= end <= disc["ms"]
        and fits[0]["radius"] == disc["camera"] == scene["camera"]["radius"]
        and scene["camera"]["target"] == fits[0]["target"]
        and fixed["discRadius"] == scene["discRadius"] == disc["radius"] == max(15, 0.3 * disc["camera"])
        and fixed["lastDraw"] > scene["lastDraw"],
        "Unresolved molecular fit or inconsistent section radius",
    )


def _opening(report, folder, size, runtime):
    opened = report["open"]
    trace = opened["trace"]
    native = opened["native"]
    viewer = opened["viewerId"]
    scene = report["scene"]
    timing = report["timing"]
    _require(
        not report["page_errors"]
        and timing["closed"]
        and report["remaining"] == 0
        and timing["runtime"] == scene["runtime"] == runtime,
        "Inconsistent runtime or incomplete disposal",
    )
    _require(
        trace["draw"] == native
        and native["viewer_id"] == viewer
        and native["atom_count"] == SIZES[size]
        and native["ready_frame"] == native["frame"] == 0
        and native["selection"] == [5, 15]
        and native["sections"] == ["hp35-sweep"]
        and len(native["planes"]) == (24 if size == "large" else 72)
        and opened["pick"]["kind"] == "element-loci"
        and isinstance(opened["pick"]["inTransition"], bool)
        and 0 < opened["pick"]["attempts"] <= 256
        and len(native["coordinates"]) == 4
        and scene["objects"] > 0
        and sum(scene["resources"].values()) > 0,
        "Native identity, scene or molecular pick mismatch",
    )
    _check_framing(trace["events"], scene, report["fixed"])
    for name, snapshot in (("canvas.png", scene), ("fixed.png", report["fixed"])):
        _require(sha256((folder / name).read_bytes()).hexdigest() == snapshot["png"], f"{name} digest mismatch")
    # Ten structures, float32 XYZ coordinates and three 3-vector box axes.
    nbytes = 10 * (3 * SIZES[size] + 9) * 4
    return {
        "ms": phase_times(timing["python"][viewer], trace["events"], nbytes),
        "structure_bytes": nbytes,
        "peak_kernel_rss": timing["kernel_peak_rss"],
        "closed_heap": report["memory"]["closed"]["page_heap_used_bytes"],
        "objects": scene["objects"],
        "webgl_bytes": sum(scene["resources"].values()),
        "pick_attempts": opened["pick"]["attempts"],
        "pick_during_transition": opened["pick"]["inTransition"],
    }


def cold_switches(report, browser_rss):
    rows = report["draws"]
    _require(len(rows) == SWITCHES and report["retained"] == 0, "Missing switches or retained controllers")
    for i, row in enumerate(rows):
        _require(
            row["name"] == ("A" if i % 2 else "B")
            and row["controllers"] == i + 2
            and len(row["staged"]) == 2
            and min(row["staged"]) > 0
            and sum(row["staged"]) == row["bytes"]
            and isfinite(row["ms"])
            and row["ms"] > 0,
            f"Invalid cold switch {i + 1}",
        )
    times = sorted(r["ms"] for r in rows)
    webgl = max(r["bytes"] for r in rows)
    p95 = times[ceil(0.95 * len(times)) - 1]
    return {
        "ms": [round(r["ms"], 3) for r in rows],
        "median_ms": round(median(times), 3),
        "p95_ms": round(p95, 3),
        "maximum_ms": round(times[-1], 3),
        "target_met": p95 < 1000,
        "within_budget": times[-1] <= COLD_LIMIT_MS and webgl <= WEBGL_LIMIT and 0 < browser_rss <= BROWSER_LIMIT,
        "peak_kernel_rss": report["kernel"]["peak_rss"],
        "closed_heap": report["heap"]["closed"],
        "webgl_bytes": webgl,
    }


_TAB_TIMELINE = (
    "click",
    "start",
    "created",
    "load",
    "loaded",
    "wait",
    "drawn",
    "active",
    "dispose",
    "disposed",
    "sampled",
)


def tab_intervals(rows):
    """Split each verified switch using only the page's monotonic clock."""
    identities = {}
    previous = -1
    for i, row in enumerate(rows):
        trace = row.get("trace") or {}
        host = trace.get("host")
        _require(
            isinstance(host, str)
            and host
            and host == trace.get("target") == identities.setdefault(row["name"], host)
            and len(set(identities.values())) == len(identities)
            and trace.get("serial") == row["controllers"] == i + 2
            and trace.get("retired") == i + 1,
            f"Unexpected tab or controller at switch {i + 1}",
        )
        stamps = [trace.get(name) for name in _TAB_TIMELINE]
        _require(
            all(type(value) in (int, float) and isfinite(value) for value in stamps)
            and previous <= stamps[0]
            and stamps == sorted(stamps),
            f"Incomplete or unordered stages at switch {i + 1}",
        )
        previous = stamps[-1]
        intervals = {
            **{f"{a}_to_{b}": round(trace[b] - trace[a], 3) for a, b in pairwise(_TAB_TIMELINE)},
            "click_to_active": round(trace["active"] - trace["click"], 3),
        }
        if "received" in trace:
            received = trace["received"]
            _require(
                type(received) in (float, int) and trace["created"] <= received <= trace["wait"],
                f"Invalid draw request at switch {i + 1}",
            )
            # A request may arrive while the earlier scene prefix is still loading.
            intervals["loaded_to_received"] = round(received - trace["loaded"], 3)
            intervals["received_to_wait"] = round(trace["wait"] - received, 3)
        yield intervals


def _tab_gpu(folder, report):
    """Validate the same active canvas and GPU process at the end of the tab series."""
    route = report.get("vulkanRoute")
    _require(
        (folder / "tab-health.json").is_file()
        and (folder / "contexts.json").is_file()
        and not (folder / "tab-failure.json").exists(),
        "Incomplete Vulkan tab observation",
    )
    health = _read(folder / "tab-health.json")
    events = _read(folder / "contexts.json")
    _require(
        route in ("compositor", "angle") and health["route"] == route and health["stage"] == "complete",
        "Incomplete Vulkan tab observation",
    )
    _require(
        len(health["initial"]) == 1
        and type(health["initial"][0]) is int
        and health["initial"][0] > 0
        and health["initial"] == health["final"],
        "Missing or restarted GPU process",
    )
    surface = health["surface"]
    target = report["draws"][-1]["trace"]["target"]
    _require(
        surface["controllers"] == SWITCHES + 1
        and surface["selected"] == surface["active"] == target
        and len(surface["canvases"]) == 1,
        "Unexpected active tab",
    )
    canvas = surface["canvases"][0]
    _require(
        canvas["controller"] == canvas["view"] == target and canvas["lost"] is False,
        "Lost or misassigned tab canvas",
    )
    _require(
        surface["events"] == events
        and not any(e["type"] == "webglcontextlost" and (e["active"] or e["attached"]) for e in events),
        "Inconsistent context events or loss on an attached canvas",
    )
    return route


def _launch(folder: Path, *, tabs, stages=False, gpu_stages=False):
    cmd = _read(folder / "command-result.json")
    inputs = _read(folder / "baseline-inputs.json")
    report = _read(folder / "observations.json")
    profile = "collection-stages" if stages else "collection-budget" if tabs else "scale-baseline"
    if gpu_stages:
        profile = "collection-gpu-stages"
    _require(cmd["profile"] == profile, "Wrong receiving profile")
    _require(REQUIRED_MODULES <= inputs["modules"].keys(), "Missing module identity")
    cleanup = cmd["process_cleanup"]
    _require(
        cmd["state"] == "completed"
        and cmd["exit_code"] == cmd["browser_exit_code"] == 0
        and not cleanup["survivors"]
        and not cleanup["errors"]
        and report["outcome"] == ("diagnostic" if stages else "passed"),
        f"{folder.name} failed or leaked processes",
    )
    renderer = report["renderer"] if tabs else report["open"]["native"]["renderer"]
    software = any(name in renderer.lower() for name in ("llvmpipe", "swiftshader"))
    if stages and not gpu_stages:
        _require(tabs and software, "Expected a software renderer")
    else:
        _require(not software and "RTX 2080 Ti" in renderer and "NVIDIA" in renderer, "Unexpected renderer")
        if gpu_stages:
            _require("Vulkan" in renderer, "Expected the Vulkan renderer")
    identity = {
        "node": cmd["node_runtime"]["sha256"],
        "chrome": report["chrome"],
        "renderer": renderer,
        "runtime": inputs["runtime"],
        "modules": {k: v[1] for k, v in inputs["modules"].items()},
    }
    if "desktop" in report:
        desktop = report["desktop"]
        _require(
            isinstance(desktop, dict) and desktop.get("state") == "visible"
            and all(type(desktop.get(k)) is int and desktop[k] > 0
                    for k in ("width", "height", "outerWidth", "outerHeight"))
            and desktop.get("dpr") == 1 and "Vulkan" in renderer and not software,
            "Invalid Vulkan desktop observation",
        )
        identity["desktop"] = desktop
    if not tabs and "vulkanRoute" in report:
        route = report["vulkanRoute"]
        _require(route in ("compositor", "angle") and "Vulkan" in renderer, "Invalid HP35 Vulkan route")
        identity["vulkan_route"] = route
    if gpu_stages and (
        "vulkanRoute" in report or (folder / "tab-health.json").exists() or (folder / "tab-failure.json").exists()
    ):
        identity["vulkan_route"] = _tab_gpu(folder, report)
    peaks = cmd["peak_bytes"]
    _require(all(peaks[k] > 0 for k in ("samples", "process_rss", "browser_rss", "tree_rss")), "Missing RSS samples")
    viewport = report["viewport"]
    if tabs:
        _require(
            viewport == {"width": 1920, "height": 1080} and report["kernel"]["runtime"] == inputs["runtime"],
            "Inconsistent tab window or runtime",
        )
    return identity, peaks, report


def _preparation(kernel, version, cached):
    rows = kernel["preparation"]
    _require(len(rows) == SWITCHES + 1, "Expected the initial view and every switch")
    calls = ["serialize_static_molsys_payload"] if version == 1 else ["project_topology", "encode_topology"]
    digest = rows[0]["sha256"]
    _require(len(digest) == 64 and all(c in "0123456789abcdef" for c in digest), "Invalid packet identity")
    for i, row in enumerate(rows):
        _require(
            row["view"] == ("B" if i % 2 else "A")
            and row["version"] == version
            and row["sha256"] == digest
            and row["calls"] == ([] if cached and i >= 2 else calls)
            and isfinite(row["ms"])
            and row["ms"] > 0,
            f"Unexpected topology preparation {i}",
        )
    before, after = kernel["before_close"], kernel["after_close"]
    if cached:
        _require(
            0 < before["bytes"] <= 64 * 1024**2
            and before == dict(entries=2, bytes=before["bytes"], hits=SWITCHES - 1, misses=2, evictions=0, oversized=0)
            and after == dict(before, entries=0, bytes=0),
            "Unexpected topology residency or retention",
        )
    else:
        _require(before is None and after is None, "Cache active on the control")
    return {
        "sha256": digest,
        "first_ms": [round(row["ms"], 3) for row in rows[:2]],
        "repeat_median_ms": round(median(row["ms"] for row in rows[2:]), 3),
        "bytes": before["bytes"] if cached else 0,
    }


def tab_work_intervals(row):
    """Partition the ordered scene prefix, excluding nested handler timings."""
    trace = row["trace"]
    prefix = trace.get("prefix")
    _require(isinstance(prefix, list) and prefix, "Missing scene operations")
    cursor = trace["loaded"]
    gaps = 0
    operations = {}
    for entry in prefix:
        op, start, end = entry.get("op"), entry.get("start"), entry.get("end")
        _require(
            isinstance(op, str)
            and op
            and type(start) in (int, float)
            and type(end) in (int, float)
            and cursor <= start <= end <= trace["wait"],
            "Invalid scene operation order",
        )
        gaps += start - cursor
        operations[op] = operations.get(op, 0) + end - start
        cursor = end
    gaps += trace["wait"] - cursor
    return {
        "click_to_drawn": trace["drawn"] - trace["click"],
        "click_to_sampled": trace["sampled"] - trace["click"],
        "prefix_gaps": gaps,
        "prefix_work": sum(operations.values()),
        **{f"op:{key}": value for key, value in operations.items()},
    }


def tab_activation_costs(rows):
    """Partition click to activation, distinguishing scene work after the draw request."""
    for row, intervals in zip(rows, tab_intervals(rows), strict=True):
        trace = row["trace"]
        _require("received" in trace, "Missing draw request for activation analysis")
        work = tab_work_intervals(row)
        operations = {"sections": "set_sections", "pocket": "add_pocket_surface"}
        costs = {
            "before_load": trace["load"] - trace["click"],
            "native_load": trace["loaded"] - trace["load"],
            "gaps": work["prefix_gaps"],
            "draw": trace["drawn"] - trace["wait"],
            "activation": trace["active"] - trace["drawn"],
        }
        for name, op in operations.items():
            costs[name] = work.get(f"op:{op}", 0)
        costs["other_handlers"] = work["prefix_work"] - costs["sections"] - costs["pocket"]
        _require(abs(sum(costs.values()) - intervals["click_to_active"]) <= 0.001, "Incomplete activation")
        # An early request can arrive while loading or inside a handler.
        # Measure the overlap with the queue, not a predicted speedup.
        after_request = {
            name: sum(
                max(0, entry["end"] - max(entry["start"], trace["received"]))
                for entry in trace["prefix"]
                if entry["op"] == op
            )
            for name, op in operations.items()
        }
        yield {
            **costs,
            "click_to_active": intervals["click_to_active"],
            "sections_after_request": after_request["sections"],
            "pocket_after_request": after_request["pocket"],
            "retirement": trace["disposed"] - trace["dispose"],
        }


def _summarize_intervals(samples):
    timings = {}
    for field in samples[0]:
        series = sorted(sample[field] for sample in samples)
        timings[field] = {"median": round(median(series), 3), "p95": round(series[ceil(0.95 * SWITCHES) - 1], 3)}
    return timings


def summarize_stages(root: Path, *, gpu=False, work=False, activation=False):
    """Validate all 30 cold switches against the requested diagnostic renderer."""
    identity, peaks, report = _launch(root, tabs=True, stages=True, gpu_stages=gpu)
    preparation = _preparation(report["kernel"], 1, False)
    switches = cold_switches(report, peaks["browser_rss"])
    _require(switches["webgl_bytes"] <= WEBGL_LIMIT, "WebGL allocation exceeded the stop limit")
    samples = list(tab_intervals(report["draws"]))
    _require(all(sample.keys() == samples[0].keys() for sample in samples), "Incomplete draw request trace")
    result = {
        "identity": identity,
        "peaks": peaks,
        "preparation": preparation,
        "switches": {k: v for k, v in switches.items() if k not in ("target_met", "within_budget")},
        "intervals_ms": _summarize_intervals(samples),
    }
    if activation:
        result["activation_ms"] = _summarize_intervals(list(tab_activation_costs(report["draws"])))
    if work:
        intervals = [tab_work_intervals(row) for row in report["draws"]]
        # Some operations run only on the first mount. Count their absence as zero.
        keys = sorted({key for sample in intervals for key in sample})
        result["work_ms"] = _summarize_intervals([{k: sample.get(k, 0) for k in keys} for sample in intervals])
    if (root / "orbit.json").exists():
        from devtools.benchmarks.sustained_orbit import summarize_orbit

        orbit = _read(root / "orbit.json")
        _require(orbit["viewer"] == report["draws"][-1]["trace"]["target"], "Orbit belongs to a different view")
        result["orbit"] = summarize_orbit(orbit, report["witnesses"]["A"]["camera"])
        # A short but correct drag is useful for diagnosis. It cannot establish the p95 target.
        result["orbit_intervals"] = {
            "count": len(orbit["draws"]) - 1,
            "enough_for_comparison": len(orbit["draws"]) - 1 >= 100,
        }
    return result


def summarize_reuse(root: Path):
    """Compare the four 181L notebook runs before interpreting their timings."""
    cache_module = "molsysviewer.transport._topology_cache"
    result = {}
    for version in (1, 2):
        packet = None
        for cached in (False, True):
            name = f"v{version}" + ("-cache" if cached else "")
            identity, peaks, report = _launch(root / name, tabs=True)
            for module in ("array_native_molsys", "_typed_topology", "_static_topology"):
                _require(f"molsysviewer.loaders.{module}" in identity["modules"], "Missing encoder identity")
            cache = identity["modules"].pop(cache_module, None)
            _require(bool(cache) == cached, "Unexpected topology cache module")
            if cached:
                _require(result.setdefault("cache_module", cache) == cache, "Different cache source")
            _require(result.setdefault("identity", identity) == identity, "Different launch inputs")
            witnesses = report["witnesses"]
            sites = witnesses["A"]["sites"]
            _require(
                len(sites) == 4
                and all(len(r) == 3 and all(isfinite(x) for x in r) for r in sites)
                and witnesses["B"]["sites"] == sites
                and all(witnesses[key]["camera"]["position"] for key in ("A", "B"))
                and result.setdefault("witnesses", witnesses) == witnesses,
                "Different camera or coordinates",
            )
            preparation = _preparation(report["kernel"], version, cached)
            if packet is not None:
                _require(preparation["sha256"] == packet, "Cache changed the molecular packet")
            packet = preparation["sha256"]
            switches = cold_switches(report, peaks["browser_rss"])
            result[name] = dict(switches, preparation=preparation, peaks=peaks)
    return result


def _hp35_gpu(report, *, required):
    """Verify browser process continuity without upgrading pre-observer receipts."""
    if "gpu_processes" not in report and not required:
        return
    samples = report.get("gpu_processes")
    pid = report.get("gpu_pid")
    _require(
        isinstance(samples, dict) and set(samples) == {"startup", "picked", "closed"}
        and type(pid) is int and pid > 0,
        "Incomplete HP35 GPU process evidence",
    )
    for stage, processes in samples.items():
        _require(
            isinstance(processes, list) and len(processes) == 1
            and type(processes[0]) is int and processes[0] == pid,
            f"Missing or restarted HP35 GPU process at {stage}",
        )


def _hp35_pick(report):
    """Match the native hit across launches without using renderer-local object IDs."""
    pick = report["open"]["pick"]
    hit = pick["id"]
    signature = (pick["model"], hit["instanceId"], hit["groupId"])
    _require(
        all(type(value) is int and value >= 0 for value in signature)
        and signature[0] == 0
        and 0 <= pick["x"] < report["scene"]["width"] and 0 <= pick["y"] < report["scene"]["height"],
        "Invalid HP35 pick witness",
    )
    return signature


def summarize_hp35(root: Path, *, vulkan=False, require_gpu_processes=False):
    """Check six independent launches with matching browser and renderer identities."""
    result = {}
    kernels = set()
    for size in SIZES:
        trials = []
        for index in range(1, 4):
            folder = root / f"{size}-{index}"
            identity, peaks, report = _launch(folder, tabs=False)
            _require(result.setdefault("identity", identity) == identity, "Mixed runtime, browser or module identities")
            if vulkan:
                _require("Vulkan" in identity["renderer"], "Expected the Vulkan renderer for HP35")
                if require_gpu_processes:
                    _require("vulkan_route" in identity, "Missing HP35 Vulkan route")
            _hp35_gpu(report, required=require_gpu_processes)
            _require(report["viewport"] == {"width": 1440, "height": 1100}, "Inconsistent HP35 viewport")
            pid = report["timing"]["pid"]
            _require(pid not in kernels, "Repeated HP35 kernel")
            kernels.add(pid)
            sample = _opening(report, folder, size, identity["runtime"])
            trials.append(dict(sample, peaks=peaks))
            scene = report["scene"]
            signature = {key: scene[key] for key in ("width", "height", "camera", "png")}
            signature["coordinates"] = report["open"]["native"]["coordinates"]
            signature["fixed"] = {key: report["fixed"][key] for key in ("camera", "png")}
            if require_gpu_processes:
                signature["pick"] = _hp35_pick(report)
                kernel = report["timing"]["python"][report["open"]["viewerId"]]
                sample["ms"]["identities"] = round(_identity_ms(kernel), 3)
            _require(result.setdefault(size, signature) == signature, "Camera, image or canvas changed across launches")
        medians = {key: median(row["ms"][key] for row in trials) for key in trials[0]["ms"]}
        result[size].update(samples=trials, median_ms=medians)
    return result


def summarize(root: Path):
    result = summarize_hp35(root)
    for size in SIZES:
        result[size]["target_draw_ms"] = round(0.7 * result[size]["median_ms"]["draw"], 3)
    identity, peaks, report = _launch(root / "tabs-1", tabs=True)
    _require(result["identity"] == identity, "Mixed runtime, browser or module identities")
    result["tabs"] = dict(cold_switches(report, peaks["browser_rss"]), peaks=peaks)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--vulkan-hp35-checked",
        action="store_const",
        const=lambda root: summarize_hp35(root, vulkan=True, require_gpu_processes=True),
        dest="reduce",
        help="Require the same Chromium GPU process at startup, after the pick and after disposal in all six runs.",
    )
    mode.add_argument(
        "--vulkan-hp35",
        action="store_const",
        const=lambda root: summarize_hp35(root, vulkan=True),
        dest="reduce",
        help="Inspect six HP35 launches on Vulkan without assigning a C1 target or a tab result.",
    )
    mode.add_argument(
        "--reuse",
        action="store_const",
        const=summarize_reuse,
        dest="reduce",
        help="Compare the four 181L cache controls.",
    )
    mode.add_argument(
        "--stages",
        action="store_const",
        const=summarize_stages,
        dest="reduce",
        help="Inspect the 181L software tab stages.",
    )
    mode.add_argument(
        "--gpu-stages",
        action="store_const",
        const=lambda root: summarize_stages(root, gpu=True),
        dest="reduce",
        help="Inspect the 181L RTX 2080 Ti tab stages.",
    )
    mode.add_argument(
        "--gpu-activation",
        action="store_const",
        const=lambda root: summarize_stages(root, gpu=True, activation=True),
        dest="reduce",
        help="Partition the 30 verified activations and measure scene work after the draw request.",
    )
    mode.add_argument(
        "--gpu-work",
        action="store_const",
        const=lambda root: summarize_stages(root, gpu=True, work=True),
        dest="reduce",
        help="Include the ordered scene work, gaps and verified draw for 181L on the RTX 2080 Ti.",
    )
    parser.set_defaults(reduce=summarize)
    args = parser.parse_args()
    print(json.dumps(args.reduce(args.root), indent=2, allow_nan=False))
