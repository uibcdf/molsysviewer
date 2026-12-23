from molsysviewer._private.exceptions import ArgumentError


def digest_destination(destination, caller=None):
    from molsysviewer.viewer import Viewer

    if isinstance(destination, Viewer):
        return destination
    raise ArgumentError("destination", value=destination, caller=caller, message="expected a Viewer")
