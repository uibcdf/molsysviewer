from .cmap import _digest_matplotlib_map


def digest_colormap(colormap, caller=None):
    if colormap is None:
        return None
    return _digest_matplotlib_map(colormap, "colormap", caller)
