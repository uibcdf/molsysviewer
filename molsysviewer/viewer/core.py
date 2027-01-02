from __future__ import annotations

import base64
import json
import os
import re
import tempfile
import time
import uuid
import warnings
import weakref
from collections import OrderedDict, deque
from contextlib import contextmanager
from contextvars import copy_context
from copy import deepcopy
from pathlib import Path
from threading import RLock
from types import SimpleNamespace
from typing import Any, Dict, Mapping, Sequence

import molsysmt as msm
import numpy as np
from depdigest import dep_digest
from smonitor import signal
from smonitor.integrations import context_extra, emit_from_catalog

from .. import config
from .._private.argdigest import digest
from .._private.argdigest.argument.background import digest_background
from .._private.argdigest.argument.controls_mode import digest_controls_mode
from .._private.argdigest.argument.viewer_mode import digest_viewer_mode
from .._private.image_illumination import illumination_record, normalize_illumination
from .._private.smonitor import CATALOG, META, PACKAGE_ROOT
from .._private.smonitor.warnings import StructureStreamFallbackWarning, warn
from .._private.smonitor_emit import emit_suppressed_exception
from .._private.structure_correspondence import (
    apply_structure_edit,
    normalize_structure_index_map,
    prepare_structure_edit,
    remap_reference_pairs,
)
from ..active_selection import ActiveSelection, _combine, _selection_projection
from ..addons import AddonPanelWidget, ViewAddonsManager
from ..addons import addons as global_addons
from ..annotations import AnnotationsManager
from ..colors import colors as global_colors
from ..exports import ExportManager
from ..interaction_targets import InteractionTarget
from ..interactions import InteractionsManager
from ..layers import Layer, LayersManager, SceneObject
from ..loaders._chemical_state import require_projection_state
from ..loaders._typed_topology import TOPOLOGY_VERSION
from ..loaders.array_native_molsys import (
    ARRAY_NATIVE_PROTOCOL_VERSION,
    serialize_array_native_molsys,
)
from ..loaders.json_molsys import _copy_json_molsys_message, _fallback_inventory, build_json_molsys_message
from ..measurements import MeasurementsManager, _set_samples
from ..player import PlayerManager
from ..point_placement import PointPlacement
from ..regions import Region, RegionsManager
from ..result_plots import ResultPlots
from ..scene import SceneManager
from ..scene_history import SceneHistory, records_scene_history
from ..selections import Selection, SelectionsManager
from ..shapes import ShapesManager
from ..styles import StylesManager
from ..system_edits import SystemEditsManager
from ..tags import TagsManager
from ..trajectory_plot import TrajectoryPlotManager
from ..transport import (
    AckDisposition,
    EndpointTransferRegistry,
    LazyMolecularMessage,
    StructureTransfer,
    StructureTransferManager,
    TransferChunk,
    TransferTermination,
    is_lazy_molecular_message,
)
from ..transport._topology_cache import _Source
from ..transport.transfer import structure_chunks
from ..whole import Whole
from ..widget import MolSysViewerWidget, _NotebookOwnerCallbacks
from .camera import CameraManager
from .collection import _detach_closed_view, _display_title
from .export import ExportMixin
from .frontend_requests import FrontendRequests
from .history import HistoryMixin
from .interaction import InteractionMixin
from .load import LoadMixin
from .molsysmt_interface import MolSysMTInterfaceMixin
from .movie import MovieManager
from .panel_actions import _CYCLES_STILL_ACTIONS, _DEFERRED_MOVIE_ACTIONS, dispatch_panel_action
from .panel_mode import PanelModeMixin
from .popup_snapshot import PopupSnapshotMixin

# The new Mixins
from .regions import RegionsMixin
from .runtime_router import WidgetRuntimeRouter, is_envelope
from .scene import SceneMixin
from .scene_registry import SceneRegistryMixin
from .state import StateMixin
from .visibility import VisibilityMixin
from .work_file_saves import WorkFileSaves

# A cold Qt software renderer can take over 15 s to draw the TcTIM figure.
_HEADLESS_RENDER_TIMEOUT_S = 45.0


def _finalize_notebook_widget(reference):
    widget = reference()
    if widget is not None:
        widget._close_connector()
        widget.layout.close()


class View(
    SceneRegistryMixin,
    HistoryMixin,
    ExportMixin,
    RegionsMixin,
    PanelModeMixin,
    LoadMixin,
    VisibilityMixin,
    SceneMixin,
    MolSysMTInterfaceMixin,
    StateMixin,
    PopupSnapshotMixin,
    InteractionMixin,
):
    """Mol* viewer widget with a Python-facing API.

    Provides structure loading, visibility control, shape management, and
    utilities to export static HTML views for documentation or sharing.
    """

    def _repr_mimebundle_(self, include=None, exclude=None):
        """Display a notebook host that can present independent result Views."""
        output = self.show(force=True, skip_digestion=True)
        return output._repr_mimebundle_(include=include, exclude=exclude) if output is not None else {}

    def _display_output(self):
        if isinstance(self.widget, MolSysViewerWidget):
            return self.addons.manager.presentations._surface()
        return self.widget

    @property
    def widget(self):
        """Return the host channel, creating the notebook widget on first access."""
        with self._widget_lock:
            if self._widget is not None:
                return self._widget
            if self.closed:
                raise RuntimeError("Cannot attach a widget to a closed view.")
            return self._attach_notebook_widget()

    def _attach_notebook_widget(self):
        widget = MolSysViewerWidget()
        try:
            with widget.hold_sync():
                for name, value in vars(self._initial_display).items():
                    if name != "layout":
                        setattr(widget, name, value)
                for name, value in vars(self._initial_display.layout).items():
                    setattr(widget.layout, name, value)
                widget.runtime_viewer_id = self._binary_viewer_id
                widget.runtime_session_id = self._binary_session_id
            widget._molsysviewer_view_ref = weakref.ref(self)
            self._connect_frontend(widget)
        except BaseException as error:
            for resource in (widget, widget.layout):
                try:
                    resource.close()
                except BaseException as cleanup_error:
                    error.add_note(f"Notebook attachment cleanup failed: {cleanup_error!r}")
            raise
        self._runtime_router = WidgetRuntimeRouter(self._binary_viewer_id, self._binary_session_id)
        widget._owner_callbacks = self._notebook_callbacks
        self._widget = widget
        self._initial_display = None
        weakref.finalize(self, _finalize_notebook_widget, weakref.ref(widget)).atexit = False
        return widget

    @property
    def _display_settings(self):
        """Read display preferences without creating a notebook widget."""
        with self._widget_lock:
            return self._widget if self._widget is not None else self._initial_display

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()
        return False

    @property
    def closed(self) -> bool:
        """Whether this view is retired and no longer accepts new work."""
        return self._closed

    @property
    def viewer(self):
        """The collection that currently owns this view, if any."""
        return self._viewer

    @property
    def id(self) -> str:
        """The stable runtime identity of this view."""
        return self._binary_viewer_id

    @property
    def title(self) -> str:
        """The editable title of this view."""
        return self._title

    @title.setter
    def title(self, title: str) -> None:
        from .collection import _MEMBERSHIP_LOCK

        with _MEMBERSHIP_LOCK:
            self._title = _display_title(title)
            if self._viewer is not None:
                self._viewer._publish_membership()

    def _project_edited(self):
        if self._viewer is not None:
            self._viewer._project_edited()

    @signal(tags=["viewer"])
    @digest()
    def close(self, *, skip_digestion: bool = False) -> None:
        """Release the frontend transport and widgets owned by this view.

        Closing retires the view before cleanup. Independent resources are
        attempted even when a provider or transport fails. Failures are raised;
        another close retries only failed actions. Successful cleanup is not
        repeated, including when a close callback calls close recursively.
        """
        with self._widget_lock:
            if self._close_in_progress:
                return
            if not self._closed:
                self._closed = True
                self._ready = False
                self._close_actions.extend(self._prepare_close_actions())
            if not self._close_actions:
                return
            actions, self._close_actions = self._close_actions, []
            self._close_in_progress = True
        try:
            self._run_close_actions(actions)
        finally:
            with self._widget_lock:
                self._close_in_progress = False

    def _run_close_actions(self, actions):
        """Attempt every phase and retain only failures for a subsequent close."""
        errors = []
        for name, operation in actions:
            try:
                operation()
            except BaseException as error:
                error.add_note(f"MolSysViewer cleanup failed: {name}. close() can retry this action.")
                errors.append(error)
                self._close_actions.append((name, operation))
        if len(errors) == 1:
            raise errors[0]
        if errors:
            raise BaseExceptionGroup("MolSysViewer could not release every owned resource", errors)

    def _prepare_close_actions(self):
        """Detach ownership and retain independently retryable cleanup actions."""
        actions = [
            ("viewer membership", lambda: _detach_closed_view(self)),
            ("pending molecular opening", self._cancel_opening),
            ("pending work-file saves", self._work_file_saves.close),
            ("pending frontend requests", self._frontend_requests.close),
            ("pending PNG requests", self._image_requests.close),
            ("add-on result plots", self._result_plots._dispose),
            ("point placement draft", self._point_placement._retire),
        ]
        if self._notebook_callbacks is not None:
            actions.insert(0, ("notebook owner callbacks", self._notebook_callbacks._close_callbacks))
        cycles = self.export._cycles_studio
        if cycles is not None:
            actions.insert(0, ("pending Studio Cycles render", cycles.close))
        linked = self.export._linked_cycles_preview
        if linked is not None:
            actions.insert(0, ("linked Cycles preview", linked.close))
        movie = getattr(self, "movie", None)
        if movie is not None:
            actions.insert(0, ("pending Movie review", movie._invalidate_observation))
            if movie._studio is not None:
                actions.insert(0, ("pending Studio Movie operations", movie._studio.close))
        presentations = getattr(self, "_presentations", None)
        if presentations is not None:
            # Capture child owners before a close callback can remove records.
            for record in list(presentations._records.values()):
                if record["destination"] is None:
                    actions.append(("unpresented result", record["view"].close))
            actions.append(("presentation source", presentations._source_closed))
        callbacks, self._close_callbacks = self._close_callbacks, []
        actions.extend(("close callback", callback) for callback in callbacks)
        actions.append(("frame callbacks", self._frame_change_callbacks.clear))
        actions.append(("frame events", self.player._frame_events.clear))
        actions.append(("molecular change callbacks", self._molecular_change_callbacks.clear))
        actions.append(("molecular change events", self._molecular_change_events.clear))
        for name in ("_hover_callbacks", "_click_callbacks", "_context_callbacks"):
            actions.append((name, getattr(self, name).clear))

        actions.extend(self._prepare_panel_close_actions())

        self.addons._notify_view_runtime = False
        for name in sorted(self.addons._active_runtime):
            actions.append((f"addon {name}", lambda name=name: self.addons._deactivate_addon(name)))
        for endpoint_id, _ in tuple(self._iter_structure_transfer_managers()):
            actions.append(
                (
                    "structure stream",
                    lambda endpoint_id=endpoint_id: self._cancel_binary_structure_stream(
                        "view closed",
                        target_endpoint_id=endpoint_id,
                    ),
                )
            )
        actions.append(("endpoint transfers", self._endpoint_transfers.clear))
        projection = self._current_molecular_projection
        if isinstance(projection, LazyMolecularMessage):
            actions.append(("molecular JSON cache", projection.release_cache))

        widget = self._widget
        layout = getattr(widget, "layout", None)
        actions.append(("widget callback", self._detach_widget_message_callback))
        if isinstance(widget, MolSysViewerWidget):
            actions.append(("widget owner", lambda: setattr(widget, "_molsysviewer_view_ref", None)))
        close_widget = getattr(widget, "close", None)
        if callable(close_widget):
            actions.append(("viewer widget", close_widget))
        close_layout = getattr(layout, "close", None)
        if layout is not widget and callable(close_layout):
            actions.append(("viewer layout", close_layout))
        # A notebook can retain the closed View long after its last draw.
        actions.append(("molecular identity cache", self._clear_identity_cache))
        return actions

    def _detach_widget_message_callback(self):
        widget = self._widget
        callback = getattr(self, "_widget_message_callback", None)
        on_msg = getattr(widget, "on_msg", None)
        if callback is not None and callable(on_msg):
            try:
                on_msg(callback, remove=True)
            except TypeError:
                # Non-Jupyter transports own their callback cleanup in close().
                pass
        self._widget_message_callback = None

    @signal(tags=["viewer", "init"])
    @dep_digest("anywidget")
    @dep_digest("molsysmt")
    def __init__(
        self,
        *,
        debug_js: bool | None = None,
        viewer_mode: str | None = None,
        controls_mode: str | None = None,
        panel_mode_style: str | None = None,
        height: str = "480px",
        transport: Any = None,
        background: Any = None,
    ) -> None:
        """Create an empty view with an optional initial canvas background.

        `background` accepts the same values as `scene.set_background()`,
        including `"dark"`, `"light"`, and custom colors. A value of `None`
        uses the renderer's default.
        """
        if background is not None:
            background = digest_background(background, caller="molsysviewer.viewer.View.__init__")

        self._closed = False
        self._close_in_progress = False
        self._close_actions = []
        self._close_callbacks = []
        self._presentations = None
        self._result_plots = ResultPlots(self)
        self._point_placement = PointPlacement(self)
        self._system_edits = SystemEditsManager(self)
        # `transport` lets a non-Jupyter host (e.g. the standalone Qt shell) inject
        # its own widget-like channel (see standalone_qt.QtViewChannel). It must
        # implement the small surface the view uses: send/on_msg, config attrs and
        # a `layout`. Defaults to the AnyWidget for Jupyter.
        self._widget_lock = RLock()
        self._widget = transport
        self._notebook_callbacks = _NotebookOwnerCallbacks() if transport is None else None
        self._initial_display = (
            SimpleNamespace(layout=SimpleNamespace(), has_molecular_system=False) if transport is None else None
        )
        display = self._display_settings
        self._debug_js = bool(debug_js) if debug_js is not None else False
        display.debug_js = self._debug_js
        self._js_logs: list[dict[str, str]] = []
        try:
            display.show_controls = bool(config.show_controls)
        except Exception:
            # If config is missing or misconfigured, fall back to defaults.
            display.show_controls = True

        display.layout.width = "100%"
        display.layout.height = height
        display.layout.min_height = "300px"

        self._already_shown = False
        self._viewer = None
        self._title = "Untitled"

        self._ready = False
        self._frontend_capabilities: dict[str, Any] = {}
        self._binary_viewer_id = f"view-{uuid.uuid4()}"
        self._binary_session_id = f"session-{uuid.uuid4()}"
        # R1 envelope authority: AnyWidget validates here. A remote connector
        # owns its session-level envelope router and hands this core the accepted
        # domain payload, while Qt keeps raw local messages.
        self._runtime_router: WidgetRuntimeRouter | None = None
        if isinstance(transport, MolSysViewerWidget):
            transport._molsysviewer_view_ref = weakref.ref(self)
            transport.runtime_viewer_id = self._binary_viewer_id
            transport.runtime_session_id = self._binary_session_id
            self._runtime_router = WidgetRuntimeRouter(self._binary_viewer_id, self._binary_session_id)
        bind_runtime_identity = getattr(transport, "bind_runtime_identity", None)
        if callable(bind_runtime_identity):
            bind_runtime_identity(self._binary_viewer_id, self._binary_session_id)
        # D3 backpressure: a frontend that never acknowledges must not pin the
        # retained float32 arrays forever. The deadline is checked on main-thread
        # entry points only (never from a timer thread, which would make
        # `widget.send` unsafe for AnyWidget). Generous by default so a slow
        # connection is not mistaken for a dead one.
        self._monotonic = time.monotonic
        embedded_transfer_manager = StructureTransferManager(
            self._binary_viewer_id,
            self._binary_session_id,
            timeout_s=30.0,
            monotonic=lambda: self._monotonic(),
        )
        self._endpoint_transfers = EndpointTransferRegistry(
            embedded_transfer_manager,
            lambda endpoint_id: StructureTransferManager(
                self._binary_viewer_id,
                self._binary_session_id,
                timeout_s=30.0,
                monotonic=lambda: self._monotonic(),
                stream_id=f"structures:{endpoint_id}",
            ),
        )
        # The current molecular projection ("current molecular state"), updated
        # on every load/rebuild. Its portable JSON body may remain lazy until a
        # compatibility/export consumer asks for it.
        self._current_molecular_projection: dict | None = None
        self._molecular_projection_revision = 0
        self._last_camera_snapshot: dict | None = None
        self._camera_projection_revision = 0
        self._pending_camera_intent: dict | None = None
        self._frontend_requests = FrontendRequests(
            publish=self._system_edits._after_unlock, abandon=self._abandon_frontend_request
        )
        # The synchronous export owns the scene lock until it returns. Its
        # private registry must complete inside it. Async PNG consumers
        # reacquire scene ownership before publishing a result.
        self._image_requests = FrontendRequests(abandon=self._abandon_frontend_request)
        self._work_file_saves = WorkFileSaves(self)
        self._current_figure_spec: dict | None = None
        self._last_image_export_event: dict | None = None
        self._pending_remote_image_downloads: dict[str, str] = {}
        self._movie_export_frames: list | None = None
        self._movie_export_done: bool = False
        self._last_hover_event: dict | None = None
        self._hover_telemetry_requested: bool = False
        self._hover_telemetry_active: bool = False
        self._last_click_event: dict | None = None
        self._last_context_event: dict | None = None
        self._last_context_action_event: dict | None = None
        self._hover_callbacks: list = []
        self._click_callbacks: list = []
        self._context_callbacks: list = []
        self._frame_change_callbacks: list = []
        self._molecular_change_callbacks: list = []
        self._molecular_change_events = deque()
        self._dispatching_molecular_changes = False
        self._last_active_selection_event: dict | None = None
        self._active_selection_recipe: list[dict[str, Any]] = []
        self._last_tool_state_event: dict | None = None
        self._webgl_context_lost: bool = False
        self._last_measurement_created_event: dict | None = None
        self._last_panel_mode_state_event: dict | None = None
        self._pending_panel_navigation: dict[str, dict] = {}
        self._shape_render_status: dict[str, dict] = {}
        self._shape_history: list[dict] = []
        self._annotation_history: list[dict] = []
        self._measurement_history: list[dict] = []
        self._section_history: list[dict] = []
        self._selection_history: list[dict] = []
        self._scene_owner_stack: list[str] = []
        self._scene_look: dict[str, dict] = {}
        self._player_state: dict[str, Any] = {}
        self._last_label: str | None = None
        self._empty = True
        self._load_blocks: list[dict[str, Any]] = []
        self._load_structure_count = 0
        self._current_structure_index: int = 0
        self._trajectory_comparison: dict[str, Any] | None = None
        self._trajectory_comparison_revision = 0
        self._last_reference_camera: dict | None = None
        self._atom_index_mapper = None
        self._structure_index_mapper = None
        self._rendered_transactions_acks: set = set()
        self._last_rendered_transaction: str | int | None = None

        self._regions: RegionsManager = RegionsManager(self)
        self._region_batch_depth = 0
        self._region_batch_operations: list[dict[str, Any]] = []
        self._region_batch_summary_dirty = False
        self._dynamic_region_cache: OrderedDict[tuple[str, int], tuple[int, ...]] = OrderedDict()
        self._dynamic_region_cache_limit: int = 512
        self._dynamic_region_evaluation_budget_ms: float = 25.0
        self._layers: LayersManager = LayersManager(self)
        self._scene_objects: Dict[tuple[str, str], SceneObject] = {}
        self._selections: Dict[str, Selection] = {}
        self._tag_managers = {
            "region": TagsManager("region", "region", lambda: self._regions.keys()),
            "shape": TagsManager(
                "shape",
                "shape",
                lambda: (tag for kind, tag in self._scene_objects if kind == "shape"),
            ),
            "interaction": TagsManager(
                "interaction",
                "interaction",
                lambda: (tag for kind, tag in self._scene_objects if kind == "interaction"),
            ),
            "annotation": TagsManager(
                "annotation",
                "annotation",
                lambda: (tag for kind, tag in self._scene_objects if kind == "annotation"),
            ),
            "measurement": TagsManager(
                "measurement",
                "measurement",
                lambda: (tag for kind, tag in self._scene_objects if kind == "measurement"),
            ),
            "section": TagsManager(
                "section",
                "section",
                lambda: (tag for kind, tag in self._scene_objects if kind == "section"),
            ),
            "layer": TagsManager("layer", "layer", lambda: self._layers.keys()),
            "selection": TagsManager("selection", "selection", lambda: self._selections.keys()),
        }
        self._region_uid_counter = 0
        self._global_hidden = False
        self._box_visible = False
        self._box_record: dict | None = None  # params last passed to show_box
        self._box_definition_revision = 0
        self._atom_color_layers: dict[str, dict[int, int]] = {"whole": {}}
        self._color_properties: dict[str, dict] = {}
        self._atom_color_map: dict[int, int] = {}  # resolved atomIndex → 0xRRGGBB
        self._region_order_counter: int = 0
        self._active_panel_widget: tuple[str, str, AddonPanelWidget] | None = None
        self._active_panel_widgets: dict[str | None, tuple[str, str, AddonPanelWidget]] = {}
        self._suspended_panel_widgets = {}

        self.whole = Whole(self)
        self.styles = StylesManager(self)
        self.colors = global_colors
        self.addons = ViewAddonsManager(self, global_addons)
        self.addons.bind_runtime()
        self.export = ExportManager(self)
        self.hover_target = InteractionTarget(
            self,
            event_getter_name="get_last_hover_event",
            empty_event_name="interaction_hover",
        )
        self.context_target = InteractionTarget(
            self,
            event_getter_name="get_last_context_event",
            empty_event_name="interaction_context_menu",
        )

        self.camera = CameraManager(self)

        # Register callback for JS->Python messages
        reference = weakref.ref(self) if transport is None else lambda: self

        def _handle_msg(widget, content, buffers):  # type: ignore[override]
            view = reference()
            if view is None:
                return
            if isinstance(widget, MolSysViewerWidget) and widget._receive_canvas_lifecycle(view, content):
                return
            view._handle_inbound_message(content)

        self._widget_message_callback = _handle_msg
        if transport is not None:
            self._connect_frontend(transport)

        self.molecular_system = None
        self.selection = None
        self.structure_indices = None
        self._molsys = None
        self._chemical_state: int | None = None
        self.structure_mask = None

        self.shapes = ShapesManager(self)
        self.annotations = AnnotationsManager(self)
        self.active_selection = ActiveSelection(self)
        self.measurements = MeasurementsManager(self)
        self.interactions = InteractionsManager(self)
        self.selections = SelectionsManager(self)
        self.history = SceneHistory(self)
        self.scene = SceneManager(self)
        self.player = PlayerManager(self)
        self.trajectory_plot = TrajectoryPlotManager(self)
        self.movie = MovieManager(self)
        try:
            display.autohide_controls = bool(config.autohide_controls)
        except Exception:
            display.autohide_controls = False
        scope = getattr(config, "autohide_scope", "controls")
        display.autohide_scope = scope if scope in ("controls", "canvas") else "controls"

        try:
            pos = list(config.controls_position)
            display.controls_position = pos
        except Exception:
            display.controls_position = ["top", "right"]

        try:
            pos_fs = list(config.controls_position_fullscreen)
            display.controls_position_fullscreen = pos_fs
        except Exception:
            display.controls_position_fullscreen = ["bottom", "right"]

        # Apply viewer_mode, controls_mode, and panel_mode_style presets
        self._apply_view_modes(viewer_mode=viewer_mode, controls_mode=controls_mode, panel_mode_style=panel_mode_style)
        if background is not None:
            self.scene.set_background(background, skip_digestion=True)

    def _connect_frontend(self, widget) -> None:
        self.addons._project_panel_states(widget)
        widget.on_msg(self._widget_message_callback)
        on_runtime_request = getattr(widget, "on_runtime_request", None)
        if callable(on_runtime_request):
            on_runtime_request(self._handle_connector_runtime_request)
        if hasattr(widget, "upload_consumer"):
            widget.upload_consumer = self._consume_remote_upload

    @contextmanager
    @signal()
    @digest()
    def attributed_to(self, owner: str, *, skip_digestion: bool = False):
        """Attribute scene objects created in this context to *owner*.

        Attribution is informational only. It never changes what the user may
        rename, move, hide, or delete from the scene.
        """
        if not isinstance(owner, str):
            raise TypeError("Scene object owner must be a string.")
        normalized = owner.strip()
        if not normalized:
            raise ValueError("Scene object owner must be a non-empty string.")
        self._scene_owner_stack.append(normalized)
        try:
            yield self
        finally:
            self._scene_owner_stack.pop()

    def _current_scene_owner(self) -> str | None:
        return self._scene_owner_stack[-1] if self._scene_owner_stack else None

    def _apply_view_modes(
        self, viewer_mode: str | None = None, controls_mode: str | None = None, panel_mode_style: str | None = None
    ) -> None:

        # Resolve viewer_mode, controls_mode, and panel_mode_style presets.
        # viewer_mode offers the Standard canvas or Cinema. The
        # ambient/split layouts that older presets exposed are still reachable
        # at runtime through panel_mode_style and the floating panel lock/dock
        # buttons; they share the same panel shell, not separate viewer modes.
        presets = {
            "standard": ("compact", "integrated"),
            "cinema": ("cinema", "integrated"),
        }

        # Retrieve values from config. `None` means "not chosen": until 2026-08-06
        # the sentinels were `"classic"` and `"drawer"`, which are also legitimate
        # answers, so a user who configured either got the preset's value instead
        # and had no way to ask for them at all.
        cfg_viewer_mode = getattr(config, "viewer_mode", "standard")
        cfg_controls_mode = getattr(config, "controls_mode", None)
        cfg_panel_mode_style = getattr(config, "panel_mode_style", None)

        # 1. Resolve viewer_mode. An explicitly requested viewer_mode is validated
        # strictly (removed presets raise instead of silently coercing); a stale or
        # historical config value falls back to "standard" defensively.
        if viewer_mode is not None:
            viewer_mode = digest_viewer_mode(viewer_mode)
        v_mode = viewer_mode if viewer_mode is not None else cfg_viewer_mode
        if v_mode not in presets:
            v_mode = "standard"

        preset_controls, preset_panel = presets[v_mode]

        # 2. Resolve controls_mode (explicit constructor/method arg > customized config > preset default)
        if controls_mode is not None:
            c_mode = digest_controls_mode(controls_mode)
        elif viewer_mode is not None:
            c_mode = preset_controls
        else:
            c_mode = cfg_controls_mode if cfg_controls_mode is not None else preset_controls

        c_mode_valid = c_mode if c_mode in ("compact", "cinema") else "compact"

        # 3. Resolve panel_mode_style (explicit constructor/method arg > customized config > preset default)
        if panel_mode_style is not None:
            p_style = panel_mode_style
        elif viewer_mode is not None:
            p_style = preset_panel
        else:
            p_style = cfg_panel_mode_style if cfg_panel_mode_style is not None else preset_panel

        p_style_valid = (
            p_style
            if p_style in ("drawer", "floating", "floating-unified", "integrated", "ambient", "split")
            else "drawer"
        )

        display = self._display_settings
        display.viewer_mode = v_mode
        display.controls_mode = c_mode_valid
        display.panel_mode_style = p_style_valid

    @signal(tags=["viewer"])
    @digest()
    def set_dimensions(
        self, width: str | None = None, height: str | None = None, *, skip_digestion: bool = False
    ) -> None:
        """Set the dimensions of the viewer widget.

        Parameters
        ----------
        width : str, optional
            The CSS width of the widget (e.g., '100%', '800px').
        height : str, optional
            The CSS height of the widget (e.g., '600px', '80%').
        """
        layout = self._display_settings.layout
        if width is not None:
            layout.width = width
        if height is not None:
            layout.height = height

    @signal(tags=["viewer", "visibility"])
    @digest()
    def set_canvas_visibility(self, visible: bool, *, skip_digestion: bool = False) -> None:
        """Set the visibility of the WebGL canvas.

        Parameters
        ----------
        visible : bool
            True to show the canvas, False to hide it.
        """
        self._send_to_frontend({"op": "set_canvas_visibility", "visible": bool(visible)})

    def _send_backend_error_ack(self, content: Mapping[str, Any], exc: Exception) -> None:
        event = content.get("event")
        action = content.get("action")
        error_payload = {
            "op": "backend_error_occurred",
            "trigger_event": event,
            "action": action,
            "error_type": type(exc).__name__,
            "error_message": str(exc),
        }
        owner = content.get("_studio_owner_endpoint_id", content.get("_work_file_owner_endpoint_id"))
        scoped_studio = action in {"save_work_file", "cancel_work_file"} or (
            isinstance(owner, str) and isinstance(content.get("request_id"), str)
        )
        if scoped_studio:
            host = f"widget-host:{self._binary_session_id}"
            error_payload["target_endpoint_id"] = owner if isinstance(owner, str) and owner != "primary" else host
            request_id = content.get("request_id")
            if isinstance(request_id, str):
                error_payload["request_id"] = request_id
        elif event in {"request_interaction_frame", "request_dynamic_region_evaluation"} or (
            event == "interaction_context_action"
            and action == "request_measurement_series"
            and "_query_endpoint_id" in content
        ):
            target = self._frame_query_target(content)
            if target is None:
                return
            error_payload["target_endpoint_id"] = target
            error_payload["request_id"] = content.get("request_id")
        try:
            emit_from_catalog(
                CATALOG["frontend_action_failed"],
                package_root=PACKAGE_ROOT,
                meta=META,
                extra=context_extra(
                    caller="molsysviewer.viewer._handle_frontend_event",
                    operation="frontend-interaction-action",
                    failure_class="frontend_backend_desync",
                    last_failure_reason=str(exc),
                    cause_exception_type=type(exc).__name__,
                    incident_kind="frontend_action_failed",
                    severity="error",
                    priority="normal",
                    diagnostic_confidence="high",
                    recommended_action="surface-error-to-user-and-preserve-python-state",
                    next_step="inspect-backend_error_occurred-payload",
                    retryable=False,
                    support_needed=False,
                    evidence={
                        "event": event,
                        "action": action,
                        "tag": content.get("tag"),
                        "payload_keys": sorted(str(key) for key in content.keys()),
                    },
                    extra={
                        "event": event,
                        "action": action,
                        "error_type": type(exc).__name__,
                        "error_message": str(exc),
                    },
                ),
            )
        except Exception as smonitor_exc:
            warnings.warn(
                "SMonitor failed while reporting frontend action error "
                f"{type(exc).__name__}: {exc!s}; SMonitor error: "
                f"{type(smonitor_exc).__name__}: {smonitor_exc!s}",
                RuntimeWarning,
                stacklevel=2,
            )
        if scoped_studio:
            # This accompanies an owner-correlated verdict and must reach that
            # same owner even while another endpoint's structure is streaming.
            if self._ready:
                self._transmit_widget_message(error_payload)
        else:
            self._send_runtime_only(error_payload)

    def _parse_selection_query_indices(self, expression: Any, syntax: str, *, element="atom", mask=None) -> list[int]:
        if self._molsys is None:
            raise ValueError("No molecular system loaded.")
        if syntax == "Indices":
            if isinstance(expression, str):
                text = expression.strip()
                if not text:
                    return []
                try:
                    parsed = json.loads(text)
                except json.JSONDecodeError:
                    parsed = [part.strip() for part in re.split(r"[\s,]+", text) if part.strip()]
            else:
                parsed = expression
            if isinstance(parsed, (int, np.integer)):
                return [int(parsed)]
            if not isinstance(parsed, (list, tuple, range, np.ndarray)):
                raise ValueError("Indices syntax requires a list of atom indices.")
            try:
                return [int(item) for item in parsed]
            except (TypeError, ValueError) as exc:
                raise ValueError("Indices syntax requires integer atom indices.") from exc

        selection = expression
        if not isinstance(selection, str) or selection.strip() == "":
            raise ValueError("Selection query requires a non-empty expression.")
        return self.selections._resolve_atoms(selection.strip(), element=element, mask=mask, syntax=syntax)

    @staticmethod
    def _copy_selection_recipe(recipe: Any) -> list[dict[str, Any]]:
        if not isinstance(recipe, list):
            return []
        return [dict(step) for step in recipe if isinstance(step, Mapping)]

    def _selection_recipe_step(
        self,
        *,
        source: str,
        op: str,
        atom_indices: Any,
        expression: Any | None = None,
        syntax: str | None = None,
        element: str | None = "atom",
    ) -> dict[str, Any]:
        step: dict[str, Any] = {
            "source": source,
            "op": op,
            "atom_indices": [int(item) for item in (atom_indices or [])],
        }
        if expression is not None:
            step["expression"] = expression
        if syntax is not None:
            step["syntax"] = syntax
        if element is not None:
            step["element"] = element
        return step

    def _set_active_selection_recipe(self, recipe: Any) -> None:
        self._active_selection_recipe = self._copy_selection_recipe(recipe)

    def _selection_recipe_after_step(
        self,
        previous_recipe: Any,
        step: dict[str, Any],
        op: str,
    ) -> list[dict[str, Any]]:
        if op == "replace":
            return [dict(step)]
        recipe = self._copy_selection_recipe(previous_recipe)
        recipe.append(dict(step))
        return recipe

    def _resolve_selection_recipe_step(
        self,
        step: Mapping[str, Any],
        atom_index_map: dict[int, int] | None,
    ) -> tuple[dict[str, Any] | None, list[int]]:
        updated = dict(step)
        source = str(updated.get("source") or "indices")
        if source == "query" and updated.get("expression") is not None:
            try:
                resolved = self._parse_selection_query_indices(
                    updated.get("expression"),
                    str(updated.get("syntax") or "MolSysMT"),
                    element=updated.get("element") or "atom",
                    mask=updated.get("mask"),
                )
            except Exception:
                raw_indices = updated.get("atom_indices")
                if atom_index_map is None or not isinstance(raw_indices, list):
                    raise
                resolved = self._remap_indices(raw_indices, atom_index_map)
        else:
            raw_indices = updated.get("atom_indices")
            if not isinstance(raw_indices, list):
                resolved = []
            elif atom_index_map is None:
                resolved = [int(item) for item in raw_indices]
            else:
                resolved = self._remap_indices(raw_indices, atom_index_map)

        if not resolved and source != "query":
            return None, []
        updated["atom_indices"] = list(resolved)
        return updated, list(resolved)

    def _replay_selection_recipe(
        self,
        recipe: Any,
        atom_index_map: dict[int, int] | None,
    ) -> tuple[list[dict[str, Any]], list[int]]:
        replayed_recipe: list[dict[str, Any]] = []
        result: list[int] = []
        for raw_step in self._copy_selection_recipe(recipe):
            step, incoming = self._resolve_selection_recipe_step(raw_step, atom_index_map)
            if step is None:
                continue
            op = str(step.get("op") or "replace")
            if op == "invert":
                n_atoms = int(self._molsys.get_n_atoms()) if self._molsys is not None else 0
                result = _combine(result, [], "invert", universe=range(n_atoms))
            elif op in {"replace", "add", "subtract", "intersect"}:
                result = _combine(result, incoming, op)  # type: ignore[arg-type]
            else:
                result = _combine(result, incoming, "replace")
                step["op"] = "replace"
            replayed_recipe.append(step)
        return replayed_recipe, result

    def _apply_selection_query_action(self, content: Mapping[str, Any]) -> None:
        expression = content.get("expression")
        syntax = str(content.get("syntax") or "MolSysMT")
        op = str(content.get("op") or "replace")
        if op not in {"replace", "add", "subtract", "intersect"}:
            raise ValueError(f"Unsupported selection query operation: {op!r}.")
        incoming = self._parse_selection_query_indices(expression, syntax)
        previous_recipe = self._copy_selection_recipe(self._active_selection_recipe)
        result = _combine(self.active_selection.atom_indices, incoming, op)  # type: ignore[arg-type]
        source = "indices" if syntax == "Indices" else "query"
        step = self._selection_recipe_step(
            source=source,
            op=op,
            atom_indices=incoming,
            expression=expression if source == "query" else None,
            syntax=syntax,
            element="atom",
        )
        next_recipe = self._selection_recipe_after_step(previous_recipe, step, op)
        self.active_selection.set(result, skip_digestion=True)
        self._set_active_selection_recipe(next_recipe)

    def _apply_active_selection_operation(self, operation: str) -> None:
        if self._molsys is None:
            raise ValueError("No molecular system loaded.")
        n_atoms = int(self._molsys.get_n_atoms())
        previous_recipe = self._copy_selection_recipe(self._active_selection_recipe)
        if operation == "all":
            result = list(range(n_atoms))
            step = self._selection_recipe_step(
                source="indices",
                op="replace",
                atom_indices=result,
                syntax="Indices",
            )
            next_recipe = [step]
        elif operation == "none":
            result = []
            next_recipe = []
        elif operation == "invert":
            result = _combine(
                self.active_selection.atom_indices,
                [],
                "invert",
                universe=range(n_atoms),
            )
            step = self._selection_recipe_step(
                source="indices",
                op="invert",
                atom_indices=[],
                syntax="Indices",
            )
            next_recipe = self._selection_recipe_after_step(previous_recipe, step, "invert")
        else:
            raise ValueError(f"Unsupported active selection operation: {operation!r}.")
        self.active_selection.set(result, skip_digestion=True)
        self._set_active_selection_recipe(next_recipe)

    def _preview_selection_query_action(self, content: Mapping[str, Any]) -> None:
        request_id = content.get("request_id")
        try:
            expression = content.get("expression")
            syntax = str(content.get("syntax") or "MolSysMT")
            atom_indices = self._parse_selection_query_indices(expression, syntax)
            payload = {
                "op": "selection_query_preview",
                "request_id": request_id,
                "ok": True,
                "count": len(atom_indices),
            }
        except Exception as exc:
            payload = {
                "op": "selection_query_preview",
                "request_id": request_id,
                "ok": False,
                "error_type": type(exc).__name__,
                "error_message": str(exc),
            }
        self._send_runtime_only(payload)

    def _active_selection_query_system(self) -> tuple[Any, list[int]]:
        atom_indices = list(self.active_selection.atom_indices)
        if len(atom_indices) == 0:
            raise ValueError("expand_selection requires a non-empty active selection.")
        if self._molsys is None:
            raise ValueError("No molecular system loaded.")
        return self._molsys, atom_indices

    @staticmethod
    def _flatten_atom_index_result(values: Any) -> list[int]:
        out: list[int] = []

        def visit(item: Any) -> None:
            if item is None:
                return
            if isinstance(item, (list, tuple, range, np.ndarray)):
                for subitem in item:
                    visit(subitem)
                return
            out.append(int(item))

        visit(values)
        return out

    def _expand_selection_action(self, content: Mapping[str, Any]) -> None:
        level = str(content.get("level") or "").strip().lower()
        if level == "spatial":
            self._expand_selection_spatial_action(content)
            return
        if level not in {"group", "component", "molecule", "chain", "entity"}:
            raise ValueError(f"Unsupported selection expansion level: {level!r}.")

        _, query_atoms = self._active_selection_query_system()
        if len(query_atoms) == 0:
            raise ValueError("expand_selection has no active atoms available in the loaded system.")

        expanded_atoms = self._atoms_for_selection_level(query_atoms, level)
        self.active_selection.set(expanded_atoms, skip_digestion=True)

    def _atoms_for_selection_level(self, atom_indices: list[int], level: str) -> list[int]:
        """Resolve a molecular scope without changing the active selection."""
        if self._molsys is None:
            raise ValueError("No molecular system loaded.")
        if level not in {"group", "component", "molecule", "chain", "entity"}:
            raise ValueError(f"Unsupported molecular scope: {level!r}.")
        level_indices = msm.get(
            self._molsys,
            element="atom",
            selection=atom_indices,
            **{f"{level}_index": True},
            output_type="values",
            skip_digestion=True,
        )
        deduped_level_indices = sorted({int(item) for item in level_indices if item is not None})
        if len(deduped_level_indices) == 0:
            return []

        atom_index_result = msm.get(
            self._molsys,
            element=level,
            selection=deduped_level_indices,
            atom_index=True,
            skip_digestion=True,
        )
        expanded_atoms = self._flatten_atom_index_result(atom_index_result)
        return sorted(set(expanded_atoms))

    def _expand_selection_spatial_action(self, content: Mapping[str, Any]) -> None:
        current_atoms = list(self.active_selection.atom_indices)
        if len(current_atoms) == 0:
            raise ValueError("spatial expand_selection requires a non-empty active selection.")
        try:
            distance = float(content.get("distance_angstroms"))
        except (TypeError, ValueError) as exc:
            raise ValueError("spatial expand_selection requires a numeric distance_angstroms value.") from exc
        if distance <= 0:
            raise ValueError("spatial expand_selection requires distance_angstroms > 0.")

        n_atoms = int(self._molsys.get_n_atoms()) if self._molsys is not None else 0
        all_atoms = list(range(n_atoms))
        contact_map = msm.structure.get_contacts(
            self._molsys,
            selection=all_atoms,
            selection_2=current_atoms,
            threshold=f"{distance:g} angstroms",
            pbc=False,
        )
        expanded_atoms = np.asarray(all_atoms)[np.where(contact_map.any(axis=2)[0])[0]].tolist()
        self.active_selection.set(expanded_atoms, skip_digestion=True)

    def _binary_structure_transport_limit(self) -> int | None:
        versions = self._frontend_capabilities.get("binary_structure_data")
        if (
            not bool(getattr(self.widget, "supports_array_native_buffers", False))
            or not isinstance(versions, (list, tuple))
            or not any(type(version) is int and version == ARRAY_NATIVE_PROTOCOL_VERSION for version in versions)
        ):
            return None
        max_buffer_bytes = self._frontend_capabilities.get("max_buffer_bytes")
        if not isinstance(max_buffer_bytes, int) or isinstance(max_buffer_bytes, bool) or max_buffer_bytes <= 0:
            return None
        return max_buffer_bytes

    def _discard_topology_projection(self):
        owner = self._viewer
        if owner is not None and owner._topology_cache is not None:
            owner._topology_cache.discard(self.id)

    def _new_lazy_molecular_projection(
        self,
        *,
        label: str | None,
    ) -> LazyMolecularMessage:
        if self._molsys is None:
            raise ValueError("No molecular system is available for projection.")
        self._molecular_projection_revision += 1
        self._discard_topology_projection()
        self.movie._invalidate_observation()
        revision = self._molecular_projection_revision
        molsys = self._molsys
        chemical_state = self._chemical_state
        return LazyMolecularMessage(
            label=label,
            multiple_structures=int(molsys.structures.n_structures) > 1,
            molecular_revision=revision,
            current_revision=lambda: self._molecular_projection_revision,
            builder=lambda inventory=None: build_json_molsys_message(
                molsys, label=label, chemical_state=chemical_state, _inventory=inventory
            ),
            copy_message=_copy_json_molsys_message,
            chemical_state=chemical_state,
        )

    def _materialize_molecular_projection(
        self,
        message: Mapping[str, Any],
        *,
        transfer_generation: int | None = None,
    ) -> dict[str, Any]:
        if is_lazy_molecular_message(message):
            return message.materialize(transfer_generation=transfer_generation)
        return dict(message)

    def _structure_transfer_manager(
        self,
        target_endpoint_id: str | None,
        *,
        create: bool = False,
    ) -> StructureTransferManager | None:
        return self._endpoint_transfers.manager(target_endpoint_id, create=create)

    def _iter_structure_transfer_managers(self):
        yield from self._endpoint_transfers.iter_managers()

    def _projection_is_current(self, message: Mapping[str, Any]) -> bool:
        return not self.closed and (
            not is_lazy_molecular_message(message)
            or (
                message is self._current_molecular_projection
                and message.molecular_revision == self._molecular_projection_revision
            )
        )

    @contextmanager
    def _preparing_delivery(self, manager: StructureTransferManager, endpoint: str | None):
        """Check the endpoint and the projection again after a connector calls back."""
        projection = self._current_molecular_projection
        revision = self._molecular_projection_revision
        with manager.preparing() as reserved:
            yield (
                lambda: (
                    reserved()
                    and not self.closed
                    and self._structure_transfer_manager(endpoint) is manager
                    and self._current_molecular_projection is projection
                    and self._molecular_projection_revision == revision
                )
            )

    def _try_send_array_native_molsys(
        self,
        message: Mapping[str, Any],
        target_endpoint_id: str | None = None,
    ) -> bool:
        """Stream the current MolSys as typed buffers.

        With ``target_endpoint_id`` the stream is addressed to a popup endpoint:
        the widget host relays each chunk to that popup instead of consuming it,
        so no endpoint keeps a spare full copy of the coordinates. Each endpoint
        owns one independent one-chunk-in-flight stream.
        """
        # Main-thread entry point: a stalled previous stream is released here.
        self._check_binary_structure_ack_timeout()
        if not self._projection_is_current(message):
            # Obsolete work cannot fall back to JSON either.
            return True
        if message.get("op") != "load_molsys_payload" or self._molsys is None:
            return False
        reference_sender = getattr(self.widget, "_send_array_native_reference", None)
        reference_versions = self._frontend_capabilities.get("array_native_molsys_ref")
        if (
            target_endpoint_id is None
            and is_lazy_molecular_message(message)
            and message.molecular_revision == self._molecular_projection_revision
            and callable(reference_sender)
            and isinstance(reference_versions, (list, tuple))
            and ARRAY_NATIVE_PROTOCOL_VERSION in reference_versions
        ):
            # Scheme-based connectors own their references and ordering. Do not
            # materialize the JSON fallback or infer a raw payload from a view.
            try:
                return bool(reference_sender(message, self._molsys))
            except Exception as exc:
                warn(
                    StructureStreamFallbackWarning(
                        f"Array-native scheme delivery failed; using JSON fallback: {exc}",
                    ),
                    stacklevel=2,
                )
                return False
        max_buffer_bytes = self._binary_structure_transport_limit()
        if max_buffer_bytes is None:
            return False
        # A v1 chunk must fit one complete frame of float32 XYZ coordinates.
        # Reject impossible limits before computing the molecular inventory.
        if max_buffer_bytes < 12 * int(self._molsys.get_n_atoms()):
            return False

        manager = self._structure_transfer_manager(target_endpoint_id, create=True)
        if manager is None:
            raise RuntimeError("structure transfer manager was not created")
        transfer: StructureTransfer | None = None
        reuse = None
        with self._preparing_delivery(manager, target_endpoint_id) as owns_delivery:

            def current():
                return owns_delivery() and (reuse is None or reuse.current())

            self._cancel_binary_structure_stream(
                "replaced by newer generation",
                target_endpoint_id=target_endpoint_id,
            )
            if not current():
                return True
            try:
                # Experimental on the primary AnyWidget stream only. A host's
                # capabilities do not negotiate a protocol for a relayed popup.
                versions = self._frontend_capabilities.get("binary_topology")
                typed = (
                    target_endpoint_id is None
                    and os.environ.get("MOLSYSVIEWER_EXPERIMENTAL_TYPED_TOPOLOGY") == "1"
                    and isinstance(versions, (tuple, list))
                    and any(type(version) is int and version == TOPOLOGY_VERSION for version in versions)
                )
                limit = max_buffer_bytes if typed else None
                owner = self._viewer
                if owner is not None and owner._topology_cache is not None and is_lazy_molecular_message(message):
                    reuse = owner._topology_cache.request(self, message, limit)
                    if reuse is not None and not reuse.current():
                        # Obsolete work must not start a transfer or a JSON fallback.
                        return True
                source = None
                if (
                    target_endpoint_id is None
                    and not typed
                    and isinstance(message, LazyMolecularMessage)
                    and not message.is_materialized
                    and message is self._current_molecular_projection
                ):
                    source = _Source.capture(self, message)
                payload = serialize_array_native_molsys(
                    self._molsys,
                    chemical_state=self._chemical_state,
                    topology_buffer_limit=limit,
                    _reuse=reuse,
                )
                metadata = payload.metadata
                if not current():
                    return True
                chunks = structure_chunks(payload, max_buffer_bytes)
                if not chunks:
                    return False
                begin = {
                    "op": "structure_data_begin",
                    "protocol_version": ARRAY_NATIVE_PROTOCOL_VERSION,
                    "chunk_count": len(chunks),
                    "metadata": metadata,
                    "label": message.get("label"),
                    "multiple_structures": bool(message.get("multiple_structures")),
                }
                # The connector owns the begin packet. Keep only the detached
                # static fields for a possible rejection of this generation.
                inventory = _fallback_inventory(metadata) if source is not None else None

                def fallback(generation):
                    if inventory is not None and source.matches(self) and self._current_molecular_projection is message:
                        return message.materialize(transfer_generation=generation, _inventory=inventory)
                    return self._materialize_molecular_projection(message, transfer_generation=generation)

                transfer = manager.start(
                    begin_message=begin,
                    chunks=chunks,
                    fallback_factory=fallback,
                    # Keep the parent ndarrays alive while chunk memoryviews are in flight.
                    payload=payload,
                    target_endpoint_id=target_endpoint_id,
                )
                self._transmit_widget_message(transfer.begin_message, list(payload.topology_buffers) or None)
                return True
            except Exception as exc:
                if transfer is None:
                    if not current():
                        return True
                else:
                    # A connector may have delivered begin before reporting
                    # failure. Retire that receiver just as for a failed chunk.
                    if manager.active is transfer and self._structure_transfer_manager(target_endpoint_id) is manager:
                        self._fallback_binary_structure_stream(
                            f"connector failed while starting structure transfer: {exc}",
                            target_endpoint_id=target_endpoint_id,
                        )
                    return True
                warn(
                    StructureStreamFallbackWarning(
                        f"Array-native AnyWidget delivery failed; using JSON fallback: {exc}",
                    ),
                    stacklevel=2,
                )
                return False

    def _check_binary_structure_ack_timeout(self) -> None:
        """Release a stream whose acknowledgement never arrived.

        Called from main-thread entry points only. There is deliberately no timer
        thread: `widget.send` is not safe to call off the kernel thread for
        AnyWidget, so the deadline is evaluated when the kernel next does work.
        """
        for _target_endpoint_id, manager in tuple(self._iter_structure_transfer_managers()):
            termination = manager.expire_if_due()
            if termination is not None:
                self._deliver_binary_structure_fallback(termination)

    def _cancel_binary_structure_stream(
        self,
        reason: str,
        *,
        target_endpoint_id: str | None | object = ...,
        notify_receiver: bool = True,
    ) -> None:
        managers = (
            tuple(self._iter_structure_transfer_managers())
            if target_endpoint_id is ...
            else ((target_endpoint_id, self._structure_transfer_manager(target_endpoint_id)),)
        )
        for endpoint_id, manager in managers:
            if manager is None:
                continue
            termination = manager.cancel(reason)
            if termination is not None and notify_receiver:
                self._transmit_binary_structure_cancel(
                    termination.transfer,
                    reason,
                    caller="View._cancel_binary_structure_stream",
                )

    def _transmit_binary_structure_cancel(
        self,
        transfer: StructureTransfer,
        reason: str,
        *,
        caller: str,
    ) -> None:
        """Tell the exact receiver to discard a released stream generation."""
        try:
            cancel: dict[str, Any] = {
                "op": "structure_data_cancel",
                "viewer_id": transfer.viewer_id,
                "session_id": transfer.session_id,
                "stream_id": transfer.stream_id,
                "generation": transfer.generation,
                "reason": reason,
            }
            if transfer.target_endpoint_id is not None:
                cancel["target_endpoint_id"] = transfer.target_endpoint_id
            # Not `_send_widget_message`: a cancel that flushed would release the
            # deferred scene ahead of the replacement generation this cancel is
            # making room for. They stay deferred and ride behind the new stream.
            self._transmit_widget_message(cancel)
        except Exception as exc:
            emit_suppressed_exception(
                caller,
                exc,
                context={
                    "generation": transfer.generation,
                    "target_endpoint_id": transfer.target_endpoint_id,
                    "reason": reason,
                },
            )

    def _transmit_binary_structure_chunk(self, chunk: TransferChunk) -> None:
        endpoint = chunk.message.get("target_endpoint_id")
        manager = self._structure_transfer_manager(endpoint)
        owner = manager.active if manager is not None else None
        try:
            self._transmit_widget_message(chunk.message, buffers=chunk.buffers)
        except Exception as exc:
            if (
                owner is None
                or self._structure_transfer_manager(endpoint) is not manager
                or manager.active is not owner
            ):
                return
            self._fallback_binary_structure_stream(
                f"connector failed while sending chunk {chunk.message['chunk_id']}: {exc}",
                target_endpoint_id=endpoint,
            )

    def _fallback_binary_structure_stream(
        self,
        reason: str,
        *,
        target_endpoint_id: str | None = None,
    ) -> None:
        manager = self._structure_transfer_manager(target_endpoint_id)
        termination = manager.fallback(reason) if manager is not None else None
        if termination is None:
            return
        self._deliver_binary_structure_fallback(termination)

    def _deliver_binary_structure_fallback(
        self,
        termination: TransferTermination,
    ) -> None:
        transfer = termination.transfer
        reason = termination.reason
        target_endpoint_id = transfer.target_endpoint_id
        manager = self._structure_transfer_manager(target_endpoint_id)
        if manager is None or manager.has_active or self.closed:
            return
        with self._preparing_delivery(manager, target_endpoint_id) as current:
            # Tell the receiver to drop its half too; a frontend that is merely slow
            # (rather than gone) must not apply a generation Python has abandoned.
            self._transmit_binary_structure_cancel(
                transfer,
                reason,
                caller="View._fallback_binary_structure_stream.cancel",
            )
            # Materialize only after the abandoned receiver has been cancelled. If
            # the molecular revision changed unexpectedly, the lazy projection
            # raises instead of sending coordinates from a different generation.
            if not current():
                return
            fallback = transfer.materialize_fallback()
            if not current():
                return
            emit_from_catalog(
                CATALOG["structure_data_stream_fallback"],
                package_root=PACKAGE_ROOT,
                meta=META,
                extra=context_extra(
                    caller="molsysviewer.viewer._fallback_binary_structure_stream",
                    operation="array-native-structure-stream",
                    failure_class="stream_fallback_to_json",
                    last_failure_reason=reason,
                ),
            )
            warn(
                StructureStreamFallbackWarning(
                    f"Array-native stream failed; using JSON fallback: {reason}",
                ),
                stacklevel=2,
            )
            if not current():
                return
        if target_endpoint_id is not None:
            # A popup-targeted stream must not fall back into the host, which
            # already holds this structure; the JSON load carries the target so
            # the host relays it to the popup that was waiting for it.
            fallback = {**fallback, "target_endpoint_id": target_endpoint_id}
        elif self._endpoint_transfers.popup_count:
            fallback = {**fallback, "target_endpoint_id": f"widget-host:{self._binary_session_id}"}
        # `_send_widget_message`, so the JSON load goes out first and its
        # post-transmit flush releases the scene behind it — the same ordering
        # the binary path gets from `structure_data_complete`.
        self._send_widget_message(
            fallback,
            defer_for_endpoint=target_endpoint_id,
        )
        # Keep an inactive popup manager until the endpoint closes. Its
        # generation counter is part of the receiver identity; recreating the
        # manager would restart at 1 and the live popup would reject the load.

    def _handle_binary_structure_event(self, content: Mapping[str, Any]) -> None:
        # An acknowledgement that arrives after the deadline belongs to a stream
        # Python has already given up on; release it before looking at the event.
        self._check_binary_structure_ack_timeout()
        target_endpoint_id = content.get("target_endpoint_id")
        if not isinstance(target_endpoint_id, str):
            target_endpoint_id = None
        manager = self._structure_transfer_manager(target_endpoint_id)
        if manager is None:
            warnings.warn(
                "Ignored array-native acknowledgement for a closed endpoint.",
                RuntimeWarning,
                stacklevel=2,
            )
            return
        result = manager.handle_event(content)
        if result.disposition is AckDisposition.FOREIGN:
            warnings.warn(
                "Ignored array-native acknowledgement for another endpoint or generation.",
                RuntimeWarning,
                stacklevel=2,
            )
            return
        if result.disposition is AckDisposition.SEND_CHUNK:
            if result.chunk is None:
                raise RuntimeError("transfer manager requested a missing chunk")
            self._transmit_binary_structure_chunk(result.chunk)
        elif result.disposition is AckDisposition.COMPLETED:
            # The frontend builds the structure and *then* reports complete,
            # so this is the first moment a scene message can land on
            # something to draw on.
            self._flush_deferred_widget_messages(target_endpoint_id)
            # The manager outlives this generation. See the fallback path above.
        elif result.disposition is AckDisposition.FALLBACK:
            if result.termination is None:
                raise RuntimeError("transfer manager returned fallback without termination")
            self._deliver_binary_structure_fallback(result.termination)

    def _send_widget_message(
        self,
        message: Mapping[str, Any],
        buffers: Any = None,
        *,
        defer_for_endpoint: str | None = None,
    ) -> None:
        """Single outbound chokepoint for scene messages.

        Every live send from ``View`` funnels through here with the domain
        message. Each message is ordered behind the structure of the destination
        named by ``defer_for_endpoint``; the default destination is the embedded
        host.

        That ordering used to be free. On the JSON path the frontend applies
        ``load_molsys_payload`` to completion before it takes the next message off
        its queue, so a scene op could never overtake its structure. The
        array-native data plane broke that guarantee without anyone noticing:
        `_try_send_array_native_molsys` returns as soon as ``structure_data_begin``
        is on the wire, and the structure is only built in the browser several
        ack round-trips later, when the last chunk lands. Everything sent in
        between arrives at a frontend with no structure — and the handlers that
        need one (`addMeasurement`, the annotation and region handlers) return
        silently rather than fail. A measurement or a label created from Python
        before the widget was displayed was simply never drawn.

        So while a generation is in flight, scene messages wait here and are
        flushed once the frontend confirms the structure is applied. Visual
        captures, including live PNGs, need the applied structure and expire
        if the stream cannot finish. Transport, bootstrap and lifecycle control
        use ``_transmit_widget_message`` directly to keep the handshake runnable.
        """
        manager = self._structure_transfer_manager(defer_for_endpoint)
        if manager is not None and manager.blocks_scene:
            self._endpoint_transfers.defer(defer_for_endpoint, message, buffers)
            return
        self._transmit_widget_message(message, buffers)
        # Drains a backlog that outlived its stream even if some exit path forgot
        # to flush, so a lost flush degrades to a late delivery, never a lost one.
        self._flush_deferred_widget_messages(defer_for_endpoint)

    def _abandon_frontend_request(self, request) -> None:
        """Release an exact renderer barrier, including an unsent capture.

        This is lifecycle control, independent of its canvas's structural queue.
        Async capture publishes after molecular ownership is released. A
        blocking PNG export can also retire its request while it owns the scene.
        Successful capture never sends an abort.
        """
        operation = {"visual_state_snapshot": "request_visual_state", "image_export": "request_image_export"}.get(
            request.reply_event
        )
        if operation is None:
            return
        endpoint = None if request.endpoint_id == "primary" else request.endpoint_id
        self._endpoint_transfers.discard_deferred(
            endpoint,
            lambda message: (
                message.get("op") == operation
                and message.get("request_id") == request.request_id
                and message.get("capture_revision") == request.revision
            ),
        )
        if self._ready or self.closed:
            message = {
                "op": "cancel_visual_state",
                "request_id": request.request_id,
                "capture_revision": request.revision,
            }
            if endpoint is not None:
                message["target_endpoint_id"] = endpoint
            if request.canvas_mount_id is not None:
                message["canvas_mount_id"] = request.canvas_mount_id
            self._transmit_widget_message(message)

    def _transmit_widget_message(self, message: Mapping[str, Any], buffers: Any = None) -> None:
        """Hand a message to the connector, bypassing the structure-stream gate.

        The connector owns its wire format: ``MolSysViewerWidget.send`` wraps
        control-plane messages in a RuntimeEnvelope (R1). A remote connector
        applies its session envelope at the same seam; Qt keeps raw local
        messages. ``raw``/``data_plane`` messages and their buffers pass through
        unwrapped. The ``initial_messages`` trait keeps domain messages because
        wrapping happens below this chokepoint, at the connector.
        """
        widget = self._widget
        if widget is None:
            return
        if buffers is None:
            widget.send(message)
        else:
            widget.send(message, buffers=buffers)

    def _flush_deferred_widget_messages(
        self,
        target_endpoint_id: str | None = None,
    ) -> None:
        """Send what waited for the structure, in the order it was produced."""
        state = self._endpoint_transfers.begin_flush(target_endpoint_id)
        if state is None:
            return
        try:
            while state.deferred:
                manager = self._structure_transfer_manager(target_endpoint_id)
                if manager is not None and manager.blocks_scene:
                    # A newer generation started mid-flush; the rest waits for it
                    # rather than overtaking the structure it is about to replace.
                    break
                message, buffers = state.deferred.popleft()
                self._transmit_widget_message(message, buffers)
        finally:
            self._endpoint_transfers.end_flush(state)

    def _handle_inbound_message(self, content: Any) -> None:
        """Validate + unwrap an inbound envelope, or pass raw messages through.

        Raw bootstrap/data-plane messages and non-AnyWidget connectors go straight
        to ``_handle_frontend_event``. Enveloped control messages are validated and
        deduplicated by the authority router: a duplicate command is acknowledged
        without re-applying it; a rejected envelope is diagnosed and dropped.
        """
        if self.closed:
            return
        if self._runtime_router is None or not is_envelope(content):
            self._handle_frontend_event(content)
            return
        result = self._runtime_router.route_inbound(content)
        if result.status == "accepted":
            # Transport-level request: it needs the envelope to correlate its
            # answer, so it is served here rather than in the domain handler.
            if result.envelope.action == "request_popup_scene_snapshot":
                self._answer_popup_scene_snapshot(result.envelope)
                return
            message = result.message
            if result.envelope.action == "interaction_context_menu" and isinstance(message, Mapping):
                message = {**message, "_source_endpoint_id": result.envelope.endpoint_id}
            self._handle_frontend_event(message)
        elif result.status == "duplicate":
            self._transmit_widget_message(self._runtime_router.duplicate_ack(result.envelope))
        else:
            emit_suppressed_exception(
                "View._handle_inbound_message",
                ValueError(f"{result.reason}: {result.detail}"),
                context={"reason": result.reason},
            )

    def _handle_connector_runtime_request(self, request: Any) -> None:
        """Serve a request whose transport already validated its envelope."""
        if self.closed:
            return
        if getattr(request, "action", None) == "request_popup_scene_snapshot":
            self._answer_popup_scene_snapshot(request)

    def _answer_popup_scene_snapshot(self, request: Any) -> None:
        """Serve `request_popup_scene_snapshot` with the canonical projection.

        The answer is a correlated projection targeted at the widget host, which
        routes it to the popup endpoint that asked. The snapshot is built from
        live state; the host supplies its own ephemeral `endpointState`.
        """
        payload = request.payload if isinstance(request.payload, Mapping) else {}
        mode = payload.get("mode")
        popup_endpoint_id = payload.get("popup_endpoint_id")
        if mode in {"canvas", "panel"} and isinstance(popup_endpoint_id, str) and popup_endpoint_id:
            self._endpoint_transfers.register(popup_endpoint_id, mode)
        # D4: a canvas popup gets its molecular generation as typed buffers,
        # streamed straight to its endpoint, so neither the host nor Python keeps
        # a spare copy. Only then is the JSON load left out of the snapshot.
        binary_delivered = False
        if (
            not self._system_edits._blocked()
            and mode == "canvas"
            and isinstance(popup_endpoint_id, str)
            and popup_endpoint_id
            and self._current_molecular_projection is not None
        ):
            binary_delivered = self._try_send_array_native_molsys(
                self._current_molecular_projection,
                target_endpoint_id=popup_endpoint_id,
            )
        try:
            if mode not in {"canvas", "panel"}:
                raise ValueError(f"popup snapshot mode must be 'canvas' or 'panel', got {mode!r}")
            if self._system_edits._blocked():
                messages = [self._system_edits._message()]
            else:
                messages = self.build_popup_scene_snapshot(
                    mode,
                    endpoint=popup_endpoint_id,
                    include_molecular=not binary_delivered,
                )
        except ValueError as exc:
            emit_suppressed_exception(
                "View._answer_popup_scene_snapshot",
                exc,
                context={"mode": mode},
            )
            return
        runtime_router = self._runtime_router
        if runtime_router is None:
            runtime_router = getattr(self.widget, "router", None)
        if runtime_router is None:
            raise RuntimeError("popup snapshot request has no runtime router")
        self._send_widget_message(
            runtime_router.correlated_projection(
                request,
                action="popup_scene_snapshot",
                payload={
                    "event": "popup_scene_snapshot",
                    "mode": mode,
                    "popup_endpoint_id": popup_endpoint_id,
                    "messages": messages,
                },
            ),
            defer_for_endpoint=(
                popup_endpoint_id if isinstance(popup_endpoint_id, str) and popup_endpoint_id else None
            ),
        )

    def _deliver_transport_message(self, message: dict[str, Any]) -> None:
        message = self._project_site_pick(message)
        if message.get("op") in self._CAMERA_INTENT_OPS and "camera_revision" not in message:
            message = self._prepare_camera_intent_message(message)
        is_molecular = message.get("op") in self._MOLECULAR_LOAD_OPS
        if not is_molecular:
            target = message.get("target_endpoint_id")
            if isinstance(target, str) and target:
                endpoint = None if target == f"widget-host:{self._binary_session_id}" else target
                self._send_widget_message(message, defer_for_endpoint=endpoint)
                return
            endpoints = tuple(self._endpoint_transfers.mode_items())
            # Each renderer must receive its clear/scene operations on the same
            # ordered path as its own structure. Relaying after the primary
            # applies a command can let a faster popup load first, then clear
            # the new generation. Explicit destinations also prevent fanout of
            # the primary copy a second time in the widget host.
            primary = (
                {**message, "target_endpoint_id": f"widget-host:{self._binary_session_id}"} if endpoints else message
            )
            self._send_widget_message(primary)
            for endpoint_id, _mode in endpoints:
                self._send_widget_message(
                    {**message, "target_endpoint_id": endpoint_id}, defer_for_endpoint=endpoint_id
                )
            return
        if not self._try_send_array_native_molsys(message):
            primary = self._materialize_molecular_projection(message)
            if self._endpoint_transfers.popup_count:
                primary = {**primary, "target_endpoint_id": f"widget-host:{self._binary_session_id}"}
            self._send_widget_message(primary)
        for endpoint_id, mode in tuple(self._endpoint_transfers.mode_items()):
            if mode != "canvas":
                continue
            if not self._try_send_array_native_molsys(
                message,
                target_endpoint_id=endpoint_id,
            ):
                fallback = self._materialize_molecular_projection(message)
                self._send_widget_message(
                    {
                        **fallback,
                        "target_endpoint_id": endpoint_id,
                    },
                    defer_for_endpoint=endpoint_id,
                )

    def _prepare_camera_intent_message(self, message: Mapping[str, Any]) -> dict[str, Any]:
        """Detach one authority navigation intent before any endpoint fanout.

        Passive camera telemetry and portable scene records do not advance this
        renderer-local ordering domain. An explicit pre-ready request remains a
        command for the first primary canvas; it is never a popup camera cache.
        """
        if message.get("op") == "set_camera_snapshot" and not message.get("snapshot"):
            return dict(message)
        self._camera_projection_revision += 1
        stamped = {**deepcopy(dict(message)), "camera_revision": self._camera_projection_revision}
        self._pending_camera_intent = deepcopy(stamped) if not self._ready else None
        return stamped

    def _deliver_pending_camera_intent(self) -> None:
        pending = self._pending_camera_intent
        if pending is None:
            return
        self._pending_camera_intent = None
        message = deepcopy(pending)
        # The primary's pending explicit command must not rewind an existing
        # popup. Native/remote connectors retain their owned primary default.
        if self._runtime_router is not None:
            message["target_endpoint_id"] = f"widget-host:{self._binary_session_id}"
        try:
            self._send_widget_message(message)
        except BaseException:
            if self._camera_projection_revision == pending["camera_revision"]:
                self._pending_camera_intent = pending
            raise

    def _canvas_event_target(self, endpoint: Any) -> str | None:
        """Resolve a host-stamped event owner to a live canvas endpoint."""
        host = f"widget-host:{self._binary_session_id}"
        if endpoint in ("primary", host):
            return host
        if isinstance(endpoint, str):
            state = self._endpoint_transfers.state(endpoint)
            if state is not None and state.mode == "canvas":
                return endpoint
        return None

    def _frame_query_target(self, content: Mapping[str, Any]) -> str | None:
        endpoint = content.get("_query_endpoint_id", "primary")
        # A detached Studio can inspect a measurement without owning a canvas.
        if (
            content.get("event") == "interaction_context_action"
            and content.get("action") == "request_measurement_series"
            and isinstance(endpoint, str)
            and self._endpoint_transfers.modes.get(endpoint) == "panel"
        ):
            return endpoint
        return self._canvas_event_target(endpoint)

    def _is_read_only_addon_request(self, content: Mapping[str, Any]) -> bool:
        """Classify only a currently mounted, endpoint-owned panel action."""
        from ..addons import AddonPanelWidget

        if content.get("event") != "addon_panel_action":
            return False
        endpoint = content.get("_panel_endpoint_id")
        if endpoint is not None and (not isinstance(endpoint, str) or endpoint not in self._endpoint_transfers.modes):
            return False
        active = self._active_panel_widgets.get(endpoint)
        return bool(
            active is not None
            and (content.get("addon"), content.get("panel")) == active[:2]
            and active[2]._view is self
            and content.get("mount_id") in (None, active[2]._mount_id)
            and AddonPanelWidget._accepts_pending_action(active[2], content.get("content"))
        )

    def _handle_frontend_event(self, content: Mapping[str, Any], *, _frame_receipt=None) -> None:
        if self.closed:
            return
        event = content.get("event")
        if event in {"request_widget_runtime_source", "request_popup_source"}:
            # Immutable bundled source needs neither a molecular index space
            # nor scene ownership. Reply on the connector's caller thread,
            # even while another thread edits the scene, and before _ready:
            # the bootstrap cannot become ready without this very response.
            if not self.closed:
                operation = "widget_runtime_source" if event == "request_widget_runtime_source" else "popup_source"
                self._transmit_widget_message({"op": operation, "source": MolSysViewerWidget._viewer_js_source})
            return
        if content.get("event") == "popup_endpoint_closed":
            endpoint = content.get("popup_endpoint_id")
            if isinstance(endpoint, str) and endpoint:
                # Retire pending intentions in their own thread-safe registries
                # before a later reply can win while the scene lock is busy.
                # Notifications still wait for the outer molecular unlock.
                self._work_file_saves.cancel_endpoint(endpoint)
                if self.movie._studio is not None:
                    self.movie._studio.cancel_endpoint(endpoint)
                self._frontend_requests.cancel_endpoint(endpoint)
                self._image_requests.cancel_endpoint(endpoint)
        if event == "image_export" and "capture_revision" in content:
            # The widget host stamps relayed popup replies. Qt's raw messages
            # originate at the primary canvas. Studio has an independent broker.
            if not self.closed and "studio_image_request_id" not in content:
                endpoint = content.get("_capture_endpoint_id", "primary")
                if endpoint == f"widget-host:{self._binary_session_id}":
                    endpoint = "primary"
                # A delivered renderer error is a valid reply. The public image
                # exporter surfaces the renderer's error instead of parsing a PNG.
                self._image_requests.receive({"ok": True, **content}, endpoint_id=endpoint)
            return
        if content.get("event") == "visual_state_snapshot":
            # Publish outside the molecular lock: ipykernel can resume the
            # awaiting task before this connector callback returns.
            if not self.closed:
                endpoint = content.get("_capture_endpoint_id", "primary")
                if endpoint == f"widget-host:{self._binary_session_id}":
                    endpoint = "primary"
                self._frontend_requests.receive(dict(content), endpoint_id=endpoint)
            return
        if event == "camera_snapshot":
            mount = content.get("canvas_mount_id")
            if mount and isinstance(self._widget, MolSysViewerWidget):
                if mount not in self._widget._canvas_mount_ids:
                    return
                selected = self._widget._collection_mount_id
                if selected is not None and selected != mount:
                    return
                if selected is None and self._viewer is not None and self._viewer._presentation is not None:
                    # A provisional renderer can report its default camera
                    # before replay. Keep the last committed camera until mounted.
                    if self._viewer._presentation.has_clients and not self._already_shown:
                        return
            self.camera._receive_snapshot(content)
            return
        # Lifecycle acknowledgements and frame queries carry no edit intent.
        # A real kernel can deliver them on another registered thread while an
        # edit owns the View. Preserve them until release, then re-enter through
        # the connector's host loop; scene commands keep their ordinary rejection.
        defer = None
        async_visual_intent = (
            event == "interaction_context_action"
            and content.get("action") in _DEFERRED_MOVIE_ACTIONS | _CYCLES_STILL_ACTIONS
        )
        if event == "trajectory_frame_changed":
            if _frame_receipt is None:
                _frame_receipt = self.player._frame_receipt()
            # Kernel comms can race a seek or pause. Resume on the connector's
            # owner loop after unlock. Without a loop, keep rejection on the
            # sender instead of failing the unrelated operation at unlock.
            widget = self._widget
            if isinstance(widget, MolSysViewerWidget) and widget._has_running_owner_loop():
                retained = deepcopy(dict(content))
                retained_context = copy_context()

                def defer():
                    if not self.closed:
                        widget._post_to_owner(
                            lambda: retained_context.run(
                                self._handle_frontend_event, retained, _frame_receipt=_frame_receipt
                            )
                        )
        elif (
            content.get("event")
            in {
                "ready",
                "registry_cleared",
                "popup_endpoint_closed",
                "structure_data_begin_ack",
                "structure_data_chunk_ack",
                "structure_data_complete",
                "structure_data_error",
                "request_dynamic_region_evaluation",
                "request_interaction_frame",
                "result_plot_closed",
                "point_placement_cancelled",
                "point_placement_confirmed",
                "panel_suspend",
            }
            or async_visual_intent
        ):
            # Live capture controls have an async owner and are revalidated
            # after admission. Preserve their UI correlation during scene edits.
            retained = deepcopy(dict(content)) if async_visual_intent else dict(content)
            retained_context = copy_context()

            def defer():
                if not self.closed:
                    try:
                        self.widget._schedule_callback(
                            0, lambda: retained_context.run(self._handle_frontend_event, retained)
                        )
                    except RuntimeError:
                        if not self.closed:
                            raise

        with self._system_edits._locked(defer=defer) as acquired:
            if acquired:
                # Expiry can release arrays and deliver fallback, so it shares
                # the scene owner rather than mutating a concurrent edit.
                self._check_binary_structure_ack_timeout()
                self._handle_frontend_event_guarded(content, _frame_receipt=_frame_receipt)
                if event in ("trajectory_frame_changed", "interaction_context_action"):
                    self._project_edited()

    def _handle_frontend_event_guarded(self, content: Mapping[str, Any], *, _frame_receipt=None) -> None:
        if self.closed:
            return
        event = content.get("event")
        if self._system_edits._blocked():
            if event == "interaction_context_action" and content.get("action") == "sync_system_edits":
                try:
                    self._system_edits.synchronize()
                except Exception as exc:
                    self._send_backend_error_ack(content, exc)
                return
            if event == "ready":
                capabilities = content.get("capabilities")
                self._frontend_capabilities = dict(capabilities) if isinstance(capabilities, Mapping) else {}
                self._ready = True
                self._system_edits._notify(self)
                return
            if (
                event
                not in {
                    "widget_resize",
                    "popup_endpoint_closed",
                    "structure_data_begin_ack",
                    "structure_data_chunk_ack",
                    "structure_data_complete",
                    "structure_data_error",
                    "panel_unmount",
                    "panel_suspend",
                    "result_plot_closed",
                    "point_placement_cancelled",
                    "js_log",
                }
                and not self._is_read_only_addon_request(content)
                and not (
                    event == "interaction_context_action"
                    and (
                        content.get("action") in ("cancel_work_file", "cancel_opening")
                        or content.get("action") in _CYCLES_STILL_ACTIONS
                    )
                )
            ):
                self._system_edits._notify(self)
                return
        if event == "widget_resize":
            height = content.get("height")
            width = content.get("width")
            if height is not None:
                self.widget.layout.height = f"{height}px"
            if width is not None:
                self.widget.layout.width = f"{width}px"
            return
        elif event == "ready":
            mount = content.get("canvas_mount_id")
            if mount is not None and isinstance(self._widget, MolSysViewerWidget):
                if mount not in self._widget._canvas_mount_ids:
                    return
                if self._ready and len(self._widget._canvas_mount_ids) > 1:
                    # An additional output needs its own bootstrap. Broadcasting a
                    # second structure load would reset the already visible camera.
                    for message in self._build_embedded_runtime_snapshot():
                        if message["op"] == "set_trajectory_frame":
                            # Without a reload on the leader, a stationary frame
                            # produces no playback event for the newly joined mirror.
                            message["playback_projection"] = self._export_view_state().get("playback")
                        self._send_widget_message({**message, "canvas_mount_id": mount})
                    return
            capabilities = content.get("capabilities")
            self._frontend_capabilities = dict(capabilities) if isinstance(capabilities, Mapping) else {}
            self._ready = True
            binary_delivered = False
            if self._current_molecular_projection is not None:
                binary_delivered = self._try_send_array_native_molsys(self._current_molecular_projection)
            messages = self._build_embedded_runtime_snapshot(
                include_molecular=not binary_delivered,
            )
            for message in messages:
                self._deliver_transport_message(message)
            self._deliver_pending_camera_intent()
            self._deliver_pending_panel_navigation()
            if self.export._cycles_studio is not None:
                self.export._cycles_studio.publish()
        elif event in {
            "structure_data_begin_ack",
            "structure_data_chunk_ack",
            "structure_data_complete",
            "structure_data_error",
        }:
            self._handle_binary_structure_event(content)
        elif event == "popup_endpoint_closed":
            endpoint_id = content.get("popup_endpoint_id")
            if not isinstance(endpoint_id, str) or not endpoint_id:
                warnings.warn(
                    "Ignored popup close event without a valid endpoint id.",
                    RuntimeWarning,
                    stacklevel=2,
                )
                return
            self._cancel_opening(endpoint=endpoint_id)
            self._work_file_saves.cancel_endpoint(endpoint_id)
            if self.movie._studio is not None:
                self.movie._studio.cancel_endpoint(endpoint_id)
            self._cancel_binary_structure_stream(
                "popup endpoint closed",
                target_endpoint_id=endpoint_id,
                notify_receiver=False,
            )
            self._close_panels_for_endpoint(endpoint_id)
            self._frontend_requests.cancel_endpoint(endpoint_id)
            self._endpoint_transfers.close(endpoint_id)
            self._result_plots._close_endpoint(endpoint_id)
            self._point_placement._close_endpoint(endpoint_id)
        elif event == "popup_endpoint_opened":
            # The live Qt host has already authenticated the popup ready event.
            # Widgets register through their canonical snapshot request instead.
            endpoint_id = content.get("popup_endpoint_id")
            mode = content.get("mode")
            if isinstance(endpoint_id, str) and endpoint_id and mode in ("canvas", "panel"):
                self._endpoint_transfers.register(endpoint_id, mode)
        elif event == "layer_ack":
            tag = content.get("tag")
            # Ignore acks for tags that are already registered as individual scene
            # objects (shapes/annotations/measurements).  Mol* sends a layer_ack
            # for every Mol* node — including one per sphere in a batch — but
            # Python tracks those under _scene_objects, not _layers.
            kind = str(content.get("kind") or "layer")
            if tag and (kind, tag) not in self._scene_objects:
                if tag not in self._layers:
                    layer = Layer(self, tag, kind=content.get("kind"), meta=content.get("meta") or {})
                    dict.__setitem__(self._layers, tag, layer)
                else:
                    layer = self._layers[tag]
                    layer._kind = content.get("kind", layer.kind)
                    if content.get("meta"):
                        layer.meta.update(content.get("meta"))
        elif event == "layer_deleted":
            tag = content.get("tag")
            if tag and content.get("kind") != "interaction":
                self._unregister_layer(tag)
        elif event in {"region_ack", "region_deleted", "registry_cleared"}:
            # A canvas acknowledges a Python projection. Its reply can arrive
            # after the same tag was restored or its membership changed.
            pass
        elif event == "js_log" and self._debug_js:
            level = str(content.get("level", "info")).upper()
            message = content.get("message", "")
            entry = {"level": level, "message": message}
            self._js_logs.append(entry)
            print(f"[JS {level}] {message}")
        elif event == "image_export":
            self._last_image_export_event = dict(content)
            self._complete_remote_image_download(content)
        elif event == "movie_frame":
            if self._movie_export_frames is not None:
                self._movie_export_frames.append(dict(content))
        elif event == "movie_export_done":
            self._movie_export_done = True
        elif event == "interaction_hover":
            if not self._hover_telemetry_active:
                return
            pick = self._enrich_interaction_payload(dict(content))
            self._last_hover_event = pick
            for cb in list(self._hover_callbacks):
                cb(deepcopy(pick))
        elif event == "interaction_click":
            pick = self._enrich_interaction_payload(dict(content))
            self._last_click_event = pick
            for cb in list(self._click_callbacks):
                cb(deepcopy(pick))
        elif event == "interaction_context_menu":
            source_endpoint_id = content.get("_source_endpoint_id")
            payload = dict(content)
            payload.pop("_source_endpoint_id", None)
            pick = self._enrich_interaction_payload(payload)
            self._last_context_event = pick
            for cb in list(self._context_callbacks):
                cb(deepcopy(pick))
            self._project_remote_context_target(
                pick,
                source_endpoint_id=source_endpoint_id,
            )
        elif event == "selection_query_preview_request":
            self._preview_selection_query_action(content)
        elif event == "webgl_context_lost":
            # The browser dropped the WebGL context (GPU crash, sleep/wake, driver
            # reset). Mol* restores the scene from its retained state on recovery;
            # here we only surface a queryable state and a diagnostic signal.
            self._webgl_context_lost = True
            emit_from_catalog(
                CATALOG["webgl_context_lost"],
                package_root=PACKAGE_ROOT,
                meta=META,
            )
        elif event == "webgl_context_restored":
            self._webgl_context_lost = False
            emit_from_catalog(
                CATALOG["webgl_context_restored"],
                package_root=PACKAGE_ROOT,
                meta=META,
            )
        elif event == "scene_history_undo":
            self.history.undo()
            return
        elif event == "scene_history_redo":
            self.history.redo()
            return
        elif event == "scene_history_coalescing_begin":
            self.history.begin_coalescing()
            return
        elif event == "scene_history_coalescing_end":
            self.history.end_coalescing()
            return
        elif event == "interaction_context_action":
            try:
                if content.get("action") != "compose_publication":
                    self._last_context_action_event = dict(content)
                dispatch_panel_action(self, content)
            except Exception as exc:
                self._send_backend_error_ack(content, exc)
                return
        elif event == "section_moved":
            tag = content.get("tag")
            raw_point = content.get("point")
            raw_normal = content.get("normal")
            if isinstance(tag, str) and tag.strip():
                section = self._scene_objects.get(("section", tag.strip()))
                if section is not None:
                    point = (
                        [float(v) for v in raw_point]
                        if isinstance(raw_point, (list, tuple)) and len(raw_point) == 3
                        else None
                    )
                    normal = (
                        [float(v) for v in raw_normal]
                        if isinstance(raw_normal, (list, tuple)) and len(raw_normal) == 3
                        else None
                    )
                    section.set_geometry(point=point, normal=normal, skip_digestion=True)
        elif event == "interaction_active_selection_changed":
            enriched = deepcopy(dict(content))
            atom_indices = list(content.get("atom_indices") or [])
            enriched["atom_indices"] = list(atom_indices)

            # A user pick is a mutating scene operation, so it is undoable through
            # the one scene history. Checkpoint only on a real change: a selection
            # that Python itself just set (e.g. during an undo/redo replay) echoes
            # back unchanged and must not add a spurious history entry.
            _previous_selection = list((self._last_active_selection_event or {}).get("atom_indices") or [])
            _selection_changed = atom_indices != _previous_selection or _selection_projection(
                enriched
            ) != _selection_projection(self._last_active_selection_event)
            if _selection_changed:
                self.history._begin_operation(("active_selection", "", "set"))  # noqa: SLF001

            if self._molsys is not None and len(atom_indices) > 0:
                try:
                    group_indices = sorted(
                        {
                            int(ii)
                            for ii in (
                                msm.get(
                                    self._molsys,
                                    element="atom",
                                    selection=atom_indices,
                                    group_index=True,
                                    output_type="values",
                                    skip_digestion=True,
                                )
                                or []
                            )
                            if ii is not None
                        }
                    )
                    component_indices = sorted(
                        {
                            int(ii)
                            for ii in (
                                msm.get(
                                    self._molsys,
                                    element="atom",
                                    selection=atom_indices,
                                    component_index=True,
                                    output_type="values",
                                    skip_digestion=True,
                                )
                                or []
                            )
                            if ii is not None
                        }
                    )
                    chain_indices = sorted(
                        {
                            int(ii)
                            for ii in (
                                msm.get(
                                    self._molsys,
                                    element="atom",
                                    selection=atom_indices,
                                    chain_index=True,
                                    output_type="values",
                                    skip_digestion=True,
                                )
                                or []
                            )
                            if ii is not None
                        }
                    )
                    molecule_indices = sorted(
                        {
                            int(ii)
                            for ii in (
                                msm.get(
                                    self._molsys,
                                    element="atom",
                                    selection=atom_indices,
                                    molecule_index=True,
                                    output_type="values",
                                    skip_digestion=True,
                                )
                                or []
                            )
                            if ii is not None
                        }
                    )
                    entity_indices = sorted(
                        {
                            int(ii)
                            for ii in (
                                msm.get(
                                    self._molsys,
                                    element="atom",
                                    selection=atom_indices,
                                    entity_index=True,
                                    output_type="values",
                                    skip_digestion=True,
                                )
                                or []
                            )
                            if ii is not None
                        }
                    )
                    enriched["group_indices"] = group_indices
                    enriched["component_indices"] = component_indices
                    enriched["chain_indices"] = chain_indices
                    enriched["molecule_indices"] = molecule_indices
                    enriched["entity_indices"] = entity_indices
                    enriched["count_groups"] = len(group_indices)
                    enriched["count_atoms"] = len(atom_indices)
                except Exception as exc:
                    emit_suppressed_exception(
                        "View._handle_frontend_event.active_selection_metadata",
                        exc,
                        context={"event": event},
                    )
            else:
                if "count_atoms" in content:
                    enriched["count_atoms"] = len(atom_indices)

            self._last_active_selection_event = enriched
            # Even an unchanged portable pick must refresh each endpoint's
            # local loci: editing an object can replace its representation.
            # Projections emit no new intent and do not create history entries.
            self._send_runtime_only(_selection_projection(enriched))
            if atom_indices:
                self._set_active_selection_recipe(
                    [
                        self._selection_recipe_step(
                            source="indices",
                            op="replace",
                            atom_indices=atom_indices,
                            element="atom",
                        )
                    ]
                )
            else:
                self._set_active_selection_recipe([])
            self._sync_measurement_summaries_runtime()
            self._sync_section_summaries_runtime()
            if _selection_changed:
                self.history._end_operation()  # noqa: SLF001
            addons = getattr(self, "addons", None)
            if addons is not None and hasattr(addons, "refresh_context_items"):
                try:
                    addons.refresh_context_items(deepcopy(enriched))
                except Exception as exc:
                    emit_suppressed_exception(
                        "View._handle_frontend_event.addon_context_refresh",
                        exc,
                        context={"event": event},
                    )
        elif event == "interaction_tool_state":
            self._last_tool_state_event = dict(content)
        elif event == "shape_render_status":
            tag = content.get("tag")
            if isinstance(tag, str) and tag:
                self._shape_render_status[tag] = dict(content)
        elif event == "interaction_measurement_created":
            self.measurements._register_interactive_measurement(dict(content))  # noqa: SLF001
        elif event == "request_interaction_frame":
            target = self._frame_query_target(content)
            if target is None:
                return
            frame = content.get("frame")
            request_id = content.get("request_id")
            try:
                from ..interactions import _indices

                _indices(frame, self.molsys.structures.n_structures, "structure_indices")
                for message in self.interactions._messages(frame):
                    self._send_runtime_only({**message, "request_id": request_id, "target_endpoint_id": target})
                self._send_runtime_only(
                    {"op": "interaction_frame_complete", "request_id": request_id, "target_endpoint_id": target}
                )
            except Exception as exc:
                self._send_backend_error_ack(content, exc)
        elif event == "trajectory_frame_rendered":
            t_id = content.get("transaction_id")
            if t_id is not None:
                self._rendered_transactions_acks.add(t_id)
                self._last_rendered_transaction = t_id
        elif event in {"result_plot_selected", "result_plot_closed"}:
            target = self._canvas_event_target(content.get("_result_plot_endpoint_id", "primary"))
            if target is not None:
                try:
                    self._result_plots._receive(content, target)
                except Exception as exc:
                    self._send_backend_error_ack(content, exc)
        elif event in {"point_placement_confirmed", "point_placement_cancelled"}:
            target = self._canvas_event_target(content.get("_point_placement_endpoint_id", "primary"))
            if target is not None:
                try:
                    self._point_placement._receive(content, target)
                except Exception as exc:
                    self._send_backend_error_ack(content, exc)
        elif event == "trajectory_plot_hidden":
            tag = content.get("tag")
            if not isinstance(tag, str) or not tag.strip():
                raise ValueError("trajectory_plot_hidden requires a tag.")
            self.trajectory_plot.hide(tag)
        elif event == "trajectory_frame_changed":
            if self.closed or not self.player._accept_frame_receipt(_frame_receipt, content):
                return
            # Emitted by TS when playback stops; update Python-side frame index and NPT box.
            previous = (self.player.index, self.player.is_playing)
            frame = int(content.get("frame", 0))
            if frame != previous[0] or content.get("is_playing") is True:
                self._point_placement._retire()
            self._current_structure_index = frame
            self.player._is_playing = bool(content.get("is_playing", False))  # noqa: SLF001
            self.player._store_state()  # noqa: SLF001
            if not self.player._is_playing:  # noqa: SLF001
                self._send_runtime_only(
                    {"op": "set_trajectory_frame", "index": frame, "navigation_revision": self.player._intent_revision}  # noqa: SLF001
                )
            self._sync_trajectory_summary_runtime()
            self._sync_measurement_summaries_runtime()
            box_display = content.get("box_display")
            if isinstance(box_display, dict):
                box_revision = box_display.get("definition_revision")
                box_index = box_display.get("structure_index")
                if (
                    type(box_revision) is int
                    and box_revision == self._box_definition_revision
                    and type(box_index) is int
                    and self.molsys is not None
                    and 0 <= box_index < int(msm.get(self.molsys, element="system", n_structures=True))
                ):
                    # This is a receipt for geometry already applied by that
                    # renderer, not another command for every open canvas.
                    self._follow_box_frame(box_index, project=False)
            elif previous[0] != frame:
                # Legacy endpoints have no resolved cell. Duplicate frame
                # feedback must not undo an explicitly selected other cell.
                self._follow_box_frame(frame)
            self.player._notify_frame_change(previous)  # noqa: SLF001
        elif event == "request_dynamic_region_evaluation":
            try:
                self._handle_dynamic_region_evaluation_request(content)
            except Exception as exc:
                self._send_backend_error_ack(content, exc)
        elif event == "panel_mode_state":
            self._last_panel_mode_state_event = dict(content)
        elif event in {"panel_navigate", "panel_unmount", "panel_suspend", "addon_panel_action"}:
            # PopupHostManager stamps this private field after authenticating the
            # source window. A late event cannot resurrect a closed endpoint.
            endpoint_id = content.get("_panel_endpoint_id")
            if endpoint_id is not None and (
                not isinstance(endpoint_id, str) or endpoint_id not in self._endpoint_transfers.modes
            ):
                return
            addon_name, panel_id = content.get("addon"), content.get("panel")
            if event == "panel_navigate":
                if isinstance(addon_name, str) and isinstance(panel_id, str):
                    try:
                        self._mount_addon_panel(addon_name.strip(), panel_id.strip(), endpoint_id=endpoint_id)
                    except Exception as exc:
                        self._send_backend_error_ack(content, exc)
                else:
                    self._unmount_addon_panel(endpoint_id=endpoint_id)
                return
            active = self._active_panel_widgets.get(endpoint_id)
            mount_id = content.get("mount_id")
            if event == "panel_suspend":
                reason = content.get("reason")
                if (
                    active is not None
                    and (addon_name, panel_id) == active[:2]
                    and mount_id == active[2]._mount_id
                    and isinstance(reason, str)
                ):
                    try:
                        self._suspend_addon_panel(endpoint_id, reason)
                    except Exception as exc:
                        self._send_backend_error_ack(content, exc)
            elif event == "panel_unmount":
                if (
                    active is not None
                    and addon_name in (None, active[0])
                    and panel_id in (None, active[1])
                    and mount_id in (None, active[2]._mount_id)
                ):
                    self._unmount_addon_panel(endpoint_id=endpoint_id)
                elif isinstance(addon_name, str) and isinstance(panel_id, str):
                    key = (endpoint_id, addon_name, panel_id)
                    suspended = self._suspended_panel_widgets.get(key)
                    if suspended is not None and mount_id in (None, suspended.mount_id):
                        self._discard_suspended_panel(key)
            elif (
                active is not None and (addon_name, panel_id) == active[:2] and mount_id in (None, active[2]._mount_id)
            ):
                _, _, widget = active
                msg_content = content.get("content")
                if isinstance(msg_content, dict):
                    widget._route_frontend_message(widget, msg_content, [])  # noqa: SLF001
        elif event == "viewer_init_failed":
            reason = content.get("reason", "unknown")
            message = content.get("message") or "Mol* viewer failed to initialize."
            emit_from_catalog(
                CATALOG["viewer_init_failed"],
                package_root=PACKAGE_ROOT,
                meta=META,
                extra={"reason": reason, "message": message},
            )
        elif event == "runtime_contract_rejected":
            emit_from_catalog(
                CATALOG["runtime_contract_rejected"],
                package_root=PACKAGE_ROOT,
                meta=META,
                extra={
                    "seam": content.get("seam", "runtime"),
                    "reason": content.get("reason", "unknown"),
                    "detail": content.get("detail", "unknown"),
                },
            )
        elif event == "camera_stranded_inside_scene":
            # Contract S9 detection. Reported, never repaired: the condition is
            # sharp enough to diagnose but not to act on, and a false positive
            # that moves the camera is worse than the defect it chases. Costs a
            # log line instead.
            emit_from_catalog(
                CATALOG["camera_stranded_inside_scene"],
                package_root=PACKAGE_ROOT,
                meta=META,
                extra={
                    "distance": content.get("distance"),
                    "scene_radius": content.get("scene_radius"),
                    "after": content.get("after"),
                },
            )

    # --- Regions / Layers registry ---

    @property
    def current_structure_index(self) -> int:
        """Index of the structure currently displayed.

        Delegate to ``view.player.index``.
        """
        return self._current_structure_index

    @property
    def regions(self) -> RegionsManager:
        """Public registry of regions (structural selections)."""
        return self._regions

    @property
    def js_logs(self) -> list[dict[str, str]]:
        """Logs received from the frontend when `debug_js` is enabled."""
        return list(self._js_logs)

    @property
    def layers(self) -> LayersManager:
        """Public registry of layers (non-structural visuals)."""
        return self._layers

    @property
    def selections_registry(self) -> Mapping[str, Selection]:
        """Public registry of persistent named selection wrappers."""
        return self._selections

    @property
    def molsys(self):
        """Read-only handle to the loaded MolSysMT molecular system.

        This property exposes the underlying `molsysmt.MolSys` instance created
        when you call `load(...)`. It is intended for inspection (for example,
        via `molsysmt.info(...)` or `molsysmt.select(...)`).

        Notes
        -----
        - This is a read-only property (no setter): you cannot reassign it.
        - The returned object may be mutable. If you modify it directly, you can
          desynchronize what you see in the viewer. If you need to change the
          system, modify your data and call `load(...)` again.
        """
        return self._molsys

    @signal(tags=["viewer", "transport"])
    @digest()
    def wait_for_transaction(
        self, transaction_id: str | int, timeout_s: float = 1.0, *, skip_digestion: bool = False
    ) -> bool:
        """Wait until the frontend acknowledges that the transaction has been rendered."""
        import time

        t_start = time.time()
        while transaction_id not in self._rendered_transactions_acks:
            time.sleep(0.001)
            if time.time() - t_start > timeout_s:
                return False
        try:
            self._rendered_transactions_acks.remove(transaction_id)
        except KeyError:
            pass
        return True

    def _enrich_interaction_payload(self, payload: dict) -> dict:
        if payload.get("kind") == "shape" and "site_pick" in payload:
            return self._receive_site_pick(payload)
        # region_tags are a structure-region concept: only structure picks carry
        # them. Other kinds (annotation, shape, measurement) are left unchanged.
        if payload.get("kind") != "structure":
            return payload
        raw = payload.get("atom_indices")
        if not raw:
            return payload
        atom_indices = list(raw)
        payload["atom_indices"] = atom_indices
        pick_set = set(atom_indices)
        tags = [
            tag
            for tag, region in self._regions.items()
            if region.atom_indices is not None and pick_set.isdisjoint(region.atom_indices) is False
        ]
        payload["region_tags"] = tags
        return payload

    def _next_region_tag(self) -> str:
        return self._tag_managers["region"].allocate()

    def _next_annotation_tag(self) -> str:
        return self._tag_managers["annotation"].allocate()

    def _next_layer_tag(self) -> str:
        return self._tag_managers["layer"].allocate()

    def _next_measurement_tag(self) -> str:
        return self._tag_managers["measurement"].allocate()

    def _next_shape_tag(self) -> str:
        return self._tag_managers["shape"].allocate()

    def _get_tag_counter(self, domain: str) -> int:
        return self._tag_managers[domain].high_water_mark

    def _set_tag_counter(self, domain: str, value: int) -> None:
        self._tag_managers[domain].restore(value)

    _region_counter = property(
        lambda self: self._get_tag_counter("region"),
        lambda self, value: self._set_tag_counter("region", value),
    )
    _shape_counter = property(
        lambda self: self._get_tag_counter("shape"),
        lambda self, value: self._set_tag_counter("shape", value),
    )
    _annotation_counter = property(
        lambda self: self._get_tag_counter("annotation"),
        lambda self, value: self._set_tag_counter("annotation", value),
    )
    _measurement_counter = property(
        lambda self: self._get_tag_counter("measurement"),
        lambda self, value: self._set_tag_counter("measurement", value),
    )
    _layer_counter = property(
        lambda self: self._get_tag_counter("layer"),
        lambda self, value: self._set_tag_counter("layer", value),
    )
    _section_counter = property(
        lambda self: self._get_tag_counter("section"),
        lambda self, value: self._set_tag_counter("section", value),
    )

    def _remap_indices(self, indices: Any, atom_index_map: dict[int, int] | None) -> list[int]:
        if atom_index_map is None:
            if isinstance(indices, list):
                return [int(ii) for ii in indices if isinstance(ii, (int, np.integer))]
            return []
        if not isinstance(indices, list):
            return []
        out: list[int] = []
        for ii in indices:
            if not isinstance(ii, (int, np.integer)):
                continue
            mapped = atom_index_map.get(int(ii))
            if mapped is None:
                continue
            out.append(mapped)
        return out

    def _remap_atom_pairs(
        self, pairs: Any, atom_index_map: dict[int, int] | None, *, kept: list[int] | None = None
    ) -> list[list[int]] | None:
        if atom_index_map is None:
            return pairs if isinstance(pairs, list) else None
        if not isinstance(pairs, list):
            return None
        out: list[list[int]] = []
        for index, pair in enumerate(pairs):
            if (
                isinstance(pair, (list, tuple))
                and len(pair) == 2
                and isinstance(pair[0], (int, np.integer))
                and isinstance(pair[1], (int, np.integer))
            ):
                a = atom_index_map.get(int(pair[0]))
                b = atom_index_map.get(int(pair[1]))
                if a is None or b is None:
                    continue
                out.append([a, b])
                if kept is not None:
                    kept.append(index)
        return out

    def _remap_frame_atom_indices(
        self, frames: Any, atom_index_map: dict[int, int] | None
    ) -> list[list[int] | None] | None:
        if atom_index_map is None:
            return frames if isinstance(frames, list) else None
        if not isinstance(frames, list):
            return None
        remapped_frames: list[list[int] | None] = []
        any_live = False
        for frame_indices in frames:
            if frame_indices is None:
                remapped_frames.append(None)
                continue
            remapped = self._remap_indices(frame_indices, atom_index_map)
            if remapped:
                any_live = True
                remapped_frames.append(remapped)
            else:
                remapped_frames.append(None)
        return remapped_frames if any_live else None

    def _remap_frame_atom_pairs(
        self, frames: Any, atom_index_map: dict[int, int] | None
    ) -> list[list[list[int]] | None] | None:
        if atom_index_map is None:
            return frames if isinstance(frames, list) else None
        if not isinstance(frames, list):
            return None
        remapped_frames: list[list[list[int]] | None] = []
        any_live = False
        for frame_pairs in frames:
            if frame_pairs is None:
                remapped_frames.append(None)
                continue
            remapped = self._remap_atom_pairs(frame_pairs, atom_index_map)
            if remapped:
                any_live = True
                remapped_frames.append(remapped)
            else:
                remapped_frames.append(None)
        return remapped_frames if any_live else None

    def _remap_shape_message(self, msg: dict, atom_index_map: dict[int, int] | None) -> dict | None:
        if atom_index_map is None:
            return msg
        op = msg.get("op")
        if not isinstance(op, str) or not op.startswith("add_"):
            return msg

        remapped = dict(msg)
        options = remapped.get("options")
        if not isinstance(options, dict):
            return remapped

        options = dict(options)
        remapped["options"] = options

        if "atom_indices" in options:
            original = options["atom_indices"]
            options["atom_indices"] = self._remap_indices(original, atom_index_map)
            if not options["atom_indices"]:
                return None
            if op == "add_pocket_surface" and options.get("scalars") is not None:
                # Preserve the caller's atom/scalar pairs through extraction and live edits.
                # Old malformed arrays must not become valid by accidentally matching a smaller wall.
                scalars = options.pop("scalars")
                if len(scalars) == len(original):
                    options["scalars"] = [
                        value
                        for index, value in zip(original, scalars, strict=True)
                        if isinstance(index, (int, np.integer)) and atom_index_map.get(int(index)) is not None
                    ]

        if "structures_atom_indices" in options:
            frames = self._remap_frame_atom_indices(options.get("structures_atom_indices"), atom_index_map)
            if frames is None:
                return None
            options["structures_atom_indices"] = frames

        if "atom_pairs" in options:
            original = options["atom_pairs"]
            kept = [] if op == "add_network_links" else None
            options["atom_pairs"] = self._remap_atom_pairs(original, atom_index_map, kept=kept)
            if options["atom_pairs"] == []:
                return None
            if kept is not None and isinstance(original, list) and len(kept) != len(original):
                # Every parallel array follows the same surviving rows. Only the
                # displayed indices change, even after successive extractions.
                for key in (
                    "source_atom_pairs",
                    "entity_refs",
                    "coordinate_pairs",
                    "radii",
                    "colors",
                    "pocket_ids",
                    "chain_ids",
                    "labels",
                ):
                    values = options.get(key)
                    if isinstance(values, list) and len(values) == len(original):
                        options[key] = [values[i] for i in kept]

        if op == "add_triangle_faces" and options.get("atom_triplets") and not options.get("vertices"):
            # Only complete faces survive. Mesh vertices have their own
            # coordinate system and do not address the displayed atom axis.
            triplets = options["atom_triplets"]
            retained = []
            mapped = []
            for i, triplet in enumerate(triplets):
                indices = self._remap_indices(triplet, atom_index_map)
                if len(indices) == 3:
                    retained.append(i)
                    mapped.append(indices)
            if not mapped:
                return None
            options["atom_triplets"] = mapped
            for key in ("entity_refs", "labels", "colors", "alphas"):
                values = options.get(key)
                if isinstance(values, list) and len(values) == len(triplets):
                    options[key] = [values[i] for i in retained]

        if "structures_atom_pairs" in options:
            frames = self._remap_frame_atom_pairs(options.get("structures_atom_pairs"), atom_index_map)
            if frames is None:
                return None
            options["structures_atom_pairs"] = frames

        if "mouth_atom_indices" in options:
            mouths = options.get("mouth_atom_indices")
            if isinstance(mouths, list) and mouths and isinstance(mouths[0], list):
                groups = (self._remap_indices(m, atom_index_map) for m in mouths)
                options["mouth_atom_indices"] = [indices for indices in groups if indices]
            else:
                options["mouth_atom_indices"] = self._remap_indices(mouths, atom_index_map)

        return remapped

    def _remap_annotation_message(self, msg: dict, atom_index_map: dict[int, int] | None) -> dict:
        remapped = dict(msg)
        options = remapped.get("options")
        if msg.get("op") != "add_label" or msg.get("broken") or not isinstance(options, dict):
            return remapped

        options = dict(options)
        remapped["options"] = options
        if options.get("position") is not None:
            return remapped
        original = [int(index) for index in options.get("atom_indices") or []]
        if atom_index_map is None:
            n_atoms = int(self._molsys.get_n_atoms()) if self._molsys is not None else 0
            survivors = [index for index in original if 0 <= index < n_atoms]
            missing = [index for index in original if index not in survivors]
        else:
            survivors = self._remap_indices(original, atom_index_map)
            missing = [index for index in original if index not in atom_index_map]
        options["atom_indices"] = survivors
        broken = len(survivors) == 0
        remapped["broken"] = broken
        remapped["broken_reason"] = self._broken_anchor_reason(missing, empty=not original) if broken else None
        return remapped

    def _remap_measurement_message(self, msg: dict, atom_index_map: dict[int, int] | None) -> dict:
        op = msg.get("op")
        if op not in {"add_distance_measurement", "add_angle_measurement", "add_dihedral_measurement"}:
            return dict(msg)

        remapped = dict(msg)
        options = remapped.get("options")
        if not isinstance(options, dict):
            return remapped
        options = dict(options)
        remapped["options"] = options
        if msg.get("broken"):
            _set_samples(options, None, 0)
            return remapped
        picks = options.get("picks_atom_indices")
        if not isinstance(picks, list):
            return remapped
        original_picks = [[int(index) for index in pick] for pick in picks]
        if atom_index_map is None:
            n_atoms = int(self._molsys.get_n_atoms()) if self._molsys is not None else 0
            remapped_picks = [[index for index in pick if 0 <= index < n_atoms] for pick in original_picks]
            missing = sorted(
                {
                    index
                    for original, survivors in zip(original_picks, remapped_picks)
                    for index in original
                    if index not in survivors
                }
            )
        else:
            remapped_picks = [self._remap_indices(pick, atom_index_map) for pick in original_picks]
            missing = sorted({index for pick in original_picks for index in pick if index not in atom_index_map})
        options["picks_atom_indices"] = remapped_picks

        _set_samples(options, None, 0)
        broken_reason = None
        policy = self.measurements._normalize_endpoint_policy(options.get("endpoint_policy"))  # noqa: SLF001
        representatives = None
        if policy == "representative_atom" and isinstance(options.get("endpoint_atom_indices"), list):
            representatives = [self._remap_indices(group, atom_index_map) for group in options["endpoint_atom_indices"]]
            options["endpoint_atom_indices"] = representatives
        if (
            not remapped_picks
            or any(not pick for pick in remapped_picks)
            or (
                representatives is not None
                and any(
                    not group or group[0] not in pick
                    for group, pick in zip(representatives, remapped_picks, strict=True)
                )
            )
        ):
            broken_reason = self._broken_anchor_reason(
                missing,
                empty=not missing,
            )
        else:
            endpoint_kinds, endpoint_labels, endpoint_atom_indices = self.measurements._resolve_endpoint_metadata(
                remapped_picks, policy, representatives
            )  # noqa: SLF001
            options["endpoint_policy"] = policy
            options["endpoint_kinds"] = endpoint_kinds
            options["endpoint_labels"] = endpoint_labels
            options["endpoint_atom_indices"] = endpoint_atom_indices
            series = self.measurements._compute_measurement_series(  # noqa: SLF001
                str(op),
                remapped_picks,
                endpoint_atom_indices,
                policy,
            )
            if series is None or len(series) == 0:
                broken_reason = "Measurement value cannot be derived from its current anchors."
            else:
                _set_samples(options, series, self.measurements._active_series_index(len(series)))

        remapped["broken"] = broken_reason is not None
        remapped["broken_reason"] = broken_reason
        return remapped

    def _remap_selection_message(self, msg: dict, atom_index_map: dict[int, int] | None) -> dict | None:
        if msg.get("op") != "save_selection":
            return dict(msg)
        updated = dict(msg)
        recipe = msg.get("recipe")
        if isinstance(recipe, list) and recipe:
            try:
                remapped_recipe, replayed_atoms = self._replay_selection_recipe(recipe, atom_index_map)
            except Exception as exc:
                emit_suppressed_exception(
                    "View._remap_selection_message.recipe",
                    exc,
                    context={"tag": msg.get("tag")},
                )
            else:
                if len(replayed_atoms) == 0:
                    return None
                updated["recipe"] = remapped_recipe
                updated["atom_indices"] = replayed_atoms
                return updated

        if atom_index_map is None:
            return updated
        atom_indices = msg.get("atom_indices")
        if not isinstance(atom_indices, list):
            return updated
        remapped = self._remap_indices(atom_indices, atom_index_map)
        if len(remapped) == 0:
            return None
        updated["atom_indices"] = remapped
        return updated

    def _remap_atom_color_map(self, atom_index_map: dict[int, int] | None) -> None:
        if not any(self._atom_color_layers.values()) and not self._atom_color_map:
            return
        if atom_index_map is None:
            remapped_layers = {owner: dict(layer) for owner, layer in self._atom_color_layers.items() if layer}
        else:
            remapped_layers = {
                owner: {
                    atom_index_map[old_index]: color
                    for old_index, color in layer.items()
                    if old_index in atom_index_map
                }
                for owner, layer in self._atom_color_layers.items()
            }
        if self._color_properties:
            from .._scalar_property import restrict_regions

            restrict_regions(self, remapped_layers)
        self._atom_color_layers = {
            owner: layer for owner, layer in remapped_layers.items() if layer or owner == "whole"
        }
        self._send_resolved_atom_colors(replay=True)

    def _next_region_order(self) -> int:
        self._region_order_counter += 1
        return self._region_order_counter

    @contextmanager
    def _retain_region_order(self, region: Region):
        previous = getattr(self, "_retained_region_orders", ())
        self._retained_region_orders = (*previous, region)
        try:
            yield
        finally:
            self._retained_region_orders = previous

    def _bump_region_order(self, region: Region) -> None:
        if not any(item is region for item in getattr(self, "_retained_region_orders", ())):
            region.order = self._next_region_order()

    def _emit_region_order(self, region: Region) -> None:
        region._send("set_region_order", order=region.order)  # noqa: SLF001
        self._sync_region_summaries_runtime()

    def _recompute_atom_colors_for_order_change(self) -> None:
        previous = dict(self._atom_color_map)
        self._send_atom_color_delta(previous)

    def _raise_region_to_front(self, region: Region) -> None:
        self._bump_region_order(region)
        self._recompute_atom_colors_for_order_change()
        self._emit_region_order(region)

    def _send_region_to_back(self, region: Region) -> None:
        active_orders = [
            getattr(candidate, "order", 0)
            for candidate in self._regions.values()
            if candidate is not region and getattr(candidate, "_active", False)
        ]
        region.order = (min(active_orders) - 1) if active_orders else 0
        self._recompute_atom_colors_for_order_change()
        self._emit_region_order(region)

    def _resolved_atom_color_map(self) -> dict[int, int]:
        resolved: dict[int, int] = dict(self._atom_color_layers.get("whole", {}))
        ordered_regions = sorted(
            (region for region in self._regions.values() if getattr(region, "_active", False) and region.enabled),
            key=lambda region: getattr(region, "order", 0),
        )
        for region in ordered_regions:
            layer = self._atom_color_layers.get(region._color_owner)
            if layer:
                resolved.update(layer)
        return resolved

    def _send_resolved_atom_colors(self, *, replay: bool = False) -> None:
        resolved = self._resolved_atom_color_map()
        self._atom_color_map = resolved
        message = {
            "op": "set_atom_colors",
            "atom_indices": list(resolved.keys()),
            "colors": list(resolved.values()),
            "replace": True,
        }
        sender = self._send_replay if replay else self._send
        sender(message)

    def _send_atom_color_delta(self, previous: dict[int, int]) -> None:
        resolved = self._resolved_atom_color_map()
        changed = [atom_index for atom_index, color in resolved.items() if previous.get(atom_index) != color]
        cleared = [atom_index for atom_index in previous if atom_index not in resolved]
        self._atom_color_map = resolved
        if changed:
            self._send(
                {
                    "op": "set_atom_colors",
                    "atom_indices": changed,
                    "colors": [resolved[atom_index] for atom_index in changed],
                    "replace": False,
                }
            )
        if cleared:
            self._send(
                {
                    "op": "clear_atom_colors",
                    "atom_indices": cleared,
                }
            )

    def _set_atom_color_layer(
        self, owner: str, colors: dict[int, int], *, bump: Region | None = None, scalar: dict | None = None
    ) -> None:
        previous = dict(self._atom_color_map)
        refresh_regions = owner != "whole" and (scalar is not None or owner in self._color_properties)
        if scalar is None:
            self._color_properties.pop(owner, None)
        else:
            self._color_properties[owner] = scalar
        self._atom_color_layers[owner] = dict(colors)
        if bump is not None:
            self._bump_region_order(bump)
        self._send_atom_color_delta(previous)
        self._sync_color_summaries(refresh_regions)

    def _sync_color_summaries(self, refresh_regions: bool) -> None:
        if refresh_regions:
            self._sync_region_summaries_runtime()
        else:
            self._sync_whole_summary_runtime()

    def _update_atom_color_layer(self, owner: str, colors: dict[int, int], *, bump: Region | None = None) -> None:
        previous = dict(self._atom_color_map)
        removed = self._color_properties.pop(owner, None)
        layer = self._atom_color_layers.setdefault(owner, {})
        layer.update(colors)
        if bump is not None:
            self._bump_region_order(bump)
        self._send_atom_color_delta(previous)
        self._sync_color_summaries(owner != "whole" and removed is not None)

    def _clear_atom_color_layer(self, owner: str) -> None:
        previous = dict(self._atom_color_map)
        removed = self._color_properties.pop(owner, None)
        self._atom_color_layers[owner] = {}
        self._send_atom_color_delta(previous)
        self._sync_color_summaries(owner != "whole" and removed is not None)

    def _drop_atom_color_layer(self, owner: str) -> None:
        previous = dict(self._atom_color_map)
        self._color_properties.pop(owner, None)
        self._atom_color_layers.pop(owner, None)
        self._send_atom_color_delta(previous)
        self._sync_whole_summary_runtime()

    def _rename_atom_color_layer(self, old_owner: str, new_owner: str) -> None:
        if old_owner in self._color_properties:
            self._color_properties[new_owner] = self._color_properties.pop(old_owner)
        if old_owner in self._atom_color_layers:
            self._atom_color_layers[new_owner] = self._atom_color_layers.pop(old_owner)

    def _copy_atom_color_layer(self, source_owner: str, target_owner: str, *, bump: Region | None = None) -> None:
        source = self._atom_color_layers.get(source_owner, {})
        if source:
            self._set_atom_color_layer(
                target_owner, source, bump=bump, scalar=deepcopy(self._color_properties.get(source_owner))
            )

    def _rebuild_view_from_current_molsys(
        self,
        *,
        label: str | None = None,
        atom_index_map: dict[int, int] | None = None,
    ) -> None:
        if self._molsys is None:
            raise ValueError("No molecular system loaded. Load a system before mutating the view.")
        isolated_region = self._show_only_region()
        active_atoms = list((self._last_active_selection_event or {}).get("atom_indices") or [])

        for obj in self.interactions._objects():
            if atom_index_map is not None:
                for field in ("selection", "selection_2"):
                    values = obj._filter[field]
                    if isinstance(values, list):
                        remapped = [atom_index_map.get(i) for i in values]
                        if any(i is None for i in remapped):
                            obj.broken = True
                        else:
                            obj._filter[field] = remapped
            obj._payload_key = None

        # A rebuild supersedes any in-flight generation before replacing its
        # lazy fallback. This makes it impossible for an old timeout to
        # serialize the newly edited MolSys under the old generation.
        self._cancel_binary_structure_stream("molecular system rebuilt")
        molecular_projection = self._new_lazy_molecular_projection(label=label)
        for tag, region in list(self._regions.items()):
            if region.atom_indices is None:
                continue
            provenance = dict(region.provenance)
            if "unresolved_anchor" in provenance:
                continue
            if atom_index_map is not None:
                if provenance.get("kind") == "query" and not isinstance(provenance.get("expression"), str):
                    # Explicit atom lists are identities in the old system,
                    # unlike a textual query that is deliberately reevaluated.
                    provenance["expression"] = self._remap_indices(provenance.get("expression", []), atom_index_map)
                    region.selection = list(provenance["expression"])
                    region._set_provenance(provenance)
                elif provenance.get("kind") == "active_selection":
                    provenance["atom_indices"] = self._remap_indices(provenance.get("atom_indices", []), atom_index_map)
                    region._set_provenance(provenance)
            evaluated_atom_indices = None
            if Region._is_reevaluable_provenance(dict(region.provenance)):  # noqa: SLF001
                evaluated_atom_indices = self._evaluate_region_provenance(region)
            if evaluated_atom_indices is None:
                if atom_index_map is None:
                    continue
                evaluated_atom_indices = self._remap_indices(list(region.atom_indices), atom_index_map)
            if len(evaluated_atom_indices) == 0 and not (
                region.mode == "dynamic" and Region._is_reevaluable_provenance(dict(region.provenance))
            ):
                region._active = False  # noqa: SLF001
                self._unregister_region(tag)
                continue
            region._set_atom_indices(evaluated_atom_indices)  # noqa: SLF001

        self._clear_dynamic_region_cache()

        self._send({"op": "clear_all", "awaiting_structure": True})
        self._send(molecular_projection)

        if self.whole.preset is not None or self.whole.representation is not None:
            self.whole.set_representation(
                self.whole.representation,
                preset=self.whole.preset,
                skip_digestion=True,
                **self.whole.params,
            )

        self._remap_atom_color_map(atom_index_map)

        if not self.whole.visible:
            self._send({"op": "hide_whole", "target": "whole"})

        for layer in list(self._layers.values()):
            if not getattr(layer, "_active", True):
                continue
            layer._send_create()  # noqa: SLF001
            if getattr(layer, "_hidden", False):
                layer.hide(skip_digestion=True)

        for region in list(self._regions.values()):
            if not getattr(region, "_active", True):
                continue
            if getattr(region, "preset", None) is not None or region.representation is not None:
                region._send_create(include_visual=False)  # noqa: SLF001
                region.set_representation(
                    region.representation,
                    preset=getattr(region, "preset", None),
                    skip_digestion=True,
                    **(region.repr_params or {}),
                )
            else:
                region._send_create()  # noqa: SLF001
            if getattr(region, "_hidden", False):
                region.hide(skip_digestion=True)

        new_shape_history: list[dict] = []
        for msg in self._shape_history:
            if self._tag_from_message(msg) == self._BOX_TAG:
                continue  # Recreate cell edges from the updated scientific data.
            remapped = self._remap_shape_message(msg, atom_index_map)
            if remapped is None:
                tag = self._tag_from_message(msg)
                if tag is not None:
                    self._unregister_scene_object("shape", tag)
                continue
            new_shape_history.append(remapped)
            self._send_replay(remapped)
        self._shape_history = new_shape_history
        self._refresh_box_display()

        new_annotation_history: list[dict] = []
        for msg in self._annotation_history:
            remapped = self._remap_annotation_message(msg, atom_index_map)
            tag = self._tag_from_message(remapped)
            annotation = self.annotations.get(tag, skip_digestion=True) if tag is not None else None
            if annotation is not None:
                annotation.broken = bool(remapped.get("broken"))
                annotation.broken_reason = remapped.get("broken_reason")
            new_annotation_history.append(remapped)
            if not remapped.get("broken"):
                self._send_replay(remapped)
        self._annotation_history = new_annotation_history

        new_measurement_history: list[dict] = []
        for msg in self._measurement_history:
            remapped = self._remap_measurement_message(msg, atom_index_map)
            tag = self._tag_from_message(remapped)
            measurement = self.measurements.get(tag, skip_digestion=True) if tag is not None else None
            if measurement is not None:
                measurement.broken = bool(remapped.get("broken"))
                measurement.broken_reason = remapped.get("broken_reason")
            new_measurement_history.append(remapped)
            if not remapped.get("broken"):
                self._send_replay(remapped)
        self._measurement_history = new_measurement_history
        self.interactions._project()

        if atom_index_map is not None:
            remapped_scene_look: dict[str, dict] = {}
            for key, msg in self._scene_look.items():
                remapped = self._remap_scene_look_message(msg, atom_index_map)
                if remapped is not None:
                    remapped_scene_look[key] = remapped
            self._scene_look = remapped_scene_look

        rewritten_selections: list[dict] = []
        for msg in self._selection_history:
            remapped = self._remap_selection_message(msg, atom_index_map)
            if remapped is None:
                continue
            rewritten_selections.append(remapped)
            self._send_replay(remapped)
        self._selection_history = rewritten_selections
        self._selections = {
            tag: selection
            for tag, selection in self._selections.items()
            if any(record.get("tag") == tag for record in self._selection_history)
        }

        if atom_index_map is not None and active_atoms:
            # Active picks also carry hierarchy indices. Resolve those against
            # the new topology, without creating molecular Undo snapshots.
            with self.history.suspended(skip_digestion=True):
                self.active_selection.set(self._remap_indices(active_atoms, atom_index_map), skip_digestion=True)

        for msg in self._scene_look.values():
            self._send_replay(dict(msg))

        for msg in self._player_replay_messages():
            self._send_replay(msg)
        if self._trajectory_comparison is not None:
            self._trajectory_comparison_revision += 1
            self._send_runtime_only(self._trajectory_comparison_message(restore_camera=True))

        self._restore_region_isolation(isolated_region)

        self._sync_annotation_summaries_runtime()
        self._sync_measurement_summaries_runtime()
        self._sync_shape_summaries_runtime()
        self._sync_interaction_summaries_runtime()
        self._sync_trajectory_summary_runtime()

    @signal(tags=["edit"])
    @signal(tags=["viewer", "structures"])
    @digest()
    def apply_system_edit(
        self,
        new_molsys,
        *,
        atom_index_map: dict[int, int] | None = None,
        structure_index_map: Sequence[int | None] | None = None,
        label: str | None = None,
        load_blocks: str = "keep",
        appended_n_atoms: int | None = None,
        interactions_policy: str = "invalidate",
        skip_digestion: bool = False,
    ) -> None:
        """Replace the loaded molecular system and reconcile viewer state.

        This is a low-level integration primitive for addons and advanced
        callers. Molecular edit semantics belong to MolSysMT or an addon; this
        method only applies the resulting system to the live viewer and remaps
        viewer-owned state such as regions, selections, shapes, annotations,
        measurements, per-atom colors, and the load-block accounting.

        Parameters
        ----------
        new_molsys
            Molecular system that should become the view's current system.
        atom_index_map
            Optional ``{old_atom_index: new_atom_index}`` map. Use ``None`` for
            edits where atom identity and indices are unchanged. With equal
            structure counts and no structure map, the edit also declares the
            structure index order unchanged.
            A mapped colour property follows retained atoms with its original
            scale. Splitting or merging mapped groups is ambiguous and rejected.
            A changed atom count without a map retires mapped colours unless
            the caller declares a prefix-preserving append.
            A frozen comparison keeps only the pairs whose primary atoms
            survive this map. A changed atom axis without a map retires it.
        structure_index_map
            Optional new-to-old structure positions: entry ``j`` gives the old
            structure retained at new position ``j``. Subsets, reordering and
            repetitions such as ``[2, 0, 2]`` are supported. A ``None`` entry
            explicitly declares a new structure with no old scene origin.
            Per-structure shapes and trajectory plot cards must be cleared before
            adopting such positions: their missing values are not inferred.
            Player position selects the first retained
            copy, while filters, shapes, source maps and plots retain all copies.
            Attached scientific analyses must already match the new system.
        label
            Optional label for the rebuilt payload. Defaults to the current
            view label.
        load_blocks
            Load-block accounting policy after the edit: ``"keep"`` (default,
            retain/remap sources, e.g. coordinate/attribute edits), ``"collapse"``
            (one block for the current whole, e.g. after a removal), or
            ``"append"`` (record a new block; requires ``appended_n_atoms``, e.g.
            after an addition). Callers should not manage load blocks through
            private helpers.
            A changed atom count without correspondence collapses the inventory;
            new atoms absent from a supplied map have an explicit unmapped origin.
            A changed structure count without declared correspondence clears
            original-frame maps as unverified. Explicit load append retains the
            known prefix, without inventing provenance for new frames.
        appended_n_atoms
            Number of atoms appended by the edit; required when
            ``load_blocks="append"``.
        interactions_policy
            ``"invalidate"`` (default) clears evaluated interaction coverage
            conservatively when the edit supplies no affected-frame metadata.
            ``"preserve"`` declares that attached analyses already correspond
            to the edited system, for example after a pure extraction or reorder.

        Shapes declared with ``view.shapes.derived_from(...)`` are retired
        because this operation does not specify which scientific inputs changed.
        """
        self._apply_system_edit(
            new_molsys,
            atom_index_map=atom_index_map,
            structure_index_map=structure_index_map,
            label=label,
            load_blocks=load_blocks,
            appended_n_atoms=appended_n_atoms,
            interactions_policy=interactions_policy,
        )
        self._notify_molecular_change()

    def _apply_system_edit(
        self,
        new_molsys,
        *,
        atom_index_map=None,
        structure_index_map=None,
        label=None,
        load_blocks="keep",
        appended_n_atoms=None,
        interactions_policy="invalidate",
        retire_derived=True,
    ) -> None:
        if new_molsys is None:
            raise ValueError("apply_system_edit(...) requires a molecular system.")
        if self._chemical_state is not None and self._molsys is not None and new_molsys is not self._molsys:
            raise ValueError("Use load(..., mode='replace', chemical_state=...) to choose a state in the new system.")
        require_projection_state(new_molsys, self._chemical_state)
        from ..loaders._composition import _validate_renderable_presence

        _validate_renderable_presence(new_molsys)
        if load_blocks not in ("keep", "collapse", "append"):
            raise ValueError(f"apply_system_edit(load_blocks={load_blocks!r}) must be 'keep', 'collapse', or 'append'.")
        if load_blocks == "append":
            if appended_n_atoms is None:
                raise ValueError("apply_system_edit(load_blocks='append') requires appended_n_atoms.")
            if not 0 <= int(appended_n_atoms) <= int(new_molsys.get_n_atoms()):
                raise ValueError("appended_n_atoms must fit within the edited system's atom count.")

        structure_index_map = normalize_structure_index_map(
            structure_index_map,
            self._load_structure_count,
            int(new_molsys.structures.n_structures),
        )
        structure_edit = None
        if structure_index_map is None:
            self.trajectory_plot._check_structure_axis(new_molsys.structures.n_structures)
        else:
            structure_edit = prepare_structure_edit(self, structure_index_map)
        effective_label = self._last_label if label is None else label
        source_records = self._prepare_source_records_edit(
            new_molsys,
            atom_index_map,
            load_blocks,
            appended_n_atoms,
            effective_label,
            structure_index_map,
        )
        properties = {}
        if self._color_properties:
            from .._scalar_property import prepare_edit

            properties = prepare_edit(self, new_molsys, atom_index_map, append=load_blocks == "append")
        self.interactions._prepare_system_edit(new_molsys, interactions_policy)
        # Commit scene retirement before the rebuild can deliver any messages.
        # The old Undo/Redo checkpoints describe the previous scientific input.
        if retire_derived:
            self.shapes._retire_derived(deliver=False)
        self.history.clear()
        self.interactions._system_changed()
        self._molsys = new_molsys
        self.molecular_system = new_molsys
        self._invalidate_system_identity()
        self._replace_load_records(source_records)
        for key in self._color_properties.keys() - properties.keys():
            self._atom_color_layers[key] = {}
        self._color_properties = properties
        if label is not None:
            self._last_label = label
        if structure_edit is not None:
            apply_structure_edit(self, structure_edit)
        if self._trajectory_comparison is not None:
            comparison = self._trajectory_comparison
            reference = comparison.get("reference")
            if reference is not None:
                self._trajectory_comparison = remap_reference_pairs(
                    comparison, atom_index_map, self._structure_identity()
                )
            elif self._load_structure_count < 2 or comparison["structure_index"] >= self._load_structure_count:
                self._trajectory_comparison = None
        if self._trajectory_comparison is None:
            self._last_reference_camera = None
        # Replaying retained representations is part of reconciliation. A
        # checkpoint made here could still hold overlays add-ons must retire.
        with self.history.suspended(skip_digestion=True):
            self._rebuild_view_from_current_molsys(
                label=effective_label,
                atom_index_map=atom_index_map,
            )

    def _local_structure_index_for_player(self) -> int:
        return int(self._current_structure_index)

    def _trajectory_summary_message(self) -> dict[str, Any]:
        return {
            "op": "set_trajectory_summary",
            "system_revision": self._molecular_projection_revision,
            "frame": int(self._current_structure_index),
            "frame_count": int(self.player.n_structures),
            "is_playing": bool(self.player._is_playing),  # noqa: SLF001
            "fps": int(self.player._fps),  # noqa: SLF001
            "step": int(self.player._step_size),  # noqa: SLF001
            "mode": str(self.player._mode),  # noqa: SLF001
            "direction": str(self.player._direction),  # noqa: SLF001
        }

    def _sync_trajectory_summary_runtime(self) -> None:
        self._send_runtime_only(self._trajectory_summary_message())

    def _player_replay_messages(self) -> list[dict]:
        messages: list[dict] = []
        if self._current_structure_index != 0:
            messages.append(
                {
                    "op": "set_trajectory_frame",
                    "index": self._local_structure_index_for_player(),
                    "navigation_revision": self.player._intent_revision,  # noqa: SLF001
                }
            )
        if self._player_state:
            playback = {
                "op": "set_trajectory_playback",
                "fps": int(self._player_state.get("fps", 30)),
                "mode": str(self._player_state.get("mode", "loop")),
                "direction": str(self._player_state.get("direction", "forward")),
                "step": int(self._player_state.get("step", 1)),
                "navigation_revision": self.player._intent_revision,  # noqa: SLF001
            }
            if self._player_state.get("is_playing"):
                playback["action"] = "play"
            messages.append(playback)
        return messages

    def _reset_load_blocks(self) -> None:
        self._load_blocks = []
        self._load_structure_count = 0
        self._empty = True

    @property
    def load_blocks(self) -> list[dict]:
        """Detached provenance records for independent loaded molecular sources.

        Each entry includes its stable source ID, origin, compact atom/structure
        maps and optional region UID/tag, alongside index, label and atom bounds.
        Bounds enclose a source's atoms; the compact map defines membership.
        Structure maps contain only known correspondence: appended frames do
        not acquire fabricated original indices, and unknown edits invalidate it.
        Returns detached records so the accounting cannot be mutated by callers.
        """
        return self._load_records_snapshot()

    @property
    def visible_structure_indices(self):
        """Return the indices of currently visible structures."""
        if self.structure_mask is None:
            return None
        # Use a plain list so the payload is JSON-serializable.
        return np.nonzero(self.structure_mask)[0].tolist()

    @property
    def scene_style_name(self) -> str | None:
        """Name of the active scene style, if any."""
        return getattr(self.styles, "active_name", None)

    @signal(tags=["color", "viewer"])
    @digest()
    @records_scene_history
    def reset_all_colors(self, skip_digestion: bool = False) -> None:
        """Clear every per-atom colour override on the canvas."""
        self._atom_color_layers = {"whole": {}}
        refresh_regions = any(key != "whole" for key in self._color_properties)
        self._color_properties.clear()
        self._atom_color_map.clear()
        self._send({"op": "clear_atom_colors"})
        self._sync_color_summaries(refresh_regions)

    # --- Export helpers for docs/notebooks ---

    def _write_html_impl(
        self,
        output_filename: str,
        *,
        title: str = "MolSysViewer",
        include_controls: bool = True,
        include_popout: bool = True,
        shared_runtime: str | Sequence[str] | None = None,
        inline_messages: bool = True,
        runtime_urls: Sequence[str] | None = None,
        host_event_transport: str | None = None,
        background: str = "auto",
        skip_digestion: bool = False,
    ) -> None:
        """Export this viewer widget to an HTML file.

        Parameters
        ----------
        output_filename:
            Path to the HTML file to create.
        title:
            Optional title for the exported HTML page.
        include_controls:
            If ``True`` (default), include the on-canvas control buttons
            (Reset, Fullscreen, background toggle, Spin, Swing) in the exported view.
            Set this to ``False`` if you prefer a minimal viewer without these controls,
            for example when embedding inside another application that already provides
            its own UI.
        include_popout:
            If ``True`` (default), include the popout button and allow opening a popout window.
        shared_runtime:
            Whether several views share one runtime, and where it lives. This one
            argument decides the shape of the output.

            - ``None`` (default): a **self-contained** file. Everything it needs
              is inside it, so it can be sent, attached or opened anywhere.
            - a **directory path**: a small file that loads the runtime from a
              copy placed in that directory. This is what a website with more
              than one view wants — the runtime is downloaded once and cached
              across every page. The copy comes from this installation, so it is
              version-exact with the scene and needs no network when read.
            - ``"cdn"``: address the published package on jsDelivr instead of
              hosting anything. Requires a released version, and the page then
              depends on that version staying available for as long as it is
              read. (A directory literally named ``cdn`` must be given as
              ``"./cdn"`` or an absolute path.)
            - a **sequence of URLs**: explicit candidates, tried in order until
              one loads.
        inline_messages:
            Only used when the runtime is shared. If ``True`` (default), embed
            the replay messages inline in the HTML.
        """
        # Sharing a runtime is what a lite export *is*, so the mode is derived
        # rather than asked for. One question, one argument.
        shares_runtime = shared_runtime is not None or runtime_urls is not None

        if shares_runtime and runtime_urls is None:
            runtime_urls = self._resolve_shared_runtime_urls(
                output_filename,
                shared_runtime=shared_runtime,
            )

        # If the frontend is live, request a fresh camera snapshot so exports
        # reflect the latest user view (best-effort, no hard dependency).
        self._request_camera_snapshot()

        messages = self._build_export_messages()

        messages_url = None
        if shares_runtime and not inline_messages:
            from urllib.parse import quote

            output = Path(output_filename)
            sidecar = output.with_name(output.name + ".messages.json")
            if sidecar.exists():
                try:
                    existing = json.loads(sidecar.read_text(encoding="utf-8"))
                except (ValueError, UnicodeError) as error:
                    raise FileExistsError(f"Refusing to overwrite unrelated scene data: {sidecar}") from error
                if not isinstance(existing, dict) or existing.get("format") != "molsysviewer-messages":
                    raise FileExistsError(f"Refusing to overwrite unrelated scene data: {sidecar}")
            sidecar.write_text(
                json.dumps(
                    {"format": "molsysviewer-messages", "version": 1, "messages": messages},
                    separators=(",", ":"),
                    allow_nan=False,
                ),
                encoding="utf-8",
            )
            messages_url = "./" + quote(sidecar.name, safe="")

        # One page shape for both answers. A self-contained export carries the
        # runtime in the file; a shared one addresses a copy. Everything else —
        # the replayed scene, the controls, the popout — is identical, so it is
        # built by the same template.
        html = self._build_lite_html(
            title=title,
            include_controls=include_controls,
            include_popout=include_popout,
            messages=messages,
            # A self-contained file that had to fetch its own scene would not be
            # self-contained.
            inline_messages=inline_messages if shares_runtime else True,
            runtime_urls=runtime_urls if shares_runtime else None,
            runtime_source=None if shares_runtime else MolSysViewerWidget._viewer_js_source,
            background=background,
            host_event_transport=host_event_transport,
            messages_url=messages_url,
        )
        # Publish only after writing and closing the complete document. Keep
        # the previous page available if encoding, writing or closing fails.
        destination = Path(output_filename)
        if destination.is_symlink():
            destination = destination.resolve()
        with tempfile.TemporaryDirectory(dir=destination.parent, prefix=".msv-html-") as directory:
            staged = Path(directory) / "view.html"
            staged.write_text(html, encoding="utf-8")
            if destination.exists():
                staged.chmod(destination.stat().st_mode & 0o777)
            os.replace(staged, destination)

    def _resolve_shared_runtime_urls(
        self,
        output_filename: str,
        *,
        shared_runtime: str | Sequence[str] | None,
    ) -> list[str]:
        """Turn the public ``shared_runtime`` choice into runtime candidate URLs."""
        from .._private.runtime_asset import (
            is_release_version,
            place_runtime_asset,
            relative_runtime_url,
        )

        if shared_runtime is not None and not isinstance(shared_runtime, str):
            return list(shared_runtime)

        if shared_runtime == "cdn":
            from .._version import __version__ as _pkg_version

            if not is_release_version(_pkg_version):
                # The URL would be written now and fail months later, on somebody
                # else's website. Development versions are never published, so this
                # is knowable here and costs no network call.
                raise ValueError(
                    f"view.export.html(shared_runtime='cdn') needs a released version, and this "
                    f"installation reports {_pkg_version!r}. Export from a release, or give a "
                    "directory so the runtime already installed is used instead."
                )
            return [self._shared_runtime_cdn_url()]

        # A directory: place this installation's runtime there and address it
        # relative to the page. Defaults beside the export, so a lone view is
        # self-sufficient.
        assets_dir = Path(shared_runtime) if shared_runtime is not None else Path(output_filename).resolve().parent
        asset = place_runtime_asset(assets_dir)
        # No registry tail. A pinned CDN URL was appended here for a day, as a
        # last resort for a page opened straight from a disk, and removed on
        # 2026-08-04: npm `@uibcdf/molsysviewer` is at 0.7.0 while this package is
        # at 0.20.0, so the tail 404s for every release it would serve. Writing a
        # URL we can predict is dead is the exact defect this design exists to
        # remove. Reinstate it when publishing to npm is a real release gate
        # (`path_to_1_0.md` task 7); `shared_runtime="cdn"` remains for authors
        # who ask for the registry explicitly.
        return [relative_runtime_url(output_filename, asset)]

    @staticmethod
    def _scene_version() -> str:
        """The MolSysViewer that produced this scene, as the page will declare it."""
        from .._version import __version__ as _pkg_version

        return str(_pkg_version)

    @staticmethod
    def _shared_runtime_cdn_url() -> str:
        from .._version import __version__ as _pkg_version

        base_version = _pkg_version.split("+", 1)[0]
        return f"https://cdn.jsdelivr.net/npm/@uibcdf/molsysviewer@{base_version}/dist/viewer.js"

    def _request_camera_snapshot(self, timeout_s: float = 0.35) -> bool:
        """Ask the frontend for a camera snapshot (best-effort)."""
        if not self._ready:
            return False
        previous = self._last_camera_snapshot
        try:
            # Blocks the kernel waiting for the answer, so it must not be queued
            # behind a stream whose acks that same wait would prevent arriving.
            self._transmit_widget_message({"op": "request_camera_snapshot"})
        except Exception:
            return False
        if timeout_s <= 0:
            return True
        return self._wait_for_frontend_reply("_last_camera_snapshot", previous, timeout_s) is not None

    def _wait_for_frontend_reply(self, attribute: str, previous: Any, timeout_s: float) -> Any:
        """Let a native host dispatch its reply while a synchronous caller waits."""
        process_events = getattr(self, "_qt_process_events", None)
        deadline = time.monotonic() + timeout_s
        while time.monotonic() < deadline:
            if callable(process_events):
                process_events()
            current = getattr(self, attribute)
            if current is not None and current is not previous:
                return current
            time.sleep(0.01)
        return None

    def _require_single_viewport(self) -> None:
        if self._trajectory_comparison is not None:
            raise ValueError(
                "This export requires a single viewport. Save the comparison as MSV or export HTML "
                "to keep both panes, or close the comparison first."
            )

    def _begin_image_export(
        self,
        *,
        width_px: int | None = None,
        height_px: int | None = None,
        scale: float = 1.0,
        transparent: bool = False,
        preset: str = "current",
        camera_snapshot: dict | None = None,
        illumination: dict | None = None,
        timeout_s: float,
    ):
        """Reserve before sending. Even an immediate reply belongs to this request."""
        self._require_single_viewport()
        payload: dict[str, Any] = {
            "op": "request_image_export",
            "transparent": bool(transparent),
            "scale": float(scale),
            "preset": str(preset),
        }
        if width_px is not None:
            payload["width"] = int(width_px)
        if height_px is not None:
            payload["height"] = int(height_px)
        if camera_snapshot:
            payload["camera_snapshot"] = dict(camera_snapshot)
        if illumination is not None:
            payload["illumination"] = normalize_illumination(illumination)
        request = self._image_requests.begin(
            endpoint_id="primary",
            reply_event="image_export",
            revision=uuid.uuid4().hex,
            timeout=timeout_s,
            canvas_mount_id=getattr(self._widget, "_collection_mount_id", None),
        )
        payload.update(request_id=request.request_id, capture_revision=request.revision)
        if request.canvas_mount_id is not None:
            payload["canvas_mount_id"] = request.canvas_mount_id
        try:
            self._send_widget_message(payload)
        except BaseException:
            self._image_requests.cancel(request)
            raise
        return request

    def _request_image_export(self, *, timeout_s: float = 2.0, **options) -> dict | None:
        """Return None only when there was no live canvas to ask."""
        if not self._ready:
            return None
        request = self._begin_image_export(timeout_s=timeout_s, **options)
        process_events = getattr(self, "_qt_process_events", None)
        try:
            while not request.future.done():
                remaining = request.deadline - time.monotonic()
                if remaining <= 0:
                    raise TimeoutError(
                        "Timed out waiting for the live PNG. In Jupyter use await view.export.image_async(...)."
                    )
                if callable(process_events):
                    process_events()
                    if request.future.done():
                        break
                try:
                    return request.future.result(
                        timeout=min(remaining, 0.01) if callable(process_events) else remaining
                    )
                except TimeoutError:
                    continue
            return request.future.result()
        finally:
            self._image_requests.cancel(request)

    def _request_remote_image_download(self) -> None:
        self._require_single_viewport()
        router = getattr(self.widget, "router", None)
        publish = getattr(self.widget, "publish_download", None)
        if router is None or not callable(publish):
            raise RuntimeError("remote image download requires a remote session transport")
        worker_endpoint = next(
            (
                endpoint.endpoint_id
                for endpoint in router.endpoints
                if endpoint.role == "render-worker" and "render" in endpoint.capabilities
            ),
            None,
        )
        client_endpoint = next(
            (
                endpoint.endpoint_id
                for endpoint in router.endpoints
                if endpoint.role in {"browser-client", "qt-client"} and "workbench" in endpoint.capabilities
            ),
            None,
        )
        if worker_endpoint is None or client_endpoint is None:
            raise RuntimeError("remote image download requires an attached client and render worker")

        request_id = f"image-download-{uuid.uuid4()}"
        figure = dict(self._current_figure_spec or {})
        if figure.get("figure_illumination") is not None:
            raise RuntimeError("Remote image downloads cannot confirm progressive lighting. Use a local Studio canvas.")
        variants = figure.get("figure_variants")
        payload = {
            "op": "request_image_export",
            "request_id": request_id,
            "scale": float(figure.get("figure_scale", 2.0)),
            "preset": str(figure.get("figure_preset", "publication-light")),
            "transparent": (
                figure["figure_background"] == "transparent"
                if "figure_background" in figure
                else isinstance(variants, list) and "transparent" in variants
            ),
        }
        self._pending_remote_image_downloads[request_id] = client_endpoint
        try:
            self._send_widget_message(
                router.wrap_outbound(
                    payload,
                    target_endpoint_id=worker_endpoint,
                    operation_id=request_id,
                )
            )
        except Exception:
            self._pending_remote_image_downloads.pop(request_id, None)
            raise

    def _project_remote_context_target(
        self,
        content: Mapping[str, Any],
        *,
        source_endpoint_id: Any,
    ) -> None:
        """Return worker picking metadata to the UI-only human endpoint."""
        router = getattr(self.widget, "router", None)
        if router is None or not isinstance(source_endpoint_id, str):
            return
        source = router.endpoint(source_endpoint_id)
        if source is None or source.role != "render-worker":
            return
        request_id = content.get("request_id")
        if not isinstance(request_id, str) or not request_id:
            return
        client_endpoint = next(
            (
                endpoint.endpoint_id
                for endpoint in router.endpoints
                if endpoint.role in {"browser-client", "qt-client"} and "workbench" in endpoint.capabilities
            ),
            None,
        )
        if client_endpoint is None:
            return

        kind = content.get("kind")
        if kind not in {"empty", "structure", "shape", "measurement", "annotation", "interaction"}:
            return
        target: dict[str, Any] = {
            "event": "interaction_context_menu",
            "kind": kind,
        }
        atom_indices = content.get("atom_indices")
        if kind != "empty":
            target["atom_indices"] = (
                [int(item) for item in atom_indices if isinstance(item, int) and not isinstance(item, bool)]
                if isinstance(atom_indices, (list, tuple))
                else []
            )
        for key in ("tag", "text", "shape_name", "measurement_name", "group_name", "chain_name"):
            value = content.get(key)
            if isinstance(value, str):
                target[key] = value

        self._send_widget_message(
            router.wrap_outbound(
                {
                    "op": "set_context_target",
                    "request_id": request_id,
                    "target": target,
                },
                target_endpoint_id=client_endpoint,
            )
        )

    def _consume_remote_upload(self, path: str, filename: str) -> Mapping[str, Any]:
        label = filename.rsplit("/", 1)[-1].rsplit("\\", 1)[-1]
        if "." in label:
            label = label.rsplit(".", 1)[0]
        self.load(
            path,
            mode="replace",
            label=label or None,
            skip_digestion=True,
        )
        return {
            "filename": filename,
            "n_atoms": int(self._molsys.get_n_atoms()) if self._molsys is not None else 0,
            "n_structures": int(self.player.n_structures),
        }

    def _build_download_html(self) -> str:
        return self._build_lite_html(
            title="MolSysViewer",
            include_controls=True,
            include_popout=True,
            messages=self._build_export_messages(),
            inline_messages=True,
            runtime_source=MolSysViewerWidget._viewer_js_source,
            background="auto",
        )

    def _request_remote_html_download(self) -> None:
        router = getattr(self.widget, "router", None)
        publish = getattr(self.widget, "publish_download", None)
        if router is None or not callable(publish):
            raise RuntimeError("remote HTML download requires a remote session transport")
        client_endpoint = next(
            (
                endpoint.endpoint_id
                for endpoint in router.endpoints
                if endpoint.role in {"browser-client", "qt-client"} and "workbench" in endpoint.capabilities
            ),
            None,
        )
        if client_endpoint is None:
            raise RuntimeError("remote HTML download requires an attached client")
        html = self._build_download_html()
        url = publish("molsysviewer.html", "text/html", html.encode("utf-8"))
        projection = {
            "op": "remote_download_ready",
            "request_id": f"html-download-{uuid.uuid4()}",
            "filename": "molsysviewer.html",
            "media_type": "text/html",
            "url": url,
        }
        self._send_widget_message(router.wrap_outbound(projection, target_endpoint_id=client_endpoint))

    def _complete_remote_image_download(self, content: Mapping[str, Any]) -> None:
        request_id = content.get("request_id")
        if not isinstance(request_id, str):
            return
        client_endpoint = self._pending_remote_image_downloads.pop(request_id, None)
        if client_endpoint is None:
            return
        router = getattr(self.widget, "router", None)
        if router is None:
            return

        if content.get("success") is False or content.get("error_type"):
            message = str(content.get("message") or "The render worker could not export the image.")
            projection = {
                "op": "remote_download_failed",
                "request_id": request_id,
                "message": message,
            }
        else:
            data_uri = content.get("data_uri")
            prefix = "data:image/png;base64,"
            if not isinstance(data_uri, str) or not data_uri.startswith(prefix):
                projection = {
                    "op": "remote_download_failed",
                    "request_id": request_id,
                    "message": "The render worker returned an invalid PNG payload.",
                }
            else:
                try:
                    image_bytes = base64.b64decode(data_uri[len(prefix) :], validate=True)
                    url = self.widget.publish_download("molsysviewer.png", "image/png", image_bytes)
                except Exception as error:
                    projection = {
                        "op": "remote_download_failed",
                        "request_id": request_id,
                        "message": str(error),
                    }
                else:
                    projection = {
                        "op": "remote_download_ready",
                        "request_id": request_id,
                        "filename": "molsysviewer.png",
                        "media_type": "image/png",
                        "url": url,
                    }
        self._send_widget_message(router.wrap_outbound(projection, target_endpoint_id=client_endpoint))

    def _export_image_headless(
        self,
        output_filename: str | None,
        *,
        width_px: int | None = None,
        height_px: int | None = None,
        scale: float = 1.0,
        transparent: bool = False,
        preset: str = "current",
        camera_snapshot: dict | None = None,
        illumination: dict | None = None,
        structural_geometry: dict | None = None,
        timeout_s: float = _HEADLESS_RENDER_TIMEOUT_S,
        backend: str | None = None,
    ) -> str | tuple[str, dict]:
        """Render the scene without a live Jupyter frontend and save a PNG.

        Tries rendering backends in priority order:

        1. **Qt WebEngine** (``PySide6_uibcdf`` or ``PySide6``) — zero extra setup on
           Linux standalone installations where the package is already bundled.
        2. **playwright** — true headless rendering for all other environments;
           requires ``playwright install chromium`` once (shared with e2e tests).

        Called automatically by ``_export_image_impl`` when the Jupyter frontend is
        not ready. Return the selected backend so subsequent panels can
        require it and avoid mixing renderers within a single figure.
        For a detached structural capture return the backend and mesh
        receipt together, without writing an intermediate PNG.
        """
        backends = {"Qt": self._export_image_headless_qt, "playwright": self._export_image_headless_playwright}
        if backend is not None:
            backends = {backend: backends[backend]}
        errors: list[str] = []
        for name, render in backends.items():
            try:
                result = render(
                    output_filename,
                    width_px=width_px,
                    height_px=height_px,
                    scale=scale,
                    transparent=transparent,
                    preset=preset,
                    camera_snapshot=camera_snapshot,
                    illumination=illumination,
                    timeout_s=timeout_s,
                    **({"structural_geometry": structural_geometry} if structural_geometry is not None else {}),
                )
                if structural_geometry is not None:
                    if not isinstance(result, dict):
                        raise RuntimeError("Missing structural geometry receipt.")
                    return name, result
                return name
            except ImportError as exc:
                errors.append(f"{name} backend unavailable: {exc}")
            except Exception as exc:
                errors.append(f"{name} backend failed: {exc}")
                if structural_geometry is not None:
                    # A failed structural draw is an export failure, even
                    # when another browser is installed on this machine.
                    break

        raise RuntimeError("Headless image export failed.\n" + "\n".join(f"  • {e}" for e in errors))

    def _headless_image_page(
        self,
        runtime_url,
        width,
        height,
        scale,
        transparent,
        preset,
        camera_snapshot,
        illumination=None,
        structural_geometry=None,
    ):
        return self._build_lite_html(
            title="MolSysViewer Headless Export",
            include_controls=False,
            include_popout=False,
            messages=self._build_export_messages(),
            inline_messages=True,
            runtime_urls=[runtime_url],
            headless_image={
                "width": width,
                "height": height,
                "scale": scale,
                "transparent": transparent,
                "preset": preset,
                "cameraSnapshot": camera_snapshot,
                **({"structural_geometry": structural_geometry} if structural_geometry is not None else {}),
                **({"illumination": normalize_illumination(illumination)} if illumination is not None else {}),
            },
        )

    @staticmethod
    def _write_png_data_uri(output_filename, data_uri, width=None, height=None, scale=1.0, *, illumination=None):
        from .._private.png import write_canvas_png

        if not isinstance(data_uri, str) or not data_uri.startswith("data:image/png;base64,"):
            raise RuntimeError("Frontend image export did not return a PNG data URI.")
        image_bytes = base64.b64decode(data_uri.split(",", 1)[1], validate=True)
        write_canvas_png(output_filename, image_bytes, width, height, scale, illumination=illumination)

    def _export_image_headless_qt(
        self,
        output_filename: str | None,
        *,
        width_px: int | None = None,
        height_px: int | None = None,
        scale: float = 1.0,
        transparent: bool = False,
        preset: str = "current",
        camera_snapshot: dict | None = None,
        illumination: dict | None = None,
        structural_geometry: dict | None = None,
        timeout_s: float = _HEADLESS_RENDER_TIMEOUT_S,
    ) -> dict | None:
        """Headless render via Qt WebEngine (PySide6_uibcdf or PySide6)."""
        import os
        import pathlib
        import sys

        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        # Enable SwiftShader software WebGL so Mol* renders without a GPU.
        os.environ.setdefault(
            "QTWEBENGINE_CHROMIUM_FLAGS",
            "--use-gl=angle --use-angle=swiftshader --enable-unsafe-swiftshader",
        )

        # Prefer the canonical binding; retain the UIBCDF stack as a fallback.
        QApplication = QWebEngineView = QUrl = QTimer = QEventLoop = None
        for _pkg in ("PySide6", "PySide6_uibcdf"):
            try:
                _w = __import__(f"{_pkg}.QtWidgets", fromlist=["QApplication"])
                _e = __import__(f"{_pkg}.QtWebEngineWidgets", fromlist=["QWebEngineView"])
                _c = __import__(f"{_pkg}.QtCore", fromlist=["QUrl", "QTimer", "QEventLoop"])
                QApplication = _w.QApplication
                QWebEngineView = _e.QWebEngineView
                QUrl = _c.QUrl
                QTimer = _c.QTimer
                QEventLoop = _c.QEventLoop
                break
            except ImportError:
                continue

        if QApplication is None:
            raise ImportError("Neither PySide6_uibcdf nor PySide6 with QtWebEngineWidgets is available.")

        viewer_js = pathlib.Path(__file__).parent.parent / "viewer.js"
        if not viewer_js.exists():
            raise RuntimeError(f"Cannot find bundled viewer.js at {viewer_js}")

        w, h = int(width_px or 1280), int(height_px or 720)
        html = self._headless_image_page(
            viewer_js.resolve().as_uri(),
            w,
            h,
            scale,
            transparent,
            preset,
            camera_snapshot,
            illumination,
            structural_geometry,
        )

        with tempfile.TemporaryDirectory(prefix="molsysviewer-qt-") as directory:
            tmp_html = pathlib.Path(directory) / "view.html"
            tmp_html.write_text(html, encoding="utf-8")
            _app = QApplication.instance() or QApplication(sys.argv)  # type: ignore[misc]

            loop = QEventLoop()
            view = QWebEngineView()
            poll = QTimer(view)
            poll.setSingleShot(True)
            deadline = QTimer(view)
            deadline.setSingleShot(True)
            state: dict[str, Any] = {}
            stage = "loading the page"

            def _check_rendered() -> None:
                if state:
                    return

                def _cb(result: Any) -> None:
                    if state:
                        return
                    if isinstance(result, str) and result:
                        state["result"] = result
                        loop.quit()
                    else:
                        poll.start(200)

                view.page().runJavaScript(  # type: ignore[union-attr]
                    """(() => {
                        const d = document.getElementById('molsysviewer-root')?.dataset;
                        if (d?.molsysviewerImageError) return d.molsysviewerImageError;
                        if (d?.molsysviewerGeometry) return d.molsysviewerGeometry;
                        if (!d?.molsysviewerPng) return '';
                        return d.molsysviewerIllumination
                            ? JSON.stringify([d.molsysviewerPng, d.molsysviewerIllumination]) : d.molsysviewerPng;
                    })()""",
                    _cb,
                )

            def _on_load(ok: bool) -> None:
                nonlocal stage
                if state:
                    return
                if not ok:
                    state["error"] = "Qt WebEngine failed to load the page."
                    loop.quit()
                    return
                stage = "capturing geometry" if structural_geometry is not None else "rendering the PNG"
                poll.start(300)

            def _on_timeout() -> None:
                if not state:
                    state["error"] = f"Timed out after {timeout_s:g} s while {stage}."
                    loop.quit()

            try:
                view.resize(w, h)
                view.show()
                view.loadFinished.connect(_on_load)
                poll.timeout.connect(_check_rendered)
                deadline.timeout.connect(_on_timeout)
                deadline.start(max(1, int(timeout_s * 1000)))
                view.setUrl(QUrl.fromLocalFile(str(tmp_html)))
                loop.exec()
            finally:
                state["finished"] = True
                deadline.stop()
                poll.stop()
                view.stop()
                view.close()
                view.deleteLater()
                # This private event loop has already exited. Deliver only the
                # hidden view's deferred deletion before its profile shuts down.
                _c.QCoreApplication.sendPostedEvents(view, _c.QEvent.Type.DeferredDelete)
            if state.get("error"):
                raise RuntimeError(state["error"])
            result = state.get("result", "")
            if structural_geometry is not None:
                if not result.startswith("{"):
                    raise RuntimeError(result or "Qt returned no geometry.")
                return json.loads(result)
            if result.startswith("data:"):
                png, actual = result, None
            elif result.startswith("["):
                png, actual = json.loads(result)
            else:
                raise RuntimeError(result or "Qt returned no image.")
            self._publish_headless_png(output_filename, png, w, h, scale, illumination, actual)

    def _export_image_headless_playwright(
        self,
        output_filename: str | None,
        *,
        width_px: int | None = None,
        height_px: int | None = None,
        scale: float = 1.0,
        transparent: bool = False,
        preset: str = "current",
        camera_snapshot: dict | None = None,
        illumination: dict | None = None,
        structural_geometry: dict | None = None,
        timeout_s: float = _HEADLESS_RENDER_TIMEOUT_S,
    ) -> dict | None:
        """Headless render via playwright (shared Chromium browser binary)."""
        import pathlib

        from .._private.html_server import runtime_html_server

        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            raise ImportError(
                "playwright is not installed. Install it with:\n  pip install playwright\n  playwright install chromium"
            )

        viewer_js_path = pathlib.Path(__file__).parent.parent / "viewer.js"
        if not viewer_js_path.exists():
            raise RuntimeError(f"Cannot find bundled viewer.js at {viewer_js_path}")

        with runtime_html_server(viewer_js_path) as host:
            w, h = int(width_px or 1280), int(height_px or 720)
            html = self._headless_image_page(
                f"{host.origin}/viewer.js",
                w,
                h,
                scale,
                transparent,
                preset,
                camera_snapshot,
                illumination,
                structural_geometry,
            )
            (host.directory / "view.html").write_text(html, encoding="utf-8")
            with sync_playwright() as pw:
                # A headless host may have no GPU. Allow Chromium's software
                # WebGL renderer, as in the real-browser validation lane.
                browser = pw.chromium.launch(
                    args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
                )
                try:
                    page = browser.new_page(viewport={"width": w, "height": h})
                    if not page.evaluate("document.createElement('canvas').getContext('webgl2') !== null"):
                        raise RuntimeError("Headless PNG export requires a working WebGL2 rendering context.")
                    page.goto(f"{host.origin}/view.html", timeout=int(timeout_s * 1000))
                    attribute = (
                        "data-molsysviewer-geometry" if structural_geometry is not None else "data-molsysviewer-png"
                    )
                    root = page.locator(f"[{attribute}], [data-molsysviewer-image-error]")
                    root.wait_for(state="attached", timeout=int(timeout_s * 1000))
                    if error := root.get_attribute("data-molsysviewer-image-error"):
                        raise RuntimeError(error)
                    if structural_geometry is not None:
                        return json.loads(root.get_attribute(attribute))
                    self._publish_headless_png(
                        output_filename,
                        root.get_attribute("data-molsysviewer-png"),
                        w,
                        h,
                        scale,
                        illumination,
                        root.get_attribute("data-molsysviewer-illumination"),
                    )
                finally:
                    browser.close()

    def _publish_headless_png(self, filename, png, width, height, scale, illumination, actual):
        record = illumination_record(illumination, json.loads(actual) if actual is not None else None)
        self._write_png_data_uri(filename, png, width, height, scale, illumination=record)

    def _export_image_impl(
        self,
        output_filename: str,
        *,
        width_px: int | None = None,
        height_px: int | None = None,
        scale: float = 1.0,
        transparent: bool = False,
        preset: str = "current",
        camera_snapshot: dict | None = None,
        illumination: dict | None = None,
        skip_digestion: bool = False,
    ) -> None:
        """Export the current viewer scene as a PNG image file."""
        self._require_single_viewport()
        options = dict(
            width_px=width_px,
            height_px=height_px,
            scale=scale,
            transparent=transparent,
            preset=preset,
            camera_snapshot=camera_snapshot,
        )
        if illumination is not None:
            options["illumination"] = illumination
        # Progressive tracing can exceed the short interactive screenshot deadline.
        timing = {"timeout_s": _HEADLESS_RENDER_TIMEOUT_S} if illumination is not None else {}
        event = self._request_image_export(**options, **timing)
        if event is None:
            self._export_image_headless(output_filename, **options)
            return

        self._publish_image_export(output_filename, event, width_px, height_px, scale, illumination=illumination)

    def _publish_image_export(self, output_filename, event, width_px, height_px, scale, *, illumination=None):
        if event.get("success") is False or event.get("error_type"):
            message = event.get("message")
            if not isinstance(message, str) or not message:
                message = "Frontend image export failed."
            raise ValueError(message)

        if event.get("format") != "png":
            raise ValueError("Unexpected format for PNG export.")
        if width_px is None or height_px is None:
            # The canvas resolves both dimensions from its drawing buffer
            # when either input is missing. Its reply already includes scale.
            width_px, height_px = event.get("rendered_width"), event.get("rendered_height")
            if not all(type(value) is int and value > 0 for value in (width_px, height_px)):
                raise ValueError("Missing resolved canvas PNG dimensions.")
            scale = 1.0
        record = illumination_record(illumination, event.get("illumination"))
        self._write_png_data_uri(
            output_filename, event.get("data_uri"), width_px, height_px, scale, illumination=record
        )

    def _export_figure_impl(
        self,
        output_filename: str,
        *,
        width_px: int | None = None,
        height_px: int | None = None,
        scale: float = 2.0,
        background: str = "white",
        preset: str = "publication-light",
        camera_snapshot: dict | None = None,
        illumination: dict | None = None,
        skip_digestion: bool = False,
    ) -> None:
        """Export a first figure-oriented PNG by mapping figure defaults onto image export."""
        normalized_background = str(background).strip().lower()
        normalized_preset = str(preset).strip() or "publication-light"

        if normalized_background == "transparent":
            transparent = True
            export_preset = "current"
        elif normalized_background == "dark":
            transparent = False
            export_preset = "publication-dark" if normalized_preset == "publication-light" else normalized_preset
        elif normalized_background == "current":
            transparent = False
            export_preset = normalized_preset if normalized_preset != "publication-light" else "current"
        else:
            transparent = False
            export_preset = "publication-light" if normalized_preset == "publication-light" else normalized_preset

        self._export_image_impl(
            output_filename,
            width_px=width_px,
            height_px=height_px,
            scale=scale,
            transparent=transparent,
            preset=export_preset,
            camera_snapshot=camera_snapshot,
            **({"illumination": illumination} if illumination is not None else {}),
            skip_digestion=True,
        )

    def _build_lite_html(
        self,
        *,
        title: str,
        include_controls: bool,
        include_popout: bool,
        messages: list[dict],
        inline_messages: bool,
        runtime_urls: Sequence[str] | None = None,
        runtime_source: str | None = None,
        background: str = "auto",
        host_event_transport: str | None = None,
        messages_url: str | None = None,
        movie_presentation: dict | None = None,
        headless_image: dict | None = None,
    ) -> str:
        """Create an HTML page that boots the runtime and replays the scene.

        The runtime arrives one of two ways. ``runtime_source`` carries it inside
        the file, which is what a self-contained export is; ``runtime_urls``
        addresses copies of it, which is what a website with several views wants.
        Carrying it wins when both are given, because a page that already holds
        its runtime has nothing to gain from the network.
        """
        # `_write_html_impl` resolves the candidates from the public
        # `shared_runtime` argument; the CDN remains the fallback only for
        # internal callers that pass neither source nor candidates of their own.
        runtime_cdn = self._shared_runtime_cdn_url()

        display = self._display_settings
        ui_config = {
            "show_controls": bool(include_controls),
            "autohide_controls": bool(getattr(display, "autohide_controls", False)),
            "autohide_scope": str(getattr(display, "autohide_scope", "controls")),
            "viewer_mode": str(getattr(display, "viewer_mode", "standard")),
            "controls_position": list(getattr(display, "controls_position", ["top", "right"])),
            "controls_position_fullscreen": list(getattr(display, "controls_position_fullscreen", ["bottom", "right"])),
            "controls_mode": str(getattr(display, "controls_mode", "compact")),
            "panel_mode_style": str(getattr(display, "panel_mode_style", "drawer")),
            "enable_popout": bool(include_popout),
            "debug_js": bool(getattr(display, "debug_js", False)),
            "runtime_viewer_id": self._binary_viewer_id,
            "runtime_session_id": self._binary_session_id,
            # "auto": the canvas takes the reader's light/dark preference.
            # "transparent": it also clears with alpha, so an embedded view shows
            # the host page's own background instead of our nearest colour.
            "background_mode": str(background),
            # Which MolSysViewer produced this scene. A shared runtime is one file
            # serving every view on a site, so regenerating one view after an
            # upgrade replaces it for all of them and leaves the untouched pages
            # carrying scenes older than the code that reads them. The runtime
            # compares this with its own on boot and says so.
            "scene_version": self._scene_version(),
        }
        if host_event_transport:
            ui_config["host_event_transport"] = str(host_event_transport)
        if messages_url:
            ui_config["messages_url"] = messages_url
        if movie_presentation is not None:
            ui_config["movie_presentation"] = movie_presentation

        messages_json = self._json_for_html_script(messages) if inline_messages else "[]"
        if headless_image is not None:
            ui_config["headless_image"] = headless_image
        ui_json = self._json_for_html_script(ui_config)

        if runtime_source is not None:
            runtime_candidates: list[str] = []
        else:
            runtime_candidates = list(runtime_urls or [runtime_cdn])
        runtime_candidates_json = self._json_for_html_script(runtime_candidates)

        # Embedded as JSON rather than as script text: the runtime may contain
        # `</script>` in a string literal, and `_json_for_html_script` escapes
        # what would otherwise end the block early. One copy serves both the boot
        # and the popout window, which builds its own blob from the same text.
        runtime_source_json = self._json_for_html_script(runtime_source or "")

        # A page cannot ask CSS whether it is inside somebody else's page, and the
        # answer decides whether its background should exist at all: embedded, the
        # host's belongs there; alone, ours does. This runs before anything is
        # painted, so the transparent case never shows a colour it then removes.
        # The page's own background, so a reader on a dark site does not watch a
        # white rectangle for the seconds the runtime takes to boot. The colours
        # are the ones the canvas itself uses, so there is no seam once it lands.
        # Interpolated into the template, which is an f-string — so these braces
        # are the ones the browser sees and must be single. Written as doubles
        # once, which produced CSS every browser silently ignored while the tests,
        # asserting on substrings, stayed green.
        _LIGHT, _DARK = "#fcfbf9", "#101010"
        if background == "white":
            background_css = f"    html, body {{ background: {_LIGHT}; }}"
        elif background == "dark":
            background_css = f"    html, body {{ background: {_DARK}; }}"
        else:
            background_css = (
                f"    html, body {{ background: {_LIGHT}; }}\n"
                "    @media (prefers-color-scheme: dark) {\n"
                f"      html, body {{ background: {_DARK}; }}\n"
                "    }"
            )

        background_head = ""
        if background == "transparent":
            # A stylesheet, not inline styles: `<body>` does not exist yet when
            # this runs, and waiting for it would leave a window in which our own
            # background paints over the host's. A rule covers both elements from
            # the moment it is parsed, and only when there is a host to defer to.
            background_head = """
  <script>
    if (window.self !== window.top) {
      var sheet = document.createElement("style");
      // `color-scheme` is the other half, and without it the first half is
      // invisible. A document that declares nothing is treated as light, and a
      // light document whose html and body are transparent is painted over the
      // browser's own base canvas -- which is **white**. Embedded in a light page
      // that white matches the host and nobody notices; embedded in a dark one it
      // is the opaque white rectangle of uibcdf/molsysviewer#34.
      //
      // Diagnosed by elimination in a real browser: every element from the WebGL
      // canvas out to the host's <body> computed to rgba(0,0,0,0), Mol* reported
      // `transparentBackground: true`, and setting the renderer's background to
      // pure green changed nothing on screen. Nothing in either document was
      // painting it. Setting this one property on the embedded document made the
      // white disappear.
      //
      // `light dark` rather than a fixed value: the used scheme of an embedded
      // document follows its embedder, so this makes the base canvas match the
      // host in both directions instead of trading one wrong colour for another.
      sheet.textContent = "html { color-scheme: light dark; } html, body { background: transparent !important; }";
      document.head.appendChild(sheet);
    }
  </script>"""

        template = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{title}</title>
  <style>
    html, body {{ margin: 0; padding: 0; width: 100%; height: 100%; overflow: hidden; }}
    #molsysviewer-root {{ width: 100%; height: 100%; min-height: 300px; position: relative; }}
{background_css}
  </style>{background_head}
</head>
<body>
  <div id="molsysviewer-root"></div>
  <script id="molsysviewer-ui" type="application/json">{ui_json}</script>
  <script id="molsysviewer-messages" type="application/json">{messages_json}</script>
  <script id="molsysviewer-runtime-candidates" type="application/json">{runtime_candidates_json}</script>
  <script id="molsysviewer-runtime-source" type="application/json">{runtime_source_json}</script>
  <script type="module">
    const el = document.getElementById("molsysviewer-root");
    const ui = JSON.parse(document.getElementById("molsysviewer-ui").textContent || "{{}}");
    const messages = JSON.parse(document.getElementById("molsysviewer-messages").textContent || "[]");
    const candidates = JSON.parse(document.getElementById("molsysviewer-runtime-candidates").textContent || "[]");
    const inlineSource = JSON.parse(document.getElementById("molsysviewer-runtime-source").textContent || '""');

    const bootFrom = async (mod, moduleUrl) => {{
      const boot = mod.bootDocsView || mod.boot_docs_view || mod.default?.bootDocsView;
      if (typeof boot !== "function") {{
        throw new Error("bootDocsView not found in runtime: " + (moduleUrl || "the embedded source"));
      }}
      await boot({{
        el,
        initialMessages: messages,
        ui,
        runtimeUrl: moduleUrl,
        runtimeSource: inlineSource || undefined,
      }});
      el.setAttribute("data-molsysviewer-rendered", "true");
    }};

    let lastError = null;
    let booted = false;

    if (inlineSource) {{
      // A blob, not a data: or file: URL. A page opened straight from disk is an
      // opaque origin, and importing a module across one is refused; a blob the
      // page makes itself belongs to the page, so this is what lets a
      // self-contained export work with no server and no network.
      const blobUrl = URL.createObjectURL(new Blob([inlineSource], {{ type: "text/javascript" }}));
      try {{
        await bootFrom(await import(blobUrl), undefined);
        booted = true;
      }} catch (e) {{
        lastError = e;
      }} finally {{
        URL.revokeObjectURL(blobUrl);
      }}
    }}

    if (!booted) {{
      for (const rel of candidates) {{
        try {{
          const moduleUrl = new URL(rel, window.location.href).href;
          await bootFrom(await import(moduleUrl), moduleUrl);
          lastError = null;
          booted = true;
          break;
        }} catch (e) {{
          lastError = e;
        }}
      }}
    }}

    if (!booted) {{
      console.error("[MolSysViewer docs] Failed to load runtime.", lastError);
      el.setAttribute("data-molsysviewer-error", "true");
      if (ui.headless_image) el.dataset.molsysviewerImageError = String(lastError || "Headless image export failed.");
      el.textContent = "MolSysViewer failed to load. See console for details.";
    }}
  </script>
</body>
</html>
"""
        return template


# Preserve the historical public module identity for decorated methods.
# Several argument-digestion rules key off `molsysviewer.viewer...` caller paths.
View.__module__ = "molsysviewer.viewer"
for _name, _value in View.__dict__.items():
    if callable(_value) and getattr(_value, "__module__", None) == __name__:
        try:
            _value.__module__ = "molsysviewer.viewer"
        except Exception:
            pass
