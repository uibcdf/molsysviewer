"""Helpers to render custom links/cylinders."""

from __future__ import annotations

import json
from bisect import bisect_left
from typing import Iterable, Sequence

from smonitor import signal

from .. import pyunitwizard as puw
from .._private.argdigest import digest
from ..colors import colors as global_colors
from ..colors import normalize_color
from ..geometry import MOLECULAR_SYSTEM, VIEWER_LOCAL, _indexed_edge_pairs
from ..scene_history import records_scene_history
from ._registry import register_shape_layer

_LINK_SPACES = ("source", MOLECULAR_SYSTEM, VIEWER_LOCAL)


def _resolve_link_pairs(view, pairs, space):
    """Project only the requested endpoints through the recorded source runs."""
    if space not in _LINK_SPACES:
        raise ValueError(f"Unsupported atom_index_space {space!r} for indexed links.")
    if not pairs or view.molsys is None:
        raise ValueError("Indexed links require atom_pairs and a loaded molecular system.")
    endpoints = sorted({atom for pair in pairs for atom in pair})
    if space == VIEWER_LOCAL:
        if endpoints[0] < 0 or endpoints[-1] >= view.molsys.get_n_atoms():
            raise ValueError("An indexed link endpoint is outside the displayed atom axis.")
        return [pair.copy() for pair in pairs]

    records = view.load_blocks
    if len(records) != 1:
        raise ValueError("Source links require exactly one source. Use viewer_local for a composite system.")
    mapping = {}
    for start, local, size in records[0]["atom_map"]["runs"]:
        for i in range(bisect_left(endpoints, start), bisect_left(endpoints, start + size)):
            atom = endpoints[i]
            if atom in mapping:
                raise ValueError(f"Ambiguous correspondence for source atom {atom}.")
            mapping[atom] = local + atom - start
    for atom in endpoints:
        if atom not in mapping:
            raise ValueError(f"Source atom {atom} is missing from the displayed system.")
    return [[mapping[a], mapping[b]] for a, b in pairs]


def _link_refs(refs, count):
    values = list(refs)
    if len(values) != count:
        raise ValueError(f"Expected {count} entity_refs, got {len(values)}")
    if not all(isinstance(ref, dict) for ref in values):
        raise TypeError("Each indexed link reference must be a JSON object.")
    return json.loads(json.dumps(values, allow_nan=False))


def _validate_restored_links(view, options):
    """Check saved rows in place. Extraction can change the axis after submission."""
    if not any(key in options for key in ("atom_index_space", "source_atom_pairs", "entity_refs")):
        return
    if options.get("atom_index_space") not in _LINK_SPACES or options.get("mode") != "atom-indices":
        raise ValueError("Invalid indexed link mode or atom_index_space.")
    local = _indexed_edge_pairs(options.get("atom_pairs", []))
    source = _indexed_edge_pairs(options.get("source_atom_pairs", []))
    if len(source) != len(local):
        raise ValueError("Indexed link source_atom_pairs must match atom_pairs.")
    _resolve_link_pairs(view, local, VIEWER_LOCAL)
    if "entity_refs" in options:
        options["entity_refs"] = _link_refs(options["entity_refs"], len(local))


class LinkShapes:
    def __init__(self, view) -> None:
        self._view = view

    @staticmethod
    def _to_pair_list(pairs: Iterable[Sequence[int]] | None, expected_len: int = 2) -> list[list[int]]:
        if pairs is None:
            return []
        normalized: list[list[int]] = []
        for pair in pairs:
            if len(pair) != expected_len:
                raise ValueError(f"Each pair must have length {expected_len}, got {len(pair)}")
            normalized.append([int(pair[0]), int(pair[1])])
        return normalized

    @staticmethod
    def _to_coord_pairs(coords: Iterable[Sequence[Sequence[float]]] | None) -> list[list[list[float]]]:
        if coords is None:
            return []

        # Internal length representation is nanometers; convert to the Mol*
        # angstrom wire format at this edge (bare values are treated as nm).
        coords_raw = puw.get_value(coords, to_unit="angstroms")

        normalized: list[list[list[float]]] = []
        for pair in coords_raw:
            if len(pair) != 2:
                raise ValueError("Each entry in coordinate_pairs must have two points (start, end)")
            start, end = pair
            if len(start) != 3 or len(end) != 3:
                raise ValueError("Each point must have 3 coordinates (x, y, z)")
            normalized.append(
                [[float(start[0]), float(start[1]), float(start[2])], [float(end[0]), float(end[1]), float(end[2])]]
            )
        return normalized

    @staticmethod
    def _to_coord_pairs_raw(coords: Iterable | None) -> list[list[list[float]]]:
        """Like _to_coord_pairs but skips puw conversion — for raw Angstrom data."""
        if coords is None:
            return []
        normalized: list[list[list[float]]] = []
        for pair in coords:
            if len(pair) != 2:
                raise ValueError("Each entry must have two points (start, end)")
            start, end = pair
            normalized.append(
                [[float(start[0]), float(start[1]), float(start[2])], [float(end[0]), float(end[1]), float(end[2])]]
            )
        return normalized

    @staticmethod
    def _normalize_optional_list(values, n, cast):
        if values is None:
            return None
        if isinstance(values, (str, bytes)):
            return [cast(values)] * n
        try:
            seq = list(values)
        except TypeError:
            return [cast(values)] * n
        if len(seq) not in (1, n):
            raise ValueError(f"Expected 1 or {n} values, got {len(seq)}")
        if len(seq) == 1:
            return [cast(seq[0])] * n
        return [cast(v) for v in seq]

    @signal(tags=["shape", "link"])
    @digest()
    @records_scene_history
    def add_links(
        self,
        *,
        atom_pairs: Iterable[Sequence[int]] | None = None,
        atom_index_space: str | None = None,
        entity_refs: Iterable[dict] | None = None,
        coordinate_pairs: Iterable[Sequence[Sequence[float]]] | None = None,
        structure_coordinate_pairs: Iterable | None = None,
        radius="0.2 nm",
        color: int | Sequence[int] = 0x4499FF,
        radii=None,
        colors=None,
        pocket_ids: Sequence[int | str] | None = None,
        chain_ids: Sequence[str] | None = None,
        color_by: str | None = None,
        color_scheme: str | None = None,
        color_table: dict | None = None,
        color_mode: str = "link",
        alpha: float = 1.0,
        radial_segments: int | None = None,
        tag: str | None = None,
        layer_tag: str | None = None,
        skip_digestion: bool = False,
    ):
        """Add cylinders/bars connecting pairs of points or atoms.

        Parameters
        ----------
        atom_pairs
            Pairs of atom indices (0-based) to connect. If provided, the current
            coordinates of the loaded structure are used.
        atom_index_space
            Use ``source`` or ``molecular_system`` for one original input,
            or ``viewer_local`` for displayed indices. Legacy calls use local indices.
        entity_refs
            Optional JSON object per atom pair. A pick returns the corresponding
            object, the submitted pair and its space alongside displayed indices.
        coordinate_pairs
            Lista de pares de coordenadas [[x1, y1, z1], [x2, y2, z2]].
        radii, colors
            Scalars or lists (one per link) for radius and color.
        pocket_ids, chain_ids
            Optional identifiers to color by pocket or chain.
        color_by
            Preferred categorical color driver for the new API surface.
            Currently `"link"`, `"pocket"`, or `"chain"`.
        color_scheme
            Optional categorical color scheme name resolved through the Python
            color registry.
        color_table
            Optional explicit mapping for categorical colors.
        color_mode
            Legacy alias for `color_by`.
        alpha
            Global alpha (0-1).
        radial_segments
            Cylinder radial segments (>=3). Default is 16.
        tag
            Optional tag for the Mol* state node.
        """

        import warnings

        if radii is not None:
            warnings.warn("'radii' is deprecated; use 'radius'.", DeprecationWarning, stacklevel=2)
            radius = radii
        if colors is not None:
            warnings.warn("'colors' is deprecated; use 'color'.", DeprecationWarning, stacklevel=2)
            color = colors

        coordinate_pairs_list = self._to_coord_pairs(coordinate_pairs)
        traced = atom_index_space is not None or entity_refs is not None
        atom_pairs_list = (
            _indexed_edge_pairs(atom_pairs) if traced and atom_pairs is not None else self._to_pair_list(atom_pairs)
        )

        structures_list: list | None = None
        if structure_coordinate_pairs is not None:
            structures_list = [
                self._to_coord_pairs_raw(fcp) if fcp is not None else None for fcp in structure_coordinate_pairs
            ]
            if not coordinate_pairs_list and structures_list and structures_list[0] is not None:
                coordinate_pairs_list = structures_list[0]

        if not coordinate_pairs_list and not atom_pairs_list:
            raise ValueError("You must provide coordinate_pairs or atom_pairs")

        n_links = len(coordinate_pairs_list) if coordinate_pairs_list else len(atom_pairs_list)
        identity = {}
        if traced:
            space = VIEWER_LOCAL if atom_index_space is None else atom_index_space
            if structures_list is not None:
                raise ValueError("Indexed links do not support structure_coordinate_pairs.")
            if coordinate_pairs_list and len(coordinate_pairs_list) != len(atom_pairs_list):
                raise ValueError("Indexed link coordinates must match atom_pairs.")
            identity = {"atom_index_space": space, "source_atom_pairs": atom_pairs_list}
            atom_pairs_list = _resolve_link_pairs(self._view, atom_pairs_list, space)
            if entity_refs is not None:
                identity["entity_refs"] = _link_refs(entity_refs, n_links)

        # Extract raw magnitudes in Angstroms (wire format for Mol*)
        radii_raw = puw.get_value(radius, to_unit="angstroms")
        radii_list = self._normalize_optional_list(radii_raw, n_links, float)
        colors_list = self._normalize_optional_list(color, n_links, normalize_color)
        pocket_ids_list = self._normalize_optional_list(pocket_ids, n_links, lambda v: v)
        chain_ids_list = self._normalize_optional_list(chain_ids, n_links, str)
        color_registry = getattr(self._view, "colors", global_colors)
        resolved_color_by = color_by or color_mode
        normalized_color_table = None
        dynamic_categories = None
        if resolved_color_by == "chain" and chain_ids_list is not None:
            dynamic_categories = [str(item) for item in chain_ids_list]
        elif resolved_color_by == "pocket" and pocket_ids_list is not None:
            dynamic_categories = [str(item) for item in pocket_ids_list]
        if color_table is not None:
            normalized_color_table = {
                str(key): color_registry.normalize_color(value) for key, value in color_table.items()
            }
        elif color_scheme is not None:
            resolved_scheme = color_registry.resolve_scheme(color_scheme, categories=dynamic_categories)
            normalized_color_table = dict(resolved_scheme.mapping)

        options: dict = {
            **identity,
            "mode": "atom-indices" if atom_pairs_list else "coordinates",
            "alpha": float(alpha),
            "color_mode": resolved_color_by,
            "color_by": resolved_color_by,
        }

        if atom_pairs_list:
            options["atom_pairs"] = atom_pairs_list
        if coordinate_pairs_list:
            options["coordinate_pairs"] = coordinate_pairs_list
        if radii_list is not None:
            options["radii"] = radii_list
        if colors_list is not None:
            options["colors"] = colors_list
        if pocket_ids_list is not None:
            options["pocket_ids"] = pocket_ids_list
        if chain_ids_list is not None:
            options["chain_ids"] = chain_ids_list
        if color_scheme is not None:
            options["color_scheme"] = color_scheme
        if normalized_color_table is not None:
            options["color_table"] = normalized_color_table
        if radial_segments is not None:
            options["radial_segments"] = int(radial_segments)
        tag = tag or self._view._next_shape_tag()  # noqa: SLF001
        layer = register_shape_layer(
            self._view,
            tag,
            layer_tag=layer_tag,
            meta={"shape_kind": "links", "shape_name": "Links"},
        )
        options["tag"] = layer.tag
        options["layer_tag"] = layer.layer_tag
        if structures_list is not None:
            options["structures_coords"] = structures_list

        self._view._send({"op": "add_network_links", "options": options})
        return layer

    @signal(tags=["shape", "link"])
    @digest()
    @records_scene_history
    def add_hbonds(
        self,
        *,
        structures,
        radius="0.1 nm",
        color: int = 0x4499FF,
        alpha: float = 0.8,
        radial_segments: int | None = None,
        tag: str | None = None,
        layer_tag: str | None = None,
        skip_digestion: bool = False,
    ):
        """Add hydrogen-bond links that vary per structure.

        Parameters
        ----------
        structures
            List indexed by structure. Each entry is either ``None`` (no
            H-bonds visible on that structure) or a list of ``[donor, acceptor]``
            atom-index pairs (0-based).  Example::

                viewer.shapes.links.add_hbonds(structures=[
                    None,
                    [[3, 7], [8, 35]],
                    None,
                    [[1, 9], [24, 27]],
                ])

        radius
            Cylinder radius (puw quantity or plain value in nm).
        color
            Default link colour as ``0xRRGGBB``.
        alpha
            Global opacity 0–1.
        radial_segments
            Cylinder facet count (default 16).
        """
        structures_list = [[[int(d), int(a)] for d, a in entry] if entry is not None else None for entry in structures]

        radius_ang = float(puw.get_value(radius, to_unit="angstroms"))

        options: dict = {
            "structures_atom_pairs": structures_list,
            "radii": [radius_ang],
            "colors": [normalize_color(color)],
            "alpha": float(alpha),
        }
        if radial_segments is not None:
            options["radial_segments"] = int(radial_segments)

        tag = tag or self._view._next_shape_tag()  # noqa: SLF001
        layer = register_shape_layer(
            self._view,
            tag,
            layer_tag=layer_tag,
            meta={"shape_kind": "links", "shape_name": "H-bonds"},
        )
        options["tag"] = layer.tag
        options["layer_tag"] = layer.layer_tag

        self._view._send({"op": "add_hbonds", "options": options})
        return layer
