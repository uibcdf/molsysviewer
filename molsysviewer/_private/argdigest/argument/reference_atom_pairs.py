from numbers import Integral

from molsysviewer._private.exceptions import ArgumentError


def digest_reference_atom_pairs(reference_atom_pairs, caller=None):
    """Normalize an explicit correspondence between two loaded atom axes."""
    if reference_atom_pairs is None:
        return []
    try:
        pairs = []
        for pair in reference_atom_pairs:
            left, right = pair
            if any(isinstance(value, bool) or not isinstance(value, Integral) for value in (left, right)):
                raise ValueError
            pairs.append([int(left), int(right)])
        return pairs
    except (TypeError, ValueError) as error:
        raise ArgumentError("reference_atom_pairs", value=reference_atom_pairs, caller=caller) from error
