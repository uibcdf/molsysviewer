"""A visual shape's logical identity is separate from its tag and Python handle."""

import pytest

from molsysviewer import demo, load_session


def studio(view, action, **payload):
    view._handle_frontend_event({"event": "interaction_context_action", "action": action, **payload})


def test_studio_history_resolves_original_shapes_after_rename_move_and_delete():
    with demo["dialanine"] as view:
        with view.attributed_to("pharmacophore-overlay"):
            site = view.shapes.add_sphere(tag="site", layer_tag="model-a")
            witness = view.shapes.add_sphere(tag="witness", layer_tag="model-b")
        site_ref, witness_ref = site.reference, witness.reference
        view.history.clear()

        studio(view, "rename_shape", tag="site", new_tag="renamed")
        studio(view, "set_shape_layer", tag="renamed", layer="pose")
        assert view.shapes.resolve(site_ref) is site
        assert (site.tag, site.layer_tag) == ("renamed", "pose")

        studio(view, "delete_shape", tag="renamed")
        assert view.shapes.resolve(site_ref) is None
        assert view.shapes.resolve(witness_ref) is witness

        view._handle_frontend_event({"event": "scene_history_undo"})
        restored = view.shapes.resolve(site_ref)
        other = view.shapes.resolve(witness_ref)
        assert restored is view.shapes.get("renamed") and restored is not site
        assert other is view.shapes.get("witness") and other is not witness
        assert (restored.layer_tag, restored.owner) == ("pose", "pharmacophore-overlay")
        assert (other.layer_tag, other.owner) == ("model-b", "pharmacophore-overlay")
        for retired in (site, witness):
            with pytest.raises(ValueError, match="retired"):
                retired.set_color("red", skip_digestion=True)

        assert view.history.undo()  # layer change
        assert view.shapes.resolve(site_ref).layer_tag == "model-a"
        assert view.history.undo()  # rename
        assert view.shapes.resolve(site_ref) is view.shapes.get("site")
        assert view.history.redo() and view.history.redo()
        assert view.shapes.resolve(site_ref) is view.shapes.get("renamed")
        assert view.history.redo() and view.shapes.resolve(site_ref) is None

        with view.attributed_to("pharmacophore-overlay"):
            replacement = view.shapes.add_sphere(tag="renamed", layer_tag="pose")
        assert replacement.reference != site_ref
        assert view.shapes.resolve(site_ref) is None
        assert view.history.undo() and view.history.undo()
        assert view.shapes.resolve(site_ref) is view.shapes.get("renamed")
        assert view.shapes.resolve(replacement.reference) is None
        assert view.history.redo() and view.history.redo()
        assert view.shapes.resolve(site_ref) is None
        assert view.shapes.resolve(replacement.reference) is view.shapes.get("renamed")


def test_shape_reference_does_not_transfer_through_state_session_or_replacement(tmp_path):
    with demo["dialanine"] as view, demo["dialanine"] as other:
        original = view.shapes.add_sphere(tag="site")
        reference = original.reference
        with pytest.raises(AttributeError):
            original.reference = "replacement"
        state = view.export_state()
        assert "_shape_references" not in state
        assert all("reference" not in record for record in state["shapes"])
        state["_shape_references"] = {"site": reference}
        other.import_state(state)
        assert other.shapes.resolve(reference) is None
        assert other.shapes.get("site").reference != reference

        path = tmp_path / "shapes.msv"
        view.save_session(path)
        with load_session(path) as reopened:
            assert reopened.shapes.resolve(reference) is None
            assert reopened.shapes.get("site").reference != reference

        view.import_state(state)
        imported = view.shapes.get("site")
        assert view.shapes.resolve(reference) is None
        assert view.shapes.resolve(imported.reference) is imported
        view.load(other.molsys, mode="replace")
        assert view.shapes.resolve(imported.reference) is None
        assert not view.history.can_undo()


def test_batch_and_clear_keep_live_reference_index_consistent():
    with demo["dialanine"] as view:
        first, second = view.shapes.add_sphere(center="[[0,0,0],[1,0,0]] nm", tag=["first", "second"])
        assert view.shapes.resolve(first.reference) is first
        assert view.shapes.resolve(second.reference) is second

        view.shapes.clear("first")
        assert view.shapes.resolve(first.reference) is None
        assert view.shapes.resolve(second.reference) is second
        assert view.history.undo()
        assert view.shapes.resolve(first.reference) is view.shapes.get("first")
        assert view.shapes.resolve(second.reference) is view.shapes.get("second")

        view.clear_decorations(shapes=True, styles=False, labels=False)
        assert view.shapes.resolve(first.reference) is None
        assert view.shapes.resolve(second.reference) is None
        assert view.shapes.tags() == []
        current = view.shapes.add_sphere(tag="first")
        assert view.shapes.resolve(current.reference) is current
    assert view.shapes.resolve(current.reference) is None


def test_compound_replacement_with_identical_geometry_is_undoable():
    with demo["dialanine"] as view:
        original = view.shapes.add_sphere(tag="site", layer_tag="sites")
        view.history.clear()
        before = view.export_state()
        with view.history._atomic_operation(("shape", "site", "replace")):
            original.delete()
            replacement = view.shapes.add_sphere(tag="site", layer_tag="sites")
        assert view.export_state() == before
        assert view.history.undo()
        assert view.shapes.resolve(original.reference) is view.shapes.get("site")
        assert view.shapes.resolve(replacement.reference) is None
        assert view.history.redo()
        assert view.shapes.resolve(original.reference) is None
        assert view.shapes.resolve(replacement.reference) is view.shapes.get("site")
