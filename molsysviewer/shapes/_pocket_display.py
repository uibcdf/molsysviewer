"""Translate live pocket controls to the two existing Gaussian drawing protocols."""

from math import isfinite
from numbers import Real

from .. import pyunitwizard as puw


def pocket_display(op, options):
    """Expose requested grid lengths in the renderer's fixed angstrom unit."""
    wall = op == "add_pocket_surface"
    grid = (options.get("grid") or {}) if wall else options

    def setting(name, default):
        # Older exports may contain explicit nulls. Preserve real zeros.
        value = grid.get(name)
        return default if value is None else value

    spacing = setting("resolution", 1.0)
    if wall:
        return {
            "grid_spacing": {"magnitude": spacing, "unit": "angstrom"},
            "smoothing": setting("smoothness", 1.5),
            "radius_offset": {"magnitude": setting("radius_offset", 0.0), "unit": "angstrom"},
        }
    # Match the floors used by buildPocketBlobField and preparePocketBlobData.
    return {
        "grid_spacing": {"magnitude": max(0.25, spacing), "unit": "angstrom"},
        "smoothing": max(0.1, setting("smoothing", 1.0)),
        "wireframe": bool(options.get("wireframe")),
        "wireframe_size": max(0.1, setting("wireframe_size", 1.0)),
    }


def _number(name, value, minimum, maximum=None):
    if isinstance(value, bool) or not isinstance(value, Real) or not isfinite(value):
        raise ValueError(f"{name} requires a finite scalar.")
    if value < minimum or (maximum is not None and value > maximum):
        limit = f"between {minimum} and {maximum}" if maximum is not None else f"at least {minimum}"
        raise ValueError(f"{name} must be {limit}.")
    return float(value)


def pocket_updates(message, *, grid_spacing, smoothing, radius_offset, wireframe, wireframe_size):
    """Validate the whole edit before replacing one drawing message."""
    op = message["op"]
    if op not in ("add_pocket_surface", "add_pocket_blob"):
        raise NotImplementedError("set_pocket_display requires a pocket blob or surface.")
    wall = op == "add_pocket_surface"
    if wall and (wireframe is not None or wireframe_size is not None):
        raise ValueError("Only pocket blobs support wireframe controls.")
    if not wall and radius_offset is not None:
        raise ValueError("Only pocket surfaces support radius_offset.")

    changes = {}
    if grid_spacing is not None:
        spacing = puw.get_value(grid_spacing, to_unit="angstrom")
        changes["resolution"] = _number("grid_spacing in angstroms", spacing, 0.1 if wall else 0.25, 20)
    if smoothing is not None:
        changes["smoothness" if wall else "smoothing"] = _number("smoothing", smoothing, 1.0 if wall else 0.1, 3)
    if radius_offset is not None:
        offset = puw.get_value(radius_offset, to_unit="angstrom")
        changes["radius_offset"] = _number("radius_offset in angstroms", offset, 0, 10)
    if wireframe is not None:
        if not isinstance(wireframe, bool):
            raise ValueError("wireframe requires a boolean.")
        changes["wireframe"] = wireframe
    if wireframe_size is not None:
        changes["wireframe_size"] = _number("wireframe_size", wireframe_size, 0.1)
    if not changes:
        raise ValueError("Supply at least one pocket display setting.")
    if wall:
        return {"grid": {**(message["options"].get("grid") or {}), **changes}}
    return changes
