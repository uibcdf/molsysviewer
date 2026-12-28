"""Read the MSVP container and validate its records before provider recovery."""

from __future__ import annotations

import json
import re
import shutil
import zipfile
from hashlib import file_digest

from .session import SessionFormatError
from .viewer.collection import _display_title
from .viewer.state import STATE_VERSION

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


def _validate_layout(layout):
    _display_title(layout["title"])
    if not isinstance(layout["views"], list):
        raise SessionFormatError("Invalid project view list.")
    expected = {"viewer.json"}
    ids = set()
    for member in layout["views"]:
        _display_title(member["title"])
        key = member["id"]
        if not re.fullmatch(r"[a-f0-9]{32}", key) or key in ids:
            raise SessionFormatError("Invalid or repeated project view ID.")
        ids.add(key)
        kind = member["kind"]
        if kind not in ("molecular", "empty", "shape-only") or member["snapshot"] not in ("python", "renderer"):
            raise SessionFormatError("Unsupported project member.")
        suffix = "msv" if kind == "molecular" else "json"
        expected.add(f"views/{key}.{suffix}")
        if "legacy_movie" in member:
            if member["legacy_movie"] is not True:
                raise SessionFormatError("Invalid project Movie declaration.")
            expected.add(f"movies/{key}.json")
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
    return layout, files, _read_providers(layout, files)


def _read_providers(layout, files):
    """Validate all provider envelopes, including data with no installed codec."""
    providers = {}
    for member in layout["views"]:
        for name in member["providers"]:
            filename = f"addons/{member['id']}/{name}.json"
            record = _read_json(files[filename])
            if (
                type(record.get("version")) is not int
                or record["version"] < 1
                or not isinstance(record.get("data"), dict)
                or "input" not in record
                or not isinstance(record["input"], (dict, type(None)))
            ):
                raise SessionFormatError("Malformed optional provider data.")
            providers[filename] = record
    return providers


def _read_scene(path, kind):
    scene = _read_json(path)
    state = scene["state"]
    if (
        type(scene["version"]) is not int
        or scene["version"] != 1
        or scene["kind"] != kind
        or type(state["version"]) is not int
        or state["version"] != STATE_VERSION
        or "structure" in state
        or bool(state["shapes"]) != (kind == "shape-only")
    ):
        raise SessionFormatError("Invalid standalone scene in project.")
    return state


def _read_legacy_movie(path):
    recipe = _read_json(path)
    # MSVP permits only the editable v1 sidecar. Movie.from_dict owns the
    # strict field types and validation of the individual keys.
    if recipe.get("molsysmovie_version") != 1 or not recipe.get("keyframes"):
        raise SessionFormatError("Invalid or conflicting project Movie.")
    return recipe
