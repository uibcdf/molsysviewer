from depdigest import dep_digest

from molsysviewer._private.exceptions import ArgumentError


def digest_cmap(cmap, caller=None):
    if cmap is None:
        return None
    return _digest_matplotlib_map(cmap, "cmap", caller)


@dep_digest("matplotlib")
def _digest_matplotlib_map(cmap, argument, caller):
    # Imported here, not at module level: ArgDigest loads every digester in this
    # package when it initializes, so a top-level import made any digested call pay
    # for a heavy library that most calls never need.
    from matplotlib.colors import LinearSegmentedColormap
    from matplotlib.pyplot import colormaps

    if isinstance(cmap, str):
        if cmap in colormaps:
            return colormaps[cmap]

    if isinstance(cmap, LinearSegmentedColormap):
        return cmap

    raise ArgumentError(argument, value=cmap, caller=caller, message=None)
