"""Viewer entrypoint; importing a leaf utility does not initialize the facade."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .collection import Viewer
    from .core import MolSysView

__all__ = ["MolSysView", "Viewer"]


def __getattr__(name):
    if name == "MolSysView":
        from .core import MolSysView

        globals()[name] = MolSysView
        return MolSysView
    if name == "Viewer":
        from .collection import Viewer

        globals()[name] = Viewer
        return Viewer
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
