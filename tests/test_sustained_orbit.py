"""Check orbit receipt integrity independently of browser speed."""

import math

import pytest
from devtools.benchmarks.sustained_orbit import summarize_orbit


@pytest.fixture
def orbit():
    def camera(x):
        # A radius of ten around a nonzero target. Every 6 px turn is 1/8 rad.
        return {
            "position": [1 - 10 * math.sin(x / 48), 2, 3 + 10 * math.cos(x / 48)],
            "up": [0, 1, 0],
            "target": [1, 2, 3],
        }

    path = ([*range(0, 72, 6), *range(72, 0, -6)] * 5) + [0]
    return dict(
        before=camera(0),
        after=camera(0),
        dpr=1,
        width=1488,
        height=480,
        commanded=path,
        inputs=[dict(time=16 * i + 1, stamp=16 * i, x=x, y=0) for i, x in enumerate(path)],
        draws=[dict(received=i + 1, time=16 * i + 3, camera=camera(x)) for i, x in enumerate(path) if i],
    )


def test_tilted_181l_camera_matches_the_first_observed_six_pixel_drag():
    from devtools.benchmarks.sustained_orbit import _matches

    initial = dict(target=[26, 7, 4], up=[0, 1, 0], position=[40, 2, 55])
    drawn = dict(
        target=[26, 7, 4], up=[0.01150956, 0.99993088, -0.00240133], position=[33.50400294, 2.03901166, 56.35531047]
    )
    assert _matches(drawn, initial, 6)
    assert not _matches(dict(drawn, up=initial["up"]), initial, 6)
    assert not _matches(drawn, initial, -6)


def test_orbit_distinguishes_coalesced_work_from_event_delivery(orbit):
    initial = orbit["before"]
    full = summarize_orbit(orbit, initial)
    assert full["changed_draws"] == full["moves"] == 120
    assert full["draw_interval_ms"]["p95"] == 16
    orbit["draws"] = orbit["draws"][1::2]
    grouped = summarize_orbit(orbit, initial)
    assert grouped["moves"] == 120 and grouped["changed_draws"] == 60
    assert grouped["input_interval_ms"]["p95"] == 16
    assert grouped["draw_interval_ms"]["p95"] == 32
    assert grouped["delivery_ms"]["p95"] == 1
    assert grouped["latest_input_to_draw_ms"]["p95"] == 2


def test_scheduled_drag_preserves_delivered_positions_across_combined_pointer_moves(orbit):
    orbit["sent"] = [1000 * i / 60 for i in range(1, 121)]
    orbit["inputs"].pop(1)
    orbit["draws"].pop(0)
    for row in orbit["draws"]:
        row["received"] -= 1
    summary = summarize_orbit(orbit, orbit["before"])
    assert (summary["commands"], summary["moves"], summary["changed_draws"]) == (120, 119, 119)
    assert summary["elapsed_to_last_command_ms"] == 2000
    assert summary["command_interval_ms"]["p95"] == 16.667
    orbit["inputs"][4]["x"] = 17
    with pytest.raises(ValueError, match="commanded path"):
        summarize_orbit(orbit, orbit["before"])


def test_invalid_clock_or_repeated_camera_cannot_be_counted_as_movement(orbit):
    orbit["sent"] = [10, 20]
    with pytest.raises(ValueError, match="Incomplete orbit command clock"):
        summarize_orbit(orbit, orbit["before"])
    orbit["sent"] = [0] * 120
    with pytest.raises(ValueError, match="Nonmonotonic"):
        summarize_orbit(orbit, orbit["before"])
    del orbit["sent"]
    orbit["draws"] = orbit["draws"][23::24]
    with pytest.raises(ValueError, match="Repeated camera"):
        summarize_orbit(orbit, orbit["before"])


@pytest.mark.parametrize(
    "fault", ["width", "axis", "time", "origin", "draw", "offset", "command", "vector", "nonfinite"]
)
def test_orbit_rejects_invalid_surface_geometry_and_nonphysical_clock(orbit, fault):
    if fault == "width":
        orbit["width"] = 1008
    elif fault == "axis":
        orbit["before"]["up"] = [0, 0, 1]
    elif fault == "time":
        orbit["inputs"][5]["time"] = True
    elif fault == "origin":
        orbit["inputs"][0]["stamp"] = 2
    elif fault == "draw":
        orbit["draws"][9]["time"] = float("inf")
    elif fault == "offset":
        orbit["inputs"][1]["y"] = False
    elif fault == "command":
        orbit["commanded"][0] = False
    elif fault == "vector":
        orbit["draws"][0]["camera"]["up"][1] = True
    else:
        orbit["draws"][0]["camera"]["up"][2] = float("nan")
    with pytest.raises(ValueError):
        summarize_orbit(orbit, orbit["before"])


@pytest.mark.parametrize("field", ["pivot", "position", "missing", "foreign", "input", "time", "dpr", "delivery"])
def test_orbit_rejects_incomplete_or_misassigned_draws(orbit, field):
    row = orbit["draws"][18]
    if field == "pivot":
        row["camera"]["target"][0] += 1
    elif field == "position":
        row["camera"]["position"][2] += 0.1
    elif field == "missing":
        orbit["draws"].pop()
    elif field == "foreign":
        row["received"] -= 1
    elif field == "input":
        orbit["inputs"][45]["x"] += 1
    elif field == "time":
        row["time"] += 30
    elif field == "delivery":
        orbit["inputs"][3]["stamp"] = float("nan")
    else:
        orbit["dpr"] = 2
    with pytest.raises(ValueError):
        summarize_orbit(orbit, orbit["before"])
