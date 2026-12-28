from ...exceptions import ArgumentError
from .weights import digest_weights


def digest_reference_weights(reference_weights, caller=None):
    try:
        return digest_weights(reference_weights, caller=caller)
    except ArgumentError as error:
        raise ArgumentError("reference_weights", value=reference_weights, caller=caller) from error
