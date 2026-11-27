from ...exceptions import ArgumentError


def digest_canvas(canvas, caller=None):
    if isinstance(canvas, str) and canvas in {"primary", "popup"}:
        return canvas
    raise ArgumentError("canvas", value=canvas, caller=caller, message="Choose 'primary' or 'popup'.")
