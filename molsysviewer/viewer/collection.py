"""Ordered ownership of molecular views before a display attaches."""

from __future__ import annotations

import os
from threading import RLock
from typing import TYPE_CHECKING
from weakref import ref

from smonitor import signal

from .._private.argdigest import digest

if TYPE_CHECKING:
    from .core import View

__all__ = ["Viewer"]

_MEMBERSHIP_LOCK = RLock()


def _display_title(title: str) -> str:
    if not isinstance(title, str) or not title.strip():
        raise ValueError("A title must contain text.")
    return title.strip()


def _detach_closed_view(view: View) -> None:
    with _MEMBERSHIP_LOCK:
        owner = view._viewer
        if owner is not None:
            if owner._native_host is not None:
                owner.close()
                return
            owner._commit_removal(view, *owner._prepare_removal(view))
            output = owner._presentation
            if output is not None and not output.has_clients and output.state["active"]["id"] == view.id:
                output.close()
                owner._presentation = None
            else:
                owner._publish_membership()


class Viewer:
    """Own an ordered set of molecular views and their logical selection."""

    @signal(tags=["viewer", "collection"])
    @digest()
    def __init__(self, *views: View, title: str = "MolSysViewer", skip_digestion: bool = False):
        self._title = _display_title(title)
        self._closed = False
        self._presentation = None
        self._native_host = None
        self._project_warnings = ()
        self._project_checkpoint = None
        self._indicator_timer = None
        self._indicator_pending = False
        self._membership_revision = 0
        self._implicit_origin = None
        self._topology_cache = None
        if os.environ.get("MOLSYSVIEWER_EXPERIMENTAL_TOPOLOGY_CACHE") == "1":
            from ..transport._topology_cache import _TopologyCache

            self._topology_cache = _TopologyCache()
        with _MEMBERSHIP_LOCK:
            for view in views:
                self._check_new_view(view)
            if len({id(view) for view in views}) != len(views):
                raise ValueError("A view already occurs in the supplied members.")
            self._views = list(views) or [self._empty_view()]
            self._active_view = self._views[0]
            for view in self._views:
                view._viewer = self

    @staticmethod
    def _empty_view() -> View:
        from .core import View

        return View()

    @staticmethod
    def _check_new_view(view: View) -> None:
        from .core import View

        if not isinstance(view, View):
            raise TypeError("A Viewer only accepts View instances.")
        if view.closed:
            raise ValueError("A closed view cannot join a Viewer.")
        if view._viewer is not None:
            raise ValueError("This view already belongs to a Viewer.")

    def _require_open(self) -> None:
        if self._closed:
            raise RuntimeError("This Viewer is closed.")

    def _member_index(self, view: View) -> int:
        self._require_open()
        for index, member in enumerate(self._views):
            if member is view:
                return index
        raise ValueError("The view is not a member of this Viewer.")

    def _prepare_removal(self, view: View):
        index = self._member_index(view)
        if self._native_host is not None:
            raise RuntimeError("This Qt window owns its view until the window closes.")
        remaining = self._views[:index] + self._views[index + 1 :]
        if not remaining:
            remaining = [self._empty_view()]
        active = self._active_view
        if active is view:
            active = remaining[min(index, len(remaining) - 1)]
            if self._presentation is not None and self._presentation.has_clients:
                self._display_for(active)
        return remaining, active

    def _commit_removal(self, view: View, remaining: list[View], active: View) -> None:
        view._viewer = None
        if self._topology_cache is not None:
            self._topology_cache.discard(view.id)
        self._views = remaining
        self._active_view = active
        active._viewer = self
        if self._implicit_origin is view:
            self._implicit_origin = None

    def _publish_membership(self) -> None:
        # Closing a View also retires timers owned by its widget. Always arm
        # the next update on a current member, even during deferred teardown.
        if self._indicator_timer is not None:
            self._indicator_timer.cancel()
            self._indicator_timer = None
            self._indicator_pending = False
        self._membership_revision += 1
        if self._presentation is not None:
            self._presentation.publish_membership()
        elif self._native_host is not None:
            self._project_edited()

    def _project_edited(self):
        """Coalesce edits on the owner loop. Never serialize a project on a pointer event."""
        if self._closed or (self._native_host is None and not getattr(self._presentation, "has_clients", False)):
            return
        if self._indicator_timer is not None and self._indicator_timer._is_active():
            self._indicator_pending = True
            return
        widget = self._active_view._widget
        if widget is None:
            return
        try:
            self._indicator_timer = widget._schedule_callback(0.2, self._refresh_indicators)
        except RuntimeError:
            # A headless widget has no owner loop. A close still checks synchronously.
            self._indicator_timer = None

    def _refresh_indicators(self):
        with _MEMBERSHIP_LOCK:
            self._indicator_timer = None
            if self._closed:
                return
            if self._indicator_pending:
                self._indicator_pending = False
                self._project_edited()
                return
            if self._native_host is None and not getattr(self._presentation, "has_clients", False):
                return
            try:
                changes = self.project_changes
            except Exception:
                changes = {"collection": ("check failed",), "views": ()}
            if self._presentation is not None:
                self._presentation.project_status = changes
            if self._native_host is not None:
                window = self._native_host._window()
                guard = getattr(window, "_project_guard", None)
                if guard is not None:
                    guard.indicate(changes)

    def _display_for(self, view: View):
        from ..widget import MolSysViewerWidget

        if view._widget is not None and not isinstance(view._widget, MolSysViewerWidget):
            raise RuntimeError("This renderer cannot join a notebook collection display.")
        return view._display_output()

    @signal(tags=["viewer", "collection"])
    @digest()
    def show(self, *, force: bool = False, skip_digestion: bool = False):
        """Show the bound native window or return a notebook collection output."""
        with _MEMBERSHIP_LOCK:
            self._require_open()
            if self._native_host is not None:
                return self._native_host._show_window()
            if self._presentation is None:
                from .collection_presentation import CollectionPresentation

                active = self._display_for(self._active_view)
                self._presentation = CollectionPresentation(self, active)
            return self._presentation.show(force=force)

    def _repr_mimebundle_(self, include=None, exclude=None):
        if self._native_host is not None:
            return {}
        return self.show(force=True, skip_digestion=True)._repr_mimebundle_(include=include, exclude=exclude)

    @property
    def title(self) -> str:
        """The editable title of the collection."""
        return self._title

    @title.setter
    def title(self, title: str) -> None:
        with _MEMBERSHIP_LOCK:
            self._require_open()
            self._title = _display_title(title)
            self._publish_membership()

    @property
    def views(self) -> tuple[View, ...]:
        """Return an ordered snapshot of the current members."""
        with _MEMBERSHIP_LOCK:
            return tuple(self._views)

    @property
    def active_view(self) -> View | None:
        """Return the logically selected view while the Viewer is open."""
        with _MEMBERSHIP_LOCK:
            return self._active_view

    @property
    def closed(self) -> bool:
        """Whether this collection has retired its membership."""
        return self._closed

    @signal(tags=["viewer", "collection"])
    @digest()
    def add_view(self, view: View, *, skip_digestion: bool = False) -> None:
        """Append a detached view and keep the current selection."""
        with _MEMBERSHIP_LOCK:
            self._append_view(view)
            self._publish_membership()

    def _append_view(self, view):
        self._require_open()
        if self._native_host is not None:
            raise RuntimeError("This Qt window supports a single view.")
        self._check_new_view(view)
        self._views.append(view)
        view._viewer = self

    def _shift_view(self, view, offset):
        """Move a tab one position under the membership lock, keeping its identity."""
        index = self._member_index(view)
        destination = index + offset
        if 0 <= destination < len(self._views):
            self._views.insert(destination, self._views.pop(index))
            self._publish_membership()

    @signal(tags=["viewer", "collection"])
    @digest()
    def activate_view(self, view: View, *, skip_digestion: bool = False) -> None:
        """Select a member, requesting a draw first when a collection output is live."""
        with _MEMBERSHIP_LOCK:
            self._member_index(view)
            if view.closed:
                raise ValueError("A closed view cannot become active.")
            if self._presentation is not None and self._presentation.has_renderer:
                self._presentation.activate(view)
                return
            self._active_view = view
            self._publish_membership()

    @signal(tags=["viewer", "collection"])
    @digest()
    async def activate_view_async(self, view: View, *, timeout: float = 30.0, skip_digestion: bool = False) -> None:
        """Wait until an eligible collection output draws and presents the member."""
        from .frontend_requests import FrontendRequestError

        with _MEMBERSHIP_LOCK:
            self._member_index(view)
            if view.closed:
                raise ValueError("A closed view cannot become active.")
            if self._presentation is None or not self._presentation.has_renderer:
                raise FrontendRequestError(reason="no_live_renderer")
            presentation = self._presentation
            request = presentation.activate(view, timeout=timeout)
        await presentation.requests.wait(request)

    @signal(tags=["viewer", "collection"])
    @digest()
    def remove_view(self, view: View, *, skip_digestion: bool = False) -> View:
        """Detach a member and return the same open view."""
        with _MEMBERSHIP_LOCK:
            self._commit_removal(view, *self._prepare_removal(view))
            self._publish_membership()
            return view

    def _check_transfer(self, view, destination):
        if not isinstance(destination, Viewer):
            raise TypeError("The destination must be a Viewer.")
        if destination is self:
            raise ValueError("Choose a different Viewer as the destination.")
        destination._require_open()
        if self._native_host is not None or destination._native_host is not None:
            raise RuntimeError("This Qt window supports a single view.")
        if view.closed:
            raise ValueError("A closed view cannot be transferred.")
        index = self._member_index(view)
        if self._presentation is not None:
            for client in self._presentation._clients.values():
                for mode, target in client.pinned.items():
                    if target == view.id:
                        raise RuntimeError(f"Close the pinned {mode} window before moving this view.")
        return index

    def _transfer(self, view, destination, *, position=None, select=False, prepared=None):
        index = self._check_transfer(view, destination)
        remaining, active = self._prepare_removal(view)
        adopted = destination._views.copy()
        adopted.insert(len(adopted) if position is None else position, view)
        self._commit_removal(view, remaining, active)
        destination._views = adopted
        view._viewer = destination
        view._return_to = (ref(self), index)
        if select:
            destination._active_view = view
        self._publish_membership()
        if prepared is not None:
            # Publish the prepared draw directly. A membership refresh would
            # cancel the outstanding ticket because the active ID changed.
            destination._membership_revision += 1
            prepared._publish()
        else:
            destination._publish_membership()

    @signal(tags=["viewer", "collection"])
    @digest()
    def move_view(self, view: View, destination: Viewer, *, skip_digestion: bool = False) -> None:
        """Move a member to a headless destination, preserving its selection."""
        with _MEMBERSHIP_LOCK:
            self._check_transfer(view, destination)
            if destination._presentation is not None and destination._presentation.has_clients:
                raise RuntimeError("Use await move_view_async() for a displayed destination.")
            self._transfer(view, destination)

    async def _move_and_select(self, view, destination, position, timeout):
        with _MEMBERSHIP_LOCK:
            self._check_transfer(view, destination)
            display = destination._presentation
            if display is None or not display.has_clients:
                self._transfer(view, destination, position=position, select=True)
                return
            request = display.activate(view, timeout=timeout, transfer=(self, position))
        await display.requests.wait(request)

    @signal(tags=["viewer", "collection"])
    @digest()
    async def move_view_async(
        self, view: View, destination: Viewer, *, timeout: float = 30.0, skip_digestion: bool = False
    ) -> None:
        """Select the transferred view after a successful first draw at the destination."""
        await self._move_and_select(view, destination, None, timeout)

    @signal(tags=["viewer", "collection"])
    @digest()
    async def rejoin_view(self, view: View, *, timeout: float = 30.0, skip_digestion: bool = False) -> None:
        """Return a view to its former position, retaining it here if the old owner is gone."""
        with _MEMBERSHIP_LOCK:
            self._member_index(view)
            previous = getattr(view, "_return_to", None)
            destination = previous[0]() if previous else None
            if destination is None or destination.closed:
                raise RuntimeError(
                    "The former collection is unavailable. Choose another destination with move_view_async()."
                )
        await self._move_and_select(view, destination, previous[1], timeout)

    @property
    def project_changes(self) -> dict:
        """Describe changes since the last project save or load.

        The detached result contains collection changes and one record per
        affected view, with its runtime id, title and changed categories.
        Removed views use their saved title. Both tuples are empty when clean.
        """
        from ..project import _project_changes

        with _MEMBERSHIP_LOCK:
            self._require_open()
            return _project_changes(self)

    @property
    def project_dirty(self) -> bool:
        """Whether the current Python state differs from the last project save or load."""
        changes = self.project_changes
        return bool(changes["collection"] or changes["views"])

    @property
    def project_warnings(self) -> tuple[str, ...]:
        """Unavailable optional data reported when this collection was reopened."""
        return self._project_warnings

    @signal(tags=["viewer", "collection", "state"])
    @digest()
    def save_project(self, path: str, *, skip_digestion: bool = False) -> None:
        """Save the Python state of every member without requesting a live draw."""
        from ..project import _save_project

        with _MEMBERSHIP_LOCK:
            self._require_open()
            _save_project(self, path)

    @signal(tags=["viewer", "collection", "capture"])
    @digest()
    async def save_project_async(self, path: str, *, timeout: float = 30.0, skip_digestion: bool = False) -> None:
        """Capture displayed members and save hidden members from their Python state."""
        from ..project import _save_live_project

        await _save_live_project(self, path, timeout)

    @signal(tags=["viewer", "collection"])
    @digest()
    def close(self, *, skip_digestion: bool = False) -> None:
        """Retire the collection and detach every member."""
        with _MEMBERSHIP_LOCK:
            if self._closed:
                return
            if self._native_host is not None:
                window = self._native_host._window()
                if window is not None:
                    window.close()
                    return
                self._native_host = None
            self._closed = True
            if self._topology_cache is not None:
                self._topology_cache.clear()
            if self._indicator_timer is not None:
                self._indicator_timer.cancel()
                self._indicator_timer = None
            for view in self._views:
                view._viewer = None
            self._views.clear()
            self._active_view = None
            self._implicit_origin = None
            if self._presentation is not None:
                self._presentation.close()
                self._presentation = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.close()
        return False


Viewer.__module__ = "molsysviewer.viewer"
for _value in Viewer.__dict__.values():
    if callable(_value) and hasattr(_value, "__module__"):
        _value.__module__ = Viewer.__module__
