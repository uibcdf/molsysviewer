"""Guard the 181L interaction measurements independently of the browser."""

import math

import pytest
from devtools.benchmarks.interaction_receiving import _action, _camera_move, _mounts, _stats, verify


def test_introductory_inputs_do_not_count_as_steady_interactions():
    assert _stats([500, 501, *range(100, 0, -1)]) == {"first": [500, 501], "median": 50.5, "p95": 95, "maximum": 100}
    with pytest.raises(ValueError, match="100 steady"):
        _stats(list(range(101)))
    with pytest.raises(ValueError, match="independent"):
        verify(["one", "two"])


@pytest.fixture
def group_trace():
    groups = [0] * 1441
    groups[1223:1230] = [154] * 7
    groups[100:108] = [12] * 8
    rows = []
    for i in range(102):
        t = 10 * i
        g, members = (154, range(1223, 1230)) if i % 2 == 0 else (12, range(100, 108))
        rows.append(
            dict(
                event="pointerdown",
                xy=[596, 230] if i % 2 else [516, 313],
                stamp=t,
                input=t + 1,
                picked=t + 2,
                draw=t + 3,
                next=t + 4,
                active=True,
                frame=0,
                kind="element-loci",
                representation="Cartoon",
                initial={},
                current={},
                selection=dict(groups=[g], level="group", n=1, atoms=list(members), marked=list(members)),
            )
        )
    return groups, rows


def test_group_draw_matches_both_the_complete_residue_and_its_marks(group_trace):
    groups, rows = group_trace
    metrics, _, _ = _action("group", rows, groups, {}, 0, (0, 0))
    assert metrics["input_to_picked_ms"]["median"] == 1
    assert metrics["input_to_draw_ms"]["p95"] == 2
    assert metrics["input_to_next_ms"]["maximum"] == 3
    rows[-1]["selection"]["marked"].pop()
    with pytest.raises(ValueError, match="Wrong group pick"):
        _action("group", rows, groups, {}, 0, (0, 0))


@pytest.mark.parametrize(
    "change",
    [
        {"frame": 1},
        {"active": False},
        {"initial": {"other": True}},
        {"current": {"other": True}},
        {"picked": float("nan")},
        {"stamp": 1003},  # The previous action ends at 1004.
        {"stamp": 1100},
        {"next": 100},
        {"kind": "empty-loci"},
        {"representation": "Ball & Stick"},
    ],
)
def test_invalid_last_draw_cannot_be_discarded(group_trace, change):
    groups, rows = group_trace
    rows[-1].update(change)
    with pytest.raises(ValueError):
        _action("group", rows, groups, {}, 0, (0, 0))


def test_extra_controller_must_start_after_the_last_gesture_and_be_released():
    primary = dict(start=1, cell=0, output=0, hasView=True, connected=True, disposed=100)
    welcome = dict(primary, cell=3, start=91, disposed=104, sameView=False, sameModel=False)
    _mounts([primary], 1, 90)
    _mounts([primary, welcome], 1, 90)
    for change in (
        dict(start=89),
        dict(disposed=0),
        dict(sameView=True),
        dict(sameModel=True),
        dict(output=3),
        dict(cell=1),
    ):
        with pytest.raises(ValueError, match="lifetime"):
            _mounts([primary, dict(welcome, **change)], 1, 90)
    with pytest.raises(ValueError, match="count"):
        _mounts([primary, welcome, welcome], 1, 90)
    with pytest.raises(ValueError, match="controller"):
        _mounts([dict(primary, disposed=89)], 1, 90)


@pytest.mark.parametrize("op", ["orbit", "zoom"])
def test_camera_must_follow_the_requested_gesture(op):
    before = dict(position=[0, 0, 10], target=[0, 0, 0], up=[0, 1, 0])
    pos = [-10 * math.sin(0.125), 0, 10 * math.cos(0.125)] if op == "orbit" else [0, 0, 8.6]
    row = dict(initial=before, current=dict(before, position=pos), delta=-12)
    _camera_move(op, 0, row)
    with pytest.raises(ValueError, match="displacement"):
        _camera_move(op, 1, dict(row, delta=12))
    row["current"]["target"] = [1, 0, 0]
    with pytest.raises(ValueError, match="pivot"):
        _camera_move(op, 0, row)
