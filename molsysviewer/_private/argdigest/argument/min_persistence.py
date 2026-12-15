"""Validate a minimum fraction of evaluated structure weight."""

import numpy as np

from ...exceptions import ArgumentError


def digest_min_persistence(min_persistence, caller=None):
    if min_persistence is None:
        return None
    if (
        isinstance(min_persistence, (int, float, np.integer, np.floating))
        and not isinstance(min_persistence, bool)
        and 0 <= min_persistence <= 1
    ):
        return float(min_persistence)
    raise ArgumentError("min_persistence", value=min_persistence, caller=caller)
