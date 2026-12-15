from __future__ import annotations

from math import isfinite
from typing import Iterable, Sequence

from smonitor import signal

from .._private.argdigest import digest
from ..scene_history import records_scene_history
from ._registry import register_shape_layer


def _normalize_mouths(mouth_atom_indices: Sequence[int] | Sequence[Sequence[int]]):
    if not isinstance(mouth_atom_indices, Sequence) or isinstance(mouth_atom_indices, (str, bytes)):
        raise TypeError("mouth_atom_indices must be a sequence of indices or sequences")

    # List of lists (normalized)
    if all(isinstance(x, Sequence) and not isinstance(x, (str, bytes)) for x in mouth_atom_indices):
        mouths = []
        for mouth in mouth_atom_indices:  # type: ignore[union-attr]
            mouths.append(_normalize_single_mouth(mouth))
        return mouths

    # Flat list -> a single mouth
    return [_normalize_single_mouth(mouth_atom_indices)]


def _normalize_single_mouth(indices: Iterable[int]):
    values = [int(i) for i in indices]
    if not values:
        raise ValueError("mouth_atom_indices entries must not be empty")
    return values


class PocketSurfaces:
    """Helpers for pocket/void surfaces based on selected atoms."""

    def __init__(self, view) -> None:
        self._view = view

    @signal(tags=["shape", "pocket"])
    @digest()
    @records_scene_history
    def add_pocket_surface(
        self,
        *,
        atom_indices: Sequence[int],
        scalars: Sequence[float] | None = None,
        grid: dict | None = None,
        alpha: float | None = None,
        iso_levels: Sequence[float] | None = None,
        iso_colors: Sequence[int] | None = None,
        iso_alphas: Sequence[float] | None = None,
        color_map: str | Sequence[int] | None = None,
        mouth_atom_indices: Sequence[int] | Sequence[Sequence[int]] | None = None,
        clip_plane: dict | None = None,
        tag: str | None = None,
        layer_tag: str | None = None,
        skip_digestion: bool = False,
    ):
        """Draw a Gaussian wall from selected atoms, optionally colored by scalar.

        Supply one finite scalar per atom in input order. Explicit iso colors
        override scalar coloring. Clip plane points are in angstroms.
        """

        if atom_indices is None or len(atom_indices) == 0:
            raise ValueError("atom_indices is required and cannot be empty")
        if scalars is not None:
            if len(scalars) != len(atom_indices) or not all(isfinite(value) for value in scalars):
                raise ValueError("scalars must contain one finite value per atom")
            if len(set(atom_indices)) != len(atom_indices):
                raise ValueError("atom_indices must be unique when assigning scalars")
        level_count = 1 if iso_levels is None else len(iso_levels)
        if not level_count:
            raise ValueError("iso_levels must not be empty")
        if iso_colors is not None and len(iso_colors) != level_count:
            raise ValueError("iso_colors must match the number of iso levels")
        if iso_alphas is not None and len(iso_alphas) != level_count:
            raise ValueError("iso_alphas must match the number of iso levels")
        if mouth_atom_indices is None and clip_plane is not None:
            normal = clip_plane["normal"]
            if not any(normal) or not all(isfinite(v) for v in (*normal, *clip_plane["point"])):
                raise ValueError("clip_plane requires a finite point and a finite nonzero normal")

        options: dict = {
            "atom_indices": [int(index) for index in atom_indices],
        }

        if scalars is not None:
            options["scalars"] = scalars
        if grid is not None:
            options["grid"] = grid
        if alpha is not None:
            options["alpha"] = alpha
        if iso_levels is not None:
            options["iso_levels"] = iso_levels
        if iso_colors is not None:
            options["iso_colors"] = iso_colors
        if iso_alphas is not None:
            options["iso_alphas"] = iso_alphas
        if color_map is not None:
            options["color_map"] = color_map

        if mouth_atom_indices is not None:
            options["mouth_atom_indices"] = _normalize_mouths(mouth_atom_indices)
        elif clip_plane is not None:
            options["clip_plane"] = clip_plane

        tag = tag or self._view._next_shape_tag()  # noqa: SLF001
        layer = register_shape_layer(self._view, tag, layer_tag=layer_tag)
        options["tag"] = layer.tag
        options["layer_tag"] = layer.layer_tag

        self._view._send(
            {
                "op": "add_pocket_surface",
                "options": options,
            }
        )
        return layer
