"""Ownership of a frozen reference through primary edits and portable output."""

import asyncio
import json

import molsysmt as msm
import numpy as np
import pytest

import molsysviewer as msv

LEFT = {"position": [0, 0, 70], "target": [0, 0, 0], "up": [0, 1, 0]}
RIGHT = {"position": [65, 0, 0], "target": [0, 0, 0], "up": [0, 1, 0]}


def _compare(view, source):
    view.camera.set_snapshot(LEFT)
    view.set_structure_comparison(
        source.molsys,
        structure_index=8,
        reference_atom_pairs=[(4, 18), (2, 3), (9, 40)],
        representation="spacefill",
        reference_camera=RIGHT,
        observation={"source": "pentalanine", "provider": "external_fit", "frame": 8},
    )
    return view.export_state()["view"]["trajectory_comparison"]


def _assert_remapped(view, original, pairs):
    state = view.export_state()
    assert state["view"]["camera"] == LEFT
    assert state["view"]["trajectory_comparison"] == {
        **original,
        "reference": {**original["reference"], "atom_pairs": pairs, "primary_identity": state["structure"]},
    }


def test_extraction_uses_native_order_for_selections_and_reference_pairs():
    with msv.demo["dialanine"] as view, msv.demo["pentalanine"] as source:
        view.active_selection.set([4])
        original = _compare(view, source)
        with view.extract(selection=[4, 2, 3]) as extracted:
            np.testing.assert_allclose(
                msv.pyunitwizard.get_value(extracted.get_coordinates(), to_unit="angstroms"),
                msv.pyunitwizard.get_value(view.get_coordinates(), to_unit="angstroms")[:, [2, 3, 4]],
            )
            assert list(extracted.active_selection.atom_indices) == [2]
            _assert_remapped(extracted, original, [[2, 18], [0, 3]])
        with view.extract(selection=[0, 1]) as unpaired:
            _assert_remapped(unpaired, original, [])
        _assert_remapped(view, original, [[4, 18], [2, 3], [9, 40]])


def test_primary_edits_preserve_only_declared_pairs_across_save_and_reopen(tmp_path):
    session = tmp_path / "edited.msv"
    with msv.demo["dialanine"] as view, msv.demo["pentalanine"] as source:
        original = _compare(view, source)
        replacement = view.molsys.extract(atom_indices=[2, 3, 4])
        permuted = msm.permute_atoms(replacement, [2, 0, 1])
        with pytest.raises(ValueError, match="injective"):
            view.apply_system_edit(permuted, atom_index_map={2: 0, 4: 0})
        _assert_remapped(view, original, [[4, 18], [2, 3], [9, 40]])
        view.apply_system_edit(permuted, atom_index_map={2: 1, 3: 2, 4: 0}, structure_index_map=[0])
        _assert_remapped(view, original, [[0, 18], [1, 3]])
        view.save_session(session)
    with msv.load_session(session) as restored:
        _assert_remapped(restored, original, [[0, 18], [1, 3]])
        restored.apply_system_edit(msm.permute_atoms(restored.molsys, [2, 1, 0]))
        assert "trajectory_comparison" not in restored.export_state()["view"]


def test_project_counts_independent_reference_motion_as_a_camera_change(tmp_path):
    with msv.demo["dialanine"] as view, msv.demo["pentalanine"] as source, msv.Viewer(view) as owner:
        _compare(view, source)
        owner.save_project(tmp_path / "pair.msvp")
        assert view._receive_reference_camera(
            {"structure_index": 8, "comparison_revision": view._trajectory_comparison_revision, "snapshot": LEFT}
        )
        assert owner.project_changes["views"][0]["changes"] == ("camera",)


def test_export_keeps_both_cameras_without_needing_the_original_tab(tmp_path):
    with msv.demo["dialanine"] as view:
        with msv.demo["pentalanine"] as source:
            original = _compare(view, source)
        view.export.html(str(tmp_path / "pair.html"), shared_runtime=str(tmp_path), inline_messages=False)
        replay = json.loads((tmp_path / "pair.html.messages.json").read_text())["messages"]
        (message,) = [msg for msg in replay if msg["op"] == "set_trajectory_comparison"]
        comparison = dict(original)
        assert message["reference_camera"] == comparison.pop("reference_camera") == RIGHT
        assert message["comparison"] == comparison and "reuse_reference_revision" not in message
        assert replay[-1]["op"] == "set_camera_snapshot" and replay[-1]["snapshot"] == LEFT


def test_single_panel_exports_refuse_comparisons_before_writing(tmp_path):
    with msv.demo["dialanine"] as view, msv.demo["pentalanine"] as source:
        original = _compare(view, source)
        path = tmp_path / "draft.png"
        path.write_bytes(b"previous")
        for export in (view.export.image, view.export.figure):
            with pytest.raises(ValueError, match="comparison"):
                export(str(path))
        with pytest.raises(ValueError, match="comparison"):
            asyncio.run(view.export.image_async(str(path)))
        with pytest.raises(ValueError, match="comparison"):
            view.export.figure_publication_set(str(tmp_path / "publication"))
        with pytest.raises(ValueError, match="comparison"):
            view.export.figure_bundle(tmp_path / "bundle", observation={"schema": "test.comparison@1"})
        assert not (tmp_path / "publication").exists() and not (tmp_path / "bundle").exists()
        with pytest.raises(ValueError, match="comparison"):
            asyncio.run(view.movie.export_async(tmp_path / "pair.html"))
        with pytest.raises(ValueError, match="comparison"):
            view.movie.export(tmp_path / "pair.mp4")
        assert path.read_bytes() == b"previous" and not (tmp_path / "pair.html").exists()
        assert view.export_state()["view"]["trajectory_comparison"] == original
        view.movie.set_baseline(1000, camera=LEFT)
        view.set_trajectory_comparison(None)
        with pytest.raises(ValueError, match="baseline without a comparison"):
            asyncio.run(view.movie.export_async(tmp_path / "pair.html"))
        assert not (tmp_path / "pair.html").exists()
