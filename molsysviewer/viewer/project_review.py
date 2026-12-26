"""One-use decisions shared by the local notebook and native project hosts."""

from __future__ import annotations

import time
from pathlib import Path
from uuid import uuid4

from ..project import _begin_captures, _checkpoint, _project_changes, _ProjectSnapshot, _save_project, _stamp
from .collection import _MEMBERSHIP_LOCK
from .visual_capture import finish_live_capture, schedule_capture_expiry

_OMISSIONS = "MSVP omits open windows, panel drafts and add-on state without a project codec."
_CHANGED = "The project changed. Review it again before closing."


def _revision(owner):
    owner._require_open()
    if owner._presentation is not None and owner._presentation._pending is not None:
        raise ValueError("Wait for the tab to finish switching.")
    return owner._membership_revision, tuple(_stamp(view) for view in owner.views)


def _describe(owner, changes):
    lines = []
    if changes["collection"]:
        categories = ", ".join(key.replace("_", " ") for key in changes["collection"])
        lines.append(f"{owner.title} · {categories}")
    positions = {view.id: index for index, view in enumerate(owner.views, 1)}
    for member in changes["views"]:
        index = positions.get(member["id"])
        label = f"Tab {index}" if index else "Removed tab"
        lines.append(f"{label} · {member['title']} · {', '.join(member['changes'])}")
    return lines


def _save_blocker(owner):
    for i, view in enumerate(owner.views, 1):
        if view.movie._timeline is not None:
            try:
                view.movie._session_recipe(view.export_state())
            except (ValueError, RuntimeError):
                return f"Tab {i} · {view.title} · Review the Movie binding before saving."
    return ""


def notebook_destination(name):
    """Permit a new MSVP basename in the kernel directory, never a supplied path."""
    if (
        not isinstance(name, str)
        or not 5 < len(name) <= 160
        or name != name.strip()
        or not name.lower().endswith(".msvp")
        or name.startswith(".")
        or not all(c.isalnum() or c in " ._()-" for c in name)
    ):
        raise ValueError("Choose a new .msvp file name without directories.")
    return Path.cwd() / name


class ProjectReview:
    """Keep signatures until the decision, and live requests only during a save."""

    def __init__(self, owner, *, scope, target, mount=None, ticket=None):
        self.token = uuid4().hex
        self.scope = scope
        self.target = target
        self.mount = mount
        self.ticket = ticket
        self._saved = owner._project_checkpoint
        self._revision = _revision(owner)
        self._current = _checkpoint(owner)
        self.changes = _project_changes(owner, current=self._current)
        self.lines = _describe(owner, self.changes)
        self.omissions = _OMISSIONS
        self.blocked = _save_blocker(owner)
        self._requests = {}
        self.saving = False
        self.cancelled = False

    def validate(self, owner, *, current=None):
        if (
            self.cancelled
            or self._saved is not owner._project_checkpoint
            or self._revision != _revision(owner)
            or self._current != (_checkpoint(owner) if current is None else current)
        ):
            raise ValueError(_CHANGED)

    def cancel(self):
        self.cancelled = True
        requests, self._requests = self._requests, {}
        for view, request in requests.items():
            view._frontend_requests.cancel(request)

    def save(self, owner, path, complete):
        """Request live snapshots without nesting a Qt loop or blocking notebook comms."""
        self.validate(owner)
        if self.blocked or self.saving:
            raise ValueError(self.blocked or "A save is already in progress.")
        if path.exists():
            raise FileExistsError("Choose a new project file name.")
        self.saving = True
        snapshot = _ProjectSnapshot(owner, live=True, active_mount=self.mount[1] if self.mount else None)
        if not snapshot.renderers[owner.active_view]:
            raise ValueError("The active renderer is unavailable.")

        def received(future):
            with _MEMBERSHIP_LOCK:
                if self.cancelled:
                    return
                try:
                    future.result()
                    if not all(request.future.done() for request in self._requests.values()):
                        return
                    for view, request in self._requests.items():
                        finish_live_capture(view, snapshot.scenes[view], request.future.result())
                    self.validate(owner)
                    snapshot.validate(owner)
                    _save_project(owner, path, snapshot=snapshot, review=self)
                except Exception as error:
                    self.cancel()
                    complete(error)
                else:
                    self.cancel()
                    complete(None)

        try:
            _begin_captures(snapshot, self._requests, time.monotonic() + 30.0)
            for view, request in self._requests.items():
                schedule_capture_expiry(view, request)
            for request in self._requests.values():
                request.future.add_done_callback(received)
        except BaseException:
            self.cancel()
            raise
