from molsysviewer._pyunitwizard import puw

from ...exceptions import ArgumentError

# `width` is usually a physical length (shapes, boxes),
# but iframe and widget layouts use CSS lengths such as "100%" and "480px".
_CSS_WIDTH_CALLERS = {
    "molsysviewer.tools.embed.embed_iframe",
    "molsysviewer.tools.embed_iframe",
    "molsysviewer.viewer.set_dimensions",
}


def digest_width(width, caller=None):
    if caller in {
        "molsysviewer.trajectory_plot.show",
        "molsysviewer.trajectory_plot.update",
        "molsysviewer.standalone_qt.application.create_standalone_qt0_window",
        "molsysviewer.standalone_qt.application.launch_standalone_qt0",
    }:
        if width is None:
            return None
        if isinstance(width, int) and not isinstance(width, bool) and width > 0:
            return width
        raise ArgumentError("width", value=width, caller=caller, message="expected a positive number of pixels")

    if caller in _CSS_WIDTH_CALLERS:
        if width is None:
            return None
        if isinstance(width, str) and width.strip():
            return width.strip()
        if isinstance(width, int) and not isinstance(width, bool):
            return f"{width}px"
        raise ArgumentError(
            "width",
            value=width,
            caller=caller,
            message="Invalid width format. Expected a CSS length (e.g. '100%', '480px') or a number of pixels.",
        )

    if isinstance(width, bool):
        raise ArgumentError("width", value=width, caller=caller, message=None)
    if isinstance(width, (int, float)):
        return float(width)
    if puw.is_quantity(width):
        if puw.check(width, dimensionality={"[L]": 1}):
            return puw.standardize(width)

    raise ArgumentError("width", value=width, caller=caller, message=None)
