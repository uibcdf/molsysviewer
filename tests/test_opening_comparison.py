"""Offline safeguards for comparing scale evidence before changing defaults."""

import json
from copy import deepcopy

import pytest
from devtools.benchmarks.opening_comparison import (
    _SOURCE_MODULES,
    _compare_draws,
    _environment,
    _serializers,
    _witness,
)

from tests._jupyter_async_opening import SESSIONS


@pytest.fixture
def observation():
    return dict(
        open=dict(
            native=dict(
                viewer_id="original",
                selection=[5, 15],
                coordinates=[[1.0, 2.0, 3.0]] * 4,
                planes=[{"invert": False}],
            ),
            pick=dict(kind="element-loci", model=0, id=dict(objectId=17, instanceId=0, groupId=2)),
        ),
        scene=dict(width=1008, height=480, camera={"radius": 4}, png="a" * 64),
        fixed=dict(camera={"radius": 12}, png="b" * 64),
    )


def _draw(report, ms):
    return _witness(report), {"median_ms": {"draw": ms}, "draw_ms": [ms - 1, ms, ms + 1]}


def test_local_handles_may_change_and_an_improvement_can_miss_the_goal(observation):
    before = _draw(observation, 100)
    observation["open"]["native"]["viewer_id"] = "new"
    observation["open"]["pick"]["id"]["objectId"] = 24
    result = _compare_draws("large", before, _draw(observation, 80))
    assert result["draw_reduction_percent"] == 20
    assert result["all_candidate_draws_faster"] and not result["target_met"]
    assert _compare_draws("large", before, _draw(observation, 70))["target_met"]


@pytest.mark.parametrize(
    "key,change",
    [
        ("native", lambda r: r["open"]["native"]["selection"].reverse()),
        ("native", lambda r: r["open"]["native"]["coordinates"][0].reverse()),
        ("native", lambda r: r["open"]["native"]["planes"][0].update(invert=True)),
        ("scene", lambda r: r["scene"]["camera"].update(radius=5)),
        ("fixed", lambda r: r["fixed"].update(png="c" * 64)),
        ("pick", lambda r: r["open"]["pick"]["id"].update(groupId=3)),
    ],
)
def test_a_faster_wrong_scene_is_rejected(observation, key, change):
    before = _draw(observation, 100)
    changed = deepcopy(observation)
    change(changed)
    with pytest.raises(ValueError, match=key):
        _compare_draws("xlarge", before, _draw(changed, 40))


def test_invalid_atom_witness_or_runtime_cannot_be_compared(observation):
    observation["open"]["native"]["coordinates"][0] = [float("nan"), 2, 3]
    with pytest.raises(ValueError, match="coordinate"):
        _witness(observation)
    with pytest.raises(ValueError, match="runtime"):
        _environment({"runtime": "published"}, {"runtime": "other"})


@pytest.mark.parametrize(
    "change,reason",
    [
        (lambda r: r.update(pid=1), "Duplicate"),
        (lambda r: r.update(session=next(iter(SESSIONS.values()))[1]), "input"),
        (lambda r: r["source"].pop("molsysmt._rust"), "modules"),
        (lambda r: r["samples"]["2"].update(sha256="b" * 64), "packet"),
        (lambda r: r["samples"]["1"].update(hit_ms=-3), "timing"),
    ],
)
def test_serializer_receipts_keep_processes_sources_and_variants_separate(tmp_path, change, reason):
    sources = dict.fromkeys(_SOURCE_MODULES, "d" * 64)
    summary = dict(identity={"modules": sources}, cache_module=sources["molsysviewer.transport._topology_cache"])
    inputs = {key: h for key, (_, h) in SESSIONS.items()}
    pid = 0
    for size, (n, session) in zip(("large", "xlarge"), SESSIONS.values(), strict=True):
        for i in range(1, 4):
            pid += 1
            sample = dict(uncached_ms=10, miss_ms=12, hit_ms=i, bytes=90, sha256="a" * 64)
            trial = dict(
                pid=pid,
                n_atoms=n,
                n_structures=10,
                session=session,
                peak_rss_kib_linux=42,
                source=sources,
                samples={"1": sample, "2": sample},
            )
            (tmp_path / f"{size}-{i}.json").write_text(json.dumps(trial))
    assert _serializers(tmp_path, summary, inputs)["large"]["v2"]["hit_ms"] == 2
    path = tmp_path / "xlarge-2.json"
    trial = json.loads(path.read_bytes())
    change(trial)
    path.write_text(json.dumps(trial))
    with pytest.raises(ValueError, match=reason):
        _serializers(tmp_path, summary, inputs)
