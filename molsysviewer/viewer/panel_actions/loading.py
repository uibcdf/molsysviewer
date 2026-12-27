"""Studio declares loading intent. The load owner prepares and commits it."""

from copy import deepcopy
from functools import partial

from .._opening import OpeningCancelled, studio_opening
from ..load import _prepare_open


def clear_view(view, content):
    """Clear the molecular view only after confirmation on the current system."""
    request_id = content.get("request_id")
    if not isinstance(request_id, str) or not request_id.strip() or content.get("confirmed") is not True:
        raise ValueError("Clearing the view requires an explicit confirmation and request identifier.")
    revision = content.get("system_revision")
    if type(revision) is not int or revision != view._molecular_projection_revision:
        raise ValueError("The molecular system changed. Review the current view before clearing it.")
    if view.molsys is None:
        raise ValueError("The view is already empty.")
    view.reset_viewer()


def _studio_source(value):
    if isinstance(value, str) and value.strip():
        return value
    if isinstance(value, dict) and set(value) == {"demo"} and isinstance(value["demo"], str):
        from ...demo import demo

        key = value["demo"]
        if key not in tuple(demo):
            raise ValueError(f"Unknown demo {key!r}.")
        return demo._source(key)
    raise ValueError("Studio sources must be nonempty file paths, PDB IDs or demo keys.")


def load_systems(view, content):
    request_id = content.get("request_id")
    try:
        if not isinstance(request_id, str) or not request_id.strip():
            raise ValueError("Loading requires a nonempty request identifier.")
        source = content.get("molecular_system")
        multiple = content.get("multiple", False)
        if not isinstance(multiple, bool):
            raise ValueError("multiple must explicitly be a boolean.")
        mode = content.get("mode", "add")
        if mode not in {"add", "replace", "append_structures"}:
            raise ValueError("Studio loading requires add, replace or append_structures.")
        if isinstance(source, (list, tuple)):
            if not source:
                raise ValueError("Studio requires at least one source.")
            if not multiple and any(isinstance(item, dict) for item in source):
                raise ValueError("Demos are complete systems. Choose independent systems for multiple sources.")
            source = [_studio_source(item) for item in source]
        else:
            source = _studio_source(source)
        options = {
            "multiple": multiple,
            "selection": content.get("selection", "all"),
            "structure_indices": content.get("structure_indices", "all"),
            "label": content.get("label"),
            "labels": content.get("labels"),
            "structure_pairing": content.get("structure_pairing"),
        }
        # Composition against an existing system and trajectory append
        # need the live axes. Only independent reads may leave the owner.
        if mode == "replace" or (mode == "add" and view.molsys is None):

            def prepare(checkpoint, source=source, options=deepcopy(options)):
                return _prepare_open(source, on_progress=checkpoint, **options)

            def install(destination, prepared):
                destination._commit_load(prepared, mode=mode)

            pending = studio_opening(view, content, prepare, install)
            if pending is not None:
                pending.add_done_callback(partial(_completed, view, dict(content)))
                return pending
        view.load(source, mode=mode, **options)
    except Exception as exc:
        _result(view, content, exc)
        raise
    else:
        _result(view, content)


def _completed(view, content, future):
    error = future.exception()
    if not view.closed:
        _result(view, content, error)
        if error is not None and not isinstance(error, OpeningCancelled):
            view._send_backend_error_ack(content, error)


def _result(view, content, error=None):
    message = {"op": "system_load_result", "request_id": content.get("request_id"), "ok": error is None}
    if owner := content.get("_studio_owner_endpoint_id"):
        message["target_endpoint_id"] = f"widget-host:{view._binary_session_id}" if owner == "primary" else owner
    if content.get("canvas_mount_id"):
        message["canvas_mount_id"] = content["canvas_mount_id"]
    if error is None:
        message.update(
            n_atoms=int(view.molsys.get_n_atoms()),
            n_structures=int(view.player.n_structures),
            n_sources=len(view.load_blocks),
        )
    else:
        message["error_message"] = str(error)
        if isinstance(error, OpeningCancelled):
            message["cancelled"] = True
    if error is not None and view._ready:
        view._transmit_widget_message(message)
    else:
        view._send_runtime_only(message)
