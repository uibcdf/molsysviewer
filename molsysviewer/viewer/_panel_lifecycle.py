"""Bind each provider panel to one endpoint and retire its resources independently."""

from __future__ import annotations

import json
from collections.abc import Mapping
from copy import deepcopy
from dataclasses import dataclass
from secrets import token_urlsafe
from typing import TYPE_CHECKING, Any
from weakref import ref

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


class _PanelLifecycleMixin:
    def _live_panel_endpoint(self, endpoint_id) -> bool:
        # The host stamps this field after authenticating the popup. The
        # primary endpoint has no popup id. Never reopen a retired window.
        return endpoint_id is None or (isinstance(endpoint_id, str) and endpoint_id in self._endpoint_transfers.modes)

    def _panel_action_owner(self, content: Mapping[str, Any]) -> AddonPanelWidget | None:
        """Use the same owner for pending-state admission and actual delivery."""
        endpoint_id = content.get("_panel_endpoint_id")
        if content.get("event") != "addon_panel_action" or not self._live_panel_endpoint(endpoint_id):
            return None
        active = self._active_panel_widgets.get(endpoint_id)
        if active is None or (content.get("addon"), content.get("panel")) != active[:2]:
            return None
        widget = active[2]
        if widget._view is not self or content.get("mount_id") not in (None, widget._mount_id):
            return None
        return widget

    def _is_read_only_addon_request(self, content: Mapping[str, Any]) -> bool:
        from ..addons import AddonPanelWidget

        widget = self._panel_action_owner(content)
        return widget is not None and AddonPanelWidget._accepts_pending_action(widget, content.get("content"))

    def _handle_panel_event(self, content: Mapping[str, Any]) -> None:
        event = content.get("event")
        if event == "addon_panel_action":
            widget = self._panel_action_owner(content)
            message = content.get("content")
            if widget is not None and isinstance(message, dict):
                widget._route_frontend_message(widget, message, [])  # noqa: SLF001
            return

        endpoint_id = content.get("_panel_endpoint_id")
        if not self._live_panel_endpoint(endpoint_id):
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
        # Providers can retain old senders after their panel has gone away.
        owner_ref, widget_ref = ref(self), ref(widget)
        pending = []

        def _routed_send(msg: dict, buffers: Any = None) -> None:
            owner, panel = owner_ref(), widget_ref()
            if owner is None or panel is None or panel._mount_id != mount_id:
                return
            active = owner._active_panel_widgets.get(endpoint_id)
            if active is None or active[2] is not panel:
                return
            if pending is not None:
                pending.append((msg, buffers))
                return
            owner._send_runtime_only(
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
        widget.send = _routed_send
        if suspended is not None:
            self._suspended_panel_widgets.pop(key)
        active = (addon_name, panel_id, widget)
        self._active_panel_widgets[endpoint_id] = active
        if endpoint_id is None:
            self._active_panel_widget = active
        try:
            # Keep provider messages local until the hook and context both
            # succeed. A hook can itself close the view or change the panel.
            if suspended is None:
                widget.on_mount(self)
            else:
                widget.on_resume(self, deepcopy(suspended.draft), reason=suspended.reason)
            if self._active_panel_widgets.get(endpoint_id) is not active:
                return
            _routed_send({"type": "context", "context": widget._build_viewer_context()})
            if self._active_panel_widgets.get(endpoint_id) is not active:
                return
            self._publish_panel(active, destination)
            buffered, pending = pending, None
            for message, buffers in buffered:
                _routed_send(message, buffers=buffers)
        except BaseException as error:
            if self._active_panel_widgets.get(endpoint_id) is active:
                self._take_active_addon_panel(endpoint_id)
                try:
                    self._rollback_panel_mount(key, widget, suspended)
                except BaseException as cleanup:
                    raise BaseExceptionGroup("Panel mount and cleanup failed", [error, cleanup]) from None
            raise
        finally:
            # A provider may retain the sender even when mounting failed.
            pending = None

    def _rollback_panel_mount(self, key, widget, suspended):
        if suspended is None:
            self._dispose_addon_panel(widget)
            return
        # Undo partial subscriptions but keep the last accepted draft and
        # result. An unsuccessful rollback requires explicit discard.
        widget._mount_id = None
        self._suspended_panel_widgets[key] = suspended
        try:
            widget.on_suspend(self, reason=suspended.reason)
        except BaseException:
            suspended.draft = None
            raise

    def _publish_panel(self, active, destination):
        addon_name, panel_id, widget = active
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
        self._run_close_actions(self._panel_close_actions(widget))

    def _prepare_panel_close_actions(self):
        panels = [entry[2] for entry in self._active_panel_widgets.values()]
        if self._active_panel_widget is not None and self._active_panel_widget[2] not in panels:
            panels.append(self._active_panel_widget[2])
        self._active_panel_widgets.clear()
        self._active_panel_widget = None
        panels.extend(entry.widget for entry in self._suspended_panel_widgets.values())
        self._suspended_panel_widgets.clear()
        return [action for panel in panels for action in self._panel_close_actions(panel)]

    def _panel_close_actions(self, panel):
        panel._mount_id = None
        actions = [
            ("addon panel unmount", lambda: self._close_panel_phase(panel, unmount=True)),
            ("addon panel widget", lambda: self._close_panel_phase(panel, unmount=False)),
        ]
        layout = getattr(panel, "layout", None)
        close_layout = getattr(layout, "close", None)
        if layout is not panel and callable(close_layout):
            actions.append(("addon panel layout", close_layout))
        return actions

    def _close_panel_phase(self, panel, *, unmount):
        # A retry may need the same provider context as its first attempt.
        # The retired View is available only while cleanup executes; it does
        # not remount the panel or admit any new frontend work.
        panel._view = self
        try:
            if unmount:
                panel.on_unmount(self)
            else:
                panel.close()
        finally:
            panel._view = None

    def _discard_suspended_panel(self, key) -> None:
        suspended = self._suspended_panel_widgets.pop(key, None)
        if suspended is not None:
            self._dispose_addon_panel(suspended.widget)

    def _retire_panels(self, matches) -> None:
        # Retire all matching routes before executing provider code. One
        # failure must not block another window or the rest of host teardown.
        panels = []
        for endpoint, (addon, _, _) in tuple(self._active_panel_widgets.items()):
            if matches(endpoint, addon):
                panels.append(self._take_active_addon_panel(endpoint)[2])
        for key in tuple(self._suspended_panel_widgets):
            if matches(key[0], key[1]):
                panels.append(self._suspended_panel_widgets.pop(key).widget)
        for panel in panels:
            try:
                self._dispose_addon_panel(panel)
            except Exception as error:
                self.addons.manager._record_lifecycle_failure(panel._addon_name, "panel_cleanup", error, notify=False)

    def _close_panels_for_endpoint(self, endpoint_id) -> None:
        self._retire_panels(lambda endpoint, addon: endpoint == endpoint_id)

    def _close_panels_for_addon(self, name: str) -> None:
        self._retire_panels(lambda endpoint, addon: addon == name)

    def _unmount_all_addon_panels(self) -> None:
        self._retire_panels(lambda endpoint, addon: True)
