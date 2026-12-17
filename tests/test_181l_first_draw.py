"""Opt-in checks of the two 181L camera poses during the first applied draw."""

import json
import os
from pathlib import Path

import pytest
from devtools.benchmarks.rendering_181l import REFERENCE, digest

VIEWS = ("ordinary", "publication")
MODES = ("plain", "a", "b", "priorpx", "batch-a", "batch-b", "batchpx")


def _read(path):
    return json.loads(path.read_text())


@pytest.fixture(scope="module")
def study():
    if not (data := os.environ.get("MOLSYSVIEWER_RENDERING_DATA")):
        pytest.skip("Select the recorded 181L browser runs")
    path = Path(data) / REFERENCE.parent / "2026-12-16-181l-draw-egl"
    inputs = _read(path / "inputs.json")
    assert sorted(inputs["pairs"]) == sorted(f"{v}-{m}" for v in VIEWS for m in MODES)
    assert inputs["provider_check"] == digest(path.parent / "2026-12-16-181l-startup/plugins.json")
    assert inputs["imports"] == digest(path.parent / "2026-12-16-181l-open-egl/imports.json")
    return path


def _check_draw(record, metrics, batched, cold):
    trace = record["trace"]
    page = record["page"]
    zero = trace["zero"]
    start = zero + page["messages"]
    end = zero + page["applied"]
    assert trace["parallel"]
    ops = trace["ops"]
    assert ops[0][0] == "load_molsys_payload"
    assert [op for op, *_ in ops].count("set_sections") == 1
    assert ops[-1][0] == "set_camera_snapshot"
    assert ops[-1][2] <= start
    assert all(a[2] <= b[1] for a, b in zip(ops, ops[1:]))

    # The subscription's immediate replay was excluded before entering the trace.
    earlier = [d for d in trace["draws"] if d[0] < start]
    assert bool(earlier) == (not batched)
    assert len(earlier) == metrics["pre"]
    ready = [d for d in trace["draws"] if start <= d[0] <= end and not any(d[2:])]
    assert len(ready) == 1
    attempts = [b for b in trace["batches"] if b[0] == "finalizePrograms" and start <= b[1] <= end]
    assert len(attempts) == metrics["tries"]
    assert all("color" in variants and "depth" in variants and not sync for _, _, _, variants, sync, _ in attempts)
    assert [b[-1] for b in attempts] == [False] * (len(attempts) - 1) + [True]
    assert attempts[-1][2] <= ready[0][0]
    assert metrics["finalize"] == pytest.approx(sum(b[2] - b[1] for b in attempts))
    assert metrics["wait"] == pytest.approx(end - start)
    assert metrics["finalDraw"] == pytest.approx(end - attempts[-1][2])

    calls = [e for e in trace["calls"] if start <= e[1] < end]
    queries = [e for e in calls if e[0] == "getProgramParameter"]
    assert len(queries) == metrics["queries"]
    assert all(e[4] == 0x91B1 for e in queries)  # COMPLETION_STATUS_KHR
    links = [e for e in calls if e[0] == "linkProgram"]
    assert len(links) == metrics["links"]
    assert metrics["linkMs"] == pytest.approx(sum(e[2] - e[1] for e in links))

    if cold:
        # Identify the program from the final positive query, independently of its native ID.
        last = [e for e in queries if e[-1]][-1]
        program = trace["programs"][last[3]]
        shaders = [trace["shaders"][i] for i in program["shaders"]]
        assert program["id"] == last[3] and len(shaders) == 2
        assert {s["geometry"] for s in shaders} == {metrics["last"]} == {"cylinders"}
        assert {s["variant"] for s in shaders} == {"colorWboit"}
        assert program["firstDraw"] <= ready[0][0] and program["draws"] > 0
        assert any(e[3] == program["id"] and e[2] <= last[1] for e in links)

        # Only linked programs have attached shaders. The transparent scene
        # also requested depth for cylinders, but never bound that program.
        def cylinder_depth(candidate):
            attached = [trace["shaders"][i] for i in candidate["shaders"]]
            return {(s["geometry"], s["variant"]) for s in attached} == {("cylinders", "depth")}

        linked = (trace["programs"][link[3]] for link in links)
        (depth,) = [p for p in linked if cylinder_depth(p)]
        assert not depth.get("uses") and not depth.get("draws")

    for before, after, name in (
        ("messages", "applied", "lookup"),
        ("pointer", "hit", "pickLookup"),
        ("hit", "mark", "markLookup"),
    ):
        elapsed = sum(
            b - a
            for key, a, b, *_ in trace["calls"]
            if key in {"getAttribLocation", "getUniformLocation"} and zero + page[before] <= a < zero + page[after]
        )
        assert metrics[name] == pytest.approx(elapsed)


@pytest.mark.parametrize("view", VIEWS)
@pytest.mark.parametrize("mode", ["a", "b"])
def test_first_interaction_uses_both_cylinder_programs(study, view, mode):
    # Use only the original, unpaused controls without a full-frame readback.
    for cache in ("next", "reuse"):
        record = _read(study / f"{view}-{mode}-{cache}/result.json")
        trace = record["trace"]
        for variant, before, after in (("pick", "pointer", "hit"), ("marking", "hit", "mark")):
            start, end = (trace["zero"] + record["page"][key] for key in (before, after))
            programs = []
            for program in trace["programs"]:
                shaders = [trace["shaders"][i] for i in program["shaders"]]
                if len(shaders) == 2 and all(s["geometry"] == "cylinders" and s["variant"] == variant for s in shaders):
                    programs.append(program)
            (program,) = programs
            calls = [e for e in trace["calls"] if e[3] == program["id"]]
            (link,) = [e for e in calls if e[0] == "linkProgram"]
            lookup = next(e for e in calls if e[0] in ("getUniformLocation", "getAttribLocation"))
            assert lookup[0] == "getUniformLocation" and lookup[4] == "uDrawId"
            assert start <= link[1] <= link[2] <= lookup[1] <= lookup[2] <= program["firstDraw"] <= end
            # These bounds describe the frozen evidence only.
            wait = lookup[2] - lookup[1]
            if cache == "next":
                assert wait > (end - start) / 2
            else:
                assert wait < 1


@pytest.mark.parametrize("view", VIEWS)
@pytest.mark.parametrize("mode", MODES)
def test_first_draw_through_click(study, view, mode):
    target = _read(study.parent / f"2026-12-16-181l-open-egl/{view}-target/result.json")
    size = 0
    for cache in ("next", "reuse"):
        folder = study / f"{view}-{mode}-{cache}"
        record = _read(folder / "result.json")
        assert record["cacheBefore"] == size
        size = record["cacheAfter"]
        assert size > 0
        assert record["changed"] >= 10
        for key in (
            "msv",
            "state",
            "xyz",
            "atomTable",
            "messages",
            "clicked",
            "clips",
            "pt",
            "mouths",
            "cut",
            "applied",
            "info",
            "browser",
        ):
            assert record[key] == target[key]
        assert {sample["gpu"] for sample in record["mem"]["framebuffers"]} == {1}
        page = record["page"]
        assert page["messages"] <= page["applied"] < page["pointer"] <= page["hit"] <= page["mark"] <= page["read"]
        if mode == "plain":
            assert "trace" not in record
        else:
            _check_draw(record, _read(folder / "metrics.json"), mode.startswith("batch"), cache == "next")


@pytest.mark.parametrize("view", VIEWS)
def test_same_first_pixels_with_and_without_intermediate_draws(study, view):
    from PIL import Image

    files = [
        study / f"{view}-{mode}-{cache}/draw.png" for mode in ("priorpx", "batchpx") for cache in ("next", "reuse")
    ]
    with Image.open(files[0]) as image:
        assert image.size == (1920, 1080)
        assert image.format == "PNG"
        assert all(high > low for low, high in image.getextrema()[:3])
    assert len({digest(f) for f in files}) == 1
