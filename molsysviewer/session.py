"""A session: the scene *and* the system it was built on, in one portable file.

`save_state` writes what a user built on top of a structure; reopening it requires that
they load the right structure first, and know which one it was. That gap is what
`session_reproducibility.md` has carried as an open question since Phase 6, against a
promise the same document states plainly: save, close, reload elsewhere, continue as if
you had never left. A state document cannot keep that promise on its own.

A session file closes it. It is a zip holding the following members:

    manifest.json      what this file is, and what is inside it
    state.json         the `export_state` document, unchanged
    structure.h5msm    the molecular system, in MolSysMT's own format
    movie.json         an optional detached version-2 Movie recipe

The structure format is the part worth explaining. MolSysMT writes `.pdb` and `.h5msm`
from a `MolSys` and not `.bcif`, so the usual preference for binary CIF over PDB does not
apply here -- it is about reading what a user supplies. Between the two that can be
written, `.pdb` collapses chains and misassigns waters, and carries one structure where a
trajectory has thousands. `.h5msm` is MolSysMT's own form: measured, it round-trips 62
atoms across 5,000 structures, and -- the property this design depends on -- the
structure's topological fingerprint survives it unchanged. Without that a reloaded
session would warn that its own structure was not the one its own state was written for.
"""

from __future__ import annotations

import asyncio
import json
import os
import shutil
import stat
import tempfile
import zipfile
from dataclasses import dataclass
from functools import partial
from pathlib import Path, PurePosixPath, PureWindowsPath
from threading import get_ident
from typing import Any

from depdigest import dep_digest
from smonitor import signal

from ._private.argdigest import digest
from ._private.exceptions import ArgumentError
from ._private.exceptions.interaction_analysis_error import InteractionAnalysisError
from ._private.scale_budget import session_size_advisory
from ._private.smonitor.warnings import LegacyMovieSessionWarning, warn
from .interactions import _analysis_signature
from .loaders._chemical_state import require_projection_state

SESSION_FORMAT = "molsysviewer-session"
SESSION_VERSION = 2
_REFERENCE_SESSION_VERSION = 1

_MANIFEST_MEMBER = "manifest.json"
_STATE_MEMBER = "state.json"
_STRUCTURE_MEMBER = "structure.h5msm"
_MOVIE_MEMBER = "movie.json"


class SessionFormatError(ValueError):
    """A file that is not a MolSysViewer session, or is one this build cannot read."""


def _unique_session_member(archive: zipfile.ZipFile, name: str) -> zipfile.ZipInfo:
    matches = [entry for entry in archive.infolist() if entry.filename == name]
    if not matches:
        raise KeyError(name)
    if len(matches) != 1:
        raise SessionFormatError("The session has duplicate required archive entries.")
    entry = matches[0]
    mode = stat.S_IFMT(entry.external_attr >> 16)
    if entry.is_dir() or mode not in (0, stat.S_IFREG):
        raise SessionFormatError("A required session entry is not a regular file.")
    return entry


def _structure_member_name(manifest: dict) -> str:
    structure = manifest.get("structure")
    if structure is None:
        structure = {}
    if not isinstance(structure, dict):
        raise SessionFormatError("The session structure declaration must be a JSON object.")
    member = structure.get("member")
    if member is None or member == "":
        member = _STRUCTURE_MEMBER
    if (
        not isinstance(member, str)
        or "\x00" in member
        or "\\" in member
        or PurePosixPath(member).is_absolute()
        or PureWindowsPath(member).drive
        or any(part in {"", ".", ".."} for part in member.split("/"))
    ):
        raise SessionFormatError("The structure member must be a portable relative archive name.")
    return member


def _read_manifest(archive: zipfile.ZipFile) -> dict:
    try:
        manifest = json.loads(archive.read(_unique_session_member(archive, _MANIFEST_MEMBER)).decode("utf-8"))
    except KeyError as error:
        raise SessionFormatError("This file is not a MolSysViewer session: it has no manifest.") from error
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise SessionFormatError("The session manifest is not readable JSON.") from error

    if not isinstance(manifest, dict):
        raise SessionFormatError("The session manifest must be a JSON object.")
    if manifest.get("format") != SESSION_FORMAT:
        raise SessionFormatError(f"This file declares format {manifest.get('format')!r}, not {SESSION_FORMAT!r}.")
    version = manifest.get("version")
    if type(version) is not int or version not in (_REFERENCE_SESSION_VERSION, SESSION_VERSION):
        raise SessionFormatError(
            f"Unsupported session version: {version!r}. This build reads versions 1 and {SESSION_VERSION}."
        )
    if version == SESSION_VERSION:
        index = manifest.get("chemical_state_index")
        if type(index) is not int or index < 0:
            raise SessionFormatError("Session version 2 requires a nonnegative chemical_state_index.")
    elif "chemical_state_index" in manifest:
        raise SessionFormatError("An explicit chemical_state_index requires session version 2.")
    if "view_metadata" in manifest:
        metadata = manifest["view_metadata"]
        if (
            not isinstance(metadata, dict)
            or type(metadata.get("version")) is not int
            or metadata["version"] != 1
            or not isinstance(metadata.get("title"), str)
            or not metadata["title"].strip()
        ):
            raise SessionFormatError("Invalid session view metadata.")
    return manifest


def _validate_session_scene(molsys: Any, state: dict, chemical_state: int | None, *, identity=None) -> None:
    """Restore an isolated scene before an existing destination is changed.

    Borrow the incoming system rather than copying its trajectory. The scene
    importer reads scientific data and builds independent viewer-owned objects.
    Closing the temporary view also releases its widget registry entries.
    """
    from .viewer import View

    with View() as candidate:
        candidate._chemical_state = chemical_state
        candidate.apply_system_edit(molsys, load_blocks="collapse", interactions_policy="preserve")
        if identity is not None:
            candidate._structure_identity_memo = ((id(molsys), identity["n_atoms"]), identity)
        if state.get("sources") is not None and candidate._prepare_source_import(state["sources"]) is None:
            raise SessionFormatError("Session source maps refer to a different ordered molecular system.")
        # This owner is already isolated; use the same authoritative restore
        # path without nesting another preflight View.
        candidate._restore_state_contents(state, clear_first=True, on_conflict="raise")


def save_session(view: Any, path: str | os.PathLike[str]) -> None:
    """Write the scene and the system it was built on to one portable file.

    Refuses when no system is loaded: a session without a structure is a state document,
    and `save_state` already writes those. Saying so is better than writing a file that
    calls itself a session and cannot reopen as one.
    """
    _write_session(view, path, state=view.export_state())


def _write_session(view: Any, path: str | os.PathLike[str], *, state: dict, project_member: bool = False) -> None:
    """Write exactly the supplied scene using the established atomic writer."""
    import molsysmt as msm

    from ._version import __version__

    molsys = getattr(view, "_molsys", None)
    if molsys is None:
        raise ValueError(
            "No molecular system is loaded, so there is no session to save. Use "
            "save_state(path) to write the scene on its own."
        )

    chemical_state = view._chemical_state
    require_projection_state(molsys, chemical_state)
    movie = view.movie._session_recipe(state)
    if not project_member and view.movie._keyframes:
        warn(LegacyMovieSessionWarning(), stacklevel=3)
    advisory = session_size_advisory(molsys)
    if advisory is not None:
        warn(advisory, stacklevel=3)
    destination = Path(path)
    temporary_path: Path | None = None
    with tempfile.TemporaryDirectory() as workspace:
        structure_path = Path(workspace) / _STRUCTURE_MEMBER
        analyses = getattr(molsys, "interactions", {})
        signatures = {name: _analysis_signature(result) for name, result in analyses.items()}
        writer = getattr(getattr(msm, "h5msm", None), "write", None)
        if analyses and writer is None:
            raise InteractionAnalysisError(reason="backend_required")
        if writer is not None:
            # The public 0.5 writer retains submitted array precision and named
            # analyses. Its default conversion route rejects float_precision.
            writer(molsys, str(structure_path))
        else:
            # The legacy 0.4 writer defaults to float32: request double so an
            # arbitrary public coordinate edit survives the binding round trip.
            msm.convert(molsys, to_form=str(structure_path), float_precision="double")
        manifest = {
            "format": SESSION_FORMAT,
            "version": _REFERENCE_SESSION_VERSION if chemical_state is None else SESSION_VERSION,
            "molsysviewer": __version__,
            "view_metadata": {"version": 1, "title": view.title},
            **({"chemical_state_index": chemical_state} if chemical_state is not None else {}),
            **({"interaction_analyses": {"version": 1, "signatures": signatures}} if signatures else {}),
            **({"movie": _MOVIE_MEMBER} if movie is not None else {}),
            "structure": {
                "member": _STRUCTURE_MEMBER,
                "form": "molsysmt.h5msm",
                # Repeated from the state document on purpose: a reader can tell what is
                # in the file without parsing the scene, and a mismatch between the two
                # is evidence the archive was assembled by hand.
                **{key: value for key, value in (state.get("structure") or {}).items()},
            },
        }
        try:
            with tempfile.NamedTemporaryFile(
                dir=destination.parent,
                prefix=f".{destination.name}.",
                suffix=".tmp",
                delete=False,
            ) as temporary:
                temporary_path = Path(temporary.name)
            with zipfile.ZipFile(temporary_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
                archive.writestr(_MANIFEST_MEMBER, json.dumps(manifest, indent=2, sort_keys=True))
                archive.writestr(_STATE_MEMBER, json.dumps(state, indent=2, sort_keys=True))
                archive.write(structure_path, _STRUCTURE_MEMBER)
                if movie is not None:
                    archive.writestr(_MOVIE_MEMBER, json.dumps(movie, indent=2, allow_nan=False))
            os.replace(temporary_path, destination)
        except Exception:
            if temporary_path is not None:
                temporary_path.unlink(missing_ok=True)
            raise


@dep_digest("molsysmt")
@signal(tags=["state", "factory"])
@digest()
def load_session(
    path: str | os.PathLike[str],
    *,
    view: Any = None,
    skip_digestion: bool = False,
    **kwargs: Any,
) -> Any:
    """Reopen a session: its system, then the scene that was built on it.

    Returns the viewer showing it. An existing ``view`` has its system and scene
    replaced after validating the scientific manifest. Factory options in ``kwargs``
    configure a newly created viewer; the complete session system is always loaded.
    """
    from .new_view import new_view

    if "chemical_state" in kwargs:
        raise ValueError(
            "A session uses its recorded chemical state. Load a system directly to select a different state."
        )
    if view is not None:
        view._cancel_opening("A newer session replaced this request.")
    session = _read_session(path)
    if view is not None:
        _validate_session_scene(session.molsys, session.state, session.chemical_state)
    restored = new_view(view=view, **kwargs)
    try:
        restored.load(session.molsys, mode="replace", chemical_state=session.projection)
        _restore_session_scene(restored, session, replacing=view is not None)
    except Exception:
        if view is None:
            restored.close()
        raise
    return restored


@dataclass(frozen=True)
class _Session:
    molsys: Any
    state: dict
    chemical_state: int | None
    timeline: Any
    title: str

    @property
    def projection(self):
        return "reference" if self.chemical_state is None else self.chemical_state


def _check_session_bindings(molsys, manifest, state, timeline):
    """Verify stored bindings before upgrading a legacy MSV from its own ordered system."""
    from .loaders._source_records import _source_binding
    from .viewer._movie_timeline import _MovieTimeline
    from .viewer.state import _needs_nullable_labels, _structure_identity

    recorded = state.get("structure")
    legacy = isinstance(recorded, dict) and recorded.get("identity_schema") == 2 and _needs_nullable_labels(molsys)
    if not legacy and timeline is None:
        return None

    identity = _structure_identity(molsys, legacy_text=legacy)
    binding = _source_binding(molsys, identity)
    if timeline is not None:
        try:
            timeline.check_binding(binding, state)
        except ValueError as error:
            raise SessionFormatError(f"Movie recipe does not match the session: {error}") from error
    if not legacy:
        return timeline

    sources = state.get("sources")
    declared = manifest.get("structure") or {}
    if recorded != identity or any(declared.get(key) != value for key, value in identity.items()):
        raise SessionFormatError("Legacy atom labels do not match the embedded system.")
    if not isinstance(sources, dict) or sources.get("binding") != binding:
        raise SessionFormatError("Legacy source maps do not match the embedded system.")

    # Only after verification can the loaded copy use the current keys.
    state["structure"] = _structure_identity(molsys)
    sources["binding"] = _source_binding(molsys, state["structure"])
    if timeline is None:
        return None
    recipe = timeline.to_dict()
    baseline = recipe["baseline"]
    baseline["binding"] = sources["binding"]
    baseline["scene"]["structure"] = state["structure"]
    if baseline["scene"].get("sources") is not None:
        baseline["scene"]["sources"]["binding"] = sources["binding"]
    return _MovieTimeline(recipe)


def _read_session(path, checkpoint=None):
    import molsysmt as msm

    from .viewer._movie_timeline import _MovieTimeline

    if checkpoint:
        checkpoint("reading_manifest")
    source = Path(path)
    with zipfile.ZipFile(source) as archive:
        manifest = _read_manifest(archive)
        chemical_state = manifest.get("chemical_state_index")
        timeline = None
        if "movie" in manifest:
            if manifest["movie"] != _MOVIE_MEMBER:
                raise SessionFormatError("Invalid Movie member in session manifest.")
            try:
                timeline = _MovieTimeline(json.loads(archive.read(_unique_session_member(archive, _MOVIE_MEMBER))))
            except (KeyError, TypeError, ValueError) as error:
                raise SessionFormatError("Invalid Movie recipe in session.") from error
        try:
            state = json.loads(archive.read(_unique_session_member(archive, _STATE_MEMBER)).decode("utf-8"))
        except KeyError as error:
            raise SessionFormatError("The session carries no state document.") from error
        except (json.JSONDecodeError, UnicodeDecodeError) as error:
            raise SessionFormatError("The session state document is not readable JSON.") from error
        if not isinstance(state, dict):
            raise SessionFormatError("The session state document must be a JSON object.")
        member = _structure_member_name(manifest)
        try:
            structure_entry = _unique_session_member(archive, member)
        except KeyError as error:
            raise SessionFormatError("The session does not contain its declared structure member.") from error
        with tempfile.TemporaryDirectory() as workspace:
            # The archive member is a lookup key, never a filesystem path.
            # Keep portable nested names while the reader uses one fixed file.
            target = Path(workspace) / _STRUCTURE_MEMBER
            with archive.open(structure_entry) as incoming, target.open("xb") as output:
                if checkpoint is None:
                    shutil.copyfileobj(incoming, output)
                else:
                    checkpoint("extracting_system")
                    while chunk := incoming.read(1024 * 1024):
                        checkpoint(None)
                        output.write(chunk)
                    checkpoint("reading_system")
            structure_path = str(target)
            if manifest.get("interaction_analyses") is not None:
                reader = getattr(getattr(msm, "h5msm", None), "read", None)
                if reader is None:
                    raise InteractionAnalysisError(reason="backend_required")
                molsys = reader(structure_path)
            else:
                molsys = msm.convert(structure_path, to_form="molsysmt.MolSys")

    if checkpoint:
        checkpoint("checking_session")
    try:
        require_projection_state(molsys, chemical_state)
    except ArgumentError as error:
        raise SessionFormatError("The session's chemical_state_index is absent from its molecular system.") from error

    recorded = manifest.get("interaction_analyses")
    if recorded is not None:
        if (
            not isinstance(recorded, dict)
            or recorded.get("version") != 1
            or not isinstance(recorded.get("signatures"), dict)
        ):
            raise SessionFormatError("Unsupported interaction-analysis manifest in this session.")
        analyses = getattr(molsys, "interactions", {})
        if set(analyses) != set(recorded["signatures"]):
            raise InteractionAnalysisError(reason="session_mismatch", extra={"name": "collection"})
        for name, signature in recorded["signatures"].items():
            if not isinstance(signature, str) or _analysis_signature(analyses[name]) != signature:
                raise InteractionAnalysisError(reason="session_mismatch", extra={"name": name})

    timeline = _check_session_bindings(molsys, manifest, state, timeline)
    return _Session(molsys, state, chemical_state, timeline, manifest.get("view_metadata", {}).get("title", "Untitled"))


def _restore_session_scene(restored, session, *, replacing):
    state, timeline = session.state, session.timeline
    if state.get("sources") is not None and restored._prepare_source_import(state["sources"]) is None:
        raise SessionFormatError("Session source maps refer to a different ordered molecular system.")
    restored.import_state(state)
    if replacing:
        # Scene import can intentionally retain an existing camera. An
        # MSV replaces the entire session, including absent fields.
        recorded_view = state.get("view")
        camera = recorded_view.get("camera") if isinstance(recorded_view, dict) else None
        if not isinstance(camera, dict) or not camera:
            restored.camera._reset_for_session()
    if timeline is not None:
        restored.movie._install_timeline(timeline)
    elif replacing:
        restored.movie.clear(skip_digestion=True)
    restored.title = session.title


def _prepare_session(path, checkpoint):
    from .viewer.load import _prepare_open

    session = _read_session(path, checkpoint)
    prepared = _prepare_open(session.molsys, chemical_state=session.projection, on_progress=checkpoint)
    return session, prepared


def _install_session(view, candidate):
    session, prepared = candidate
    # Validate the exact converted system and its live fingerprint before
    # retiring any existing handles, history, or structural transfer.
    _validate_session_scene(prepared.payload[0], session.state, session.chemical_state, identity=prepared.identity)
    view._commit_load(prepared, mode="replace")
    _restore_session_scene(view, session, replacing=True)
    return view


@dep_digest("molsysmt")
@signal(tags=["state", "factory"])
@digest()
async def load_session_async(
    path: str | os.PathLike[str], *, view: Any = None, on_progress=None, skip_digestion: bool = False
) -> Any:
    """Open an MSV on the caller's event loop, optionally replacing an existing View.

    Await the operation on the owning loop. A synchronous ``on_progress``
    callback receives a fresh dictionary containing the current ``stage``.
    Cancel the asyncio task during preparation to keep the committed scene.
    A later opening, a changed destination or closure cancels pending work.
    Native readers may finish their current call before releasing input.
    The final scene check and installation are synchronous. The return value
    is the loaded View. Drawing on connected canvases follows independently.
    """
    from .viewer import View
    from .viewer._opening import Opening, OpeningCancelled

    restored = View() if view is None else view
    loop = asyncio.get_running_loop()
    try:
        if restored._widget is not None:
            owner = restored._notebook_callbacks or restored._widget
            if getattr(owner, "_callback_thread_ident", get_ident()) != get_ident():
                raise RuntimeError("Open a session on the attached view's owner thread.")
        with restored._system_edits._locked():
            job = Opening(
                restored, partial(_prepare_session, path), post=loop.call_soon_threadsafe, progress=on_progress
            )
        try:
            await asyncio.wrap_future(job.ready)
            return job.apply(_install_session)
        except OpeningCancelled as error:
            raise asyncio.CancelledError(str(error)) from error
        finally:
            job.retire()
            # The ready future can hold an exception whose traceback points
            # back to this frame. Release the operation and its view promptly.
            del job
    except BaseException:
        if view is None:
            restored.close()
        raise
