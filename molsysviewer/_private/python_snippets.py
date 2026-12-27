"""Format portable Python literals for the public operations shown in Studio."""

import json
from dataclasses import dataclass
from keyword import iskeyword
from typing import Literal, get_args

_Target = Literal[
    "FigureSpec",
    "Style",
    "region.set_representation",
    "view.active_selection.set",
    "view.active_selection.set_picking_level",
    "view.annotations.add",
    "view.camera.set_snapshot",
    "view.import_state",
    "view.measurements.add_distance",
    "view.measurements.add_angle",
    "view.measurements.add_dihedral",
    "view.measurements.hide",
    "view.movie.from_dict",
    "view.player.go_to_structure",
    "view.regions.add",
    "view.regions.set_tag",
    "view.selections.add",
    "view.whole.set_color",
    "view.whole.set_representation",
]


def python_data(value):
    """Return plain literal data without calling repr on application objects."""
    return json.loads(json.dumps(value, allow_nan=False))


@dataclass(frozen=True, slots=True)
class PythonOperation:
    """A fixed public call with detached, literal arguments. Only render on demand."""

    target: _Target
    _arguments: str

    def __init__(self, target: _Target, args=(), kwargs=None):
        if type(target) is not str or target not in get_args(_Target):
            raise ValueError("This operation has no public Copy Python equivalent.")
        object.__setattr__(self, "target", target)
        object.__setattr__(self, "_arguments", json.dumps([args, kwargs or {}], allow_nan=False))

    def render(self) -> str:
        args, kwargs = json.loads(self._arguments)
        arguments = [repr(value) for value in args]
        remaining = {}
        for name, value in kwargs.items():
            if name.isascii() and name.isidentifier() and not iskeyword(name):
                arguments.append(f"{name}={value!r}")
            else:
                remaining[name] = value
        if remaining:
            arguments.append(f"**{remaining!r}")
        return f"{self.target}({', '.join(arguments)})"


def python_call(target: _Target, args=(), kwargs=None) -> str:
    return PythonOperation(target, args, kwargs).render()


def python_state_fragment(**records) -> str:
    """Keep resolved identities that a convenience constructor would choose anew."""
    from ..viewer.state import STATE_VERSION

    return python_call("view.import_state", ({"version": STATE_VERSION, **records},), {"clear_first": False})
