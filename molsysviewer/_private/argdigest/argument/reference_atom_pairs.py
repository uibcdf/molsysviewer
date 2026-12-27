from collections.abc import Mapping, Set
from numbers import Integral

from molsysviewer._private.exceptions import ArgumentError


def digest_reference_atom_pairs(reference_atom_pairs, caller=None):
    """Normalize an explicit correspondence between two loaded atom axes."""
    if reference_atom_pairs is None:
        if caller and caller.endswith(".update_structure_comparison"):
            return None
        return []
    try:
        if isinstance(reference_atom_pairs, (str, bytes, Mapping)):
            raise ValueError
        pairs = []
        for pair in reference_atom_pairs:
            if isinstance(pair, (bytes, Mapping, Set)):
                raise ValueError
            left, right = pair
            if any(isinstance(value, bool) or not isinstance(value, Integral) for value in (left, right)):
                raise ValueError
            pairs.append([int(left), int(right)])
        return pairs
    except (TypeError, ValueError) as error:
        raise ArgumentError("reference_atom_pairs", value=reference_atom_pairs, caller=caller) from error
