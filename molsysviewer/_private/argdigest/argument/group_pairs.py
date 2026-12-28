from collections.abc import Mapping, Set
from numbers import Integral

from ...exceptions import ArgumentError


def digest_group_pairs(group_pairs, caller=None):
    """Normalize explicit, one-to-one primary-to-reference group indices."""
    pairs = []
    try:
        if isinstance(group_pairs, (str, bytes, Mapping, Set)):
            raise ValueError
        for row in group_pairs:
            if isinstance(row, (str, bytes, Mapping, Set)):
                raise ValueError
            left, right = row
            if any(isinstance(i, bool) or not isinstance(i, Integral) or i < 0 for i in (left, right)):
                raise ValueError
            pairs.append([int(left), int(right)])
        if not pairs or any(len(set(column)) != len(pairs) for column in zip(*pairs, strict=True)):
            raise ValueError
    except (TypeError, ValueError) as error:
        raise ArgumentError(
            "group_pairs",
            value=group_pairs,
            caller=caller,
            message="Supply a nonempty one-to-one list of [primary group index, reference group index] rows.",
        ) from error
    return sorted(pairs)
