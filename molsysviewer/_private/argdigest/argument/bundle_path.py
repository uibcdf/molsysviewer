from pathlib import Path

from ...exceptions import ArgumentError


def digest_bundle_path(bundle_path, caller=None):
    if bundle_path is None and caller == "molsysviewer.figures.compose_views":
        return None
    if isinstance(bundle_path, (str, Path)) and Path(bundle_path).suffix.lower() == ".zip":
        return str(bundle_path)
    raise ArgumentError("bundle_path", value=bundle_path, caller=caller, message=" Choose a .zip file.")
