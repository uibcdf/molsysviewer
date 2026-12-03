from .camera_snapshot import digest_camera_snapshot


def digest_reference_camera(reference_camera, caller=None):
    return digest_camera_snapshot(reference_camera, caller=caller)
