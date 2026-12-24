"""Ordered ownership of molecular views before a display attaches."""

from __future__ import annotations

from threading import RLock
from typing import TYPE_CHECKING

from smonitor import signal

from .._private.argdigest import digest

if TYPE_CHECKING:
    from .core import MolSysView

__all__ = ["Viewer"]

_MEMBERSHIP_LOCK = RLock()


def _display_title(title: str) -> str:
    if not isinstance(title, str) or not title.strip():
        raise ValueError("A title must contain text.")
    return title.strip()


def _detach_closed_view(view: MolSysView) -> None:
    with _MEMBERSHIP_LOCK:
        owner = view._viewer
        if owner is not None:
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
    def __init__(self, *views: MolSysView, title: str = "MolSysViewer", skip_digestion: bool = False):
        self._title = _display_title(title)
        self._closed = False
        self._presentation = None
        self._implicit_origin = None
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
    def _empty_view() -> MolSysView:
        from .core import MolSysView

        return MolSysView()

    @staticmethod
    def _check_new_view(view: MolSysView) -> None:
        from .core import MolSysView

        if not isinstance(view, MolSysView):
            raise TypeError("A Viewer only accepts MolSysView instances.")
        if view.closed:
            raise ValueError("A closed view cannot join a Viewer.")
        if view._viewer is not None:
            raise ValueError("This view already belongs to a Viewer.")

    def _require_open(self) -> None:
        if self._closed:
            raise RuntimeError("This Viewer is closed.")

    def _member_index(self, view: MolSysView) -> int:
        self._require_open()
        for index, member in enumerate(self._views):
            if member is view:
                return index
        raise ValueError("The view is not a member of this Viewer.")

    def _prepare_removal(self, view: MolSysView):
        index = self._member_index(view)
        remaining = self._views[:index] + self._views[index + 1 :]
        if not remaining:
            remaining = [self._empty_view()]
        active = self._active_view
        if active is view:
            active = remaining[min(index, len(remaining) - 1)]
            if self._presentation is not None and self._presentation.has_clients:
                self._display_for(active)
        return remaining, active

    def _commit_removal(self, view: MolSysView, remaining: list[MolSysView], active: MolSysView) -> None:
        view._viewer = None
        self._views = remaining
        self._active_view = active
        active._viewer = self
        if self._implicit_origin is view:
            self._implicit_origin = None

    def _publish_membership(self) -> None:
        if self._presentation is not None:
            self._presentation.publish_membership()

    def _display_for(self, view: MolSysView):
        from ..widget import MolSysViewerWidget

        if view._widget is not None and not isinstance(view._widget, MolSysViewerWidget):
            raise RuntimeError("This renderer cannot join a notebook collection display.")
        return view._display_output()

    @signal(tags=["viewer", "collection"])
    @digest()
    def show(self, *, force: bool = False, skip_digestion: bool = False):
        """Return a notebook output that follows this collection's active view."""
        with _MEMBERSHIP_LOCK:
            self._require_open()
            if self._presentation is None:
                from .collection_presentation import CollectionPresentation

                active = self._display_for(self._active_view)
                self._presentation = CollectionPresentation(self, active)
            return self._presentation.show(force=force)

    def _repr_mimebundle_(self, include=None, exclude=None):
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
    def views(self) -> tuple[MolSysView, ...]:
        """Return an ordered snapshot of the current members."""
        with _MEMBERSHIP_LOCK:
            return tuple(self._views)

    @property
    def active_view(self) -> MolSysView | None:
        """Return the logically selected view while the Viewer is open."""
        with _MEMBERSHIP_LOCK:
            return self._active_view

    @property
    def closed(self) -> bool:
        """Whether this collection has retired its membership."""
        return self._closed

    @signal(tags=["viewer", "collection"])
    @digest()
    def add_view(self, view: MolSysView, *, skip_digestion: bool = False) -> None:
        """Append a detached view and keep the current selection."""
        with _MEMBERSHIP_LOCK:
            self._require_open()
            self._check_new_view(view)
            self._views.append(view)
            view._viewer = self
            self._publish_membership()

    @signal(tags=["viewer", "collection"])
    @digest()
    def activate_view(self, view: MolSysView, *, skip_digestion: bool = False) -> None:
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
    async def activate_view_async(
        self, view: MolSysView, *, timeout: float = 30.0, skip_digestion: bool = False
    ) -> None:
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
    def remove_view(self, view: MolSysView, *, skip_digestion: bool = False) -> MolSysView:
        """Detach a member and return the same open view."""
        with _MEMBERSHIP_LOCK:
            self._commit_removal(view, *self._prepare_removal(view))
            self._publish_membership()
            return view

    @signal(tags=["viewer", "collection"])
    @digest()
    def move_view(self, view: MolSysView, destination: Viewer, *, skip_digestion: bool = False) -> None:
        """Transfer a member to the end of a different collection."""
        if not isinstance(destination, Viewer):
            raise TypeError("The destination must be a Viewer.")
        if destination is self:
            raise ValueError("Choose a different Viewer as the destination.")
        with _MEMBERSHIP_LOCK:
            destination._require_open()
            if view.closed:
                raise ValueError("A closed view cannot be transferred.")
            remaining, active = self._prepare_removal(view)
            adopted = [*destination._views, view]
            self._commit_removal(view, remaining, active)
            destination._views = adopted
            view._viewer = destination
            self._publish_membership()
            destination._publish_membership()

    @signal(tags=["viewer", "collection"])
    @digest()
    def close(self, *, skip_digestion: bool = False) -> None:
        """Retire the collection and detach every member."""
        with _MEMBERSHIP_LOCK:
            if self._closed:
                return
            self._closed = True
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
