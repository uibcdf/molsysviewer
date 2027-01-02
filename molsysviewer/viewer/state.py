from __future__ import annotations

import json
import math
import os
import tempfile
from contextlib import nullcontext
from copy import deepcopy
from itertools import islice, product, repeat
from pathlib import Path
from typing import Any

from smonitor import signal

from .._private.argdigest import digest
from .._private.smonitor.warnings import (
    StateStructureDiffersWarning,
    StateStructureIndexOutOfRangeWarning,
    warn,
)
from .._private.smonitor_emit import emit_suppressed_exception
from ..active_selection import _portable_pick, _selection_projection
from ..figures import FigureSpec
from ..regions import Region, _uses_local_indices
from ..shapes._profiles import validate_profile
from ..shapes._registry import register_shape_layer
from ..shapes.links import _validate_restored_links
from ..shapes.pharmacophore import _normalize_site_keys

STATE_VERSION = 2


def _write_state_file(path, state: dict) -> None:
    """Commit exactly one detached scene document to its destination."""
    destination = Path(path)
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=destination.parent,
            prefix=f".{destination.name}.",
            suffix=".tmp",
            delete=False,
        ) as temporary:
            temporary_path = Path(temporary.name)
            json.dump(state, temporary, indent=2, sort_keys=True, allow_nan=False)
            temporary.write("\n")
            temporary.flush()
            os.fsync(temporary.fileno())
        os.replace(temporary_path, destination)
    except BaseException:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)
        raise


# Schema 2 used str() even for missing scalars. These spellings can also
# be genuine input. Only the embedded system can disambiguate an old file.
_LEGACY_NULL_TEXT = frozenset(("nan", "None", "<NA>"))


def _needs_nullable_labels(molsys):
    if molsys.topology is None:
        return False
    atoms = molsys.topology.atoms
    return any(
        name in atoms and (atoms[name].hasnans or atoms[name].isin(_LEGACY_NULL_TEXT).any())
        for name in ("atom_name", "atom_type")
    )


def _read_atom_identities(molsys, *, fingerprint=False, legacy_text=False):
    """Read available public metadata without inventing a hierarchy for small molecules."""
    import molsysmt as msm

    attributes = ("chain_id", "group_id", "group_name", "atom_name")
    if fingerprint:
        attributes += ("atom_id", "atom_type")
    available = [name for name in attributes if msm.has_attribute(molsys, name, skip_digestion=True)]
    labels = {}
    if not legacy_text:
        from ..loaders._static_topology import _atom_attribute

        for name in ("atom_name", "atom_type"):
            if name in available:
                available.remove(name)
                labels[name] = (None if value is None else str(value) for value in _atom_attribute(molsys, name))
    columns = (
        msm.get(molsys, element="atom", skip_digestion=True, **dict.fromkeys(available, True)) if available else []
    )
    if len(available) == 1:
        columns = [columns]
    values = {name: map(str, column) for name, column in zip(available, columns, strict=True)}
    values.update(labels)
    count = molsys.get_n_atoms()
    rows = zip(*(values.get(name, repeat(None, count)) for name in attributes), strict=True)
    # Even equally truncated columns must cover the complete atom range.
    return (row for row, _ in zip(rows, range(count), strict=True))


def _fingerprint_atom_rows(rows, *, nullable):
    """Hash the existing compact JSON stream without retaining a second topology."""
    import hashlib

    digest = hashlib.sha256(b"[3,[" if nullable else b"[")
    rows = iter(rows)
    count = 0
    while batch := list(islice(rows, 1024)):
        if count:
            digest.update(b",")
        # Only tuples of strings and nulls reach this encoder. Keep the
        # original escaping, omitting just the surrounding batch brackets.
        encoded = json.dumps(batch, ensure_ascii=False, separators=(",", ":"), check_circular=False).encode("utf-8")
        digest.update(memoryview(encoded)[1:-1])
        count += len(batch)
    digest.update(b"]]" if nullable else b"]")
    return count, digest.hexdigest()


def _structure_identity(molsys, *, legacy_text=False) -> dict | None:
    """What a state document records about the system it was written from.

    Two fields, and the split is the whole design. `n_atoms` decides whether the
    document's atom indices can address anything at all; the fingerprint decides whether
    they address what they were written for.

    The fingerprint is topological, never conformational: ordered chain/group/atom
    identities agree across trajectory frames but distinguish changed associations.
    JSON tuples avoid ambiguities caused by joining arbitrary names with a delimiter.
    """

    if molsys is None:
        return None

    identities = _read_atom_identities(molsys, fingerprint=True, legacy_text=legacy_text)
    nullable = not legacy_text and _needs_nullable_labels(molsys)
    count, fingerprint = _fingerprint_atom_rows(identities, nullable=nullable)
    return {"n_atoms": count, "fingerprint": f"sha256:{fingerprint}", "identity_schema": 3 if nullable else 2}


class StateMixin:
    def _state_owner_context(self, record: dict):
        owner = record.get("owner")
        if isinstance(owner, str) and owner.strip():
            return self.attributed_to(owner)
        return nullcontext()

    @signal(tags=["state", "query"])
    @digest()
    def export_state(self, *, skip_digestion: bool = False) -> dict:
        """Serialize the current viewer overlay state to a JSON-compatible dict.

        The returned dict (``version: 2``) captures annotations, measurements,
        saved selections, the **regions** with their full recipe, visual and
        colour state, clipping **sections**, and the **whole**'s representation
        and colour. The loaded structure is **not** included. Pass the dict to
        :meth:`import_state` to restore it on any viewer that has the same (or a
        compatible) structure.

        Focus overlays retain their region and style identity. Temporary
        orientation and plane regions are filtered out.

        Returns
        -------
        dict
            Keys: ``version``, ``active_selection``, ``annotations``, ``layers``,
            ``measurement_settings``, ``measurements``, ``regions``, ``sections``,
            ``selections``, ``shapes``, ``whole``, ``order_high_water_mark``,
            ``uid_high_water_mark``, ``tag_high_water_marks``, ``structure``, ``view``.
            ``sources`` contains compact load records bound to the ordered system.
            Optional `figure` records the workbench PNG preset, scale and background.
            Optional `environment` records declared background intent and configured
            ambient/diffuse lighting. It is not a resolved Mol* renderer snapshot.
            Optional `box_display` records cell-display style and its selected
            structure, with width explicitly in angstrom. Scientific box vectors
            remain in the molecular system, rather than being copied here.

            ``structure`` records the system the document was written from -- its atom
            count and a topological fingerprint -- and is absent when no system is
            loaded. Objects that hold atoms also carry the identity of those atoms
            -- chain id, group id, group name and atom name -- beside their indices,
            which is what lets :meth:`import_state` re-resolve them onto a different
            system. A document without these keys imports cleanly.

            ``view`` records the vantage point rather than the objects: the camera, the
            structure index and the playback settings. It is absent when there is
            nothing to record -- no frontend has ever been ready and no system is
            loaded.
        """

        try:
            import numpy as np
        except ImportError:
            np = None

        def _to_python(obj: Any) -> Any:
            # History snapshots traverse large literal colour and identity
            # arrays. Their built-in scalars already have the required type.
            if type(obj) in (str, int, float, bool, type(None)):
                return obj
            if isinstance(obj, dict):
                return {k: _to_python(v) for k, v in obj.items()}
            if isinstance(obj, (list, tuple)):
                return [_to_python(v) for v in obj]
            if np is not None:
                if isinstance(obj, np.integer):
                    return int(obj)
                if isinstance(obj, np.floating):
                    return float(obj)
            return obj

        regions = []
        for tag, region in self._regions.items():
            if self._EPHEMERAL_REGION_TAG.fullmatch(tag):
                continue
            if region.atom_indices is None:
                continue
            provenance = dict(region.provenance)
            record = {
                "uid": region.uid,
                **({"show_only": True} if region._show_only else {}),
                "tag": tag,
                "selection": region.selection if isinstance(region.selection, str) else None,
                "provenance": provenance,
                "mode": region.mode,
                "order": int(region.order),
                # Layer membership: the field lands in v2 so the format can express
                # it; the behaviour is Phase 9. `Region.layer` does not exist yet.
                "layer": getattr(region, "layer", None),
                "representation": region.representation,
                "preset": region.preset,
                "params": dict(region.repr_params),
                "hidden": bool(region._hidden),  # noqa: SLF001
                "enabled": region.enabled,
                # Colour layer owned by this region, keyed by atom index.
                **self._color_layer_record(region._color_owner),
            }
            if region.owner is not None:
                record["owner"] = region.owner
            if region.mode == "dynamic" and Region._is_reevaluable_provenance(provenance):
                self._set_dynamic_region_identity(record, self.player.index)
            else:
                record["atom_indices"] = list(region.atom_indices)
                if "unresolved_anchor" not in provenance and (
                    not Region._is_reevaluable_provenance(provenance) or _uses_local_indices(provenance)
                ):
                    identity = self._identities_for(region.atom_indices)
                    if identity:
                        record["identity"] = identity
            regions.append(record)

        annotations = []
        for raw in self.annotations.records():
            record = deepcopy(raw)
            options = dict(record.get("options") or {})
            atom_indices = list(options.pop("atom_indices", None) or [])
            record["options"] = options
            if options.get("position") is not None:
                anchor = {
                    "type": "position",
                    "coordinates": options.pop("position"),
                    "unit": options.pop("position_unit", "angstrom"),
                }
            else:
                anchor = {"type": "atoms", "indices": atom_indices}
            # Beside the indices, not instead of them: the indices stay the fast path
            # when the document comes back to the same system, and the identities are
            # what makes it survive a different one.
            annotation = self.annotations.get(str(record.get("tag")), skip_digestion=True)
            broken = bool(getattr(annotation, "broken", record.get("broken", False)))
            if broken:
                anchor = record.get("anchor", anchor)
            elif anchor["type"] == "atoms" and (identity := self._identities_for(atom_indices)):
                anchor["identity"] = identity
            record["anchor"] = anchor
            record["hidden"] = bool(getattr(annotation, "_hidden", False))
            if getattr(annotation, "owner", None) is not None:
                record["owner"] = annotation.owner
            record["broken"] = broken
            record["broken_reason"] = getattr(annotation, "broken_reason", None)
            annotations.append(record)

        measurements = []
        for record in self.measurements.records():
            measurement = self.measurements.get(str(record.get("tag")), skip_digestion=True)
            record["hidden"] = bool(getattr(measurement, "_hidden", False))
            if getattr(measurement, "owner", None) is not None:
                record["owner"] = measurement.owner
            record["broken"] = bool(getattr(measurement, "broken", record.get("broken", False)))
            record["broken_reason"] = getattr(measurement, "broken_reason", None)
            options = dict(record.get("options") or {})
            endpoints = options.get("endpoint_atom_indices")
            if not record["broken"] and isinstance(endpoints, list):
                identity = [self._identities_for(group or []) for group in endpoints]
                if all(entry is not None for entry in identity):
                    options["endpoint_identity"] = identity
                picks = options.get("picks_atom_indices")
                if isinstance(picks, list) and picks != endpoints:
                    options["pick_identity"] = [self._identities_for(group) for group in picks]
            record["options"] = options
            measurements.append(record)

        shapes = []
        for raw in self.shapes.records(skip_digestion=True):
            record = deepcopy(raw)
            options = dict(record.get("options") or {})
            tag = options.get("tag") or record.get("tag")
            if not isinstance(tag, str):
                continue
            shape = self.shapes.get(tag, skip_digestion=True)
            if shape is None:
                continue
            record["tag"] = tag
            record["layer_tag"] = shape.layer_tag
            if shape.owner is not None:
                record["owner"] = shape.owner
            record["hidden"] = bool(shape._hidden)  # noqa: SLF001
            shapes.append(record)

        layers = []
        for layer in self.layers.values():
            if layer.provenance != "user":
                continue
            record = {
                "tag": layer.tag,
                "kind": layer.kind,
                "meta": dict(layer.meta),
                "provenance": layer.provenance,
                "hidden": bool(layer._hidden),  # noqa: SLF001
            }
            if layer.owner is not None:
                record["owner"] = layer.owner
            layers.append(record)

        active = {"atom_indices": list(self.active_selection.atom_indices)}
        if active["atom_indices"] and (identity := self._identities_for(active["atom_indices"])):
            active["identity"] = identity
        if pick := _portable_pick(self._last_active_selection_event):
            active["pick"] = pick

        whole = {
            "representation": self.whole.representation,
            "preset": self.whole.preset,
            **({"scene_style_name": name} if (name := self.whole.scene_style_name) is not None else {}),
            "params": dict(self.whole.params),
            "visible": bool(self.whole.visible),
            "color_scheme": self.whole.color_scheme,
            **self._color_layer_record("whole"),
        }

        from .._scene_environment import export_environment

        return _to_python(
            {
                "version": STATE_VERSION,
                **({"environment": environment} if (environment := export_environment(self)) else {}),
                **({"figure": self._export_figure_state()} if getattr(self, "_current_figure_spec", None) else {}),
                **({"box_display": box} if (box := self._export_box_display()) is not None else {}),
                **({"view": view_state} if (view_state := self._export_view_state()) else {}),
                **({"focus": focus_state} if (focus_state := self._export_focus_overlays()) else {}),
                # Absent when no system is loaded, and absent from every document written
                # before this key existed. Contract S5's additive-key rule: a reader that
                # does not find it imports cleanly, and must not be told off for it.
                **({"structure": identity} if (identity := self._structure_identity()) else {}),
                **({"sources": sources} if (sources := self._export_source_state()) else {}),
                "annotations": annotations,
                "measurements": measurements,
                **({"legend": legend} if (legend := self._scene_look.get("legend", {}).get("options")) else {}),
                **(
                    {"trajectory_plots": self.trajectory_plot.records(skip_digestion=True)}
                    if self.trajectory_plot._cards()
                    else {}
                ),
                "measurement_settings": self.measurements.settings(skip_digestion=True),
                "shapes": shapes,
                **(
                    {"interaction_state_version": 2, "interactions": self.interactions.records(skip_digestion=True)}
                    if self.interactions.count(skip_digestion=True)
                    else {}
                ),
                "layers": layers,
                "selections": self._selection_records_with_identity(),
                "regions": regions,
                "sections": deepcopy(self._section_history),
                "whole": whole,
                "active_selection": active,
                # The high-water marks let a region created after a reload keep
                # winning over the ones restored from disk. A counter reset to zero
                # would silently invert the precedence of every overlap.
                "order_high_water_mark": int(self._region_order_counter),
                "uid_high_water_mark": int(self._region_uid_counter),
                "tag_high_water_marks": {
                    domain: manager.high_water_mark for domain, manager in self._tag_managers.items()
                },
            }
        )

    @signal(tags=["state"])
    @digest()
    def save_state(self, path: str | os.PathLike[str], *, skip_digestion: bool = False) -> None:
        """Write the current overlay state to a UTF-8 JSON file atomically.

        This is the file counterpart of :meth:`export_state`. It does not include
        the molecular system or the undo history. It does include the camera, the
        structure index and the playback settings, and unlike :meth:`export_state`
        it asks the frontend for a fresh camera on a best-effort basis. A busy
        notebook can only supply its cached camera to this synchronous call;
        use :meth:`save_state_async` for acknowledged live capture.
        Load the same (or a compatible)
        structure before passing the file to :meth:`load_state`.
        """
        # Preserve the synchronous/headless contract. A native GUI may service
        # this best-effort request, but a busy notebook cannot guarantee a fresh
        # reply without yielding; the explicit async methods own that guarantee.
        request = getattr(self, "_request_camera_snapshot", None)
        if callable(request):
            try:
                request()
            except Exception:
                pass

        _write_state_file(path, self.export_state())

    @signal(tags=["state", "capture"])
    @digest()
    async def save_state_async(
        self, path: str | os.PathLike[str], *, timeout: float = 5.0, skip_digestion: bool = False
    ) -> None:
        """Capture the live primary canvas, then atomically write its scene.

        Await this method in Jupyter. ``timeout`` bounds renderer capture in
        seconds, including waits for scene ownership, not filesystem I/O.
        A missing/refusing renderer, changed scene
        or cancellation before writing preserves the destination. File writing
        runs synchronously after capture on the owning thread; no background
        write can continue after a capture timeout/cancellation is reported.
        """
        from .visual_capture import save_live_file

        await save_live_file(self, path, kind="state", timeout=timeout)

    @signal(tags=["state", "capture"])
    @digest()
    async def save_session_async(
        self, path: str | os.PathLike[str], *, timeout: float = 5.0, skip_digestion: bool = False
    ) -> None:
        """Capture the live primary canvas and write its system and scene.

        Requires a loaded system and a connected capture-capable renderer.
        The timeout and write/cancellation semantics match save_state_async.
        Molecular data are serialized through the same H5MSM/session writer as
        save_session; this method never copies the trajectory to wait for a GUI.
        """
        from .visual_capture import save_live_file

        if self.molsys is None:
            raise ValueError("Load a molecular system before saving a live session.")
        await save_live_file(self, path, kind="session", timeout=timeout)

    @signal(tags=["state"])
    @digest()
    def save_session(self, path: str | os.PathLike[str], skip_digestion: bool = False) -> None:
        """Write the scene **and the system it was built on** to one portable file.

        The difference from :meth:`save_state` is the whole point: a state document is
        applied onto a structure the user must already have loaded and must know to load,
        while a session reopens on its own through :func:`molsysviewer.load_session`.
        """
        from ..session import save_session

        save_session(self, path)

    @signal(tags=["state"])
    @digest()
    def load_state(
        self,
        path: str | os.PathLike[str],
        *,
        clear_first: bool = True,
        on_conflict: str = "raise",
        skip_digestion: bool = False,
    ) -> None:
        """Load overlay state from JSON onto an already loaded structure.

        The document is parsed before the current scene is changed. State
        validation, conflict handling, and history invalidation are delegated
        to :meth:`import_state`.
        """
        state = json.loads(Path(path).read_text(encoding="utf-8"))
        self.import_state(
            state,
            clear_first=clear_first,
            on_conflict=on_conflict,
        )

    def _color_layer_record(self, owner: str) -> dict:
        layer = self._atom_color_layers.get(owner, {})
        record = {"color_layer": {str(int(index)): int(color) for index, color in layer.items()}}
        if owner in self._color_properties:
            record["color_property"] = deepcopy(self._color_properties[owner])
        if layer and (identity := self._identities_for(sorted(layer))):
            record["color_identity"] = identity
        return record

    @signal(tags=["state"])
    @digest()
    def import_state(
        self,
        state: dict,
        *,
        clear_first: bool = True,
        on_conflict: str = "raise",
        skip_digestion: bool = False,
    ) -> None:
        """Restore viewer overlay state from a dict produced by :meth:`export_state`.

        Only ``version: 2`` documents are accepted; a ``version: 1`` document
        raises. The structure must already be loaded before calling this method,
        but it need not be the one the document was written from.

        When it is not -- the recorded ``structure`` fingerprint does not match the
        loaded system -- the stored atom indices are not replayed, because an index is
        where an atom sat and not what it is. Instead each object is re-resolved:
        regions by re-evaluating their recipe (Contract R), everything else by looking
        up the atom identities the document carries. Whatever cannot be resolved is
        marked broken rather than restored somewhere plausible, and a
        ``StateStructureDiffersWarning`` names both systems.

        Regions are restored in **topological order** (dependencies before
        dependents), so recipe operands referenced by ``uid`` exist when a
        dependent is rebuilt. A dependency graph that cannot be sorted (a cycle
        or a missing operand) is corrupt: this raises rather than loading part
        of the state.
        """
        overlaps = self._preflight_state_import(state, clear_first=clear_first, on_conflict=on_conflict)
        self._import_prevalidated_state(state, clear_first=clear_first, on_conflict=on_conflict, overlaps=overlaps)

    def _import_prevalidated_state(self, state, *, clear_first, on_conflict, overlaps, shape_references=None):
        """Apply an already checked state while retaining its restore diagnostics."""
        previous_phase = getattr(self, "_state_import_phase", None)
        previous_overlaps = getattr(self, "_state_import_warned_overlaps", None)
        self._state_import_phase = "apply"
        self._state_import_warned_overlaps = overlaps
        try:
            self._restore_state_contents(
                state, clear_first=clear_first, on_conflict=on_conflict, shape_references=shape_references
            )
        finally:
            self._state_import_phase = previous_phase
            self._state_import_warned_overlaps = previous_overlaps

    def _preflight_state_import(self, state: dict, *, clear_first: bool, on_conflict: str) -> set:
        """Validate the real restore path without retiring the destination's owners.

        The isolated View borrows the scientific system. Seeding its current
        scene preserves conflict and reference semantics for merge imports;
        restoring only onto an empty View would miss target-dependent failures.
        """
        from . import View

        if not isinstance(state, dict):
            raise TypeError(f"state must be a dict, got {type(state).__name__}.")
        if state.get("version") != STATE_VERSION:
            raise ValueError(
                f"Unsupported state version: {state.get('version')!r}. This build reads only "
                f"version {STATE_VERSION}; version 1 documents are no longer supported."
            )
        baseline = self.export_state()
        with View() as candidate:
            if self._molsys is not None:
                candidate._chemical_state = self._chemical_state
                candidate.apply_system_edit(self._molsys, load_blocks="collapse", interactions_policy="preserve")
            # The borrowed system has the same identity and announced-edit
            # lifetime. Reuse its read-only metadata caches instead of hashing
            # the unchanged trajectory again for each isolated validation.
            for name in (
                "_structure_identity_memo",
                "_atom_identities_memo",
                "_atom_lookup_memo",
                "_source_binding_memo",
            ):
                setattr(candidate, name, getattr(self, name, None))
            candidate._state_import_phase = "seed"
            candidate._restore_state_contents(baseline, clear_first=True, on_conflict="raise")
            candidate._state_import_phase = "validate"
            candidate._state_import_warned_overlaps = set()
            candidate._restore_state_contents(deepcopy(state), clear_first=clear_first, on_conflict=on_conflict)
            return candidate._state_import_warned_overlaps

    def _restore_state_contents(
        self,
        state: dict,
        *,
        clear_first: bool,
        on_conflict: str,
        shape_references: dict[str, str] | None = None,
    ) -> None:
        """Restore on an isolated preflight owner or a prevalidated destination."""
        if not isinstance(state, dict):
            raise TypeError(f"state must be a dict, got {type(state).__name__}.")
        version = state.get("version")
        if version != STATE_VERSION:
            raise ValueError(
                f"Unsupported state version: {version!r}. This build reads only "
                f"version {STATE_VERSION}; version 1 documents are no longer supported."
            )
        figure_spec = self._prepare_figure_import(state.get("figure"))
        from .._scene_environment import apply_environment, validate_environment, validate_legend

        environment = validate_environment(state["environment"]) if "environment" in state else None
        legend = validate_legend(state["legend"]) if "legend" in state else None
        box_display = self._prepare_box_display_import(state.get("box_display"))
        if box_display is not None and box_display["structure_index"] >= self.player.n_structures:
            raise ValueError("State box display refers to a structure outside the loaded system.")
        # Region recipes are materialized before camera/player restoration.
        # Supply that eventual frame without navigating or publishing callbacks
        # early; otherwise a dynamic recipe silently uses structure zero.
        region_structure_index = self.player.index
        recorded_view = state.get("view")
        if isinstance(recorded_view, dict):
            recorded_index = recorded_view.get("structure_index")
            if isinstance(recorded_index, int) and 0 <= recorded_index < self.player.n_structures:
                region_structure_index = recorded_index
        interaction_records = state.get("interactions", [])
        if interaction_records:
            interaction_version = state.get("interaction_state_version")
            if type(interaction_version) is not int or interaction_version not in (1, 2):
                raise ValueError("Unsupported interaction state version.")
            from .._private.interaction_query_modes import migrate_saved_query_filter

            interaction_records = [
                {
                    **record,
                    "filter": migrate_saved_query_filter(record["filter"], version=interaction_version),
                }
                for record in interaction_records
            ]
            for record in interaction_records:
                import math

                from ..interactions import _analysis_signature

                style = record.get("style", {})
                if (
                    style.get("radius_unit") != "nm"
                    or not isinstance(style.get("color"), int)
                    or isinstance(style.get("color"), bool)
                    or not 0 <= style["color"] <= 0xFFFFFF
                    or not isinstance(style.get("alpha"), (int, float))
                    or not math.isfinite(style["alpha"])
                    or not 0 <= style["alpha"] <= 1
                    or not isinstance(style.get("radius_nm"), (int, float))
                    or not math.isfinite(style["radius_nm"])
                    or style["radius_nm"] <= 0
                ):
                    raise ValueError("Invalid interaction display style.")
                if record.get("broken"):
                    continue
                result = self.interactions.get_analysis(record["analysis_name"], skip_digestion=True)
                token = (id(result), self.interactions._system_revision)
                cache = self.interactions._signature_cache
                if token not in cache:
                    cache[token] = _analysis_signature(result)
                if cache[token] != record.get("analysis_revision"):
                    raise ValueError("Interaction state references a different scientific analysis.")
                self.interactions._filter(
                    record["analysis_name"],
                    **{
                        "selection": record["filter"]["selection"],
                        "selection_2": record["filter"]["selection_2"],
                        "mode": record["filter"]["mode"],
                        "exclusive": record["filter"]["exclusive"],
                        "structures": record["filter"]["structure_indices"],
                        "types": record["filter"]["interaction_types"],
                        "syntax": "MolSysMT",
                    },
                )
        reindexing = self._structure_changed(state.get("structure"))
        if reindexing and getattr(self, "_state_import_phase", None) not in {"seed", "apply"}:
            recorded = state.get("structure") or {}
            current = self._structure_identity() or {}
            warn(
                StateStructureDiffersWarning(
                    extra={
                        "saved_atoms": recorded.get("n_atoms"),
                        "current_atoms": current.get("n_atoms"),
                    },
                ),
                stacklevel=3,
            )
        if on_conflict not in {"raise", "skip", "rename"}:
            raise ValueError("on_conflict must be 'raise', 'skip', or 'rename'.")
        plot_cards = self.trajectory_plot._prepare_import(state.get("trajectory_plots", []), clear_first, on_conflict)
        source_records = self._prepare_source_import(state.get("sources"))

        region_records = list(state.get("regions", []))
        if any(not isinstance(record.get("enabled", True), bool) for record in region_records):
            raise ValueError("Region enabled must be a boolean.")
        isolated_records = [record for record in region_records if record.get("show_only", False)]
        if (
            any(not isinstance(record.get("show_only", False), bool) for record in region_records)
            or len(isolated_records) > 1
            or any(record.get("hidden") for record in isolated_records)
            or any(not record.get("enabled", True) for record in isolated_records)
        ):
            raise ValueError("State must name at most one visible show_only region.")
        ordered_records = self._topologically_ordered_regions(region_records)
        if not clear_first and on_conflict == "raise":
            self._preflight_import_conflicts(state)
        order_high_water_mark_before_import = self._region_order_counter
        self._state_reindexing = reindexing
        self._legacy_atom_text = reindexing and (state.get("structure") or {}).get("identity_schema") != 3
        try:
            with self.history.suspended() as already_suspended:
                self._restore_high_water_marks(state)
                if clear_first:
                    self._clear_state_for_import()
                    if source_records is not None:
                        self._replace_load_records(source_records)
                hidden_layers, layer_tag_map = self._restore_user_layers(
                    state.get("layers", []),
                    on_conflict=on_conflict,
                )
                self._restore_whole_state(state.get("whole"), clear_first=clear_first)
                measurement_settings = state.get("measurement_settings")
                if isinstance(measurement_settings, dict):
                    policy = measurement_settings.get("endpoint_policy_default")
                    if isinstance(policy, str):
                        self.measurements.set_endpoint_policy(policy, skip_digestion=True)
                    representative_atoms = measurement_settings.get("representative_atoms")
                    if isinstance(representative_atoms, dict):
                        for target, atom_name in representative_atoms.items():
                            self.measurements.set_representative_atom(str(target), str(atom_name), skip_digestion=True)
                if self._molsys is not None:
                    isolated_region = None
                    for record in ordered_records:
                        tag = self._import_tag("region", str(record.get("tag") or ""), on_conflict)
                        if tag is None:
                            continue
                        restored_record = deepcopy(record)
                        restored_record["tag"] = tag
                        restored_record["layer"] = layer_tag_map.get(record.get("layer"), record.get("layer"))
                        restored_region = self._restore_region_v2(
                            restored_record, structure_index=region_structure_index
                        )
                        if (
                            record.get("show_only")
                            and restored_region is not None
                            and "unresolved_anchor" not in restored_region.provenance
                        ):
                            isolated_region = restored_region
                else:
                    isolated_region = None
                self._restore_annotations(
                    state.get("annotations", []),
                    on_conflict=on_conflict,
                    layer_tag_map=layer_tag_map,
                )
                self._restore_measurements(
                    state.get("measurements", []),
                    on_conflict=on_conflict,
                    layer_tag_map=layer_tag_map,
                )
                self._restore_shapes(
                    state.get("shapes", []),
                    on_conflict=on_conflict,
                    layer_tag_map=layer_tag_map,
                    shape_references=shape_references,
                )
                for record in interaction_records:
                    tag = self._import_tag("interaction", record["tag"], on_conflict)
                    if tag is None:
                        continue
                    with self._state_owner_context(record):
                        layer_tag = self._restored_layer_tag(
                            record["layer_tag"], original_object_tag=record["tag"], layer_tag_map=layer_tag_map
                        )
                        if record.get("broken"):
                            from ..interactions import InteractionSet

                            obj = InteractionSet(
                                self,
                                tag,
                                analysis_name=record["analysis_name"],
                                filter=deepcopy(record["filter"]),
                                layer_tag=layer_tag,
                            )
                            obj.analysis_revision = record.get("analysis_revision")
                            obj.broken = True
                            self._scene_objects[("interaction", tag)] = obj
                            self._ensure_layer_group(obj.layer_tag, kind="interaction", provenance="auto")
                        else:
                            obj = self.interactions.add(
                                record["analysis_name"],
                                tag=tag,
                                **record["filter"],
                                layer_tag=layer_tag,
                                skip_digestion=True,
                            )
                    obj._style = dict(record["style"])
                    obj.broken = bool(record.get("broken", False))
                    if record.get("hidden"):
                        obj.hide(skip_digestion=True)
                self.interactions._project()
                self._restore_sections(state.get("sections", []), on_conflict=on_conflict)
                for layer_tag in hidden_layers:
                    layer = self.layers.get(layer_tag)
                    if layer is not None:
                        layer.hide(skip_digestion=True)
                self._restore_selections(state.get("selections", []), on_conflict=on_conflict)
                self._restore_active_selection(state.get("active_selection"))
                self._restore_focus_overlays(state.get("focus"))
                self.trajectory_plot._replace(plot_cards)
                if legend is not None:
                    self.scene.set_legend(**legend, skip_digestion=True)
                elif clear_first and "legend" in self._scene_look:
                    self.scene.set_legend(skip_digestion=True)
                    self._scene_look.pop("legend")
                if environment is not None:
                    apply_environment(self, environment)
                # Merging a single object must not reset the destination's picking level.
                if clear_first or "view" in state:
                    self._restore_view_state(state.get("view"))
                if box_display is not None:
                    self.show_box(
                        color=box_display["color"],
                        width=box_display["width_angstrom"],
                        alpha=box_display["alpha"],
                        structure_indices=box_display["structure_index"],
                        skip_digestion=True,
                    )
                if figure_spec is not None:
                    self.set_figure_spec(figure_spec)
                self._send_resolved_atom_colors(replay=True)
                self._restore_region_isolation(isolated_region)
                self._sync_color_summaries(any(key != "whole" for key in self._color_properties))
                self._region_order_counter = max(
                    order_high_water_mark_before_import,
                    int(state.get("order_high_water_mark", 0)),
                    max(
                        (int(region.order) for region in self._regions.values()),
                        default=0,
                    ),
                )

        finally:
            self._state_reindexing = False
            self._legacy_atom_text = False

        if not already_suspended:
            self.history.clear()

    def _export_box_display(self) -> dict | None:
        if not self._box_visible or self._box_record is None:
            return None
        from ..colors import normalize_color

        style = self._box_record
        return {
            "color": normalize_color(style["color"]),
            "width_angstrom": float(style["width"]),
            "alpha": float(style["alpha"]),
            "structure_index": int(style["structure_indices"]),
        }

    @staticmethod
    def _prepare_box_display_import(recorded: Any) -> dict | None:
        if recorded is None:
            return None
        fields = {"color", "width_angstrom", "alpha", "structure_index"}
        if not isinstance(recorded, dict) or not fields <= set(recorded):
            raise ValueError("State box display must contain color, width_angstrom, alpha and structure_index.")
        color, index = recorded["color"], recorded["structure_index"]
        if type(color) is not int or not 0 <= color <= 0xFFFFFF or type(index) is not int or index < 0:
            raise ValueError("State box display requires a portable color and nonnegative integer structure index.")
        for field in ("width_angstrom", "alpha"):
            value = recorded[field]
            try:
                finite = type(value) in (int, float) and math.isfinite(value)
            except OverflowError:
                finite = False
            if not finite or (value <= 0 if field == "width_angstrom" else not 0 <= value <= 1):
                raise ValueError("State box display requires a positive finite width and alpha between zero and one.")
        return {field: recorded[field] for field in fields}

    def _export_figure_state(self) -> dict:
        """Persist the workbench settings independently of export-only size and camera."""
        recipe = self._current_figure_spec
        return {
            "preset": recipe["figure_preset"],
            "scale": recipe["figure_scale"],
            "background": recipe["figure_background"],
            **({"illumination": dict(recipe["figure_illumination"])} if "figure_illumination" in recipe else {}),
        }

    @staticmethod
    def _prepare_figure_import(recorded: Any) -> FigureSpec | None:
        if recorded is None:
            return None
        fields = {"preset", "scale", "background"}
        if not isinstance(recorded, dict) or not fields <= set(recorded):
            raise ValueError("State figure must contain preset, scale and background.")
        return FigureSpec(illumination=recorded.get("illumination"), **{field: recorded[field] for field in fields})

    def _structure_identity(self) -> dict | None:
        """The system's identity, computed once per system rather than per snapshot.

        `export_state` does not only run when a user saves: `scene_history` checkpoints
        it after every undoable operation. Measured, the fingerprint was 68-82% of the
        whole export -- paid on every click, for a value that changes only when the
        system does.

        Object identity and atom count are fast cache markers. Announced system edits
        invalidate both caches even when they preserve those markers.
        """
        molsys = self._molsys
        count = getattr(molsys, "get_n_atoms", None)
        if molsys is None or count is None:
            # No system, or a placeholder that cannot answer how many atoms it has.
            # Either way there is nothing to identify, and by Contract S5 a document
            # written without the key imports cleanly, so omitting it is safe.
            return None
        marker = (id(molsys), count())
        cached = getattr(self, "_structure_identity_memo", None)
        if cached is not None and cached[0] == marker:
            return deepcopy(cached[1])
        identity = _structure_identity(molsys)
        self._structure_identity_memo = (marker, identity)
        return deepcopy(identity)

    def _invalidate_system_identity(self) -> None:
        """An announced edit can change identity without changing object or size."""
        self._clear_identity_cache()
        self._point_placement._retire(notify=False)

    def _clear_identity_cache(self) -> None:
        """Drop derived indices without changing the system or notifying a renderer."""
        self._structure_identity_memo = None
        self._atom_identities_memo = None
        self._atom_lookup_memo = None
        self._source_binding_memo = None

    def _export_focus_overlays(self) -> dict:
        """Which regions are focus overlays, and the style each was given.

        The overlay's *visual* is its region, which the document already carries. What it
        does not carry without this is the fact that the region is a focus at all --
        without it a restored focus comes back as an ordinary region, `styles.focus_tags`
        reports nothing and `styles.clear_focus` cannot remove what it can no longer see.
        """
        registry = getattr(getattr(self, "styles", None), "_focus_registry", None)
        if not registry:
            return {}
        overlays = {}
        for tag, entry in registry.items():
            style = entry.get("style")
            overlays[str(tag)] = {
                "region_tag": str(entry.get("region_tag") or tag),
                "style": {
                    **({"name": name} if (name := getattr(style, "name", None)) is not None else {}),
                    "representation": getattr(style, "representation", None),
                    "params": deepcopy(getattr(style, "params", {}) or {}),
                },
            }
        return overlays

    def _restore_focus_overlays(self, recorded: Any) -> None:
        """Re-register restored regions as the focus overlays they were saved as.

        The regions themselves are already back by the time this runs; this only puts the
        overlay identity back on top of them. An entry whose region did not survive the
        import is dropped rather than registered against nothing.
        """
        styles = getattr(self, "styles", None)
        if styles is None or not isinstance(recorded, dict):
            return
        from ..styles import Style

        for tag, entry in recorded.items():
            if not isinstance(entry, dict):
                continue
            region_tag = str(entry.get("region_tag") or tag)
            if self.regions.get(region_tag) is None:
                continue
            spec = entry.get("style") or {}
            representation = spec.get("representation")
            if not isinstance(representation, str):
                continue
            styles._focus_registry[str(tag)] = {  # noqa: SLF001
                "style": Style(
                    representation=representation,
                    kind="focus",
                    name=spec.get("name") if isinstance(spec.get("name"), str) else None,
                    params=dict(spec.get("params") or {}),
                ),
                "region_tag": region_tag,
            }

    def _restore_view_state(self, recorded: Any) -> None:
        """Put the camera, the frame and the playback settings back.

        The structure index is the one field here that can be wrong rather than merely
        different: the fingerprint is topological, so the same system with a shorter
        trajectory matches it and may not have the frame the document names. Moving to
        the nearest available frame would answer a question nobody asked, so the frame is
        left where it is and the discrepancy is reported.
        """
        picking = recorded.get("picking_level", "group") if isinstance(recorded, dict) else "group"
        if picking != self.active_selection.picking_level:
            self.active_selection.set_picking_level(picking)
        if not isinstance(recorded, dict):
            return

        camera = recorded.get("camera")
        if isinstance(camera, dict) and camera:
            self.camera.set_snapshot(camera, duration_ms=0, skip_digestion=True)

        player = getattr(self, "player", None)
        if player is None:
            return

        playback = recorded.get("playback")
        if isinstance(playback, dict):
            for field, setter in (
                ("fps", "set_fps"),
                ("step_size", "set_step_size"),
                ("mode", "set_mode"),
                ("direction", "set_direction"),
            ):
                value = playback.get(field)
                method = getattr(player, setter, None)
                if value is not None and callable(method):
                    try:
                        method(value, skip_digestion=True)
                    except Exception:
                        pass

        index = recorded.get("structure_index")
        if isinstance(index, int):
            n_structures = int(getattr(player, "n_structures", 0) or 0)
            if 0 <= index < n_structures:
                player.go_to_structure(index, skip_digestion=True)
            elif getattr(self, "_state_import_phase", None) not in {"seed", "apply"}:
                warn(
                    StateStructureIndexOutOfRangeWarning(
                        extra={"saved_index": index, "n_structures": n_structures},
                    ),
                    stacklevel=4,
                )

        if isinstance(playback, dict) and playback.get("playing"):
            play = getattr(player, "play", None)
            if callable(play):
                try:
                    play(skip_digestion=True)
                except Exception:
                    pass

        comparison = recorded.get("trajectory_comparison")
        if comparison is not None:
            if (
                not isinstance(comparison, dict)
                or type(comparison.get("structure_index")) is not int
                or comparison["structure_index"] < 0
                or type(comparison.get("sync_cameras")) is not bool
            ):
                raise ValueError(
                    "State trajectory comparison requires a reference structure index and camera sync setting."
                )
            if "reference" in comparison:
                restored = deepcopy(comparison)
                self._restore_structure_comparison(restored, restored.pop("reference_camera", None))
                return
            reference = comparison["structure_index"]
            n_structures = int(player.n_structures or 0)
            if n_structures > 1 and reference < n_structures:
                reference_camera = comparison.get("reference_camera")
                if reference_camera is None:
                    self._last_reference_camera = None
                    if not comparison["sync_cameras"] and isinstance(camera, dict) and camera:
                        try:
                            reference_camera = self._validate_reference_camera(camera)
                        except ValueError:
                            # Older state documents may carry a partial primary camera.
                            pass
                self.set_trajectory_comparison(
                    reference, sync_cameras=comparison["sync_cameras"], reference_camera=reference_camera
                )
                return
            if reference >= n_structures and getattr(self, "_state_import_phase", None) not in {"seed", "apply"}:
                warn(
                    StateStructureIndexOutOfRangeWarning(
                        extra={"saved_index": reference, "n_structures": n_structures}
                    ),
                    stacklevel=4,
                )
        if self._trajectory_comparison is not None:
            self.set_trajectory_comparison(None)

    def _export_view_state(self) -> dict:
        """Where the user was looking and what they were looking at.

        Everything else in the document describes objects the user built. This describes
        the vantage point: a scene restored to the right atoms but a different camera and
        a different frame is not the scene that was saved, and for a trajectory the frame
        is a scientific claim, not a preference.

        The camera is read from what the frontend last pushed -- it debounces camera
        changes to Python every 300 ms -- and never requested here, because
        `export_state` runs on every undoable operation and a blocking round trip per
        checkpoint would be unaffordable. Synchronous save_state requests a
        best-effort refresh; save_state_async/save_session_async capture an
        acknowledged scene and pass it directly to the writers.

        The key is absent when there is nothing to record: no frontend has ever been
        ready (a viewer never displayed, a headless run) and no system is loaded.
        """
        view_state: dict[str, Any] = {}
        if self.active_selection.picking_level != "group":
            view_state["picking_level"] = self.active_selection.picking_level
        camera = getattr(self, "_last_camera_snapshot", None)
        if isinstance(camera, dict) and camera:
            view_state["camera"] = dict(camera)
        if self._trajectory_comparison is not None:
            comparison = deepcopy(self._trajectory_comparison)
            if self._last_reference_camera is not None:
                comparison["reference_camera"] = deepcopy(self._last_reference_camera)
            view_state["trajectory_comparison"] = comparison
        player = getattr(self, "player", None)
        if player is not None and self._molsys is not None:
            try:
                view_state["structure_index"] = int(player.index)
                view_state["playback"] = {
                    "fps": int(player.fps),
                    "step_size": int(player.step_size),
                    "mode": str(player.mode),
                    "direction": str(player.direction),
                    "playing": bool(player.is_playing),
                }
            except Exception:
                view_state.pop("structure_index", None)
                view_state.pop("playback", None)
        return view_state

    def _selection_records_with_identity(self) -> list[dict]:
        """Saved selections, each carrying what its atoms are as well as where they sat."""
        records = []
        for raw in self.selections.records():
            record = deepcopy(raw)
            identity = self._identities_for(record.get("atom_indices") or [])
            if identity:
                record["identity"] = identity
            records.append(record)
        return records

    def _atom_identities(self) -> list[tuple] | None:
        """Every atom's structural identity, in index order, computed once per system.

        The tuple is ``(chain_id, group_id, group_name, atom_name)`` -- what an atom *is*
        rather than where it sits in an array. It is what lets an object that was picked
        by hand survive a change of system: a region carries a recipe and can be
        re-evaluated, but an annotation on three atoms the user clicked has no recipe to
        re-evaluate, only these tuples.

        Measured at ~7 ms for 4,369 atoms in a single `msm.get`, memoised on the same
        marker as the fingerprint because `export_state` runs on every undoable
        operation and this must not be paid per checkpoint.
        """
        molsys = self._molsys
        count = getattr(molsys, "get_n_atoms", None)
        if molsys is None or count is None:
            return None
        marker = (id(molsys), count())
        cached = getattr(self, "_atom_identities_memo", None)
        if cached is not None and cached[0] == marker:
            return cached[1]
        try:
            identities = list(_read_atom_identities(molsys))
        except Exception:
            # A system that cannot describe its atoms cannot anchor by identity. The
            # document simply carries no identity block, and by Contract S5 that is a
            # document a reader imports without complaint.
            identities = None
        self._atom_identities_memo = (marker, identities)
        return identities

    def _set_dynamic_region_identity(self, record, frame):
        """Keep cross-topology anchors tied to the frame represented in this file."""
        if not _uses_local_indices(record["provenance"]):
            return
        members = self._dynamic_region_cache.get((record["uid"], frame))
        if members is None:
            members = self._evaluate_region_provenance(self.regions[record["tag"]], structure_index=frame)
        record.pop("identity", None)
        if members is not None and (identity := self._identities_for(members)):
            record["identity"] = identity

    def _identities_for(self, atom_indices) -> list[list[str | None]] | None:
        """The identity block an exported object carries beside its atom indices."""
        identities = self._atom_identities()
        if not identities:
            return None
        try:
            indices = [int(i) for i in atom_indices]
            table = self._unique_atom_lookup(identities)
            if any(i < 0 or table.get(identities[i]) != i for i in indices):
                return None
            return [list(identities[i]) for i in indices]
        except (IndexError, ValueError, TypeError):
            return None

    def _unique_atom_lookup(self, identities):
        cached = getattr(self, "_atom_lookup_memo", None)
        if cached is not None and cached[0] is identities:
            return cached[1]
        table = {}
        for index, identity in enumerate(identities):
            table[identity] = None if identity in table else index
        # All four anchor fields can be missing independently. Exclude the
        # 81 uninformative keys once instead of scanning every atom's tuple.
        for empty in product((None, "", "None"), repeat=4):
            table.pop(empty, None)
        self._atom_lookup_memo = (identities, table)
        return table

    def _resolve_saved_atoms(self, indices, identity):
        """Keep local indices only when the state refers to the same topology."""
        if not getattr(self, "_state_reindexing", False):
            return list(indices)
        if not isinstance(identity, list) or len(identity) != len(indices):
            return None
        return self._reindex_by_identity(identity)

    def _reindex_by_identity(self, recorded_identities) -> list[int] | None:
        """Resolve saved atom identities against the loaded system.

        Returns None when the block is unusable or any atom is unresolvable, because a
        partially resolved anchor is the plausible-wrong this codebase treats as worse
        than a visible failure: an annotation that silently lost two of its three atoms
        still draws, and still looks right. The caller marks the object broken instead.

        An identity that matches more than one atom here is refused for the same reason
        -- picking the first would be a guess wearing the clothes of a resolution.
        """
        if not isinstance(recorded_identities, list) or not recorded_identities:
            return None
        identities = self._atom_identities()
        if not identities:
            return None
        table = self._unique_atom_lookup(identities)
        resolved = []
        for entry in recorded_identities:
            if not isinstance(entry, (list, tuple)) or len(entry) != 4:
                return None
            if (
                getattr(self, "_legacy_atom_text", False)
                and isinstance(entry[3], str)
                and entry[3] in _LEGACY_NULL_TEXT
            ):
                return None
            index = table.get(tuple(None if field is None else str(field) for field in entry))
            if index is None:
                return None
            resolved.append(index)
        return resolved

    def _structure_changed(self, recorded: Any) -> bool:
        """Whether this document was written from a system other than the loaded one.

        This is a *trigger*, not a gate. An earlier design refused the import outright
        when the atom counts differed, which was both too strict and too weak: too
        strict because loading a state onto a related structure is a capability this
        viewer has and Contract S7 tests, and too weak because it never fired on the
        dangerous case -- a system of the same size whose indices mean different atoms.

        So the question is not "may this be imported" but "may the stored indices be
        trusted". When they may not, restoration re-resolves what carries a recipe
        (Contract R's region expressions, and the anchors that keep theirs) instead of
        replaying indices that address the wrong atoms.

        A document with no ``structure`` key answers no: by Contract S5 it predates the
        key, and its indices were written for whatever is loaded now.
        """
        if not isinstance(recorded, dict):
            return False
        current = self._structure_identity()
        if current is None:
            return False
        return recorded.get("n_atoms") != current["n_atoms"] or recorded.get("fingerprint") != current["fingerprint"]

    def _restore_high_water_marks(self, state: dict) -> None:
        self._region_order_counter = max(
            int(state.get("order_high_water_mark", self._region_order_counter)),
            self._region_order_counter,
        )
        self._region_uid_counter = max(
            int(state.get("uid_high_water_mark", self._region_uid_counter)),
            self._region_uid_counter,
        )
        marks = state.get("tag_high_water_marks", {})
        if isinstance(marks, dict):
            for domain, mark in marks.items():
                manager = self._tag_managers.get(str(domain))
                if manager is not None:
                    manager.restore(int(mark))

    def _preflight_import_conflicts(self, state: dict) -> None:
        def tags(records: Any) -> list[str]:
            if not isinstance(records, list):
                return []
            result = []
            for record in records:
                if not isinstance(record, dict):
                    continue
                tag = record.get("tag") or (record.get("options") or {}).get("tag")
                if isinstance(tag, str) and tag:
                    result.append(tag)
            return result

        incoming = {
            "layer": tags(state.get("layers")),
            "region": tags(state.get("regions")),
            "annotation": tags(state.get("annotations")),
            "measurement": tags(state.get("measurements")),
            "shape": tags(state.get("shapes")),
            "interaction": tags(state.get("interactions")),
            "section": tags(state.get("sections")),
            "selection": tags(state.get("selections")),
        }
        for domain, incoming_tags in incoming.items():
            manager = self._tag_managers[domain]
            existing = set(manager._existing_tags())  # noqa: SLF001
            if domain == "selection":
                existing.update(self.selections.tags(skip_digestion=True))
            for tag in incoming_tags:
                if tag in existing:
                    raise ValueError(f"Cannot import {domain} tag {tag!r}: it already exists.")

    def _clear_state_for_import(self) -> None:
        self._point_placement._retire()
        self.interactions.clear(skip_digestion=True)
        self.shapes.clear(skip_digestion=True)
        self.annotations.clear(skip_digestion=True)
        self.measurements.clear(skip_digestion=True)
        self.selections.clear(skip_digestion=True)
        self.scene.clear_sections()
        for tag in list(self._regions):
            self._regions[tag].delete(skip_digestion=True)
        for layer in self._layers.values():
            layer._active = False
        dict.clear(self._layers)
        self._atom_color_layers = {"whole": {}}
        self._color_properties.clear()

    def _restore_user_layers(self, records: Any, *, on_conflict: str) -> tuple[list[str], dict[str, str]]:
        hidden: list[str] = []
        tag_map: dict[str, str] = {}
        for record in records if isinstance(records, list) else []:
            if not isinstance(record, dict) or not record.get("tag"):
                continue
            tag = self._import_tag("layer", str(record["tag"]), on_conflict)
            if tag is None:
                continue
            tag_map[str(record["tag"])] = tag
            with self._state_owner_context(record):
                layer = self.layers.add(
                    tag,
                    kind=record.get("kind"),
                    meta=dict(record.get("meta") or {}),
                    skip_digestion=True,
                )
            if record.get("hidden"):
                hidden.append(layer.tag)
        return hidden, tag_map

    def _restore_annotations(
        self,
        records: Any,
        *,
        on_conflict: str,
        layer_tag_map: dict[str, str],
    ) -> None:
        for record in records if isinstance(records, list) else []:
            if not isinstance(record, dict) or record.get("op") != "add_label":
                continue
            original_tag = str(record.get("tag") or "")
            tag = self._import_tag("annotation", original_tag, on_conflict)
            if tag is None:
                continue
            options = dict(record.get("options") or {})
            layer_tag = self._restored_layer_tag(
                options.get("layer_tag"),
                original_object_tag=original_tag,
                layer_tag_map=layer_tag_map,
            )
            anchor = record.get("anchor")
            coordinate_anchor = isinstance(anchor, dict) and anchor.get("type") == "position"
            if coordinate_anchor:
                from .._private.annotation_vectors import annotation_vector
                from .._pyunitwizard import puw

                if not isinstance(anchor.get("unit"), str):
                    raise ValueError("A coordinate annotation anchor requires explicit length units.")
                options["position"] = annotation_vector(
                    puw.quantity(anchor.get("coordinates"), anchor["unit"]),
                    "position",
                    physical=True,
                )
                options["position_unit"] = "angstrom"
            if isinstance(anchor, dict) and anchor.get("type") == "atoms":
                atom_indices = list(anchor.get("indices") or [])
            else:
                atom_indices = list(options.get("atom_indices") or [])
            if not coordinate_anchor:
                atom_indices = self._resolve_saved_atoms(
                    atom_indices, anchor.get("identity") if isinstance(anchor, dict) else None
                )
            missing = self._missing_anchor_indices(atom_indices or [])
            if not coordinate_anchor and (record.get("broken") or not atom_indices or missing):
                with self._state_owner_context(record):
                    annotation = self.annotations._ensure_layer(  # noqa: SLF001
                        tag,
                        layer_tag=layer_tag,
                    )
                annotation.broken = True
                annotation.broken_reason = record.get("broken_reason") or (
                    "Its atoms could not be found in the loaded system."
                    if atom_indices is None
                    else self._broken_anchor_reason(missing, empty=not atom_indices)
                )
                annotation._hidden = bool(record.get("hidden"))  # noqa: SLF001
                options.update(tag=tag, layer_tag=annotation.layer_tag, atom_indices=[])
                self._annotation_history.append(
                    {
                        **deepcopy(record),
                        "tag": tag,
                        "options": options,
                        "broken": True,
                        "broken_reason": annotation.broken_reason,
                    }
                )
                continue
            with self._state_owner_context(record):
                annotation = self.annotations._ensure_layer(tag, layer_tag=layer_tag)
            message = deepcopy(record)
            message.pop("anchor", None)
            message["tag"] = tag
            options["tag"] = tag
            options["atom_indices"] = atom_indices
            options["layer_tag"] = annotation.layer_tag
            message["options"] = options
            self._send(message)
            if record.get("hidden"):
                annotation.hide(skip_digestion=True)

    def _restore_measurements(
        self,
        records: Any,
        *,
        on_conflict: str,
        layer_tag_map: dict[str, str],
    ) -> None:
        endpoint_counts = {
            "add_distance_measurement": 2,
            "add_angle_measurement": 3,
            "add_dihedral_measurement": 4,
        }
        for record in records if isinstance(records, list) else []:
            if not isinstance(record, dict) or record.get("op") not in endpoint_counts:
                continue
            original_tag = str(record.get("tag") or "")
            tag = self._import_tag("measurement", original_tag, on_conflict)
            if tag is None:
                continue
            options = dict(record.get("options") or {})
            layer_tag = self._restored_layer_tag(
                options.get("layer_tag"),
                original_object_tag=original_tag,
                layer_tag_map=layer_tag_map,
            )
            picks = [list(item) for item in options.get("picks_atom_indices", [])]
            # Older records describe only the effective endpoints. Those establish
            # the original picks only when both populations coincide.
            identities = options.get("pick_identity")
            if identities is None and picks == options.get("endpoint_atom_indices"):
                identities = options.get("endpoint_identity")
            resolved = [
                self._resolve_saved_atoms(
                    pick, identities[i] if isinstance(identities, list) and i < len(identities) else None
                )
                for i, pick in enumerate(picks)
            ]
            missing = self._missing_anchor_indices([atom for group in resolved if group for atom in group])
            if record.get("broken") or not resolved or not all(resolved) or missing:
                with self._state_owner_context(record):
                    measurement = self.measurements._ensure_layer(  # noqa: SLF001
                        tag,
                        layer_tag=layer_tag,
                    )
                measurement.broken = True
                measurement.broken_reason = record.get("broken_reason") or (
                    "Its endpoints could not be found in the loaded system."
                    if None in resolved
                    else self._broken_anchor_reason(
                        missing,
                        empty=not picks or any(not pick for pick in picks),
                    )
                )
                measurement._hidden = bool(record.get("hidden"))  # noqa: SLF001
                options.pop("value", None)
                options.pop("value_series", None)
                options.pop("frame_samples", None)
                options.update(
                    tag=tag,
                    layer_tag=measurement.layer_tag,
                    picks_atom_indices=[[] for _ in picks],
                    endpoint_atom_indices=[[] for _ in picks],
                )
                self._measurement_history.append(
                    {
                        **deepcopy(record),
                        "tag": tag,
                        "options": options,
                        "broken": True,
                        "broken_reason": measurement.broken_reason,
                    }
                )
                continue
            if len(resolved) != endpoint_counts[record["op"]]:
                raise ValueError("Saved measurement has an unexpected number of endpoints.")
            saved_endpoints = None
            if options.get("endpoint_policy") in {"atom", "representative_atom"} and "endpoint_atom_indices" in options:
                correspondence = {
                    old: new for pick, group in zip(picks, resolved) for old, new in zip(pick, group, strict=True)
                }
                saved_endpoints = [
                    [correspondence[atom] for atom in group] for group in options["endpoint_atom_indices"]
                ]
            with self._state_owner_context(record):
                measurement = self.measurements._send_measurement(
                    record["op"],
                    resolved,
                    tag,
                    layer_tag=layer_tag,
                    endpoint_policy=options.get("endpoint_policy"),
                    saved_endpoints=saved_endpoints,
                    style=dict(options.get("style") or {}),
                )
            if record.get("hidden"):
                measurement.hide(skip_digestion=True)

    def _restore_shapes(
        self,
        records: Any,
        *,
        on_conflict: str,
        layer_tag_map: dict[str, str],
        shape_references: dict[str, str] | None,
    ) -> None:
        for record in records if isinstance(records, list) else []:
            if not isinstance(record, dict) or not str(record.get("op", "")).startswith("add_"):
                continue
            original_tag = str(record.get("tag") or (record.get("options") or {}).get("tag") or "")
            tag = self._import_tag("shape", original_tag, on_conflict)
            if tag is None:
                continue
            msg = deepcopy(record)
            inputs = msg.pop("_derived_from", None)
            msg.pop("hidden", None)
            msg.pop("layer_tag", None)
            options = dict(msg.get("options") or {})
            if msg["op"] == "add_network_links":
                _validate_restored_links(self, options)
            if msg["op"] in ("add_channel_tube", "add_rings") and "entity_refs" in options:
                validate_profile(options, rings=msg["op"] == "add_rings")
            if msg["op"] == "add_pharmacophore_features":
                options.pop("site_pick", None)
                if "site_keys" in options:
                    options["site_keys"] = _normalize_site_keys(options["site_keys"], len(options.get("centers") or []))
            options["tag"] = tag
            requested_layer_tag = record.get("layer_tag") or options.get("layer_tag")
            registration_layer_tag = self._restored_layer_tag(
                requested_layer_tag,
                original_object_tag=original_tag,
                layer_tag_map=layer_tag_map,
            )
            options["layer_tag"] = registration_layer_tag or tag
            msg["tag"] = tag
            msg["options"] = options
            with self._state_owner_context(record):
                shape = register_shape_layer(
                    self,
                    tag,
                    layer_tag=registration_layer_tag,
                    meta=options.get("meta"),
                    restored=True,
                    history_reference=shape_references.get(original_tag) if shape_references is not None else None,
                )
            if shape_references is not None:
                shape._derived_from = tuple(inputs) if isinstance(inputs, list) else inputs
            self._send(msg)
            if record.get("hidden"):
                shape.hide(skip_digestion=True)

    def _restore_selections(self, records: Any, *, on_conflict: str) -> None:
        for record in records if isinstance(records, list) else []:
            if not isinstance(record, dict) or record.get("op") != "save_selection":
                continue
            tag = self._import_tag("selection", str(record.get("tag") or ""), on_conflict)
            if tag is None:
                continue
            atom_indices = self._resolve_saved_atoms(record.get("atom_indices") or [], record.get("identity"))
            if atom_indices is None:
                continue
            # History restores the same index space: preserve the actual saved
            # descriptor rather than changing atom/query selections into groups.
            if getattr(self, "_state_reindexing", False):
                # A source pick or recipe step can refer to hierarchy indices
                # outside the final membership. Only the resolved atoms travel.
                metadata = {"element_level": "atom"}
            else:
                metadata = {
                    key: deepcopy(record[key])
                    for key in (
                        "source_kind",
                        "element_level",
                        "target_level",
                        "group_indices",
                        "component_indices",
                        "chain_indices",
                        "molecule_indices",
                        "entity_indices",
                        "expression",
                        "syntax",
                        "element",
                        "items",
                        "recipe",
                    )
                    if key in record
                }
            self.selections._store_selection_record(tag, atom_indices, **metadata)

    def _restore_sections(self, records: Any, *, on_conflict: str) -> None:
        for record in records if isinstance(records, list) else []:
            if not isinstance(record, dict) or not record.get("tag"):
                continue
            tag = self._import_tag("section", str(record["tag"]), on_conflict)
            if tag is None:
                continue
            with self._state_owner_context(record):
                section = self.scene.add_section(
                    point=list(record.get("point") or []),
                    normal=list(record.get("normal") or []),
                    invert=bool(record.get("invert", False)),
                    tag=tag,
                )
                if record.get("hidden"):
                    section.hide(skip_digestion=True)

    def _import_tag(self, domain: str, tag: str, policy: str) -> str | None:
        manager = self._tag_managers[domain]
        existing = set(manager._existing_tags())  # noqa: SLF001
        if domain == "selection":
            existing.update(self.selections.tags(skip_digestion=True))
        if tag not in existing:
            return tag
        if policy == "skip":
            return None
        if policy == "raise":
            raise ValueError(f"Cannot import {domain} tag {tag!r}: it already exists.")
        suffix = 2
        candidate = f"{tag}_{suffix}"
        while candidate in existing:
            suffix += 1
            candidate = f"{tag}_{suffix}"
        return candidate

    @staticmethod
    def _restored_layer_tag(
        requested_layer_tag: Any,
        *,
        original_object_tag: str,
        layer_tag_map: dict[str, str],
    ) -> str | None:
        """Preserve the distinction between implicit and user-owned layers."""
        if requested_layer_tag == original_object_tag and requested_layer_tag not in layer_tag_map:
            return None
        return layer_tag_map.get(requested_layer_tag, requested_layer_tag)

    def _missing_anchor_indices(self, indices: list) -> list[int]:
        n_atoms = int(self._molsys.get_n_atoms()) if self._molsys is not None else 0
        return sorted({int(index) for index in indices if int(index) < 0 or int(index) >= n_atoms})

    @staticmethod
    def _broken_anchor_reason(missing: list[int], *, empty: bool = False) -> str:
        if empty:
            return "Anchor contains no atoms."
        return f"Missing anchor atom indices: {missing}"

    def _topologically_ordered_regions(self, records: list) -> list:
        """Return records ordered so every dependency precedes its dependents.

        Raises ``ValueError`` if the dependency graph has a cycle or references
        an operand uid that is not present in the document.
        """
        by_uid = {}
        for record in records:
            uid = record.get("uid")
            if uid is not None:
                by_uid[str(uid)] = record

        ordered: list = []
        placed: set = set()
        visiting: set = set()

        def visit(record) -> None:
            uid = str(record.get("uid"))
            if uid in placed:
                return
            if uid in visiting:
                raise ValueError(f"Corrupt state: region dependency graph has a cycle involving {uid!r}.")
            visiting.add(uid)
            for dep_uid in Region._dependency_uids_from_provenance(  # noqa: SLF001
                dict(record.get("provenance", {}))
            ):
                dep = by_uid.get(str(dep_uid))
                if dep is None:
                    raise ValueError(f"Corrupt state: region {uid!r} depends on missing operand {dep_uid!r}.")
                visit(dep)
            visiting.discard(uid)
            placed.add(uid)
            ordered.append(record)

        for record in records:
            visit(record)
        return ordered

    def _restore_active_selection(self, active: Any) -> None:
        if not isinstance(active, dict):
            return
        indices = self._resolve_saved_atoms(active.get("atom_indices") or [], active.get("identity"))
        if isinstance(indices, list) and indices:
            self.active_selection.set(indices, skip_digestion=True)
        else:
            self.active_selection.clear(skip_digestion=True)
        pick = active.get("pick")
        if isinstance(pick, dict) and not getattr(self, "_state_reindexing", False):
            projection = _selection_projection(pick)
            if "items" in projection and projection["atom_indices"] == list(indices or []):
                self._last_active_selection_event = deepcopy(pick)
                self._last_active_selection_event["items"] = projection["items"]
                self._send(projection)

    def _restore_whole_state(self, whole: Any, *, clear_first: bool) -> None:
        if not isinstance(whole, dict):
            return
        representation = whole.get("representation")
        preset = whole.get("preset")
        params = dict(whole.get("params") or {})
        name = whole.get("scene_style_name")
        color_scheme = whole.get("color_scheme")
        if representation is not None or preset is not None or params:
            if isinstance(color_scheme, str) and color_scheme.strip():
                params["color_scheme"] = color_scheme.strip()
            self.whole._apply_representation(
                representation, preset, params, style_name=name if isinstance(name, str) else None
            )
        elif isinstance(color_scheme, str) and color_scheme:
            self.whole.set_color_scheme(color_scheme, skip_digestion=True)
        elif (
            clear_first
            and "representation" in whole
            and "preset" in whole
            and self._whole_has_explicit_representation()
        ):
            # A full checkpoint with both fields null records the loader's
            # default. Otherwise Undo would keep the first explicit style.
            self.whole.set_representation(skip_digestion=True)
        if whole.get("visible") is False:
            self.whole.hide(skip_digestion=True)
        elif whole.get("visible") is True:
            self.whole.show(skip_digestion=True)
        self._restore_atom_colors(whole)

    def _restore_region_v2(self, record: dict, *, structure_index: int | None = None) -> Region | None:
        tag = record.get("tag")
        atom_indices = record.get("atom_indices")
        if not tag:
            return
        provenance = dict(record.get("provenance") or {"kind": "imported", "state_version": 1})
        selection = record.get("selection")
        if not isinstance(selection, str):
            expression = provenance.get("expression")
            # Non-string selectors are serialized in the query provenance.
            # Keep their public metadata and the next export faithful without
            # replaying source indices from transferred/non-query recipes.
            selection = deepcopy(expression) if provenance.get("kind") == "query" and expression is not None else "all"
        if "unresolved_anchor" in provenance:
            atom_indices = []
        elif getattr(self, "_state_reindexing", False):
            missing_operands = [
                uid
                for uid in Region._dependency_uids_from_provenance(provenance)
                if (operand := self._region_by_uid(uid)) is None or "unresolved_anchor" in operand.provenance
            ]
            if missing_operands:
                provenance.update(broken=True, unresolved_anchor={"operands": missing_operands})
                atom_indices = []
            elif _uses_local_indices(provenance) or not Region._is_reevaluable_provenance(provenance):
                identity = record.get("identity")
                if atom_indices is None:
                    # Dynamic positional recipes store the identities of their
                    # visible members without treating cached indices as a recipe.
                    atom_indices = self._reindex_by_identity(identity)
                else:
                    atom_indices = self._resolve_saved_atoms(atom_indices, identity)
                if atom_indices is None:
                    provenance.update(broken=True, unresolved_anchor={"identity": identity})
                    atom_indices = []
                elif _uses_local_indices(provenance):
                    provenance = {"kind": "transferred", "source_recipe": provenance, "broken": True}
                if provenance.get("kind") == "active_selection":
                    provenance["atom_indices"] = list(atom_indices)
            else:
                atom_indices = None
        if not isinstance(atom_indices, list):
            if Region._is_reevaluable_provenance(provenance):  # noqa: SLF001
                with self._state_owner_context(record):
                    probe = Region(
                        self,
                        str(tag),
                        selection,
                        atom_indices=[],
                        uid=str(record["uid"]) if record.get("uid") is not None else None,
                        provenance=provenance,
                    )
                atom_indices = (
                    self._evaluate_region_provenance(
                        probe, structure_index=structure_index if record.get("mode") == "dynamic" else None
                    )
                    or []
                )
            else:
                return
        # Empty membership does not invalidate a recipe or its isolation. An
        # over-budget evaluation can freeze it to static while it is empty;
        # restore that snapshot without dropping its identity or changing mode.
        if (
            not atom_indices
            and "unresolved_anchor" not in provenance
            and not Region._is_reevaluable_provenance(provenance)
        ):
            return
        with self._state_owner_context(record):
            region = Region(
                self,
                tag,
                selection,
                atom_indices=[int(i) for i in atom_indices],
                uid=str(record["uid"]) if record.get("uid") is not None else None,
                provenance=provenance,
            )
        dict.__setitem__(self._regions, tag, region)
        region._enabled = record.get("enabled", True)  # noqa: SLF001
        saved_order = record.get("order")
        if saved_order is not None:
            # Creation and styling must carry the saved priority on the wire.
            # Assigning it only after those commands leaves native order stale.
            region.order = int(saved_order)

        representation = record.get("representation")
        preset = record.get("preset")
        params = dict(record.get("params") or {})
        has_visual = representation is not None or preset is not None or bool(params)
        if has_visual:
            region._send_create(include_visual=False)  # noqa: SLF001
            with self._retain_region_order(region) if saved_order is not None else nullcontext():
                region.set_representation(
                    representation,
                    preset=preset,
                    skip_digestion=True,
                    **params,
                )
        else:
            region._send_create()  # noqa: SLF001

        # mode is restored after the recipe/operands exist (topological order
        # guarantees it); it validates against the re-evaluability of the recipe.
        mode = record.get("mode")
        if mode == "dynamic":
            try:
                region._set_mode("dynamic")
            except ValueError:
                pass  # a recipe that is no longer re-evaluable stays static

        if record.get("hidden"):
            region.hide(skip_digestion=True)

        layer = record.get("layer")
        if isinstance(layer, str) and layer:
            region._set_layer_membership(layer)  # noqa: SLF001

        if "unresolved_anchor" not in provenance:
            self._restore_atom_colors(record, region)
        elif "color_property" in record:
            raise ValueError("Cannot resolve the region of a mapped scalar property.")
        return region

    def _restore_atom_colors(self, record: dict, region=None) -> None:
        owner = region._color_owner if region is not None else "whole"
        raw = record.get("color_layer")
        if not isinstance(raw, dict) or not raw:
            if "color_property" in record:
                raise ValueError("A scalar property needs its colour layer.")
            return
        if "color_property" in record and any(
            not isinstance(index, str)
            or not index.isascii()
            or not index.isdecimal()
            or (index.startswith("0") and len(index) > 1)
            or type(rgb) is not int
            for index, rgb in raw.items()
        ):
            raise ValueError("Invalid scalar colour layer.")
        colors = {int(index): int(color) for index, color in raw.items()}
        atom_map = None
        if self._state_reindexing:
            ordered = sorted(colors)
            resolved = self._resolve_saved_atoms(ordered, record.get("color_identity"))
            if resolved is None or len(set(resolved)) != len(ordered):
                if "color_property" in record:
                    raise ValueError("Cannot uniquely resolve the atoms of a mapped scalar property.")
                return
            atom_map = dict(zip(ordered, resolved, strict=True))
        if "color_property" in record:
            from .._scalar_property import restore

            self._color_properties[owner] = restore(
                deepcopy(record["color_property"]), colors, self.molsys, region, atom_map
            )
        else:
            self._color_properties.pop(owner, None)
        self._atom_color_layers[owner] = colors if atom_map is None else {atom_map[i]: colors[i] for i in ordered}


StateMixin.__module__ = "molsysviewer.viewer"
for _name, _value in StateMixin.__dict__.items():
    if callable(_value):
        try:
            _value.__module__ = "molsysviewer.viewer"
        except Exception as exc:
            emit_suppressed_exception(
                "StateMixin.__module_assignment__",
                exc,
                context={"callable": _name},
            )
