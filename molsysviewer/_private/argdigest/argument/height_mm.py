from ...exceptions import ArgumentError


def digest_height_mm(height_mm, caller=None):
    if height_mm is None or (type(height_mm) in (int, float) and 0 < height_mm <= 500):
        return height_mm
    raise ArgumentError("height_mm", value=height_mm, caller=caller, message=" Choose a positive height up to 500 mm.")
