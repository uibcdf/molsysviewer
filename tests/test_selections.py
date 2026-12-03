from molsysviewer import demo
from tests._edit_helpers import apply_remove


def _seed_group_selection(view, group_index=1):
    atom_indices = list(view.whole.select(selection=f"group_index=={group_index}"))
    event = {
        "event": "interaction_active_selection_changed",
        "source_kind": "element",
        "element_level": "group",
        "target_level": "none",
        "items": [],
        "atom_indices": atom_indices,
        "group_indices": [group_index],
        "component_indices": [],
        "chain_indices": [0],
        "molecule_indices": [],
        "entity_indices": [0],
        "count_atoms": len(atom_indices),
        "count_groups": 1,
        "count_shapes": 0,
        "count_annotations": 0,
    }
    view._handle_frontend_event(event)  # noqa: SLF001
    return atom_indices


def test_selections_add_accepts_its_default_items_none():
    view = demo["dialanine"]

    selection = view.selections.add("direct", atom_indices=[0, 1])

    assert selection.tag == "direct"
    assert view.selections.info("direct")["count_items"] == 0


def test_active_selection_save_creates_persistent_selection():
    view = demo["dialanine"]
    atom_indices = _seed_group_selection(view, 1)

    selection = view.active_selection.save("picked")

    assert selection.tag == "picked"
    assert view.selections.tags() == ["picked"]
    assert view.selections.count() == 1
    assert view.selections.info("picked") == {
        "kind": "selection",
        "tag": "picked",
        "source_kind": "element",
        "element_level": "group",
        "target_level": "none",
        "n_atoms": len(atom_indices),
        "atom_indices": atom_indices,
        "group_indices": [1],
        "component_indices": [0],
        "chain_indices": [0],
        "molecule_indices": [0],
        "entity_indices": [0],
        "count_items": 0,
        "recipe": [
            {
                "source": "indices",
                "op": "replace",
                "atom_indices": atom_indices,
                "element": "atom",
            }
        ],
    }


def test_persistent_selection_supports_focus_region_and_label():
    view = demo["dialanine"]
    atom_indices = _seed_group_selection(view, 1)
    selection = view.active_selection.save("picked")

    selection.focus(duration_ms=50)
    assert view._test_message_log[-1]["op"] == "zoom"  # noqa: SLF001
    assert view._test_message_log[-1]["atom_indices"] == atom_indices  # noqa: SLF001

    region = selection.new_region(tag="picked-region", representation="ball_and_stick")
    assert region.tag == "picked-region"
    assert "picked-region" in view.regions

    label = selection.add_label("Picked", tag="picked-label")
    assert label.tag == "picked-label"
    assert view.annotations.contains("picked-label") is True


def test_persistent_selection_can_restore_itself_as_active_selection():
    view = demo["dialanine"]
    _seed_group_selection(view, 1)
    selection = view.active_selection.save("picked")
    view.active_selection.clear()

    restored = selection.activate()

    assert restored is view.active_selection
    assert view.active_selection.info()["source_kind"] == "element"
    assert view.active_selection.group_indices == [1]
    assert view._active_selection_recipe[0]["atom_indices"] == selection.atom_indices  # noqa: SLF001
    assert view._test_message_log[-1]["op"] == "set_active_selection"  # noqa: SLF001


def test_selections_manager_can_activate_by_tag():
    view = demo["dialanine"]
    _seed_group_selection(view, 2)
    view.active_selection.save("picked")
    view.active_selection.clear()

    restored = view.selections.activate("picked")

    assert restored is view.active_selection
    assert view.active_selection.group_indices == [2]


def test_persistent_selection_rename_delete_and_clear_update_records():
    view = demo["dialanine"]
    _seed_group_selection(view, 1)
    selection = view.active_selection.save("picked")

    renamed = selection.set_tag("saved")
    assert renamed.tag == "saved"
    assert view.selections.tags() == ["saved"]
    assert view.selections.contains("picked") is False
    assert view.selections.contains("saved") is True

    view.selections.delete("saved")
    assert view.selections.count() == 0
    assert view.selections.tags() == []

    _seed_group_selection(view, 2)
    view.active_selection.save("picked-2")
    assert view.selections.count() == 1
    view.selections.clear()
    assert view.selections.count() == 0


def test_persistent_selection_records_are_exported_and_remapped_on_remove():
    view = demo["dialanine"]
    atom_indices = _seed_group_selection(view, 1)
    view.active_selection.save("picked")

    messages = view._build_export_messages()  # noqa: SLF001
    selection_msg = next(msg for msg in messages if msg.get("op") == "save_selection")
    assert selection_msg["tag"] == "picked"
    assert selection_msg["atom_indices"] == atom_indices

    apply_remove(view, selection="group_index==0")
    selection_info = view.selections.info("picked")
    assert selection_info["group_indices"] == [0]
    assert selection_info["atom_indices"] == list(range(0, 10))
    assert selection_info["recipe"][0]["atom_indices"] == list(range(0, 10))


def test_query_selection_provenance_replays_after_system_edit():
    view = demo["dialanine"]
    selected = list(view.whole.select(selection="group_index==1"))

    view.selections.add_selection("query-picked", "group_index==1")

    info = view.selections.info("query-picked")
    assert info["expression"] == "group_index==1"
    assert info["syntax"] == "MolSysMT"
    assert info["element"] == "atom"
    assert info["recipe"][0]["source"] == "query"
    assert info["recipe"][0]["atom_indices"] == selected

    apply_remove(view, selection="group_index==0")

    reevaluated = list(view.whole.select(selection="group_index==1"))
    remapped = view.selections.info("query-picked")
    assert remapped["atom_indices"] == reevaluated
    assert remapped["recipe"][0]["expression"] == "group_index==1"
    assert remapped["recipe"][0]["atom_indices"] == reevaluated


def test_selection_frontend_actions():
    view = demo["dialanine"]
    g0 = list(view.whole.select(selection="group_index==0"))
    g1 = list(view.whole.select(selection="group_index==1"))

    # Seed active selection and save as "picked-g0"
    view.active_selection.set(g0)

    view._handle_frontend_event(
        {
            "event": "interaction_context_action",
            "action": "save_selection",
            "tag": "picked-g0",
        }
    )
    assert "picked-g0" in view.selections

    # 1. rename_selection
    view._handle_frontend_event(
        {
            "event": "interaction_context_action",
            "action": "rename_selection",
            "tag": "picked-g0",
            "new_tag": "g0-saved",
        }
    )
    assert "picked-g0" not in view.selections
    assert "g0-saved" in view.selections

    # Rename conflict raises ValueError
    view.active_selection.set(g1)
    view._handle_frontend_event(
        {
            "event": "interaction_context_action",
            "action": "save_selection",
            "tag": "picked-g1",
        }
    )
    import pytest

    with pytest.raises(ValueError, match="already exists"):
        view.selections.set_tag("g0-saved", "picked-g1", skip_digestion=True)

    # 2. compose_saved_selection
    view.active_selection.set(g1)
    view._handle_frontend_event(
        {
            "event": "interaction_context_action",
            "action": "compose_saved_selection",
            "tag": "g0-saved",
            "op": "add",
        }
    )
    assert sorted(view.active_selection.atom_indices) == sorted(g0 + g1)

    view._handle_frontend_event(
        {
            "event": "interaction_context_action",
            "action": "compose_saved_selection",
            "tag": "g0-saved",
            "op": "subtract",
        }
    )
    assert sorted(view.active_selection.atom_indices) == sorted(g1)

    # 3. create_region_from_saved_selection
    view._handle_frontend_event(
        {
            "event": "interaction_context_action",
            "action": "create_region_from_saved_selection",
            "selection_tag": "g0-saved",
            "tag": "region-g0",
        }
    )
    assert "region-g0" in view.regions
    assert view.regions["region-g0"].atom_indices == tuple(g0)

    # 4. create_label_from_saved_selection
    view._handle_frontend_event(
        {
            "event": "interaction_context_action",
            "action": "create_label_from_saved_selection",
            "selection_tag": "g0-saved",
            "text": "My Label",
            "tag": "label-g0",
        }
    )
    assert view.annotations.contains("label-g0") is True


def test_bond_chain_and_whole_system_selections_address_atoms():
    with demo["dialanine"] as view:
        all_atoms = list(range(view.molsys.get_n_atoms()))
        assert view.selections.add_selection("bond", [0], element="bond").atom_indices == [0, 1]
        assert view.selections.add_selection("chain", [0], element="chain").atom_indices == all_atoms
        assert view.selections.add_selection("system", "all", element="system").atom_indices == all_atoms
