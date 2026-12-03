import molsysviewer._pyunitwizard  # noqa: F401
import pytest
import pyunitwizard as puw
from molsysviewer.viewer.panel_actions import dispatch_panel_action

from molsysviewer import MolSysView, demo


def test_group_label_registers_annotation_layer_and_export_message():
    view = demo["dialanine"]
    expected_atom_indices = list(view.whole.select(selection="group_index==0"))

    layer = view.annotations.add(text="Group 0", selection="group_index==0", tag="notes")

    assert layer.tag == "notes"
    assert layer.kind == "annotation"
    assert "notes" in view.layers
    assert view.layers["notes"].kind == "annotation"
    assert view._annotation_history == [  # noqa: SLF001
        {
            "op": "add_label",
            "tag": "notes",
            "options": {
                "text": "Group 0",
                "tag": "notes",
                "layer_tag": "notes",
                "atom_indices": expected_atom_indices,
            },
        }
    ]

    ops = [msg["op"] for msg in view._build_export_messages()]  # noqa: SLF001
    assert "add_label" in ops


def test_group_label_uses_annotation_prefix_by_default():
    view = demo["dialanine"]

    layer = view.annotations.add(text="Group 0", selection="group_index==0")

    assert layer.tag == "annotation1"
    assert layer.layer_tag == "annotation1"
    assert view.annotations.tags() == ["annotation1"]
    assert view.annotations.records()[0]["tag"] == "annotation1"
    assert view.annotations.records()[0]["options"]["tag"] == "annotation1"
    assert view.annotations.records()[0]["options"]["layer_tag"] == "annotation1"


def test_clear_decorations_labels_clears_annotation_history_only():
    view = demo["dialanine"]
    view.annotations.add(text="Group 0", selection="group_index==0", tag="notes")
    view.shapes.add_sphere(
        center=puw.quantity([0.0, 0.0, 0.0], "nm"), radius=puw.quantity(1.0, "nm"), tag="shape-notes"
    )

    assert len(view._annotation_history) == 1  # noqa: SLF001
    assert len(view._shape_history) == 1  # noqa: SLF001

    view.clear_decorations(shapes=False, styles=False, labels=True)

    assert view._annotation_history == []  # noqa: SLF001
    assert len(view._shape_history) == 1  # noqa: SLF001


def test_annotation_manager_supports_query_and_layer_operations():
    view = demo["dialanine"]
    view.annotations.add(text="Group 0", selection="group_index==0", tag="notes")

    assert view.annotations.count() == 1
    assert view.annotations.tags() == ["notes"]
    assert view.annotations.contains("notes") is True
    layer = view.annotations.get("notes")
    assert layer is not None
    assert view.annotations["notes"] is layer
    assert view.layers["notes"].annotations == {"notes": layer}
    assert view.layers["notes"].members == {("annotation", "notes"): layer}
    assert layer.tag == "notes"
    assert view.annotations.records()[0]["options"]["text"] == "Group 0"
    assert view.annotations.info("notes") == {
        "kind": "label",
        "tag": "notes",
        "owner": None,
        "layer_tag": "notes",
        "text": "Group 0",
        "style": {},
        "n_atoms": len(view.whole.select(selection="group_index==0")),
        "atom_indices": list(view.whole.select(selection="group_index==0")),
        "visible": True,
        "active": True,
        "broken": False,
        "broken_reason": None,
    }

    view.annotations.hide("notes")
    assert view.layers["notes"]._hidden is True  # noqa: SLF001
    assert view.annotations.info("notes")["visible"] is False

    view.annotations.show("notes")
    assert view.layers["notes"]._hidden is False  # noqa: SLF001

    renamed = view.annotations.set_tag("notes", "analysis-label")
    assert renamed.tag == "analysis-label"
    assert view.annotations.contains("notes") is False
    assert view.annotations.contains("analysis-label") is True
    assert view.annotations.records()[0]["tag"] == "analysis-label"
    assert view.annotations.records()[0]["options"]["tag"] == "analysis-label"

    view.annotations.delete("analysis-label")
    assert view.annotations.tags() == []
    assert view.annotations.count() == 0


def test_annotation_manager_rejects_duplicate_tags():
    view = demo["dialanine"]
    view.annotations.add(text="Group 0", selection="group_index==0", tag="notes")

    with pytest.raises(ValueError, match="already exists"):
        view.annotations.add(text="Group 1", selection="group_index==1", tag="notes")

    with pytest.raises(KeyError):
        _ = view.annotations["missing"]


def test_annotation_manager_supports_explicit_shared_layer_tag():
    view = demo["dialanine"]
    first = view.annotations.add(text="Group 0", selection="group_index==0", tag="notes-a", layer_tag="analysis")
    second = view.annotations.add(text="Group 1", selection="group_index==1", tag="notes-b", layer_tag="analysis")

    assert first.layer_tag == "analysis"
    assert second.layer_tag == "analysis"
    assert "analysis" in view.layers
    assert set(view.layers["analysis"].annotations.keys()) == {"notes-a", "notes-b"}
    assert set(view.layers["analysis"].members.keys()) == {("annotation", "notes-a"), ("annotation", "notes-b")}


def test_annotation_manager_can_move_annotation_between_layers():
    view = demo["dialanine"]
    layer = view.annotations.add(text="Group 0", selection="group_index==0", tag="notes")

    moved = view.annotations.set_layer_tag("notes", "analysis")

    assert moved is layer
    assert view.annotations["notes"].layer_tag == "analysis"
    assert "notes" not in view.layers
    assert "analysis" in view.layers
    assert view.layers["analysis"].annotations == {"notes": layer}
    assert view.annotations.info("notes")["layer_tag"] == "analysis"
    assert view.annotations.records()[0]["options"]["layer_tag"] == "analysis"
    exported = [msg for msg in view._build_export_messages() if msg.get("tag") == "notes"]  # noqa: SLF001
    assert exported[0]["options"]["layer_tag"] == "analysis"


def test_annotation_manager_clear_tag_and_global_clear():
    view = demo["dialanine"]
    view.annotations.add(text="Group 0", selection="group_index==0", tag="notes")
    view.annotations.add(text="Group 1", selection="group_index==1", tag="notes-2")

    summaries = view.annotations.info()
    assert [item["tag"] for item in summaries] == ["notes", "notes-2"]

    view.annotations.clear(tag="notes")
    assert view.annotations.contains("notes") is False
    assert view.annotations.contains("notes-2") is True
    assert [item["tag"] for item in view.annotations.records()] == ["notes-2"]

    view.annotations.clear()
    assert view.annotations.tags() == []
    assert view.annotations.records() == []
    assert view.annotations.count() == 0


def test_annotation_manager_can_update_label_text_in_canonical_export():
    view = demo["dialanine"]
    view.annotations.add(text="Before", selection="group_index==0", tag="notes")

    view.annotations.set_text("notes", "After")

    assert view.annotations.info("notes")["text"] == "After"
    assert view.annotations.records()[0]["options"]["text"] == "After"
    exported = [msg for msg in view._build_export_messages() if msg.get("tag") == "notes"]  # noqa: SLF001
    assert [msg["op"] for msg in exported] == ["add_label"]
    assert exported[0]["options"]["text"] == "After"


def test_annotation_manager_set_style_preserves_identity_layer_and_replay():
    view = demo["dialanine"]
    annotation = view.annotations.add(
        text="Styled",
        selection="group_index==0",
        tag="notes",
        layer_tag="analysis",
    )

    returned = view.annotations.set_style(
        "notes",
        {"color": "#FF0000", "size_em": 1.5},
        skip_digestion=True,
    )

    assert returned is annotation
    assert returned.tag == "notes"
    assert returned.layer_tag == "analysis"
    assert view.annotations.info("notes")["style"] == {"color": "#FF0000", "size_em": 1.5}
    assert view.annotations.records()[0]["options"]["style"] == {"color": "#FF0000", "size_em": 1.5}
    # The replay message is a separate channel from the Python object: the object can keep its
    # layer while the message that feeds the HTML export, the popup and the rebuild re-homes the
    # annotation somewhere else — silently.
    assert view.annotations.records()[0]["options"]["layer_tag"] == "analysis"


def test_annotation_manager_set_anchor_reanchors_in_canonical_export():
    view = demo["dialanine"]
    view.annotations.add(text="Anchor", selection="group_index==0", tag="notes")

    expected_atom_indices = list(view.whole.select(selection="group_index==1"))
    view.annotations.set_anchor("notes", selection="group_index==1")

    assert view.annotations.info("notes")["atom_indices"] == expected_atom_indices
    assert view.annotations.records()[0]["options"]["atom_indices"] == expected_atom_indices
    exported = [msg for msg in view._build_export_messages() if msg.get("tag") == "notes"]  # noqa: SLF001
    assert [msg["op"] for msg in exported] == ["add_label"]
    assert exported[0]["options"]["atom_indices"] == expected_atom_indices


def test_annotation_manager_set_anchor_accepts_explicit_atom_indices():
    view = demo["dialanine"]
    view.annotations.add(text="Anchor", selection="group_index==0", tag="notes")

    explicit = list(view.whole.select(selection="group_index==1"))
    view.annotations.set_anchor("notes", atom_indices=explicit)

    assert view.annotations.info("notes")["atom_indices"] == explicit


def test_annotation_manager_set_group_index_is_deprecated_wrapper():
    view = demo["dialanine"]
    view.annotations.add(text="Anchor", selection="group_index==0", tag="notes")

    expected_atom_indices = list(view.whole.select(selection="group_index==1"))
    with pytest.warns(DeprecationWarning, match="set_group_index"):
        view.annotations.set_group_index("notes", 1)

    assert view.annotations.info("notes")["atom_indices"] == expected_atom_indices


def test_add_annotation_with_style_stores_style_in_message():
    view = demo["dialanine"]
    expected_atom_indices = list(view.whole.select(selection="group_index==0"))

    view.annotations.add(
        text="Styled",
        selection="group_index==0",
        tag="styled",
        label_style={"color": "#FF0000", "size_em": 1.5, "background": True, "background_opacity": 0.7},
    )

    record = view._annotation_history[0]  # noqa: SLF001
    assert record["options"]["style"] == {
        "color": "#FF0000",
        "size_em": 1.5,
        "background": True,
        "background_opacity": 0.7,
    }
    assert record["options"]["atom_indices"] == expected_atom_indices


def test_add_annotation_without_style_omits_style_from_message():
    view = demo["dialanine"]

    view.annotations.add(text="Plain", selection="group_index==0", tag="plain")

    record = view._annotation_history[0]  # noqa: SLF001
    assert "style" not in record["options"]


def test_add_annotation_partial_style_only_includes_provided_keys():
    view = demo["dialanine"]

    view.annotations.add(
        text="Half",
        selection="group_index==0",
        tag="half",
        label_style={"color": "#00FF00"},
    )

    record = view._annotation_history[0]  # noqa: SLF001
    assert record["options"]["style"] == {"color": "#00FF00"}
    assert "size_em" not in record["options"]["style"]
    assert "background" not in record["options"]["style"]


@pytest.mark.parametrize("coordinate_anchor", [False, True], ids=["atom-camera", "position-world"])
def test_copy_annotation_python_recreates_current_anchor_and_style(coordinate_anchor):
    tag = "site's label"
    anchor = {"position": "[1.125, -2.5, 0.375] angstrom"} if coordinate_anchor else {"atom_indices": [0, 2]}
    with MolSysView() if coordinate_anchor else demo["dialanine"] as source:
        annotation = source.annotations.add(
            "Initial label",
            tag=tag,
            layer_tag=tag if coordinate_anchor else "analysis",
            offset_mode="world" if coordinate_anchor else "camera",
            offset="[0.125, 0.25, -0.875] angstrom" if coordinate_anchor else [0.5, 1.0, -0.25],
            leader_line=True,
            leader_line_style="dotted",
            **anchor,
        )
        if not coordinate_anchor:
            annotation.set_anchor(atom_indices=[1, 3])
        annotation.set_text("O'Brien\nquoted \\α")
        annotation.set_style({"color": "#33aaff", "size_em": 1.75, "background": False, "background_opacity": 0.4})
        if coordinate_anchor:
            annotation.hide()

        sent = []
        source.widget.send = sent.append
        source._ready = True
        before = source.export_state()
        undo_depth = len(source.history._undo)
        source._handle_frontend_event(
            {
                "event": "interaction_context_action",
                "action": "copy_annotation_python",
                "tag": tag,
                "request_id": "copy-note",
                "_studio_owner_endpoint_id": "primary",
            }
        )
        assert source.export_state() == before
        assert len(source.history._undo) == undo_depth
        assert len(sent) == 1
        result = sent[0]
        assert result["op"] == "studio_action_result" and result["ok"]
        assert result["request_id"] == "copy-note"
        assert result["target_endpoint_id"] == f"widget-host:{source._binary_session_id}"

        with MolSysView() if coordinate_anchor else demo["dialanine"] as destination:
            exec(result["python_code"], {"view": destination})
            assert destination.annotations.records()[0]["options"] == source.annotations.records()[0]["options"]
            assert destination.annotations.info(tag) == source.annotations.info(tag)
            assert destination.layers[annotation.layer_tag].provenance == source.layers[annotation.layer_tag].provenance


def test_copy_annotation_python_requires_an_existing_anchor():
    with demo["dialanine"] as view:
        view.annotations.add("Broken after restore", atom_indices=[0], tag="note")
        state = view.export_state()
        state["annotations"][0]["anchor"]["indices"] = [999]
        view.import_state(state)
        assert view.annotations["note"].broken
        sent = []
        view.widget.send = sent.append
        view._ready = True
        with pytest.raises(ValueError, match="Reattach annotation"):
            dispatch_panel_action(view, {"action": "copy_annotation_python", "tag": "note", "request_id": "broken"})
        assert sent == [
            {
                "op": "studio_action_result",
                "action": "copy_annotation_python",
                "domain": "annotations",
                "request_id": "broken",
                "ok": False,
                "error_message": "Reattach annotation 'note' before copying its Python code.",
            }
        ]
