"""Remap scene data through explicit retained or new structure positions.

These operations copy scene metadata, never molecular coordinates or analyses.
They are shared by independent extraction and live molecular adoption.
"""

from copy import deepcopy
from numbers import Integral

import numpy as np


def normalize_structure_index_map(values, old_count, new_count):
    """Validate new-to-old positions; None explicitly declares a new origin."""
    if values is None:
        return None
    if not isinstance(values, (list, tuple, np.ndarray)) or (isinstance(values, np.ndarray) and values.ndim != 1):
        raise ValueError("structure_index_map must be a one-dimensional new-to-old list.")
    if len(values) != new_count or any(
        index is not None
        and (isinstance(index, (bool, np.bool_)) or not isinstance(index, Integral) or not 0 <= index < old_count)
        for index in values
    ):
        raise ValueError("structure_index_map requires a valid old structure index or None per new structure.")
    return [None if index is None else int(index) for index in values]


def remap_structure_filter(values, frames):
    if not isinstance(values, list):
        return values
    selected = set(values)
    return [new for new, old in enumerate(frames) if old in selected]


def remap_current_structure(index, frames):
    """The first retained occurrence is the scalar playhead's destination."""
    return next((new for new, old in enumerate(frames) if old == index), 0)


def remap_trajectory_comparison(comparison, frames):
    """Keep the first retained copy of the reference, or close the comparison."""
    if comparison is None:
        return None
    if "reference" in comparison:
        return comparison
    if len(frames) < 2:
        return None
    index = next((new for new, old in enumerate(frames) if old == comparison["structure_index"]), None)
    return None if index is None else {**comparison, "structure_index": index}


def remap_reference_pairs(comparison, atom_map, primary_identity):
    """Rebind a frozen reference through a validated old-to-new primary map."""
    reference = comparison["reference"]
    if atom_map is None:
        return comparison if primary_identity == reference["primary_identity"] else None
    if not primary_identity or not primary_identity["n_atoms"] or not atom_map:
        return None
    # The reference has its own atom and frame axes. A partial map can
    # remove every pair without invalidating that independent snapshot.
    pairs = [[int(atom_map[left]), right] for left, right in reference["atom_pairs"] if left in atom_map]
    return {
        **comparison,
        "reference": {**reference, "primary_identity": primary_identity, "atom_pairs": pairs},
    }


def remap_shape_structures(record, frames):
    result = deepcopy(record)
    options = result.get("options", {})
    for key, values in list(options.items()):
        if key.startswith("structures_") and isinstance(values, list):
            if None in frames:
                raise ValueError("Clear per-structure shapes before adding structures with new origins.")
            options[key] = [deepcopy(values[index]) for index in frames]
    return result


def remap_trajectory_cards(cards, frames):
    if cards and None in frames:
        raise ValueError("Clear trajectory plot cards before adding structures with new origins.")
    if cards and not frames:
        raise ValueError("Clear trajectory plot cards before removing every structure.")
    result = deepcopy(cards)
    for card in result:
        for series in card["series"]:
            series["values"] = [series["values"][index] for index in frames]
            if "observation_rows" in series:
                series["observation_rows"] = [series["observation_rows"][index] for index in frames]
        if "x" in card:
            card["x"] = [card["x"][index] for index in frames]
        card["events"] = [
            dict(event, frame=new)
            for event in card.get("events", [])
            for new, old in enumerate(frames)
            if event["frame"] == old
        ]
        card["n_frames"] = len(frames)
    return result


def prepare_structure_edit(view, frames):
    """Prepare every structure-bound owner before publishing molecular adoption."""
    retiring = {tag for tag, shape in view._scene_objects_of_kind("shape") if shape._derived_from is not None}
    return {
        "shapes": [
            remap_shape_structures(record, frames)
            for record in view._shape_history
            if view._tag_from_message(record) not in retiring
        ],
        "filters": [
            (obj, remap_structure_filter(obj._filter["structure_indices"], frames))
            for obj in view.interactions._objects()
        ],
        "cards": remap_trajectory_cards(view.trajectory_plot._cards(), frames),
        "index": remap_current_structure(view.player.index, frames),
        "comparison": remap_trajectory_comparison(view._trajectory_comparison, frames),
    }


def apply_structure_edit(view, prepared):
    view._shape_history = prepared["shapes"]
    for obj, values in prepared["filters"]:
        obj._filter["structure_indices"] = values
    if "trajectory_plot" in view._scene_look:
        view._scene_look["trajectory_plot"] = {
            "op": "set_trajectory_plot",
            "options": {"cards": prepared["cards"]},
        }
    view._current_structure_index = prepared["index"]
    view._trajectory_comparison = prepared["comparison"]
