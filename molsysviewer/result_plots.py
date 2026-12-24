"""Live, view-local cards for add-on results with independent identities."""

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from math import isfinite
from numbers import Real
from secrets import token_urlsafe

from smonitor import signal

from ._private.argdigest import digest

_SelectionCallback = Callable[[dict[str, str]], Mapping[str, str] | None]


@dataclass
class _Card:
    spec: dict
    keys: frozenset[str]
    callback: _SelectionCallback
    prepared: dict[str, str] = field(default_factory=dict)


def _text(value, limit, name):
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError(f"{name} must contain between 1 and {limit} characters.")
    return value


class ResultPlots:
    """Floating result cards owned by enabled add-ons on this View."""

    max_points = 256

    def __init__(self, view):
        self._view = view
        self._cards: dict[str, _Card] = {}

    @signal(tags=["addon", "plot"])
    @digest()
    def show(
        self,
        addon: str,
        points: Sequence[Mapping],
        callback: _SelectionCallback,
        *,
        tag: str = "default",
        title: str = "Results",
        y_label: str = "Score",
        x_label: str | None = None,
        skip_digestion: bool = False,
    ) -> str:
        """Show ordered ``{key, value, label}`` rows and return a new card ID.

        Provide an optional ``x_tick`` on points for representative tick labels
        and set ``x_label`` to describe the horizontal axis. The chart fits the
        card width and preserves the input order.

        ``callback({"card_id": ..., "key": ...})`` may return ``None`` or a
        mapping with a plain-text ``message`` and/or a ``presentation_id``
        prepared on this View. Each ``(addon, tag)`` holds one live revision.
        A returned prepared presentation is offered to the live host and is
        discarded if still unpresented when the card retires.
        """
        if self._view.closed:
            raise RuntimeError("Cannot show a result plot on a closed view.")
        addon = _text(addon, 200, "addon")
        if not self._view.addons.is_enabled(addon, skip_digestion=True):
            raise ValueError(f"Enable add-on {addon!r} before showing a result plot.")
        if not callable(callback):
            raise TypeError("callback must be callable.")
        tag = _text(tag, 200, "tag")
        title = _text(title, 200, "title")
        y_label = _text(y_label, 100, "y_label")
        if x_label is not None:
            x_label = _text(x_label, 100, "x_label")
        if not isinstance(points, Sequence) or not 1 <= len(points) <= self.max_points:
            raise ValueError(f"Provide between 1 and {self.max_points} ordered result points.")
        rows = []
        keys = set()
        for point in points:
            if not isinstance(point, Mapping) or set(point) not in (
                {"key", "value", "label"},
                {"key", "value", "label", "x_tick"},
            ):
                raise ValueError("Each point requires key, value and label, with an optional x_tick.")
            key = _text(point["key"], 512, "key")
            if key in keys:
                raise ValueError("Result point keys must be unique within a card.")
            value = point["value"]
            if isinstance(value, bool) or not isinstance(value, Real):
                raise ValueError("Result point values must be finite numbers.")
            try:
                value = float(value)
            except OverflowError as exc:
                raise ValueError("Result point values must be finite numbers.") from exc
            if not isfinite(value):
                raise ValueError("Result point values must be finite numbers.")
            keys.add(key)
            row = {"key": key, "value": value, "label": _text(point["label"], 200, "label")}
            if "x_tick" in point:
                row["x_tick"] = _text(point["x_tick"], 48, "x_tick")
            rows.append(row)

        card_id = token_urlsafe(24)
        spec = {"id": card_id, "addon": addon, "tag": tag, "title": title, "y_label": y_label, "points": rows}
        if x_label is not None:
            spec["x_label"] = x_label
        retired = [key for key, card in self._cards.items() if (card.spec["addon"], card.spec["tag"]) == (addon, tag)]
        try:
            self._retire(retired)
            self._cards[card_id] = _Card(spec, frozenset(keys), callback)
        finally:
            self._sync()
        return card_id

    @signal(tags=["addon", "plot"])
    @digest()
    def close(self, card_id: str, *, skip_digestion: bool = False) -> None:
        """Retire one card and release its callback. Repeated closes are safe."""
        self._close(_text(card_id, 200, "card_id"))

    def _close(self, card_id):
        if card_id in self._cards:
            try:
                self._retire([card_id])
            finally:
                self._sync()

    def _message(self):
        return {"op": "set_result_plots", "cards": [card.spec for card in self._cards.values()]}

    def _sync(self):
        if not self._view.closed:
            self._view._send_runtime_only(self._message())

    def _retire(self, ids):
        removed = [self._cards.pop(key) for key in ids if key in self._cards]
        errors = []
        for handle in {handle for card in removed for handle in card.prepared.values()}:
            try:
                self._discard_unpresented(handle)
            except Exception as error:
                errors.append(error)
        if errors:
            raise ExceptionGroup("Could not retire result plot presentations", errors)

    def _discard_unpresented(self, handle):
        presentations = self._view._presentations
        record = presentations._records.get(handle) if presentations is not None else None
        if record is not None and record["destination"] is None:
            presentations.close(handle)

    def _close_addon(self, addon):
        owned = [key for key, card in self._cards.items() if card.spec["addon"] == addon]
        if owned:
            try:
                self._retire(owned)
            finally:
                self._sync()

    def _close_endpoint(self, endpoint):
        for card in tuple(self._cards.values()):
            handle = card.prepared.pop(endpoint, None)
            if handle is not None:
                self._discard_unpresented(handle)

    def _dispose(self):
        self._retire(list(self._cards))

    def _receive(self, content, target):
        card_id = content.get("card_id")
        card = self._cards.get(card_id) if isinstance(card_id, str) else None
        if card is None:
            return
        if content["event"] == "result_plot_closed":
            self._close(card_id)
            return
        key, request = content.get("key"), content.get("request_id")
        if (
            not isinstance(key, str)
            or key not in card.keys
            or not isinstance(request, str)
            or not 1 <= len(request) <= 128
        ):
            return
        feedback = {
            "op": "result_plot_feedback",
            "card_id": card_id,
            "request_id": request,
            "target_endpoint_id": target,
        }
        mount = content.get("canvas_mount_id")
        if mount is not None:
            if not isinstance(mount, str) or mount not in self._view.widget._canvas_mount_ids:
                if not isinstance(content.get("tab"), dict):
                    return
            feedback["canvas_mount_id"] = mount
        try:
            result = card.callback({"card_id": card_id, "key": key})
            if result is not None:
                if not isinstance(result, Mapping) or set(result) - {"message", "presentation_id"}:
                    raise TypeError("A result plot callback returns None or a message/presentation_id mapping.")
                if "message" in result:
                    feedback["message"] = _text(result["message"], 1000, "message")
                if "presentation_id" in result:
                    handle = _text(result["presentation_id"], 200, "presentation_id")
                    presentations = self._view.addons.manager.presentations
                    presentations._record(handle)
                    if self._cards.get(card_id) is not card:
                        self._discard_unpresented(handle)
                        return
                    previous = card.prepared.get(target)
                    card.prepared[target] = handle
                    if previous is not None and previous != handle:
                        self._discard_unpresented(previous)
                    if presentations.destinations == ("window",):
                        presentations._show(handle, "window")
                        card.prepared.pop(target, None)
                    elif content.get("tab") is not None:
                        presentations._show_tab(handle, content["tab"])
                        card.prepared.pop(target, None)
                    else:
                        feedback["presentation_id"] = handle
        except Exception as exc:
            self._view._send_backend_error_ack(content, exc)
            feedback["message"] = "Could not inspect this result."
        if self._cards.get(card_id) is card:
            self._view._send_runtime_only(feedback)
