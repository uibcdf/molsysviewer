"""A focus overlay survives a save, and comes back as a focus.

Slice 3 of issue #38. `styles.focus()` is not a camera move -- `camera.focus_selection`
is, and slice 2's `view.camera` already carries it. A style focus puts a *visible
representation* on the scene and leaves it there, realised as a region (Contract V) and
remembered in the styles manager's focus registry.

Until this, whether that survived a save depended on whether the user had named it: the
pattern that excluded "transient" regions from the document matched auto-generated tags
alone, so `focus1` was dropped and `tag="mine"` was kept. Neither branch was right --
the first lost the overlay, the second returned it as an ordinary region that
`clear_focus` could no longer remove.
"""

from __future__ import annotations

import pytest
from molsysviewer.demo import demo
from molsysviewer.viewer.panel_actions import dispatch_panel_action

import molsysviewer as msv


def _mute(view):
    view.widget.send = lambda _msg: None  # type: ignore[attr-defined]
    return view


def _copy_focus(view, tag):
    before = view.export_state()
    sent = []
    view.widget.send = sent.append
    view._ready = True
    view._handle_frontend_event(
        {
            "event": "interaction_context_action",
            "action": "copy_focus_python",
            "tag": tag,
            "request_id": "copy-focus",
            "_studio_owner_endpoint_id": "primary",
        }
    )
    assert view.export_state() == before
    (result,) = sent
    assert result["op"] == "studio_action_result"
    assert result["target_endpoint_id"] == f"widget-host:{view._binary_session_id}"
    assert result["request_id"] == "copy-focus"
    assert result["domain"] == "selections"
    assert result["ok"], result
    return result["python_code"]


@pytest.mark.parametrize("preset", ["element-cpk", "chain-id", "secondary-structure", "hydrophobicity"])
def test_copy_studio_focus_replays_only_the_requested_overlay_after_selection_changes(preset):
    with demo["dialanine"] as source, demo["dialanine"] as destination:
        source.active_selection.set([0, 3, 5])
        dispatch_panel_action(source, {"action": "apply_selection_focus_style", "preset": preset})
        source.active_selection.set([9])
        dispatch_panel_action(source, {"action": "apply_selection_focus_style", "preset": preset})
        destination.active_selection.set([7])
        before = destination.export_state()
        code = _copy_focus(source, "focus1")
        assert "view.styles.focus(" in code
        exec(code, {"view": destination})
        assert destination.styles.focus_tags() == ["focus1"]
        assert destination.regions["focus1"].atom_indices == (0, 3, 5)
        assert destination.export_state()["focus"]["focus1"] == source.export_state()["focus"]["focus1"]
        assert destination.export_state()["whole"] == before["whole"]
        assert destination.export_state()["active_selection"] == before["active_selection"]
        destination.styles.clear_focus("focus1")
        assert not destination.regions


def test_copy_custom_focus_uses_edited_region_and_quotes_names():
    with demo["dialanine"] as source, demo["dialanine"] as destination:
        tag = "O'Brien's focus"
        renamed = "site']\nraise RuntimeError('unsafe') #"
        style = msv.Style(kind="focus", name="side-chain's\nsurface", representation="sticks")
        source.styles.focus(style, tag=tag, atom_indices=[3, 4])
        region = source.regions[tag]
        region.rename(renamed)
        region.set_representation("surface", color="#336699", probeRadius="0.14 nm")
        region.hide()
        region.disable()
        source.active_selection.clear()
        exec(_copy_focus(source, tag), {"view": destination})
        restored = destination.regions[renamed]
        assert restored.atom_indices == region.atom_indices
        assert restored.representation == region.representation
        assert restored.repr_params == region.repr_params
        assert not restored.enabled
        restored.enable()
        assert not restored.visible
        destination.styles.clear_focus(tag)
        assert not destination.regions


def test_focus_copy_rejects_missing_or_unrepresentable_targets():
    with demo["dialanine"] as view:
        tag = view.styles.focus("element-cpk", atom_indices=[2])
        view.regions[tag].reset_representation()
        with pytest.raises(ValueError, match="representation"):
            dispatch_panel_action(view, {"action": "copy_focus_python", "tag": tag})
        view.styles.clear_focus(tag)
        with pytest.raises(ValueError, match="no longer available"):
            dispatch_panel_action(view, {"action": "copy_focus_python", "tag": tag})


def test_named_style_recipes_survive_history_and_reopening_without_a_registry(tmp_path):
    path = tmp_path / "named.msv"
    with demo["dialanine"] as source:
        source.styles.add(
            "custom", msv.Style(name="Project style", representation="sticks", params={"color_scheme": "chain_default"})
        )
        source.styles.apply(tag="custom")
        tag = source.styles.focus("element-cpk", atom_indices=[1, 3])
        scene_code = source._whole_summary_record()["representation_python"]
        focus_code = _copy_focus(source, tag)
        source.save_session(path)
        source.whole.set_representation("line")
        assert source.history.undo()
        assert source._whole_summary_record()["representation_python"] == scene_code
        assert _copy_focus(source, tag) == focus_code
    with msv.load_session(path) as restored, demo["dialanine"] as destination:
        assert not restored.styles.contains("custom")
        assert restored.scene_style_name == "Project style"
        assert restored._whole_summary_record()["representation_python"] == scene_code
        assert _copy_focus(restored, tag) == focus_code
        exec(scene_code, {"view": destination})
        exec(focus_code, {"view": destination})
        assert destination.styles.current() == restored.styles.current()
        assert destination.export_state()["focus"] == restored.export_state()["focus"]

        legacy = restored.export_state()
        del legacy["whole"]["scene_style_name"]
        del legacy["focus"][tag]["style"]["name"]
        destination.import_state(legacy)
        assert destination.scene_style_name is None
        assert destination.whole.params == restored.whole.params
        assert destination.styles.focus_tags() == [tag]
        assert destination.regions[tag].atom_indices == (1, 3)


@pytest.mark.parametrize("tag", [None, "mine"])
def test_a_focus_overlay_survives_whether_or_not_the_user_named_it(tag):
    """The asymmetry this slice exists to remove."""
    source = _mute(demo["181L"])
    created = source.styles.focus(
        representation="ball_and_stick",
        selection="group_index==87",
        tag=tag,
    )
    document = source.export_state()

    target = _mute(demo["181L"])
    target.import_state(document)

    assert target.styles.focus_tags() == [created]
    assert created in target.regions.tags()


def test_a_restored_focus_is_still_a_focus_not_an_ordinary_region():
    """The registry is what makes the overlay manageable; the region alone is not enough."""
    source = _mute(demo["181L"])
    created = source.styles.focus(representation="ball_and_stick", selection="group_index==87")
    document = source.export_state()

    target = _mute(demo["181L"])
    target.import_state(document)
    target.styles.clear_focus(created)

    assert target.styles.focus_tags() == []
    assert created not in target.regions.tags(), "clear_focus left the region behind"


def test_scaffolding_regions_still_do_not_reach_the_document():
    """Splitting the predicate must not turn the genuinely transient into state.

    Orientation and plane regions are built by an operation and gone with it. They stay
    excluded; only focus moved.
    """
    view = _mute(demo["181L"])
    view.regions.add(selection="group_index==87", tag="plane-region1")
    view.regions.add(selection="group_index==88", tag="orientation-region1")
    view.styles.focus(representation="ball_and_stick", selection="group_index==89")

    saved = [record.get("tag") for record in view.export_state()["regions"]]

    assert "plane-region1" not in saved
    assert "orientation-region1" not in saved
    assert "focus1" in saved


def test_a_focus_overlay_stays_out_of_the_regions_the_user_manages():
    """Persisting it does not promote it to a region the user is asked to manage:
    it is managed through styles.clear_focus, which is the other half of the split."""
    view = _mute(demo["181L"])
    view.styles.focus(representation="ball_and_stick", selection="group_index==87")

    summarised = [record.get("tag") for record in view._region_summary_records()]  # noqa: SLF001

    assert "focus1" not in summarised


def test_studio_focus_style_preserves_the_exact_atoms_through_history_and_session(tmp_path):
    with demo["dialanine"] as view:
        view.whole.set_representation("ball-and-stick")
        baseline = view.export_state()["whole"]
        view.styles.focus("element-cpk", atom_indices=[10], tag="other")
        view.active_selection.set([0, 1], skip_digestion=True)
        assert len(view.active_selection.group_indices) == 1

        dispatch_panel_action(view, {"action": "apply_selection_focus_style", "preset": "element-cpk"})
        tag = next(tag for tag in view.styles.focus_tags() if tag != "other")
        assert view.regions[tag].atom_indices == (0, 1)
        overlay = view.export_state()["focus"][tag]
        assert overlay["style"] == view.export_state()["focus"]["other"]["style"]
        assert view.export_state()["whole"] == baseline

        dispatch_panel_action(view, {"action": "remove_focus_overlay", "tag": tag})
        assert view.styles.focus_tags() == ["other"]
        assert tag not in view.regions
        assert view.history.undo()
        assert view.regions[tag].atom_indices == (0, 1)
        assert view.export_state()["focus"][tag] == overlay
        assert view.history.redo()
        assert view.styles.focus_tags() == ["other"]
        assert view.history.undo()
        assert view.history.undo()
        assert view.styles.focus_tags() == ["other"]
        assert view.history.redo()
        assert view.export_state()["focus"][tag] == overlay

        path = tmp_path / "focus.msv"
        view.save_session(path)
    with msv.load_session(path) as restored:
        assert restored.regions[tag].atom_indices == (0, 1)
        assert restored.export_state()["focus"][tag] == overlay
        assert restored.export_state()["whole"] == baseline
        restored.active_selection.set([3], skip_digestion=True)
        dispatch_panel_action(restored, {"action": "apply_selection_focus_style", "preset": "element-cpk"})
        assert len(restored.styles.focus_tags()) == 3
        dispatch_panel_action(restored, {"action": "remove_focus_overlay", "tag": tag})
        assert tag not in restored.styles.focus_tags()
        assert restored.regions["other"].atom_indices == (10,)
