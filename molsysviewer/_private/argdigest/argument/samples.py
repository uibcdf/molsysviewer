"""`samples` is how many colours to draw from a continuous palette.

A positive integer. Zero or a negative count produces a palette with no colours, and the
failure surfaces far away: `resolve_scheme` indexes `palette.colors[idx % len(...)]`, so an
empty palette raises `ZeroDivisionError` from inside a colour lookup, naming neither the
palette nor the call that registered it.
"""

from molsysviewer._private.exceptions import ArgumentError


def digest_samples(samples, caller=None):
    if caller == "molsysviewer.figures.compose_views":
        if samples is None or (type(samples) is int and 1 <= samples <= 4096):
            return samples
        raise ArgumentError("samples", value=samples, caller=caller, message=" Choose 1 to 4096 Cycles samples.")
    cycles = caller in {
        "molsysviewer.exports.configure_cycles_still",
        "molsysviewer.exports.configure_live_cycles_still",
        "molsysviewer.viewer.movie.export_cycles_async",
        "molsysviewer.viewer.movie.configure_structural_cycles",
    }
    purpose = "Cycles samples" if cycles else "palette samples"
    if isinstance(samples, bool) or not isinstance(samples, int):
        raise ArgumentError("samples", value=samples, caller=caller, message=f"expected a whole number of {purpose}")
    if samples < 1:
        raise ArgumentError(
            "samples",
            value=samples,
            caller=caller,
            message="a palette needs at least one sample"
            if purpose == "palette samples"
            else "expected at least one Cycles sample",
        )
    return samples
