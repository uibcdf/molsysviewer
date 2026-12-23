"""Validate the path for resumable prepared Movie renders."""

from .directory import _directory_path


def digest_work_dir(work_dir, caller=None):
    return _directory_path(work_dir, "work_dir", caller)
