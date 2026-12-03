import numpy as np

from ...exceptions import ArgumentError


def digest_group_pair(group_pair, caller=None):
    if group_pair is None or isinstance(group_pair, (tuple, list, np.ndarray)):
        return group_pair
    raise ArgumentError("group_pair", value=group_pair, caller=caller)
