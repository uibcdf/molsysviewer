"""Studio actions use the same public interaction workflows as notebooks."""

from __future__ import annotations

from ...scene_history import records_scene_history
from .scene_objects import _requested_hidden, _tag


def create_interaction(view, content):
    try:
        _create_interaction(view, content)
    except Exception as exc:
        view._send_runtime_only(
            {
                "op": "interaction_action_result",
                "request_id": content.get("request_id"),
                "ok": False,
                "error_message": str(exc),
            }
        )
        raise
    else:
        view._send_runtime_only(
            {
                "op": "interaction_action_result",
                "request_id": content.get("request_id"),
                "ok": True,
                "analysis_name": content.get("analysis_name"),
            }
        )


def _create_interaction(view, content):
    source = content.get("source", "stored")
    name = content.get("analysis_name")
    if source == "calculate":
        calculation = dict(content.get("calculation") or {})
        kind = calculation.pop("kind", "hbond")
        from ..._private.interaction_families import FAMILIES

        if kind not in FAMILIES:
            raise ValueError("Unknown interaction family.")
        had_parameters = "parameters" in calculation
        parameters = calculation.pop("parameters", {})
        if not isinstance(parameters, dict) or not all(isinstance(key, str) for key in parameters):
            raise ValueError("Interaction parameters must be an object with string keys.")
        owned = {
            "name",
            "selection",
            "selection_2",
            "structure_indices",
            "pbc",
            "syntax",
            "skip_digestion",
            "output_type",
            "molecular_system",
            "molecular_system_2",
            "structure_indices_2",
        }
        if parameters.keys() & owned or parameters.keys() & calculation.keys():
            raise ValueError("Scientific parameters cannot override calculation axes or output.")
        calculation.update(parameters)
        family, function, _, _ = FAMILIES[kind]
        # Retain the existing Studio Buch request while exposing its explicit
        # public wrapper. Modern H-bond methods use the provider's named getter.
        method = calculation.get("method", "buch" if kind == "hbond" and not had_parameters else None)
        if kind == "hbond" and method in {"buch", "luzard_chandler"}:
            function = f"get_{method}_hbonds"
            calculation.pop("method", None)
        elif calculation.get("selection_2") is not None:
            calculation.setdefault("selection_mode", "between")
        getter = getattr(getattr(view.interactions, family), function)
        getter(name=name, **calculation)
    elif source == "file":
        view.interactions.load(
            content.get("filename"),
            analysis_name=content.get("file_analysis_name"),
            name=name,
            assume_aligned=content.get("assume_aligned", False),
            atom_indices=content.get("atom_indices"),
            structure_indices=content.get("structure_indices"),
        )
    elif source != "stored":
        raise ValueError("Unknown interaction source.")
    try:
        view.interactions.add(
            name,
            tag=content.get("tag") or None,
            layer_tag=content.get("layer_tag") or None,
            **dict(content.get("filter") or {}),
        )
    except Exception as exc:
        if source != "stored":
            raise ValueError(f"Analysis {name!r} was stored; creating its visual set failed: {exc}") from exc
        raise


def edit_interaction(view, content):
    obj = view.interactions[_tag(content, "edit_interaction")]
    import math

    from ...colors import normalize_color

    if "filter" in content:
        f = content["filter"]
        view.interactions._filter(
            obj.analysis_name,
            f.get("selection", "all"),
            f.get("selection_2"),
            f.get("mode", "involving_selection"),
            f.get("exclusive", False),
            f.get("structure_indices", "all"),
            f.get("interaction_types"),
            f.get("syntax", "MolSysMT"),
        )
    if "color" in content:
        normalize_color(content["color"])
    for key, lower, upper in (("alpha", 0, 1), ("radius_nm", 0, math.inf)):
        if key in content:
            value = content[key]
            if (
                not isinstance(value, (int, float))
                or isinstance(value, bool)
                or not math.isfinite(value)
                or not lower <= value <= upper
                or (key == "radius_nm" and value == 0)
            ):
                raise ValueError(f"Invalid interaction {key}.")
    if content.get("new_tag"):
        view._tag_managers["interaction"].validate(content["new_tag"], current_tag=obj.tag)

    if "radius_nm" in content and content.get("radius_unit") != "nm":
        raise ValueError("Interaction radius_nm requires an explicit nm radius_unit.")

    # The outer checkpoint makes a form submission one undoable operation.
    @records_scene_history
    def apply(view):
        if content.get("new_tag"):
            obj.set_tag(content["new_tag"])
        if content.get("layer_tag"):
            obj.set_layer_tag(content["layer_tag"])
        if "filter" in content:
            obj.set_filter(**content["filter"])
        if "color" in content:
            obj.set_color(content["color"])
        if "alpha" in content:
            obj.set_alpha(content["alpha"])
        if "radius_nm" in content:
            obj.set_radius(f"{content['radius_nm']} nm")

    apply(view)


def inspect_interaction(view, content):
    from ...interactions import _to_plain

    result = view.interactions.inspect(
        _tag(content, "inspect_interaction"),
        structure_index=content.get("frame"),
        offset=content.get("offset", 0),
        limit=50,
    )
    view._send_runtime_only(
        {"op": "interaction_inspection", "request_id": content.get("request_id"), "result": _to_plain(result)}
    )


def inspect_interaction_interface(view, content):
    from ...interactions import _to_plain

    report = view.interactions.interface_report(
        _tag(content, "inspect_interaction_interface"),
        structure_index=content.get("frame"),
    )
    view._send_runtime_only(
        {"op": "interaction_interface_report", "request_id": content.get("request_id"), "result": _to_plain(report)}
    )


def inspect_contact_persistence(view, content):
    tag = _tag(content, "inspect_contact_persistence")
    try:
        method = view.interactions.contact_persistence
        options = {}
        if "table" in content:
            method = view.interactions._persistence_page
            options["table"] = content["table"]
        result = method(
            tag,
            weights=content.get("weights"),
            group_pair=content.get("group_pair"),
            min_persistence=content.get("min_persistence"),
            offset=content.get("offset", 0),
            **options,
        )
    except ValueError as error:
        view._send_runtime_only(
            {"op": "interaction_contact_persistence", "request_id": content.get("request_id"), "error": str(error)}
        )
        return
    _send_persistence(view, content, result)


def _send_persistence(view, content, result):
    from ...interactions import _to_plain

    message = {"op": "interaction_contact_persistence", "request_id": content.get("request_id")}
    keys = (
        "tag",
        "analysis_name",
        "method",
        "min_persistence",
        "unfiltered_total",
        "analysis_revision",
        "query_revision",
        "system_revision",
        "n_sampled",
        "n_evaluated",
        "denominator",
        "n_unprojectable_occurrences",
        "offset",
        "next_offset",
        "total",
        "groups",
    )
    report = {key: result[key] for key in keys}
    report["pairs"] = [
        {key: pair[key] for key in ("group_indices", "fraction", "numerator", "n_present")} for pair in result["pairs"]
    ]
    if "table" in result:
        table = report["table"] = result["table"]
        if "frames" not in result and table.get("selected") is not None:
            selected = next(row for row in table["rows"] if row["occurrence_index"] == table["selected"])
            pair = selected["group_indices"]
            linked = view.interactions.contact_persistence(
                result["tag"], weights=content.get("weights"), group_pair=pair, offset=table["frame"] // 12 * 12
            )
            report["linked"] = {
                "group_pair": pair,
                "frames": _contact_frames(linked),
                "peak_count": linked["peak_count"],
            }
    if "frames" in result:
        report["peak_count"] = result["peak_count"]
        report["frames"] = _contact_frames(result)
    view._send_runtime_only({**message, "result": _to_plain(report)})


def _contact_frames(result):
    return [
        {key: frame[key] for key in ("frame", "source_frame", "status", "count", "weight")}
        for frame in result["frames"]
    ]


def select_contact_persistence_frame(view, content):
    result = view.interactions._select_persistence_frame(
        _tag(content, "select_contact_persistence_frame"),
        content.get("frame"),
        content.get("group_pair"),
        content.get("weights"),
        content,
    )
    if "table" in content:
        _send_persistence(view, content, result)


def inspect_interaction_trajectory(view, content):
    from ...interactions import _to_plain

    tag = _tag(content, "inspect_interaction_trajectory")
    timeline = view.interactions.observation_frames(
        tag,
        content.get("occurrence_index"),
        structure_index=content.get("frame"),
        analysis_revision=content.get("analysis_revision"),
        query_revision=content.get("query_revision"),
        offset=content.get("offset", 0),
        limit=20,
    )
    page = view.interactions[tag]._inspected_page
    summary = {key: timeline[key] for key in ("relation_index", "offset", "next_offset", "rows")}
    summary["occurrence_index"] = content["occurrence_index"]
    view._send_runtime_only(
        {
            "op": "interaction_inspection",
            "request_id": content.get("request_id"),
            "result": _to_plain({**page, "timeline": summary}),
        }
    )


def focus_interaction_residue(view, content):
    view.interactions._focus_interface_residue(
        _tag(content, "focus_interaction_residue"),
        content.get("frame"),
        content.get("chain_index"),
        content.get("group_index"),
        content,
    )


def toggle_interaction_visibility(view, content):
    obj = view.interactions[_tag(content, "toggle_interaction_visibility")]
    (obj.hide if _requested_hidden(content, not obj._hidden) else obj.show)()


def _picked_page(view, content):
    from collections.abc import Mapping

    context = content.get("context")
    identity = content.get("identity")
    if isinstance(context, Mapping):
        if context.get("kind") != "interaction":
            raise ValueError("This action requires a picked interaction.")
        identity = context.get("entity_ref")
    return view.interactions._inspect_picked_occurrence(_tag(content, "picked interaction"), identity)


def inspect_interaction_occurrence(view, content):
    from ...interactions import _to_plain

    if content.get("select_participants") is True:
        page = _act_on_picked_occurrence(view, content, "select_observation")
    else:
        page = _picked_page(view, content)
    view._send_runtime_only(
        {
            "op": "interaction_inspection",
            "request_id": content.get("request_id"),
            "result": _to_plain({**page, "picked": True}),
        }
    )


def _act_on_picked_occurrence(view, content, method):
    page = _picked_page(view, content)
    getattr(view.interactions, method)(
        page["tag"],
        page["observations"][0]["occurrence_index"],
        structure_index=page["frame"],
        analysis_revision=page["analysis_revision"],
        query_revision=page["query_revision"],
    )
    return page


def select_picked_interaction(view, content):
    _act_on_picked_occurrence(view, content, "select_observation")


def focus_picked_interaction(view, content):
    _act_on_picked_occurrence(view, content, "focus_observation")


def delete_interaction(view, content):
    view.interactions.delete(_tag(content, "delete_interaction"))


def focus_interaction(view, content):
    view.interactions[_tag(content, "focus_interaction")].focus()


def show_all_interactions(view, content):
    view.interactions.show_all()


def hide_all_interactions(view, content):
    view.interactions.hide_all()


def delete_interaction_analysis(view, content):
    view.interactions.delete_analysis(content.get("analysis_name"))


def select_interaction_observation(view, content):
    view.interactions.select_observation(
        _tag(content, "select_interaction_observation"),
        content.get("occurrence_index"),
        structure_index=content.get("frame"),
        analysis_revision=content.get("analysis_revision"),
        query_revision=content.get("query_revision"),
    )


def focus_interaction_observation(view, content):
    view.interactions.focus_observation(
        _tag(content, "focus_interaction_observation"),
        content.get("occurrence_index"),
        structure_index=content.get("frame"),
        analysis_revision=content.get("analysis_revision"),
        query_revision=content.get("query_revision"),
    )


HANDLERS = {
    name: globals()[name]
    for name in (
        "create_interaction",
        "edit_interaction",
        "inspect_interaction",
        "inspect_interaction_interface",
        "inspect_contact_persistence",
        "select_contact_persistence_frame",
        "inspect_interaction_trajectory",
        "focus_interaction_residue",
        "inspect_interaction_occurrence",
        "select_picked_interaction",
        "focus_picked_interaction",
        "toggle_interaction_visibility",
        "delete_interaction",
        "focus_interaction",
        "show_all_interactions",
        "hide_all_interactions",
        "delete_interaction_analysis",
        "select_interaction_observation",
        "focus_interaction_observation",
    )
}
