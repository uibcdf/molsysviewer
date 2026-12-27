"""Copy accepted Studio operations to independent views of the same atoms."""

import ast

import pytest
from molsysviewer._private.python_snippets import PythonOperation
from molsysviewer.viewer.panel_actions import dispatch_panel_action

import molsysviewer as msv


@pytest.fixture
def pair():
    with msv.demo["pentalanine"] as demo:
        with demo.extract(structure_indices=[0, 8, 3]) as source, demo.extract(structure_indices=[0, 8, 3]) as fresh:
            fresh.active_selection.set_picking_level("chain")
            yield source, fresh


def replay(source, fresh, action, domain, tag=None):
    sent = []
    source.widget.send = sent.append
    source._ready = True
    before = source.export_state()
    dispatch_panel_action(
        source,
        {
            "action": action,
            "tag": tag,
            "request_id": "review",
            "_studio_owner_endpoint_id": "panel",
            "python_code": "raise AssertionError",
            "target": "exec",
            "atom_indices": [9999],
        },
    )
    (result,) = [item for item in sent if item["op"] == "studio_action_result"]
    assert result["ok"] and result["domain"] == domain
    assert result["target_endpoint_id"] == "panel" and result["request_id"] == "review"
    assert source.export_state() == before
    code = result["python_code"]
    assert all(isinstance(node, ast.Expr) and isinstance(node.value, ast.Call) for node in ast.parse(code).body)
    exec(code, {"view": fresh, "__builtins__": {}})  # noqa: S102
    return code


def test_operations_only_format_known_targets_and_detached_plain_literals():
    with pytest.raises(ValueError, match="no public"):
        PythonOperation("exec")
    with pytest.raises(ValueError):
        PythonOperation("view.camera.set_snapshot", ({"radius": float("nan")},))
    args = [[2, 1]]
    op = PythonOperation("view.active_selection.set", args)
    args[0].clear()
    assert op.render() == "view.active_selection.set([2, 1])"
    text = "a')\nraise RuntimeError() #"
    call = PythonOperation("view.whole.set_representation", ("line",), {text: text, "class": 3})
    (statement,) = ast.parse(call.render()).body
    assert ast.literal_eval(statement.value.keywords[0].value) == {text: text, "class": 3}


def test_selection_copies_are_distinct_and_preserve_loaded_order(pair):
    source, fresh = pair
    source.active_selection.set([7, 1, 3])
    source.active_selection.set_picking_level("atom")
    tag = "saved') or exec('x') #"
    source.selections.add(tag, atom_indices=[4, 0])
    fresh.active_selection.set([5])
    saved = replay(source, fresh, "copy_saved_selection_python", "selections", tag)
    assert saved.startswith("view.selections.add(")
    assert fresh.selections[tag].atom_indices == [4, 0] and fresh.active_selection.atom_indices == [5]
    assert fresh.active_selection.picking_level == "chain"
    active = replay(source, fresh, "copy_active_selection_python", "selections")
    assert active.startswith("view.active_selection.set([7, 1, 3])")
    assert fresh.active_selection.atom_indices == [7, 1, 3]
    assert fresh.active_selection.picking_level == "atom"
    assert fresh.selections.tags() == [tag]


def test_canvas_pick_keeps_identity_but_drops_canvas_local_data(pair):
    source, fresh = pair
    item = {"source_kind": "element", "atom_indices": [4, 0], "element_level": "group", "group_indices": [0]}
    source._handle_frontend_event(
        {
            "event": "interaction_active_selection_changed",
            **item,
            "items": [{**item, "loci": "/private/data"}],
            "count_atoms": 2,
            "count_groups": 1,
        }
    )
    source.active_selection.save("group")
    saved = replay(source, fresh, "copy_saved_selection_python", "selections", "group")
    assert fresh.active_selection.picking_level == "chain"
    assert fresh.selections["group"].group_indices == [0]
    active = replay(source, fresh, "copy_active_selection_python", "selections")
    assert "/private/data" not in active + saved
    assert fresh.active_selection.items == [item]
    assert fresh.active_selection.atom_indices == [4, 0]


@pytest.mark.parametrize("uniform", [True, False])
def test_whole_color_copy_replays_rgb_without_destination_overlays(pair, uniform):
    source, fresh = pair
    assert not source._whole_summary_record()["has_atom_colors"]
    if uniform:
        source.whole.set_color("#112233")
    else:
        source.whole.set_color_by_values(list(range(source.molsys.get_n_atoms())))
    source.regions.add(atom_indices=[3], tag="mask").set_color("#ff0000")
    assert source._whole_summary_record()["has_atom_colors"]
    fresh.whole.set_representation("line")
    code = replay(source, fresh, "copy_whole_colors_python", "whole")
    assert code.startswith("view.whole.set_color(" if uniform else "view.import_state(")
    assert fresh.export_state()["whole"]["color_layer"] == source.export_state()["whole"]["color_layer"]
    assert not fresh.export_state()["regions"]
    assert fresh.active_selection.picking_level == "chain"
    assert fresh.whole.representation == "line"


@pytest.mark.parametrize("kind, count", [("distance", 2), ("angle", 3), ("dihedral", 4)])
def test_single_measurement_replays_endpoints_visibility_and_series(pair, kind, count):
    source, fresh = pair
    picks = [[0, 1], [4], [7], [9]][:count]
    measurement = source.measurements.add(
        kind,
        *picks,
        tag="m'1",
        layer_tag="review",
        endpoint_policy="centroid",
        measurement_style={"color": "#ff0000", "size_em": 1.25},
    )
    measurement.hide()
    code = replay(source, fresh, "copy_measurement_python", "measurements", measurement.tag)
    assert code.startswith(f"view.measurements.add_{kind}(")
    assert "value_series" not in code and "frame_samples" not in code
    assert fresh.export_state()["measurements"] == source.export_state()["measurements"]
    assert not fresh.measurements.info(measurement.tag)["visible"]


@pytest.mark.parametrize("policy", ["representative_atom", "atom"])
def test_representatives_survive_changed_preferences_and_reopening(pair, policy, tmp_path):
    source, fresh = pair
    source.measurements.set_representative_atom("protein", "C")
    source.measurements.add_distance(list(range(15)), [20], tag="custom", endpoint_policy=policy)
    original = source.measurements.info("custom")["endpoint_atom_indices"]
    source.measurements.set_representative_atom("protein", "CA")
    assert source.measurements._resolve_endpoint_metadata([list(range(15)), [20]], policy)[2] != original
    path = tmp_path / "reopen.msv"
    source.save_session(path)
    with msv.load_session(path) as restored:
        assert restored.measurements.info("custom")["endpoint_atom_indices"] == original
        code = replay(restored, fresh, "copy_measurement_python", "measurements", "custom")
    assert "endpoint_atom_indices" in code and "value_series" not in code
    assert fresh.measurements.records() == source.measurements.records()
    assert fresh.measurements.settings()["representative_atoms"]["protein"] == "CA"
    assert fresh.active_selection.picking_level == "chain"


def test_unrepresentable_targets_explain_why_and_send_no_code(pair):
    source, _ = pair
    source.measurements.add_distance([1], [3], tag="gap").broken = True
    source.active_selection.set([4])
    source._last_active_selection_event["source_kind"] = "mixed"
    sent = []
    source.widget.send = sent.append
    source._ready = True
    for action, reason in [
        ("copy_measurement_python", "valid anchors"),
        ("copy_active_selection_python", "molecular picks"),
        ("copy_saved_selection_python", "no longer available"),
        ("copy_whole_colors_python", "atom color layer"),
    ]:
        with pytest.raises(ValueError, match=reason):
            dispatch_panel_action(source, {"action": action, "tag": "gap", "request_id": "refused"})
        assert not sent[-1]["ok"] and "python_code" not in sent[-1]
        assert reason in sent[-1]["error_message"]


def test_camera_without_a_capture_or_with_two_views_cannot_choose_a_pose(pair):
    source, _ = pair
    with pytest.raises(ValueError, match="live canvas"):
        dispatch_panel_action(source, {"action": "copy_camera_python"})
    source.set_trajectory_comparison(1)
    with pytest.raises(ValueError, match="two cameras"):
        dispatch_panel_action(source, {"action": "copy_camera_python"})


def test_incomplete_pick_and_missing_representative_cannot_change_scientific_targets(pair):
    source, _ = pair
    request = {"action": "copy_active_selection_python"}
    with pytest.raises(ValueError, match="Select atoms"):
        dispatch_panel_action(source, request)
    source.active_selection.set([6, 1])
    source._last_active_selection_event["items"] = [{"source_kind": "element", "atom_indices": [1]}]
    with pytest.raises(ValueError, match="do not match"):
        dispatch_panel_action(source, request)
    source.measurements.add_distance([0, 3], [5], tag="gap", endpoint_policy="representative_atom")
    options = source._measurement_history[-1]["options"]
    options["endpoint_atom_indices"] = [[6], [5]]
    with pytest.raises(ValueError, match="representative atoms"):
        dispatch_panel_action(source, {"action": "copy_measurement_python", "tag": "gap"})


def test_recovered_project_fields_cannot_supply_copy_code_or_choose_calls(pair):
    source, fresh = pair
    source.selections.add_selection("carbon", selection="atom_name == 'CA'")
    source.measurements.add_angle([1], [2], [4], tag="angle")
    state = source.export_state()
    injected = "raise AssertionError('project payload')"
    state["selections"][0].update(python_code=injected, target="exec")
    state["measurements"][0]["options"].update(python_code=injected, target="exec")
    state["whole"]["representation_python"] = injected
    source.import_state(state)
    assert injected != source._whole_summary_record()["representation_python"]
    selected = replay(source, fresh, "copy_saved_selection_python", "selections", "carbon")
    measured = replay(source, fresh, "copy_measurement_python", "measurements", "angle")
    assert injected not in selected + measured
    assert "atom_name" not in selected
    assert fresh.selections["carbon"].atom_indices == source.selections["carbon"].atom_indices
    assert fresh.measurements.records() == source.measurements.records()
