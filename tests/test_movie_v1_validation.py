"""The editable and review paths must agree on well-formed v1 Movie input."""

import json

import pytest

import molsysviewer as msv


@pytest.mark.parametrize("time", [float("nan"), float("inf"), -1, True])
def test_bad_legacy_times_do_not_mutate_a_recipe(time):
    with msv.demo["dialanine"] as view:
        view.movie.add_keyframe(0, structure_index=0)
        original = view.movie.to_dict()
        for add in (
            lambda: view.movie.add_keyframe(time),
            lambda: view.movie.add_visibility_transition("site", True, at_time_ms=time),
            lambda: view.movie.add_structure_sweep(duration_ms=time, from_index=0, to_index=0),
        ):
            with pytest.raises((ValueError, TypeError)):
                add()
            assert view.movie.to_dict() == original


@pytest.mark.parametrize(
    "key",
    [
        {"time_ms": float("nan")},
        {"time_ms": float("inf")},
        {"time_ms": -1},
        {"time_ms": 0, "easing": "bad"},
        {"time_ms": 0, "structure_index": -1},
        {"time_ms": 0, "structure_index": True},
        {"time_ms": 0, "structure_index": 2**53},
        {"time_ms": 0, "layer_visibility": {"site": 0}},
        {"time_ms": 0, "extra": 42},
        {"time_ms": 0, "camera": {"target": [0, 0, 0], "up": [0, 1, 0], "position": [0, 0, float("inf")]}},
    ],
)
def test_direct_import_rejects_bad_keys_without_replacing_the_movie(tmp_path, key):
    with msv.demo["dialanine"] as view:
        view.movie.add_keyframe(0, structure_index=0)
        original = view.movie.to_dict()
        incoming = {"molsysmovie_version": 1, "keyframes": [key]}
        with pytest.raises(ValueError):
            view.movie.from_dict(incoming)
        path = tmp_path / "invalid.json"
        path.write_text(json.dumps(incoming))
        with pytest.raises(ValueError):
            view.movie.load(path)
        assert view.movie.to_dict() == original


def test_json_write_failure_keeps_previous_recipe(tmp_path, monkeypatch):
    import os

    path = tmp_path / "movie.json"
    with msv.demo["dialanine"] as view:
        view.movie.add_keyframe(0)
        view.movie.save(path)
        original = path.read_bytes()
        view.movie.add_keyframe(300)

        def interrupt(_source, target):
            assert target == path
            raise OSError("interrupted")

        monkeypatch.setattr(os, "replace", interrupt)
        with pytest.raises(OSError, match="interrupted"):
            view.movie.save(path)
        assert path.read_bytes() == original
        assert list(tmp_path.iterdir()) == [path]


def test_atomic_builders_reject_nonfinite_poses_and_unrepresentable_times():
    with msv.demo["dialanine"] as view:
        pose = {"target": [0, 0, 0], "position": [0, 0, 30], "up": [0, 1, 0]}
        view.camera.set_snapshot(pose)
        view.movie.add_keyframe(0, camera=pose)
        original = view.movie.to_dict()
        for add in (
            lambda: view.movie.add_camera_orbit(duration_ms=float("inf")),
            lambda: view.movie.add_camera_orbit(center=[float("nan"), 0, 0]),
            lambda: view.movie.add_keyframe(100, structure_index=True),
            lambda: view.movie.add_keyframe(100, structure_index=-1),
            lambda: view.movie.add_structure_sweep(to_index=3, start_time_ms=2**53 - 2, duration_ms=1),
        ):
            with pytest.raises(ValueError):
                add()
            assert view.movie.to_dict() == original


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), 2**53])
def test_playback_rejects_nonfinite_or_unrepresentable_start(bad):
    with msv.demo["dialanine"] as view:
        view.movie.add_keyframe(0)
        view.movie.add_keyframe(300)
        with pytest.raises(ValueError, match="finite"):
            view.movie.play(start_time_ms=bad)
