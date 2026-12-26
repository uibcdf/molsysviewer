from __future__ import annotations


class HistoryMixin:
    # Explicit navigation shares one renderer-ordering domain: a later reset
    # or focus can replace a pending snapshot before Mol* resolves its draw.
    _CAMERA_INTENT_OPS = frozenset({"set_camera_snapshot", "reset_view", "reset_camera", "zoom", "zoom_to_position"})

    # Ops that (re)define the current materialized molecular projection. Kept in
    # sync with the frontend STRUCTURE_LOAD_OPS (js popup-replay-log.ts).
    _MOLECULAR_LOAD_OPS = {
        "load_molsys_payload",
        "load_molsys_payload_ref",
        "load_molsys_array_payload_ref",
        "load_structure_from_string",
        "load_pdb_string",
        "load_structure_from_url",
        "load_pdb_id",
    }

    _SCENE_LOOK_KEYS = {
        "toggle_background": "background",
        "set_background_color": "background",
        "set_fog": "fog",
        "set_lighting": "lighting",
        "set_clip_planes": "clip_planes",
        "set_legend": "legend",
        "set_focus_fade": "focus_fade",
        "set_trajectory_plot": "trajectory_plot",
    }

    def _tag_from_message(self, msg: dict) -> str | None:
        tag = msg.get("tag")
        if isinstance(tag, str) and tag:
            return tag
        options = msg.get("options")
        if isinstance(options, dict):
            opt_tag = options.get("tag")
            if isinstance(opt_tag, str) and opt_tag:
                return opt_tag
        return None

    def _kind_from_message(self, msg: dict) -> str | None:
        kind = msg.get("kind")
        if isinstance(kind, str) and kind:
            return kind
        op = msg.get("op")
        if op == "add_label" or op == "update_label":
            return "annotation"
        if op in {"add_distance_measurement", "add_angle_measurement", "add_dihedral_measurement"}:
            return "measurement"
        if isinstance(op, str) and op.startswith("add_"):
            return "shape"
        return None

    def _rewrite_history_layer_tag(
        self,
        history: list[dict],
        old_tag: str,
        new_tag: str,
        *,
        kind: str | None = None,
    ) -> list[dict]:
        rewritten: list[dict] = []
        for item in history:
            options = item.get("options")
            if (
                not isinstance(options, dict)
                or options.get("layer_tag") != old_tag
                or (kind not in {None, "layer"} and self._kind_from_message(item) != kind)
            ):
                rewritten.append(item)
                continue
            updated = dict(item)
            updated_options = dict(options)
            updated_options["layer_tag"] = new_tag
            updated["options"] = updated_options
            rewritten.append(updated)
        return rewritten

    def _rewrite_scene_layer_histories(self, old_tag: str, new_tag: str, kind: str) -> None:
        if kind in {"layer", "shape"}:
            self._shape_history = self._rewrite_history_layer_tag(self._shape_history, old_tag, new_tag)
        if kind in {"layer", "annotation"}:
            self._annotation_history = self._rewrite_history_layer_tag(self._annotation_history, old_tag, new_tag)
        if kind in {"layer", "measurement"}:
            self._measurement_history = self._rewrite_history_layer_tag(self._measurement_history, old_tag, new_tag)

    def _record_shape_message(self, msg: dict) -> None:
        op = msg.get("op")
        if not isinstance(op, str):
            return

        if op == "delete_layer":
            cleared_tag = msg.get("tag")
            kind = msg.get("kind")
            if not isinstance(cleared_tag, str) or kind not in {"shape", "layer"}:
                return
            self._shape_history = [m for m in self._shape_history if self._tag_from_message(m) != cleared_tag]
            return

        if op == "set_layer_tag":
            old_tag = msg.get("tag")
            new_tag = msg.get("new_tag")
            kind = msg.get("kind")
            if not isinstance(old_tag, str) or not isinstance(new_tag, str) or kind not in {"shape", "layer"}:
                return
            self._rewrite_scene_layer_histories(old_tag, new_tag, kind)
            if kind != "shape":
                return
            rewritten: list[dict] = []
            for item in self._shape_history:
                tag = self._tag_from_message(item)
                if tag != old_tag:
                    rewritten.append(item)
                    continue
                updated = dict(item)
                updated["tag"] = new_tag
                options = updated.get("options")
                if isinstance(options, dict):
                    options = dict(options)
                    options["tag"] = new_tag
                    updated["options"] = options
                rewritten.append(updated)
            self._shape_history = rewritten
            return

        if op == "clear_shapes_by_tag":
            cleared_tag = msg.get("tag")
            frame_update = cleared_tag == self._BOX_TAG and type(msg.get("box_frame_update")) is int
            if not frame_update and (cleared_tag is None or cleared_tag == self._BOX_TAG):
                self._box_visible = False
                self._box_record = None
            if cleared_tag is None:
                self._shape_history.clear()
                return
            if not isinstance(cleared_tag, str):
                return
            self._shape_history = [m for m in self._shape_history if self._tag_from_message(m) != cleared_tag]
            return

        if op == "clear_scene" and (msg.get("options") or {}).get("shapes") is True:
            self._box_visible = False
            self._box_record = None
            return

        if op in {"add_label", "add_distance_measurement", "add_angle_measurement", "add_dihedral_measurement"}:
            return

        if not op.startswith("add_"):
            return

        self._shape_history.append(dict(msg))

    def _record_annotation_message(self, msg: dict) -> None:
        op = msg.get("op")
        if not isinstance(op, str):
            return

        if op == "clear_scene":
            options = msg.get("options")
            if isinstance(options, dict) and bool(options.get("labels")):
                self._annotation_history.clear()
            return

        if op == "delete_layer":
            cleared_tag = msg.get("tag")
            kind = msg.get("kind")
            if not isinstance(cleared_tag, str) or kind not in {"annotation", "layer"}:
                return
            self._annotation_history = [m for m in self._annotation_history if self._tag_from_message(m) != cleared_tag]
            return

        if op == "set_layer_tag":
            old_tag = msg.get("tag")
            new_tag = msg.get("new_tag")
            kind = msg.get("kind")
            if not isinstance(old_tag, str) or not isinstance(new_tag, str) or kind not in {"annotation", "layer"}:
                return
            self._rewrite_scene_layer_histories(old_tag, new_tag, kind)
            if kind != "annotation":
                return
            rewritten: list[dict] = []
            for item in self._annotation_history:
                tag = self._tag_from_message(item)
                if tag != old_tag:
                    rewritten.append(item)
                    continue
                updated = dict(item)
                updated["tag"] = new_tag
                options = updated.get("options")
                if isinstance(options, dict):
                    options = dict(options)
                    options["tag"] = new_tag
                    updated["options"] = options
                rewritten.append(updated)
            self._annotation_history = rewritten
            return

        if op == "update_label":
            updated_tag = self._tag_from_message(msg)
            if updated_tag is None:
                return
            rewritten: list[dict] = []
            for item in self._annotation_history:
                if self._tag_from_message(item) != updated_tag:
                    rewritten.append(item)
                    continue
                updated = dict(item)
                options = updated.get("options")
                if isinstance(options, dict):
                    options = dict(options)
                else:
                    options = {}
                new_options = msg.get("options")
                if isinstance(new_options, dict):
                    if "text" in new_options:
                        options["text"] = new_options["text"]
                    if "atom_indices" in new_options:
                        options["atom_indices"] = new_options["atom_indices"]
                    if "tag" in new_options:
                        options["tag"] = new_options["tag"]
                    if "layer_tag" in new_options:
                        options["layer_tag"] = new_options["layer_tag"]
                    if "style" in new_options:
                        options["style"] = dict(new_options["style"] or {})
                    for key in (
                        "position",
                        "position_unit",
                        "offset",
                        "offset_mode",
                        "offset_unit",
                        "leader_line",
                        "leader_line_style",
                    ):
                        if key in new_options:
                            if new_options[key] is None:
                                options.pop(key, None)
                            else:
                                options[key] = new_options[key]
                updated["options"] = options
                if "broken" in msg:
                    updated["broken"] = bool(msg["broken"])
                if "broken_reason" in msg:
                    updated["broken_reason"] = msg["broken_reason"]
                rewritten.append(updated)
            self._annotation_history = rewritten
            return

        if op != "add_label":
            return

        self._annotation_history.append(dict(msg))

    def _record_measurement_message(self, msg: dict) -> None:
        op = msg.get("op")
        if not isinstance(op, str):
            return

        if op == "delete_layer":
            cleared_tag = msg.get("tag")
            kind = msg.get("kind")
            if not isinstance(cleared_tag, str) or kind not in {"measurement", "layer"}:
                return
            self._measurement_history = [
                m for m in self._measurement_history if self._tag_from_message(m) != cleared_tag
            ]
            return

        if op == "set_layer_tag":
            old_tag = msg.get("tag")
            new_tag = msg.get("new_tag")
            kind = msg.get("kind")
            if not isinstance(old_tag, str) or not isinstance(new_tag, str) or kind not in {"measurement", "layer"}:
                return
            self._rewrite_scene_layer_histories(old_tag, new_tag, kind)
            if kind != "measurement":
                return
            rewritten: list[dict] = []
            for item in self._measurement_history:
                tag = self._tag_from_message(item)
                if tag != old_tag:
                    rewritten.append(item)
                    continue
                updated = dict(item)
                updated["tag"] = new_tag
                options = updated.get("options")
                if isinstance(options, dict):
                    options = dict(options)
                    options["tag"] = new_tag
                    updated["options"] = options
                rewritten.append(updated)
            self._measurement_history = rewritten
            return

        if op not in {"add_distance_measurement", "add_angle_measurement", "add_dihedral_measurement"}:
            return

        tag = self._tag_from_message(msg)
        if isinstance(tag, str):
            self._measurement_history = [
                item for item in self._measurement_history if self._tag_from_message(item) != tag
            ]
        self._measurement_history.append(dict(msg))

    def _record_selection_message(self, msg: dict) -> None:
        op = msg.get("op")
        if not isinstance(op, str):
            return

        if op == "clear_selections":
            self._selection_history.clear()
            return

        if op == "delete_selection":
            cleared_tag = msg.get("tag")
            if not isinstance(cleared_tag, str):
                return
            self._selection_history = [m for m in self._selection_history if m.get("tag") != cleared_tag]
            return

        if op == "set_selection_tag":
            old_tag = msg.get("tag")
            new_tag = msg.get("new_tag")
            if not isinstance(old_tag, str) or not isinstance(new_tag, str):
                return
            rewritten: list[dict] = []
            for item in self._selection_history:
                if item.get("tag") != old_tag:
                    rewritten.append(item)
                    continue
                updated = dict(item)
                updated["tag"] = new_tag
                rewritten.append(updated)
            self._selection_history = rewritten
            return

        if op != "save_selection":
            return

        self._selection_history.append(dict(msg))

    def _record_scene_look_message(self, msg: dict) -> None:
        key = self._SCENE_LOOK_KEYS.get(msg.get("op"))
        if key is not None:
            previous_record = self._scene_look.get(key)
            if key == "lighting":
                # The renderer applies partial updates. Keep their cumulative
                # intent, with specular normalized to its actual diffuse alias.
                previous = self._scene_look.get(key, {})
                value = {"op": "set_lighting", **{k: previous[k] for k in ("ambient", "diffuse") if k in previous}}
                if "ambient" in msg:
                    value["ambient"] = msg["ambient"]
                diffuse = msg.get("diffuse", msg.get("specular"))
                if diffuse is not None:
                    value["diffuse"] = diffuse
                self._scene_look[key] = value
            else:
                self._scene_look[key] = dict(msg)
            history = getattr(self, "history", None)
            if (
                history is not None
                and not history._depth
                and not history._suspended
                and self._scene_look[key] != previous_record
            ):
                # Environment controls are not camera telemetry. A changed
                # setting must retire a pending Movie/capture even between draws.
                history._edit_revision += 1

    def _remap_scene_look_message(self, msg: dict, atom_index_map: dict[int, int] | None) -> dict | None:
        if atom_index_map is None or msg.get("op") != "set_focus_fade":
            return dict(msg)
        options = msg.get("options")
        if not isinstance(options, dict):
            return dict(msg)
        focus_atom_indices = options.get("focus_atom_indices")
        if focus_atom_indices is None:
            return dict(msg)
        remapped = self._remap_indices(focus_atom_indices, atom_index_map)
        if not remapped:
            return None
        updated = dict(msg)
        updated_options = dict(options)
        updated_options["focus_atom_indices"] = remapped
        updated["options"] = updated_options
        return updated

    def _send(self, msg: dict) -> None:
        if msg.get("op") in self._MOLECULAR_LOAD_OPS:
            self._current_molecular_projection = msg
            self._display_settings.has_molecular_system = True
        self._record_shape_message(msg)
        self._record_annotation_message(msg)
        self._record_measurement_message(msg)
        self._record_selection_message(msg)
        self._record_scene_look_message(msg)
        if msg.get("op") in self._CAMERA_INTENT_OPS:
            msg = self._prepare_camera_intent_message(msg)
        if self._ready:
            self._deliver_transport_message(msg)
        self._sync_scene_object_summaries_for_message(msg)
        self._project_edited()

    def _send_runtime_only(self, msg: dict) -> None:
        if msg.get("op") in self._CAMERA_INTENT_OPS:
            msg = self._prepare_camera_intent_message(msg)
            self._project_edited()
        if self._ready:
            self._deliver_transport_message(msg)

    def _send_replay(self, msg: dict) -> None:
        if msg.get("op") in self._MOLECULAR_LOAD_OPS:
            self._current_molecular_projection = msg
            self._display_settings.has_molecular_system = True
        if msg.get("op") in self._CAMERA_INTENT_OPS:
            msg = self._prepare_camera_intent_message(msg)
        if self._ready:
            self._deliver_transport_message(msg)
        self._sync_scene_object_summaries_for_message(msg)
        self._project_edited()

    def _get_shape_message(self, tag: str) -> dict | None:
        for msg in reversed(self._shape_history):
            if self._tag_from_message(msg) == tag:
                return dict(msg)
        return None

    def _replace_shape_message(self, tag: str, new_msg: dict) -> None:
        def is_shape_add(item: dict) -> bool:
            op = item.get("op")
            return (
                isinstance(op, str)
                and op.startswith("add_")
                and op
                not in {"add_label", "add_distance_measurement", "add_angle_measurement", "add_dihedral_measurement"}
            )

        def rewrite(history: list[dict]) -> list[dict]:
            rewritten: list[dict] = []
            for item in history:
                if self._tag_from_message(item) == tag and is_shape_add(item):
                    rewritten.append(dict(new_msg))
                else:
                    rewritten.append(item)
            return rewritten

        self._shape_history = rewrite(self._shape_history)


__all__ = ["HistoryMixin"]
