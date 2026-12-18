"""The configured workbench PNG recipe survives state/session restoration (#227)."""

from copy import deepcopy

import pytest

import molsysviewer as msv
from molsysviewer import FigureSpec


@pytest.fixture
def view():
    with msv.demo["dialanine"] as scene:
        yield scene


@pytest.mark.parametrize("scale", [True, float("nan"), float("inf"), float("-inf")])
def test_figure_owner_rejects_nonfinite_or_boolean_scale(scale):
    with pytest.raises(ValueError, match="finite positive"):
        FigureSpec(scale=scale)


@pytest.mark.parametrize("session", [False, True])
@pytest.mark.parametrize("lighting", [None, {"mode": "ssgi", "iterations": 64, "denoise": False}])
def test_workbench_recipe_survives_file_roundtrip(view, tmp_path, session, lighting):
    view.set_figure_spec(
        FigureSpec(scale=1.5, background="transparent", preset="publication-dark", illumination=lighting)
    )
    expected = dict(view._current_figure_spec)
    path = tmp_path / ("review.msv" if session else "review.json")
    (view.save_session if session else view.save_state)(path)
    view.set_figure_spec(FigureSpec(scale=4, background="white", illumination={"mode": "ssgi", "iterations": 4}))
    if session:
        assert msv.load_session(path, view=view) is view
    else:
        view.load_state(path)
    assert view._current_figure_spec == expected
    recipe = {"scale": 1.5, "background": "transparent", "preset": "publication-dark"}
    if lighting:
        recipe["illumination"] = lighting
    assert view.export_state()["figure"] == recipe
    for messages in (
        view._build_export_messages(),
        view.build_popup_scene_snapshot("panel"),
        view.build_popup_scene_snapshot("canvas"),
    ):
        replay = [m for m in messages if m["op"] == "set_figure_spec"]
        assert replay == [expected]
        if lighting:
            replay[0]["figure_illumination"]["iterations"] = 4
            assert view._current_figure_spec == expected


@pytest.mark.parametrize(
    "record",
    [
        [],
        {},
        {"scale": 2, "preset": "publication-light", "background": False},
        {"scale": 2, "preset": "publication-light", "background": "white", "illumination": {"mode": "ssgi"}},
        *[
            {"scale": scale, "preset": "publication-light", "background": "white"}
            for scale in (True, 0, -1, float("nan"), float("inf"), "2")
        ],
    ],
)
def test_invalid_recipe_does_not_mutate_work(view, record):
    view.annotations.add("keep", atom_indices=[0], tag="keep")
    view.set_figure_spec(FigureSpec(scale=3))
    before = view.export_state()
    invalid = deepcopy(before)
    invalid["figure"] = record
    with pytest.raises((ValueError, TypeError)):
        view.import_state(invalid)
    assert view.export_state() == before
    assert view.history.can_undo()


def test_legacy_state_and_explicit_reset_keep_existing_contracts(view):
    legacy = view.export_state()
    assert "figure" not in legacy
    view.set_figure_spec(FigureSpec(scale=1.5))
    view.import_state(legacy)
    assert view._current_figure_spec["figure_scale"] == 1.5
    view.reset_viewer()
    assert view._current_figure_spec is None


@pytest.mark.parametrize("lighting", [None, {"mode": "ssgi", "iterations": 16, "denoise": False}])
def test_copied_workbench_figure_recipe_replays_camera_and_export_settings(lighting):
    from molsysviewer.viewer.panel_actions.viewport import copy_figure_python

    with msv.demo["dialanine"] as source, msv.demo["dialanine"] as fresh:
        source.set_camera_snapshot({"position": [1, 2, 30], "up": [0, 1, 0], "target": [1, 2, 0]})
        source.set_figure_spec(
            msv.FigureSpec(scale=1.5, background="dark", preset="publication-dark", illumination=lighting)
        )
        code = copy_figure_python(source, {})
        exec(code, {"view": fresh})
        assert fresh.get_camera_snapshot() == source.get_camera_snapshot()
        assert fresh.export_state()["figure"] == source.export_state()["figure"]


def test_whole_and_figure_copy_rebuild_a_session_over_an_unstyled_source(tmp_path):
    from molsysviewer.viewer.panel_actions.viewport import copy_figure_python
    from molsysviewer.viewer.panel_actions.whole import set_whole_representation

    original, work = tmp_path / "source.msv", tmp_path / "style.msv"
    with msv.demo["pentalanine"] as scene:
        scene.set_camera_snapshot({"position": [32, -5, 60], "target": [34, 12, 9], "up": [-0.24, 1, 0]})
        assert "figure" not in scene.export_state()
        scene.save_session(original)
        set_whole_representation(scene, {"preset": "auto", "params": {"color": "#9da9b8"}})
        scene.set_figure_spec(FigureSpec(scale=1, illumination={"mode": "ssgi", "iterations": 64}))
        expected = scene.export_state()
        scene.save_session(work)
    with msv.load_session(work) as restored, msv.load_session(original) as replay:
        assert restored.export_state() == expected
        representation = restored._whole_summary_record()["representation_python"]
        recipe = copy_figure_python(restored, {})
        assert "figure" not in replay.export_state()
        exec(representation, {"view": replay})  # noqa: S102
        assert replay.export_state() == {key: value for key, value in expected.items() if key != "figure"}
        exec(recipe, {"view": replay})  # noqa: S102
        assert replay.export_state() == expected


def test_panel_illumination_is_detached_and_ordinary_projection_resets_it(view):
    from molsysviewer.viewer.panel_actions.viewport import set_figure_spec

    request = {"mode": "ssgi", "iterations": 64}
    set_figure_spec(view, {"figure_illumination": request, "figure_variants": ["transparent"]})
    request["iterations"] = 8
    state = view.export_state()
    assert state["figure"]["illumination"] == dict(mode="ssgi", iterations=64, denoise=True)
    state["figure"]["illumination"]["iterations"] = 2
    assert view.export_state()["figure"]["illumination"]["iterations"] == 64
    assert view.export_state()["figure"]["background"] == "transparent"
    set_figure_spec(view, {"figure_illumination": {"mode": "ssgi", "iterations": 64}, "figure_background": "current"})
    assert view.export_state()["figure"]["background"] == "current"
    with pytest.raises(ValueError):
        set_figure_spec(view, {"figure_illumination": {"mode": "ssgi", "iterations": 3}})
    assert view.export_state()["figure"]["illumination"]["iterations"] == 64
    set_figure_spec(view, {})
    assert "illumination" not in view.export_state()["figure"]
    assert "figure_illumination" not in view._current_figure_spec
