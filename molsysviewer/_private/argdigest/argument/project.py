from ...exceptions import ArgumentError


def digest_project(project, caller=None):
    from ....viewer import Viewer

    if isinstance(project, Viewer):
        return project
    raise ArgumentError("project", value=project, caller=caller, message=" Supply an msv.Viewer.")
