from __future__ import annotations

import inspect
import json
from copy import deepcopy
from dataclasses import dataclass
from secrets import token_urlsafe
from typing import TYPE_CHECKING, Any

from smonitor import signal

from .._private.argdigest import digest
from .signals import (
    controls_signal_extra as _controls_signal_extra,
)
from .signals import (
    panel_mode_signal_extra as _panel_mode_signal_extra,
)
from .signals import (
    panel_mode_state_query_extra as _panel_mode_state_query_extra,
)
from .signals import (
    resolve_entry_callable as _resolve_entry_callable,
)
from .signals import (
    workspace_catalog_signal_extra as _workspace_catalog_signal_extra,
)
from .signals import (
    workspace_panel_signal_extra as _workspace_panel_signal_extra,
)
from .signals import (
    workspace_panels_signal_extra as _workspace_panels_signal_extra,
)
from .signals import (
    workspace_runtime_signal_extra as _workspace_runtime_signal_extra,
)
from .signals import (
    workspace_sections_signal_extra as _workspace_sections_signal_extra,
)
from .signals import (
    workspace_signal_extra as _workspace_signal_extra,
)

if TYPE_CHECKING:
    from ..addons import AddonPanelWidget


_PANEL_DRAFT_MAX_BYTES = 64 * 1024
_PANEL_SUSPEND_REASONS = {"workspace", "view-switch", "renderer-eviction"}


@dataclass
class _SuspendedPanel:
    widget: AddonPanelWidget
    mount_id: str
    reason: str
    draft: dict[str, Any] | None = None


class PanelModeMixin:
    def _request_panel_navigation(self, message: dict) -> None:
        """Keep one destination and its optional visibility override until the first live mount."""
        if not self._ready:
            pending = self._pending_panel_navigation
            if message["op"] == "set_panel_mode":
                pending["mode"] = message
            else:
                # Both workspace operations open the destination. A relative
                # panel request inherits the last requested workspace.
                destination = dict(message)
                if destination["workspace"] is None:
                    destination["workspace"] = pending.get("destination", {}).get("workspace")
                pending.clear()
                pending["destination"] = destination
        self._send(message)

    def _deliver_pending_panel_navigation(self) -> None:
        # Order these commands behind the primary's structure and add-on catalog.
        # Popup snapshots and subsequent ready events own their own navigation.
        pending = self._pending_panel_navigation
        for key, message in list(pending.items()):
            if self._runtime_router is not None:
                message = {**message, "target_endpoint_id": f"widget-host:{self._binary_session_id}"}
            self._send_widget_message(message)
            del pending[key]

    @signal(tags=["viewer", "query"], extra_factory=_panel_mode_state_query_extra)
    @digest()
    def get_panel_mode_state(self, *, pretty: bool = False, skip_digestion: bool = False) -> dict | str | None:
        """Return the last known frontend panel/workspace runtime state.

        Parameters
        ----------
        pretty
            If ``True``, return formatted JSON instead of a dict.
        """
        if self._last_panel_mode_state_event is None:
            return None
        if not pretty:
            return dict(self._last_panel_mode_state_event)
        return json.dumps(self._last_panel_mode_state_event, indent=2, sort_keys=True)

    @signal(tags=["viewer", "controls"], extra_factory=_controls_signal_extra)
    @digest()
    def set_controls_visible(
        self,
        visible: bool,
        *,
        autohide: bool | None = None,
        autohide_scope: str | None = None,
        position: list[str] | tuple[str, str] | None = None,
        position_fullscreen: list[str] | tuple[str, str] | None = None,
        skip_digestion: bool = False,
    ) -> None:
        """Show or hide canvas controls and configure their reveal area.

        With ``autohide=True``, ``autohide_scope="controls"`` reveals the buttons
        near their area (the default); ``"canvas"`` reveals them anywhere in the
        canvas. ``autohide=False`` keeps enabled controls visible. ``visible=False``
        hides them regardless of hover. Positions apply in either reveal mode.
        """
        try:
            display = self._display_settings
            display.show_controls = bool(visible)
            if autohide is not None:
                display.autohide_controls = bool(autohide)
            if autohide_scope is not None:
                display.autohide_scope = autohide_scope
            if position is not None:
                display.controls_position = list(position)
            if position_fullscreen is not None:
                display.controls_position_fullscreen = list(position_fullscreen)
        except Exception:
            pass

    @signal(tags=["viewer", "panel"], extra_factory=_panel_mode_signal_extra)
    @digest()
    def set_panel_mode(
        self,
        panel: str | None = None,
        *,
        expanded: bool = True,
        skip_digestion: bool = False,
    ) -> None:
        """Open/close the shared panel-mode surface."""
        self._request_panel_navigation(
            {
                "op": "set_panel_mode",
                "panel": panel,
                "expanded": bool(expanded),
            }
        )

    @signal(tags=["viewer", "panel"], extra_factory=_workspace_signal_extra)
    @digest()
    def set_workspace(
        self,
        workspace: str = "core",
        *,
        skip_digestion: bool = False,
    ) -> None:
        """Select the active workspace in the shared panel-mode runtime."""
        self._request_panel_navigation(
            {
                "op": "set_workspace",
                "workspace": workspace,
            }
        )

    @signal(tags=["viewer", "panel"], extra_factory=_workspace_panel_signal_extra)
    @digest()
    def set_workspace_panel(
        self,
        panel: str,
        *,
        workspace: str | None = None,
        skip_digestion: bool = False,
    ) -> None:
        """Select the active panel inside the current or given workspace."""
        self._request_panel_navigation(
            {
                "op": "set_workspace_panel",
                "panel": panel,
                "workspace": workspace,
            }
        )

    @signal(tags=["viewer", "panel", "query"], extra_factory=_workspace_catalog_signal_extra)
    @digest()
    def workspace_catalog(self, *, skip_digestion: bool = False) -> list[dict[str, Any]]:
        """Return the current effective workspace catalog visible to the view."""
        workspace_specs = self.addons.workspace_specs(skip_digestion=True)
        panel_specs = self.addons.panel_specs(skip_digestion=True)
        workbench_specs = self.addons.addon_section_specs(skip_digestion=True)
        context_action_specs = self.addons.context_action_specs(skip_digestion=True)
        export_helper_specs = self.addons.export_helper_specs(skip_digestion=True)
        state = self.get_panel_mode_state() or {}
        active_workspace = state.get("workspace") if isinstance(state, dict) else None

        records: list[dict[str, Any]] = [
            {
                "id": "core",
                "title": "Core",
                "subtitle": "Navigate + Workbench",
                "active": active_workspace == "core",
            }
        ]

        for workspace in workspace_specs:
            workspace_id = workspace.get("id")
            addon_name = workspace.get("addon")
            if not isinstance(workspace_id, str) or not isinstance(addon_name, str):
                continue
            panel_count = sum(
                1
                for item in panel_specs
                if item.get("addon") == addon_name and item.get("target", "panel_mode") == "panel_mode"
            )
            workbench_section_count = sum(
                1
                for item in workbench_specs
                if item.get("addon") == addon_name and item.get("target_panel", "addons") == "addons"
            )
            context_action_count = sum(1 for item in context_action_specs if item.get("addon") == addon_name)
            export_helper_count = sum(1 for item in export_helper_specs if item.get("addon") == addon_name)
            total_visible = panel_count + workbench_section_count
            if total_visible <= 0:
                continue

            summary_parts: list[str] = []
            if panel_count > 0:
                summary_parts.append(f"{panel_count} panel{'' if panel_count == 1 else 's'}")
            if workbench_section_count > 0:
                summary_parts.append(f"{workbench_section_count} section{'' if workbench_section_count == 1 else 's'}")
            if context_action_count > 0:
                summary_parts.append(f"{context_action_count} context action{'' if context_action_count == 1 else 's'}")
            if export_helper_count > 0:
                summary_parts.append(f"{export_helper_count} export helper{'' if export_helper_count == 1 else 's'}")

            record = dict(workspace)
            record["subtitle"] = " · ".join(summary_parts)
            record["active"] = workspace_id == active_workspace
            records.append(record)

        return records

    @signal(tags=["viewer", "panel", "query"], extra_factory=_workspace_panels_signal_extra)
    @digest()
    def workspace_panels(
        self,
        workspace: str = "core",
        *,
        skip_digestion: bool = False,
    ) -> list[dict[str, Any]]:
        """Return the visible local panel stack for a workspace."""
        state = self.get_panel_mode_state() or {}
        active_workspace = state.get("workspace") if isinstance(state, dict) else None
        active_panel = state.get("workspace_panel") if isinstance(state, dict) else None
        if workspace == "core":
            return [
                {
                    "id": "navigate",
                    "title": "Navigate",
                    "active": active_workspace == "core" and active_panel == "navigate",
                },
                {"id": "addons", "title": "Add-ons", "active": active_workspace == "core" and active_panel == "addons"},
            ]

        workspace_specs = self.addons.workspace_specs(skip_digestion=True)
        panel_specs = self.addons.panel_specs(skip_digestion=True)
        addon_name = next(
            (
                item.get("addon")
                for item in workspace_specs
                if item.get("id") == workspace and isinstance(item.get("addon"), str)
            ),
            None,
        )
        if not isinstance(addon_name, str):
            return []

        records: list[dict[str, Any]] = []
        for item in panel_specs:
            if item.get("addon") != addon_name:
                continue
            if item.get("target", "panel_mode") != "panel_mode":
                continue
            records.append(
                {
                    "id": item.get("id"),
                    "title": item.get("title"),
                    "description": item.get("description"),
                    "entry": item.get("entry"),
                    "addon": addon_name,
                    "workspace": workspace,
                    "active": active_workspace == workspace and item.get("id") == active_panel,
                }
            )
        return records

    @signal(tags=["viewer", "panel", "query"], extra_factory=_workspace_sections_signal_extra)
    @digest()
    def workspace_sections(
        self,
        workspace: str = "core",
        *,
        skip_digestion: bool = False,
    ) -> list[dict[str, Any]]:
        """Return the visible workbench sections for a workspace."""
        if workspace == "core":
            return []

        workspace_specs = self.addons.workspace_specs(skip_digestion=True)
        workbench_specs = self.addons.addon_section_specs(skip_digestion=True)
        addon_name = next(
            (
                item.get("addon")
                for item in workspace_specs
                if item.get("id") == workspace and isinstance(item.get("addon"), str)
            ),
            None,
        )
        if not isinstance(addon_name, str):
            return []

        records: list[dict[str, Any]] = []
        for item in workbench_specs:
            if item.get("addon") != addon_name:
                continue
            if item.get("target_panel", "addons") != "addons":
                continue
            section_id = item.get("id")
            title = item.get("title")
            if not isinstance(section_id, str) or not isinstance(title, str):
                continue
            record = dict(item)
            record["workspace"] = workspace
            records.append(record)
        return self._enrich_addon_sections(records)

    @signal(tags=["viewer", "panel", "query"], extra_factory=_workspace_runtime_signal_extra)
    @digest()
    def workspace_runtime(self, *, pretty: bool = False, skip_digestion: bool = False) -> dict[str, Any] | str:
        """Return a notebook-friendly snapshot of the shared workspace runtime."""
        state = self.get_panel_mode_state() or {}
        if not isinstance(state, dict):
            state = {}
        current_workspace = state.get("workspace")
        if not isinstance(current_workspace, str) or current_workspace.strip() == "":
            current_workspace = "core"
        workspaces = self.workspace_catalog(skip_digestion=True)
        current_panels = self.workspace_panels(current_workspace, skip_digestion=True)
        current_sections = self.workspace_sections(current_workspace, skip_digestion=True)
        current_panel = next((item for item in current_panels if item.get("active") is True), None)
        if current_panel is not None:
            active_panel_id = current_panel.get("id")
            filtered_sections = []
            for sec in current_sections:
                meta = sec.get("meta", {})
                panel_id = meta.get("panel") if isinstance(meta, dict) else None
                if panel_id is None or panel_id == active_panel_id:
                    filtered_sections.append(sec)
            current_sections = filtered_sections
        current_workspace_record = next((item for item in workspaces if item.get("id") == current_workspace), None)
        payload = {
            "state": dict(state),
            "workspaces": workspaces,
            "current_workspace": current_workspace,
            "current_workspace_record": current_workspace_record,
            "current_panels": current_panels,
            "current_panel": current_panel,
            "current_sections": current_sections,
        }
        if pretty:
            return json.dumps(payload, indent=2, sort_keys=True)
        return payload

    def _invoke_addon_entry(self, entry: str) -> Any | None:
        candidate = _resolve_entry_callable(entry)
        if candidate is None or not callable(candidate):
            return None
        try:
            signature = inspect.signature(candidate)
        except (TypeError, ValueError):
            signature = None

        if signature is not None and len(signature.parameters) == 0:
            return candidate()

        try:
            return candidate(self)
        except TypeError:
            try:
                return candidate(view=self)
            except TypeError:
                return None

    def _materialize_addon_entry_payload(self, entry: Any) -> dict[str, Any] | None:
        if not isinstance(entry, str) or entry.strip() == "":
            return None
        payload = self._invoke_addon_entry(entry)
        if payload is None:
            return None
        if isinstance(payload, dict):
            return dict(payload)
        return {"value": payload}

    def _enrich_addon_sections(self, records: list[dict[str, Any]]) -> list[dict[str, Any]]:
        enriched: list[dict[str, Any]] = []
        for item in records:
            record = dict(item)
            payload = self._materialize_addon_entry_payload(record.get("entry"))
            if payload is not None:
                record["runtime_payload"] = payload
                if isinstance(payload.get("key"), str):
                    record["key"] = payload["key"]
                if isinstance(payload.get("item_title"), str):
                    record["item_title"] = payload["item_title"]
                if isinstance(payload.get("item_subtitle"), str):
                    record["item_subtitle"] = payload["item_subtitle"]
            enriched.append(record)
        return enriched

    def _enrich_export_helper_specs(self, records: list[dict[str, Any]]) -> list[dict[str, Any]]:
        enriched: list[dict[str, Any]] = []
        for item in records:
            record = dict(item)
            payload = self._materialize_addon_entry_payload(record.get("entry"))
            if payload is not None:
                record["runtime_payload"] = payload
            enriched.append(record)
        return enriched

    def _build_addon_runtime_summary_message(self) -> dict[str, Any]:
        addon_names = self.addons.enabled(skip_digestion=True)
        workspace_specs = self.addons.workspace_specs(skip_digestion=True)
        panel_specs = self.addons.panel_specs(skip_digestion=True)
        addon_sections = self._enrich_addon_sections(self.addons.addon_section_specs(skip_digestion=True))
        context_action_specs = self.addons.context_action_specs(skip_digestion=True)
        export_helper_specs = self._enrich_export_helper_specs(self.addons.export_helper_specs(skip_digestion=True))
        discovery_failures = self.addons.discovery_failures(skip_digestion=True)
        lifecycle_failures = self.addons.lifecycle_failures(skip_digestion=True)
        return {
            "op": "set_addon_runtime_summary",
            "addons": addon_names,
            "addon_records": self.addons.records(skip_digestion=True),
            "workspace_specs": workspace_specs,
            "panel_specs": panel_specs,
            "addon_sections": addon_sections,
            "context_action_specs": context_action_specs,
            "export_helper_specs": export_helper_specs,
            "discovery_failures": discovery_failures,
            "lifecycle_failures": lifecycle_failures,
        }

    def _sync_addons_runtime(self) -> None:
        self._send(self._build_addon_runtime_summary_message())

    def _mount_addon_panel(self, addon_name: str, panel_id: str, *, endpoint_id: str | None = None) -> None:
        self._unmount_addon_panel(endpoint_id=endpoint_id)
        key = (endpoint_id, addon_name, panel_id)
        suspended = self._suspended_panel_widgets.get(key)
        if suspended is None:
            widget = self.addons.resolve_panel_widget(addon_name, panel_id)
        elif suspended.draft is None:
            raise RuntimeError("The panel could not be suspended safely. Discard it to start again.")
        else:
            widget = suspended.widget
        if widget is None:
            return

        destination = {}
        if endpoint_id is not None:
            destination["target_endpoint_id"] = endpoint_id
        elif self._runtime_router is not None:
            # The AnyWidget seam has one canonical host. Other connectors own
            # their primary/default route and may serve several real endpoints.
            destination["target_endpoint_id"] = f"widget-host:{self._binary_session_id}"

        mount_id = token_urlsafe(18)

        def _routed_send(msg: dict, buffers: Any = None) -> None:
            active = self._active_panel_widgets.get(endpoint_id)
            if active is None or active[2] is not widget or widget._mount_id != mount_id:
                return
            self._send_runtime_only(
                {
                    "op": "addon_panel_message",
                    "addon": addon_name,
                    "panel": panel_id,
                    "mount_id": mount_id,
                    "content": msg,
                    **destination,
                }
            )

        widget._mount_id = mount_id
        buffered = []
        if suspended is not None:
            # Give the provider a chance to check its draft against the current
            # view before installing a new browser binding.
            widget.send = lambda message, buffers=None: buffered.append((message, buffers))
            try:
                widget.on_resume(self, deepcopy(suspended.draft), reason=suspended.reason)
            except BaseException:
                widget._mount_id = None
                widget.send = _routed_send
                raise
            self._suspended_panel_widgets.pop(key)
        widget.send = _routed_send
        active = (addon_name, panel_id, widget)
        self._active_panel_widgets[endpoint_id] = active
        if endpoint_id is None:
            self._active_panel_widget = active

        # The controller awaits ESM render before consuming subsequent state.
        # Initial on_mount messages therefore reach installed listeners.
        with self.addons._panel_state_lock:
            self._send_runtime_only(
                {
                    "op": "mount_addon_panel",
                    "addon": addon_name,
                    "panel": panel_id,
                    "mount_id": widget._mount_id,
                    "suspendable": widget._supports_suspension(),
                    "shared_state": self.addons._panel_state_snapshot(addon_name),
                    "esm": widget._esm,
                    "css": getattr(widget, "_css", "") or "",
                    "read_only_actions": list(widget.read_only_actions),
                    **destination,
                }
            )
        if suspended is None:
            widget.on_mount(self)
        else:
            for message, buffers in buffered:
                _routed_send(message, buffers=buffers)
        ctx = widget._build_viewer_context()
        _routed_send({"type": "context", "context": ctx})

    def _take_active_addon_panel(self, endpoint_id):
        active = self._active_panel_widgets.pop(endpoint_id, None)
        if endpoint_id is None:
            active = active or self._active_panel_widget
            self._active_panel_widget = None
        return active

    def _suspend_addon_panel(self, endpoint_id, reason: str) -> None:
        active = self._active_panel_widgets.get(endpoint_id)
        if active is None or not active[2]._supports_suspension() or reason not in _PANEL_SUSPEND_REASONS:
            return
        addon, panel, widget = self._take_active_addon_panel(endpoint_id)
        suspended = _SuspendedPanel(widget, widget._mount_id, reason)
        self._suspended_panel_widgets[(endpoint_id, addon, panel)] = suspended
        widget._mount_id = None
        draft = widget.on_suspend(self, reason=reason)
        if not isinstance(draft, dict):
            raise TypeError("A suspended panel must return a dictionary of input values.")
        encoded = json.dumps(draft, allow_nan=False, ensure_ascii=False)
        if len(encoded.encode()) > _PANEL_DRAFT_MAX_BYTES:
            raise ValueError("The suspended panel draft exceeds 64 KiB.")
        suspended.draft = json.loads(encoded)

    def _unmount_addon_panel(self, *, endpoint_id: str | None = None) -> None:
        active = self._take_active_addon_panel(endpoint_id)
        if active is not None:
            self._dispose_addon_panel(active[2])

    def _dispose_addon_panel(self, widget) -> None:
        widget._mount_id = None
        try:
            widget.on_unmount(self)
        except Exception:
            pass
        finally:
            layout = getattr(widget, "layout", None)
            widget.close()
            if layout is not widget:
                close_layout = getattr(layout, "close", None)
                if callable(close_layout):
                    close_layout()
            widget._view = None

    def _discard_suspended_panel(self, key) -> None:
        suspended = self._suspended_panel_widgets.pop(key, None)
        if suspended is not None:
            self._dispose_addon_panel(suspended.widget)

    def _close_panels_for_endpoint(self, endpoint_id) -> None:
        self._unmount_addon_panel(endpoint_id=endpoint_id)
        for key in tuple(self._suspended_panel_widgets):
            if key[0] == endpoint_id:
                self._discard_suspended_panel(key)

    def _close_panels_for_addon(self, name: str) -> None:
        for endpoint, (addon, _, _) in tuple(self._active_panel_widgets.items()):
            if addon == name:
                self._unmount_addon_panel(endpoint_id=endpoint)
        for key in tuple(self._suspended_panel_widgets):
            if key[1] == name:
                self._discard_suspended_panel(key)

    def _unmount_all_addon_panels(self) -> None:
        for endpoint_id in list(self._active_panel_widgets):
            self._unmount_addon_panel(endpoint_id=endpoint_id)
        self._unmount_addon_panel()
        for key in tuple(self._suspended_panel_widgets):
            self._discard_suspended_panel(key)


PanelModeMixin.__module__ = "molsysviewer.viewer"
for _name, _value in PanelModeMixin.__dict__.items():
    if callable(_value):
        try:
            _value.__module__ = "molsysviewer.viewer"
        except Exception:
            pass
