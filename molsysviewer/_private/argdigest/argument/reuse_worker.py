"""Validate the explicit notebook-worker reuse preference."""

from molsysviewer._private.exceptions import ArgumentError


def digest_reuse_worker(reuse_worker, caller=None):
    if type(reuse_worker) is bool:
        return reuse_worker
    raise ArgumentError("reuse_worker", value=reuse_worker, caller=caller, message="expected a boolean")
