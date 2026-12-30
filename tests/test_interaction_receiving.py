"""Guard the 181L interaction measurements independently of the browser."""

import math
import runpy
from pathlib import Path

import pytest
from devtools.benchmarks.interaction_receiving import _action, _camera_move, _mounts, _stats, _studio_actions, verify
from devtools.benchmarks.studio_layers import _geometry, _markers, _pane, receive_layers


@pytest.mark.parametrize(
    "profile, expected",
    [
        ("startup", None),
        ("interaction", "trial.selection('atom')"),
        ("interaction-layers", "comparison=False"),
        ("interaction-comparison", "comparison=True"),
        ("studio-interaction", "trial.add_regions()"),
        ("studio-layers", "comparison=False"),
        ("studio-comparison", "comparison=True"),
    ],
)
def test_notebook_profiles_keep_the_same_cold_cell_and_close_the_owning_view(profile, expected, tmp_path, monkeypatch):
    monkeypatch.setenv("MOLSYSVIEWER_STARTUP_CASE", "dialanine")
    folder = Path(__file__).parent
    assert profile in runpy.run_path(str(folder / "_jupyter_live_capture.py"))["_STARTUP_PROFILES"]
    fixture = runpy.run_path(str(folder / "_jupyter_startup.py"))
    cells = fixture["notebook_cells"](tmp_path, {}, profile=profile)
    for cell in cells:
        compile(cell, "notebook", "exec")
    assert "trial.view.close()" in cells[-1]
    if profile == "startup":
        assert "dialanine" in cells[0] and len(cells) == 2
    else:
        assert "181l" in cells[0] and len(cells) == (5 if profile.startswith("interaction-") else 4)
        assert expected in "\n".join(cells[1:3])
        if profile.startswith("studio-"):
            assert cells[2] == "trial.selection('region')"
            assert ("add_layers" in cells[1]) == (profile != "studio-interaction")
        else:
            assert cells[-3].startswith("trial.selection('group')")
            assert cells[-2] == "trial.selection('atom')"
            assert ("add_layers" in cells[1]) == (profile != "interaction")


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


@pytest.mark.parametrize("split", [False, True])
def test_layer_changes_the_hit_before_expansion_to_a_group(group_trace, split):
    groups, rows = group_trace
    groups[16:24] = [2] * 8
    for i, row in enumerate(rows):
        row.update(bytes=128, main={"draw": row["draw"]}, sources=list(range(100, 108)))
        if split:
            row["xy"][0] -= 252
        if i % 2 == 0:
            row.update(sources=[20], representation="Ball & Stick")
            row["selection"].update(groups=[2], atoms=list(range(16, 24)), marked=list(range(16, 24)))

    def check():
        return _action(
            "group", rows, groups, {}, 0, (0, 0), profile="interaction-comparison" if split else "interaction-layers"
        )

    assert check()[2] == 1014
    rows[-2]["sources"] = [19]  # Same group and highlight, wrong hit.
    with pytest.raises(ValueError, match="native group"):
        check()
    rows[-2]["sources"] = [20]
    rows[-2]["xy"][0] += 252
    with pytest.raises(ValueError, match="Unverified"):
        check()


def test_comparison_motion_waits_for_a_new_matching_reference_draw():
    home = dict(position=[0, 0, 10], target=[0, 0, 0], up=[0, 1, 0])
    left = dict(home, position=[-10 * math.sin(0.125), 0, 10 * math.cos(0.125)])
    rows = []
    for i in range(102):
        t = 10 * i
        end = left if i % 2 == 0 else home
        rows.append(
            dict(
                event="pointermove",
                xy=[223 if i % 2 == 0 else 220, 240],
                active=True,
                frame=0,
                stamp=t,
                input=t + 1,
                draw=t + 3,
                next=t + 4,
                main={"draw": t + 3},
                bytes=128,
                initial=home if i % 2 == 0 else left,
                current=end,
                reference=dict(draw=t + 5, camera=end),
            )
        )

    def check():
        return _action("orbit", rows, [], home, 0, (0, 0), profile="interaction-comparison")

    stats, _, last = check()
    assert last == 1015 and stats["input_to_reference_ms"]["p95"] == 4
    for change in (dict(draw=1015, camera=left), dict(draw=1010, camera=home), dict(draw=1011, camera=left)):
        rows[-1]["reference"] = change
        with pytest.raises(ValueError, match="reference"):
            check()
    rows[-1]["reference"] = dict(draw=1015, camera=home)
    rows[-2]["reference"]["draw"] = 1011
    with pytest.raises(ValueError, match="Unverified"):
        check()


def test_reference_needs_the_actual_native_selection():
    row = dict(partner=dict(stored=[606], atoms=[606]))
    _markers(row, [606], True)
    row["partner"]["atoms"] = [1299]
    with pytest.raises(ValueError, match="markers"):
        _markers(row, [606], True)


def test_extra_controller_must_start_after_the_last_gesture_and_be_released():
    primary = dict(start=1, cell=0, output=0, hasView=True, connected=True, disposed=100)
    welcome = dict(primary, cell=3, start=91, disposed=104, sameView=False, sameModel=False)
    _mounts([primary], 1, 90)
    _mounts([primary, welcome], 1, 90)
    _mounts([primary, dict(welcome, cell=4)], 1, 90, close_cell=4)
    with pytest.raises(ValueError, match="lifetime"):
        _mounts([primary, welcome], 1, 90, close_cell=4)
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


@pytest.fixture
def strip_trace():
    """Synthetic clocks and overlapping groups for the offline verifier only."""
    axis = [i // 8 for i in range(24)] + list(range(3, 302)) + [301] * 1118
    windows = [list(range(16)), list(range(8, 24))]
    regions = [
        dict(tag=tag, component=ids, indices=ids, visible=["ball-and-stick"])
        for tag, ids in zip(("first", "second"), windows, strict=True)
    ]
    labels = [["MET 1", "Regions: first"], ["ASN 2", "Regions: first, second"], ["ILE 3", "Regions: second"]]
    cards = [["first", "false", "true"], ["second", "false", "true"]]
    rows = []
    for i in range(102):
        j = i % 2
        groups = [j, j + 1]
        for kind, data in (
            ("system", dict(count=302, marks=labels, points=[[500, 300], [500, 330], [500, 360]])),
            (
                "range",
                dict(level="group", preview=groups, groups=groups, released=True, atoms=windows[j], marked=windows[j]),
            ),
            ("regions", dict(cards=cards)),
        ):
            t = 10 * len(rows)
            rows.append(
                dict(
                    kind=kind,
                    start=j,
                    active=True,
                    frame=0,
                    stamp=t,
                    down=t + 1,
                    up=t + 2,
                    ready=t + 4,
                    next=t + 7,
                    bytes=10,
                    **data,
                )
            )
    witness = dict(view="A", level="group", atoms=windows[1], groups=[1, 2], group_by_atom=axis)
    scene = dict(regions=regions, bytes=10, camera="fixed")
    return rows, witness, "A", scene, dict(scene, bytes=12), 0


def test_overlapping_regions_and_system_timing(strip_trace):
    metrics, last = _studio_actions(*strip_trace)
    assert last == 3057
    assert metrics["system"]["up_to_ready_ms"]["p95"] == 2
    assert metrics["system"]["up_to_next_ms"]["p95"] == 5
    assert metrics["system"]["ready_to_next_ms"]["p95"] == 3
    assert metrics["range"]["stamp_to_next_ms"]["median"] == 7
    assert metrics["regions"]["down_to_next_ms"]["first"] == [6, 6]
    rows, witness, *_ = strip_trace
    witness["atoms"] = rows[1]["atoms"]
    with pytest.raises(ValueError, match="kernel selection"):
        _studio_actions(*strip_trace)


@pytest.mark.parametrize(
    "index,change",
    [
        (-3, {"count": 301}),
        (-3, {"marks": []}),
        (-3, {"points": [[500, 300], [500, 330], [500, 357]]}),
        (-2, {"preview": [0, 1]}),
        (-2, {"marked": list(range(16))}),
        (-2, {"atoms": list(range(16))}),
        (-2, {"released": False}),
        (-2, {"frame": None}),
        (-2, {"timeout": True}),
        (-2, {"ready": float("inf")}),
        (-1, {"up": 0}),
        (-1, {"cards": []}),
        (-1, {"bytes": 1_171_167_497}),
    ],
)
def test_incorrect_studio_result_invalidates_the_launch(strip_trace, index, change):
    strip_trace[0][index].update(change)
    with pytest.raises(ValueError):
        _studio_actions(*strip_trace)


def test_correct_labels_cannot_hide_an_incorrect_native_region(strip_trace):
    rows, witness, view, scene, after, last = strip_trace
    with pytest.raises(ValueError, match="Changed Studio scene"):
        _studio_actions(rows, witness, view, scene, dict(after, camera="moved"), last)
    with pytest.raises(ValueError, match="100 steady"):
        _studio_actions(rows[:18], witness, view, scene, after, last)
    first, second = scene["regions"]
    first["component"] = second["component"]
    with pytest.raises(ValueError, match="native component"):
        _studio_actions(*strip_trace)


@pytest.mark.parametrize("profile", ["studio-layers", "studio-comparison"])
def test_extended_studio_profiles_must_match_the_actual_panes(tmp_path, profile):
    with pytest.raises(ValueError, match="Missing overlay evidence"):
        receive_layers(tmp_path, profile, {}, [], {}, {})
    (tmp_path / "layers.json").write_text("{}", encoding="utf-8")
    report = {"beforeLayers": {"partner": {}} if profile == "studio-layers" else {}, "afterLayers": {}}
    with pytest.raises(ValueError, match="requested Studio scene"):
        receive_layers(tmp_path, profile, {}, [], report, {"modules": {}})


def test_split_screen_checks_each_atom_against_the_actual_viewport():
    camera = dict(mode="perspective", position=[0, 0, 10], target=[0, 0, 0], up=[0, 1, 0], fov=math.pi / 2)
    pane = dict(camera=camera, viewport=[504, 504, 480], width=1008, draw=1, near=1, far=15)
    _pane(pane, pane["viewport"], camera, [[0, 0, 0], [10, 0, 0]])
    for clipped in ([0, 0, 9.1], [0, 0, -6], [11, 0, 0], [0, -11, 0]):
        with pytest.raises(ValueError, match="frustum"):
            _pane(pane, pane["viewport"], camera, [[0, 0, 0], clipped])
    with pytest.raises(ValueError, match="pane"):
        _pane(pane, [0, 504, 480], camera, [[0, 0, 0]])


def test_horizontal_orbit_projects_depth_along_the_camera_axis():
    camera = dict(mode="perspective", position=[6, 0, 8], target=[0, 0, 0], up=[0, 1, 0], fov=math.pi / 2)
    pane = dict(camera=camera, viewport=[504, 504, 480], width=1008, draw=1, near=1, far=15)
    _pane(pane, pane["viewport"], camera, [[0, 0, 0], [8, 0, -6]])
    for clipped in ([4.5, 0, 8], [2, 0, -13], [-5, 0, 8]):
        with pytest.raises(ValueError, match="frustum"):
            _pane(pane, pane["viewport"], camera, [clipped])


def test_contact_geometry_preserves_indices_positions_and_reference():
    pair = [1, 0]
    xyz = [[1, 2, 3], [1, 2, 4]]
    edge = dict(source_atom_pair=pair, atom_indices=pair, atom_index_space="source", entity_ref={"id": 0})
    proof = dict(
        links=[[xyz[1], xyz[0], edge]],
        edges=[["mesh", 3, True]],
        lining=[["mesh", 3, True]],
        label=dict(custom="Benzene", text="Benzene", tag="ring-label", kind="label", atoms=[1], geometry=["text"]),
        colours=[
            [
                "spheres",
                "groupInstance",
                [6, 38, 63, 35, 159, 149, 152, 136, 170, 255, 221, 86, 35, 159, 149, 6, 38, 63],
            ]
        ],
    )
    _geometry(proof, xyz, [pair], [1])
    for change in (dict(entity_ref={"id": 1}), dict(atom_indices=[0, 1]), dict(atom_index_space="display")):
        altered = dict(proof, links=[[xyz[1], xyz[0], dict(edge, **change)]])
        with pytest.raises(ValueError, match="contact"):
            _geometry(altered, xyz, [pair], [1])
    with pytest.raises(ValueError, match="contact"):
        _geometry(proof, xyz[::-1], [pair], [1])
    with pytest.raises(ValueError, match="lining"):
        _geometry(dict(proof, lining=[["mesh", 3, False]]), xyz, [pair], [1])
    proof["colours"][0][2][6] = 0
    with pytest.raises(ValueError, match="colours"):
        _geometry(proof, xyz, [pair], [1])
