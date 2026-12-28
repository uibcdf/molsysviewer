"""Transfer the canonical scene with explicit atom and structure correspondences."""

from copy import deepcopy

from ..._private.structure_correspondence import (
    remap_current_structure,
    remap_reference_pairs,
    remap_shape_structures,
    remap_structure_filter,
    remap_trajectory_cards,
    remap_trajectory_comparison,
)
from ...interactions import _analysis_signature
from ...loaders._source_records import _remap_source_records
from ...regions import _uses_local_indices


def _transfer_state(source, target, atom_map=None, frames=None, *, merge=False):
    state = deepcopy(source.export_state())
    if atom_map is None and frames is None:
        return state

    def atoms(values):
        return [atom_map[int(i)] for i in values if int(i) in atom_map]

    def colors(record):
        layer = {
            str(atom_map[int(i)]): color for i, color in record.get("color_layer", {}).items() if int(i) in atom_map
        }
        record["color_layer"] = layer
        if "color_property" in record:
            from ..._scalar_property import remap

            mapped = remap(record.pop("color_property"), atom_map, target.molsys)
            if mapped is not None:
                record["color_property"] = mapped

    changed_indices = merge or len(atom_map) != source.molsys.get_n_atoms() or any(i != j for i, j in atom_map.items())
    state["structure"] = target._structure_identity()
    if "sources" in state:
        state["sources"] = {
            "version": 1,
            "binding": target._source_state_binding(),
            "records": _remap_source_records(state["sources"]["records"], atom_map, frames),
        }
    colors(state["whole"])
    for record in state["regions"]:
        region = source.regions[record["tag"]]
        record["atom_indices"] = atoms(region.atom_indices or [])
        colors(record)
        recipe = record["provenance"]
        if recipe.get("kind") == "active_selection":
            recipe["atom_indices"] = atoms(recipe.get("atom_indices", []))
        # Local hierarchy indices and a source-wide query cannot be replayed in
        # a different index space. Preserve the original recipe as evidence.
        if changed_indices and (_uses_local_indices(recipe) or (merge and recipe.get("kind") == "query")):
            record["provenance"] = {
                "kind": "transferred",
                "source_recipe": recipe,
                "broken": True,
                "frame_dependent": False,
            }
            record["mode"] = "static"
        elif record["mode"] == "dynamic":
            record.pop("atom_indices", None)
    # Keep empty operands required by a surviving region's recipe.
    needed = set()
    for record in state["regions"]:
        needed.update(source.regions[record["tag"]]._dependency_uids_from_provenance(record["provenance"]))
    state["regions"] = [
        r
        for r in state["regions"]
        if r.get("atom_indices", True) or r["uid"] in needed or "unresolved_anchor" in r["provenance"]
    ]
    shapes = []
    for record in state["shapes"]:
        if frames is not None:
            record = remap_shape_structures(record, frames)
        remapped = target._remap_shape_message(record, atom_map)
        if remapped is not None:
            shapes.append(remapped)
    state["shapes"] = shapes
    annotations = []
    for record in state["annotations"]:
        anchor = record["anchor"]
        if anchor.get("type") == "position" or record.get("broken"):
            annotations.append(record)
            continue
        anchor["indices"] = atoms(anchor["indices"])
        anchor["identity"] = target._identities_for(anchor["indices"])
        if anchor["indices"]:
            annotations.append(record)
    state["annotations"] = annotations
    state["measurements"] = [target._remap_measurement_message(r, atom_map) for r in state["measurements"]]
    selections = []
    for record in state["selections"]:
        remapped = target._remap_selection_message(record, atom_map)
        if remapped is not None:
            remapped["identity"] = target._identities_for(remapped["atom_indices"])
            selections.append(remapped)
    state["selections"] = selections
    state["active_selection"]["atom_indices"] = atoms(state["active_selection"]["atom_indices"])
    if changed_indices:
        state["active_selection"].pop("pick", None)
    for record in state.get("interactions", []):
        scope = record["filter"]
        missing = False
        for key in ("selection", "selection_2"):
            values = scope.get(key)
            if isinstance(values, list):
                missing |= any(i not in atom_map for i in values)
                scope[key] = atoms(values)
        if frames is not None:
            scope["structure_indices"] = remap_structure_filter(scope.get("structure_indices"), frames)
        analysis = target._molsys.interactions.get(record["analysis_name"])
        if missing or analysis is None:
            record["broken"] = True
        else:
            record["analysis_revision"] = _analysis_signature(analysis)
    view = state.get("view", {})
    comparison = view.get("trajectory_comparison")
    reference = comparison.get("reference") if comparison is not None else None
    if reference is not None:
        # A merged scene has several potential reference owners.
        remapped = remap_reference_pairs(comparison, None if merge else atom_map, state["structure"])
        if remapped is None:
            view.pop("trajectory_comparison")
        else:
            view["trajectory_comparison"] = remapped
    if frames is not None:
        view["structure_index"] = remap_current_structure(view.get("structure_index", 0), frames)
        comparison = remap_trajectory_comparison(view.pop("trajectory_comparison", None), frames)
        if comparison is not None:
            view["trajectory_comparison"] = comparison
        if "box_display" in state:
            display = state["box_display"]
            display["structure_index"] = remap_current_structure(display["structure_index"], frames)
        state["trajectory_plots"] = remap_trajectory_cards(state.get("trajectory_plots", []), frames)
    return state


def _copy_auxiliary(source, target, atom_index_map=None):
    for name in (
        "show_controls",
        "autohide_controls",
        "autohide_scope",
        "controls_position",
        "controls_position_fullscreen",
    ):
        setattr(target._display_settings, name, deepcopy(getattr(source._display_settings, name)))
    target._last_label = source._last_label
    plot = deepcopy(target._scene_look.get("trajectory_plot"))
    target._scene_look = {}
    for message in deepcopy(source._scene_look).values():
        if message.get("op") == "set_trajectory_plot":
            continue
        message = target._remap_scene_look_message(message, atom_index_map)
        if message is not None:
            target._send(message)
    if plot is not None:
        target._send(plot)
    if source._box_record is not None and target._box_record is None:
        box = source._box_record
        target.show_box(
            color=box["color"],
            width=box["width"],
            alpha=box["alpha"],
            structure_indices=target.player.index,
            skip_digestion=True,
        )
