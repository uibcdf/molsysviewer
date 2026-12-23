from molsysviewer._private.exceptions import ArgumentError


def digest_fps(fps, caller=None):
    from argdigest.core.caller import caller_matches

    if caller in {
        "molsysviewer.viewer.movie.configure_prepared_cycles",
        "molsysviewer.viewer.movie.open_prepared_cycles_preview",
        "molsysviewer.viewer.movie.export_prepared_cycles_async",
    }:
        if type(fps) is int and fps in (2, 24):
            return fps
        raise ArgumentError("fps", value=fps, caller=caller, message="choose a prepared profile at 2 or 24 fps")
    if any(
        caller_matches(caller, route)
        for route in ("molsysviewer.viewer.movie.export_async", "molsysviewer.viewer.movie.prepare_cycles_async")
    ):
        from molsysviewer.viewer._movie_sampling import frame_rate

        return frame_rate(fps)
    if fps is None:
        return None
    try:
        v = int(fps)
        if v > 0:
            return v
    except (TypeError, ValueError):
        pass
    raise ArgumentError("fps", value=fps, caller=caller, message=None)
