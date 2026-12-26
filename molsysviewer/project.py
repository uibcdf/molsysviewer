"""Portable collection snapshots. MSV remains the molecular member format."""

from __future__ import annotations

import asyncio
import json
import math
import os
import re
import shutil
import tempfile
import time
import zipfile
from contextlib import ExitStack
from hashlib import file_digest, sha256
from pathlib import Path
from uuid import uuid4
from warnings import warn

from smonitor import signal

from ._private.argdigest import digest
from .loaders._source_records import _source_binding
from .session import SessionFormatError, _write_session, load_session
from .viewer import View, Viewer
from .viewer.frontend_requests import FrontendRequestError
from .viewer.state import STATE_VERSION
from .viewer.visual_capture import (
    _analysis_keys,
    finish_live_capture,
    freeze_live_capture,
    prepare_live_capture,
    send_live_capture,
)

_FORMAT = "molsysviewer.project"
_VERSION = 1
_PROVIDER = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_.-]*")


def _encode(record):
    return json.dumps(record, sort_keys=True, allow_nan=False, separators=(",", ":")).encode()


def _object(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise SessionFormatError("Duplicate project field.")
    return result


def _read_json(path):
    value = json.loads(path.read_bytes(), object_pairs_hook=_object)
    if not isinstance(value, dict):
        raise SessionFormatError("Expected a project JSON object.")
    _encode(value)
    return value


def _binding(view):
    if view.molsys is None:
        return None
    return {
        **_source_binding(view.molsys, view._structure_identity()),
        "chemical_state": view.chemical_state_index,
    }


def _optional_data(view):
    records = dict(getattr(view, "_opaque_project_data", {}))
    for name, addon in view.addons.manager._iter_effective_addons():
        codec = addon.project_codec
        if codec is None or name in records:
            continue
        data = codec.dump(view)
        if data is None:
            continue
        if not isinstance(data, dict) or not _PROVIDER.fullmatch(name):
            raise ValueError("Invalid portable provider data or provider name.")
        records[name] = _encode({"version": codec.version, "input": _binding(view), "data": data})
    return records


def _renderer(view):
    widget = view._widget
    if widget is None:
        return None
    owner = view.viewer
    hidden = owner is not None and owner._presentation is not None and owner.active_view is not view
    mount = getattr(widget, "_collection_mount_id", None)
    mounts = getattr(widget, "_canvas_mount_ids", None)
    if not hidden and mount in (mounts or ()):
        return "primary", mount
    if not hidden and view._ready and (mounts or mounts is None):
        return "primary", None
    for endpoint, mode in view._endpoint_transfers.mode_items():
        if mode == "canvas":
            return endpoint, None
    if hidden and view._already_shown and mounts:
        return "primary", mount
    return None


def _revision(viewer):
    display = viewer._presentation
    if display is not None and display._pending is not None:
        raise FrontendRequestError(reason="scene_changed")
    return (
        viewer._membership_revision,
        viewer.title,
        viewer.active_view,
        tuple((view, view.title) for view in viewer.views),
    )


def _checkpoint(viewer, *, analysis_keys=None):
    """Keep only immutable signatures, never members or their trajectories."""
    members = {}
    for view in viewer.views:
        state = view.export_state()
        # A stale Movie is still editable. Only the session writer needs to
        # validate its binding to the current system and scene.
        timeline = view.movie._timeline
        members[view.id] = (
            view.title,
            view._molecular_projection_revision,
            sha256(_encode(state)).hexdigest(),
            analysis_keys[view] if analysis_keys is not None else _analysis_keys(view),
            sha256(_encode(timeline.to_dict())).hexdigest() if timeline is not None else None,
            {name: sha256(payload).hexdigest() for name, payload in _optional_data(view).items()},
        )
    return viewer.title, viewer.active_view.id, tuple(members), members


def _stamp(view):
    if view._system_edits._blocked():
        raise FrontendRequestError(reason="system_edit_pending")
    return (
        view.history._edit_revision,
        view._molecular_projection_revision,
        view._camera_projection_revision,
        view.player.index,
        view.movie._timeline,
    )


class _ProjectSnapshot:
    """Freeze members before the first wait and validate the same cut before publication."""

    def __init__(self, viewer, *, live=False):
        self.revision = _revision(viewer)
        self.members = viewer.views
        self.stamps = {view: _stamp(view) for view in self.members}
        self.renderers = {view: _renderer(view) if live else None for view in self.members}
        self.scenes = {view: freeze_live_capture(view, version=2) for view in self.members}
        # Live replies replace entries in scenes. Keep the original scientific
        # signatures even for version-1 renderers that only capture a camera.
        self.analysis_keys = {view: scene.analysis_keys for view, scene in self.scenes.items()}
        self.optional = {view: _optional_data(view) for view in self.members}
        self.live = live
        if (
            live
            and viewer._presentation is not None
            and viewer._presentation.has_clients
            and (not viewer._presentation.has_renderer or not self.renderers[viewer.active_view])
        ):
            raise FrontendRequestError(reason="no_live_renderer")

    def validate(self, viewer):
        if self.revision != _revision(viewer):
            raise FrontendRequestError(reason="scene_changed")
        for view in self.members:
            if self.live and self.renderers[view] != _renderer(view):
                raise FrontendRequestError(reason="endpoint_closed")
            if self.stamps[view] != _stamp(view) or self.optional[view] != _optional_data(view):
                raise FrontendRequestError(reason="scene_changed")
            scene = self.scenes[view]
            scene.validate(view)
            keys = scene.analysis_keys if scene.protocol_version == 2 else _analysis_keys(view)
            if keys != self.analysis_keys[view]:
                raise FrontendRequestError(reason="scene_changed")


async def _save_live_project(viewer, path, timeout):
    from .viewer.collection import _MEMBERSHIP_LOCK

    if not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("Capture timeout must be finite and positive.")
    deadline = time.monotonic() + timeout
    requests = {}
    with _MEMBERSHIP_LOCK:
        viewer._require_open()
        snapshot = _ProjectSnapshot(viewer, live=True)
    try:
        for view, renderer in snapshot.renderers.items():
            if renderer is None:
                continue
            endpoint, mount = renderer
            captured, request = prepare_live_capture(
                view, timeout=max(1e-9, deadline - time.monotonic()), endpoint_id=endpoint
            )
            requests[view] = request
            if request.canvas_mount_id != mount:
                raise FrontendRequestError(reason="endpoint_closed")
            snapshot.scenes[view] = captured
            send_live_capture(view, request, protocol_version=captured.protocol_version)
        for view, request in requests.items():
            reply = await view._frontend_requests.wait(request)
            finish_live_capture(view, snapshot.scenes[view], reply)
        await asyncio.sleep(0)
        with _MEMBERSHIP_LOCK:
            snapshot.validate(viewer)
            _save_project(viewer, path, snapshot=snapshot)
    finally:
        for view, request in requests.items():
            view._frontend_requests.cancel(request)


def _save_project(viewer, path, *, snapshot=None):
    if snapshot is None:
        snapshot = _ProjectSnapshot(viewer)
    destination = Path(path)
    entries = {}
    members = []
    active_id = None
    with tempfile.TemporaryDirectory(dir=destination.parent, prefix=f".{destination.name}.") as directory:
        work = Path(directory)
        archive_path = work / "project.tmp"
        with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:

            def write(name, payload):
                archive.writestr(name, payload)
                entries[name] = sha256(payload).hexdigest()

            for view in snapshot.members:
                key = uuid4().hex
                try:
                    state = snapshot.scenes[view].state
                    if view.molsys is None:
                        kind = "shape-only" if state["shapes"] else "empty"
                        write(f"views/{key}.json", _encode({"version": 1, "kind": kind, "state": state}))
                    else:
                        kind = "molecular"
                        session = work / "member.msv"
                        _write_session(view, session, state=state)
                        name = f"views/{key}.msv"
                        archive.write(session, name, compress_type=zipfile.ZIP_STORED)
                        with session.open("rb") as stream:
                            entries[name] = file_digest(stream, "sha256").hexdigest()
                        session.unlink()
                    optional = snapshot.optional[view]
                    for provider, payload in optional.items():
                        write(f"addons/{key}/{provider}.json", payload)
                except (ValueError, TypeError, RuntimeError) as error:
                    raise ValueError(f"Cannot save view {view.title!r} ({error})") from error
                source = "renderer" if snapshot.renderers[view] else "python"
                members.append(
                    {"id": key, "title": view.title, "kind": kind, "providers": sorted(optional), "snapshot": source}
                )
                if view is viewer.active_view:
                    active_id = key
            write("viewer.json", _encode({"title": viewer.title, "views": members, "active": active_id}))
            archive.writestr("manifest.json", _encode({"format": _FORMAT, "version": _VERSION, "members": entries}))
        snapshot.validate(viewer)
        checkpoint = _checkpoint(viewer, analysis_keys=snapshot.analysis_keys)
        snapshot.validate(viewer)
        os.replace(archive_path, destination)
        viewer._project_checkpoint = checkpoint


def _validate_layout(layout):
    expected = {"viewer.json"}
    ids = set()
    for member in layout["views"]:
        key = member["id"]
        if not re.fullmatch(r"[a-f0-9]{32}", key) or key in ids:
            raise SessionFormatError("Invalid or repeated project view ID.")
        ids.add(key)
        kind = member["kind"]
        if kind not in ("molecular", "empty", "shape-only") or member["snapshot"] not in ("python", "renderer"):
            raise SessionFormatError("Unsupported project member.")
        suffix = "msv" if kind == "molecular" else "json"
        expected.add(f"views/{key}.{suffix}")
        providers = member["providers"]
        if not isinstance(providers, list) or len(providers) != len(set(providers)):
            raise SessionFormatError("Invalid project provider list.")
        for provider in providers:
            if not _PROVIDER.fullmatch(provider):
                raise SessionFormatError("Invalid project provider.")
            expected.add(f"addons/{key}/{provider}.json")
    if layout["active"] not in ids:
        raise SessionFormatError("The active view is absent from the project.")
    return expected


def _unpack(path, work):
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        if len(names) != len(set(names)):
            raise SessionFormatError("Duplicate project archive member.")
        manifest = json.loads(archive.read("manifest.json"), object_pairs_hook=_object)
        if manifest["format"] != _FORMAT or type(manifest["version"]) is not int or manifest["version"] != _VERSION:
            raise SessionFormatError("Unsupported project format or version.")
        entries = manifest["members"]
        if set(names) != {"manifest.json", *entries} or "viewer.json" not in entries:
            raise SessionFormatError("Project entries do not match the manifest.")
        files = {}
        for index, (name, digest) in enumerate(entries.items()):
            # Archive names are lookup keys only. Never extract a supplied path.
            target = work / str(index)
            with archive.open(name) as source, target.open("xb") as output:
                shutil.copyfileobj(source, output)
            with target.open("rb") as stream:
                if file_digest(stream, "sha256").hexdigest() != digest:
                    raise SessionFormatError(f"Invalid project digest for {name!r}.")
            files[name] = target
        layout = _read_json(files["viewer.json"])
        if set(files) != _validate_layout(layout):
            raise SessionFormatError("Invalid project paths or references.")
        return layout, files


def _restore_providers(view, member, files, warnings):
    enabled = dict(view.addons.manager._iter_effective_addons())
    view._opaque_project_data = {}
    for name in member["providers"]:
        path = files[f"addons/{member['id']}/{name}.json"]
        record = _read_json(path)
        if type(record["version"]) is not int or record["version"] < 1 or not isinstance(record["data"], dict):
            raise SessionFormatError("Malformed optional provider data.")
        codec = enabled[name].project_codec if name in enabled else None
        if codec is None or codec.version != record["version"] or record["input"] != _binding(view):
            view._opaque_project_data[name] = path.read_bytes()
            warnings.append(f"{view.title} ({name}) unavailable provider, schema or input. Data retained.")
        else:
            codec.restore(view, record["data"])


@signal(tags=["state", "factory", "collection"])
@digest()
def load_project(path: str, *, skip_digestion: bool = False) -> Viewer:
    """Validate an MSVP and return an independent collection with fresh live identities."""
    with tempfile.TemporaryDirectory() as directory, ExitStack() as cleanup:
        try:
            layout, files = _unpack(path, Path(directory))
            views = {}
            warnings = []
            for member in layout["views"]:
                key, kind = member["id"], member["kind"]
                if kind == "molecular":
                    view = load_session(files[f"views/{key}.msv"])
                    cleanup.callback(view.close)
                else:
                    scene = _read_json(files[f"views/{key}.json"])
                    state = scene["state"]
                    if (
                        scene["version"] != 1
                        or scene["kind"] != kind
                        or state["version"] != STATE_VERSION
                        or "structure" in state
                        or bool(state["shapes"]) != (kind == "shape-only")
                    ):
                        raise SessionFormatError("Invalid standalone scene in project.")
                    view = View()
                    cleanup.callback(view.close)
                    view.import_state(state)
                view.title = member["title"]
                views[key] = view
            for member in layout["views"]:
                _restore_providers(views[member["id"]], member, files, warnings)
            viewer = Viewer(*views.values(), title=layout["title"])
            cleanup.callback(viewer.close)
            viewer.activate_view(views[layout["active"]])
            viewer._project_warnings = tuple(warnings)
            viewer._project_checkpoint = _checkpoint(viewer)
            for message in warnings:
                warn(message, stacklevel=2)
        except SessionFormatError:
            raise
        except (KeyError, TypeError, ValueError, AttributeError, zipfile.BadZipFile) as error:
            raise SessionFormatError("Invalid MolSysViewer project.") from error
        cleanup.pop_all()
        return viewer
