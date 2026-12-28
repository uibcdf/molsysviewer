from .._shared import check_publication_asset


def digest_molecular_png(molecular_png, caller=None):
    return check_publication_asset("molecular_png", molecular_png, caller)
