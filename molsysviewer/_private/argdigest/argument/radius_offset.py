from .._quantity import digest_length_quantity


def digest_radius_offset(radius_offset, caller=None):
    if radius_offset is None:
        return None
    return digest_length_quantity(radius_offset, "radius_offset", caller=caller)
