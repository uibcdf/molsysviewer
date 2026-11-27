from ...exceptions import ArgumentError


def digest_placement_id(placement_id, caller=None):
    if isinstance(placement_id, str) and placement_id:
        return placement_id
    raise ArgumentError("placement_id", value=placement_id, caller=caller, message="Expected a placement draft ID.")
