from ...exceptions import ArgumentError


def digest_reference_set(reference_set, caller=None):
    from molsysviewer.interactions import InteractionSet

    if not isinstance(reference_set, InteractionSet):
        raise ArgumentError("reference_set", value=reference_set, caller=caller, message="Expected an InteractionSet.")
    return reference_set
