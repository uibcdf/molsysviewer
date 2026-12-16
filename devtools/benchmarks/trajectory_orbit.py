"""Verify three physical GPU runs against the original ten-frame HP35 planes."""

import argparse
import json
from hashlib import sha256
from math import isfinite
from pathlib import Path
from statistics import median
from struct import unpack_from


def _stage_identity(stage):
    kind = stage["transformer"]
    if kind != "ms-plugin.structure-representation-3d":
        return {"transformer": kind}
    return {k: stage[k] for k in ("transformer", "component", "atoms", "representation", "visuals", "objectTypes")}


def _layout(summary):
    return [_stage_identity(s) for s in summary.get("tree", {}).get("stages", [])]


def tree_summary(rows):
    """Validate processing-to-ok intervals within the one serial Mol* update."""

    def number(v):
        return type(v) in (float, int) and isfinite(v) and v >= 0

    layout = [_stage_identity(s) for s in rows[0]["tree"]["stages"]]
    kinds = [s["transformer"] for s in layout]
    if (
        not layout
        or kinds[0] != "ms-plugin.model-from-trajectory"
        or "ms-plugin.structure-from-model" not in kinds
        or "ms-plugin.structure-representation-3d" not in kinds
    ):
        raise ValueError("No complete native model and representation update")
    for row in rows:
        data = row["tree"]
        cells = data["stages"]
        if [_stage_identity(s) for s in cells] != layout:
            raise ValueError("Changed transform or representation during the series")
        start, end = data["enteredMs"], data["leftMs"]
        depth = data["queueDepth"]
        if (
            type(depth) is not int
            or depth < 0
            or not number(start)
            or not number(end)
            or not start <= end <= row["taskMs"]
        ):
            raise ValueError("Unattributed state update")
        previous = start
        for cell in cells:
            a, b = cell["startMs"], cell["endMs"]
            if not (number(a) and number(b) and previous <= a <= b <= end):
                raise ValueError("Overlapping or unowned transform")
            previous = b
            if "representation" in cell:
                counts = [
                    cell[k]
                    for k in (
                        "atoms",
                        "geometryBefore",
                        "geometryAfter",
                        "objectsBefore",
                        "objectsAfter",
                        "retainedObjects",
                    )
                ]
                if (
                    not all(type(v) is int and v >= 0 for v in counts)
                    or not cell["atoms"]
                    or not cell["component"]
                    or not cell["representation"]
                    or not cell["visuals"]
                    or not cell["objectTypes"]
                    or (cell["sameRepresentation"] and cell["geometryAfter"] < cell["geometryBefore"])
                    or type(cell["sameRepresentation"]) is not bool
                    or cell["retainedObjects"] > min(cell["objectsBefore"], cell["objectsAfter"])
                ):
                    raise ValueError("Impossible representation counters")
    # Exclude the warm-up pass only after checking all witnesses.
    timed = rows[10:]
    stages = []
    for i, identity in enumerate(layout):
        cells = [r["tree"]["stages"][i] for r in timed]
        times = sorted(c["endMs"] - c["startMs"] for c in cells)
        summary = {**identity, "median_ms": median(times), "p95_ms": times[94]}
        if "representation" in identity:
            summary.update(
                reused=sum(c["sameRepresentation"] for c in cells),
                geometry_changed=sum(
                    c["sameRepresentation"] and c["geometryBefore"] != c["geometryAfter"] for c in cells
                ),
                retained_all=sum(c["objectsBefore"] == c["objectsAfter"] == c["retainedObjects"] > 0 for c in cells),
            )
        stages.append(summary)
    return {
        "max_queue_depth": max(r["tree"]["queueDepth"] for r in timed),
        "activation_p95_ms": sorted(r["tree"]["enteredMs"] for r in timed)[94],
        "unassigned_median_ms": median(
            r["taskMs"] - sum(c["endMs"] - c["startMs"] for c in r["tree"]["stages"]) for r in timed
        ),
        "stages": stages,
    }


def revisit_summary(rows):
    """Check all ten warm-ups and 100 repeated model updates before taking percentiles."""
    route = [9, 5, 0, 1, 9, 4, 6, 0, 5, 6]
    if len(rows) != 110:
        raise ValueError("Incomplete revisit series")
    for i, row in enumerate(rows):
        if ("tree" in row) != ("tree" in rows[0]):
            raise ValueError("Partial state timing series")
        draw = row["witness"]
        if (
            row["pass"] != i // len(route)
            or draw["phase"] != "revisit"
            or draw["structureIndex"] != route[i % len(route)]
            or type(row["sameModel"]) is not bool
        ):
            raise ValueError("Unexpected revisit route")
        before, task, command, total = (row[k] for k in ("beforeTaskMs", "taskMs", "commandMs", "drawMs"))
        if (
            not all(type(v) in (int, float) and isfinite(v) for v in (before, task, command, total))
            or before < 0
            or task <= 0
            or before + task > command + 1e-6
            or command > total
        ):
            raise ValueError("Inconsistent revisit timing")
    timed = rows[len(route) :]
    return {
        **({"tree": tree_summary(rows)} if "tree" in rows[0] else {}),
        "same_model": sum(r["sameModel"] for r in timed),
        "task_share_median": median(r["taskMs"] / r["drawMs"] for r in timed),
        "post_command_median_ms": median(r["drawMs"] - r["commandMs"] for r in timed),
        "p95_ms": {key: sorted(r[key] for r in timed)[94] for key in ("taskMs", "commandMs", "drawMs")},
    }


def summarize(fixtures, case, launches):
    if case not in {"large", "xlarge"} or len(launches) != 3:
        raise ValueError("Expected three launches of the same HP35 supercell")
    if any(row.get("schemaVersion") != 2 for row in launches):
        raise ValueError("Expected the standard trajectory benchmark schema for all three launches")
    atoms = {"large": 104856, "xlarge": 314568}[case]
    root = fixtures / case
    checks = (root / "SHA256SUMS").read_text().splitlines()
    files = {}
    for name in ("metadata.json", "array-0.bin", "array-1.bin", "manifest.json"):
        content = (root / name).read_bytes()
        files[name] = sha256(content).hexdigest()
        if f"{files[name]}  {name}" not in checks:
            raise ValueError(f"Wrong checksum for {name}")
        if name == "array-0.bin":
            xyz = content
    if len(xyz) != 10 * 3 * atoms * 4:
        raise ValueError("Expected ten complete float32 coordinate planes")
    manifest = files.pop("manifest.json")
    steps = [9, 5, 0, 1, 9, 4, 6]
    phases = ["load"] + ["navigation"] * len(steps) + ["representation"]
    first = launches[0]["browser"]
    series = []
    metrics = []
    p95 = []
    for row in launches:
        if row.get("cpuSampled", False):
            raise ValueError("Keep CPU sampling outside matched timings")
        browser = row["browser"]
        orbit = browser["orbit"]
        timing = browser["timingsMs"]
        if (
            row["case"] != case
            or row["structures"] != 10
            or browser["atoms"] != atoms
            or browser["structures"] != 10
            or {f["name"]: f["sha256"] for f in row["fixtureFiles"]} != files
            or row["pythonPreparation"]["manifestSha256"] != manifest
        ):
            raise ValueError("Incorrect fixture identity")
        rendering = browser["rendering"]
        if (
            rendering != first["rendering"]
            or rendering["devicePixelRatio"] != 1
            or rendering["identification"] != "unmasked"
            or not rendering["renderer"]
            or "WebGL 2" not in rendering["webglVersion"]
            or any(x in rendering["renderer"].lower() for x in ("swiftshader", "llvmpipe", "software", "lavapipe"))
            or orbit["viewport"] != [1920, 1080]
            or orbit["frame"] != steps[-1]
            or any(orbit[key] != first["orbit"][key] for key in ("camera", "wholeReprs"))
        ):
            raise ValueError("Incompatible renderer, camera or representation")
        reps = [r for r in orbit["wholeReprs"] if not r["hidden"]]
        if len(reps) != 1 or reps[0]["name"] != "spacefill" or reps[0]["typeParams"]["quality"] != "medium":
            raise ValueError("Expected only medium spacefill during the orbit")
        draws = browser["drawWitnesses"]
        if (
            timing["frameIndices"] != steps
            or [d["phase"] for d in draws] != phases
            or [d["structureIndex"] for d in draws] != [0, *steps, steps[-1]]
        ):
            raise ValueError("Wrong trajectory navigation order")
        if ("revisits" in browser) != ("revisits" in first):
            raise ValueError("Do not combine ordinary and profiled trajectory runs")
        if "revisits" in browser:
            summary = revisit_summary(browser["revisits"])
            if series and _layout(summary) != _layout(series[0]):
                raise ValueError("Incompatible native transform layouts")
            series.append(summary)
            draws = draws + [r["witness"] for r in browser["revisits"]]
        for draw in draws:
            if draw["atoms"] != atoms or sorted(p["atomIndex"] for p in draw["probes"]) != [0, atoms // 2, atoms - 1]:
                raise ValueError("Incomplete source atom witness")
            for p in draw["probes"]:
                expected = [
                    unpack_from("<f", xyz, 4 * ((draw["structureIndex"] * 3 + axis) * atoms + p["atomIndex"]))[0]
                    for axis in range(3)
                ]
                if expected != p["observed"] or expected != p["expected"]:
                    raise ValueError("Draw differs from the source coordinate plane")
        intervals = orbit["intervalsMs"]
        if len(intervals) != 100 or not all(type(t) in (int, float) and isfinite(t) and t > 0 for t in intervals):
            raise ValueError("Incomplete orbit")
        p95.append(sorted(intervals)[94])
        if orbit["p95Ms"] != p95[-1]:
            raise ValueError("Wrong nearest-rank p95")
        if (
            set(browser["pinned"]) != {"controller", "structure", "model", "axis", "buffer"}
            or browser["survivors"]
            or browser["detached"]
        ):
            raise ValueError("Unexpected retained ownership")
        commits, times = timing["frameChangeCommits"], timing["frameChanges"]
        if (
            len(times) != len(steps)
            or len(commits) != len(steps)
            or not all(isfinite(t) and 0 < c <= t for c, t in zip(commits, times))
        ):
            raise ValueError("Missing seek or premature draw")
        visits = [index not in [0, *steps[:i]] for i, index in enumerate(steps)]
        if timing["frameFirstVisits"] != visits:
            raise ValueError("Wrong first visit flags")
        peak = row["browserProcessRssMb"]["peak"]["totalMb"]
        stages = [
            (timing["molstarLoadCommit"], timing["firstVisible"]),
            (timing["representationReplacementCommit"], timing["representationReplacementVisible"]),
        ]
        if not (
            isfinite(peak) and peak > 0 and all(isfinite(draw) and 0 < command <= draw for command, draw in stages)
        ):
            raise ValueError("Invalid load, representation or memory sample")
        metrics.append(
            {
                "first_draw_ms": timing["firstVisible"],
                "first_visits_ms": median(v for v, new in zip(times, visits) if new),
                "revisits_ms": median(v for v, new in zip(times, visits) if not new),
                "revisit_command_ms": median(v for v, new in zip(commits, visits) if not new),
                "post_command_ms": median(t - c for t, c in zip(times, commits)),
                "spacefill_ms": timing["representationReplacementVisible"],
                "sampled_peak_rss_mib": peak,
            }
        )
    return {
        "atoms": atoms,
        "orbit_p95_ms": p95,
        **({"revisits": series} if series else {}),
        "medians": {k: median(m[k] for m in metrics) for k in metrics[0]},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixtures", type=Path)
    parser.add_argument("case", choices=("large", "xlarge"))
    parser.add_argument("results", type=Path)
    args = parser.parse_args()
    rows = [json.loads((args.results / f"run-{i}.json").read_text()) for i in range(1, 4)]
    print(json.dumps(summarize(args.fixtures, args.case, rows), indent=2))
