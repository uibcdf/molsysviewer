from collections.abc import Sequence

from ...exceptions import ArgumentError


def digest_points(points, caller=None):
    if isinstance(points, Sequence) and not isinstance(points, (str, bytes)):
        return points
    raise ArgumentError("points", value=points, caller=caller, message="Expected ordered result point records.")
