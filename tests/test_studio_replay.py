"""Replay accepted Studio actions over separate loads with independent source IDs."""

import json
import subprocess
import sys
from pathlib import Path

import molsysmt as msm
import pytest
from molsysviewer.viewer.panel_actions import dispatch_panel_action

import molsysviewer as msv

CAMERA = {"position": [10, 20, 30], "up": [0, 1, 0], "target": [1, 2, 3]}
RIGHT = {**CAMERA, "position": [-15, 18, 55]}
TITLE = """O'Brien "test"'); raise RuntimeError('injected') #\n</textarea>"""


def _load(indices=(0, 8, 3)):
    return msv.new_view(msm.systems["pentalanine"]["traj_pentalanine.h5msm"], structure_indices=list(indices))


def _analysis(view, distance="0.4 nm"):
    view.interactions.hbonds.get_buch_hbonds(name="review", structure_indices="all", distance_threshold=distance)


def _snapshot(view, kind):
    state = view.export_state()
    if kind == "movie":
        view.movie.validate()
        data = view.movie.to_dict()
        del data["baseline"]["scene"]["sources"]
        return {"recipe": data, "samples": [view.movie.evaluate(time) for time in (0, 499, 500, 1000)]}
    if kind == "legacy":
        return view.movie.to_dict()
    if kind == "filter":
        return state["interactions"]
    if kind == "figure":
        return {"figure": state["figure"], "view": state["view"]}
    return state["view"]


def _run_in_fresh_process():
    results = {}
    for kind, code in json.load(sys.stdin).items():
        with _load() as view:
            if kind == "filter":
                _analysis(view)
            variables = {"view": view}
            exec(code, variables)  # noqa: S102
            results[kind] = {"state": _snapshot(view, kind), "manifest": variables["replay"]}
    Path("recovered.json").write_text(json.dumps(results))


def test_fresh_interpreter_recovers_typed_recipes_with_independent_inputs(tmp_path):
    expected = {}
    recipes = {}

    def save(view, kind, action, **fields):
        before = view.export_state()
        recipe = dispatch_panel_action(view, {"action": action, "python_code": "raise RuntimeError", **fields})
        assert view.export_state() == before
        assert "traj_pentalanine" not in recipe and before["sources"]["records"][0]["source_id"] not in recipe
        recipes[kind] = recipe
        expected[kind] = _snapshot(view, kind)

    with _load() as view, msv.demo["dialanine"] as reference:
        view.player.go_to_structure(2)
        view.set_camera_snapshot(CAMERA)
        view.active_selection.set_picking_level("atom")
        view.set_structure_comparison(
            reference.molsys,
            reference_atom_pairs=[[4, 0], [0, 3]],
            label=TITLE,
            reference_camera=RIGHT,
            observation={"method": TITLE, "python_code": "raise RuntimeError('never run this')"},
        )
        reference.close()
        save(view, "comparison", "copy_comparison_python")
        view.set_figure_spec(
            msv.FigureSpec(scale=1.5, background="dark", illumination={"mode": "ssgi", "iterations": 16})
        )
        save(view, "figure", "copy_figure_python")

    with _load() as view:
        _analysis(view)
        obj = view.interactions.add(
            "review", tag="bonds", selection=[4, 0, 8], structure_indices=[2, 0], interaction_types=["hbond"]
        )
        obj.set_color(0xFF0000)
        obj.hide()
        save(view, "filter", "copy_interaction_filter_python", tag="bonds")

    with _load() as view:
        view.movie.add_keyframe(0, camera=CAMERA, structure_index=0)
        view.movie.add_keyframe(1000, camera=RIGHT, structure_index=2)
        save(view, "legacy", "copy_movie_python")
        view.movie.set_baseline(1000, camera=CAMERA)
        for tag, domain, prop, time, value in (
            ("turn", "camera", "pose", 1000, RIGHT),
            ("jump", "structure", "index", 500, 2),
        ):
            view.movie.add_track(
                {
                    "tag": tag,
                    "target": {"domain": domain},
                    "property": prop,
                    "keys": [{"time_ms": time, "value": value}],
                }
            )
        save(view, "movie", "copy_movie_python")

    subprocess.run(
        [sys.executable, "-B", str(Path(__file__).resolve())],
        cwd=tmp_path,
        input=json.dumps(recipes),
        text=True,
        check=True,
        timeout=120,
    )
    recovered = json.loads((tmp_path / "recovered.json").read_text())
    assert recovered.keys() == expected.keys()
    for kind, row in recovered.items():
        assert row["state"] == expected[kind], kind
        manifest = row["manifest"]
        assert manifest["binding"]["n_atoms"] == 62 and manifest["binding"]["n_structures"] == 3
        assert manifest["maps"][0]["atom_map"]["runs"] == [[0, 0, 62]]
        assert manifest["maps"][0]["structure_map"]["runs"] == [[0, 0, 1], [8, 1, 1], [3, 2, 1]]
        software = manifest["software"]
        assert software["molsysviewer"] == msv.__version__ and software["molsysmt"] == msm.__version__
        assert len(software["runtime_sha256"]) == 64
        if kind == "filter":
            assert manifest["units"]["measures"]["distance"] == "nm"
            assert manifest["analysis"]["software"]["molsysmt"] == msm.__version__
        else:
            assert manifest["units"]["camera_length"] == "angstrom"
            if kind in {"movie", "legacy"}:
                assert manifest["units"]["time"] == "ms"
    assert recovered["comparison"]["state"]["trajectory_comparison"]["reference"]["label"] == TITLE


@pytest.mark.parametrize("change", ["coordinates", "order", "map"])
def test_replay_refuses_changed_binding_or_correspondence_before_mutation(change):
    with _load() as source, _load([0, 3, 8] if change == "order" else [0, 8, 3]) as fresh:
        source.player.go_to_structure(2)
        source.set_camera_snapshot(CAMERA)
        source.set_trajectory_comparison(1)
        recipe = dispatch_panel_action(source, {"action": "copy_comparison_python"})
        if change == "coordinates":
            fresh.set_coordinates(msv.pyunitwizard.quantity([1, 2, 3], "nm"), selection=[0], structure_indices=[1])
        elif change == "map":
            state = fresh.export_state()
            state["sources"]["records"][0]["structure_map"]["runs"] = [[0, 0, 3]]
            fresh.import_state(state)
        before = fresh.export_state()
        with pytest.raises(ValueError, match="molecular input"):
            exec(recipe, {"view": fresh})  # noqa: S102
        assert fresh.export_state() == before


def test_filter_requires_current_saved_analysis_and_checks_its_content():
    with _load() as source, _load() as fresh:
        _analysis(source)
        _analysis(fresh, "0.3 nm")
        display = source.interactions.add("review", tag="hb")
        revision = source.interactions.records()[0]["query_revision"]
        display.set_filter(selection=[0, 1, 2])
        request = {"action": "copy_interaction_filter_python", "tag": "hb"}
        with pytest.raises(ValueError, match="saved filter changed"):
            dispatch_panel_action(source, {**request, "query_revision": revision})
        code = dispatch_panel_action(source, request)
        before = fresh.export_state()
        with pytest.raises(ValueError, match="different scientific analysis"):
            exec(code, {"view": fresh})  # noqa: S102
        assert fresh.export_state() == before


def test_movie_copy_requires_current_plan():
    with _load() as source:
        request = {"action": "copy_movie_python"}
        with pytest.raises(ValueError, match="Create a Movie"):
            dispatch_panel_action(source, request)
        source.movie.set_baseline(1000, camera=CAMERA)
        with pytest.raises(ValueError, match="Movie changed"):
            dispatch_panel_action(source, {**request, "revision": -1})


def test_movie_copy_rejects_untracked_source_edits():
    with _load() as source:
        source.movie.set_baseline(1000, camera=CAMERA)
        source.whole.hide()
        with pytest.raises(ValueError, match="untracked changes"):
            dispatch_panel_action(source, {"action": "copy_movie_python"})


@pytest.mark.parametrize(
    "key,reason",
    [({"layer_visibility": {"site": True}}, "visibility targets"), ({"structure_index": 3}, "outside")],
)
def test_movie_copy_rejects_unbound_legacy_targets(key, reason):
    with _load() as view:
        view.movie.add_keyframe(0, **key)
        before = view.movie.to_dict()
        with pytest.raises(ValueError, match=reason):
            dispatch_panel_action(view, {"action": "copy_movie_python"})
        assert view.movie.to_dict() == before


@pytest.mark.parametrize(
    "change,reason",
    [("environment", "untracked changes"), ("annotation", "baseline scene"), ("timeline", "empty Movie")],
)
def test_movie_replay_preserves_the_scene_and_timeline_on_conflict(change, reason):
    with _load() as source, _load() as fresh:
        source.movie.set_baseline(1000, camera=CAMERA)
        recipe = dispatch_panel_action(source, {"action": "copy_movie_python"})
        if change == "environment":
            fresh.scene.set_background("dark")
        elif change == "annotation":
            fresh.annotations.add("Keep this", atom_indices=[0])
        else:
            fresh.movie.add_keyframe(0, camera=RIGHT)
        before = (fresh.export_state(), fresh.movie.to_dict())
        with pytest.raises(ValueError, match=reason):
            exec(recipe, {"view": fresh})  # noqa: S102
        assert (fresh.export_state(), fresh.movie.to_dict()) == before


def test_copy_refuses_missing_molecular_correspondence():
    with msv.View() as empty:
        with pytest.raises(ValueError, match="source correspondence"):
            dispatch_panel_action(empty, {"action": "copy_figure_python"})


@pytest.mark.parametrize(
    "details,reason", [({}, "both viewpoints"), ({"comparison_revision": -1}, "comparison changed")]
)
def test_incomplete_and_stale_comparison_cannot_degrade_to_one_camera(details, reason):
    with _load() as source:
        source.set_camera_snapshot(CAMERA)
        source.set_trajectory_comparison(1, sync_cameras=False)
        with pytest.raises(ValueError, match=reason):
            dispatch_panel_action(source, {"action": "copy_comparison_python", **details})


if __name__ == "__main__":
    _run_in_fresh_process()
