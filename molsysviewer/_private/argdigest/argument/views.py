from molsysviewer._private.exceptions import ArgumentError


def digest_views(views, caller=None):
    """Validate a sequence of MolSysView instances."""
    from molsysviewer.viewer import MolSysView

    empty_constructor = caller in ("molsysviewer.viewer.__init__", "molsysviewer.viewer.collection.__init__")
    if not isinstance(views, (list, tuple)) or (not views and not empty_constructor):
        raise ArgumentError("views", value=views, caller=caller, message=None)

    if not all(isinstance(view, MolSysView) for view in views):
        raise ArgumentError("views", value=views, caller=caller, message=None)

    return list(views)
