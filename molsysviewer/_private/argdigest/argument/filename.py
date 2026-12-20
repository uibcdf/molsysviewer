from os import PathLike, fspath

from ...exceptions import ArgumentError


def digest_filename(filename, caller=None):

    if caller in {
        "molsysviewer.exports.figure_bundle",
        "molsysviewer.exports.show_cycles_still",
        "molsysviewer.exports.configure_cycles_still",
        "molsysviewer.figures.read_figure_evidence",
    }:
        if isinstance(filename, PathLike):
            return fspath(filename)
        if filename is None and caller.endswith("figure_bundle"):
            return None

    if caller and caller.startswith("molsysviewer.interactions.") and isinstance(filename, PathLike):
        return fspath(filename)

    if isinstance(filename, str):
        return filename

    raise ArgumentError("filename", value=filename, caller=caller, message=None)
