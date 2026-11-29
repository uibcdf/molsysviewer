from __future__ import annotations

from smonitor import signal

from .._private.argdigest import digest


class InteractionMixin:
    @property
    def hover_telemetry_enabled(self) -> bool:
        """Whether browser hover events currently cross into Python."""
        return bool(self._hover_telemetry_active)

    @hover_telemetry_enabled.setter
    def hover_telemetry_enabled(self, enabled: bool) -> None:
        if not isinstance(enabled, bool):
            raise TypeError("hover_telemetry_enabled must be a bool")
        self._hover_telemetry_requested = enabled
        self._sync_hover_telemetry()

    def _sync_hover_telemetry(self) -> None:
        active = bool(self._hover_telemetry_requested or self._hover_callbacks)
        if active == self._hover_telemetry_active:
            return
        self._hover_telemetry_active = active
        self._last_hover_event = None
        self._send_runtime_only({"op": "set_hover_telemetry", "enabled": active})

    @signal(tags=["interaction", "query"])
    @digest()
    def get_last_hover_event(self, *, skip_digestion: bool = False) -> dict | None:
        if not self._hover_telemetry_active:
            return {
                "event": "interaction_hover",
                "kind": "telemetry_disabled",
                "atom_indices": [],
                "telemetry_enabled": False,
            }
        if self._last_hover_event is None:
            return {
                "event": "interaction_hover",
                "kind": "telemetry_waiting",
                "atom_indices": [],
                "telemetry_enabled": True,
            }
        return dict(self._last_hover_event)

    @signal(tags=["interaction", "query"])
    @digest()
    def get_last_click_event(self, *, skip_digestion: bool = False) -> dict | None:
        if self._last_click_event is None:
            return None
        return dict(self._last_click_event)

    @signal(tags=["interaction", "query"])
    @digest()
    def get_last_context_event(self, *, skip_digestion: bool = False) -> dict | None:
        if self._last_context_event is None:
            return None
        return dict(self._last_context_event)

    @signal(tags=["interaction", "query"])
    @digest()
    def get_last_context_action_event(self, *, skip_digestion: bool = False) -> dict | None:
        if self._last_context_action_event is None:
            return None
        return dict(self._last_context_action_event)

    @signal(tags=["interaction", "query"])
    @digest()
    def get_last_active_selection_event(self, *, skip_digestion: bool = False) -> dict | None:
        if self._last_active_selection_event is None:
            return None
        return dict(self._last_active_selection_event)

    @signal(tags=["interaction", "query"])
    @digest()
    def get_last_tool_state_event(self, *, skip_digestion: bool = False) -> dict | None:
        if self._last_tool_state_event is None:
            return None
        return dict(self._last_tool_state_event)

    @signal(tags=["interaction", "query"])
    @digest()
    def get_last_measurement_created_event(self, *, skip_digestion: bool = False) -> dict | None:
        if self._last_measurement_created_event is None:
            return None
        return dict(self._last_measurement_created_event)

    @signal(tags=["interaction", "callback"])
    @digest()
    def on_hover(self, callback, *, skip_digestion: bool = False) -> None:
        """Register a callback invoked on every ``interaction_hover`` event.

        The callback receives the event dict as its only argument.  The dict
        always contains ``event`` and ``kind`` keys; when ``kind`` is
        ``"structure"``, ``"annotation"``, or ``"measurement"`` it also
        contains ``atom_indices`` and, for the latter two, ``tag``.

        Call :meth:`off_hover` with the same callable to unregister.
        """
        if callback not in self._hover_callbacks:
            self._hover_callbacks.append(callback)
            self._sync_hover_telemetry()

    @signal(tags=["interaction", "callback"])
    @digest()
    def off_hover(self, callback, *, skip_digestion: bool = False) -> None:
        """Remove a previously registered hover callback."""
        try:
            self._hover_callbacks.remove(callback)
        except ValueError:
            pass
        else:
            self._sync_hover_telemetry()

    @signal(tags=["interaction", "callback"])
    @digest()
    def on_click(self, callback, *, skip_digestion: bool = False) -> None:
        """Register a callback invoked on every ``interaction_click`` event.

        The callback receives the event dict as its only argument.

        Call :meth:`off_click` with the same callable to unregister.
        """
        if callback not in self._click_callbacks:
            self._click_callbacks.append(callback)

    @signal(tags=["interaction", "callback"])
    @digest()
    def off_click(self, callback, *, skip_digestion: bool = False) -> None:
        """Remove a previously registered click callback."""
        try:
            self._click_callbacks.remove(callback)
        except ValueError:
            pass

    @signal(tags=["interaction", "callback"])
    @digest()
    def on_context(self, callback, *, skip_digestion: bool = False) -> None:
        """Register a callback invoked on every ``interaction_context_menu`` event.

        The callback receives the event dict as its only argument.

        Call :meth:`off_context` with the same callable to unregister.
        """
        if callback not in self._context_callbacks:
            self._context_callbacks.append(callback)

    @signal(tags=["interaction", "callback"])
    @digest()
    def off_context(self, callback, *, skip_digestion: bool = False) -> None:
        """Remove a previously registered context-menu callback."""
        try:
            self._context_callbacks.remove(callback)
        except ValueError:
            pass

    @signal(tags=["interaction", "callback"])
    @digest()
    def on_frame_change(self, callback, *, skip_digestion: bool = False) -> None:
        """Register a callback for accepted player/trajectory state changes.

        The callback receives a detached dict with ``event`` (``"frame_changed"``),
        ``frame`` (the 0-based index in the currently loaded system) and
        ``is_playing``. Python navigation/playback notifies synchronously after acceptance;
        canvas playback notifies when its feedback reaches Python. This is an
        authority-state notification, not a GPU/render-completion certificate.
        Identical frame/playback feedback is not delivered twice; a playback
        state change may notify at the same frame. Reentrant navigation is
        delivered in acceptance order. Closing the view releases subscribers.

        Call :meth:`off_frame_change` with the same callable to unregister.
        """
        if self.closed:
            raise RuntimeError("Cannot register frame callbacks on a closed view.")
        if callback not in self._frame_change_callbacks:
            self._frame_change_callbacks.append(callback)

    @signal(tags=["interaction", "callback"])
    @digest()
    def off_frame_change(self, callback, *, skip_digestion: bool = False) -> None:
        """Remove a previously registered frame-change callback."""
        try:
            self._frame_change_callbacks.remove(callback)
        except ValueError:
            pass

    @signal(tags=["viewer", "callback"])
    @digest()
    def on_molecular_change(self, callback, *, skip_digestion: bool = False) -> None:
        """Observe accepted molecular changes after the scene is reconciled (experimental).

        The callback receives a dict with the event name ``"molecular_changed"``
        and ``structure_indices``. The indices are an immutable tuple of local
        frames for coordinate or box edits. A load, reset or general molecular
        edit supplies ``None`` to indicate a change to the whole input.
        Callbacks run synchronously and describe Python scene state. Scene history and frame
        navigation leave molecular inputs untouched. Managed edits notify
        after synchronization, when scene commands are available again.
        Call :meth:`off_molecular_change` or close the view to unsubscribe.
        """
        if self.closed:
            raise RuntimeError("Cannot register molecular change callbacks on a closed view.")
        if not callable(callback):
            raise TypeError("A molecular change callback must be callable.")
        if callback not in self._molecular_change_callbacks:
            self._molecular_change_callbacks.append(callback)

    @signal(tags=["viewer", "callback"])
    @digest()
    def off_molecular_change(self, callback, *, skip_digestion: bool = False) -> None:
        """Remove a molecular change callback, including during a deferred edit."""
        if callback in self._molecular_change_callbacks:
            self._molecular_change_callbacks.remove(callback)

    def _notify_molecular_change(self, structure_indices=None) -> None:
        subscribers = tuple(self._molecular_change_callbacks)
        if not subscribers:
            return
        event = {
            "event": "molecular_changed",
            "structure_indices": None if structure_indices is None else tuple(structure_indices),
        }

        def deliver():
            if self.closed:
                return
            self._molecular_change_events.append((event, subscribers))
            if self._dispatching_molecular_changes:
                return
            self._dispatching_molecular_changes = True
            try:
                while self._molecular_change_events and not self.closed:
                    accepted, callbacks = self._molecular_change_events.popleft()
                    for callback in callbacks:
                        if self.closed:
                            break
                        if callback not in self._molecular_change_callbacks:
                            continue
                        try:
                            callback(dict(accepted))
                        except Exception as error:
                            from .._private.smonitor_emit import emit_suppressed_exception

                            emit_suppressed_exception("MolSysView.molecular_change_callback", error)
            finally:
                self._dispatching_molecular_changes = False
                self._molecular_change_events.clear()

        self._system_edits._after_unlock(deliver)


InteractionMixin.__module__ = "molsysviewer.viewer"
for _name, _value in InteractionMixin.__dict__.items():
    if callable(_value):
        try:
            _value.__module__ = "molsysviewer.viewer"
        except Exception:
            pass
