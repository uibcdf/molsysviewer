"""Check the isolated 181L depth experiment against the original wall and native pixel controls."""

import json
import os
from pathlib import Path

import pytest
from devtools.benchmarks.rendering_181l import REFERENCE, digest


def _read(path):
    return json.loads(path.read_text())


@pytest.fixture(scope="module")
def study():
    if not (data := os.environ.get("MOLSYSVIEWER_RENDERING_DATA")):
        pytest.skip("Select the 181L depth and first draw evidence")
    return Path(data) / REFERENCE.parent / "2026-12-17-181l-depth-egl"


def test_same_installed_molstar_and_control(study):
    inputs = _read(study / "inputs.json")
    previous = _read(study.parent / "2026-12-16-181l-draw-egl/inputs.json")
    for key in ("installed_molstar", "harness", "imports", "provider_check", "provider_base", "molsysmt"):
        assert inputs[key] == previous[key]
    assert inputs["pilot"] != inputs["harness"]
    control = _read(study / "base-inputs.json")
    experimental = _read(study / "depth-inputs.json")
    assert (
        control.keys()
        == experimental.keys()
        == {
            "lib/mol-gl/renderer.js",
            "lib/mol-canvas3d/helper/shader-manager.js",
            "lib/mol-gl/webgl/resources.js",
        }
    )
    for path, file in control.items():
        trial = experimental[path]
        assert file["original"] == trial["original"]
        assert file["consumed"] == file["control"] == trial["control"] != trial["consumed"]


@pytest.mark.parametrize("view", ["ordinary", "publication"])
@pytest.mark.parametrize("repeat", ["px", "-a", "-b"])
@pytest.mark.parametrize("variant", ["base", "filter"])
def test_cylinder_depth_during_replay(study, view, repeat, variant):
    target = _read(study.parent / f"2026-12-16-181l-open-egl/{view}-target/result.json")
    name = f"{view}-{variant}{repeat}"
    assert _read(study / "inputs.json")["pairs"].count(name) == 1
    size = 0
    for cache in ("next", "reuse"):
        folder = study / f"{name}-{cache}"
        record = _read(folder / "result.json")
        assert record["cacheBefore"] == size
        size = record["cacheAfter"]
        assert size > 0
        for key in (
            "browser",
            "info",
            "msv",
            "atomTable",
            "xyz",
            "state",
            "messages",
            "pt",
            "clicked",
            "cut",
            "clips",
            "mouths",
            "applied",
        ):
            assert record[key] == target[key]
        assert len(set(record["clicked"])) == 53 and record["changed"] >= 10
        assert {sample["gpu"] for sample in record["mem"]["framebuffers"]} == {1}
        page = record["page"]
        assert page["messages"] <= page["applied"] < page["pointer"] <= page["hit"] <= page["mark"] <= page["read"]
        trace = record["trace"]
        assert trace["parallel"]
        assert (
            len(
                [
                    d
                    for d in trace["draws"]
                    if page["messages"] <= d[0] - trace["zero"] <= page["applied"] and not any(d[2:])
                ]
            )
            == 1
        )
        timings = _read(folder / "metrics.json")
        assert timings["applied"] == page["applied"]
        assert timings["wait"] == pytest.approx(page["applied"] - page["messages"])
        assert timings["pick"] == pytest.approx(page["hit"] - page["pointer"])
        assert timings["mark"] == pytest.approx(page["mark"] - page["hit"])

        # The pilot skips links. Mol* still submitted the two shader pairs.
        shaders = trace["shaders"]
        depth = {s["id"] for s in shaders if s["variant"] == "depth" and s["geometry"] == "cylinders"}
        assert len(depth) == 4 and all(shaders[i]["end"] >= shaders[i]["begin"] for i in depth)
        attachments = [p for p in trace["programs"] if depth.intersection(p["shaders"])]
        assert len(attachments) == (2 if variant == "base" else 0)
        assert all(not p.get("uses") and not p.get("draws") for p in attachments)
        assert any(
            p.get("draws")
            and all(
                shaders[i]["geometry"] == "cylinders" and shaders[i]["variant"] == "colorWboit" for i in p["shaders"]
            )
            for p in trace["programs"]
            if p["shaders"]
        )
        if repeat == "px":
            original = study.parent / f"2026-12-16-181l-draw-egl/{view}-priorpx-next/draw.png"
            assert digest(folder / "draw.png") == digest(original)


@pytest.mark.parametrize("case", ["first-cpu", "first-gpu", "cpu", "gpu", "gpu-b", "gpu-c"])
def test_shared_depth_becomes_available_when_one_cylinder_changes_opacity(study, case):
    immediate = case.startswith("first-")
    images = {}
    for variant in ("base", "filter"):
        folder = study / f"{case}-{variant}"
        result = _read(folder / "result.json")
        assert result["remaining"] == 0 and not result["errors"]
        assert result["provider"] == variant
        if "gpu" in case:
            assert set(result["gpus"]) == {1}
            assert int((folder / "cache-bytes.txt").read_text()) == 0
        else:
            assert "SwiftShader" in result["renderer"]
        stages = result["stages"]
        assert len(stages) == (10 if immediate else 11)
        by_name = {s["name"]: s for s in stages}
        assert len(by_name) == len(stages)
        ids = by_name["opaque"]["ids"]
        assert len(ids) == 2 and len(set(ids)) == 1
        for stage in stages:
            assert stage["ids"] == ids
            assert digest(folder / f"{stage['name']}.png") == stage["png"]
        for name in ("opaque", "opaque-export", "opaque-restored"):
            assert by_name[name]["ready"] == [variant == "base"] * 2
            assert by_name[name]["uses"] == 0
        assert by_name["mixed"]["ready"] == [True, True]
        assert by_name["mixed"]["uses"] > 0
        assert by_name["mixed-export"]["uses"] > by_name["mixed"]["uses"]
        pixels = images[variant] = {name: s["png"] for name, s in by_name.items()}
        assert pixels["mixed"] == pixels["unmarked"] != pixels["marked"]
        assert pixels["marked"] == pixels["marked-restored"]
        assert pixels["opaque-restored"] == pixels["opaque-again"] != pixels["mixed"]
        if not immediate:
            assert result["opacityUpdate"] >= 0 and by_name["mixed"]["drawMs"] >= 0
            assert pixels["opaque"] == pixels["opaque-restored"] == pixels["opaque-export"]
            assert pixels["mixed"] == pixels["mixed-export"]
    assert images["filter"] == images["base"]
