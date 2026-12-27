"""Choose a molecular tab on the initiating output and freeze one structure."""

import json
from hashlib import sha256

from ..collection import _MEMBERSHIP_LOCK
from ._replay import source_maps

_CHANGED = "The tabs or molecular systems changed. Refresh the list and choose again."


def _digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def _available(view):
    return (
        not view.closed
        and not view._system_edits._blocked()
        and view._opening is None
        and view.molsys is not None
        and view.player.n_structures > 0
        and view.molsys.get_n_atoms() > 0
    )


def _choices(view, content):
    """Resolve the live mount under the membership lock. Never list other collections."""
    request = content.get("request_id")
    tab = content.get("tab")
    owner = view.viewer
    surface = owner._presentation if owner is not None else None
    if not isinstance(request, str) or not request.strip() or not isinstance(tab, dict) or surface is None:
        raise ValueError("Open Studio in the active tab of a notebook collection.")
    client = tab.get("client_id")
    binding = surface._clients.get(client) if isinstance(client, str) else None
    generation, mount = tab.get("generation"), tab.get("mount_id")
    if (
        tab.get("collection_id") != surface.collection_id
        or binding is None
        or type(generation) is not int
        or generation != surface._generation
        or not isinstance(mount, str)
        or binding.visible != (generation, mount)
        or surface._pending is not None
        or owner.active_view is not view
        or not _available(view)
    ):
        raise ValueError(_CHANGED)
    # Bind each choice to this output and the reviewed molecular revisions.
    # Listing a trajectory must never copy its coordinates or attach its widget.
    primary = (
        surface.collection_id,
        client,
        generation,
        mount,
        owner._membership_revision,
        view.id,
        view._molecular_projection_revision,
        view._trajectory_comparison_revision,
    )
    for position, source in enumerate(owner.views, 1):
        if source is view or not _available(source):
            continue
        row = {
            "label": f"Tab {position} · {source.title}",
            "structure_index": int(source.player.index),
            "n_structures": int(source.player.n_structures),
            "n_atoms": int(source.molsys.get_n_atoms()),
        }
        row["token"] = _digest((primary, source.id, source._molecular_projection_revision, row))
        yield source, position, row


def list_comparison_tabs(view, content):
    with _MEMBERSHIP_LOCK:
        return [row for _, _, row in _choices(view, content)]


def _selected(view, content):
    for source, position, row in _choices(view, content):
        if row["token"] == content.get("token"):
            return source, position, row
    raise ValueError(_CHANGED)


def compare_tab(view, content):
    index = content.get("structure_index")
    with _MEMBERSHIP_LOCK:
        source, position, row = _selected(view, content)
    if type(index) is not int or not 0 <= index < row["n_structures"]:
        raise ValueError("Choose a structure in the listed range.")
    # The active View already owns the scene guard. Refuse a busy peer and
    # stage the copy without holding the collection lock during conversion.
    with source._system_edits._locked():
        if not _available(source):
            raise ValueError(_CHANGED)
        state = source.chemical_state_index
        reference = view._prepare_comparison_reference(
            source.molsys, index, row["label"], "ball-and-stick", chemical_state=state
        )
        reference["observation"] = {
            "kind": "tab_snapshot",
            "copy_policy": "single_structure",
            "source_title": source.title,
            "source_tab": position,
            "source_identity": source._structure_identity(),
            "source_maps": source_maps(source.load_blocks),
            "structure_index": index,
            "n_structures": row["n_structures"],
            "chemical_state_index": None if state is None else int(state),
            "payload_sha256": _digest(reference["payload"]),
        }
        with _MEMBERSHIP_LOCK:
            if _selected(view, content)[0] is not source:
                raise ValueError(_CHANGED)
            view._restore_structure_comparison(
                {"structure_index": index, "sync_cameras": False, "reference": reference}
            )
