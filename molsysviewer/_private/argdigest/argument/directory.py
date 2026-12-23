"""Validate the path that contains the prepared Movie samples."""

from os import PathLike, fspath

from molsysviewer._private.exceptions import ArgumentError


def _directory_path(value, name, caller):
    if isinstance(value, (str, PathLike)):
        path = fspath(value)
        if isinstance(path, str):
            return path
    raise ArgumentError(name, value=value, caller=caller, message="expected a directory path")


def digest_directory(directory, caller=None):
    return _directory_path(directory, "directory", caller)
