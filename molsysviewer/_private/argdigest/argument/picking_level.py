from ...exceptions import ArgumentError


def digest_picking_level(picking_level, caller=None):
    if isinstance(picking_level, str) and picking_level in {"group", "atom"}:
        return picking_level
    raise ArgumentError("picking_level", value=picking_level, caller=caller, message="Choose atom or group.")
