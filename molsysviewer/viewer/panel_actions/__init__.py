from __future__ import annotations

from collections.abc import Callable, Mapping
from concurrent.futures import Future
from typing import Any

from .._movie_studio import MovieStudioCancelled, movie_action
from .._opening import OpeningCancelled, cancel_studio_opening
from ..work_file_saves import WorkFileSaveCancelled
from ._file_selection import HANDLERS as FILE_SELECTION_HANDLERS
from ._replay import copy_interaction_filter_python, copy_movie_python
from .addons import HANDLERS as ADDON_HANDLERS
from .batch import batch_scene_objects
from .interactions import HANDLERS as INTERACTION_HANDLERS
from .interface_comparison import compare_interfaces, list_interface_sets
from .loading import clear_view, load_systems
from .persistence import HANDLERS as PERSISTENCE_HANDLERS
from .publication import compose_publication
from .regions import HANDLERS as REGION_HANDLERS
from .scene_objects import HANDLERS as SCENE_OBJECT_HANDLERS
from .selections import HANDLERS as SELECTION_HANDLERS
from .trajectory import HANDLERS as TRAJECTORY_HANDLERS
from .viewport import HANDLERS as VIEWPORT_HANDLERS
from .whole import HANDLERS as WHOLE_HANDLERS

PanelActionHandler = Callable[[Any, Mapping[str, Any]], Any]


def _sync_system_edits(view, content):
    view.addons.manager.system_edits.synchronize()


def _cycles_still(view, content):
    from .._cycles_studio import cycles_studio_action

    cycles_studio_action(view, content)


PYTHON_COPY_ACTIONS = {
    "copy_active_selection_python": "selections",
    "copy_saved_selection_python": "selections",
    "copy_whole_colors_python": "whole",
    "copy_measurement_python": "measurements",
    "copy_camera_python": "viewport",
    "copy_comparison_python": "viewport",
    "copy_interaction_filter_python": "interactions",
    "copy_movie_python": "movie",
    "copy_focus_python": "selections",
    "copy_region_python": "regions",
    "copy_annotation_python": "annotations",
    "copy_figure_python": "export",
}

_CYCLES_STILL_ACTIONS = frozenset({"cycles_still_start", "cycles_still_cancel"})

STUDIO_RESULT_DOMAINS = {
    **PYTHON_COPY_ACTIONS,
    **dict.fromkeys(_CYCLES_STILL_ACTIONS, "export"),
    "clear_view": "load",
    "save_work_file": "export",
    "cancel_work_file": "export",
    "restore_work_file": "export",
    "compose_publication": "export",
    "list_interface_sets": "interactions",
    "compare_interfaces": "interactions",
    "list_comparison_tabs": "viewport",
    "compare_tab": "viewport",
    "set_trajectory_frame": "trajectory",
    "update_structure_comparison": "viewport",
    "create_region_from_selection": "regions",
    "create_region_from_saved_selection": "regions",
    "save_selection": "selections",
    "rename_selection": "selections",
    "apply_selection_focus_style": "selections",
    "create_label_from_saved_selection": "annotations",
    "addon_register_module": "addons",
    "create_shape": "shapes",
    "create_measurement": "measurements",
    "create_annotation": "annotations",
    "create_layer": "layers",
    "delete_interaction_analysis": "interactions",
}

MOVIE_ACTIONS = {
    "movie_start",
    "movie_set_duration",
    "movie_clear",
    "movie_set_key",
    "movie_capture_key",
    "movie_remove_track",
    "movie_remove_key",
    "movie_seek",
    "movie_play",
    "movie_pause",
    "movie_reset",
    "movie_export",
    "movie_cancel",
}
STUDIO_RESULT_DOMAINS.update(dict.fromkeys(MOVIE_ACTIONS, "movie"))

# Only these correlated live/control intents may wait for scene admission.
# Their owner, recipe revision or cancellation job is checked after unlock;
# ordinary synchronous scene edits keep their immediate-refusal contract.
_DEFERRED_MOVIE_ACTIONS = frozenset(
    MOVIE_ACTIONS - {"movie_set_duration", "movie_clear", "movie_set_key", "movie_remove_track", "movie_remove_key"}
    | {"movie_inspect"}
)


def _build_handlers() -> dict[str, PanelActionHandler]:
    handlers: dict[str, PanelActionHandler] = {}
    for domain in (
        FILE_SELECTION_HANDLERS,
        ADDON_HANDLERS,
        INTERACTION_HANDLERS,
        {
            "load_systems": load_systems,
            "cancel_opening": cancel_studio_opening,
            "clear_view": clear_view,
            "batch_scene_objects": batch_scene_objects,
            "sync_system_edits": _sync_system_edits,
            "compose_publication": compose_publication,
            "list_interface_sets": list_interface_sets,
            "compare_interfaces": compare_interfaces,
            "copy_interaction_filter_python": copy_interaction_filter_python,
            "copy_movie_python": copy_movie_python,
        },
        SELECTION_HANDLERS,
        REGION_HANDLERS,
        SCENE_OBJECT_HANDLERS,
        WHOLE_HANDLERS,
        VIEWPORT_HANDLERS,
        TRAJECTORY_HANDLERS,
        PERSISTENCE_HANDLERS,
        dict.fromkeys(_CYCLES_STILL_ACTIONS, _cycles_still),
        dict.fromkeys(MOVIE_ACTIONS | {"movie_inspect"}, movie_action),
    ):
        duplicates = handlers.keys() & domain.keys()
        if duplicates:
            raise RuntimeError(f"Duplicate panel action handlers: {sorted(duplicates)!r}.")
        handlers.update(domain)
    return handlers


HANDLERS = _build_handlers()

# These names belong to the closed TypeScript PanelAction vocabulary but are
# intentionally consumed by the browser before the Python dispatch seam.
FRONTEND_LOCAL_PANEL_ACTIONS = frozenset(
    {
        "undo_active_selection",
        "redo_active_selection",
        "begin_scene_history_coalescing",
        "end_scene_history_coalescing",
        "selection_query_preview_request",
        "cancel_image_download",
    }
)

# These enter through interaction_context_action from context menus or addon
# infrastructure, but are not emitted by a Studio subpanel.
CONTEXT_ONLY_ACTIONS = frozenset(
    {
        "addon_context_action",
        "addon_disable",
        "addon_enable",
        "addon_rescan",
        "hide_measurement",
        "focus_target",
        "focus_selection",
        "clear_selection",
        "select_context_target",
        "create_region_from_target",
        "create_annotation_from_target",
        "select_picked_interaction",
        "focus_picked_interaction",
        "preview_selection_query",
        "remove_selection",
        "set_trajectory_playback",
        "step_trajectory",
    }
)


def _studio_result(view, content, domain, error=None, *, result=None):
    message = {
        "op": "studio_action_result",
        "action": content["action"],
        "request_id": content["request_id"],
        "ok": error is None,
        "domain": domain,
    }
    if error is not None:
        message["error_message"] = str(error)
        if isinstance(error, (WorkFileSaveCancelled, MovieStudioCancelled, OpeningCancelled)):
            message["cancelled"] = True
    elif content["action"] in PYTHON_COPY_ACTIONS and result is not None:
        message["python_code"] = result
    elif content["action"] == "compose_publication" and result is not None:
        message["publication"] = result
    elif content["action"] == "list_comparison_tabs":
        message["comparison_tabs"] = result
    elif content["action"] == "list_interface_sets":
        message["interface_sets"] = result
    elif content["action"] == "compare_interfaces":
        message["interface_files"] = result
    owner = content.get("_studio_owner_endpoint_id", content.get("_work_file_owner_endpoint_id"))
    if isinstance(owner, str) and owner:
        message["target_endpoint_id"] = f"widget-host:{view._binary_session_id}" if owner == "primary" else owner
    if content["action"] == "restore_work_file" and content.get("canvas_mount_id"):
        message["canvas_mount_id"] = content["canvas_mount_id"]
    # A verdict releases requester controls; it must not wait for an unrelated
    # structure stream (or for the stream whose failure caused this verdict).
    if view._ready and not view.closed:
        view._transmit_widget_message(message)


def dispatch_panel_action(view: Any, content: Mapping[str, Any]):
    action = content.get("action")
    if not isinstance(action, str) or not action:
        raise ValueError("Panel action requires a non-empty action name.")
    handler = HANDLERS.get(action)
    if handler is None:
        raise ValueError(f"Unsupported panel action: {action!r}.")
    if (action in STUDIO_RESULT_DOMAINS or action == "batch_scene_objects") and isinstance(
        content.get("request_id"), str
    ):
        domain = STUDIO_RESULT_DOMAINS.get(action, content.get("domain"))
        try:
            pending = handler(view, content)
        except Exception as exc:
            _studio_result(view, content, domain, exc)
            raise
        else:
            if isinstance(pending, Future):
                intent = dict(content)

                def completed(future):
                    try:
                        result = future.result()
                    except BaseException as error:
                        _studio_result(view, intent, domain, error)
                        if (
                            isinstance(error, Exception)
                            and action != "cancel_work_file"
                            and not isinstance(error, (WorkFileSaveCancelled, MovieStudioCancelled, OpeningCancelled))
                        ):
                            view._send_backend_error_ack(intent, error)
                    else:
                        _studio_result(view, intent, domain, result=result)

                pending.add_done_callback(completed)
                return pending
            _studio_result(view, content, domain, result=pending)
    else:
        return handler(view, content)


__all__ = [
    "CONTEXT_ONLY_ACTIONS",
    "FRONTEND_LOCAL_PANEL_ACTIONS",
    "HANDLERS",
    "dispatch_panel_action",
]
