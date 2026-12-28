from .._shared import check_publication_asset


def digest_annotations(annotations, caller=None):
    return check_publication_asset("annotations", annotations, caller, optional=True)
