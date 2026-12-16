"""Exercise the human trial preparation and independent file checks without scoring people."""

import csv
import os
import shutil
from copy import deepcopy
from pathlib import Path

import pytest
from devtools.benchmarks.rendering_181l import PUBLICATION, PUBLICATION_CAMERA, REFERENCE, digest, manifest
from devtools.benchmarks.rendering_181l_trials import FIGURE, STEPS, _check_camera, _check_state, check, prepare


@pytest.fixture
def data():
    if not (root := os.environ.get("MOLSYSVIEWER_RENDERING_DATA")):
        pytest.skip("Select the shared 181L trial data")
    return Path(root)


def test_trial_stimuli_are_separate_verified_and_never_overwritten(tmp_path, data):
    kit = tmp_path / "kit"
    prepare(data, kit)
    for name, filename, source in (
        ("reader", "figure.png", data / FIGURE / f"{PUBLICATION}.png"),
        ("studio", "start.msv", data / REFERENCE / "181L.msv"),
    ):
        (copy,) = (kit / name).iterdir()
        assert copy.name == filename and not copy.samefile(source)
        assert digest(copy) == digest(source)
    with (kit / "observer/studio.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    assert [(r["trial"], r["step"]) for r in rows] == [(str(i), step) for i in range(1, 6) for step in STEPS]
    assert all(not r["outcome"] and not r["silent_pose_change"] for r in rows)
    with pytest.raises(FileExistsError):
        prepare(data, kit)
    # Self-consistent directory with the wrong image cannot replace the registered one.
    shutil.copytree(data / REFERENCE, tmp_path / REFERENCE)
    changed = shutil.copytree(data / FIGURE, tmp_path / FIGURE)
    shutil.copyfile(changed / "no-legend.png", changed / f"{PUBLICATION}.png")
    (changed / "SHA256SUMS").write_text(manifest(changed, publication=True))
    with pytest.raises(ValueError, match="reference bytes"):
        prepare(tmp_path, tmp_path / "other")
    assert not (tmp_path / "other").exists()


@pytest.mark.parametrize("target", ["oxygen", "lining"])
def test_fresh_session_reader_requires_an_active_selection_and_preserves_intent(tmp_path, data, target):
    import molsysviewer as msv

    original = data / REFERENCE / "181L.msv"
    before, after = tmp_path / "before.msv", tmp_path / "after.msv"
    with msv.load_session(original) as view:
        reference = view.export_state()
        assert reference["active_selection"]["atom_indices"] == []
        atoms = [82] if target == "oxygen" else reference["regions"][0]["atom_indices"]
        view.active_selection.set(atoms)
        view.camera.set_snapshot(PUBLICATION_CAMERA.copy())
        view.save_session(before)
    with msv.load_session(before) as other:
        changed = other.export_state()
        assert changed["view"]["camera"] != reference["view"]["camera"]
        other.save_session(after)
    assert check(data, before, after, target) == changed["view"]["camera"]
    with pytest.raises(ValueError, match="active selection"):
        check(data, original, after, target)
    with pytest.raises(ValueError, match="separate saves"):
        check(data, before, before, target)
    for key, message in [
        ("sections", "cut"),
        ("shapes", "observation"),
        ("annotations", "anchor"),
        ("active_selection", "selection"),
        ("view", "frame"),
    ]:
        wrong = deepcopy(changed)
        if key == "sections":
            wrong[key][0]["normal"] = [0, 0, 1]
        elif key == "shapes":
            wall = next(s for s in wrong[key] if s["op"] == "add_pocket_surface")
            wall["options"]["mouth_atom_indices"].reverse()
        elif key == "annotations":
            wrong[key][0]["broken"] = True
        elif key == "active_selection":
            wrong[key]["identity"][0][-1] = "CA"
        else:
            wrong[key]["structure_index"] = 1
        with pytest.raises(ValueError, match=message):
            _check_state(wrong, reference, target)


@pytest.mark.parametrize("key", ["position", "up", "target", "fov", "mode"])
def test_camera_drift_is_independent_of_the_starting_pose(key):
    moved = deepcopy(PUBLICATION_CAMERA)
    if key in ("position", "target", "up"):
        moved[key][1] += 0.001
    else:
        moved[key] = 0.5 if key == "fov" else "orthographic"
    with pytest.raises(ValueError, match="Camera"):
        _check_camera(PUBLICATION_CAMERA, moved)
