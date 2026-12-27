from __future__ import annotations

from copy import deepcopy
from typing import Any

import molsysmt as msm
import numpy as np
from smonitor import signal

from . import pyunitwizard as puw
from ._private.argdigest import digest
from ._private.python_snippets import python_call, python_state_fragment
from ._private.smonitor_emit import emit_suppressed_exception
from .layers import Measurement
from .scene_history import records_scene_history

_MEASUREMENT_POLICIES = {"atom", "centroid", "representative_atom"}
_NM_TO_ANGSTROM = puw.conversion_factor("nm", "angstroms")

_REPRESENTATIVE_DEFAULTS = {
    "protein": "CA",
    "nucleic": "P",
    "lipid": "P",
    "other": "",
}
_EndpointMetadata = tuple[list[str], list[str], list[list[int]]]
_Sample = float | str


def _measurement_series(options: dict) -> list[_Sample] | None:
    samples = options.get("frame_samples", options.get("value_series"))
    return samples if isinstance(samples, list) and samples else None


def _set_samples(options: dict, samples: list[_Sample] | None, index: int) -> None:
    """Keep the dense cache for complete series and explicit reasons for gaps."""
    for name in ("value", "value_series", "frame_samples"):
        options.pop(name, None)
    if samples:
        key = "frame_samples" if any(isinstance(value, str) for value in samples) else "value_series"
        options[key] = samples
        active = samples[index]
        if not isinstance(active, str):
            options["value"] = active


class MeasurementsManager:
    """Measurement manager bound to a View."""

    def __init__(self, view: Any) -> None:
        self._view = view
        self._endpoint_policy_default = "centroid"
        self._representative_atoms = dict(_REPRESENTATIVE_DEFAULTS)

    def __getitem__(self, tag: str) -> Measurement:
        layer = self.get(tag, skip_digestion=True)
        if layer is None:
            raise KeyError(tag)
        return layer

    @records_scene_history
    @signal(tags=["measurement"])
    @digest()
    def add(self, kind: str, *selections: Any, skip_digestion: bool = False, **kwargs: Any) -> Measurement:
        """Create a measurement of explicit *kind*."""
        methods = {
            "distance": self.add_distance,
            "angle": self.add_angle,
            "dihedral": self.add_dihedral,
        }
        try:
            method = methods[str(kind).strip().lower()]
        except KeyError as exc:
            raise ValueError(f"Unsupported measurement kind {kind!r}; choose from {sorted(methods)}.") from exc
        return method(*selections, skip_digestion=True, **kwargs)

    def _ensure_layer(self, tag: str, *, layer_tag: str | None = None) -> Measurement:
        tag = self._view._tag_managers["measurement"].validate(tag)  # noqa: SLF001
        resolved_layer_tag = str(layer_tag).strip() if layer_tag is not None else tag
        self._view._ensure_layer_group(  # noqa: SLF001
            resolved_layer_tag,
            kind="measurement",
            provenance="user" if layer_tag is not None else "auto",
        )
        measurement = Measurement(self._view, tag, layer_tag=resolved_layer_tag, meta={})
        self._view._scene_objects[("measurement", tag)] = measurement  # noqa: SLF001
        return measurement

    def _measurement_layer(self, tag: str) -> Measurement | None:
        layer = self._view._scene_objects.get(("measurement", tag))  # noqa: SLF001
        if layer is None or getattr(layer, "kind", None) != "measurement":
            return None
        return layer

    def _require_measurement_layer(self, tag: str) -> Measurement:
        layer = self._measurement_layer(tag)
        if layer is None:
            raise ValueError(f"No measurement layer found for tag {tag!r}.")
        return layer

    def _creation_python(self, tag: str) -> str:
        """Copy the measured endpoints and visual, without reusing sampled values."""
        layer = self._require_measurement_layer(tag)
        history = self._view._measurement_history  # noqa: SLF001
        record = next((item for item in history if item.get("tag") == tag), None)
        if layer.broken or not record or record.get("broken"):
            raise ValueError(f"Recreate measurement {tag!r} with valid anchors before copying it.")
        operations = {
            "add_distance_measurement": ("view.measurements.add_distance", 2),
            "add_angle_measurement": ("view.measurements.add_angle", 3),
            "add_dihedral_measurement": ("view.measurements.add_dihedral", 4),
        }
        op = record.get("op")
        options = record["options"]
        picks = options.get("picks_atom_indices")
        policy = options.get("endpoint_policy")
        if op not in operations or policy not in _MEASUREMENT_POLICIES:
            raise ValueError("This measurement kind or endpoint policy has no Copy Python equivalent.")
        target, count = operations[op]
        if (
            not picks
            or len(picks) != count
            or any(not pick or self._view._missing_anchor_indices(pick) for pick in picks)
        ):
            raise ValueError("Each measurement endpoint must have atoms in the loaded system.")
        kwargs = {"tag": tag, "endpoint_policy": policy}
        group = self._view.layers.get(layer.layer_tag)
        user_layer = group is not None and group.provenance == "user"
        if layer.layer_tag != tag or user_layer:
            kwargs["layer_tag"] = layer.layer_tag
        if policy != "centroid" and any(len(pick) > 1 for pick in picks):
            # The preferred atom can change after creation. A state fragment
            # keeps both the original picks and the specific representatives.
            endpoints = options.get("endpoint_atom_indices")
            if (
                not endpoints
                or len(endpoints) != count
                or any(len(atoms) != 1 or atoms[0] not in pick for pick, atoms in zip(picks, endpoints))
            ):
                raise ValueError("This measurement has no unambiguous saved representative atoms.")
            resolved = dict(kwargs, picks_atom_indices=picks, endpoint_atom_indices=endpoints)
            if options.get("style"):
                resolved["style"] = options["style"]
            fragment = {"op": op, "tag": tag, "options": resolved, "hidden": layer._hidden}
            layers = [{"tag": tag, "kind": "measurement"}] if user_layer and layer.layer_tag == tag else []
            return python_state_fragment(measurements=[fragment], layers=layers)
        if options.get("style"):
            kwargs["measurement_style"] = options["style"]
        code = python_call(target, picks, kwargs)
        if layer._hidden:
            code += "\n" + python_call("view.measurements.hide", (tag,))
        return code

    def _resolve_endpoint_atom_indices(self, arg: Any) -> list[int]:
        """Resolve an endpoint argument to a list of atom indices.

        Accepts a MolSysMT selection string or any iterable of integer indices.
        """
        if isinstance(arg, str):
            if self._view._molsys is None:  # noqa: SLF001
                raise ValueError("No molecular system loaded. Load a system before adding measurements.")
            return [
                int(i)
                for i in msm.select(
                    self._view._molsys,  # noqa: SLF001
                    selection=arg,
                    syntax="MolSysMT",
                    skip_digestion=True,
                )
            ]
        # `int(i)` is not cosmetic. Digestion hands this a numpy array, so a bare
        # `list(arg)` yields `np.int64` values, and those travel into the
        # `add_*_measurement` options. `np.int64` is not JSON-serializable, so
        # the message cannot cross the widget wire at all: the measurement is
        # created and queryable in Python and never renders. Measurements made
        # from the Studio subpanel were unaffected because their indices arrive
        # from JS as plain numbers, which is what made the defect look like a
        # Mol* problem rather than a serialization one.
        return [int(i) for i in arg]

    def _normalize_endpoint_policy(self, endpoint_policy: str | None) -> str:
        policy = self._endpoint_policy_default if endpoint_policy is None else str(endpoint_policy).strip().lower()
        if policy not in _MEASUREMENT_POLICIES:
            raise ValueError(
                f"Unsupported measurement endpoint policy {endpoint_policy!r}. Allowed: {sorted(_MEASUREMENT_POLICIES)}"
            )
        return policy

    def _normalize_representative_target(self, target: str) -> str:
        key = str(target).strip().lower()
        if key not in self._representative_atoms:
            raise ValueError(
                f"Unsupported representative-atom target {target!r}. Allowed: {sorted(self._representative_atoms)}"
            )
        return key

    def _atom_metadata_for_pick(self, atom_indices: list[int]) -> dict[str, list[Any]]:
        if self._view._molsys is None:  # noqa: SLF001
            return {"atom_name": [], "group_name": [], "group_type": []}
        try:
            values = msm.get(
                self._view._molsys,  # noqa: SLF001
                element="atom",
                selection=atom_indices,
                output_type="dictionary",
                atom_name=True,
                group_name=True,
                group_type=True,
                skip_digestion=True,
            )
        except Exception as exc:
            emit_suppressed_exception(
                "MeasurementsManager._atom_metadata_for_pick",
                exc,
                context={"atom_indices": repr(atom_indices)},
            )
            return {"atom_name": [], "group_name": [], "group_type": []}
        atom_names = list(values.get("atom_name", []) or [])
        group_names = list(values.get("group_name", []) or [])
        group_types = list(values.get("group_type", []) or [])
        return {"atom_name": atom_names, "group_name": group_names, "group_type": group_types}

    def _representative_category_for_pick(
        self,
        atom_indices: list[int],
        atom_names: list[str],
        group_types: list[str],
    ) -> str:
        normalized_group_types = {
            str(group_type).strip().lower() for group_type in group_types if str(group_type).strip()
        }
        if "amino acid" in normalized_group_types:
            return "protein"
        if "nucleotide" in normalized_group_types:
            return "nucleic"
        if "lipid" in normalized_group_types:
            return "lipid"
        atom_name_set = {str(name).strip().upper() for name in atom_names}
        if "CA" in atom_name_set:
            return "protein"
        if "P" in atom_name_set:
            return "nucleic" if len(atom_indices) <= 1 else "lipid"
        return "other"

    def _resolve_endpoint_metadata(
        self,
        picks_atom_indices: list[list[int]],
        endpoint_policy: str,
        saved_endpoints: list[list[int]] | None = None,
    ) -> _EndpointMetadata:
        endpoint_kinds: list[str] = []
        endpoint_labels: list[str] = []
        endpoint_atom_indices: list[list[int]] = []
        if saved_endpoints is not None and len(saved_endpoints) != len(picks_atom_indices):
            raise ValueError("A saved measurement must identify each representative endpoint.")
        for index, pick in enumerate(picks_atom_indices):
            clean_pick = [int(item) for item in pick]
            if len(clean_pick) == 0:
                endpoint_kinds.append("atom")
                endpoint_labels.append("atom")
                endpoint_atom_indices.append([])
                continue
            if len(clean_pick) == 1 or saved_endpoints is not None:
                selected = clean_pick if saved_endpoints is None else saved_endpoints[index]
                if len(selected) != 1 or selected[0] not in clean_pick:
                    raise ValueError("A saved representative must be one of its picked atoms.")
                metadata = self._atom_metadata_for_pick(selected)
                atom_name = str(metadata["atom_name"][0]).strip() if metadata["atom_name"] else "atom"
                endpoint_kinds.append("atom" if len(clean_pick) == 1 else "representative_atom")
                endpoint_labels.append(atom_name or "atom")
                endpoint_atom_indices.append(list(selected))
                continue
            if endpoint_policy == "centroid":
                endpoint_kinds.append("centroid")
                endpoint_labels.append("centroid")
                endpoint_atom_indices.append([])
                continue
            metadata = self._atom_metadata_for_pick(clean_pick)
            atom_names = [str(item).strip() for item in metadata["atom_name"]]
            group_types = [str(item).strip() for item in metadata["group_type"]]
            category = self._representative_category_for_pick(clean_pick, atom_names, group_types)
            preferred = self._representative_atoms.get(category, "") or self._representative_atoms.get("other", "")
            preferred = str(preferred).strip()
            chosen_index = clean_pick[0]
            chosen_label = atom_names[0] if atom_names else preferred or "representative_atom"
            if preferred:
                for atom_index, atom_name in zip(clean_pick, atom_names):
                    if atom_name.upper() == preferred.upper():
                        chosen_index = atom_index
                        chosen_label = atom_name
                        break
            endpoint_kinds.append("representative_atom")
            endpoint_labels.append(chosen_label or preferred or "representative_atom")
            endpoint_atom_indices.append([chosen_index])
        return endpoint_kinds, endpoint_labels, endpoint_atom_indices

    def _build_measurement_message(
        self,
        op: str,
        picks_atom_indices: list[list[int]],
        tag: str,
        *,
        layer_tag: str | None = None,
        endpoint_policy: str | None = None,
        endpoint_metadata: _EndpointMetadata | None = None,
        value: float | None = None,
        value_series: list[_Sample] | None = None,
        style: dict | None = None,
    ) -> dict:
        policy = self._normalize_endpoint_policy(endpoint_policy)
        endpoint_kinds, endpoint_labels, endpoint_atom_indices = endpoint_metadata or self._resolve_endpoint_metadata(
            picks_atom_indices, policy
        )
        options: dict = {
            "tag": tag,
            "layer_tag": layer_tag or tag,
            "picks_atom_indices": picks_atom_indices,
            "endpoint_kinds": endpoint_kinds,
            "endpoint_policy": policy,
            "endpoint_labels": endpoint_labels,
            "endpoint_atom_indices": endpoint_atom_indices,
        }
        if value is not None:
            options["value"] = float(value)
        if value_series is not None:
            _set_samples(options, value_series, self._active_series_index(len(value_series)))
        if style:
            options["style"] = dict(style)
        return {
            "op": op,
            "tag": tag,
            "options": options,
        }

    def _record_measurement(
        self,
        op: str,
        picks_atom_indices: list[list[int]],
        tag: str,
        *,
        layer_tag: str | None = None,
        endpoint_policy: str | None = None,
        endpoint_metadata: _EndpointMetadata | None = None,
        send: bool = False,
        value: float | None = None,
        value_series: list[_Sample] | None = None,
        style: dict | None = None,
    ) -> Measurement:
        layer = self._ensure_layer(tag, layer_tag=layer_tag)
        msg = self._build_measurement_message(
            op,
            picks_atom_indices,
            tag,
            layer_tag=getattr(layer, "layer_tag", tag),
            endpoint_policy=endpoint_policy,
            endpoint_metadata=endpoint_metadata,
            value=value,
            value_series=value_series,
            style=style,
        )
        if not send and value_series is None and self._view._molsys is not None:
            options = msg["options"]
            samples = self._compute_measurement_series(
                op, picks_atom_indices, options["endpoint_atom_indices"], options["endpoint_policy"]
            )
            if samples:
                _set_samples(options, samples, self._active_series_index(len(samples)))
        self._view._last_measurement_created_event = {  # noqa: SLF001
            "event": "interaction_measurement_created",
            "action": {
                "add_distance_measurement": "distance",
                "add_angle_measurement": "angle",
                "add_dihedral_measurement": "dihedral",
            }[op],
            "picked_count": len(picks_atom_indices),
            "picks_atom_indices": [list(item) for item in picks_atom_indices],
            "endpoint_kinds": msg["options"]["endpoint_kinds"],
            "endpoint_policy": msg["options"]["endpoint_policy"],
            "endpoint_labels": msg["options"]["endpoint_labels"],
            "endpoint_atom_indices": msg["options"]["endpoint_atom_indices"],
            "tag": tag,
        }
        if send:
            self._view._send(msg)  # noqa: SLF001
        else:
            self._view._record_measurement_message(msg)  # noqa: SLF001
        return layer

    def _endpoint_positions_nm(
        self, pick: list[int], ea_indices: list[int], policy: str, *, structure_indices: Any = "all"
    ) -> "np.ndarray | None":
        molsys = self._view._molsys  # noqa: SLF001
        if molsys is None:
            return None
        try:
            if policy == "centroid" and len(pick) > 1:
                atoms = pick
            elif ea_indices:
                atoms = [ea_indices[0]]
            elif pick:
                atoms = [pick[0]]
            else:
                return None
            result = msm.get(
                molsys,
                element="atom",
                selection=atoms,
                structure_indices=structure_indices,
                output_type="dictionary",
                coordinates=True,
                skip_digestion=True,
            )
            coords = result.get("coordinates")
            if coords is None:
                return None
            # Convert explicitly rather than letting `np.asarray` strip the
            # unit: this method's name promises nm, and a bare downcast returns
            # whatever unit the source happened to use while warning about it.
            # It works today only because MolSysMT standardizes to nm — an
            # implicit dependency on someone else's convention, over a number
            # that ends up in figures. `units_and_quantities.md` is explicit
            # that the conversion belongs here, in the body, and is named.
            arr = np.asarray(puw.get_value(coords, to_unit="nm"), dtype=float)
            if arr.ndim == 2:
                arr = arr[np.newaxis, :, :]
            if arr.ndim != 3 or arr.shape[-1] != 3:
                return None
            return arr.mean(axis=1)
        except Exception as exc:
            emit_suppressed_exception(
                "MeasurementsManager._endpoint_positions_nm",
                exc,
                context={"pick": repr(pick), "endpoint_atom_indices": repr(ea_indices), "policy": policy},
            )
            return None

    def _compute_measurement_series(
        self,
        op: str,
        picks_atom_indices: list[list[int]],
        endpoint_atom_indices: list[list[int]],
        endpoint_policy: str,
        *,
        structure_indices: Any = "all",
    ) -> list[_Sample] | None:
        positions = []
        for i, pick in enumerate(picks_atom_indices):
            ea = endpoint_atom_indices[i] if i < len(endpoint_atom_indices) else []
            pos = self._endpoint_positions_nm(pick, ea, endpoint_policy, structure_indices=structure_indices)
            if pos is None:
                return None
            positions.append(pos)

        try:
            if not positions or len({len(pos) for pos in positions}) != 1:
                return None
            finite_coordinates = np.isfinite(positions).all(axis=(0, 2))
            if op == "add_distance_measurement" and len(positions) == 2:
                values = np.linalg.norm(positions[1] - positions[0], axis=1) * _NM_TO_ANGSTROM
            elif op == "add_angle_measurement" and len(positions) == 3:
                v1 = positions[0] - positions[1]
                v2 = positions[2] - positions[1]
                n1 = np.linalg.norm(v1, axis=1)
                n2 = np.linalg.norm(v2, axis=1)
                denom = n1 * n2
                cosines = np.full(len(denom), np.nan)
                np.divide(np.einsum("ij,ij->i", v1, v2), denom, out=cosines, where=denom > 0)
                values = np.degrees(np.arccos(np.clip(cosines, -1.0, 1.0)))
            elif op == "add_dihedral_measurement" and len(positions) == 4:
                b1, b2, b3 = np.diff(positions, axis=0)
                n1, n2 = np.cross(b1, b2), np.cross(b2, b3)
                length = np.linalg.norm(b2, axis=1)
                axis = np.zeros_like(b2)
                np.divide(b2, length[:, None], out=axis, where=length[:, None] > 0)
                x = np.einsum("ij,ij->i", n1, n2)
                y = np.einsum("ij,ij->i", np.cross(axis, n1), n2)
                values = np.degrees(np.arctan2(y, x))
                values[(np.linalg.norm(n1, axis=1) == 0) | (np.linalg.norm(n2, axis=1) == 0)] = np.nan
            else:
                return None
            if np.all(np.isfinite(values)) and np.all(finite_coordinates):
                return values.tolist()
            samples = []
            for value, available in zip(values, finite_coordinates, strict=True):
                if not available:
                    samples.append("missing-coordinates")
                elif np.isfinite(value):
                    samples.append(float(value))
                else:
                    samples.append("undefined-geometry")
            return samples
        except Exception as exc:
            emit_suppressed_exception(
                "MeasurementsManager._compute_measurement_series",
                exc,
                context={"op": op, "endpoint_policy": endpoint_policy},
            )
            return None

    def _refresh_values_after_coordinate_edit(self, atoms: list[int], structures: list[int]) -> None:
        """Repair live values, reading only edited frames when a full cache exists."""
        edited = set(atoms)
        n_structures = self._view.player.n_structures
        for record in self._view._measurement_history:  # noqa: SLF001
            options = record.get("options", {})
            picks = options.get("picks_atom_indices", [])
            resolved = options.get("endpoint_atom_indices", [])
            policy = options.get("endpoint_policy", self._endpoint_policy_default)
            effective = [
                pick if policy == "centroid" else (resolved[i] if i < len(resolved) and resolved[i] else pick[:1])
                for i, pick in enumerate(picks)
            ]
            if not any(edited.intersection(endpoint) for endpoint in effective):
                continue
            cached = options.get("frame_samples", options.get("value_series"))
            _set_samples(options, None, 0)
            layer = self._measurement_layer(record.get("tag"))
            if layer is not None and layer.broken:
                continue
            has_full_cache = isinstance(cached, list) and len(cached) == n_structures
            values = self._compute_measurement_series(
                record["op"],
                picks,
                resolved,
                policy,
                structure_indices=structures if has_full_cache else "all",
            )
            if has_full_cache:
                for index, value in zip(structures, values or ["missing-coordinates"] * len(structures), strict=True):
                    cached[index] = value
            else:
                cached = values
            _set_samples(options, cached, self._active_series_index(len(cached)) if cached else 0)

    def _active_series_index(self, series_length: int, *, structure_index: int | None = None) -> int:
        if series_length <= 1:
            return 0
        if structure_index is None:
            structure_index = int(getattr(self._view, "_current_structure_index", 0))
        return min(max(structure_index, 0), series_length - 1)

    def _active_sample(self, options: dict, *, structure_index: int | None = None) -> _Sample | None:
        if samples := _measurement_series(options):
            return samples[self._active_series_index(len(samples), structure_index=structure_index)]
        return options.get("value")

    def _project_value(self, options: dict, *, structure_index: int | None = None) -> None:
        sample = self._active_sample(options, structure_index=structure_index)
        if sample is None or isinstance(sample, str):
            options.pop("value", None)
        else:
            options["value"] = sample

    def _send_measurement(
        self,
        op: str,
        picks_atom_indices: list[list[int]],
        tag: str,
        *,
        layer_tag: str | None = None,
        endpoint_policy: str | None = None,
        saved_endpoints: list[list[int]] | None = None,
        value: float | None = None,
        value_series: list[_Sample] | None = None,
        style: dict | None = None,
    ) -> Measurement:
        policy = self._normalize_endpoint_policy(endpoint_policy)
        metadata = self._resolve_endpoint_metadata(picks_atom_indices, policy, saved_endpoints)
        if value is None and value_series is None:
            value_series = self._compute_measurement_series(op, picks_atom_indices, metadata[2], policy)
        return self._record_measurement(
            op,
            picks_atom_indices,
            tag,
            layer_tag=layer_tag,
            endpoint_policy=endpoint_policy,
            endpoint_metadata=metadata,
            send=True,
            value=value,
            value_series=value_series,
            style=style,
        )

    def _sync_frontend_settings(self) -> None:
        self._view._send(  # noqa: SLF001
            {
                "op": "set_measurement_settings",
                "options": {
                    "endpoint_policy_default": self._endpoint_policy_default,
                    "representative_atoms": dict(self._representative_atoms),
                },
            }
        )

    @records_scene_history
    def _register_interactive_measurement(self, event: dict, *, tag: str | None = None) -> Measurement:
        action = event.get("action")
        picks = event.get("picks_atom_indices") or []
        if not isinstance(picks, list) or len(picks) == 0:
            raise ValueError("Interactive measurement event does not contain valid picks.")

        layer_tag = tag or event.get("tag") or self._view._next_measurement_tag()  # noqa: SLF001
        if not isinstance(layer_tag, str) or layer_tag.strip() == "":
            raise ValueError("Interactive measurement tag must be a non-empty string.")
        layer_tag = layer_tag.strip()
        event_policy = event.get("endpoint_policy")
        raw_value = event.get("value")
        event_value: float | None = float(raw_value) if raw_value is not None else None

        if action == "distance" and len(picks) == 2:
            layer = self._record_measurement(
                "add_distance_measurement",
                [list(picks[0]), list(picks[1])],
                layer_tag,
                endpoint_policy=event_policy,
                value=event_value,
            )
        elif action == "angle" and len(picks) == 3:
            layer = self._record_measurement(
                "add_angle_measurement",
                [list(picks[0]), list(picks[1]), list(picks[2])],
                layer_tag,
                endpoint_policy=event_policy,
                value=event_value,
            )
        elif action == "dihedral" and len(picks) == 4:
            layer = self._record_measurement(
                "add_dihedral_measurement",
                [list(picks[0]), list(picks[1]), list(picks[2]), list(picks[3])],
                layer_tag,
                endpoint_policy=event_policy,
                value=event_value,
            )
        else:
            raise ValueError("Stored interactive measurement is incomplete or unsupported.")

        event["tag"] = layer_tag
        if "endpoint_kinds" not in event:
            event["endpoint_kinds"], _, _ = self._resolve_endpoint_metadata(
                [list(item) for item in picks],
                self._normalize_endpoint_policy(event.get("endpoint_policy")),
            )
        if "endpoint_policy" not in event:
            event["endpoint_policy"] = self._endpoint_policy_default
        if "endpoint_labels" not in event:
            _, event["endpoint_labels"], event["endpoint_atom_indices"] = self._resolve_endpoint_metadata(
                [list(item) for item in picks],
                self._normalize_endpoint_policy(event.get("endpoint_policy")),
            )
        if "endpoint_atom_indices" not in event:
            _, _, event["endpoint_atom_indices"] = self._resolve_endpoint_metadata(
                [list(item) for item in picks],
                self._normalize_endpoint_policy(event.get("endpoint_policy")),
            )
        self._view._last_measurement_created_event = dict(event)  # noqa: SLF001
        return layer

    @signal(tags=["measurement", "query"])
    @digest()
    def records(self, *, skip_digestion: bool = False) -> list[dict]:
        """Return detached replay records with the current structure's sample."""
        records = deepcopy(self._view._measurement_history)  # noqa: SLF001
        for record in records:
            layer = self._measurement_layer(record.get("tag"))
            options = record.get("options", {})
            if getattr(layer, "broken", record.get("broken", False)):
                record["broken"] = True
                for key in ("value", "value_series", "frame_samples"):
                    options.pop(key, None)
            else:
                self._project_value(options)
        return records

    @signal(tags=["measurement", "query"])
    @digest()
    def count(self, *, skip_digestion: bool = False) -> int:
        return len(self._view._measurement_history)  # noqa: SLF001

    @signal(tags=["measurement"])
    @digest()
    def tags(self, skip_digestion: bool = False) -> list[str]:
        return [tag for kind, tag in self._view._scene_objects if kind == "measurement"]  # noqa: SLF001

    @signal(tags=["measurement"])
    @digest()
    def contains(self, tag: str, skip_digestion: bool = False) -> bool:
        return self._measurement_layer(tag) is not None

    @signal(tags=["measurement"])
    @digest()
    def get(self, tag: str, skip_digestion: bool = False) -> Measurement | None:
        return self._measurement_layer(tag)

    @signal(tags=["measurement", "query"])
    @digest()
    def info(self, tag: str | None = None, *, skip_digestion: bool = False) -> dict[str, Any] | list[dict[str, Any]]:
        items: list[dict] = []
        for record in self._view._measurement_history:  # noqa: SLF001
            layer_tag = record.get("tag")
            if tag is not None and layer_tag != tag:
                continue
            op = record.get("op")
            kind = {
                "add_distance_measurement": "distance",
                "add_angle_measurement": "angle",
                "add_dihedral_measurement": "dihedral",
            }.get(op, "measurement")
            picks = record.get("options", {}).get("picks_atom_indices", [])
            endpoint_kinds = record.get("options", {}).get("endpoint_kinds", [])
            endpoint_policy = record.get("options", {}).get("endpoint_policy", self._endpoint_policy_default)
            endpoint_labels = record.get("options", {}).get("endpoint_labels", [])
            endpoint_atom_indices = record.get("options", {}).get("endpoint_atom_indices", [])
            options = record.get("options") if isinstance(record.get("options"), dict) else {}
            raw_value = self._active_sample(options)
            status = raw_value if isinstance(raw_value, str) else None
            if raw_value is not None and status is None:
                v = float(raw_value)
                unit = "angstrom" if kind == "distance" else "degrees"
                stored_value = puw.standardize(puw.quantity(v, unit))
            else:
                stored_value = None
            layer = self._view._scene_objects.get(("measurement", layer_tag))  # noqa: SLF001
            if layer is not None and bool(getattr(layer, "broken", False)):
                # Contract S7: a broken measurement reports NO value. The stored number was
                # derived from atoms that no longer exist — restoring it onto a structure that
                # cannot produce it would surface a plausible, wrong figure. A stale number is
                # the worst outcome in this codebase: an error is loud, a missing value is
                # visible, but a believable wrong one ends up in a paper.
                stored_value = None
                status = "broken"
            items.append(
                {
                    "kind": kind,
                    "tag": layer_tag,
                    "owner": None if layer is None else layer.owner,
                    "layer_tag": getattr(layer, "layer_tag", layer_tag),
                    "n_picks": len(picks) if isinstance(picks, list) else 0,
                    "picks_atom_indices": [list(item) for item in picks] if isinstance(picks, list) else [],
                    "endpoint_kinds": list(endpoint_kinds) if isinstance(endpoint_kinds, list) else [],
                    "endpoint_policy": endpoint_policy
                    if isinstance(endpoint_policy, str)
                    else self._endpoint_policy_default,
                    "endpoint_labels": list(endpoint_labels) if isinstance(endpoint_labels, list) else [],
                    "endpoint_atom_indices": [list(item) for item in endpoint_atom_indices]
                    if isinstance(endpoint_atom_indices, list)
                    else [],
                    "value": stored_value,
                    **({"value_status": status} if status is not None else {}),
                    "visible": False if layer is None else not getattr(layer, "_hidden", False),
                    "active": False if layer is None else bool(getattr(layer, "_active", False)),
                    "broken": False if layer is None else bool(getattr(layer, "broken", False)),
                    "broken_reason": None if layer is None else getattr(layer, "broken_reason", None),
                }
            )
        if tag is None:
            return items
        if items:
            return items[0]
        raise ValueError(f"No measurement record found for tag {tag!r}.")

    @signal(tags=["measurement", "query"])
    @digest()
    def series(self, tag: str, *, skip_digestion: bool = False):
        """Return the stored or recomputed measurement time series for *tag*."""
        layer = self._measurement_layer(tag)
        if layer is not None and layer.broken:
            return None
        record = next((item for item in self._view._measurement_history if item.get("tag") == tag), None)  # noqa: SLF001
        if record is None:
            raise ValueError(f"No measurement layer found for tag {tag!r}.")
        op = record.get("op")
        kind = {
            "add_distance_measurement": "distance",
            "add_angle_measurement": "angle",
            "add_dihedral_measurement": "dihedral",
        }.get(op, "measurement")
        unit = "angstrom" if kind == "distance" else "degrees"
        options = record.get("options") if isinstance(record.get("options"), dict) else {}
        if "frame_samples" in options:
            return None
        raw_series = options.get("value_series")
        if isinstance(raw_series, list) and len(raw_series) > 0:
            return puw.standardize(puw.quantity([float(item) for item in raw_series], unit))
        raw_value = options.get("value")
        if raw_value is not None:
            return puw.standardize(puw.quantity([float(raw_value)], unit))

        picks = options.get("picks_atom_indices")
        endpoint_atom_indices = options.get("endpoint_atom_indices")
        endpoint_policy = options.get("endpoint_policy", self._endpoint_policy_default)
        if (
            not isinstance(picks, list)
            or not isinstance(endpoint_atom_indices, list)
            or not isinstance(endpoint_policy, str)
        ):
            return None
        series = self._compute_measurement_series(op, picks, endpoint_atom_indices, endpoint_policy)
        if not series or any(isinstance(item, str) for item in series):
            return None
        return puw.standardize(puw.quantity([float(item) for item in series], unit))

    @signal(tags=["measurement", "query"])
    @digest()
    def frame_series(self, tag: str, *, skip_digestion: bool = False) -> dict:
        """Read one value and status per local structure, with source frame correspondence.

        Values use the explicit unit in the record. A missing value is None.
        Source runs encode [original start, local start, length] for each loaded source.
        """
        record = next((item for item in self._view._measurement_history if item.get("tag") == tag), None)
        if record is None:
            raise ValueError(f"No measurement layer found for tag {tag!r}.")
        options = record["options"]
        layer = self._measurement_layer(tag)
        count = self._view.player.n_structures
        samples = options.get("frame_samples", options.get("value_series"))
        if layer is not None and layer.broken:
            samples = ["broken"] * count
        elif samples is None or len(samples) != count:
            samples = (
                self._compute_measurement_series(
                    record["op"],
                    options["picks_atom_indices"],
                    options["endpoint_atom_indices"],
                    options["endpoint_policy"],
                )
                or ["missing-coordinates"] * count
            )
        endpoints = "picks_atom_indices" if options.get("endpoint_policy") == "centroid" else "endpoint_atom_indices"
        atoms = {atom for group in options.get(endpoints, []) for atom in group}
        sources = {
            source["source_id"]: source["structure_map"]
            for source in self._view.load_blocks
            if any(start <= atom < start + length for _, start, length in source["atom_map"]["runs"] for atom in atoms)
        }
        return {
            "tag": tag,
            "unit": "angstrom" if record["op"] == "add_distance_measurement" else "degree",
            "structure_indices": list(range(len(samples))),
            "values": [None if isinstance(value, str) else value for value in samples],
            "statuses": [value if isinstance(value, str) else "valid" for value in samples],
            "sources": sources,
        }

    @signal(tags=["measurement"])
    @digest()
    def settings(self, skip_digestion: bool = False) -> dict[str, Any]:
        return {
            "endpoint_policy_default": self._endpoint_policy_default,
            "representative_atoms": dict(self._representative_atoms),
        }

    @records_scene_history
    @signal(tags=["measurement"])
    @digest()
    def set_endpoint_policy(self, endpoint_policy: str, *, skip_digestion: bool = False) -> None:
        self._endpoint_policy_default = self._normalize_endpoint_policy(endpoint_policy)
        self._sync_frontend_settings()

    @records_scene_history
    @signal(tags=["measurement"])
    @digest()
    def set_representative_atom(self, target: str, atom_name: str, *, skip_digestion: bool = False) -> None:
        normalized_target = self._normalize_representative_target(target)
        value = str(atom_name).strip()
        self._representative_atoms[normalized_target] = value
        self._sync_frontend_settings()

    @records_scene_history
    @signal(tags=["measurement", "visibility"])
    @digest()
    def show(self, tag: str, skip_digestion: bool = False) -> Measurement:
        layer = self._require_measurement_layer(tag)
        layer.show(skip_digestion=True)
        return layer

    @records_scene_history
    @signal(tags=["measurement", "visibility"])
    @digest()
    def hide(self, tag: str, skip_digestion: bool = False) -> Measurement:
        layer = self._require_measurement_layer(tag)
        layer.hide(skip_digestion=True)
        return layer

    @records_scene_history
    @signal(tags=["measurement"])
    @digest()
    def delete(self, tag: str, skip_digestion: bool = False) -> None:
        layer = self._require_measurement_layer(tag)
        layer.delete(skip_digestion=True)

    @records_scene_history
    @signal(tags=["measurement"])
    @digest()
    def clear(self, tag: str | None = None, skip_digestion: bool = False) -> None:
        """Remove all measurements, or only the one identified by *tag*."""
        if tag is not None:
            self.delete(tag, skip_digestion=True)
            return
        for measurement_tag in self.tags(skip_digestion=True):
            self._require_measurement_layer(measurement_tag).delete(skip_digestion=True)

    @records_scene_history
    @signal(tags=["measurement"])
    @digest()
    def set_tag(self, tag: str, new_tag: str, skip_digestion: bool = False) -> Measurement:
        layer = self._require_measurement_layer(tag)
        layer.set_tag(new_tag, skip_digestion=True)
        return layer

    @records_scene_history
    @signal(tags=["measurement"])
    @digest()
    def set_layer_tag(self, tag: str, new_layer_tag: str, skip_digestion: bool = False) -> Measurement:
        layer = self._require_measurement_layer(tag)
        layer.set_layer_tag(new_layer_tag, skip_digestion=True)
        return layer

    @records_scene_history
    @signal(tags=["measurement"])
    @digest()
    def add_distance(
        self,
        selection_a: Any = None,
        selection_b: Any = None,
        *,
        atom_indices_a: Any = None,
        atom_indices_b: Any = None,
        tag: str | None = None,
        layer_tag: str | None = None,
        endpoint_policy: str | None = None,
        measurement_style: dict | None = None,
        skip_digestion: bool = False,
    ) -> Measurement:
        import warnings

        if atom_indices_a is not None:
            warnings.warn("atom_indices_a is deprecated; use selection_a instead.", DeprecationWarning, stacklevel=2)
            if selection_a is None:
                selection_a = atom_indices_a
        if atom_indices_b is not None:
            warnings.warn("atom_indices_b is deprecated; use selection_b instead.", DeprecationWarning, stacklevel=2)
            if selection_b is None:
                selection_b = atom_indices_b
        if selection_a is None or selection_b is None:
            raise ValueError("selection_a and selection_b are required.")
        object_tag = tag or self._view._next_measurement_tag()  # noqa: SLF001
        return self._send_measurement(
            "add_distance_measurement",
            [self._resolve_endpoint_atom_indices(selection_a), self._resolve_endpoint_atom_indices(selection_b)],
            object_tag,
            layer_tag=layer_tag,
            endpoint_policy=endpoint_policy,
            style=measurement_style,
        )

    @records_scene_history
    @signal(tags=["measurement"])
    @digest()
    def add_angle(
        self,
        selection_a: Any = None,
        selection_b: Any = None,
        selection_c: Any = None,
        *,
        atom_indices_a: Any = None,
        atom_indices_b: Any = None,
        atom_indices_c: Any = None,
        tag: str | None = None,
        layer_tag: str | None = None,
        endpoint_policy: str | None = None,
        measurement_style: dict | None = None,
        skip_digestion: bool = False,
    ) -> Measurement:
        import warnings

        if atom_indices_a is not None:
            warnings.warn("atom_indices_a is deprecated; use selection_a instead.", DeprecationWarning, stacklevel=2)
            if selection_a is None:
                selection_a = atom_indices_a
        if atom_indices_b is not None:
            warnings.warn("atom_indices_b is deprecated; use selection_b instead.", DeprecationWarning, stacklevel=2)
            if selection_b is None:
                selection_b = atom_indices_b
        if atom_indices_c is not None:
            warnings.warn("atom_indices_c is deprecated; use selection_c instead.", DeprecationWarning, stacklevel=2)
            if selection_c is None:
                selection_c = atom_indices_c
        if selection_a is None or selection_b is None or selection_c is None:
            raise ValueError("selection_a, selection_b, and selection_c are required.")
        object_tag = tag or self._view._next_measurement_tag()  # noqa: SLF001
        return self._send_measurement(
            "add_angle_measurement",
            [
                self._resolve_endpoint_atom_indices(selection_a),
                self._resolve_endpoint_atom_indices(selection_b),
                self._resolve_endpoint_atom_indices(selection_c),
            ],
            object_tag,
            layer_tag=layer_tag,
            endpoint_policy=endpoint_policy,
            style=measurement_style,
        )

    @records_scene_history
    @signal(tags=["measurement"])
    @digest()
    def add_dihedral(
        self,
        selection_a: Any = None,
        selection_b: Any = None,
        selection_c: Any = None,
        selection_d: Any = None,
        *,
        atom_indices_a: Any = None,
        atom_indices_b: Any = None,
        atom_indices_c: Any = None,
        atom_indices_d: Any = None,
        tag: str | None = None,
        layer_tag: str | None = None,
        endpoint_policy: str | None = None,
        measurement_style: dict | None = None,
        skip_digestion: bool = False,
    ) -> Measurement:
        import warnings

        if atom_indices_a is not None:
            warnings.warn("atom_indices_a is deprecated; use selection_a instead.", DeprecationWarning, stacklevel=2)
            if selection_a is None:
                selection_a = atom_indices_a
        if atom_indices_b is not None:
            warnings.warn("atom_indices_b is deprecated; use selection_b instead.", DeprecationWarning, stacklevel=2)
            if selection_b is None:
                selection_b = atom_indices_b
        if atom_indices_c is not None:
            warnings.warn("atom_indices_c is deprecated; use selection_c instead.", DeprecationWarning, stacklevel=2)
            if selection_c is None:
                selection_c = atom_indices_c
        if atom_indices_d is not None:
            warnings.warn("atom_indices_d is deprecated; use selection_d instead.", DeprecationWarning, stacklevel=2)
            if selection_d is None:
                selection_d = atom_indices_d
        if selection_a is None or selection_b is None or selection_c is None or selection_d is None:
            raise ValueError("selection_a, selection_b, selection_c, and selection_d are required.")
        object_tag = tag or self._view._next_measurement_tag()  # noqa: SLF001
        return self._send_measurement(
            "add_dihedral_measurement",
            [
                self._resolve_endpoint_atom_indices(selection_a),
                self._resolve_endpoint_atom_indices(selection_b),
                self._resolve_endpoint_atom_indices(selection_c),
                self._resolve_endpoint_atom_indices(selection_d),
            ],
            object_tag,
            layer_tag=layer_tag,
            endpoint_policy=endpoint_policy,
            style=measurement_style,
        )


__all__ = ["MeasurementsManager"]
