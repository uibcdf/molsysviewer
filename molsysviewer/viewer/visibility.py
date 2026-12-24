from __future__ import annotations

from typing import Any

import molsysmt as msm
from smonitor import signal

from .._private.argdigest import digest
from .._private.smonitor_emit import emit_suppressed_exception
from .._private.variables import is_all
from ..widget import MolSysViewerWidget
from .collection import _MEMBERSHIP_LOCK, Viewer


def _ensure_structure_visibility_supported(structure_indices: Any) -> None:
    if is_all(structure_indices):
        return
    raise NotImplementedError('Per-structure visibility is not supported yet; pass structure_indices="all".')


class VisibilityMixin:
    @signal(tags=["visibility"])
    @digest()
    def show(
        self,
        *,
        force: bool = False,
        skip_digestion: bool = False,
        viewer_mode: str | None = None,
        controls_mode: str | None = None,
        panel_mode_style: str | None = None,
        height: str | None = None,
    ):
        """Display the new collection of a detached view or pin an owned view.

        Put `view.show()` at the end of a notebook cell. Repeated requests
        return `None` while that output is opening or displayed. Use
        `force=True` to open a fresh output.
        """
        if viewer_mode is not None or controls_mode is not None or panel_mode_style is not None:
            self._apply_view_modes(
                viewer_mode=viewer_mode,
                controls_mode=controls_mode,
                panel_mode_style=panel_mode_style,
            )
        if height is not None:
            self._display_settings.layout.height = height

        with _MEMBERSHIP_LOCK:
            if self.closed or (self._already_shown and not force):
                return None
            if self._widget is None or isinstance(self._widget, MolSysViewerWidget):
                owner = self._viewer
                if owner is None:
                    owner = Viewer(self, skip_digestion=True)
                    try:
                        output = owner.show(skip_digestion=True)
                    except BaseException:
                        owner.close(skip_digestion=True)
                        raise
                    owner._implicit_origin = self
                    return output
                if (
                    not force
                    and owner._implicit_origin is self
                    and owner._presentation is not None
                    and owner._presentation.requested
                ):
                    return None
            output = self._display_output()
            if isinstance(self._widget, MolSysViewerWidget):
                output._retained_source = self
            self._already_shown = True
            return output

    @signal(tags=["visibility"])
    @digest()
    def focus_with_fade(
        self,
        selection: str | Any = "all",
        *,
        fade: float = 0.85,
        structure_indices: str | Any = "all",
        syntax: str = "MolSysMT",
        skip_digestion: bool = False,
    ):
        """Soft spotlight: fade everything *outside* `selection` to `fade`
        transparency while keeping the selection fully opaque. Unlike ``isolate``
        it hides nothing — the context stays faintly visible. A generic
        focus-with-fade primitive (e.g. to expose a buried cavity without a
        clipping plane). ``selection`` may be a MolSysMT expression or an explicit
        list of atom indices. Pass ``selection='all'`` or ``fade<=0`` to clear.
        """
        _ensure_structure_visibility_supported(structure_indices)
        if self._molsys is None:
            return

        if (isinstance(selection, str) and is_all(selection)) or fade <= 0:
            self._send({"op": "set_focus_fade", "options": {"focus_atom_indices": None, "fade": 0.0}})
            return

        if isinstance(selection, str):
            atom_indices = msm.select(self._molsys, selection=selection, syntax=syntax, skip_digestion=True)
        else:
            atom_indices = list(selection)

        self._send(
            {
                "op": "set_focus_fade",
                "options": {"focus_atom_indices": [int(i) for i in atom_indices], "fade": float(fade)},
            }
        )


VisibilityMixin.__module__ = "molsysviewer.viewer"
for _name, _value in VisibilityMixin.__dict__.items():
    if callable(_value):
        try:
            _value.__module__ = "molsysviewer.viewer"
        except Exception as exc:
            emit_suppressed_exception(
                "VisibilityMixin.__module_assignment__",
                exc,
                context={"callable": _name},
            )
