"""Verify the P1 Python and native observations before comparing times.

python -m devtools.benchmarks.startup_receiving <launch directory> [...]
"""

import json
import math
import sys
from pathlib import Path

from devtools.benchmarks.opening_baseline import _read, _require


def check_atoms(source, rows):
    """Match every native atom through Mol*'s source axis, including reordered units."""
    names, xyz = source["names"], source["angstroms"]
    _require(len(rows) == len(names) == len(xyz) > 0, "Incomplete structure")
    seen = set()
    worst = 0.0
    for index, label, *position in rows:
        _require(type(index) is int and 0 <= index < len(names) and index not in seen, "Invalid atom index")
        seen.add(index)
        _require(names[index] == label, f"Wrong atom at {index}")
        _require(len(position) == len(xyz[index]) == 3, "Expected xyz coordinates")
        distance = math.dist(xyz[index], position)
        _require(distance <= 0.0002, f"Wrong position at {index}")
        worst = max(worst, distance)
    return worst


def sample(host, source, native):
    _require(native["view"] == source["view"] and native["done"], "Wrong pick owner")
    _require(type(native.get("frame")) is int and native["frame"] == 0, "Unverified frame")
    _require(native["pick"]["kind"] == "element-loci" and not native["pick"]["moving"], "Unsettled molecular hit")
    _require(native["renderer"] and native["representations"] and native["uploads"]["calls"] > 0, "Empty draw")
    if host == "jupyter":
        _require(native["method"] == "loadArrayNativeMolSysPayload", "Missing binary delivery")
        _require(native["buffers"] == source["bytes"]["buffers"] > 0, "Incomplete binary delivery")
    else:
        _require(native["method"] == "loadMolSysPayload" and source["bytes"]["json"] > 0, "Missing Qt JSON")
    clock = native["ms"]
    stages = (
        "dispatch",
        "received",
        "nativeStart",
        "nativeEnd",
        "firstDraw",
        "draw",
        "firstCheck",
        "firstProbe",
        "pickStart",
        "hit",
    )
    stamps = [clock[k] for k in stages]
    _require(all(map(math.isfinite, stamps)) and sorted(stamps) == stamps, "Inconsistent startup order")
    hit = clock["hit"] - clock["dispatch"]
    # Each clock has its own origin. Qt starts before creating a native window.
    elapsed = hit if host == "jupyter" else source["ms"]["through_hit_poll"]
    _require(hit > 0 and math.isfinite(elapsed) and elapsed >= hit, "Invalid first hit time")
    return dict(
        max_error_angstrom=check_atoms(source, native["atoms"]),
        total_ms=elapsed,
        dispatch_to_hit_ms=hit,
        receive_to_loader_ms=clock["nativeStart"] - clock["received"],
        native_ms=clock["nativeEnd"] - clock["nativeStart"],
        loader_end_to_draw_ms=clock["draw"] - clock["nativeEnd"],
        draw_wait_ms=clock["draw"] - clock["firstDraw"],
        projection_wait_ms=clock["firstProbe"] - clock["firstCheck"],
        layout_wait_ms=clock["pickStart"] - clock["firstProbe"],
        probe_ms=clock["hit"] - clock["pickStart"],
        uploads_ms=native["uploads"]["ms"],
        resource_bytes=sum(native["resources"].values()),
    )


def verify(directory):
    report = _read(directory / "observations.json")
    _require(report["outcome"] == "passed" and not report.get("page_errors"), "Incomplete host observation")
    host = "jupyter" if "chrome" in report else "qt"
    if host == "jupyter":
        command = _read(directory / "command-result.json")
        _require(command["profile"] == "startup" and command["state"] == "completed", "Wrong Jupyter run")
        cleanup = command["process_cleanup"]
        _require(command["exit_code"] == 0 and not cleanup["survivors"] and not cleanup["errors"], "Jupyter cleanup")
    cold, warm = [_read(directory / f"{phase}-python.json") for phase in ("cold", "warm")]
    _require(cold["pid"] == warm["pid"] and cold["view"] != warm["view"], "Expected a new view in the same process")
    _require(not cold["preloaded"] and warm["preloaded"], "Unexpected import state")
    for key in ("case", "file", "sha256", "names", "angstroms"):
        _require(cold[key] == warm[key], f"Changed input {key}")
    _require(len(cold["names"]) == {"181l": 1441, "dialanine": 22}[cold["case"]], "Unexpected fixture size")
    for key in ("viewport", "buffer", "renderer", "representations", "camera"):
        _require(report["cold"][key] == report["warm"][key], f"Changed scene {key}")
    return dict(
        host=host,
        case=cold["case"],
        sha256=cold["sha256"],
        renderer=report["cold"]["renderer"],
        cold=sample(host, cold, report["cold"]),
        warm=sample(host, warm, report["warm"]),
    )


if __name__ == "__main__":
    if not sys.argv[1:]:
        raise SystemExit("Pass one or more launch directories")
    for argument in sys.argv[1:]:
        print(json.dumps(verify(Path(argument)), allow_nan=False))
