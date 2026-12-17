"""Measure 181L and TcTIM interaction, openings and 181L recovery on a verified EGL device."""

import argparse
import json
import os
import runpy
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory, mkdtemp

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from devtools.benchmarks.rendering_181l import (
    E2E,
    JS,
    REFERENCE_ATOMS,
    REFERENCE_XYZ,
    ROOT,
    canonical,
    digest,
    origins,
    prepare_publication,
    write_json,
)

TCTIM_RECIPE = ROOT / "docs/content/user/cookbook/tctim_interface_figure.py"
BCIF = "d6390fe642fa865bb627635b5da136dacccc1b7ba85a331674d8ed86712344fc"


# Decoded RGBA from the verified stages/native.png and publication-egl pair.
EGL_NATIVE = "3d0c367e0f12f9d8cb814896a6a08a68718b4d8128932149cf32bb938c2acda1"
EGL_FINAL = "982e20a9b2f3af477602932ed5c185c2f42d236b55bd6a7b919b7789b0cac3b0"
EGL_LABELS = "3683c37fb3fc0c25e2c16434666cc32e282576b4bf97bc6d34c1335baa901f97"


def tctim(work):
    """Replay the existing interface recipe and independently check its geometry."""
    from collections import Counter

    import molsysmt
    import numpy as np

    import molsysviewer as msv

    path = Path(molsysmt.__file__).parent / "data/bcif_gz/1tcd.bcif.gz"
    source = digest(path)
    if source != "6f15f9412a97e38ffb01e0aec8ffa6016ac5d1ddf50042e0129583caf65be125":
        raise ValueError("Unexpected TcTIM BCIF")
    api = runpy.run_path(str(TCTIM_RECIPE))
    with msv.demo["1TCD"] as view:
        api["prepare_scene"](view)
        record = api["scientific_record"](view, "interface")
        view.save_session(work / "interface.msv")
    with msv.load_session(work / "interface.msv") as view:
        if (
            api["scientific_record"](view, "interface") != record
            or record["source_id"] != "PDB:1TCD"
            or record["frame"] != 0
            or record["n_contacts"] != 103
            or Counter(r["chain_id"] for r in record["residues"]) != {"A": 34, "B": 34}
            or not api["recalculate"](view, record) < 2e-5
        ):
            raise ValueError("TcTIM interface changed on recovery")
        messages = view._build_export_messages()
        payload = next(m["payload"] for m in messages if m["op"] == "load_molsys_payload")
        xyz = np.asarray(payload["structures"][0]["coordinates"], dtype="<f8")
        xyz_hash = sha256(xyz.tobytes()).hexdigest()
        atoms = sha256(canonical(payload["atoms"])).hexdigest()
        if (
            xyz.shape != (3983, 3)
            or xyz_hash != "c430d05f242fe396dd345fa05b86314b43ed84f98e9828837b740278b7f195dd"
            or atoms != "aa74d208bacbb4da1461ae3d62fc1ffeb1710f48ae03fdf2c8b77048584dc630"
        ):
            raise ValueError("Unexpected TcTIM atom or coordinate identity")
        return {
            "camera": view.get_camera_snapshot(),
            "messages": messages,
            "inputs": {
                "source_sha256": source,
                "recipe_sha256": digest(TCTIM_RECIPE),
                "atom_table_sha256": atoms,
                "coordinates_sha256": xyz_hash,
                "observation": record,
            },
        }


def summarize_polling(launches):
    """Compare the same two scenes within each browser, retaining missing counters."""
    from math import isfinite
    from statistics import mean, median

    def number(v):
        return type(v) in (int, float) and isfinite(v) and v >= 0

    def counters(window, moving):
        ms, elapsed = window["cpuWindowMs"], window["elapsedMs"]
        cpu, sm = window["cpuSeconds"], window["smPercent"]
        if not (number(elapsed) and number(ms) and 0 < elapsed <= ms and (cpu is None or number(cpu))):
            raise ValueError("Invalid time interval")
        for key in ("moves", "hover", "draws"):
            times = window[key]
            if not all(number(t) and t <= elapsed for t in times) or sorted(times) != times:
                raise ValueError("Event outside measurement window")
        moves, events, draws = (len(window[k]) for k in ("moves", "hover", "draws"))
        hits = window["hits"]
        if (
            moves != (240 if moving else 0)
            or type(hits) is not int
            or not 0 <= hits <= events
            or (moving and not (draws and hits))
            or (not moving and events)
        ):
            raise ValueError("Incomplete pointer sweep or unexpected idle event")
        if sm is not None and (
            elapsed < 3000
            or len(sm) != 3
            or any(s["device"] != sm[0]["device"] or not number(s["sm"]) or s["sm"] > 100 for s in sm)
        ):
            raise ValueError("Invalid GPU samples")
        return {
            "seconds": elapsed / 1000,
            "hover": events,
            "hits": hits,
            "draws": draws,
            "cpu_percent": 100000 * cpu / ms if cpu is not None else None,
            "sm_percent": mean(s["sm"] for s in sm) if sm is not None else None,
        }

    if len(launches) != 4:
        raise ValueError("Expected four independent launches")
    samples = {}
    for index, row in enumerate(launches, 1):
        order = ["wall", "tctim"] if index % 2 else ["tctim", "wall"]
        rates = [30, 60] if index in (1, 4) else [60, 30]
        if row["run"] != index or row["order"] != order or row["rates"] != rates:
            raise ValueError("Unbalanced scene or polling order")
        for name, atoms in (("wall", 1441), ("tctim", 3983)):
            scene = row[name]
            if (
                scene["atoms"] != atoms
                or scene["viewport"] != [1920, 1080]
                or scene["dpr"] != 1
                or scene["rate"] != 30
                or scene["pose"] != launches[0][name]["pose"]
                or scene["renderer"] != launches[0]["wall"]["renderer"]
                or row["browser"] != launches[0]["browser"]
                or [trial["rate"] for trial in scene["trials"]] != rates
            ):
                raise ValueError("Incompatible polling scenes")
            for trial in scene["trials"]:
                for state in ("idle", "motion"):
                    key = f"{name}-{trial['rate']}-{state}"
                    samples.setdefault(key, []).append(counters(trial[state], state == "motion"))

    # A missing process or driver counter never contributes an apparent zero.
    def complete_median(values):
        return None if None in values else median(values)

    return {
        key: {field: complete_median([r[field] for r in rows]) for field in rows[0]} for key, rows in samples.items()
    }


def _orbit_intervals(row):
    from math import isfinite

    intervals = row["intervals"]
    if len(intervals) != 100 or not all(type(v) in (int, float) and isfinite(v) and v > 0 for v in intervals):
        raise ValueError("Expected 100 positive confirmed draw intervals")
    return intervals


def summarize_orbit_trace(row):
    """Split 100 confirmed draws at tick entry, keeping GPU time separate."""
    trace = row["trace"]
    frames = trace["frames"]
    intervals = _orbit_intervals(row)
    if len(frames) != 111 or trace["count"] != len(frames):
        raise ValueError("Expected the initial draw, ten warm-ups and 100 contiguous ticks")
    if trace["gpu"] is not True:
        raise ValueError("Missing WebGL timer queries")
    return _draw_trace(frames, intervals, "sequence", 1)


def _draw_trace(frames, intervals, counter, first):
    from math import isfinite

    # WebGL2 clientWaitSync with no wait. A timeout is an observation,
    # whereas WAIT_FAILED makes the sample unusable.
    already_signaled, timeout_expired, condition_satisfied = 0x911A, 0x911B, 0x911C
    values = {key: [] for key in ("timeline", "draw", "between_ticks", "tick_to_draw", "gpu")}
    pending = 0
    for i, tick in enumerate(frames):
        if (
            type(tick[counter]) is not int
            or tick[counter] != i + first
            or not all(
                type(tick[k]) in (int, float) and isfinite(tick[k]) for k in ("clock", "enter", "at", "leave", "ns")
            )
            or tick["ns"] <= 0
            or not tick["enter"] <= tick["at"] <= tick["leave"]
        ):
            raise ValueError("Invalid canvas tick or GPU query")
        if i == 0:
            if tick["prior"] is not None:
                raise ValueError("Unexpected initial fence")
            continue
        last = frames[i - 1]
        if tick["clock"] <= last["clock"] or tick["enter"] < last["leave"]:
            raise ValueError("Nonmonotonic canvas trace")
        if tick["prior"] not in (already_signaled, timeout_expired, condition_satisfied):
            raise ValueError("Invalid WebGL fence status")
        if i <= 10:
            continue
        delta = tick["at"] - last["at"]
        if delta != intervals[i - 11]:
            raise ValueError("Trace does not match confirmed draw intervals")
        pending += tick["prior"] == timeout_expired
        values["timeline"].append(tick["clock"] - last["clock"])
        values["draw"].append(delta)
        values["between_ticks"].append(tick["enter"] - last["at"])
        values["tick_to_draw"].append(tick["at"] - tick["enter"])
        values["gpu"].append(tick["ns"] / 1_000_000)
    return {"pending_at_next_tick": pending, **_timing_distribution(values)}


def _timing_distribution(values):
    from statistics import median

    return {
        "median_ms": {k: median(v) for k, v in values.items()},
        "p95_ms": {k: sorted(v)[94] for k, v in values.items()},
        "max_ms": {k: max(v) for k, v in values.items()},
    }


# Keep the entry point used by the archived TcTIM experiment.
summarize_tctim_trace = summarize_orbit_trace


def summarize_181l_orbit(row, camera):
    """Check the full world-Y orbit against the saved camera before reporting its timing."""
    from cmath import rect
    from math import isfinite, tau
    from statistics import median

    intervals = _orbit_intervals(row)
    if len(row["poses"]) != 110:
        raise ValueError("Missing orbit poses")
    target = camera["target"]
    for step, pose in enumerate(row["poses"], start=-9):
        turn = rect(1, -tau * step / 100)
        for key in ("position", "up", "target"):
            x, y, z = camera[key]
            center = complex(target[0], target[2]) if key != "up" else 0j
            rotated = center + (complex(x, z) - center) * turn
            expected = (rotated.real, y, rotated.imag)
            if len(pose[key]) != 3 or any(
                type(v) not in (int, float) or not isfinite(v) or abs(v - ref) >= 1e-5
                for v, ref in zip(pose[key], expected)
            ):
                raise ValueError(f"Wrong orbit {key} at step {step}")
    result = {"median_ms": median(intervals), "p95_ms": sorted(intervals)[94], "max_ms": max(intervals)}
    if "trace" in row:
        result["trace"] = summarize_orbit_trace(row)
    return result


def summarize_section_motion(rows, plane):
    """Check a ±0.30 nm translation along a saved unit normal and time the 100 measured steps."""
    from math import hypot, isfinite, sin, tau
    from statistics import median

    if len(rows) != 110:
        raise ValueError("Expected ten warm-ups and 100 section updates")
    origin, normal = plane["point"], plane["normal"]
    if (
        len(origin) != 3
        or len(normal) != 3
        or not all(type(v) in (int, float) and isfinite(v) for v in (*origin, *normal))
        or abs(hypot(*normal) - 1) >= 1e-6
    ):
        raise ValueError("Expected a finite section point and unit normal")
    intervals = []
    previous = None
    for step, row in enumerate(rows, start=-9):
        if row["i"] != step or len(row["point"]) != 3:
            raise ValueError(f"Missing section position at step {step}")
        offset = 0.30 * sin(tau * step / 100)
        for axis, position in enumerate(row["point"]):
            expected = origin[axis] + normal[axis] * offset
            if type(position) not in (int, float) or not isfinite(position) or abs(position - expected) >= 1e-6:
                raise ValueError(f"Unexpected section translation at step {step}")
        start, sent, applied, delta = (row[k] for k in ("start", "sent", "applied", "delta"))
        if (
            not all(type(v) in (int, float) and isfinite(v) for v in (start, sent, applied, delta))
            or not start <= sent <= applied
            or delta <= 0
            or (previous is not None and (start < previous or delta != applied - previous))
        ):
            raise ValueError(f"Invalid section timing at step {step}")
        previous = applied
        if step > 0:
            intervals.append(delta)
    return {"median_ms": median(intervals), "p95_ms": sorted(intervals)[94], "max_ms": max(intervals)}


def summarize_section_trace(rows, plane, trace):
    """Attribute the interval between two applied cuts, retaining later draws in the same tick."""
    from math import isfinite

    summarize_section_motion(rows, plane)
    frames = trace["frames"]
    if len(frames) != 111:
        raise ValueError("Expected 111 section ticks")
    result = _draw_trace(frames, [row["delta"] for row in rows[10:]], "step", -10)
    phases = ("_applyClipFromSections", "_repositionHandles", "_updateSectionGizmos")
    events = {i: {} for i in range(-9, 101)}
    for event in trace["events"]:
        key, step = event["key"], event["step"]
        if key not in ("syncSectionPosition", *phases):
            continue
        if step not in events or key in events[step]:
            raise ValueError(f"Unexpected section event {key} at step {step}")
        events[step][key] = event

    values = {key: [] for key in ("delivery", "update", "clip", "handles", "discs", "wait", "tail")}
    extra_draws = 0
    for row, previous, tick in zip(rows, frames[:-1], frames[1:], strict=True):
        step, start, sent = row["i"], row["start"], row["sent"]
        draws = tick["draws"]
        if (
            not draws
            or not all(type(t) in (float, int) and isfinite(t) for t in draws)
            or not tick["enter"] <= draws[0] <= tick["at"]
            or draws[1:] != sorted(draws[1:])
            or any(t < tick["at"] or t > tick["leave"] for t in draws[1:])
            or tick["at"] != row["applied"]
            or tick["at"] - previous["at"] != row["delta"]
            or not previous["leave"] <= start <= sent <= tick["enter"]
        ):
            raise ValueError(f"Unmatched section draw at step {step}")
        calls = events[step]
        if len(calls) != 4:
            raise ValueError(f"Missing section event at step {step}")
        handler = calls["syncSectionPosition"]
        times = [start, handler["start"]]
        for key in phases:
            times.extend((calls[key]["start"], calls[key]["end"]))
        times.extend((handler["end"], sent))
        if not all(type(t) in (float, int) and isfinite(t) for t in times) or times != sorted(times):
            raise ValueError(f"Overlapping section events at step {step}")
        if step <= 0:
            continue
        # Delivery starts at the previous confirmed draw. It includes the
        # previous tick's tail and the scientific checks before the next message.
        values["delivery"].append(start - previous["at"])
        values["update"].append(sent - start)
        for label, key in zip(("clip", "handles", "discs"), phases, strict=True):
            values[label].append(calls[key]["end"] - calls[key]["start"])
        values["wait"].append(tick["enter"] - sent)
        values["tail"].append(tick["leave"] - tick["at"])
        extra_draws += len(draws) - 1

    for metric, summary in _timing_distribution(values).items():
        result[metric].update(summary)
    result["extra_draws"] = extra_draws
    return result


def summarize_tctim_hover(records, picks):
    """Keep each chain's first hit separate from the next 100 pointer entries."""
    from math import isfinite
    from statistics import median

    if len(records) != 102 or [p["atom"] for p in picks] != [701, 2460]:
        raise ValueError("Expected both visible TcTIM interface atoms and 100 revisits")
    fields = ("dispatch", "hover", "draw", "readback")
    for i, record in enumerate(records):
        pick = picks[i % 2]
        if (
            record["atom"] != pick["atom"]
            or any(type(record[k]) is not int or abs(record[k] - pick["point"][k]) > 0.5 for k in ("x", "y"))
            or type(record["changed"]) is not int
            or not 10 <= record["changed"] <= 41**2
        ):
            raise ValueError("Wrong hover target or missing local pixel change")
        if not all(type(record[k]) in (int, float) and isfinite(record[k]) and record[k] >= 0 for k in fields) or not (
            record["hover"] <= record["draw"] <= record["readback"]
        ):
            raise ValueError("Invalid TcTIM pointer timing")
    return {
        "first": records[:2],
        "revisit_median_ms": {k: median(r[k] for r in records[2:]) for k in fields},
        "revisit_p95_ms": {k: sorted(r[k] for r in records[2:])[94] for k in fields},
    }


def check_tctim(work, bundle, observation, *, hover=False):
    from math import isfinite
    from statistics import median

    from PIL import Image

    check_colors = runpy.run_path(str(TCTIM_RECIPE))["check_interface_pixels"]
    launches = json.loads((bundle / "measurements.json").read_text())
    if [row["run"] for row in launches] != [1, 2, 3]:
        raise ValueError("Expected three TcTIM launches")
    if hover:
        pointer = [summarize_tctim_hover(row["pointer"], row["picks"]) for row in launches]
    members = {atom: r["chain_id"] for r in observation["residues"] for atom in r["atom_indices"]}
    fields = ("readMs", "decodeMs", "mountAndCheckMs", "throughBothPicksMs", "renderMs")
    for row in launches:
        if (
            row["atoms"] != 3983
            or row["viewport"] != [1920, 1080]
            or row["dpr"] != 1
            or row["rate"] != 30
            or row["settings"]["preset"] != "current"
            or row["settings"]["illumination"]
            or row["settings"]["antialiasing"] != "smaa"
            or row["settings"]["multiSample"]["sampleLevel"] != 4
            or row["settings"]["multiSample"]["mode"] != "on"
            or [p["chain"] for p in row["picks"]] != ["A", "B"]
            or any(members.get(p["atom"]) != p["chain"] for p in row["picks"])
        ):
            raise ValueError("Unexpected TcTIM view or pick")
        intervals = row["intervals"]
        if len(intervals) != 100 or not all(
            type(v) in (int, float) and isfinite(v) and v > 0 for v in [*intervals, *(row[k] for k in fields)]
        ):
            raise ValueError("Incomplete TcTIM timing series")
        path = work / f"tctim-{row['run']}.png"
        with Image.open(path) as im:
            if im.format != "PNG" or im.size != (900, 600):
                raise ValueError("Unexpected TcTIM image")
            rgba = im.convert("RGBA")
            if rgba.getchannel("A").getextrema() != (255, 255):
                raise ValueError("Expected an opaque TcTIM image")
            check_colors(rgba)
            row["rgba_sha256"] = sha256(rgba.tobytes()).hexdigest()
        if any(row[k] != launches[0][k] for k in ("browser", "renderer", "pose", "settings", "rgba_sha256")):
            raise ValueError("Inconsistent TcTIM launches")
    # Keep the recovered session with the native image for independent inspection.
    (work / "tctim-1.png").rename(bundle / "interface.png")
    (work / "interface.msv").rename(bundle / "interface.msv")
    write_json(bundle / "measurements.json", launches)
    write_json(
        bundle / "summary.json",
        {
            **({"pointer": pointer} if hover else {}),
            "median": {k: median(r[k] for r in launches) for k in fields},
            "orbit_p95_ms": [sorted(r["intervals"])[94] for r in launches],
            "rgba_sha256": launches[0]["rgba_sha256"],
        },
    )


def opening(work):
    import gzip

    import molsysmt
    import numpy as np

    import molsysviewer as msv

    path = Path(molsysmt.__file__).parent / "data/bcif_gz/181l.bcif.gz"
    if digest(path) != BCIF:
        raise ValueError("Unexpected compressed 181L input")
    (work / "181l.bcif").write_bytes(gzip.decompress(path.read_bytes()))
    with msv.new_view(str(path)) as view:
        messages = view._build_export_messages()
        atoms = next(m["payload"]["atoms"] for m in messages if m["op"] == "load_molsys_payload")
        xyz = np.asarray(msv.pyunitwizard.get_value(view.get_coordinates(), to_unit="angstrom"), dtype="<f8")
        if (
            sha256(canonical(atoms)).hexdigest() != REFERENCE_ATOMS
            or sha256(xyz.tobytes()).hexdigest() != REFERENCE_XYZ
            or "camera" in view.export_state()["view"]
        ):
            raise ValueError("Unexpected opening scene")
        return {"messages": messages, "sha256": BCIF}


def pixel_digest(path):
    from PIL import Image

    try:
        with Image.open(path) as image:
            if image.format == "PNG" and image.size == (800, 600):
                return sha256(image.convert("RGBA").tobytes()).hexdigest()
    except (OSError, ValueError):
        # The failed capture must survive even if Pillow cannot decode it.
        pass
    return None


def pixel_delta(control, actual):
    """Measure a failed stage relative to the same stage from a verified cycle."""
    import numpy as np
    from PIL import Image

    with Image.open(control) as before, Image.open(actual) as after:
        delta = np.abs(np.asarray(before.convert("RGBA"), dtype="i2") - np.asarray(after.convert("RGBA"), dtype="i2"))
    y, x = np.where(delta.any(axis=2))
    return {
        "pixels": len(x),
        "max_channel_delta": int(delta.max()),
        "bounds_xyxy": [int(x.min()), int(y.min()), int(x.max()), int(y.max())] if len(x) else None,
    }


def check_cycles(work, bundle, *, diagnostic_parent=None, stages=False):
    (data,) = json.loads((bundle / "measurements.json").read_text())
    cycles = data["cycles"]
    if [row["cycle"] for row in cycles] != list(range(1, 31)):
        raise ValueError("Expected 30 consecutive captures")
    suffixes = {"native": "-native", "labels": "-labels", "final": ""} if stages else {"final": ""}

    def paths(row):
        return {name: work / f"cycle-{row['cycle']}{suffix}.png" for name, suffix in suffixes.items()}

    expected = {"native": EGL_NATIVE, "labels": EGL_LABELS, "final": EGL_FINAL} if stages else {"final": EGL_FINAL}
    control = None
    mismatches = []
    for row in cycles:
        hashes = {name: pixel_digest(path) for name, path in paths(row).items()}
        row["rgba_sha256"] = hashes["final"]
        if stages:
            row["stage_rgba_sha256"] = hashes
        if hashes != expected:
            if stages:
                row["first_difference"] = next(name for name in expected if hashes[name] != expected[name])
            if diagnostic_parent is None:
                raise ValueError(f"Cycle {row['cycle']} differs from the 181L EGL publication")
            mismatches.append(row)
        elif control is None:
            control = row

    if stages and control:
        data["control_cycle"] = control["cycle"]
    if mismatches:
        failed = Path(mkdtemp(prefix="failed-181l-", dir=diagnostic_parent))
        if stages and control:
            for path in paths(control).values():
                path.rename(failed / path.name)
        for row in mismatches:
            for name, path in paths(row).items():
                if stages and control and row["stage_rgba_sha256"][name] != expected[name]:
                    reference = failed / paths(control)[name].name
                    detail = pixel_delta(reference, path) if row["stage_rgba_sha256"][name] else {"invalid_png": True}
                    row.setdefault("differences", {})[name] = detail
                path.rename(failed / path.name)
        write_json(failed / "failed.json", data)
        if (bundle / "inputs.json").exists():
            (bundle / "inputs.json").rename(failed / "inputs.json")
        raise ValueError(f"{len(mismatches)} divergent EGL captures. Inspect {failed}")
    if stages:
        paths(control)["native"].rename(bundle / "native.png")
    write_json(bundle / "measurements.json", [data])


def check_gallery(work, bundle):
    import numpy as np
    from PIL import Image

    launches = json.loads((bundle / "measurements.json").read_text())
    if [record["run"] for record in launches] != [1, 2, 3]:
        raise ValueError("Expected three independent gallery launches")
    for record in launches:
        images = []
        for product in ("molsysviewer", "molstar"):
            path = work / f"{product}-{record['run']}.png"
            with Image.open(path) as image:
                if image.size != (800, 600):
                    raise ValueError("Incorrect comparison size")
                rgb = np.array(image.convert("RGB"), dtype=np.int16)
                y, x = np.where((rgb != 255).any(axis=2))
                if not len(x) or min(x.min(), y.min(), 799 - x.max(), 599 - y.max()) < 12:
                    raise ValueError("Blank or cropped comparison")
                record[product]["rgb_sha256"] = sha256(rgb.astype("u1").tobytes()).hexdigest()
                images.append(rgb)
            if record["run"] == 1:
                path.rename(bundle / f"{product}-matched.png")
        record["pixels_over_three"] = int((np.abs(images[0] - images[1]).max(axis=2) > 3).sum())
    write_json(bundle / "measurements.json", launches)


def run(case, root, destination, gpu):
    if destination.exists() or destination.is_symlink():
        raise FileExistsError(destination)
    if not gpu.strip():
        raise ValueError("Specify the expected GPU model")
    with TemporaryDirectory(dir=destination.parent) as scratch:
        work = Path(scratch)
        if case in {"tctim", "tctim-hover"}:
            scene = tctim(work)
            identity = scene["inputs"]
        else:
            scene = opening(work) if case == "gallery" else prepare_publication(root, work)
            identity = {
                "source_sha256": scene["sha256"],
                "coordinates_sha256": REFERENCE_XYZ,
                "atom_table_sha256": REFERENCE_ATOMS,
            }
        if case == "polling":
            scene["tctim"] = tctim(work)
        write_json(work / "scene.json", scene)
        inputs = origins()
        bundle = work / "bundle"
        bundle.mkdir()
        subprocess.run(["npm", "run", "build:harness"], cwd=JS, check=True, timeout=120)
        harness = digest(E2E / "harness.bundle.js")
        subprocess.run(["node", "tests/perf/181l-review.mjs", str(work), case, gpu], cwd=JS, check=True, timeout=600)
        if inputs != origins() or harness != digest(E2E / "harness.bundle.js"):
            raise ValueError("Inputs changed while measuring")
        write_json(
            bundle / "inputs.json",
            {
                "python_inputs": inputs,
                "harness": harness,
                "molstar": json.loads((JS / "node_modules/molstar/package.json").read_text())["version"],
                "scene_sha256": digest(work / "scene.json"),
                **identity,
                **({"tctim": scene["tctim"]["inputs"]} if case == "polling" else {}),
                "affinity": sorted(os.sched_getaffinity(0)),
            },
        )
        if case in {"reopen", "reopen-gc", "reopen-stages"}:
            check_cycles(work, bundle, diagnostic_parent=destination.parent, stages=case == "reopen-stages")
        elif case in {"tctim", "tctim-hover"}:
            check_tctim(work, bundle, identity["observation"], hover=case == "tctim-hover")
        elif case == "gallery":
            check_gallery(work, bundle)
        elif case == "polling":
            write_json(
                bundle / "summary.json", summarize_polling(json.loads((bundle / "measurements.json").read_text()))
            )
        checks = "".join(f"{digest(file)}  {file.name}\n" for file in sorted(bundle.iterdir()))
        (bundle / "SHA256SUMS").write_text(checks)
        bundle.rename(destination)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "case",
        choices=[
            "gallery",
            "hover",
            "hover60",
            "reopen",
            "reopen-gc",
            "reopen-stages",
            "polling",
            "tctim",
            "tctim-hover",
        ],
    )
    parser.add_argument("root", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--gpu", required=True)
    args = parser.parse_args()
    run(args.case, args.root, args.destination.absolute(), args.gpu)
