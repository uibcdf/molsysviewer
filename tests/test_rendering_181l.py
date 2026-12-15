"""Offline controls for the opt-in 181L software benchmark."""

import pytest
from devtools.benchmarks.rendering_181l import run, summarize


def launches():
    return [
        {
            "run": run_id,
            "browser": "test",
            "renderer": "SwiftShader",
            "size": [800, 600],
            "dpr": 1,
            "settings": {"illumination": False},
            "layers": [{"clips": 2}],
            "rgba_sha256": "a" * 64,
            "mountMs": 50 * run_id,
            "pickMs": 3 * run_id,
            "renderMs": 200 * run_id,
            "intervals": [i * run_id for i in range(100, 0, -1)],
            "webglBytes": {
                stage: {"texture": 1024, "attribute": 10 * i}
                for i, stage in enumerate(("before", "afterCapture", "afterOrbit"))
            },
        }
        for run_id in (1, 2, 3)
    ]


def test_nearest_rank_uses_each_complete_orbit_and_only_medians_for_single_events():
    assert summarize(launches()) == {
        "orbits": [
            {"median_ms": 50.5, "p95_ms": 95},
            {"median_ms": 101, "p95_ms": 190},
            {"median_ms": 151.5, "p95_ms": 285},
        ],
        "medians": {"mountMs": 100, "pickMs": 6, "renderMs": 400},
        "webgl_bytes": [{"before": 1024, "afterCapture": 1034, "afterOrbit": 1044}] * 3,
    }


@pytest.mark.parametrize("value", [float("nan"), float("inf"), 0, -1, True])
def test_orbit_rejects_invalid_measurements(value):
    samples = launches()
    samples[1]["intervals"][39] = value
    with pytest.raises(ValueError, match="timing"):
        summarize(samples)


@pytest.mark.parametrize("key", ["renderer", "browser", "size", "dpr", "settings", "layers", "rgba_sha256"])
def test_incompatible_runs_are_never_combined(key):
    samples = launches()
    samples[-1][key] = None
    with pytest.raises(ValueError, match=key):
        summarize(samples)


def test_missing_launch_or_draw_fails():
    samples = launches()
    with pytest.raises(ValueError, match="independent"):
        summarize(samples[:2])
    samples[1]["intervals"].pop()
    with pytest.raises(ValueError, match="100 draws"):
        summarize(samples)


def test_missing_textures_fail():
    samples = launches()
    del samples[0]["webglBytes"]["afterCapture"]["texture"]
    with pytest.raises(ValueError, match="WebGL"):
        summarize(samples)


def test_run_preserves_existing_evidence(tmp_path):
    with pytest.raises(FileExistsError):
        run(tmp_path, tmp_path)
