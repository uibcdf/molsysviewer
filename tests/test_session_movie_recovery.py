"""Full session replacement and lossless project editing with real systems."""

import json
import warnings
import zipfile
from contextlib import ExitStack
from hashlib import sha256

import pytest
from molsysviewer.session import SessionFormatError

import molsysviewer as msv

POSE = {"position": [0, 0, 50], "target": [0, 0, 0], "up": [0, 1, 0]}


def _keys(view):
    view.movie.add_keyframe(0, structure_index=0)
    view.movie.add_keyframe(500, structure_index=8, easing="ease-in")


def _rewrite(path, transform):
    with zipfile.ZipFile(path) as archive:
        files = {name: archive.read(name) for name in archive.namelist()}
    transform(files)
    with zipfile.ZipFile(path, "w") as archive:
        for name, data in files.items():
            archive.writestr(name, data)


@pytest.mark.parametrize("replacement", ["absent", "recorded", "untitled"])
def test_reused_session_matches_fresh_open_and_second_save(tmp_path, replacement):
    path = tmp_path / "single.msv"
    with msv.demo["dialanine"] as source:
        source.title = "Incoming"
        if replacement == "recorded":
            source.camera.set_snapshot({**POSE, "mode": "perspective"})
            source.movie.set_baseline(500, camera=POSE)
        source.save_session(path)
    if replacement == "untitled":

        def remove_title(files):
            meta = json.loads(files["manifest.json"])
            del meta["view_metadata"]
            files["manifest.json"] = json.dumps(meta)

        _rewrite(path, remove_title)

    with msv.demo["pentalanine"] as target, msv.load_session(path) as fresh:
        target.title = "Old system"
        target.camera.set_snapshot({**POSE, "mode": "orthographic"})
        _keys(target)
        assert msv.load_session(path, view=target) is target
        assert target.movie.to_dict() == fresh.movie.to_dict()
        assert target.camera.get_snapshot() == fresh.camera.get_snapshot()
        assert target.title == fresh.title
        assert target.player.n_structures == 1
        if replacement != "recorded":
            intent = target._pending_camera_intent
            assert intent is None or intent["op"] == "reset_view"
        target.save_session(tmp_path / "again.msv")
        with msv.load_session(tmp_path / "again.msv") as second:
            assert second.movie.to_dict() == fresh.movie.to_dict()
            assert second.camera.get_snapshot() == fresh.camera.get_snapshot()
            assert second.title == fresh.title


def test_rejected_session_preserves_camera_and_movie(tmp_path):
    path = tmp_path / "invalid.msv"
    with msv.demo["dialanine"] as source:
        source.save_session(path)

    def corrupt(files):
        files["state.json"] = json.dumps({**json.loads(files["state.json"]), "version": -1})

    _rewrite(path, corrupt)
    with msv.demo["pentalanine"] as target:
        _keys(target)
        target.camera.set_snapshot({**POSE, "mode": "orthographic"})
        original = target.movie.to_dict(), target.camera.get_snapshot(), target._pending_camera_intent
        with pytest.raises(ValueError):
            msv.load_session(path, view=target)
        assert (target.movie.to_dict(), target.camera.get_snapshot(), target._pending_camera_intent) == original


@pytest.mark.parametrize("mode", ["orthographic", "perspective"])
def test_native_camera_mode_survives_msv_and_msvp(tmp_path, mode):
    with msv.demo["dialanine"] as view, msv.Viewer(view) as owner:
        assert view.camera.mode is None
        view.camera.set_snapshot({"camera": {"mode": mode}})
        assert view.camera.mode == mode
        view.camera.set_snapshot({**POSE, "mode": mode})
        assert view.camera.mode == mode
        view.save_session(tmp_path / "view.msv")
        owner.save_project(tmp_path / "project.msvp")
    with msv.load_session(tmp_path / "view.msv") as restored:
        assert restored.camera.mode == mode
    with msv.load_project(tmp_path / "project.msvp") as project, project.active_view as member:
        assert member.camera.mode == mode


def test_project_keeps_legacy_movies_in_every_tab(tmp_path):
    path = tmp_path / "all.msvp"
    with ExitStack() as stack:
        system = stack.enter_context(msv.demo["pentalanine"])
        empty = stack.enter_context(msv.View())
        shape = stack.enter_context(msv.View())
        shape.shapes.add_sphere(tag="ball")
        owner = stack.enter_context(msv.Viewer(system, empty, shape))
        owner.save_project(path)
        assert not owner.project_dirty
        _keys(system)
        assert owner.project_dirty
        empty.movie.add_keyframe(0, camera=POSE)
        shape.movie.add_visibility_transition("ball", False, at_time_ms=100)
        expected = [v.movie.to_dict() for v in owner.views]
        owner.save_project(path)
        assert not owner.project_dirty
        owner.views[2].movie.add_visibility_transition("ball", True, at_time_ms=100)
        assert owner.project_dirty
        owner.views[2].movie.add_visibility_transition("ball", False, at_time_ms=100)
        assert not owner.project_dirty

    with ExitStack() as stack:
        restored = stack.enter_context(msv.load_project(path))
        for member in restored.views:
            stack.callback(member.close)
        assert [v.movie.to_dict() for v in restored.views] == expected
        assert not restored.project_dirty
        restored.views[1].movie.clear()
        assert restored.project_dirty


def test_standalone_session_warns_before_omitting_legacy_movie(tmp_path):
    path = tmp_path / "one.msv"
    with msv.demo["pentalanine"] as view:
        view.save_session(path)
        before = path.read_bytes()
        _keys(view)
        with warnings.catch_warnings():
            warnings.simplefilter("error", UserWarning)
            with pytest.raises(UserWarning, match="movie.save"):
                view.save_session(path)
        assert path.read_bytes() == before
        with pytest.warns(UserWarning, match="MSVP"):
            view.save_session(path)
        with msv.load_session(path) as restored:
            assert not restored.movie.keyframes


def test_invalid_project_movie_rejected_even_with_updated_digest(tmp_path):
    path = tmp_path / "bad.msvp"
    with msv.demo["pentalanine"] as source, msv.Viewer(source) as owner:
        _keys(source)
        owner.save_project(path)

    def corrupt(files):
        manifest = json.loads(files["manifest.json"])
        name = next(name for name in files if name.startswith("movies/"))
        movie = json.loads(files[name])
        movie["keyframes"][1]["time_ms"] = -1
        files[name] = json.dumps(movie).encode()
        manifest["members"][name] = sha256(files[name]).hexdigest()
        files["manifest.json"] = json.dumps(manifest)

    _rewrite(path, corrupt)
    with pytest.raises(SessionFormatError):
        msv.load_project(path)


def test_project_rejects_a_second_recipe_for_the_same_view(tmp_path):
    path = tmp_path / "conflicting.msvp"
    with msv.demo["dialanine"] as source, msv.Viewer(source) as owner:
        source.movie.set_baseline(500, camera=POSE)
        owner.save_project(path)

    def insert_legacy(files):
        manifest = json.loads(files["manifest.json"])
        layout = json.loads(files["viewer.json"])
        member = layout["views"][0]
        member["legacy_movie"] = True
        name = f"movies/{member['id']}.json"
        files["viewer.json"] = json.dumps(layout).encode()
        files[name] = json.dumps({"molsysmovie_version": 1, "keyframes": [{"time_ms": 0}]}).encode()
        for entry in ("viewer.json", name):
            manifest["members"][entry] = sha256(files[entry]).hexdigest()
        files["manifest.json"] = json.dumps(manifest)

    _rewrite(path, insert_legacy)
    with pytest.raises(SessionFormatError, match="conflicting"):
        msv.load_project(path)
