"""One live, canvas-owned placement draft per View."""

from collections.abc import Callable
from dataclasses import dataclass
from math import hypot
from secrets import token_urlsafe

import numpy as np
from smonitor import signal

from ._private.argdigest import digest
from ._pyunitwizard import puw


@dataclass(frozen=True)
class _Draft:
    addon: str
    identifier: str
    endpoint: str
    origin: tuple[float, float, float]
    normal: tuple[float, float, float]
    structure_index: int | None
    revision: int
    callback: Callable[[dict], None]

    def message(self, active):
        return {
            "op": "set_point_placement",
            "target_endpoint_id": self.endpoint,
            "placement_id": self.identifier,
            "plane": {"point": self.origin, "normal": self.normal, "unit": "angstrom"} if active else None,
            "structure_index": self.structure_index,
        }


class PointPlacement:
    """Arm and retire a transient point-placement gesture on a live canvas."""

    def __init__(self, view):
        self._view = view
        self._draft: _Draft | None = None

    @signal(tags=["addon", "canvas"])
    @digest()
    def arm(
        self,
        addon: str,
        plane_point,
        normal,
        callback: Callable[[dict], None],
        *,
        canvas: str = "primary",
        skip_digestion: bool = False,
    ) -> str:
        """Place a point on a fixed molecular plane and return the live draft ID.

        `plane_point` is one explicit length quantity and `normal` a dimensionless
        nonzero vector. The selected canvas previews the point until Confirm.
        The callback receives `view`, `position` (a length quantity),
        `structure_index` (zero-based or None), `canvas` and `placement_id`.
        A subsequent arm replaces the previous draft.
        """
        view = self._view
        if view.closed or not view._ready or view._frontend_capabilities.get("point_placement") != [1]:
            raise RuntimeError("Point placement needs a ready, compatible live canvas.")
        if not view.addons.is_enabled(addon, skip_digestion=True):
            raise ValueError(f"Enable add-on {addon!r} before arming point placement.")
        if view.player.is_playing:
            raise ValueError("Pause playback before arming point placement.")
        if not callable(callback):
            raise TypeError("callback must be callable.")
        if not puw.is_quantity(plane_point):
            raise ValueError("The work-plane point requires explicit length units.")
        if puw.is_quantity(normal):
            raise ValueError("Pass the plane normal as a vector of dimensionless numbers.")
        origin = np.asarray(puw.get_value(plane_point, to_unit="angstrom"), dtype=float)
        direction = np.asarray(normal, dtype=float)
        if origin.shape != (3,) or not np.isfinite(origin).all():
            raise ValueError("The work plane requires one finite point.")
        if direction.shape != (3,) or not np.isfinite(direction).all() or not np.any(direction):
            raise ValueError("The work plane requires a finite nonzero normal.")
        direction = direction / np.max(np.abs(direction))
        direction /= hypot(*direction)
        endpoint = self._endpoint(canvas)
        draft = _Draft(
            addon,
            token_urlsafe(24),
            endpoint,
            tuple(origin.tolist()),
            tuple(direction.tolist()),
            self._structure_index(),
            view._molecular_projection_revision,
            callback,
        )
        self._retire()
        self._draft = draft
        try:
            view._send_runtime_only(draft.message(True))
        except BaseException:
            self._draft = None
            raise
        return draft.identifier

    @signal(tags=["addon", "canvas"])
    @digest()
    def cancel(self, placement_id: str, *, skip_digestion: bool = False) -> None:
        """Cancel this draft if still current. A retired ID has no effect."""
        if self._draft is not None and self._draft.identifier == placement_id:
            self._retire()

    def _endpoint(self, canvas):
        if canvas == "primary":
            return self._view._canvas_event_target("primary")
        if canvas != "popup":
            raise ValueError("Choose canvas='primary' or canvas='popup'.")
        endpoint = next(
            (endpoint for endpoint, mode in self._view._endpoint_transfers.mode_items() if mode == "canvas"),
            None,
        )
        if endpoint is None:
            raise RuntimeError("Open a canvas popup before arming it.")
        return endpoint

    def _structure_index(self):
        return self._view.current_structure_index if self._view.molsys is not None else None

    def _retire(self, *, notify=True):
        draft, self._draft = self._draft, None
        if draft is not None and notify and not self._view.closed:
            self._view._send_runtime_only(draft.message(False))

    def _close_addon(self, addon):
        if self._draft is not None and self._draft.addon == addon:
            self._retire()

    def _close_endpoint(self, endpoint):
        if self._draft is not None and self._draft.endpoint == endpoint:
            self._retire(notify=False)

    def _receive(self, event, endpoint):
        draft = self._draft
        if draft is None or endpoint != draft.endpoint or event.get("placement_id") != draft.identifier:
            return
        self._retire()
        if event["event"] == "point_placement_cancelled":
            return
        frame = event.get("structure_index")
        if (
            "structure_index" not in event
            or (frame is not None and type(frame) is not int)
            or frame != draft.structure_index
            or frame != self._structure_index()
            or draft.revision != self._view._molecular_projection_revision
            or self._view.player.is_playing
        ):
            raise ValueError("Placement expired because the visible structure changed.")
        point = event.get("position")
        if (
            event.get("unit") != "angstrom"
            or not isinstance(point, list)
            or len(point) != 3
            or any(type(value) not in (float, int) for value in point)
        ):
            raise ValueError("Placement must provide three coordinates in angstroms.")
        position = np.asarray(point, dtype=float)
        if not np.isfinite(position).all():
            raise ValueError("Placement coordinates must be finite.")
        offset = position - draft.origin
        if not np.isfinite(offset).all() or not abs(np.dot(offset, draft.normal)) <= 1e-6:
            raise ValueError("Placement coordinates are outside the work plane.")
        draft.callback(
            {
                "view": self._view,
                "position": puw.quantity(position, "angstrom"),
                "structure_index": frame,
                "placement_id": draft.identifier,
                "canvas": "primary" if endpoint == self._view._canvas_event_target("primary") else "popup",
            }
        )
