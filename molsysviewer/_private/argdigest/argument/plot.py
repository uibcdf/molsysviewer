from .._shared import check_publication_asset


def digest_plot(plot, caller=None):
    return check_publication_asset("plot", plot, caller, optional=True)
