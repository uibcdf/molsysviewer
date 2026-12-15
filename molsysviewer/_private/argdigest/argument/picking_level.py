from ...exceptions import ArgumentError

PICKING_LEVELS = ("atom", "group", "chain", "entity")


def digest_picking_level(picking_level, caller=None):
    if isinstance(picking_level, str) and picking_level in PICKING_LEVELS:
        return picking_level
    raise ArgumentError(
        "picking_level", value=picking_level, caller=caller, message="Choose atom, group, chain or entity."
    )
