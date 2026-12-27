from ...exceptions import ArgumentError


def digest_sync_cameras(sync_cameras, caller=None):
    if sync_cameras is None and caller and caller.endswith(".update_structure_comparison"):
        return None
    if isinstance(sync_cameras, bool):
        return sync_cameras
    raise ArgumentError("sync_cameras", value=sync_cameras, caller=caller)
