from molsysviewer._pyunitwizard import puw

from ...exceptions import ArgumentError


def digest_plane_point(plane_point, caller=None):
    if puw.is_quantity(plane_point) and puw.check(plane_point, dimensionality={"[L]": 1}):
        return plane_point
    raise ArgumentError("plane_point", value=plane_point, caller=caller, message="Supply a position with length units.")
