from ...exceptions import ArgumentError


def digest_standards(standards, caller=None):
    from argdigest.core.caller import caller_matches

    if standards is None and caller_matches(caller, "molsysviewer.config.set_default_standard_units"):
        return None
    if isinstance(standards, str):
        items = [item.strip() for item in standards.split(",") if item.strip()]
        if items:
            return items
    elif isinstance(standards, (list, tuple, set)):
        items = list(standards)
        if all(isinstance(item, str) for item in items):
            return items
    raise ArgumentError("standards", value=standards, caller=caller, message=None)
