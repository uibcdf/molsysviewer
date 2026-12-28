"""Offer saved sets on this View and the requesting notebook collection only."""

from ..collection import _MEMBERSHIP_LOCK
from .comparison_tabs import _available, _choices, _digest

_CHANGED = "The interface or its source changed. Refresh the sets before comparing."


def _primary(view, content):
    row = next((item for item in view.interactions.records() if item["tag"] == content.get("tag")), None)
    if (
        not row
        or row["broken"]
        or not _available(view)
        or type(content.get("system_revision")) is not int
        or content.get("system_revision") != view.interactions._system_revision
        or any(content.get(key) != row[key] for key in ("analysis_name", "analysis_revision", "query_revision"))
    ):
        raise ValueError(_CHANGED)
    return row


def _sources(view, content):
    yield view, "This view", None
    if content.get("tab") is not None:
        with _MEMBERSHIP_LOCK:
            choices = list(_choices(view, content))
        for source, _, row in choices:
            yield source, row["label"], row["token"]


def _sets(source, label, token):
    for item in source.interactions.records():
        if item["broken"]:
            continue
        identity = [item[key] for key in ("tag", "analysis_name", "analysis_revision", "query_revision")]
        yield (
            item["tag"],
            {
                "label": f"{label} · {item['tag']} ({item['analysis_name']})",
                "token": _digest([token, source.interactions._system_revision, identity]),
                "n_structures": int(source.player.n_structures),
            },
        )


def list_interface_sets(view, content):
    _primary(view, content)
    options = []
    for source, label, token in _sources(view, content):
        with source._system_edits._locked():
            if _available(source):
                options.extend(item for _, item in _sets(source, label, token))
    return options


def compare_interfaces(view, content):
    from ..._private.interface_comparison import comparison_files

    primary = _primary(view, content)
    for source, label, token in _sources(view, content):
        with source._system_edits._locked():
            if not _available(source):
                continue
            for tag, option in _sets(source, label, token):
                if content.get("token") != option["token"]:
                    continue
                report = view.interactions.compare_interfaces(
                    primary["tag"],
                    source.interactions[tag],
                    group_pairs=content.get("group_pairs"),
                    weights=content.get("weights"),
                    reference_weights=content.get("reference_weights"),
                )
                if source is not view:
                    with _MEMBERSHIP_LOCK:
                        if not any(
                            peer is source and row["token"] == token for peer, _, row in _choices(view, content)
                        ):
                            raise ValueError(_CHANGED)
                return comparison_files(report, limit=4 * 1024 * 1024)
    raise ValueError(_CHANGED)
