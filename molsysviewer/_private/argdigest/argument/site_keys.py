from collections.abc import Sequence

from ...exceptions import ArgumentError


def digest_site_keys(site_keys, caller=None):
    if site_keys is None or (isinstance(site_keys, Sequence) and not isinstance(site_keys, (str, bytes))):
        return site_keys
    raise ArgumentError(
        "site_keys", value=site_keys, caller=caller, message="Expected an ordered sequence of site keys."
    )
