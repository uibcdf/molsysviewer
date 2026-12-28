from __future__ import annotations

import json
from copy import deepcopy
from typing import Any

import molsysmt as msm
import numpy as np
from smonitor import signal

from .._private.argdigest import digest
from .._private.exceptions import ArgumentError
from .._private.image_illumination import normalize_illumination
from .._pyunitwizard import puw
from ..figures import FigureSpec
from ..regions import Region
from ..whole import Whole
from .signals import (
    camera_snapshot_extra as _camera_snapshot_extra,
)
from .signals import (
    zoom_signal_extra as _zoom_signal_extra,
)

_NM_TO_ANGSTROM = puw.conversion_factor("nm", "angstroms")


class SceneMixin:
    _BOX_TAG = "__msv_box"

    @signal(tags=["scene", "box", "edit"])
    @digest()
    def set_box(
        self,
        box=None,
        *,
        molecular_system=None,
        structure_indices: Any = "all",
        source_structure_indices: Any = "all",
        structure_pairing: str | None = None,
        skip_digestion: bool = False,
    ) -> None:
        """Assign the whole-system cell without moving coordinates.

        ``box`` requires length units and three row vectors, with shape (3, 3)
        or (selected structures, 3, 3). One submitted matrix applies uniformly
        to the selected structures. ``None`` removes the complete cell series.
        Initialization and removal require all destination structures; partial
        replacement requires an existing series.

        Alternatively, ``molecular_system`` declares a supported MolSysMT source
        from which to read the cell. Selected source/destination counts must
        agree, with ``structure_pairing='by_index'`` for more than one structure.
        Their times must agree when both are present. Sources never broadcast.

        This edit invalidates interactions only on affected structures, clears
        scene undo/redo, retains source correspondence and refreshes the canvas.
        Scientific data and input preparation are checked before mutation;
        arbitrary runtime/render failures do not have a rollback guarantee.
        """
        from .._private.argdigest.argument.box import _box_values
        from .._private.argdigest.argument.molecular_system import _normalize_paths
        from ..interactions import _indices

        if self._molsys is None:
            raise ValueError("No molecular system loaded.")
        if structure_pairing not in (None, "by_index"):
            raise ValueError("structure_pairing must be None or 'by_index'.")
        count = int(self._molsys.structures.n_structures)

        def selected(value, total, name):
            if value is None or isinstance(value, str) and value == "all":
                return list(range(total))
            result = _indices(value, total, name, unique=False).tolist()
            if not result or len(set(result)) != len(result):
                raise ValueError(f"{name} must contain nonempty, unique structure indices.")
            return result

        frames = selected(structure_indices, count, "structure_indices")
        complete = len(frames) == count
        source = molecular_system is not None
        if source:
            if box is not None:
                raise ValueError("Provide either box or molecular_system, not both.")
            molecular_system = _normalize_paths(molecular_system)
            source_count = int(msm.get(molecular_system, n_structures=True))
            source_frames = selected(source_structure_indices, source_count, "source_structure_indices")
            if len(source_frames) != len(frames):
                raise ValueError(
                    "Selected source and destination structure counts must agree; sources do not broadcast."
                )
            if len(frames) > 1 and structure_pairing != "by_index":
                raise ValueError("Reading multiple source cells requires structure_pairing='by_index'.")
            box = msm.get(molecular_system, structure_indices=source_frames, box=True)
            if box is None:
                raise ValueError("The declared source has no box information.")
            source_time = msm.get(molecular_system, structure_indices=source_frames, time=True)
            target_time = self._molsys.structures.time
            if source_time is not None and target_time is not None:
                if not np.allclose(
                    puw.get_value(source_time, to_unit="ps"),
                    puw.get_value(target_time, to_unit="ps")[frames],
                    rtol=1e-9,
                    atol=1e-9,
                ):
                    raise ValueError("Selected source times do not match the destination time axis.")
        elif (
            not (
                source_structure_indices is None
                or isinstance(source_structure_indices, str)
                and source_structure_indices == "all"
            )
            or structure_pairing is not None
        ):
            raise ValueError("Source selectors and pairing require molecular_system.")

        existing = self._molsys.structures.box
        if box is None:
            if not complete:
                raise ValueError("Box removal requires all destination structures.")
            if existing is None:
                return
            quantity = None
        else:
            values = _box_values(box)
            if len(values) != len(frames) and (source or len(values) != 1):
                raise ValueError("Box count must match the selected destination structures.")
            if existing is None and not complete:
                raise ValueError("Initialize every structure's box before replacing a subset.")
            updated = (
                np.empty((count, 3, 3), dtype=float)
                if existing is None
                else np.array(
                    puw.get_value(existing, to_unit="nm"),
                    dtype=float,
                    copy=True,
                )
            )
            updated[frames] = values
            quantity = puw.quantity(updated, "nm")

        analyses = getattr(self._molsys, "interactions", {})
        reconciled = {name: result.invalidate_structures(frames) for name, result in analyses.items()}
        previous_box = (
            None
            if existing is None
            else puw.quantity(
                np.array(puw.get_value(existing, to_unit="nm"), copy=True),
                "nm",
            )
        )
        msm.set(self._molsys, box=quantity)
        # Older compatible base providers can silently ignore cell initialization.
        # Verify through the same public scientific route used by projections.
        actual = msm.get(self._molsys, box=True)
        applied = (
            actual is None
            if quantity is None
            else (
                actual is not None
                and np.shape(puw.get_value(actual, to_unit="nm")) == np.shape(updated)
                and np.allclose(puw.get_value(actual, to_unit="nm"), updated, rtol=1e-12, atol=1e-12)
            )
        )
        if not applied:
            msm.set(self._molsys, box=previous_box)
            raise ValueError("MolSysMT did not apply the requested box. This edit requires a compatible provider.")
        if analyses:
            self._molsys.interactions = reconciled
        self.shapes._retire_derived(frames, deliver=False)
        self._apply_system_edit(self._molsys, interactions_policy="preserve", retire_derived=False)
        self._notify_molecular_change(frames)

    def _refresh_box_display(self):
        """Regenerate visible box edges from the current scientific cell."""
        if self._box_record is None:
            return
        if self._molsys.structures.box is None:
            self.hide_box(skip_digestion=True)
            return
        self._follow_box_frame(self.player.index)

    def _follow_box_frame(self, index: int, *, project: bool = True) -> None:
        """Retain the resolved cell; explicit navigation also projects it."""
        if self._box_record is not None:
            style = self._box_record
            if not project and style["structure_indices"] == index:
                return
            self._draw_box(
                style["color"], style["width"], style["alpha"], index, definition_change=False, project=project
            )

    @signal(tags=["scene", "box"])
    @digest()
    def show_box(
        self,
        color: Any = "grey",
        width: Any = 0.15,
        alpha: float = 1.0,
        structure_indices: Any = 0,
        skip_digestion: bool = False,
    ) -> None:
        """Render the unit-cell or simulation-box edges in the canvas.

        ``width`` is a positive finite scalar length. Bare numbers retain the
        frontend's angstrom convention; explicit length quantities are converted
        to angstrom independently of the session's standard-unit policy.
        """
        original_width = width
        if puw.is_quantity(width):
            width = puw.get_value(width, to_unit="angstrom")
        try:
            if isinstance(width, (bool, np.bool_)) or np.ndim(width) != 0:
                raise ValueError("The box width must be scalar.")
            width = float(width)
            if not np.isfinite(width) or width <= 0:
                raise ValueError("The box width must be positive and finite.")
        except (TypeError, ValueError, OverflowError) as error:
            raise ArgumentError(
                "width", value=original_width, message="expected a positive finite scalar length"
            ) from error
        # The digester turns an int into np.array([i]); int() on a 1-d array is an error
        # under NumPy 2, which broke show_box() even with its default arguments.
        if structure_indices is None or isinstance(structure_indices, str):
            sidx = 0
        else:
            sidx = int(np.asarray(structure_indices).reshape(-1)[0])

        self._draw_box(color, width, alpha, sidx, definition_change=True)

    def _draw_box(
        self, color, width: float, alpha: float, sidx: int, *, definition_change: bool, project: bool = True
    ) -> None:
        box_q = msm.get(self._molsys, element="system", box=True, structure_indices=[sidx], skip_digestion=True)
        if box_q is None:
            raise ValueError("The loaded system does not have box information.")

        # The frontend draws in Å. MolSysMT returns the box in the session's standard
        # length, which the user may have set to anything; convert explicitly
        # (uibcdf/molsysviewer#96).
        box_a = np.asarray(puw.get_value(box_q, to_unit="angstrom"))  # (n_structures, 3, 3)
        if box_a.ndim == 3:
            box_a = box_a[0]  # the single selected structure, shape (3, 3)
        a, b, c = box_a[0], box_a[1], box_a[2]

        # Build 8 vertices
        origin = np.array([0.0, 0.0, 0.0])
        v000 = origin
        v100 = origin + a
        v010 = origin + b
        v001 = origin + c
        v110 = origin + a + b
        v101 = origin + a + c
        v011 = origin + b + c
        v111 = origin + a + b + c

        # 12 box edges
        edges = [
            # along a
            [v000.tolist(), v100.tolist()],
            [v010.tolist(), v110.tolist()],
            [v001.tolist(), v101.tolist()],
            [v011.tolist(), v111.tolist()],
            # along b
            [v000.tolist(), v010.tolist()],
            [v100.tolist(), v110.tolist()],
            [v001.tolist(), v011.tolist()],
            [v101.tolist(), v111.tolist()],
            # along c
            [v000.tolist(), v001.tolist()],
            [v100.tolist(), v101.tolist()],
            [v010.tolist(), v011.tolist()],
            [v110.tolist(), v111.tolist()],
        ]

        from ..colors import normalize_color as _nc

        color_int = _nc(color)

        if definition_change:
            self._box_definition_revision += 1
        emit = self._send if project else self._record_shape_message
        if self._box_visible:
            clear = {"op": "clear_shapes_by_tag", "tag": self._BOX_TAG}
            if not definition_change:
                clear["box_frame_update"] = self._box_definition_revision
            emit(clear)

        msg = {
            "op": "add_network_links",
            "options": {
                "mode": "coordinates",
                "coordinate_pairs": edges,
                "radii": float(width),
                "colors": color_int,
                "alpha": float(alpha),
                "tag": self._BOX_TAG,
                "box_display": {
                    "definition_revision": self._box_definition_revision,
                    "structure_index": sidx,
                    "frame_update": not definition_change,
                },
            },
        }
        emit(msg)
        self._box_visible = True
        self._box_record = {
            "color": color,
            "width": float(width),
            "alpha": float(alpha),
            "structure_indices": sidx,
        }

    @signal(tags=["scene", "box"])
    @digest()
    def hide_box(self, skip_digestion: bool = False) -> None:
        """Remove the box edge display from the canvas."""
        if not self._box_visible:
            return
        self._box_definition_revision += 1
        self._send({"op": "clear_shapes_by_tag", "tag": self._BOX_TAG})
        self._box_visible = False
        self._box_record = None

    @signal(tags=["camera"], extra_factory=_zoom_signal_extra)
    @digest()
    def zoom(
        self,
        selection: str | Any = "all",
        structure_indices: str | Any = "all",
        syntax: str = "MolSysMT",
        *,
        duration: Any = "250 ms",
        duration_ms: Any | None = None,
        extra_radius: Any = "4.0 angstroms",
        min_radius: Any = "1.0 angstroms",
        skip_digestion: bool = False,
    ) -> None:
        """Focus the camera on a selection. Delegate to ``view.camera.zoom()``."""
        self.camera.zoom(
            selection=selection,
            structure_indices=structure_indices,
            syntax=syntax,
            duration=duration,
            duration_ms=duration_ms,
            extra_radius=extra_radius,
            min_radius=min_radius,
            skip_digestion=True,
        )

    @signal(tags=["camera", "selection"], extra_factory=_zoom_signal_extra)
    @digest()
    def focus_selection(
        self,
        selection: str | Any = "all",
        structure_indices: str | Any = "all",
        syntax: str = "MolSysMT",
        *,
        duration: Any = "250 ms",
        duration_ms: Any | None = None,
        extra_radius: Any = "4.0 angstroms",
        min_radius: Any = "1.0 angstroms",
        skip_digestion: bool = False,
    ) -> None:
        """Focus the camera on a selection. Delegate to ``view.camera.focus_selection()``."""
        self.camera.focus_selection(
            selection=selection,
            structure_indices=structure_indices,
            syntax=syntax,
            duration=duration,
            duration_ms=duration_ms,
            extra_radius=extra_radius,
            min_radius=min_radius,
            skip_digestion=True,
        )

    @signal(tags=["camera", "region"])
    @digest()
    def focus_region(
        self,
        region: str | Region,
        *,
        duration: Any = "250 ms",
        duration_ms: Any | None = None,
        extra_radius: Any = "4.0 angstroms",
        min_radius: Any = "1.0 angstroms",
        skip_digestion: bool = False,
    ) -> None:
        """Focus the camera on a region. Delegate to ``view.camera.focus_region()``."""
        self.camera.focus_region(
            region=region,
            duration=duration,
            duration_ms=duration_ms,
            extra_radius=extra_radius,
            min_radius=min_radius,
            skip_digestion=True,
        )

    @signal(tags=["scene"])
    @digest()
    def clear_decorations(
        self,
        *,
        shapes: bool = True,
        styles: bool = True,
        labels: bool = True,
        skip_digestion: bool = False,
    ) -> None:
        """Clear decorative elements (shapes/styles/labels) without touching the loaded structure or camera."""
        if shapes:
            self._shape_history.clear()
            for tag in self.shapes.tags(skip_digestion=True):
                self._unregister_scene_object("shape", tag)
        if labels:
            self._annotation_history.clear()
            annotation_tags = [tag for (kind, tag) in self._scene_objects if kind == "annotation"]
            for tag in annotation_tags:
                self._scene_objects.pop(("annotation", tag), None)
                dict.pop(self._layers, tag, None)
        self._send(
            {
                "op": "clear_scene",
                "options": {
                    "shapes": bool(shapes),
                    "styles": bool(styles),
                    "labels": bool(labels),
                },
            }
        )

    @signal(tags=["camera"])
    @digest()
    def reset_camera(self, skip_digestion: bool = False) -> None:
        """Reset the camera. Delegate to ``view.camera.reset()``."""
        self.camera.reset(skip_digestion=True)

    @property
    def current_structure_id(self):
        """ID of the structure currently displayed (requires a loaded molecular system)."""
        if self._molsys is None:
            return None
        try:
            ids = msm.get(
                self._molsys,
                element="structure",
                structure_indices=[self._current_structure_index],
                structure_id=True,
                skip_digestion=True,
            )
            if ids is not None:
                try:
                    return ids[0]
                except (IndexError, TypeError):
                    return ids
        except Exception:
            pass
        return None

    @signal(tags=["structures"])
    @digest()
    def set_structure(self, index: int, skip_digestion: bool = False) -> None:
        """Jump to a specific structure (frame) index."""
        self.player.go_to_structure(int(index), skip_digestion=True)

    @signal(tags=["scene", "structures"])
    @digest()
    def set_trajectory_comparison(
        self,
        structure_index: int | None,
        *,
        sync_cameras: bool = True,
        reference_camera: dict | None = None,
        skip_digestion: bool = False,
    ) -> None:
        """Compare the active structure with another index in the loaded trajectory.

        Pass ``None`` to return to a single viewport. The primary frame remains
        owned by ``player``. The reference index and synchronization setting
        travel with saved work files. Supply a Mol* camera snapshot as
        ``reference_camera`` to set the independent right viewpoint explicitly.
        """
        if type(sync_cameras) is not bool:
            raise ArgumentError("sync_cameras", value=sync_cameras)
        comparison = None
        if structure_index is not None:
            if (
                isinstance(structure_index, (bool, np.bool_))
                or not isinstance(structure_index, (int, np.integer))
                or self.player.n_structures < 2
                or not 0 <= structure_index < self.player.n_structures
            ):
                raise ArgumentError(
                    "structure_index",
                    value=structure_index,
                    message="Trajectory comparison needs at least two loaded structures and a valid reference index.",
                )
            comparison = {"structure_index": int(structure_index), "sync_cameras": sync_cameras}
        self._set_comparison(comparison, reference_camera)

    @signal(tags=["scene", "structures"])
    @digest()
    def set_structure_comparison(
        self,
        molecular_system: Any,
        *,
        structure_index: int = 0,
        reference_atom_pairs=None,
        label: str | None = None,
        representation: str = "ball-and-stick",
        sync_cameras: bool = False,
        reference_camera: dict | None = None,
        observation: dict | None = None,
        skip_digestion: bool = False,
    ) -> None:
        """Draw a structure from an independent system beside the loaded system.

        Each pair lists a loaded primary atom index followed by an atom index
        in the reference input. Supply a partial one-to-one map to link picks.
        The reference uses its supplied coordinates. Apply any scientific
        alignment to your reference input before calling this method. An
        optional JSON observation records the caller's method and sources.
        """
        reference = self._prepare_comparison_reference(
            molecular_system, structure_index, label, representation, reference_atom_pairs=reference_atom_pairs
        )
        if observation is not None:
            reference["observation"] = observation
        self._restore_structure_comparison(
            {"structure_index": int(structure_index), "sync_cameras": sync_cameras, "reference": reference},
            reference_camera,
        )

    def _prepare_comparison_reference(
        self,
        molecular_system,
        structure_index,
        label,
        representation,
        *,
        reference_atom_pairs=None,
        chemical_state=None,
    ):
        """Stage a detached single structure before committing either comparison workflow."""
        from .._private.argdigest.argument.reference_atom_pairs import digest_reference_atom_pairs
        from ..loaders.json_molsys import serialize_json_molsys

        if self.molsys is None:
            raise ValueError("Load a primary molecular system before comparing another system.")
        if isinstance(structure_index, (bool, np.bool_)) or not isinstance(structure_index, (int, np.integer)):
            raise ValueError("The reference structure index must be a nonnegative integer.")
        count = msm.get(molecular_system, n_structures=True)
        if not 0 <= structure_index < count:
            raise ValueError("The reference structure index is outside the supplied system.")
        snapshot = msm.convert(molecular_system, to_form="molsysmt.MolSys", structure_indices=[int(structure_index)])
        return {
            "label": label or "Reference system",
            "representation": self._normalize_representation_type(representation),
            "primary_identity": self._structure_identity(),
            "atom_pairs": digest_reference_atom_pairs(reference_atom_pairs),
            "payload": serialize_json_molsys(snapshot, chemical_state=chemical_state),
        }

    @signal(tags=["scene", "structures"])
    @digest()
    def update_structure_comparison(
        self,
        *,
        reference_atom_pairs=None,
        representation: str | None = None,
        sync_cameras: bool | None = None,
        skip_digestion: bool = False,
    ) -> None:
        """Edit an independent reference already displayed beside the primary system.

        Leave a setting at ``None`` to keep it. Each pair contains a zero-based
        primary index and a zero-based reference index. Supply a one-to-one
        subset to replace the map or ``[]`` to unlink all picks. The right
        representation can be cartoon, ball-and-stick, line or spacefill.
        Synchronizing cameras changes only the viewpoints. The coordinates
        and source observation stay frozen, even after the source tab closes.
        """
        current = self._trajectory_comparison
        if not current or "reference" not in current:
            raise ValueError("Compare two independent systems before editing the reference.")
        if reference_atom_pairs is None and representation is None and sync_cameras is None:
            return
        reference = dict(current["reference"])
        if reference_atom_pairs is not None:
            reference["atom_pairs"] = reference_atom_pairs
        if representation is not None:
            reference["representation"] = self._normalize_representation_type(representation)
        updated = {**current, "reference": reference}
        if sync_cameras is not None:
            updated["sync_cameras"] = sync_cameras
        self._restore_structure_comparison(updated)

    def _restore_structure_comparison(self, comparison: dict, reference_camera=None) -> None:
        from .._private.argdigest.argument.reference_atom_pairs import digest_reference_atom_pairs

        reference = comparison["reference"]
        if (
            self.molsys is None
            or not isinstance(reference, dict)
            or reference.get("primary_identity") != self._structure_identity()
        ):
            raise ValueError("The comparison reference requires the original primary atom axis.")
        if not isinstance(reference.get("label"), str) or not reference["label"].strip():
            raise ValueError("The comparison reference requires a label.")
        if reference.get("representation") not in {"cartoon", "ball-and-stick", "line", "spacefill"}:
            raise ValueError("Choose cartoon, ball-and-stick, line or spacefill for the reference.")
        payload = reference.get("payload")
        atoms = payload.get("atoms", {}).get("atom_id") if isinstance(payload, dict) else None
        structures = payload.get("structures") if isinstance(payload, dict) else None
        if not isinstance(atoms, list) or not atoms or not isinstance(structures, list) or len(structures) != 1:
            raise ValueError("The comparison reference requires atoms and exactly one structure.")
        coordinates = np.asarray(structures[0]["coordinates"], dtype=float)
        if coordinates.shape != (len(atoms), 3) or not np.isfinite(coordinates).all():
            raise ValueError("The comparison reference requires finite coordinates for every atom.")
        pairs = digest_reference_atom_pairs(reference.get("atom_pairs"))
        for column, (side, size) in enumerate((("left", self.molsys.get_n_atoms()), ("right", len(atoms)))):
            seen = {}
            for row, pair in enumerate(pairs, 1):
                atom = pair[column]
                if not 0 <= atom < size:
                    raise ValueError(
                        f"Pair {row} has {side} atom {atom} outside 0–{size - 1}. Use in-range, one-to-one pairs."
                    )
                if atom in seen:
                    raise ValueError(
                        f"Pairs {seen[atom]} and {row} both use {side} atom {atom}. Pairs must be one-to-one."
                    )
                seen[atom] = row
        clean_reference = {**reference, "atom_pairs": pairs}
        if "observation" in reference:
            if not isinstance(reference["observation"], dict):
                raise ValueError("The comparison observation must be a JSON object.")
            clean_reference["observation"] = json.loads(json.dumps(reference["observation"], allow_nan=False))
        self._set_comparison({**comparison, "reference": clean_reference}, reference_camera)

    def _set_comparison(self, comparison: dict | None, reference_camera=None) -> None:
        sync_cameras = comparison is not None and comparison["sync_cameras"]
        if type(sync_cameras) is not bool:
            raise ArgumentError("sync_cameras", value=sync_cameras)
        if reference_camera is not None:
            if comparison is None or sync_cameras:
                raise ValueError("A reference camera requires an active comparison with camera synchronization off.")
            reference_camera = self._validate_reference_camera(reference_camera)
        previous = (self._trajectory_comparison or {}).get("reference")
        reference = (comparison or {}).get("reference")
        # An edited map or style retains the same in-memory frozen payload.
        # Never carry a camera across a new snapshot with a coincident label.
        same_snapshot = previous is not None and reference is not None and previous["payload"] is reference["payload"]
        same_trajectory = self._trajectory_comparison is not None and previous is None and reference is None
        self._trajectory_comparison = comparison
        self._trajectory_comparison_revision += 1
        if comparison is None or sync_cameras:
            self._last_reference_camera = None
        elif reference_camera is not None or not (same_snapshot or same_trajectory):
            self._last_reference_camera = reference_camera
        message = self._trajectory_comparison_message(restore_camera=reference_camera is not None)
        if same_snapshot and previous["representation"] == reference["representation"]:
            # Only the live recipient that drew this revision may reuse the
            # native geometry. A late mount still gets a complete message.
            message["reuse_reference_revision"] = self._trajectory_comparison_revision - 1
        self._send_runtime_only(message)

    @staticmethod
    def _validate_reference_camera(snapshot) -> dict:
        from .frontend_requests import FrontendRequestError
        from .visual_capture import _camera

        try:
            return _camera(snapshot)
        except FrontendRequestError as error:
            raise ValueError("Invalid reference camera snapshot.") from error

    def _receive_reference_camera(self, reading) -> bool:
        from .frontend_requests import FrontendRequestError
        from .visual_capture import _comparison_camera

        if self._trajectory_comparison is None or self._trajectory_comparison["sync_cameras"] or reading is None:
            return False
        try:
            self._last_reference_camera = _comparison_camera(
                self._trajectory_comparison, self._trajectory_comparison_revision, reading
            )
        except FrontendRequestError:
            # Ignore stale or malformed telemetry.
            return False
        return True

    def _trajectory_comparison_message(self, *, restore_camera=False) -> dict:
        comparison = self._trajectory_comparison
        message = {
            "op": "set_trajectory_comparison",
            "comparison": deepcopy(comparison),
            "comparison_revision": self._trajectory_comparison_revision,
        }
        if restore_camera and self._last_reference_camera is not None:
            message["reference_camera"] = deepcopy(self._last_reference_camera)
        return message

    @signal(tags=["structures"])
    @digest()
    def play(
        self,
        fps: int | None = None,
        mode: str | None = None,
        direction: str | None = None,
        step: int | None = None,
        skip_digestion: bool = False,
    ) -> None:
        """Start playback through structures."""
        self.player.play(
            fps=fps,
            mode=mode,
            direction=direction,
            step_size=step,
            skip_digestion=True,
        )

    @signal(tags=["structures"])
    @digest()
    def pause(self, skip_digestion: bool = False) -> None:
        """Pause playback."""
        self.player.pause(skip_digestion=True)

    @signal(tags=["structures"])
    @digest()
    def set_play_speed(self, fps: int, skip_digestion: bool = False) -> None:
        """Update the playback frame rate."""
        self.player.set_fps(int(fps), skip_digestion=True)

    @signal(tags=["query"])
    @digest()
    def get_coordinates(
        self,
        selection: Any = "all",
        structure_indices: Any = "all",
        syntax: str = "MolSysMT",
        skip_digestion: bool = False,
    ):
        """Return atom coordinates from the loaded molecular system."""
        if self._molsys is None:
            raise ValueError("No molecular system loaded.")
        atom_indices = msm.select(
            self._molsys,
            selection=selection,
            syntax=syntax,
            skip_digestion=True,
        )
        return self._molsys.structures.get_coordinates(
            indices=atom_indices,
            structure_indices=structure_indices,
            skip_digestion=True,
        )

    @signal(tags=["viewer"])
    @digest()
    def set_coordinates(
        self,
        coordinates,
        selection: Any = "all",
        structure_indices: Any = "all",
        syntax: str = "MolSysMT",
        skip_digestion: bool = False,
    ) -> None:
        """Replace atom coordinates in the loaded molecular system and update the canvas."""
        if self._molsys is None:
            raise ValueError("No molecular system loaded.")
        atoms, structures, _ = self._edit_coordinates(coordinates, selection, structure_indices, syntax, deliver=False)
        if atoms and structures:
            self._apply_system_edit(self._molsys, interactions_policy="preserve", retire_derived=False)
            self._notify_molecular_change(structures)

    def _edit_coordinates(self, coordinates, selection, structure_indices, syntax, *, deliver):
        """Validate before writing and reconcile derived scientific state."""
        from .._pyunitwizard import puw
        from ..interactions import _indices

        atoms = list(msm.select(self._molsys, selection=selection, syntax=syntax, skip_digestion=True))
        count = int(self._molsys.structures.n_structures)
        if structure_indices is None or isinstance(structure_indices, str) and structure_indices == "all":
            structures = list(range(count))
        else:
            structures = _indices(structure_indices, count, "structure_indices", unique=False).tolist()
        if len(set(structures)) != len(structures):
            raise ValueError("Coordinate edits require unique structure indices.")
        if not atoms or not structures:
            return atoms, structures, []
        if not puw.is_quantity(coordinates):
            raise ValueError("Coordinates require an explicit length unit.")
        values = np.asarray(puw.get_value(coordinates, to_unit="nm"), dtype=float)
        if values.ndim == 1:
            values = values[None, None, :]
        elif values.ndim == 2:
            values = values[None, :, :]
        if values.ndim != 3 or values.shape[1:] != (len(atoms), 3):
            raise ValueError("Coordinates must have shape (structures, selected atoms, 3).")
        if values.shape[0] not in {1, len(structures)} or not np.isfinite(values).all():
            raise ValueError("Coordinates must be finite and match the selected structures.")
        values = np.broadcast_to(values, (len(structures), len(atoms), 3)).copy()
        analyses = getattr(self._molsys, "interactions", {})
        reconciled = {name: result.invalidate_structures(structures) for name, result in analyses.items()}
        self._molsys.structures.set_coordinates(
            indices=atoms,
            structure_indices=structures,
            value=puw.quantity(values, "nm"),
            skip_digestion=True,
        )
        if analyses:
            self._molsys.interactions = reconciled
        try:
            self.history.clear()
        finally:
            self.shapes._retire_derived(structures, deliver=deliver)
        self.measurements._refresh_values_after_coordinate_edit(atoms, structures)  # noqa: SLF001
        self.interactions._system_changed()
        self._source_binding_memo = None
        self._clear_dynamic_region_cache()
        self._current_molecular_projection = self._new_lazy_molecular_projection(label=self._last_label)
        return atoms, structures, (values * _NM_TO_ANGSTROM).tolist()

    @signal(tags=["viewer"])
    @digest()
    def partial_coordinates_update(
        self,
        coordinates,
        selection: Any = "all",
        structure_indices: Any = 0,
        syntax: str = "MolSysMT",
        skip_digestion: bool = False,
        transaction_id: str | int | None = None,
    ) -> None:
        """Edit selected structures and reconcile their model and derived state.

        Only edited coordinate arrays are copied in the browser. Mol* updates
        dependent representations from the revised trajectory models.
        """
        if self._molsys is None:
            raise ValueError("No molecular system loaded.")

        pending_transfer = any(manager.active is not None for _, manager in self._iter_structure_transfer_managers())
        atom_indices, structures, coordinates_a = self._edit_coordinates(
            coordinates,
            selection,
            structure_indices,
            syntax,
            deliver=not pending_transfer,
        )
        if not atom_indices or not structures:
            return
        if pending_transfer:
            # Supersede old native buffers and their lazy fallback before
            # sending edits; transport defers the edit behind the new model.
            self._apply_system_edit(self._molsys, interactions_policy="preserve", retire_derived=False)

        self._send(
            {
                "op": "partial_coordinates_update",
                "coordinates": coordinates_a,
                "coordinate_unit": "angstrom",
                "atom_indices": list(atom_indices),
                "structure_indices": structures,
                "transaction_id": transaction_id,
            }
        )
        changed = self._evaluate_dynamic_regions_for_frame(self.player.index)
        if changed:
            self._send_runtime_only({"op": "set_dynamic_region_atoms", "frame": self.player.index, "regions": changed})
        self._sync_measurement_summaries_runtime()
        self.interactions._project()
        self._sync_trajectory_summary_runtime()
        self._notify_molecular_change(structures)

    @signal(tags=["viewer"])
    @digest()
    def reset_viewer(self, skip_digestion: bool = False) -> None:
        """Fully clear the viewer and reset internal state (requires a new `load(...)`)."""
        had_molecular_system = self._molsys is not None
        self._reset_viewer()
        if had_molecular_system:
            self._notify_molecular_change()

    def _reset_viewer(self, *, awaiting_structure: bool = False) -> None:
        self._point_placement._retire()
        """Clear the session, optionally as the first step of a prepared load."""
        self._cancel_opening("The view was reset.")
        self._cancel_binary_structure_stream("viewer reset")
        self._molecular_projection_revision += 1
        self._discard_topology_projection()
        self.movie._invalidate_observation()
        self._current_molecular_projection = None
        self._display_settings.has_molecular_system = False
        self.molecular_system = None
        self.selection = None
        self.structure_indices = None
        self._molsys = None
        self._chemical_state = None
        self.structure_mask = None
        for obj in [
            *self._regions.values(),
            *self._layers.values(),
            *self._scene_objects.values(),
            *self._selections.values(),
        ]:
            obj._active = False
        dict.clear(self._regions)
        self.styles._focus_registry.clear()
        dict.clear(self._layers)
        self._scene_objects.clear()
        self.shapes._by_reference.clear()
        self._selections.clear()
        for manager in self._tag_managers.values():
            manager.reset()
        self._region_order_counter = 0
        self._global_hidden = False
        self._box_visible = False
        self._box_record = None
        self._atom_color_layers = {"whole": {}}
        self._color_properties = {}
        self._atom_color_map = {}
        self.whole = Whole(self)
        self._shape_history.clear()
        self._annotation_history.clear()
        self._measurement_history.clear()
        self._section_history.clear()
        self._selection_history.clear()
        self._last_active_selection_event = None
        self._active_selection_recipe.clear()
        self._scene_look.clear()
        self._clear_dynamic_region_cache()
        self._player_state.clear()
        self.player._reset_state()  # noqa: SLF001
        self._last_label = None
        self._current_figure_spec = None
        self._current_structure_index = 0
        self._trajectory_comparison = None
        self._trajectory_comparison_revision += 1
        self._last_reference_camera = None
        self._reset_load_blocks()
        # Retired scene objects must not be recoverable over an empty or later
        # replacement system through the scene-only history.
        self.history.clear()

        self._send(
            {
                "op": "clear_all",
                "options": {},
                "awaiting_structure": awaiting_structure,
            }
        )
        self._sync_trajectory_summary_runtime()

    @signal(tags=["camera"], extra_factory=_camera_snapshot_extra)
    @digest()
    def get_camera_snapshot(self, *, pretty: bool = False, skip_digestion: bool = False) -> dict | str | None:
        """Return the last camera snapshot. Delegate to ``view.camera.get_snapshot()``."""
        return self.camera.get_snapshot(pretty=pretty, skip_digestion=True)

    @signal(tags=["camera"], extra_factory=_camera_snapshot_extra)
    @digest()
    def set_camera_snapshot(self, snapshot: dict, *, duration_ms: int = 0, skip_digestion: bool = False) -> None:
        """Apply a camera snapshot. Delegate to ``view.camera.set_snapshot()``."""
        self.camera.set_snapshot(snapshot, duration_ms=duration_ms, skip_digestion=True)

    @signal(tags=["figure"])
    @digest()
    def set_figure_spec(self, figure_spec: FigureSpec, *, skip_digestion: bool = False) -> None:
        """Set Studio's PNG preset, scale, background and optional progressive lighting."""
        if not isinstance(figure_spec, FigureSpec):
            raise TypeError("set_figure_spec expects a FigureSpec instance.")
        payload: dict = {
            "op": "set_figure_spec",
            "figure_preset": figure_spec.preset,
            "figure_scale": float(figure_spec.scale),
            "figure_background": figure_spec.background,
            "figure_variants": list(figure_spec.build_publication_variants().keys()),
        }
        if figure_spec.illumination is not None:
            payload["figure_illumination"] = normalize_illumination(figure_spec.illumination)
        self._current_figure_spec = deepcopy(payload)
        self._send(payload)


SceneMixin.__module__ = "molsysviewer.viewer"
for _name, _value in SceneMixin.__dict__.items():
    if callable(_value):
        try:
            _value.__module__ = "molsysviewer.viewer"
        except Exception:
            pass
