"""A session carries its own structure; a state document does not.

Slice 4 of issue #38, and the answer to the question `session_reproducibility.md` has
carried open since Phase 6. That document states the promise plainly -- save, close,
reload elsewhere, continue as if you had never left -- and then lists, as a known gap,
that the structure is not in the document. A state document cannot keep that promise on
its own: reopening one requires the user to already have the right structure loaded, and
to know which one it was.

`save_session` writes both. `load_session` reopens with nothing loaded first, which is
the entire difference and the only reason the format exists.
"""

from __future__ import annotations

import json
import warnings
import zipfile

import molsysmt as msm
import pytest
from molsysviewer._private import scale_budget
from molsysviewer._private.smonitor.warnings import SessionSizeWarning, StateStructureDiffersWarning
from molsysviewer.demo import demo
from molsysviewer.session import SESSION_VERSION, SessionFormatError

import molsysviewer as msv


def _mute(view):
    view.widget.send = lambda _msg: None  # type: ignore[attr-defined]
    return view


def _legacy_atom_label_session(path, *, named, damage=None):
    """Recreate the two colliding schema-2 documents measured at b6fce67b."""
    with demo["dialanine"] as seed:
        model = msm.extract(seed.molsys, structure_indices=0)
    model.topology.atoms.loc[1, "atom_name"] = "nan" if named else None
    with msv.new_view(model) as view:
        view.annotations.add("site", atom_indices=[1], tag="mark")
        view.movie.set_baseline(500, camera={"position": [0, 0, 10], "target": [0, 0, 0], "up": [0, 1, 0]})
        view.save_session(path)
    with zipfile.ZipFile(path) as archive:
        files = {key: archive.read(key) for key in archive.namelist()}
    manifest, state, movie = (json.loads(files[key]) for key in ("manifest.json", "state.json", "movie.json"))
    identity = dict(
        identity_schema=2,
        n_atoms=22,
        fingerprint="sha256:df74ed048fcf1acd966ca954f3295a90ca94bf128788b8c4c45571f531b82afc",
    )
    binding = "sha256:93941609503d7aa039af12cb764f0bfad88db982ad4e7103853c0b2dd31f6b6c"
    manifest["structure"].update(identity)
    movie["baseline"]["binding"]["fingerprint"] = binding
    for scene in (state, movie["baseline"]["scene"]):
        scene["structure"] = identity
        scene["sources"]["binding"]["fingerprint"] = binding
        scene["annotations"][0]["anchor"]["identity"][0][-1] = "nan"
    if damage == "manifest":
        manifest["structure"]["fingerprint"] = "sha256:" + "0" * 64
    if damage == "source":
        state["sources"]["binding"]["fingerprint"] = "sha256:" + "0" * 64
    if damage == "movie":
        movie["baseline"]["binding"]["fingerprint"] = "sha256:" + "0" * 64
        movie["baseline"]["scene"]["sources"]["binding"]["fingerprint"] = "sha256:" + "0" * 64
    with zipfile.ZipFile(path, "w") as archive:
        for key, data in {"manifest.json": manifest, "state.json": state, "movie.json": movie}.items():
            archive.writestr(key, json.dumps(data))
        archive.writestr("structure.h5msm", files["structure.h5msm"])
    return state


@pytest.mark.parametrize("named", [False, True])
def test_legacy_msv_uses_embedded_names_but_detached_state_cannot_guess(tmp_path, named):
    path = tmp_path / "labels.msv"
    detached = _legacy_atom_label_session(path, named=named)
    original = path.read_bytes()
    with msv.load_session(path) as restored:
        scene = restored.export_state()
        assert scene["structure"]["identity_schema"] == 3
        assert scene["annotations"][0]["anchor"]["identity"][0][-1] == ("nan" if named else None)
        assert not restored.annotations.info("mark")["broken"]
        assert restored.movie.evaluate(125)["camera"]["position"] == [0, 0, 10]
        with msv.new_view(restored.molsys) as other:
            with pytest.warns(StateStructureDiffersWarning):
                other.import_state(detached)
            assert other.annotations.info("mark")["broken"]
    assert path.read_bytes() == original


@pytest.mark.parametrize("damage", ["manifest", "source", "movie"])
def test_legacy_msv_cannot_rebind_mismatching_atom_labels(tmp_path, damage):
    path = tmp_path / "labels.msv"
    _legacy_atom_label_session(path, named=False, damage=damage)
    with pytest.raises(SessionFormatError, match="Legacy atom labels|Legacy source maps|Movie recipe"):
        msv.load_session(path)


def _saved_session(tmp_path, name="181L"):
    source = _mute(demo[name])
    source.annotations.add("site", atom_indices=[0, 1], tag="a1")
    source.regions.add(selection="atom_name=='CA'", tag="cas")
    source._ready = True  # noqa: SLF001
    source._last_camera_snapshot = {"position": [1.0, 2.0, 3.0]}  # noqa: SLF001
    path = tmp_path / "session.msv"
    source.save_session(path)
    return source, path


def test_title_is_separate_from_sources_and_optional_for_older_sessions(tmp_path):
    path = tmp_path / "named.msv"
    with msv.demo["dialanine"] as original:
        original.title = "Reference conformer"
        original.save_session(path)
        with msv.load_session(path) as reopened:
            assert reopened.title == original.title
            assert reopened.export_state().get("sources") == original.export_state().get("sources")
    with zipfile.ZipFile(path) as archive:
        files = {name: archive.read(name) for name in archive.namelist()}
    manifest = json.loads(files["manifest.json"])
    assert manifest.pop("view_metadata") == {"version": 1, "title": "Reference conformer"}
    files["manifest.json"] = json.dumps(manifest).encode()
    with zipfile.ZipFile(path, "w") as archive:
        for name, data in files.items():
            archive.writestr(name, data)
    with msv.load_session(path) as legacy:
        assert legacy.title == "Untitled"
        assert legacy.molsys.get_n_atoms() == 22


def test_a_session_reopens_with_nothing_loaded_first(tmp_path):
    """The whole point. `load_state` cannot do this and is not meant to."""
    source, path = _saved_session(tmp_path)

    restored = _mute(msv.load_session(path))

    assert restored.annotations.tags() == ["a1"]
    assert "cas" in restored.regions.tags()
    assert restored.camera.get_snapshot() == {"position": [1.0, 2.0, 3.0]}
    assert restored.regions.info("cas")["n_atoms"] == source.regions.info("cas")["n_atoms"]


def test_the_reopened_session_does_not_warn_about_its_own_structure(tmp_path):
    """The property the format depends on, and the reason it is `.h5msm`.

    If the structure did not survive the round trip byte-for-byte in the fields the
    fingerprint is taken over, a reopened session would announce that its own structure
    is not the one its own state was written for.
    """
    _, path = _saved_session(tmp_path)

    with warnings.catch_warnings():
        warnings.simplefilter("error", StateStructureDiffersWarning)
        _mute(msv.load_session(path))


def test_a_trajectory_survives_whole_after_the_size_advisory(tmp_path, monkeypatch):
    """Saving one frame would make the saved structure index meaningless."""
    monkeypatch.setattr(scale_budget, "DEFAULT_SESSION_COORDINATE_BUDGET_BYTES", 1024 * 1024)
    path = tmp_path / "trajectory.msv"
    with demo["pentalanine"] as source:
        source.player.go_to_structure(500)
        advisory = source._whole_summary_record()["session_size_warning"]
        with pytest.warns(SessionSizeWarning, match="5000 structures of 62 atoms, about 7.1 MiB") as captured:
            source.save_session(path)
        (warning,) = captured
        assert str(warning.message) == advisory
        assert warning.message.extra["coordinate_bytes"] == 7_440_000
        original_bytes = path.read_bytes()
        with warnings.catch_warnings():
            warnings.simplefilter("error", SessionSizeWarning)
            with pytest.raises(SessionSizeWarning):
                source.save_session(path)
        assert path.read_bytes() == original_bytes

    with msv.load_session(path) as restored:
        assert restored.molsys.structures.n_structures == 5000
        assert restored.player.index == 500


def test_a_small_session_has_no_size_advisory(tmp_path, monkeypatch):
    monkeypatch.setattr(scale_budget, "DEFAULT_SESSION_COORDINATE_BUDGET_BYTES", 1024 * 1024)
    path = tmp_path / "small.msv"
    with demo["dialanine"] as source, warnings.catch_warnings():
        warnings.simplefilter("error", SessionSizeWarning)
        assert "session_size_warning" not in source._whole_summary_record()
        source.save_session(path)
    assert path.is_file()


@pytest.mark.parametrize("level", ["atom", "chain", "entity"])
def test_picking_is_per_view_and_reopens_with_the_molecular_work_file(tmp_path, level):
    with demo["dialanine"] as view, demo["pentalanine"] as other:
        view.active_selection.set([3, 4])
        view.active_selection.set_picking_level(level)
        assert view.active_selection.atom_indices == [3, 4]
        assert other.active_selection.picking_level == "group"
        assert view.export_state()["view"]["picking_level"] == level
        for messages in (view._build_embedded_runtime_snapshot(), view._build_static_export_snapshot()):
            assert {"op": "set_picking_level", "level": level} in messages
        with pytest.raises(ValueError):
            view.active_selection.set_picking_level("unknown")
        with pytest.raises(ValueError):
            view.active_selection.set_picking_level("unknown", skip_digestion=True)
        path = tmp_path / "picking.msv"
        view.save_session(path)
        with msv.load_session(path) as restored:
            assert restored.active_selection.picking_level == level
            assert restored.active_selection.atom_indices == [3, 4]
            restored.active_selection.set([2])
            assert restored.active_selection.atom_indices == [2]
            legacy = restored.export_state()
            del legacy["view"]["picking_level"]
            restored.import_state(legacy)
            assert restored.active_selection.picking_level == "group"


def test_session_restores_both_trajectory_indices_and_camera_sync(tmp_path):
    primary_camera = {"position": [1.0, 2.0, 3.0], "target": [1.0, 2.0, 0.0], "up": [0.0, 1.0, 0.0]}
    with demo["pentalanine"] as source:
        with msv.new_view(source.molsys, structure_indices=list(range(9))) as view:
            view.player.go_to_structure(3)
            view.camera.set_snapshot(primary_camera)
            view.set_trajectory_comparison(8, sync_cameras=False)
            before = view.export_state()["view"]
            assert "reference_camera" not in before["trajectory_comparison"]
            for index in (True, -1, 9):
                with pytest.raises(ValueError, match="reference index"):
                    view.set_trajectory_comparison(index)
            assert view.export_state()["view"] == before
            path = tmp_path / "comparison.msv"
            view.save_session(path)

    with msv.load_session(path) as view:
        assert view.player.index == 3
        assert view.export_state()["view"]["trajectory_comparison"] == {
            "structure_index": 8,
            "sync_cameras": False,
            "reference_camera": primary_camera,
        }
        compare = next(
            msg for msg in view._build_embedded_runtime_snapshot() if msg["op"] == "set_trajectory_comparison"
        )
        assert compare["comparison"]["structure_index"] == 8
        assert compare["reference_camera"] == primary_camera
        assert [msg for msg in view._build_static_export_snapshot() if msg["op"] == "set_trajectory_comparison"] == [
            compare
        ]
        with msv.tools.extract(view, structure_indices=[8, 3]) as extracted:
            state = extracted.export_state()["view"]
            assert state["structure_index"] == 1
            assert state["trajectory_comparison"] == {
                "structure_index": 0,
                "sync_cameras": False,
                "reference_camera": primary_camera,
            }

        sent = []
        view._ready = True
        view.widget.send = sent.append
        edited = msm.extract(view.molsys, structure_indices=[8, 3, 7])
        view.apply_system_edit(edited, structure_index_map=[8, 3, 7])
        assert view.player.index == 1
        assert view.export_state()["view"]["trajectory_comparison"]["structure_index"] == 0
        compare = next(msg for msg in sent if msg["op"] == "set_trajectory_comparison")
        assert compare["comparison"] == {"structure_index": 0, "sync_cameras": False}
        edited = msm.extract(view.molsys, structure_indices=[1, 2])
        view.apply_system_edit(edited, structure_index_map=[1, 2])
        assert "trajectory_comparison" not in view.export_state()["view"]


def test_independent_comparison_keeps_its_source_axis_through_session_and_frame_extraction(tmp_path):
    with msv.demo["dialanine"] as view, msv.demo["pentalanine"] as reference:
        view.set_structure_comparison(reference.molsys, structure_index=8, reference_atom_pairs=[(2, 18)])
        original = view.export_state()["view"]["trajectory_comparison"]
        assert original["reference"]["atom_pairs"] == [[2, 18]]
        for pair in ([(2, 18), (2, 19)], [(20, 62)]):
            with pytest.raises(ValueError, match="one-to-one"):
                view.set_structure_comparison(reference.molsys, reference_atom_pairs=pair)
            assert view.export_state()["view"]["trajectory_comparison"] == original
        path = tmp_path / "independent-comparison.msv"
        view.save_session(path)
    with msv.load_session(path) as view:
        assert view.export_state()["view"]["trajectory_comparison"] == original
        with msv.tools.extract(view, structure_indices=[0]) as extracted:
            assert extracted.export_state()["view"]["trajectory_comparison"] == original
        with msv.tools.extract(view, selection=[2, 3, 4]) as extracted:
            state = extracted.export_state()
            assert state["view"]["trajectory_comparison"]["reference"] == {
                **original["reference"],
                "primary_identity": state["structure"],
                "atom_pairs": [[0, 18]],
            }
        view.set_trajectory_comparison(None)
        assert "trajectory_comparison" not in view.export_state()["view"]


def test_saving_a_session_without_a_system_says_so_instead_of_writing_one(tmp_path):
    """A session without a structure is a state document, and `save_state` writes those."""
    view = _mute(msv.View())
    path = tmp_path / "empty.msv"

    with pytest.raises(ValueError, match="save_state"):
        view.save_session(path)

    assert not path.exists()


def test_a_file_that_is_not_a_session_is_refused_by_name(tmp_path):
    path = tmp_path / "not-a-session.msv"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("something.txt", "hello")

    with pytest.raises(SessionFormatError, match="no manifest"):
        msv.load_session(path)


def test_a_session_from_a_later_build_is_refused_rather_than_half_read(tmp_path):
    _, path = _saved_session(tmp_path)
    with zipfile.ZipFile(path) as archive:
        members = {name: archive.read(name) for name in archive.namelist()}
    manifest = json.loads(members["manifest.json"])
    manifest["version"] = SESSION_VERSION + 1
    members["manifest.json"] = json.dumps(manifest).encode("utf-8")
    with zipfile.ZipFile(path, "w") as archive:
        for name, payload in members.items():
            archive.writestr(name, payload)

    with pytest.raises(SessionFormatError, match="Unsupported session version"):
        msv.load_session(path)


def test_the_manifest_says_what_is_inside_without_parsing_the_scene(tmp_path):
    """A reader -- a person, a tool, a future migration -- should not have to parse the
    scene to learn which structure the file holds."""
    source, path = _saved_session(tmp_path)

    with zipfile.ZipFile(path) as archive:
        manifest = json.loads(archive.read("manifest.json"))

    assert manifest["format"] == "molsysviewer-session"
    assert manifest["structure"]["n_atoms"] == source._molsys.get_n_atoms()  # noqa: SLF001
    assert manifest["structure"]["fingerprint"].startswith("sha256:")


def test_an_archive_that_declares_another_format_is_refused(tmp_path):
    """A zip with a manifest is not thereby a session.

    Distinct from the no-manifest case above: this one looks structurally right and is
    refused on what it says it is, which is the check a neighbouring tool's bundle would
    hit if it happened to be renamed `.msv`.
    """
    path = tmp_path / "other-tool.msv"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr(
            "manifest.json",
            json.dumps({"format": "some-other-tool", "version": SESSION_VERSION}),
        )

    with pytest.raises(SessionFormatError, match="some-other-tool"):
        msv.load_session(path)
