from ...exceptions import ArgumentError


def digest_missing_color(missing_color, caller=None):
    from molsysviewer.colors import normalize_color

    try:
        return normalize_color(missing_color)
    except (TypeError, ValueError) as exc:
        raise ArgumentError("missing_color", value=missing_color, caller=caller) from exc
