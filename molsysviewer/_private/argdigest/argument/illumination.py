from ...exceptions import ArgumentError
from ...image_illumination import normalize_illumination


def digest_illumination(illumination, caller=None):
    try:
        return normalize_illumination(illumination)
    except ValueError as exc:
        raise ArgumentError("illumination", value=illumination, caller=caller, message=str(exc)) from exc
