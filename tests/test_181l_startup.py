"""Opt-in validation of the 181L startup study on the recorded host."""

import json
import os
import zipfile
from hashlib import sha256
from pathlib import Path

import pytest
from devtools.benchmarks.rendering_181l import COMPARISON, PUBLICATION, REFERENCE, canonical, digest, verified_directory


def _read(path):
    return json.loads(path.read_text())


@pytest.fixture(scope="module")
def study():
    if not (root := os.environ.get("MOLSYSVIEWER_RENDERING_DATA")):
        pytest.skip("Select the 181L startup and first pick evidence")
    return Path(root) / REFERENCE.parent / "2026-12-16-181l-startup"


@pytest.fixture(scope="module")
def controls(study):
    root = Path(os.environ["MOLSYSVIEWER_RENDERING_DATA"])
    previous = study.parent / "2026-12-16-181l-open-egl"
    result = {}
    for name, location, stem in (
        ("ordinary", REFERENCE, "181L"),
        ("publication", COMPARISON / "publication-egl", PUBLICATION),
    ):
        session = verified_directory(root, location, publication=name == "publication") / f"{stem}.msv"
        target = _read(previous / f"{name}-target/result.json")
        assert digest(session) == target["msv"]
        with zipfile.ZipFile(session) as archive:
            state = json.loads(archive.read("state.json"))
        result[name] = target, state
    return result


def test_same_six_providers_and_declared_tools(study):
    inputs = _read(study / "inputs.json")
    registry = _read(study / "registry.json")
    original = _read(study / "plugins.json")
    pilot = _read(study / "pilot-plugins.json")
    assert original.keys() == pilot.keys()
    assert [name for name in original if original[name] != pilot[name]] == ["molsysviewer_molsysmt.tools"]
    providers = registry["providers"]
    sources = {entry["value"] for entry in inputs["environment_addon_entry_points"]}
    assert len(sources) == 4
    assert sources | set(registry["known"]) == set(providers.values())
    assert sources & set(registry["known"]) == {"molsysviewer_pharmacophoremt"}
    assert providers["molsysmt"] == "molsysviewer_molsysmt.tools"
    assert sorted(providers) == registry["enabled"] == registry["available"] == registry["active"]
    assert len(providers) == 6
    assert len(registry["specs"]["molsysmt"]["panels"]) == 9
    assert sum(len(spec["panels"]) for spec in registry["specs"].values()) == 26


@pytest.mark.parametrize("run", ["dc-detail-ordinary", "cd-detail-ordinary", "direct-detail-publication"])
def test_discovery_registers_each_provider_once(study, run):
    record = _read(study / run / "result.json")
    events = record["timers"]
    declared = _read(study / "registry.json")
    assert record["registry"] == sha256(canonical(declared)).hexdigest()
    for action, expected in (
        ("load", [entry["value"] for entry in record["entryPoints"]]),
        ("register_module", declared["providers"].values()),
        ("_load_addon_spec_from_module", declared["providers"].values()),
    ):
        assert sorted(e["label"] for e in events if e["action"] == action) == sorted(expected)
    (discovery,) = [e for e in events if e["action"] == "_load_discovery_sources"]
    for event in events:
        if event["action"] != "_addon_entry_points":
            assert discovery["start"] <= event["start"] <= event["end"] <= discovery["end"]


@pytest.mark.parametrize("scene", ("ordinary", "publication"))
@pytest.mark.parametrize("repeat", "abc")
@pytest.mark.parametrize("mode", ("direct", "dc", "cd", "base", "pilot"))
def test_conversion_and_discovery_keep_the_same_session(study, controls, scene, repeat, mode):
    target, state = controls[scene]
    registry = _read(study / "registry.json")
    observation = _read(study / f"{mode}-{scene}-{repeat}/result.json")
    assert observation["scene"] == scene
    assert observation["registry"] == sha256(canonical(registry)).hexdigest()
    assert observation["entryPoints"] == _read(study / "inputs.json")["environment_addon_entry_points"]
    for view in observation["views"]:
        assert view["tools"] == view["enabled"] == registry["available"]
        assert view["state"] == observation["saved"] == target["state"]
        assert view["messages"] == target["messages"]
        assert view["annotations"] == sha256(canonical(state["annotations"])).hexdigest()
        assert view["selection"] == state["active_selection"]
        assert view["camera"] == state["view"]["camera"]
        assert view["section"] == [target["cut"]]
        assert view["lining"] == target["clicked"]
        assert view["mouths"] == target["mouths"]

    samples = observation["samples"]
    if mode in ("base", "pilot"):
        assert len(observation["views"]) == 1
        assert observation["early"] is (mode == "base")
        assert observation["closed"] and observation["atomCount"] == 1441
        expected = ["read", "export", "tools", "get", "repeat", "other"]
    else:
        assert len(observation["views"]) == 3
        order = {"dc": ["discover", "convert"], "cd": ["convert", "discover"], "direct": []}
        expected = order[mode] + ["read", "export"] * 3
    assert [s["label"] for s in samples] == expected
    assert observation["initial"] == dict(discovered=False, reader=False, deferred=[], failures=[], registered=[])
    previous = 0
    for i, sample in enumerate(samples):
        after = sample["after"]
        assert previous <= sample["start"] <= sample["end"]
        previous = sample["end"]
        assert not after["deferred"] and not after["failures"]
        assert after["reader"] is (i > 0 or mode != "dc")
        assert after["discovered"] is (i > 0 or mode != "cd")
        assert after["registered"] == (registry["available"] if after["discovered"] else [])


@pytest.mark.parametrize("series", ["ordinary-observed", "publication-observed", "publication-before"])
def test_collection_at_the_third_export(study, controls, series):
    folder = study / series
    target, _ = controls[series.partition("-")[0]]
    previous = None
    for i in (1, 2, 3):
        item = _read(folder / f"open-{i}.json")
        assert item["cacheBefore"] == (previous if i == 3 else 0)
        previous = item["cacheAfter"]
        assert previous > 0 and item["changed"] >= 10
        for key in (
            "messages",
            "state",
            "msv",
            "clicked",
            "clips",
            "pt",
            "applied",
            "cut",
            "mouths",
            "xyz",
            "atomTable",
        ):
            assert item[key] == target[key]

    trace = _read(folder / "cost.json")
    events = trace["events"]
    pair = ["load_session", "_build_export_messages"]
    intervention = series == "publication-before"
    expected = pair * 3
    if intervention:
        expected.insert(-1, "collect")
    assert [name for name, _, _ in events] == expected
    # Test where the recorded pause fell. The collector's schedule is not an API guarantee.
    _, start, end = events[-2 if intervention else -1]
    (pause,) = [p for p in trace["collections"] if start <= p["start"] <= p["end"] <= end]
    assert pause["collected"] > 0 and pause["uncollectable"] == 0
    stack = [fn for _, fn in pause["stack"]]
    if intervention:
        assert "_build_export_messages" not in stack
        assert end <= events[-1][1]
        assert all(p["end"] <= events[-1][1] for p in trace["collections"])
    else:
        assert "_build_export_messages" in stack
