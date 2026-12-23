"""Digest the explicit choice of a project with frozen structural geometry."""

from molsysviewer._private.exceptions import ArgumentError


def digest_frozen_geometry(frozen_geometry, caller=None):
    if type(frozen_geometry) is bool:
        return frozen_geometry
    raise ArgumentError("frozen_geometry", value=frozen_geometry, caller=caller, message="expected a boolean")
