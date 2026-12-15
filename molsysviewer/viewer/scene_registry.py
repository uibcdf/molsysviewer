from __future__ import annotations

from math import fsum
from uuid import uuid4

import molsysmt as msm

from .._pyunitwizard import puw
from ..layers import Layer, SceneObject


def _standardized_payload(quantity) -> tuple[object, str]:
    standardized = puw.standardize(quantity)
    return puw.get_value(standardized), str(puw.get_unit(standardized))


def _torsion_summary(quantity, unit: str) -> tuple[float | None, float | None]:
    statistics = getattr(msm.structure, "get_circular_statistics", None)
    if statistics is not None:
        result = statistics(quantity)
        direction = result["mean_direction"]
        mean = None if direction is None else float(puw.get_value(direction, to_unit=unit))
        return mean, result["resultant_length"]

    # MolSysViewer #393 / MolSysMT #739. Retire with the last supported
    # MolSysMT version lacking the operation. Keep provider errors visible.
    from math import atan2, cos, hypot, pi, sin

    radians = puw.get_value(quantity, to_unit="radian")
    if not len(radians):
        return None, None
    x = fsum(map(cos, radians)) / len(radians)
    y = fsum(map(sin, radians)) / len(radians)
    length = min(1.0, hypot(x, y))
    if length <= 1e-12:
        return None, length
    phase = atan2(y, x)
    direction = puw.quantity(pi if phase == -pi else phase, "radian")
    return float(puw.get_value(direction, to_unit=unit)), length


class SceneRegistryMixin:
    _ANNOTATION_SUMMARY_OPS = {"add_label", "update_label"}
    _MEASUREMENT_SUMMARY_OPS = {
        "add_distance_measurement",
        "add_angle_measurement",
        "add_dihedral_measurement",
        "set_measurement_settings",
    }
    _SHAPE_SUMMARY_OPS = {
        "add_sphere",
        "add_network_links",
        "add_alpha_sphere_set",
        "add_pocket_surface",
        "add_pocket_blob",
        "add_scalar_isosurface",
        "add_channel_tube",
        "add_tetrahedra",
        "add_triangle_faces",
        "add_anisotropy_ellipsoids",
        "add_displacement_vectors",
        "add_pharmacophore_features",
        "add_interaction_sites",
        "add_hbonds",
        "add_rings",
        "clear_shapes_by_tag",
    }

    def _annotation_summary_records(self) -> list[dict]:
        records = self.annotations.info(skip_digestion=True)
        return [
            {
                "kind": record.get("kind"),
                "tag": record.get("tag"),
                **({"owner": record["owner"]} if record.get("owner") is not None else {}),
                "layer_tag": record.get("layer_tag"),
                "text": record.get("text"),
                "style": dict(record.get("style") or {}),
                "n_atoms": int(record.get("n_atoms") or 0),
                "atom_indices": list(record.get("atom_indices") or []),
                "anchor": {
                    "type": "atoms",
                    "indices": list(record.get("atom_indices") or []),
                },
                "hidden": not bool(record.get("visible")),
                "broken": bool(record.get("broken")),
                "broken_reason": record.get("broken_reason"),
            }
            for record in records
        ]

    def _measurement_summary_records(self) -> list[dict]:
        records = []
        for record in self.measurements.info():
            value = record.get("value")
            kind = str(record.get("kind") or "measurement")
            source_unit = "angstrom" if kind == "distance" else "degree"
            standardized_value, unit = _standardized_payload(puw.quantity(0.0, source_unit) if value is None else value)
            atom_indices = sorted({int(index) for pick in record.get("picks_atom_indices") or [] for index in pick})
            records.append(
                {
                    "kind": kind,
                    "tag": record.get("tag"),
                    **({"owner": record["owner"]} if record.get("owner") is not None else {}),
                    "layer_tag": record.get("layer_tag"),
                    "n_picks": int(record.get("n_picks") or 0),
                    "atom_indices": atom_indices,
                    "value": None if value is None else float(standardized_value),
                    **({"value_status": record["value_status"]} if "value_status" in record else {}),
                    "unit": unit,
                    "endpoint_labels": list(record.get("endpoint_labels") or []),
                    "endpoint_policy": record.get("endpoint_policy"),
                    "hidden": not bool(record.get("visible")),
                    "broken": bool(record.get("broken")),
                    "broken_reason": record.get("broken_reason"),
                }
            )
        return records

    @staticmethod
    def _minmax_downsample(values: list[float], max_points: int = 240) -> tuple[list[float], list[int]]:
        if len(values) <= max_points:
            return list(values), list(range(len(values)))
        import math

        bucket_size = max(1, math.ceil(len(values) / max(1, max_points // 2)))
        sampled: list[tuple[int, float]] = []
        for start in range(0, len(values), bucket_size):
            bucket = values[start : start + bucket_size]
            low = min(range(len(bucket)), key=bucket.__getitem__)
            high = max(range(len(bucket)), key=bucket.__getitem__)
            for offset in sorted({low, high}):
                sampled.append((start + offset, float(bucket[offset])))
        return [value for _, value in sampled], [index for index, _ in sampled]

    def _measurement_series_payload(self, tag: str, request_id: int | None = None) -> dict:
        quantity = self.measurements.series(tag)
        if quantity is None:
            reading = self.measurements.frame_series(tag)
            statuses = reading["statuses"]
            indices = [i for i, value in enumerate(reading["values"]) if value is not None]
            quantity = puw.quantity([reading["values"][i] for i in indices], reading["unit"])
        else:
            statuses = None
        standardized, unit = _standardized_payload(quantity)
        values = [float(value) for value in standardized]
        if statuses is None:
            statuses = ["valid"] * len(values)
            indices = range(len(values))
        sparkline, sampled = self._minmax_downsample(values)
        n_frames = len(statuses)
        active = self.measurements._active_series_index(n_frames)
        start = max(0, min(active - 4, n_frames - 9))
        rows = [{"frame": i, "value": None, "status": statuses[i]} for i in range(start, min(start + 9, n_frames))]
        for frame, value in zip(indices, values, strict=True):
            if start <= frame < start + len(rows):
                rows[frame - start]["value"] = value
        if self.measurements.info(tag, skip_digestion=True)["kind"] == "dihedral":
            mean, length = _torsion_summary(quantity, unit)
            summary = {"mean_kind": "circular", "mean": mean, "resultant_length": length}
        else:
            summary = {"mean_kind": "arithmetic", "mean": fsum(values) / len(values) if values else None}
        return {
            "op": "measurement_series",
            "tag": tag,
            "request_id": request_id,
            "unit": unit,
            "n_frames": n_frames,
            "n_valid": len(values),
            **summary,
            "rows": rows,
            "sparkline": sparkline,
            "sparkline_indices": [indices[i] for i in sampled],
            "series_index": active if n_frames else None,
        }

    def _shape_summary_records(self) -> list[dict]:
        display = {
            "link": ("Links", "links"),
            "triangle-faces": ("Triangle Faces", "triangle_faces"),
            "channel-tube": ("Channel Tube", "channel_tube"),
            "anisotropy-ellipsoids": ("Anisotropy Ellipsoids", "anisotropy_ellipsoids"),
            "displacement-vectors": ("Displacement Vectors", "displacement_vectors"),
            "pocket-blob": ("Pocket Blob", "pocket_blob"),
            "scalar-isosurface": ("Pocket Blob", "pocket_blob"),
            "pocket-surface": ("Pocket Surface", "pocket_surface"),
            "alpha-sphere-set": ("Alpha Sphere Set", "alpha_sphere_set"),
            "hbonds": ("Hydrogen Bonds", "hbonds"),
            "rings": ("Rings", "rings"),
            "pharmacophore": ("Interaction Sites", "interaction_sites"),
        }

        def labels(kind: str) -> tuple[str, str]:
            return display.get(
                kind,
                (kind.replace("-", " ").replace("_", " ").title(), kind.replace("-", "_")),
            )

        records = []
        for record in self.shapes.info(skip_digestion=True):
            kind = str(record.get("kind") or "shape")
            title, subtitle = labels(kind)
            radius = record.get("radius")
            if radius is None:
                radius_payload = None
            else:
                quantity = radius if puw.is_quantity(radius) else puw.quantity(radius, "angstrom")
                magnitude, unit = _standardized_payload(quantity)
                radius_payload = {"magnitude": float(magnitude), "unit": unit}
            records.append(
                {
                    "op": record.get("op"),
                    "kind": record.get("kind"),
                    "tag": record.get("tag"),
                    **({"owner": record["owner"]} if record.get("owner") is not None else {}),
                    "layer_tag": record.get("layer_tag"),
                    "title": title,
                    "subtitle": subtitle,
                    "atom_indices": list(record.get("atom_indices") or []),
                    "hidden": not bool(record.get("visible")),
                    "color": record.get("color"),
                    "n_colors": record.get("n_colors"),
                    **({"iso_styles": record["iso_styles"]} if "iso_styles" in record else {}),
                    **(
                        {"pocket_display": record["pocket_display"], "can_section": self._molsys is not None}
                        if "pocket_display" in record
                        else {}
                    ),
                    "radius": radius_payload,
                    "n_radii": record.get("n_radii"),
                    "alpha": record.get("alpha"),
                    "radius_scale": record.get("radius_scale"),
                    "length_scale": record.get("length_scale"),
                    "broken": bool(record.get("broken")),
                    "broken_reason": record.get("broken_reason"),
                }
            )
        return records

    def _layer_summary_records(self) -> list[dict]:
        return [
            {
                "tag": record.get("tag"),
                **({"owner": record["owner"]} if record.get("owner") is not None else {}),
                "provenance": record.get("provenance"),
                "hidden": not bool(record.get("visible")),
            }
            for record in self.layers.info(skip_digestion=True)
        ]

    def _section_summary_records(self) -> list[dict]:
        records = []
        for record in self._section_history:
            if not isinstance(record.get("tag"), str):
                continue
            point, unit = _standardized_payload(puw.quantity(record.get("point", []), "nm"))
            records.append(
                {
                    "tag": str(record["tag"]),
                    "point": [float(value) for value in point],
                    "unit": unit,
                    "normal": [float(value) for value in record.get("normal", [])],
                    "invert": bool(record.get("invert", False)),
                    "hidden": bool(record.get("hidden", False)),
                    **({"owner": record["owner"]} if record.get("owner") is not None else {}),
                }
            )
        return records

    def _sync_annotation_summaries_runtime(self) -> None:
        self._send_runtime_only(
            {
                "op": "set_annotation_summaries",
                "annotations": self._annotation_summary_records(),
                "active_selection_count": len(self.active_selection.atom_indices),
                "system_loaded": self._molsys is not None,
            }
        )

    def _sync_measurement_summaries_runtime(self) -> None:
        settings = self.measurements.settings(skip_digestion=True)
        self._send_runtime_only(
            {
                "op": "set_measurement_summaries",
                "measurements": self._measurement_summary_records(),
                "endpoint_policy_default": settings["endpoint_policy_default"],
                "representative_atoms": settings["representative_atoms"],
                "active_selection_count": len(self.active_selection.group_indices),
                "structure_index": int(self._current_structure_index),
                "system_loaded": self._molsys is not None,
            }
        )

    def _sync_shape_summaries_runtime(self) -> None:
        self._send_runtime_only(
            {
                "op": "set_shape_summaries",
                "shapes": self._shape_summary_records(),
            }
        )

    def _sync_interaction_summaries_runtime(self) -> None:
        self._send_runtime_only(self.interactions._summary_message())

    def _sync_layer_summaries_runtime(self) -> None:
        self._send_runtime_only(
            {
                "op": "set_layer_summaries",
                "layers": self._layer_summary_records(),
            }
        )

    def _sync_section_summaries_runtime(self) -> None:
        self._send_runtime_only(
            {
                "op": "set_section_summaries",
                "sections": self._section_summary_records(),
                "active_selection_count": len(self.active_selection.atom_indices),
                "system_loaded": self._molsys is not None,
            }
        )

    def _sync_scene_object_summaries_for_message(self, msg: dict) -> None:
        op = msg.get("op")
        kind = msg.get("kind")
        if op in {"set_active_selection", "clear_active_selection"}:
            self._sync_section_summaries_runtime()
        if op in {"clear_all", "clear_scene"} or kind == "layer":
            self._sync_annotation_summaries_runtime()
            self._sync_measurement_summaries_runtime()
            self._sync_shape_summaries_runtime()
            self._sync_interaction_summaries_runtime()
            self._sync_layer_summaries_runtime()
            return
        if kind == "annotation" or op in self._ANNOTATION_SUMMARY_OPS:
            self._sync_annotation_summaries_runtime()
        elif kind == "measurement" or op in self._MEASUREMENT_SUMMARY_OPS:
            self._sync_measurement_summaries_runtime()
        elif kind == "interaction":
            self._sync_interaction_summaries_runtime()
        elif kind == "shape" or op in self._SHAPE_SUMMARY_OPS:
            self._sync_shape_summaries_runtime()

    @staticmethod
    def _scene_object_key(kind: str, tag: str) -> tuple[str, str]:
        return str(kind), str(tag)

    def _get_scene_object(self, kind: str, tag: str) -> SceneObject | None:
        return self._scene_objects.get(self._scene_object_key(kind, tag))

    def _project_site_pick(self, message: dict) -> dict:
        """Bind a keyed overlay's rendered projection to its current live handle."""
        if message.get("op") != "add_pharmacophore_features":
            return message
        options = message.get("options") or {}
        if not options.get("site_keys"):
            return message
        shape = self._get_scene_object("shape", options.get("tag"))
        if shape is None:
            return message
        if shape._site_pick_token is None:
            shape._site_pick_token = uuid4().hex
        pick = {"shape_reference": shape.reference, "token": shape._site_pick_token}
        return {**message, "options": {**options, "site_pick": pick}}

    def _receive_site_pick(self, payload: dict) -> dict:
        """Accept only a current keyed glyph and return the producer's actual key."""
        pick = payload.pop("site_pick")
        reported_key = payload.pop("entity_ref", None)
        payload.pop("tag", None)
        payload.pop("shape_reference", None)
        payload["pick_status"] = "stale_shape"
        if not isinstance(pick, dict):
            return payload
        reference, token, index = pick.get("shape_reference"), pick.get("token"), pick.get("index")
        if not isinstance(reference, str) or not reference.strip() or not isinstance(token, str):
            return payload
        shape = self.shapes.resolve(reference, skip_digestion=True)
        if shape is None or shape._site_pick_token != token:
            return payload
        record = self._get_shape_message(shape.tag) or {}
        keys = (record.get("options") or {}).get("site_keys") or []
        payload["pick_status"] = "invalid_site"
        if type(index) is not int or not 0 <= index < len(keys) or keys[index] != reported_key:
            return payload
        payload.update(tag=shape.tag, shape_reference=reference, entity_ref=keys[index], pick_status="current")
        return payload

    def _scene_objects_of_kind(self, kind: str):
        for (object_kind, tag), obj in self._scene_objects.items():
            if object_kind == kind:
                yield tag, obj

    def _unregister_layer(self, tag: str) -> None:
        layer = dict.pop(self._layers, tag, None)
        if layer is not None:
            layer._active = False
        self._sync_layer_summaries_runtime()

    def _reregister_layer(self, old_tag: str, new_tag: str, layer: Layer) -> None:
        if old_tag in self._layers:
            dict.pop(self._layers, old_tag, None)
        dict.__setitem__(self._layers, new_tag, layer)

    def _unregister_scene_object(self, kind: str, tag: str, *, notify: bool = True) -> None:
        status = getattr(self, "_shape_render_status", None)
        if isinstance(status, dict):
            status.pop(tag, None)
        obj = self._scene_objects.pop(self._scene_object_key(kind, tag), None)
        if obj is None:
            return
        obj._active = False
        if kind == "shape":
            self.shapes._by_reference.pop(obj.reference, None)
        layer_tag = getattr(obj, "layer_tag", None)
        if isinstance(layer_tag, str):
            layer = self._layers.get(layer_tag)
            if isinstance(layer, Layer) and len(layer.members) == 0 and layer.provenance == "auto":
                dict.pop(self._layers, layer_tag, None)
        if notify:
            self._sync_scene_object_summaries_for_message({"op": "delete_layer", "kind": kind})

    def _reregister_scene_object(self, old_tag: str, new_tag: str, obj: SceneObject) -> None:
        self._scene_objects.pop(self._scene_object_key(obj.kind, old_tag), None)
        self._scene_objects[self._scene_object_key(obj.kind, new_tag)] = obj
        self._sync_scene_object_summaries_for_message({"op": "set_layer_tag", "kind": obj.kind})

    def _sync_layer_group_hidden_state(self, layer_tag: str, *, notify: bool = True) -> None:
        layer = self._layers.get(layer_tag)
        if layer is None:
            return
        members = getattr(layer, "members", {})
        layer._hidden = bool(members) and all(getattr(item, "_hidden", False) for item in members.values())  # noqa: SLF001
        if notify:
            self._sync_layer_summaries_runtime()

    def _update_scene_object_history_layer_tag(self, kind: str, tag: str, layer_tag: str) -> None:
        def rewrite(history: list[dict]) -> list[dict]:
            rewritten: list[dict] = []
            for item in history:
                if self._tag_from_message(item) != tag:
                    rewritten.append(item)
                    continue
                updated = dict(item)
                options = updated.get("options")
                if isinstance(options, dict):
                    options = dict(options)
                else:
                    options = {}
                options["layer_tag"] = layer_tag
                updated["options"] = options
                rewritten.append(updated)
            return rewritten

        if kind == "shape":
            self._shape_history = rewrite(self._shape_history)
        elif kind == "annotation":
            self._annotation_history = rewrite(self._annotation_history)
        elif kind == "measurement":
            self._measurement_history = rewrite(self._measurement_history)

    def _set_scene_object_layer_tag(self, obj: SceneObject, new_layer_tag: str) -> None:
        text = str(new_layer_tag).strip()
        if text == "":
            raise ValueError("Layer tag must be a non-empty string.")
        old_layer_tag = getattr(obj, "layer_tag", None)
        if old_layer_tag == text:
            return
        provenance = "auto" if text == getattr(obj, "tag", None) else "user"
        self._ensure_layer_group(text, kind=getattr(obj, "kind", None), provenance=provenance)
        obj._layer_tag = text
        self._update_scene_object_history_layer_tag(obj.kind, obj.tag, text)
        if isinstance(old_layer_tag, str):
            old_layer = self._layers.get(old_layer_tag)
            if isinstance(old_layer, Layer) and len(old_layer.members) == 0 and old_layer.provenance == "auto":
                dict.pop(self._layers, old_layer_tag, None)
            else:
                self._sync_layer_group_hidden_state(old_layer_tag)
        self._sync_layer_group_hidden_state(text)
        self._sync_scene_object_summaries_for_message({"op": "set_layer_tag", "kind": obj.kind})

    def _cleanup_empty_layer_group(self, layer_tag: str) -> None:
        """Drop a grouping layer left empty (e.g. after a region moved out or
        was deleted), otherwise refresh its aggregate hidden state."""
        layer = self._layers.get(layer_tag)
        if isinstance(layer, Layer) and len(layer.members) == 0 and layer.provenance == "auto":
            dict.pop(self._layers, layer_tag, None)
        else:
            self._sync_layer_group_hidden_state(layer_tag)

    def _ensure_layer_group(
        self,
        layer_tag: str,
        *,
        kind: str | None = None,
        provenance: str = "auto",
    ) -> Layer:
        text = str(layer_tag).strip()
        if text == "":
            raise ValueError("Layer tag must be a non-empty string.")
        layer = self._layers.get(text)
        if layer is None:
            layer = Layer(self, text, kind=kind or "layer", meta={}, provenance=provenance)
            dict.__setitem__(self._layers, text, layer)
            self._sync_layer_summaries_runtime()
        else:
            if kind is not None:
                layer._kind = kind
            if provenance == "user":
                layer._promote_to_user()  # noqa: SLF001
                self._sync_layer_summaries_runtime()
        return layer

    def _move_or_rename_layer_group_for_object_tag_change(self, old_tag: str, new_tag: str, obj: SceneObject) -> None:
        old_layer = self._layers.get(old_tag)
        if isinstance(old_layer, Layer) and len(old_layer.members) == 1 and (obj.kind, obj.tag) in old_layer.members:
            dict.pop(self._layers, old_tag, None)
            old_layer._tag = new_tag
            dict.__setitem__(self._layers, new_tag, old_layer)
            return
        self._ensure_layer_group(new_tag, provenance="user")

    def _assert_nonstructural_tag_available(self, tag: str, *, current_tag: str | None = None) -> str:
        text = str(tag).strip()
        if text == "":
            raise ValueError("Tag must be a non-empty string.")
        if current_tag is not None and text == current_tag:
            return text
        if text in self._layers:
            raise ValueError(f"Non-structural tag {text!r} already exists.")
        return text

    def _assert_scene_object_tag_available(self, tag: str, *, current_tag: str | None = None) -> str:
        text = str(tag).strip()
        if text == "":
            raise ValueError("Tag must be a non-empty string.")
        if current_tag is not None and text == current_tag:
            return text
        return text


__all__ = ["SceneRegistryMixin"]
