"""Validate the path to a structural Cycles Movie project archive."""

from .path import digest_path


def digest_projects_path(projects_path, caller=None):
    return digest_path(projects_path, caller=caller)
