from molsysviewer._private.exceptions import ArgumentError


def digest_reason(reason, caller=None):
    if isinstance(reason, str) and reason.strip():
        return reason
    raise ArgumentError("reason", value=reason, caller=caller, message="expected a non-empty reason")
