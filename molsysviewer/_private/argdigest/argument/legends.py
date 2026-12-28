from ...exceptions import ArgumentError


def digest_legends(legends, caller=None):
    if legends in ("independent", "shared"):
        return legends
    raise ArgumentError("legends", value=legends, caller=caller, message=" Choose independent or shared legends.")
