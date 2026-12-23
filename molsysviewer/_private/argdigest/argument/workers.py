"""Validate the CPU-worker count for a prepared Cycles Movie."""

from molsysviewer._private.exceptions import ArgumentError


def digest_workers(workers, caller=None):
    if type(workers) is int and workers in (1, 2):
        return workers
    raise ArgumentError("workers", value=workers, caller=caller, message="choose one or two render workers")
