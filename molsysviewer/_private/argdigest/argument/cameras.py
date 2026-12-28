from ...exceptions import ArgumentError


def digest_cameras(cameras, caller=None):
    if cameras in ("shared", "saved"):
        return cameras
    raise ArgumentError("cameras", value=cameras, caller=caller, message=" Choose shared or saved cameras.")
