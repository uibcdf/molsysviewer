"""Validate the output format accepted by each Movie exporter.

The legacy exporter validates the hint and selects its writer from the output
path. The asynchronous exporter accepts an explicit format and infers it from
the suffix when the format is omitted.
"""

from molsysviewer._private.exceptions import ArgumentError

MOVIE_FORMATS = ("mp4", "gif", "webm")


def digest_format(format, caller=None):  # noqa: A002 — the public argument is named `format`
    from argdigest.core.caller import caller_matches

    formats = (
        ("mp4", "webm", "pngs", "html")
        if caller_matches(caller, "molsysviewer.viewer.movie.export_async")
        else MOVIE_FORMATS
    )
    if format is None:
        return None
    if isinstance(format, str) and format.strip().lower() in formats:
        return format.strip().lower()
    raise ArgumentError(
        "format",
        value=format,
        caller=caller,
        message=f"expected one of {', '.join(formats)}",
    )
