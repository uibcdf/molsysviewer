from ...exceptions import ArgumentError


def digest_shape_reference(shape_reference, caller=None):
    if isinstance(shape_reference, str) and shape_reference.strip():
        return shape_reference
    raise ArgumentError(
        "shape_reference", value=shape_reference, caller=caller, message="Expected an opaque shape reference."
    )
