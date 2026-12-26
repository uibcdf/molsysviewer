from __future__ import annotations

import traceback
from collections.abc import Callable
from contextvars import Context
from copy import deepcopy
from dataclasses import dataclass, field
from importlib import import_module
from importlib.metadata import entry_points as metadata_entry_points
from importlib.util import find_spec
from threading import RLock
from types import ModuleType
from typing import Any

import anywidget
import traitlets as T
from packaging.specifiers import InvalidSpecifier, SpecifierSet
from packaging.version import Version
from smonitor import signal
from smonitor.integrations import emit_from_catalog

from ._private.argdigest import digest
from ._private.smonitor import CATALOG, META, PACKAGE_ROOT
from ._private.smonitor_emit import emit_suppressed_exception
from ._version import __version__ as MOLSYSVIEWER_VERSION
from .config.project_config import load_project_config


class AddonPanelWidget(anywidget.AnyWidget):
    """Base class for interactive add-on panel widgets.

    Add-on authors subclass this, set ``_esm`` (and optionally ``_css``),
    and implement ``handle_action``.  MolSysViewer instantiates the widget
    when the user navigates to the panel and tears it down on navigation away.
    """

    _esm: str = T.Unicode("").tag(sync=True)
    _css: str = T.Unicode("").tag(sync=True)
    read_only_actions: tuple[str, ...] = ()

    def __init__(self, view: Any = None, **kwargs: Any) -> None:
        read_only_actions = _normalize_tuple(self.read_only_actions, "AddonPanelWidget.read_only_actions")
        super().__init__(**kwargs)
        self.read_only_actions = read_only_actions
        self._view = view
        self._addon_name: str | None = None
        self._mount_id: str | None = None
        self.on_msg(self._route_frontend_message)

    def _route_frontend_message(self, widget: Any, content: Any, buffers: Any) -> None:
        if not isinstance(content, dict):
            return
        if getattr(self._view, "closed", False) or (self._view is None and content.get("type") != "query"):
            return
        manager = getattr(self._view, "_system_edits", None)
        if manager is not None and manager._blocked() and not AddonPanelWidget._accepts_pending_action(self, content):
            manager._notify(self._view)
            return
        msg_type = content.get("type")
        if msg_type == "action":
            if manager is None:
                self.handle_action(self._view, content.get("id", ""), content.get("payload") or {})
            else:
                with manager._locked():
                    if manager._blocked() and not AddonPanelWidget._accepts_pending_action(self, content):
                        manager._notify(self._view)
                        return
                    with manager._panel_reader(self, content.get("id", "")):
                        self.handle_action(self._view, content.get("id", ""), content.get("payload") or {})
        elif msg_type == "query" and content.get("id") == "viewer.context":
            self.send({"type": "context", "context": self._build_viewer_context()})
        elif msg_type == "set_shared_state":
            updates = content.get("updates")
            if (
                self._mount_id is not None
                and content.get("mount_id") == self._mount_id
                and isinstance(updates, dict)
                and all(isinstance(key, str) for key in updates)
            ):
                AddonPanelWidget.set_state(self, updates)
        elif msg_type == "present_view":
            try:
                service = self._view.addons.manager.presentations
                if "notebook" in service.destinations:
                    raise RuntimeError("Use the live notebook presentation controls to open this result.")
                service._show(content.get("id"), content.get("destination"))
                error = ""
            except Exception as exc:
                error = str(exc)[:1000]
            self.send({"type": "presentation", "request_id": content.get("request_id"), "error": error})

    def _accepts_pending_action(self, content: Any) -> bool:
        """Classify a provider-declared reader without admitting scene commands."""
        manager = getattr(self._view, "_system_edits", None)
        return (
            manager is not None
            and manager._state in {"pending", "sync_failed"}
            and isinstance(content, dict)
            and content.get("type") == "action"
            and isinstance(content.get("id"), str)
            and isinstance(self.read_only_actions, tuple)
            and content["id"] in self.read_only_actions
            and isinstance(content.get("payload", {}), dict)
        )

    def _build_viewer_context(self) -> dict[str, Any]:
        view = self._view
        if view is None:
            return {"has_system": False}
        molsys = getattr(view, "_molsys", None)
        ctx: dict[str, Any] = {"has_system": molsys is not None}
        if molsys is not None:
            active_sel = getattr(view, "active_selection", None)
            if active_sel is not None:
                try:
                    ctx["active_selection"] = {
                        "n_atoms": active_sel.n_atoms,
                        "target_level": active_sel.target_level,
                    }
                except Exception:
                    pass
        workspace = getattr(view, "_active_workspace", None)
        if workspace is not None:
            ctx["workspace"] = workspace
        return ctx

    @signal()
    @digest()
    def push_state(self, state: dict[str, Any], *, skip_digestion: bool = False) -> None:
        """Push a state dict to the JS panel."""
        self.send({"type": "state", "state": state})

    @signal()
    @digest()
    def request_context(self, *, skip_digestion: bool = False) -> dict[str, Any]:
        """Build and push the viewer context snapshot; also return it."""
        ctx = self._build_viewer_context()
        self.send({"type": "context", "context": ctx})
        return ctx

    @property
    def state(self) -> dict[str, Any]:
        """Return a detached snapshot of the add-on state on this view."""
        view = self._view
        if self._addon_name is None or view is None:
            return {}
        return view.addons._panel_state_snapshot(self._addon_name)["values"]

    @signal()
    @digest()
    def set_state(self, updates: dict[str, Any], *, skip_digestion: bool = False) -> None:
        """Merge shared values into this add-on's state on the view."""
        view = self._view
        if self._addon_name is not None and view is not None and not view.closed:
            view.addons._update_panel_state(self._addon_name, updates)

    @signal()
    @digest()
    def handle_action(
        self, view: Any, action_id: str, payload: dict[str, Any], *, skip_digestion: bool = False
    ) -> None:
        """Override to handle panel actions sent from JS."""

    @signal()
    @digest()
    def on_mount(self, view: Any, *, skip_digestion: bool = False) -> None:
        """Called by MolSysViewer when this panel is displayed."""

    @signal()
    @digest()
    def on_unmount(self, view: Any, *, skip_digestion: bool = False) -> None:
        """Called by MolSysViewer when the user navigates away from this panel."""

    @signal()
    @digest()
    def on_suspend(self, view: Any, *, reason: str, skip_digestion: bool = False) -> dict[str, Any]:
        """Stop panel-local work, revoke reviews and return its input draft."""
        raise NotImplementedError("This panel does not support suspension.")

    @signal()
    @digest()
    def on_resume(self, view: Any, state: dict[str, Any], *, reason: str, skip_digestion: bool = False) -> None:
        """Restore a draft in the same view and review it against current inputs."""
        raise NotImplementedError("This panel does not support resumption.")

    def _supports_suspension(self) -> bool:
        cls = type(self)
        return cls.on_suspend is not AddonPanelWidget.on_suspend and cls.on_resume is not AddonPanelWidget.on_resume


def _ensure_non_empty_text(value: str, field_name: str) -> str:
    if not isinstance(value, str) or value.strip() == "":
        raise ValueError(f"{field_name} must be a non-empty string.")
    return value.strip()


def _normalize_tuple(values: tuple[str, ...] | list[str] | None, field_name: str) -> tuple[str, ...]:
    if values is None:
        return ()
    if not isinstance(values, (tuple, list)):
        raise ValueError(f"{field_name} must be a tuple/list of strings.")
    normalized: list[str] = []
    for value in values:
        normalized.append(_ensure_non_empty_text(value, field_name))
    return tuple(normalized)


def _normalize_meta(meta: dict[str, Any] | None, field_name: str = "meta") -> dict[str, Any]:
    if meta is None:
        return {}
    if not isinstance(meta, dict):
        raise ValueError(f"{field_name} must be a dictionary.")
    return dict(meta)


def _coerce_callback(candidate: Any, field_name: str) -> Callable[[Any], None] | None:
    if candidate is None:
        return None
    if not callable(candidate):
        raise ValueError(f"{field_name} must be callable when provided.")
    return candidate


@dataclass(frozen=True)
class AddonWorkspaceSpec:
    id: str
    title: str
    entry_panel: str | None = None
    description: str | None = None
    order: int = 0
    meta: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "id", _ensure_non_empty_text(self.id, "AddonWorkspaceSpec.id"))
        object.__setattr__(self, "title", _ensure_non_empty_text(self.title, "AddonWorkspaceSpec.title"))
        if self.entry_panel is not None:
            object.__setattr__(
                self, "entry_panel", _ensure_non_empty_text(self.entry_panel, "AddonWorkspaceSpec.entry_panel")
            )
        if self.description is not None:
            object.__setattr__(self, "description", self.description.strip())
        object.__setattr__(self, "meta", _normalize_meta(self.meta))

    @signal()
    @digest()
    def info(self, *, skip_digestion: bool = False) -> dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "entry_panel": self.entry_panel,
            "description": self.description,
            "order": self.order,
            "meta": dict(self.meta),
        }


@dataclass(frozen=True)
class AddonPanelSpec:
    id: str
    title: str
    entry: str | None = None
    widget_class: str | None = None
    description: str | None = None
    order: int = 0
    target: str = "panel_mode"
    meta: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "id", _ensure_non_empty_text(self.id, "AddonPanelSpec.id"))
        object.__setattr__(self, "title", _ensure_non_empty_text(self.title, "AddonPanelSpec.title"))
        if self.entry is not None:
            object.__setattr__(self, "entry", _ensure_non_empty_text(self.entry, "AddonPanelSpec.entry"))
        if self.widget_class is not None:
            object.__setattr__(
                self, "widget_class", _ensure_non_empty_text(self.widget_class, "AddonPanelSpec.widget_class")
            )
        if self.description is not None:
            object.__setattr__(self, "description", self.description.strip())
        object.__setattr__(self, "target", _ensure_non_empty_text(self.target, "AddonPanelSpec.target"))
        object.__setattr__(self, "meta", _normalize_meta(self.meta))

    @signal()
    @digest()
    def info(self, *, skip_digestion: bool = False) -> dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "entry": self.entry,
            "widget_class": self.widget_class,
            "description": self.description,
            "order": self.order,
            "target": self.target,
            "meta": dict(self.meta),
        }


@dataclass(frozen=True)
class AddonContextActionSpec:
    id: str
    title: str
    entry: str
    target_kinds: tuple[str, ...] = field(default_factory=tuple)
    group: str | None = None
    order: int = 0
    meta: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "id", _ensure_non_empty_text(self.id, "AddonContextActionSpec.id"))
        object.__setattr__(self, "title", _ensure_non_empty_text(self.title, "AddonContextActionSpec.title"))
        object.__setattr__(self, "entry", _ensure_non_empty_text(self.entry, "AddonContextActionSpec.entry"))
        if self.group is not None:
            object.__setattr__(self, "group", self.group.strip())
        object.__setattr__(
            self, "target_kinds", _normalize_tuple(self.target_kinds, "AddonContextActionSpec.target_kinds")
        )
        object.__setattr__(self, "meta", _normalize_meta(self.meta))

    @signal()
    @digest()
    def info(self, *, skip_digestion: bool = False) -> dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "entry": self.entry,
            "target_kinds": list(self.target_kinds),
            "group": self.group,
            "order": self.order,
            "meta": dict(self.meta),
        }


@dataclass(frozen=True)
class AddonSectionSpec:
    id: str
    title: str
    entry: str
    target_panel: str = "addons"
    order: int = 0
    meta: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "id", _ensure_non_empty_text(self.id, "AddonSectionSpec.id"))
        object.__setattr__(self, "title", _ensure_non_empty_text(self.title, "AddonSectionSpec.title"))
        object.__setattr__(self, "entry", _ensure_non_empty_text(self.entry, "AddonSectionSpec.entry"))
        target = self.target_panel
        if target == "workbench":
            target = "addons"
        object.__setattr__(self, "target_panel", _ensure_non_empty_text(target, "AddonSectionSpec.target_panel"))
        object.__setattr__(self, "meta", _normalize_meta(self.meta))

    @signal()
    @digest()
    def info(self, *, skip_digestion: bool = False) -> dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "entry": self.entry,
            "target_panel": self.target_panel,
            "order": self.order,
            "meta": dict(self.meta),
        }


# Deprecated alias for backward compatibility
AddonWorkbenchSectionSpec = AddonSectionSpec


@dataclass(frozen=True)
class AddonShapeProviderSpec:
    id: str
    title: str
    entry: str
    kinds: tuple[str, ...] = field(default_factory=tuple)
    order: int = 0
    meta: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "id", _ensure_non_empty_text(self.id, "AddonShapeProviderSpec.id"))
        object.__setattr__(self, "title", _ensure_non_empty_text(self.title, "AddonShapeProviderSpec.title"))
        object.__setattr__(self, "entry", _ensure_non_empty_text(self.entry, "AddonShapeProviderSpec.entry"))
        object.__setattr__(self, "kinds", _normalize_tuple(self.kinds, "AddonShapeProviderSpec.kinds"))
        object.__setattr__(self, "meta", _normalize_meta(self.meta))

    @signal()
    @digest()
    def info(self, *, skip_digestion: bool = False) -> dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "entry": self.entry,
            "kinds": list(self.kinds),
            "order": self.order,
            "meta": dict(self.meta),
        }


@dataclass(frozen=True)
class AddonStyleHelperSpec:
    id: str
    title: str
    entry: str
    tags: tuple[str, ...] = field(default_factory=tuple)
    order: int = 0
    meta: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "id", _ensure_non_empty_text(self.id, "AddonStyleHelperSpec.id"))
        object.__setattr__(self, "title", _ensure_non_empty_text(self.title, "AddonStyleHelperSpec.title"))
        object.__setattr__(self, "entry", _ensure_non_empty_text(self.entry, "AddonStyleHelperSpec.entry"))
        object.__setattr__(self, "tags", _normalize_tuple(self.tags, "AddonStyleHelperSpec.tags"))
        object.__setattr__(self, "meta", _normalize_meta(self.meta))

    @signal()
    @digest()
    def info(self, *, skip_digestion: bool = False) -> dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "entry": self.entry,
            "tags": list(self.tags),
            "order": self.order,
            "meta": dict(self.meta),
        }


@dataclass(frozen=True)
class AddonExportHelperSpec:
    id: str
    title: str
    entry: str
    formats: tuple[str, ...] = field(default_factory=tuple)
    order: int = 0
    meta: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "id", _ensure_non_empty_text(self.id, "AddonExportHelperSpec.id"))
        object.__setattr__(self, "title", _ensure_non_empty_text(self.title, "AddonExportHelperSpec.title"))
        object.__setattr__(self, "entry", _ensure_non_empty_text(self.entry, "AddonExportHelperSpec.entry"))
        object.__setattr__(self, "formats", _normalize_tuple(self.formats, "AddonExportHelperSpec.formats"))
        object.__setattr__(self, "meta", _normalize_meta(self.meta))

    @signal()
    @digest()
    def info(self, *, skip_digestion: bool = False) -> dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "entry": self.entry,
            "formats": list(self.formats),
            "order": self.order,
            "meta": dict(self.meta),
        }


@dataclass(frozen=True)
class AddonToolModeSpec:
    id: str
    title: str
    entry: str
    order: int = 0
    meta: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "id", _ensure_non_empty_text(self.id, "AddonToolModeSpec.id"))
        object.__setattr__(self, "title", _ensure_non_empty_text(self.title, "AddonToolModeSpec.title"))
        object.__setattr__(self, "entry", _ensure_non_empty_text(self.entry, "AddonToolModeSpec.entry"))
        object.__setattr__(self, "meta", _normalize_meta(self.meta))

    @signal()
    @digest()
    def info(self, *, skip_digestion: bool = False) -> dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "entry": self.entry,
            "order": self.order,
            "meta": dict(self.meta),
        }


def _validate_unique_ids(items: tuple[Any, ...], label: str) -> None:
    ids = [item.id for item in items]
    if len(ids) != len(set(ids)):
        raise ValueError(f"{label} must not contain duplicate contribution ids.")


KNOWN_ADDON_MODULES: tuple[str, ...] = (
    "molsysviewer_topomt",
    "molsysviewer_pharmacophoremt",
    "molsysviewer_elastnetmt",
)
ADDON_ENTRY_POINT_GROUP = "molsysviewer.addons"
_MOLSYSMT_TOOLS = "molsysviewer_molsysmt.tools"


def _addon_module_available(module_name: str) -> bool:
    try:
        return find_spec(module_name) is not None
    except ModuleNotFoundError as exc:
        # find_spec imports the parent of a dotted name. Only an absent
        # parent means an optional provider is missing. Preserve errors
        # raised by the dependencies of an installed package.
        if exc.name and module_name.startswith(f"{exc.name}."):
            return False
        raise


def _check_molsysmt_tools_form() -> None:
    # Inspect declarations only when loading the tools. The public name
    # changed between development revisions with the same base version.
    from molsysmt.form import catalogue

    forms = catalogue.form_names()
    if "molsysviewer.View" not in forms and "molsysviewer.MolSysView" in forms:
        raise ValueError(
            "The installed MolSysMT still declares the older molsysviewer.MolSysView form. "
            "Install a MolSysMT build that supports molsysviewer.View and restart Python or the notebook kernel"
        )


def _addon_entry_points() -> list[Any]:
    try:
        eps = metadata_entry_points()
        if hasattr(eps, "select"):
            return list(eps.select(group=ADDON_ENTRY_POINT_GROUP))
        return list(eps.get(ADDON_ENTRY_POINT_GROUP, ()))
    except Exception:
        return []


def _entry_point_module_name(entry_point: Any) -> str | None:
    value = getattr(entry_point, "value", None)
    if not isinstance(value, str) or value.strip() == "":
        return None
    return value.split(":", 1)[0].strip() or None


@dataclass(frozen=True)
class AddonLifecycleSpec:
    on_enable: Callable[[Any], None] | None = None
    on_disable: Callable[[Any], None] | None = None
    on_context_action: Callable[[Any, str, dict[str, Any]], None] | None = None
    # Push hook: called when the active selection changes. May return a list of
    # dynamic context-menu items (dicts with id/title/group/order/enabled/
    # target_kinds/payload) computed from the selection. The host stores them and
    # shows them in the canvas context menu under this add-on's section.
    on_active_selection_changed: Callable[[Any, dict[str, Any]], Any] | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "on_enable", _coerce_callback(self.on_enable, "AddonLifecycleSpec.on_enable"))
        object.__setattr__(self, "on_disable", _coerce_callback(self.on_disable, "AddonLifecycleSpec.on_disable"))
        object.__setattr__(
            self,
            "on_context_action",
            _coerce_callback(self.on_context_action, "AddonLifecycleSpec.on_context_action"),
        )
        object.__setattr__(
            self,
            "on_active_selection_changed",
            _coerce_callback(
                self.on_active_selection_changed,
                "AddonLifecycleSpec.on_active_selection_changed",
            ),
        )

    @signal()
    @digest()
    def info(self, *, skip_digestion: bool = False) -> dict[str, bool]:
        return {
            "has_on_enable": self.on_enable is not None,
            "has_on_disable": self.on_disable is not None,
            "has_on_context_action": self.on_context_action is not None,
            "has_on_active_selection_changed": self.on_active_selection_changed is not None,
        }


def _coerce_addon_spec(candidate: Any, source_name: str) -> AddonSpec:
    if isinstance(candidate, AddonSpec):
        return candidate
    if callable(candidate):
        produced = candidate()
        if isinstance(produced, AddonSpec):
            return produced
    raise ValueError(
        f"{source_name} did not expose a valid add-on contract. "
        "Expected `addon`, `ADDON`, or `get_addon()` producing an AddonSpec."
    )


def _load_addon_spec_from_module(module: ModuleType) -> AddonSpec:
    module_name = getattr(module, "__name__", "<unknown module>")
    if hasattr(module, "addon"):
        return _coerce_addon_spec(getattr(module, "addon"), f"{module_name}.addon")
    if hasattr(module, "ADDON"):
        return _coerce_addon_spec(getattr(module, "ADDON"), f"{module_name}.ADDON")
    if hasattr(module, "get_addon"):
        return _coerce_addon_spec(getattr(module, "get_addon"), f"{module_name}.get_addon")
    raise ValueError(
        f"{module_name} does not expose a valid add-on contract. Expected `addon`, `ADDON`, or `get_addon()`."
    )


def _load_addon_lifecycle_from_module(module: ModuleType) -> AddonLifecycleSpec | None:
    lifecycle = None
    if hasattr(module, "lifecycle"):
        lifecycle = getattr(module, "lifecycle")
    elif hasattr(module, "LIFECYCLE"):
        lifecycle = getattr(module, "LIFECYCLE")

    if isinstance(lifecycle, AddonLifecycleSpec):
        return lifecycle

    on_enable = getattr(module, "on_enable", None)
    on_disable = getattr(module, "on_disable", None)
    on_context_action = getattr(module, "on_context_action", None)
    on_active_selection_changed = getattr(module, "on_active_selection_changed", None)
    if (
        lifecycle is None
        and on_enable is None
        and on_disable is None
        and on_context_action is None
        and on_active_selection_changed is None
    ):
        return None

    if lifecycle is not None and not isinstance(lifecycle, AddonLifecycleSpec):
        raise ValueError(f"{getattr(module, '__name__', '<unknown module>')} lifecycle must be an AddonLifecycleSpec.")

    if lifecycle is not None:
        return lifecycle
    return AddonLifecycleSpec(
        on_enable=on_enable,
        on_disable=on_disable,
        on_context_action=on_context_action,
        on_active_selection_changed=on_active_selection_changed,
    )


def _lifecycle_from_callable(loaded: Any) -> AddonLifecycleSpec | None:
    """Recover lifecycle hooks from the module that defines a callable entry point.

    Callable entry points (``package:get_addon``) hand back only the callable, so
    the lifecycle hooks defined alongside it in its module would otherwise be lost.
    Mirror ``register_module`` by loading them from the callable's defining module.
    Returns ``None`` when the module cannot be resolved so discovery keeps working.
    """
    import sys

    module_name = getattr(loaded, "__module__", None)
    if not module_name:
        return None
    module = sys.modules.get(module_name)
    if module is None:
        try:
            module = import_module(module_name)
        except Exception:
            return None
    return _load_addon_lifecycle_from_module(module)


@dataclass(frozen=True)
class AddonSpec:
    name: str
    package: str | None = None
    version: str | None = None
    requires_molsysviewer: str | None = None
    description: str | None = None
    workspaces: tuple[AddonWorkspaceSpec, ...] = field(default_factory=tuple)
    panels: tuple[AddonPanelSpec, ...] = field(default_factory=tuple)
    context_actions: tuple[AddonContextActionSpec, ...] = field(default_factory=tuple)
    addon_sections: tuple[AddonSectionSpec, ...] = field(default_factory=tuple)
    workbench_sections_field: tuple[AddonSectionSpec, ...] = field(
        default_factory=tuple, repr=False, metadata={"alias": "workbench_sections"}
    )
    shape_providers: tuple[AddonShapeProviderSpec, ...] = field(default_factory=tuple)
    style_helpers: tuple[AddonStyleHelperSpec, ...] = field(default_factory=tuple)
    export_helpers: tuple[AddonExportHelperSpec, ...] = field(default_factory=tuple)
    tool_modes: tuple[AddonToolModeSpec, ...] = field(default_factory=tuple)
    # Optional factory producing the add-on's per-view public state namespace,
    # accessible as ``view.addons.<addon_name>``. Receives the view; should return
    # an object with the add-on's public attributes (e.g. topography).
    state_factory: Any = None
    # Opt-in codec for validated, portable data. The runtime namespace stays ephemeral.
    project_codec: Any = None
    meta: dict[str, Any] = field(default_factory=dict)

    def __init__(
        self,
        name: str,
        package: str | None = None,
        version: str | None = None,
        requires_molsysviewer: str | None = None,
        description: str | None = None,
        workspaces: tuple[AddonWorkspaceSpec, ...] = (),
        panels: tuple[AddonPanelSpec, ...] = (),
        context_actions: tuple[AddonContextActionSpec, ...] = (),
        addon_sections: tuple[AddonSectionSpec, ...] = (),
        workbench_sections: tuple[AddonSectionSpec, ...] = (),
        shape_providers: tuple[AddonShapeProviderSpec, ...] = (),
        style_helpers: tuple[AddonStyleHelperSpec, ...] = (),
        export_helpers: tuple[AddonExportHelperSpec, ...] = (),
        tool_modes: tuple[AddonToolModeSpec, ...] = (),
        state_factory: Any = None,
        meta: dict[str, Any] | None = None,
        project_codec: Any = None,
    ) -> None:
        object.__setattr__(self, "name", name)
        object.__setattr__(self, "package", package)
        object.__setattr__(self, "version", version)
        object.__setattr__(self, "requires_molsysviewer", requires_molsysviewer)
        object.__setattr__(self, "description", description)
        object.__setattr__(self, "workspaces", workspaces)
        object.__setattr__(self, "panels", panels)
        object.__setattr__(self, "context_actions", context_actions)
        object.__setattr__(self, "addon_sections", addon_sections)
        object.__setattr__(self, "workbench_sections_field", workbench_sections)
        object.__setattr__(self, "shape_providers", shape_providers)
        object.__setattr__(self, "style_helpers", style_helpers)
        object.__setattr__(self, "export_helpers", export_helpers)
        object.__setattr__(self, "tool_modes", tool_modes)
        object.__setattr__(self, "state_factory", state_factory)
        object.__setattr__(self, "project_codec", project_codec)
        object.__setattr__(self, "meta", meta or {})
        self.__post_init__()

    @property
    def workbench_sections(self) -> tuple[AddonSectionSpec, ...]:
        return self.addon_sections

    def __post_init__(self) -> None:
        object.__setattr__(self, "name", _ensure_non_empty_text(self.name, "AddonSpec.name"))
        codec = self.project_codec
        if codec is not None and (
            type(getattr(codec, "version", None)) is not int
            or codec.version < 1
            or not callable(getattr(codec, "dump", None))
            or not callable(getattr(codec, "restore", None))
        ):
            raise ValueError("A project codec requires a positive version and dump and restore methods.")
        if self.package is not None:
            object.__setattr__(self, "package", _ensure_non_empty_text(self.package, "AddonSpec.package"))
        if self.version is not None:
            object.__setattr__(self, "version", _ensure_non_empty_text(self.version, "AddonSpec.version"))
        if self.requires_molsysviewer is not None:
            requirement = _ensure_non_empty_text(self.requires_molsysviewer, "AddonSpec.requires_molsysviewer")
            try:
                SpecifierSet(requirement)
            except InvalidSpecifier as exc:
                raise ValueError(
                    f"AddonSpec.requires_molsysviewer is not a valid version specifier: {requirement!r}."
                ) from exc
            object.__setattr__(self, "requires_molsysviewer", requirement)
        if self.description is not None:
            object.__setattr__(self, "description", self.description.strip())
        object.__setattr__(self, "workspaces", tuple(self.workspaces))
        object.__setattr__(self, "panels", tuple(self.panels))
        object.__setattr__(self, "context_actions", tuple(self.context_actions))

        sections = self.addon_sections
        if len(self.workbench_sections_field) > 0 and len(sections) == 0:
            sections = self.workbench_sections_field
        object.__setattr__(self, "addon_sections", tuple(sections))

        object.__setattr__(self, "shape_providers", tuple(self.shape_providers))
        object.__setattr__(self, "style_helpers", tuple(self.style_helpers))
        object.__setattr__(self, "export_helpers", tuple(self.export_helpers))
        object.__setattr__(self, "tool_modes", tuple(self.tool_modes))
        object.__setattr__(self, "meta", _normalize_meta(self.meta))
        _validate_unique_ids(self.workspaces, "AddonSpec.workspaces")
        _validate_unique_ids(self.panels, "AddonSpec.panels")
        _validate_unique_ids(self.context_actions, "AddonSpec.context_actions")
        _validate_unique_ids(self.addon_sections, "AddonSpec.addon_sections")
        _validate_unique_ids(self.shape_providers, "AddonSpec.shape_providers")
        _validate_unique_ids(self.style_helpers, "AddonSpec.style_helpers")
        _validate_unique_ids(self.export_helpers, "AddonSpec.export_helpers")
        _validate_unique_ids(self.tool_modes, "AddonSpec.tool_modes")

    @signal()
    @digest()
    def info(self, *, skip_digestion: bool = False) -> dict[str, Any]:
        return {
            "name": self.name,
            "package": self.package,
            "version": self.version,
            "requires_molsysviewer": self.requires_molsysviewer,
            "description": self.description,
            "workspaces": [item.info() for item in self.workspaces],
            "panels": [item.info() for item in self.panels],
            "context_actions": [item.info() for item in self.context_actions],
            "addon_sections": [item.info() for item in self.addon_sections],
            "shape_providers": [item.info() for item in self.shape_providers],
            "style_helpers": [item.info() for item in self.style_helpers],
            "export_helpers": [item.info() for item in self.export_helpers],
            "tool_modes": [item.info() for item in self.tool_modes],
            "meta": dict(self.meta),
        }


class _AddonAggregationMixin:
    def _iter_effective_addons(self) -> list[tuple[str, AddonSpec]]:
        raise NotImplementedError

    def _aggregate(self, attr: str) -> list[dict[str, Any]]:
        records: list[dict[str, Any]] = []
        for addon_name, addon in self._iter_effective_addons():
            for item in getattr(addon, attr):
                record = item.info()
                record["addon"] = addon_name
                records.append(record)
        records.sort(key=lambda item: (int(item.get("order", 0)), str(item.get("addon", "")), str(item.get("id", ""))))
        return records

    @signal(tags=["addon", "panel"])
    @digest()
    def workspace_specs(self, skip_digestion: bool = False) -> list[dict[str, Any]]:
        return self._aggregate("workspaces")

    @signal(tags=["addon", "panel"])
    @digest()
    def panel_specs(self, skip_digestion: bool = False) -> list[dict[str, Any]]:
        return self._aggregate("panels")

    @signal(tags=["addon", "context"])
    @digest()
    def context_action_specs(self, skip_digestion: bool = False) -> list[dict[str, Any]]:
        return self._aggregate("context_actions")

    @signal(tags=["addon", "addons"])
    @digest()
    def addon_section_specs(self, skip_digestion: bool = False) -> list[dict[str, Any]]:
        return self._aggregate("addon_sections")

    @signal(tags=["addon", "shape"])
    @digest()
    def shape_provider_specs(self, skip_digestion: bool = False) -> list[dict[str, Any]]:
        return self._aggregate("shape_providers")

    @signal(tags=["addon", "style"])
    @digest()
    def style_helper_specs(self, skip_digestion: bool = False) -> list[dict[str, Any]]:
        return self._aggregate("style_helpers")

    @signal(tags=["addon", "export"])
    @digest()
    def export_helper_specs(self, skip_digestion: bool = False) -> list[dict[str, Any]]:
        return self._aggregate("export_helpers")

    @signal(tags=["addon", "tool"])
    @digest()
    def tool_mode_specs(self, skip_digestion: bool = False) -> list[dict[str, Any]]:
        return self._aggregate("tool_modes")


class GlobalAddonsRegistry(_AddonAggregationMixin):
    """Host-level add-on registry shared by all MolSysViewer views."""

    def __init__(self) -> None:
        self._registry: dict[str, AddonSpec] = {}
        self._enabled: set[str] = set()
        self._provider_sources: dict[str, str] = {}
        self._lifecycles: dict[str, AddonLifecycleSpec] = {}
        self._discovery_failures: dict[str, dict[str, str]] = {}
        self._project_enabled_defaults: set[str] = set()
        self._project_disabled_defaults: set[str] = set()
        self._automatic_discovery_done = False
        self._discovery_in_progress = False
        self._deferred_sources: dict[str, tuple[str, str | None, Any | None]] = {}

    def _ensure_discovered(self) -> None:
        """Discover on registry/view use; retry only providers deferred by import."""
        if self._discovery_in_progress:
            return
        if not self._automatic_discovery_done:
            self.discover(include_known_modules=True, skip_digestion=True)
            self._automatic_discovery_done = True
        elif self._deferred_sources:
            self._discover_sources(list(self._deferred_sources.values()))

    def _iter_effective_addons(self) -> list[tuple[str, AddonSpec]]:
        return [(name, self._registry[name]) for name in self.enabled(skip_digestion=True)]

    def _validate_addon_registration(self, addon: AddonSpec) -> None:
        existing = self._registry.get(addon.name)
        if existing is not None and existing is not addon:
            raise ValueError(f"Add-on namespace {addon.name!r} is already registered.")

        requirement = addon.requires_molsysviewer
        if requirement is not None:
            specifier = SpecifierSet(requirement)
            current = Version(MOLSYSVIEWER_VERSION)
            if current not in specifier:
                raise ValueError(
                    f"Add-on {addon.name!r} requires MolSysViewer {requirement}, "
                    f"but the installed version is {MOLSYSVIEWER_VERSION}."
                )

        existing_workspace_ids = {
            workspace.id: name
            for name, registered in self._registry.items()
            for workspace in registered.workspaces
            if name != addon.name
        }
        for workspace in addon.workspaces:
            owner = existing_workspace_ids.get(workspace.id)
            if owner is not None:
                raise ValueError(
                    f"Add-on workspace id {workspace.id!r} from {addon.name!r} is already registered by {owner!r}."
                )

    @signal(tags=["addon"])
    @digest()
    def register(
        self,
        addon: AddonSpec,
        *,
        lifecycle: AddonLifecycleSpec | None = None,
        skip_digestion: bool = False,
    ) -> AddonSpec:
        if not isinstance(addon, AddonSpec):
            raise ValueError("addons.register(...) requires an AddonSpec instance.")
        self._validate_addon_registration(addon)
        self._registry[addon.name] = addon
        if addon.name in self._project_disabled_defaults:
            self._enabled.discard(addon.name)
        else:
            self._enabled.add(addon.name)
        if addon.name in self._project_enabled_defaults:
            self._enabled.add(addon.name)
        if lifecycle is not None:
            if not isinstance(lifecycle, AddonLifecycleSpec):
                raise ValueError("addons.register(..., lifecycle=...) requires an AddonLifecycleSpec instance.")
            self._lifecycles[addon.name] = lifecycle
        else:
            self._lifecycles.pop(addon.name, None)
        return addon

    @signal(tags=["addon"])
    @digest()
    def register_module(self, module: str | ModuleType, *, skip_digestion: bool = False) -> AddonSpec:
        module_name = module if isinstance(module, str) else module.__name__
        if module_name.split(".", 1)[0] == "molsysviewer_molsysmt" and module_name != _MOLSYSMT_TOOLS:
            raise ValueError(
                "The legacy MolSysMT addon has been retired. The redesigned integration is molsysviewer_molsysmt.tools."
            )
        imported = import_module(module) if isinstance(module, str) else module
        if module_name == _MOLSYSMT_TOOLS:
            _check_molsysmt_tools_form()
        addon = self.register(
            _load_addon_spec_from_module(imported),
            lifecycle=_load_addon_lifecycle_from_module(imported),
        )
        self._provider_sources[addon.name] = imported.__name__
        return addon

    def _record_discovery_failure(self, source: str, exc: Exception) -> None:
        self._discovery_failures[source] = {
            "source": source,
            "reason": str(exc),
            "traceback": traceback.format_exc(),
        }
        emit_from_catalog(
            CATALOG["addon_load_failed"],
            package_root=PACKAGE_ROOT,
            meta=META,
            extra={"module": source, "reason": str(exc)},
        )

    @signal(tags=["addon"])
    @digest()
    def discover(
        self,
        modules: tuple[str, ...] | list[str] | None = None,
        *,
        include_known_modules: bool = False,
        skip_digestion: bool = False,
    ) -> list[AddonSpec]:
        sources: list[tuple[str, str | None, Any | None]] = []
        if modules is None:
            seen: set[str] = set()
            for entry_point in _addon_entry_points():
                source = getattr(entry_point, "name", None) or getattr(entry_point, "value", "<entry point>")
                module_name = _entry_point_module_name(entry_point)
                # Older MolSysMT distributions still advertise this entry point.
                # Skip it before loading so legacy initialization has no side effects.
                if module_name != _MOLSYSMT_TOOLS and (
                    (module_name or "").split(".", 1)[0] == "molsysviewer_molsysmt"
                    or str(source).casefold() == "molsysmt"
                ):
                    continue
                key = f"entry-point:{source}"
                if key in seen:
                    continue
                seen.add(key)
                sources.append((key, module_name, entry_point))
            if include_known_modules:
                for module_name in KNOWN_ADDON_MODULES:
                    if module_name in seen:
                        continue
                    seen.add(module_name)
                    sources.append((module_name, module_name, None))
        else:
            sources = [(str(module_name), str(module_name), None) for module_name in modules]

        return self._discover_sources(sources)

    def _discover_sources(self, sources: list[tuple[str, str | None, Any | None]]) -> list[AddonSpec]:
        if self._discovery_in_progress:
            return []
        self._discovery_in_progress = True
        try:
            return self._load_discovery_sources(sources)
        finally:
            self._discovery_in_progress = False

    def _addon_from_source(self, target: str | None) -> AddonSpec | None:
        return next(
            (self._registry[name] for name, registered in self._provider_sources.items() if registered == target), None
        )

    def _load_discovery_sources(self, sources: list[tuple[str, str | None, Any | None]]) -> list[AddonSpec]:
        discovered: list[AddonSpec] = []

        import sys

        for source, module_name, entry_point in sources:
            # Include the attribute in callable entry-point identities so that
            # two different factories from the same module can still conflict.
            target = getattr(entry_point, "value", module_name)
            existing = self._addon_from_source(target)
            if existing is not None:
                self._deferred_sources.pop(source, None)
                self._discovery_failures.pop(source, None)
                discovered.append(existing)
                continue
            imported_mod = sys.modules.get(module_name) if module_name is not None else None
            if getattr(getattr(imported_mod, "__spec__", None), "_initializing", False):
                # Preserve the exact entry point, including a callable attribute.
                # An incomplete declaration is not an invalid addon contract.
                self._deferred_sources[source] = (source, module_name, entry_point)
                continue
            self._deferred_sources.pop(source, None)
            try:
                if entry_point is None and module_name is not None and not _addon_module_available(module_name):
                    self._discovery_failures.pop(source, None)
                    continue
                if entry_point is not None and hasattr(entry_point, "load"):
                    loaded = entry_point.load()
                    if isinstance(loaded, ModuleType):
                        addon = self._addon_from_source(loaded.__name__) or self.register_module(loaded)
                    else:
                        if module_name == _MOLSYSMT_TOOLS:
                            _check_molsysmt_tools_form()
                        addon = self.register(
                            _coerce_addon_spec(loaded, source),
                            lifecycle=_lifecycle_from_callable(loaded),
                        )
                        if module_name is not None:
                            self._provider_sources[addon.name] = target
                else:
                    addon = self.register_module(module_name or source)
            except Exception as exc:
                self._record_discovery_failure(source, exc)
                continue
            self._discovery_failures.pop(source, None)
            discovered.append(addon)
        return discovered

    @signal(tags=["addon"])
    @digest()
    def unregister(self, name: str, skip_digestion: bool = False) -> None:
        self._registry.pop(name, None)
        self._enabled.discard(name)
        self._provider_sources.pop(name, None)
        self._lifecycles.pop(name, None)

    @signal(tags=["addon"])
    @digest()
    def contains(self, name: str, skip_digestion: bool = False) -> bool:
        return name in self._registry

    @signal(tags=["addon"])
    @digest()
    def get(self, name: str, skip_digestion: bool = False) -> AddonSpec | None:
        return self._registry.get(name)

    @signal(tags=["addon"])
    @digest()
    def names(self, skip_digestion: bool = False) -> list[str]:
        return sorted(self._registry.keys())

    @signal(tags=["addon"])
    @digest()
    def count(self, skip_digestion: bool = False) -> int:
        return len(self._registry)

    @signal(tags=["addon"])
    @digest()
    def clear(self, skip_digestion: bool = False) -> None:
        self._registry.clear()
        self._enabled.clear()
        self._provider_sources.clear()
        self._lifecycles.clear()
        self._discovery_failures.clear()
        self._project_enabled_defaults.clear()
        self._project_disabled_defaults.clear()
        # An explicit clear must remain empty until explicit discovery or
        # registration. Registry reads/view construction must not restore it.
        self._automatic_discovery_done = True
        self._deferred_sources.clear()

    @signal(tags=["addon"])
    @digest()
    def records(self, skip_digestion: bool = False) -> list[dict[str, Any]]:
        records: list[dict[str, Any]] = []
        enabled = set(self.enabled(skip_digestion=True))
        for name in self.names(skip_digestion=True):
            record = self._registry[name].info()
            record["enabled"] = name in enabled
            record["project_default_enabled"] = name in self._project_enabled_defaults
            record["project_default_disabled"] = name in self._project_disabled_defaults
            record["module"] = self.module_for(name, skip_digestion=True)
            lifecycle = self._lifecycles.get(name)
            record["lifecycle"] = (
                lifecycle.info()
                if lifecycle is not None
                else {
                    "has_on_enable": False,
                    "has_on_disable": False,
                    "has_on_context_action": False,
                    "has_on_active_selection_changed": False,
                }
            )
            records.append(record)
        return records

    @signal(tags=["addon"])
    @digest()
    def available(self, skip_digestion: bool = False) -> list[str]:
        return self.names(skip_digestion=True)

    @signal(tags=["addon"])
    @digest()
    def known_modules(self, skip_digestion: bool = False) -> list[str]:
        return list(KNOWN_ADDON_MODULES)

    @signal(tags=["addon"])
    @digest()
    def discovery_failures(self, skip_digestion: bool = False) -> list[dict[str, str]]:
        return [dict(item) for _, item in sorted(self._discovery_failures.items())]

    @signal(tags=["addon"])
    @digest()
    def module_for(self, name: str, skip_digestion: bool = False) -> str | None:
        source = self._provider_sources.get(name)
        return source.split(":", 1)[0].strip() if source else None

    @signal(tags=["addon"])
    @digest()
    def lifecycle_for(self, name: str, skip_digestion: bool = False) -> AddonLifecycleSpec | None:
        return self._lifecycles.get(name)

    @signal(tags=["addon", "config"])
    @digest()
    def project_enabled_defaults(self, skip_digestion: bool = False) -> list[str]:
        return sorted(self._project_enabled_defaults)

    @signal(tags=["addon", "config"])
    @digest()
    def project_disabled_defaults(self, skip_digestion: bool = False) -> list[str]:
        return sorted(self._project_disabled_defaults)

    @signal(tags=["addon"])
    @digest()
    def enabled(self, skip_digestion: bool = False) -> list[str]:
        return sorted(name for name in self._enabled if name in self._registry)

    @signal(tags=["addon"])
    @digest()
    def disabled(self, skip_digestion: bool = False) -> list[str]:
        enabled = set(self.enabled(skip_digestion=True))
        return [name for name in self.names(skip_digestion=True) if name not in enabled]

    @signal(tags=["addon"])
    @digest()
    def is_enabled(self, name: str, skip_digestion: bool = False) -> bool:
        return name in self._enabled and name in self._registry

    @signal(tags=["addon"])
    @digest()
    def enable(self, name: str, skip_digestion: bool = False) -> None:
        if name not in self._registry:
            raise ValueError(f"No add-on named {name!r} is registered.")
        self._enabled.add(name)

    @signal(tags=["addon"])
    @digest()
    def disable(self, name: str, skip_digestion: bool = False) -> None:
        if name not in self._registry:
            raise ValueError(f"No add-on named {name!r} is registered.")
        self._enabled.discard(name)

    @signal(tags=["addon", "config"])
    @digest()
    def load_project_config(self, path: str, skip_digestion: bool = False) -> dict[str, Any]:
        config = load_project_config(path, skip_digestion=True)
        enabled_defaults = set(config.get("addons_enabled") or [])
        disabled_defaults = set(config.get("addons_disabled") or [])
        overlap = enabled_defaults.intersection(disabled_defaults)
        if overlap:
            raise ValueError("Project add-on defaults must not overlap: " + ", ".join(sorted(overlap)))
        self._project_enabled_defaults = enabled_defaults
        self._project_disabled_defaults = disabled_defaults
        for name in list(self._registry.keys()):
            if name in self._project_disabled_defaults:
                self._enabled.discard(name)
            else:
                self._enabled.add(name)
            if name in self._project_enabled_defaults:
                self._enabled.add(name)
        return {
            "path": config.get("path"),
            "addons_enabled": sorted(enabled_defaults),
            "addons_disabled": sorted(disabled_defaults),
        }


class _AddonsManagerProxy:
    """Public surface for add-on **management** on a view, accessible as
    ``view.addons.manager``. Per-add-on state namespaces live directly under
    ``view.addons.<addon_name>``; this proxy keeps enable/disable/records/...
    discoverable without cluttering ``dir(view.addons)``.

    All calls are forwarded to the underlying ``ViewAddonsManager``; existing
    code that does ``view.addons.enable(...)`` keeps working.
    """

    def __init__(self, manager: "ViewAddonsManager") -> None:
        object.__setattr__(self, "_manager", manager)

    def __getattr__(self, name: str) -> Any:
        return getattr(self._manager, name)

    @property
    def system_edits(self):
        """Generic scientific-edit coordination shared by this view's addons."""
        return self._manager._view._system_edits

    @property
    def presentations(self):
        """Prepare/recover independent Views using the current host's transport."""
        view = self._manager._view
        if view._presentations is None:
            from .presentations import ViewPresentations

            view._presentations = ViewPresentations(view)
        return view._presentations

    @property
    def result_plots(self):
        """Own live floating plots that select independent add-on results."""
        return self._manager._view._result_plots

    @property
    def point_placement(self):
        """Select a molecular position on an explicit plane in a live canvas."""
        return self._manager._view._point_placement

    @signal(tags=["addon", "callback"])
    @digest()
    def post_to_owner(self, callback, *, skip_digestion: bool = False) -> bool:
        """Queue a synchronous callback on this View's host loop (experimental).

        The callback takes no arguments and is always queued, including on the
        owner thread. A worker may call this while an edit owns the scene lock.
        ``True`` means queued. Closing the View retires pending callbacks, and
        a post to a closed View returns ``False``. An open View without a host
        that can dispatch callbacks raises ``RuntimeError``.

        Add-ons own worker execution, error handling and checking whether a
        result still belongs to the current molecular input before applying it.
        Open an attribution scope inside the callback when needed.
        """
        if not callable(callback):
            raise TypeError("An owner-loop callback must be callable.")
        view = self._manager._view
        if view.closed:
            return False
        owner = view._notebook_callbacks if view._notebook_callbacks is not None else view._widget
        post = getattr(owner, "_post_to_owner", None)
        if not callable(post):
            raise RuntimeError("This View's transport has no owner-loop callback support.")

        def deliver():
            if view.closed:
                return
            try:
                callback()
            except Exception as error:
                emit_suppressed_exception("ViewAddonsManager.post_to_owner", error)

        # A completion is a new operation on the owner. Worker context may
        # contain a now-expired edit exemption or an attribution scope.
        context = Context()
        try:
            return post(lambda: context.run(deliver))
        except RuntimeError:
            if view.closed:
                return False
            raise

    def __dir__(self) -> list[str]:
        # Show the management surface defined on the manager class; per-add-on
        # namespaces (resolved via __getattr__) are intentionally not listed here.
        return sorted(
            {
                "system_edits",
                "presentations",
                "result_plots",
                "point_placement",
                "post_to_owner",
                *(a for a in dir(type(self._manager)) if not a.startswith("_")),
            }
        )


class ViewAddonsManager(_AddonAggregationMixin):
    """View-local add-on projection derived from the host registry."""

    def __init__(self, view: Any, host_registry: GlobalAddonsRegistry) -> None:
        host_registry._ensure_discovered()
        self._view = view
        self._host = host_registry
        self._enabled_overrides: set[str] = set()
        self._disabled_overrides: set[str] = set()
        self._active_runtime: set[str] = set()
        self._lifecycle_failures: dict[str, dict[str, str]] = {}
        self._notify_view_runtime = False
        # Per-view per-addon public state namespaces (lazy, accessed as
        # ``view.addons.<addon_name>``). Created via the add-on's ``state_factory``
        # the first time the namespace is accessed, falling back to an empty
        # ``types.SimpleNamespace`` when no factory is declared.
        self._states: dict[str, Any] = {}
        self._panel_states: dict[str, dict[str, Any]] = {}
        self._panel_revisions: dict[str, int] = {}
        self._panel_state_lock = RLock()
        self._sync_runtime()

    def _panel_state_snapshot(self, name: str) -> dict[str, Any]:
        with self._panel_state_lock:
            return {
                "revision": self._panel_revisions.get(name, 0),
                "values": deepcopy(self._panel_states.get(name, {})),
            }

    def _project_panel_states(self, widget) -> None:
        if hasattr(widget, "addon_states"):
            with self._panel_state_lock:
                # Preserve the existing read path for consumers of the widget.
                widget.addon_states = deepcopy(self._panel_states)

    def _update_panel_state(self, name: str, updates: dict[str, Any]) -> None:
        if not updates:
            return
        with self._panel_state_lock:
            self._panel_states.setdefault(name, {}).update(deepcopy(updates))
            self._panel_revisions[name] = self._panel_revisions.get(name, 0) + 1
            snapshot = self._panel_state_snapshot(name)
        view = self._view
        self._project_panel_states(view._widget)
        for addon, _, panel in tuple(view._active_panel_widgets.values()):
            if addon == name:
                panel.send({"type": "shared_state", "mount_id": panel._mount_id, **snapshot})

    def __getattr__(self, name: str) -> Any:
        # __getattr__ runs only when normal lookup fails -> safe for explicit
        # methods/fields. Skip private/dunder names to avoid catching internal
        # probes by pickle / copy / dataclass / repr.
        if name.startswith("_"):
            raise AttributeError(name)
        host = self.__dict__.get("_host")
        if host is None or not host.contains(name, skip_digestion=True):
            raise AttributeError(name)
        states = self.__dict__["_states"]
        if name not in states:
            addon = host.get(name, skip_digestion=True)
            factory = getattr(addon, "state_factory", None) if addon is not None else None
            if callable(factory):
                try:
                    states[name] = factory(self._view)
                except Exception as exc:
                    self._record_lifecycle_failure(name, "state_factory", exc)
                    raise
                self._lifecycle_failures.pop(f"lifecycle:{name}.state_factory", None)
            else:
                import types as _types

                states[name] = _types.SimpleNamespace()
        return states[name]

    @property
    def manager(self) -> _AddonsManagerProxy:
        """Public entry point for add-on **management** (enable/disable/records/
        lifecycle/...). See ``view.addons.manager``. The methods are still
        directly callable on ``view.addons`` for backward compatibility; this
        property exists so that ``dir(view.addons)`` stays focused on registered
        add-on namespaces and `manager`."""
        cached = self.__dict__.get("_manager_proxy")
        if cached is None:
            cached = _AddonsManagerProxy(self)
            self.__dict__["_manager_proxy"] = cached
        return cached

    def __dir__(self) -> list[str]:
        # Top-level ``dir(view.addons)`` is the user-facing surface: list only the
        # registered add-on namespaces plus ``manager``. The management methods
        # remain callable on ``view.addons`` for backward compatibility, but are
        # not advertised here -- they are listed under ``dir(view.addons.manager)``.
        names: set[str] = {"manager"}
        host = self.__dict__.get("_host")
        if host is not None:
            try:
                names.update(host.available(skip_digestion=True))
            except Exception:
                pass
        return sorted(names)

    @signal()
    @digest()
    def bind_runtime(self, *, skip_digestion: bool = False) -> None:
        self._notify_view_runtime = True
        self._notify_runtime_summary()

    def _close_runtime(self) -> None:
        """Deactivate every add-on bound to a closing view."""
        for name in sorted(self._active_runtime):
            self._deactivate_addon(name)
        self._notify_view_runtime = False

    def _effective_enabled(self) -> list[str]:
        names = []
        for name in self._host.available(skip_digestion=True):
            if name in self._disabled_overrides:
                continue
            if name in self._enabled_overrides or self._host.is_enabled(name, skip_digestion=True):
                names.append(name)
        return sorted(names)

    def _iter_effective_addons(self) -> list[tuple[str, AddonSpec]]:
        return [
            (name, addon)
            for name in self._effective_enabled()
            if (addon := self._host.get(name, skip_digestion=True)) is not None
        ]

    def _record_lifecycle_failure(self, name: str, hook: str, exc: Exception, *, notify: bool = True) -> None:
        source = f"lifecycle:{name}.{hook}"
        self._lifecycle_failures[source] = {
            "kind": "lifecycle",
            "source": source,
            "reason": str(exc),
            "traceback": traceback.format_exc(),
        }
        emit_from_catalog(
            CATALOG["addon_lifecycle_failed"],
            package_root=PACKAGE_ROOT,
            meta=META,
            extra={"addon": name, "hook": hook, "reason": str(exc)},
        )
        if notify:
            self._notify_runtime_summary()

    def _activate_addon(self, name: str) -> None:
        if name in self._active_runtime:
            return
        lifecycle = self._host.lifecycle_for(name, skip_digestion=True)
        if lifecycle is not None and lifecycle.on_enable is not None:
            try:
                lifecycle.on_enable(self._view)
            except Exception as exc:
                self._enabled_overrides.discard(name)
                self._disabled_overrides.add(name)
                self._record_lifecycle_failure(name, "on_enable", exc, notify=False)
                return
        self._lifecycle_failures.pop(f"lifecycle:{name}.on_enable", None)
        self._active_runtime.add(name)

    def _deactivate_addon(self, name: str) -> None:
        if name not in self._active_runtime:
            return
        close_panels = getattr(self._view, "_close_panels_for_addon", None)
        if callable(close_panels):
            close_panels(name)
        lifecycle = self._host.lifecycle_for(name, skip_digestion=True)
        if lifecycle is not None and lifecycle.on_disable is not None:
            try:
                lifecycle.on_disable(self._view)
            except Exception as exc:
                self._record_lifecycle_failure(name, "on_disable", exc, notify=False)
        self._active_runtime.discard(name)
        try:
            self._view._result_plots._close_addon(name)
        finally:
            self._view._point_placement._close_addon(name)

    def _sync_runtime(self) -> None:
        desired = set(self._effective_enabled())
        active = set(self._active_runtime)
        for name in sorted(active - desired):
            self._deactivate_addon(name)
        for name in sorted(desired - active):
            self._activate_addon(name)
        self._notify_runtime_summary()

    def _notify_runtime_summary(self) -> None:
        if not self._notify_view_runtime:
            return
        sync = getattr(self._view, "_sync_addons_runtime", None)
        if callable(sync):
            sync()

    @signal(tags=["addon"])
    @digest()
    def available(self, skip_digestion: bool = False) -> list[str]:
        return self._host.available(skip_digestion=True)

    @signal(tags=["addon"])
    @digest()
    def enabled(self, skip_digestion: bool = False) -> list[str]:
        return self._effective_enabled()

    @signal(tags=["addon"])
    @digest()
    def disabled(self, skip_digestion: bool = False) -> list[str]:
        enabled = set(self.enabled(skip_digestion=True))
        return [name for name in self.available(skip_digestion=True) if name not in enabled]

    @signal(tags=["addon"])
    @digest()
    def is_enabled(self, name: str, skip_digestion: bool = False) -> bool:
        return name in set(self.enabled(skip_digestion=True))

    @signal(tags=["addon"])
    @digest()
    def enable(self, name: str, skip_digestion: bool = False) -> None:
        if not self._host.contains(name, skip_digestion=True):
            raise ValueError(f"No add-on named {name!r} is registered in molsysviewer.addons.")
        self._disabled_overrides.discard(name)
        self._enabled_overrides.add(name)
        self._sync_runtime()

    @signal(tags=["addon"])
    @digest()
    def disable(self, name: str, skip_digestion: bool = False) -> None:
        if not self._host.contains(name, skip_digestion=True):
            raise ValueError(f"No add-on named {name!r} is registered in molsysviewer.addons.")
        self._enabled_overrides.discard(name)
        self._disabled_overrides.add(name)
        self._sync_runtime()

    @signal(tags=["addon"])
    @digest()
    def reset(self, skip_digestion: bool = False) -> None:
        self._enabled_overrides.clear()
        self._disabled_overrides.clear()
        self._sync_runtime()

    @signal(tags=["addon"])
    @digest()
    def records(self, skip_digestion: bool = False) -> list[dict[str, Any]]:
        enabled = set(self.enabled(skip_digestion=True))
        records: list[dict[str, Any]] = []
        for name in self.available(skip_digestion=True):
            addon = self._host.get(name, skip_digestion=True)
            if addon is None:
                continue
            record = addon.info()
            record["enabled"] = name in enabled
            record["module"] = self._host.module_for(name, skip_digestion=True)
            lifecycle = self._host.lifecycle_for(name, skip_digestion=True)
            record["lifecycle"] = (
                lifecycle.info()
                if lifecycle is not None
                else {
                    "has_on_enable": False,
                    "has_on_disable": False,
                    "has_on_context_action": False,
                    "has_on_active_selection_changed": False,
                }
            )
            records.append(record)
        return records

    @signal(tags=["addon"])
    @digest()
    def discovery_failures(self, skip_digestion: bool = False) -> list[dict[str, str]]:
        return self._host.discovery_failures(skip_digestion=True)

    @signal(tags=["addon"])
    @digest()
    def lifecycle_failures(self, skip_digestion: bool = False) -> list[dict[str, str]]:
        return [dict(item) for _, item in sorted(self._lifecycle_failures.items())]

    @signal(tags=["addon", "context"])
    @digest()
    def handle_context_action(
        self,
        addon: str,
        action_id: str,
        payload: dict[str, Any],
        skip_digestion: bool = False,
    ) -> bool:
        if addon not in self._effective_enabled():
            return False
        lifecycle = self._host.lifecycle_for(addon, skip_digestion=True)
        handler = lifecycle.on_context_action if lifecycle is not None else None
        if handler is None:
            return False
        try:
            handler(self._view, action_id, dict(payload))
        except Exception as exc:
            self._record_lifecycle_failure(addon, f"on_context_action:{action_id}", exc)
            return False
        self._lifecycle_failures.pop(f"lifecycle:{addon}.on_context_action:{action_id}", None)
        return True

    @signal()
    @digest()
    def build_context_items(self, selection: dict[str, Any], *, skip_digestion: bool = False) -> list[dict[str, Any]]:
        """Compute selection-driven context-menu items without sending anything.

        Split out of :meth:`refresh_context_items` so the canonical popup
        snapshot can project add-on context items: the projector must be pure
        with respect to transport, and the only builder available also pushed to
        the frontend as a side effect.

        Each enabled add-on that defines ``on_active_selection_changed`` is called
        with ``(view, selection)`` and may return a list of dynamic item dicts. The
        items are tagged with their owning add-on (so clicks route back via
        ``handle_context_action``) and sent to the canvas context menu.
        """
        items: list[dict[str, Any]] = []
        for name in self._effective_enabled():
            lifecycle = self._host.lifecycle_for(name, skip_digestion=True)
            hook = lifecycle.on_active_selection_changed if lifecycle is not None else None
            if hook is None:
                continue
            try:
                produced = hook(self._view, dict(selection)) or []
            except Exception:
                produced = []
            for entry in produced:
                if not isinstance(entry, dict) or not entry.get("id") or not entry.get("title"):
                    continue
                items.append(
                    {
                        "addon": name,
                        "id": str(entry["id"]),
                        "title": str(entry["title"]),
                        "group": entry.get("group"),
                        "order": int(entry.get("order", 0)),
                        "enabled": bool(entry.get("enabled", True)),
                        "target_kinds": list(entry.get("target_kinds", []) or []),
                        "payload": dict(entry.get("payload", {}) or {}),
                    }
                )
        return items

    @signal()
    @digest()
    def refresh_context_items(self, selection: dict[str, Any], *, skip_digestion: bool = False) -> list[dict[str, Any]]:
        """Recompute the items and push them to the frontend.

        The push model is unchanged: every active-selection change re-sends the
        current items to the canvas context menu.
        """
        items = self.build_context_items(selection)
        send = getattr(self._view, "_send", None)
        if callable(send):
            send({"op": "set_addon_context_items", "items": items})
        return items

    @signal()
    @digest()
    def resolve_panel_widget(
        self, addon_name: str, panel_id: str, *, skip_digestion: bool = False
    ) -> AddonPanelWidget | None:
        """Instantiate and return the AddonPanelWidget for a given panel, or None.

        Returns ``None`` when the add-on is not enabled, the panel does not
        exist, or the panel has no ``widget_class`` registered.  Raises
        ``ImportError`` / ``AttributeError`` if ``widget_class`` is set but
        cannot be imported.
        """
        if addon_name not in self._effective_enabled():
            return None
        addon = self._host.get(addon_name, skip_digestion=True)
        if addon is None:
            return None
        panel_spec: AddonPanelSpec | None = next((p for p in addon.panels if p.id == panel_id), None)
        if panel_spec is None or panel_spec.widget_class is None:
            return None

        dotted = panel_spec.widget_class
        module_path, _, class_name = dotted.rpartition(".")
        if not module_path:
            raise ImportError(f"AddonPanelSpec.widget_class {dotted!r} must be a fully-qualified dotted path.")
        mod = import_module(module_path)
        cls = getattr(mod, class_name)
        if not (isinstance(cls, type) and issubclass(cls, AddonPanelWidget)):
            raise TypeError(f"{dotted!r} must be a subclass of AddonPanelWidget.")
        widget = cls(view=self._view)
        widget._addon_name = addon_name
        return widget


addons = GlobalAddonsRegistry()
