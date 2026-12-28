from ...exceptions import ArgumentError


def digest_margin_mm(margin_mm, caller=None):
    if type(margin_mm) in (int, float) and 0 <= margin_mm <= 500:
        return margin_mm
    raise ArgumentError("margin_mm", value=margin_mm, caller=caller, message=" Choose a margin from 0 to 500 mm.")
