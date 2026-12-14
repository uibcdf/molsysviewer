from __future__ import annotations

from collections import deque
from itertools import count
from numbers import Integral
from typing import Any, NamedTuple

import molsysmt as msm
from smonitor import signal

from ._private.argdigest import digest
from ._private.exceptions import ArgumentError


class _FrameReceipt(NamedTuple):
    order: int
    molecular_revision: int
    navigation_revision: int


class PlayerManager:
    """Manages playback and frame navigation for multi-structure systems.

    Access via ``view.player``.

    Read-only state
    ---------------
    index          Current frame index (0-based).
    n_structures   Total number of structures (frames) in the loaded system.
    is_playing     Whether playback is active (Python-side tracking).

    Mutable defaults (changed with ``set_*`` methods)
    --------------------------------------------------
    fps            Frames per second used by :meth:`play`.
    step_size      Frames advanced per tick used by :meth:`play`.
    mode           Playback mode: ``"loop"``, ``"once"``, ``"ping-pong"``.
    direction      Playback direction: ``"forward"`` or ``"backward"``.
    """

    def __init__(self, view: Any) -> None:
        self._view = view
        self._fps: int = 30
        self._step_size: int = 1
        self._mode: str = "loop"
        self._direction: str = "forward"
        self._is_playing: bool = False
        self._intent_revision = 0
        self._feedback_order = count(1)
        self._accepted_feedback = 0
        self._frame_events: deque[dict] = deque()
        self._dispatching_frame_events = False

    def _frame_receipt(self) -> _FrameReceipt:
        # Record the actual intent at arrival independently of the revision
        # claimed by the sender. Legacy connectors omit that field.
        return _FrameReceipt(
            next(self._feedback_order), self._view._molecular_projection_revision, self._intent_revision
        )

    def _accept_frame_receipt(self, receipt: _FrameReceipt, content) -> bool:
        # Called under the scene lock. A later receipt for the same navigation
        # can reach the owner before a queued callback gets its turn.
        revision = content.get("navigation_revision", receipt.navigation_revision)
        if (
            type(revision) is not int
            or revision != receipt.navigation_revision
            or receipt.navigation_revision != self._intent_revision
            or receipt.molecular_revision != self._view._molecular_projection_revision
            or receipt.order <= self._accepted_feedback
        ):
            return False
        self._accepted_feedback = receipt.order
        return True

    def _send_intent(self, message: dict) -> None:
        """Correlate renderer feedback with the latest accepted Python intent."""
        if message.get("action") == "play" or (
            message.get("op") == "set_trajectory_frame" and message["index"] != self.index
        ):
            self._view._point_placement._retire()
        revision = self._intent_revision + 1
        self._view._send({**message, "navigation_revision": revision})  # noqa: SLF001
        self._intent_revision = revision

    def _notify_frame_change(self, previous: tuple[int, bool]) -> None:
        """Publish accepted authority state, not a rendering acknowledgement."""
        state = (self.index, self.is_playing)
        if self._view.closed or state == previous:
            return
        self._frame_events.append({"event": "frame_changed", "frame": state[0], "is_playing": state[1]})
        if self._dispatching_frame_events:
            return
        self._dispatching_frame_events = True
        try:
            while self._frame_events and not self._view.closed:
                event = self._frame_events.popleft()
                for callback in list(self._view._frame_change_callbacks):  # noqa: SLF001
                    if self._view.closed:
                        break
                    if callback not in self._view._frame_change_callbacks:  # noqa: SLF001
                        continue
                    try:
                        callback(dict(event))
                    except Exception:
                        # User callbacks cannot interrupt accepted frame tracking.
                        pass
        finally:
            self._dispatching_frame_events = False
            self._frame_events.clear()

    def _playback_message(self, *, action: str | None = None) -> dict:
        msg = {
            "op": "set_trajectory_playback",
            "fps": self._fps,
            "mode": self._mode,
            "direction": self._direction,
            "step": self._step_size,
        }
        if action is not None:
            msg["action"] = action
        return msg

    def _store_state(self) -> None:
        self._view._player_state = {  # noqa: SLF001
            "fps": self._fps,
            "mode": self._mode,
            "direction": self._direction,
            "step": self._step_size,
            "is_playing": self._is_playing,
        }

    def _sync_summary(self) -> None:
        sync = getattr(self._view, "_sync_trajectory_summary_runtime", None)
        if callable(sync):
            sync()

    def _reset_state(self) -> None:
        self._fps = 30
        self._step_size = 1
        self._mode = "loop"
        self._direction = "forward"
        self._is_playing = False

    # ── Read-only state ────────────────────────────────────────────────────

    @property
    def index(self) -> int:
        """Current frame index (0-based)."""
        return self._view._current_structure_index  # noqa: SLF001

    @property
    def n_structures(self) -> int:
        """Total number of structures (frames) in the loaded molecular system."""
        molsys = self._view._molsys  # noqa: SLF001
        if molsys is None:
            return 0
        try:
            return int(msm.get(molsys, element="system", n_structures=True, skip_digestion=True))
        except Exception:
            return 0

    @property
    def is_playing(self) -> bool:
        """True while playback is active (Python-side tracking)."""
        return self._is_playing

    # ── Mutable defaults ───────────────────────────────────────────────────

    @property
    def fps(self) -> int:
        return self._fps

    @property
    def step_size(self) -> int:
        return self._step_size

    @property
    def mode(self) -> str:
        return self._mode

    @property
    def direction(self) -> str:
        return self._direction

    # ── Navigation ─────────────────────────────────────────────────────────

    @signal(tags=["structures"])
    @digest()
    def go_to_structure(self, index: int, skip_digestion: bool = False) -> None:
        """Jump to a specific frame index.

        Parameters
        ----------
        index
            Zero-based index in the loaded system. Invalid indices are rejected.

        Frame callbacks run synchronously after Python accepts the navigation;
        they do not acknowledge browser rendering. Seeking the current frame
        does not notify subscribers again.
        """
        if self._view.closed:
            raise RuntimeError("Cannot navigate a closed view.")
        molsys = self._view.molsys
        count = 0 if molsys is None else int(msm.get(molsys, element="system", n_structures=True))
        if isinstance(index, bool) or not isinstance(index, Integral) or not 0 <= index < count:
            raise ArgumentError("index", value=index)
        previous = (self.index, self.is_playing)
        self._send_intent({"op": "set_trajectory_frame", "index": int(index), "box_follow": True})
        self._view._current_structure_index = int(index)  # noqa: SLF001
        self._sync_summary()
        self._view._sync_measurement_summaries_runtime()  # noqa: SLF001
        # NPT: auto-update box when box is visible
        self._view._follow_box_frame(int(index))  # noqa: SLF001
        self._notify_frame_change(previous)

    @signal(tags=["structures"])
    @digest()
    def go_to_first(self, skip_digestion: bool = False) -> None:
        """Jump to the first structure (index 0)."""
        self.go_to_structure(0, skip_digestion=True)

    @signal(tags=["structures"])
    @digest()
    def go_to_last(self, skip_digestion: bool = False) -> None:
        """Jump to the last structure."""
        n = self.n_structures
        if n > 0:
            self.go_to_structure(n - 1, skip_digestion=True)

    @signal(tags=["structures"])
    @digest()
    def step_forward(self, n: int = 1, skip_digestion: bool = False) -> None:
        """Advance *n* frames forward (wraps at the end)."""
        total = self.n_structures
        if total == 0:
            return

        new_index = (self.index + int(n)) % total
        self.go_to_structure(new_index, skip_digestion=True)

    @signal(tags=["structures"])
    @digest()
    def step_backward(self, n: int = 1, skip_digestion: bool = False) -> None:
        """Move *n* frames backward (wraps at the beginning)."""
        total = self.n_structures
        if total == 0:
            return

        new_index = (self.index - int(n)) % total
        self.go_to_structure(new_index, skip_digestion=True)

    # ── Playback ───────────────────────────────────────────────────────────

    @signal(tags=["structures"])
    @digest()
    def play(
        self,
        fps: int | None = None,
        mode: str | None = None,
        direction: str | None = None,
        step_size: int | None = None,
        skip_digestion: bool = False,
    ) -> None:
        """Start playback through structures.

        Parameters default to the stored values (``navigation.fps``,
        ``navigation.mode``, etc.).  Passing a value here also updates the
        stored default.

        Parameters
        ----------
        fps
            Structures per second.
        mode
            ``"loop"``, ``"once"``, or ``"ping-pong"``.
        direction
            ``"forward"`` or ``"backward"``.
        step_size
            Number of structures to advance per tick.
        """
        if self._view.closed:
            raise RuntimeError("Cannot play a closed view.")
        has_frames = self.n_structures > 0
        previous = (self.index, self.is_playing)
        if fps is not None:
            self._fps = int(fps)
        if mode is not None:
            self._mode = str(mode)
        if direction is not None:
            self._direction = str(direction)
        if step_size is not None:
            self._step_size = int(step_size)

        self._is_playing = True
        self._store_state()
        self._send_intent(self._playback_message(action="play"))
        self._sync_summary()
        if has_frames:
            self._notify_frame_change(previous)

    @signal(tags=["structures"])
    @digest()
    def pause(self, skip_digestion: bool = False) -> None:
        """Pause playback."""
        if self._view.closed:
            raise RuntimeError("Cannot pause a closed view.")
        has_frames = self.n_structures > 0
        previous = (self.index, self.is_playing)
        self._send_intent({"op": "set_trajectory_playback", "action": "stop"})
        self._is_playing = False
        self._store_state()
        self._sync_summary()
        if has_frames:
            self._notify_frame_change(previous)

    # ── Setters ────────────────────────────────────────────────────────────

    def _configure_playback_timing(self, *, fps: int | None = None, step_size: int | None = None) -> None:
        """Project a canvas timing edit while retaining the playback state."""
        if fps is not None:
            self._fps = fps
        if step_size is not None:
            self._step_size = step_size
        self._store_state()
        self._send_intent(self._playback_message())
        self._sync_summary()

    @signal(tags=["structures"])
    @digest()
    def set_fps(self, fps: int, skip_digestion: bool = False) -> None:
        """Update the playback frame rate.

        If playback is active the new rate takes effect immediately.
        """
        self._fps = int(fps)
        self._store_state()
        self._send_intent({"op": "set_trajectory_playback", "fps": self._fps})
        self._sync_summary()

    @signal(tags=["structures"])
    @digest()
    def set_step_size(self, step_size: int, skip_digestion: bool = False) -> None:
        """Update the number of frames to advance per tick.

        If playback is active, :meth:`play` must be called again for the new
        value to take effect.
        """
        self._step_size = int(step_size)
        self._store_state()
        self._sync_summary()

    @signal(tags=["structures"])
    @digest()
    def set_mode(self, mode: str, skip_digestion: bool = False) -> None:
        """Set the playback mode (``"loop"``, ``"once"``, ``"ping-pong"``)."""
        self._mode = str(mode)
        self._store_state()
        self._sync_summary()

    @signal(tags=["structures"])
    @digest()
    def set_direction(self, direction: str, skip_digestion: bool = False) -> None:
        """Set the playback direction (``"forward"`` or ``"backward"``)."""
        self._direction = str(direction)
        self._store_state()
        self._sync_summary()


__all__ = ["PlayerManager"]
