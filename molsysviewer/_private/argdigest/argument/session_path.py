from .path import digest_path


def digest_session_path(session_path, caller=None):
    return digest_path(session_path, caller=caller)
