from .path import digest_path


def digest_blender_executable(blender_executable, caller=None):
    if blender_executable is None:
        return None
    return digest_path(blender_executable, caller=caller)
