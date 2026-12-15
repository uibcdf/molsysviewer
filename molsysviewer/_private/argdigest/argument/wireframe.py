from ...exceptions import ArgumentError


def digest_wireframe(wireframe, caller=None):
    if wireframe is None and caller and caller.endswith(".set_pocket_display"):
        return None
    if isinstance(wireframe, bool):
        return wireframe
    raise ArgumentError("wireframe", value=wireframe, caller=caller, message=None)
