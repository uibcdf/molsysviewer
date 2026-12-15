from __future__ import annotations

import math
import warnings
from copy import deepcopy
from typing import Any, Dict, Optional
from uuid import uuid4

from smonitor import signal

from . import pyunitwizard as puw
from ._private.argdigest import digest
from ._private.scene_references import require_current_in_view
from ._private.scene_registry import SceneRegistry
from .regions import Region
from .scene_history import records_scene_history
from .viewer.utils import quantity_value_in_unit

_NM_TO_ANGSTROM = puw.conversion_factor("nm", "angstroms")


def _interaction_site_bound(options: dict, centers: list[list[float]], center: list[float]) -> float:
    """Bound the spheres, disks and directed markers built by buildPharmacophoreMesh."""
    radii = options.get("radii") or []
    if len(radii) != len(centers):
        radii = [0.6] * len(centers)
    directions = options.get("directions") or []
    bound = 0.0
    for index, (point, radius) in enumerate(zip(centers, radii)):
        extent = abs(radius)
        direction = directions[index] if index < len(directions) else None
        if direction is not None and math.hypot(*direction) > 1e-6:
            if options["kinds"][index].lower() == "aromatic":
                extent = math.hypot(radius, 0.08 * radius)
            else:
                # Mol* starts the head at 1.2r and scales its 0.8r length by
                # 0.6r. Both end radii default to 1 Å.
                extent = math.hypot(1.2 * extent + 0.48 * radius**2, 1.0)
        bound = max(bound, math.dist(point, center) + extent)
    return bound


def _extract_shape_points_angstrom(options: dict, op: str) -> list[list[float]]:
    """Read 3D coordinates in ångströms from the renderer's shape payload."""

    def _flat(seq):
        out = []
        for item in seq or []:
            if isinstance(item, (list, tuple)) and len(item) == 3:
                try:
                    out.append([float(item[0]), float(item[1]), float(item[2])])
                except (TypeError, ValueError):
                    pass
        return out

    if op == "add_sphere":
        c = options.get("center")
        if isinstance(c, (list, tuple)) and len(c) == 3:
            return [[float(c[0]), float(c[1]), float(c[2])]]
        return []

    if op in (
        "add_pocket_blob",
        "add_channel_tube",
        "add_pharmacophore_features",
        "add_anisotropy_ellipsoids",
        "add_displacement_vectors",
        "add_rings",
    ):
        return _flat(options.get("centers"))

    if op == "add_alpha_sphere_set":
        pts = []
        alpha = options.get("alpha_spheres") or {}
        pts += _flat(alpha.get("centers"))
        atom = options.get("atom_spheres") or {}
        pts += _flat(atom.get("centers"))
        return pts

    if op == "add_network_links":
        pts = []
        for pair in options.get("coordinate_pairs") or []:
            if isinstance(pair, (list, tuple)) and len(pair) >= 2:
                for endpoint in pair[:2]:
                    if isinstance(endpoint, (list, tuple)) and len(endpoint) == 3:
                        try:
                            pts.append([float(endpoint[0]), float(endpoint[1]), float(endpoint[2])])
                        except (TypeError, ValueError):
                            pass
        # fall back to atom-pair midpoints — no coordinate data available without atoms
        return pts

    if op == "add_tetrahedra":
        pts = []
        for quad in options.get("tetra_coords") or options.get("tetraCoords") or []:
            # quad is a list of 4 vertices, each [x,y,z]
            for v in quad:
                if isinstance(v, (list, tuple)) and len(v) == 3:
                    try:
                        pts.append([float(v[0]), float(v[1]), float(v[2])])
                    except (TypeError, ValueError):
                        pass
        return pts

    if op == "add_triangle_faces":
        pts = []
        for tri in options.get("vertices") or []:
            for v in tri:
                if isinstance(v, (list, tuple)) and len(v) == 3:
                    try:
                        pts.append([float(v[0]), float(v[1]), float(v[2])])
                    except (TypeError, ValueError):
                        pass
        return pts

    return []


def _bounding_sphere(
    points: list[list[float]], *, empty_radius: float, minimum_radius: float
) -> tuple[list[float], float]:
    """Return (centroid, radius) in the same unit as the supplied points."""
    n = len(points)
    if n == 0:
        return [0.0, 0.0, 0.0], empty_radius
    cx = sum(p[0] for p in points) / n
    cy = sum(p[1] for p in points) / n
    cz = sum(p[2] for p in points) / n
    radius = max(math.sqrt((p[0] - cx) ** 2 + (p[1] - cy) ** 2 + (p[2] - cz) ** 2) for p in points)
    return [cx, cy, cz], max(radius, minimum_radius)


class LayerHandle:
    """Base wrapper for non-structural scene handles addressed by tag."""

    def __init__(
        self,
        view: Any,
        tag: str,
        *,
        kind: str | None = None,
        meta: Optional[Dict[str, Any]] = None,
    ) -> None:
        self._view = view
        self._tag = tag
        self._kind = kind
        self.meta = meta or {}
        current_owner = getattr(view, "_current_scene_owner", None)
        self._owner = current_owner() if callable(current_owner) else None
        self._active = True
        self._hidden = False
        self.broken = False
        self.broken_reason: str | None = None

    @property
    def tag(self) -> str:
        """Registered identity; rename with set_tag()."""
        return self._tag

    @property
    def kind(self) -> str | None:
        """Scene domain; fixed by the owning manager."""
        return self._kind

    def _assert_current(self):
        if isinstance(self, SceneObject):
            current = self._view._scene_objects.get((self.kind, self.tag))
        else:
            current = self._view._layers.get(self.tag)
        if current is not self or not self._active:
            raise ValueError(f"Scene handle {self.tag!r} is retired; reacquire it from its manager.")

    def _focus_points_nm(self, points, duration, extra_radius):
        """Focus finite physical points using the shared explicit wire conversion."""
        self._assert_current()
        if not points or any(not math.isfinite(value) for point in points for value in point):
            raise ValueError("Focus requires finite physical positions.")
        center, radius = _bounding_sphere(points, empty_radius=4.0, minimum_radius=0.1)
        radius = max(radius + quantity_value_in_unit(extra_radius, "nm"), 0.5)
        self._view._send(
            {
                "op": "zoom_to_position",
                "center": [value * _NM_TO_ANGSTROM for value in center],
                "radius": radius * _NM_TO_ANGSTROM,
                "duration_ms": int(quantity_value_in_unit(duration, "ms")),
            }
        )

    @property
    def owner(self) -> str | None:
        """Creator attribution captured when this object was created."""
        return self._owner

    @property
    def shapes(self) -> Dict[str, "Shape"]:
        self._assert_current()
        return {
            item.tag: item
            for item in getattr(self._view, "_scene_objects", {}).values()  # noqa: SLF001
            if isinstance(item, Shape) and getattr(item, "layer_tag", None) == self.tag
        }

    @property
    def annotations(self) -> Dict[str, "Annotation"]:
        self._assert_current()
        return {
            item.tag: item
            for item in getattr(self._view, "_scene_objects", {}).values()  # noqa: SLF001
            if isinstance(item, Annotation) and getattr(item, "layer_tag", None) == self.tag
        }

    @property
    def measurements(self) -> Dict[str, "Measurement"]:
        self._assert_current()
        return {
            item.tag: item
            for item in getattr(self._view, "_scene_objects", {}).values()  # noqa: SLF001
            if isinstance(item, Measurement) and getattr(item, "layer_tag", None) == self.tag
        }

    @property
    def interactions(self):
        self._assert_current()
        return {
            item.tag: item
            for item in self._view._scene_objects.values()
            if item.kind == "interaction" and item.layer_tag == self.tag
        }

    @property
    def regions(self) -> Dict[str, Any]:
        """Regions that belong to this layer (Contract B3, Phase 9)."""
        self._assert_current()
        return {
            item.tag: item
            for item in getattr(self._view, "_regions", {}).values()  # noqa: SLF001
            if getattr(item, "layer", None) == self.tag and getattr(item, "_active", False)
        }

    @property
    def members(self) -> Dict[tuple[str, str], Any]:
        self._assert_current()
        members: Dict[tuple[str, str], Any] = {}
        for kind, values in (
            ("interaction", self.interactions),
            ("shape", self.shapes),
            ("annotation", self.annotations),
            ("measurement", self.measurements),
            ("region", self.regions),
        ):
            members.update({(kind, tag): obj for tag, obj in values.items()})
        return members

    def _send(self, op: str, **payload: Any) -> None:
        if not self._active:
            return
        msg = {"op": op, "tag": self.tag, **payload}
        if op in {"show_layer", "hide_layer", "delete_layer", "set_layer_tag"}:
            msg.setdefault("kind", "layer")
        self._view._send(msg)  # noqa: SLF001

    def _send_create(self) -> None:
        self._send("create_layer", kind=self.kind, meta=self.meta)

    @records_scene_history
    @signal(tags=["visibility", "layer"])
    @digest()
    def show(self, skip_digestion: bool = False) -> None:
        """Show this layer (all contained visuals)."""
        self._hidden = False
        self._send("show_layer")

    @records_scene_history
    @signal(tags=["visibility", "layer"])
    @digest()
    def hide(self, skip_digestion: bool = False) -> None:
        """Hide this layer (all contained visuals)."""
        self._hidden = True
        self._send("hide_layer")

    @records_scene_history
    @signal(
        tags=["layer"],
        extra_factory=lambda args, kwargs: {"new_tag": kwargs.get("new_tag", args[1] if len(args) > 1 else None)},
    )
    @digest()
    def delete(self, skip_digestion: bool = False) -> None:
        """Remove this layer and its visuals."""
        if not self._active:
            return
        self._view._send({"op": "delete_layer", "tag": self.tag, "kind": "layer"})  # noqa: SLF001
        self._active = False
        self._view._unregister_layer(self.tag)  # noqa: SLF001

    @records_scene_history
    @signal(tags=["layer"])
    @digest()
    def set_tag(self, new_tag: str, skip_digestion: bool = False) -> None:
        """Change this layer's tag (and update the registry)."""
        if not self._active or new_tag == self.tag:
            return
        if hasattr(self._view, "_assert_nonstructural_tag_available"):
            new_tag = self._view._assert_nonstructural_tag_available(new_tag, current_tag=self.tag)  # noqa: SLF001
        old_tag = self.tag
        self._view._send({"op": "set_layer_tag", "tag": old_tag, "new_tag": new_tag, "kind": "layer"})  # noqa: SLF001
        self._tag = new_tag
        self._view._reregister_layer(old_tag, new_tag, self)  # noqa: SLF001


class SceneObject(LayerHandle):
    """First-slice retrievable non-structural object.

    For now it still shares the same operational tag used by the current
    frontend bridge, but it also carries an explicit `layer_tag` field so the
    public model can evolve toward distinct object identity vs grouping.
    """

    def __init__(
        self,
        view: Any,
        tag: str,
        *,
        kind: str,
        layer_tag: str | None = None,
        meta: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(view, tag, kind=kind, meta=meta)
        self._layer_tag = layer_tag or tag

    @property
    def layer_tag(self) -> str:
        """Grouping identity; change with set_layer_tag()."""
        return self._layer_tag

    def _sync_group_layer_hidden_state(self) -> None:
        if hasattr(self._view, "_sync_layer_group_hidden_state"):
            self._view._sync_layer_group_hidden_state(self.layer_tag)  # noqa: SLF001

    def _send(self, op: str, **payload: Any) -> None:
        if op in {"show_layer", "hide_layer", "delete_layer", "set_layer_tag"}:
            payload["kind"] = self.kind
        super()._send(op, **payload)

    @records_scene_history
    @signal()
    @digest()
    def show(self, skip_digestion: bool = False) -> None:
        super().show(skip_digestion=True)
        self._sync_group_layer_hidden_state()

    @records_scene_history
    @signal()
    @digest()
    def hide(self, skip_digestion: bool = False) -> None:
        super().hide(skip_digestion=True)
        self._sync_group_layer_hidden_state()

    @records_scene_history
    @signal()
    @digest()
    def set_tag(self, new_tag: str, skip_digestion: bool = False) -> None:
        if not self._active or new_tag == self.tag:
            return
        if hasattr(self._view, "_assert_scene_object_tag_available"):
            new_tag = self._view._assert_scene_object_tag_available(new_tag, current_tag=self.tag)  # noqa: SLF001
        old_tag = self.tag
        old_layer_tag = self.layer_tag
        self._view._send({"op": "set_layer_tag", "tag": old_tag, "new_tag": new_tag, "kind": self.kind})  # noqa: SLF001
        self._tag = new_tag
        self._view._reregister_scene_object(old_tag, new_tag, self)  # noqa: SLF001
        if old_layer_tag == old_tag:
            if hasattr(self._view, "_move_or_rename_layer_group_for_object_tag_change"):
                self._view._move_or_rename_layer_group_for_object_tag_change(old_tag, new_tag, self)  # noqa: SLF001
            self._layer_tag = new_tag

    @records_scene_history
    @signal()
    @digest()
    def set_layer_tag(self, new_layer_tag: str, skip_digestion: bool = False) -> None:
        if not self._active:
            return
        if hasattr(self._view, "_set_scene_object_layer_tag"):
            self._view._set_scene_object_layer_tag(self, new_layer_tag)  # noqa: SLF001

    @records_scene_history
    @signal()
    @digest()
    def delete(self, skip_digestion: bool = False) -> None:
        if not self._active:
            return
        self._view._send({"op": "delete_layer", "tag": self.tag, "kind": self.kind})  # noqa: SLF001
        self._active = False
        if hasattr(self._view, "_unregister_scene_object"):
            self._view._unregister_scene_object(self.kind, self.tag)  # noqa: SLF001
        self._sync_group_layer_hidden_state()


class Layer(LayerHandle):
    """Pure Python grouping layer for scene objects."""

    def __init__(
        self,
        view: Any,
        tag: str,
        *,
        kind: str | None = None,
        meta: Optional[Dict[str, Any]] = None,
        provenance: str = "auto",
    ) -> None:
        super().__init__(view, tag, kind=kind, meta=meta)
        if provenance not in {"auto", "user"}:
            raise ValueError("Layer provenance must be 'auto' or 'user'.")
        self.provenance = provenance

    def _promote_to_user(self) -> None:
        self.provenance = "user"

    def _send_create(self) -> None:
        self._sync_summary_runtime()

    def _sync_summary_runtime(self) -> None:
        sync = getattr(self._view, "_sync_layer_summaries_runtime", None)
        if callable(sync):
            sync()

    @records_scene_history
    @signal()
    @digest()
    def set_tag(self, new_tag: str, skip_digestion: bool = False) -> None:
        members = list(self.members.values())
        if len(members) == 1:
            member = members[0]
            if getattr(member, "tag", None) == self.tag and getattr(member, "layer_tag", None) == self.tag:
                member.set_tag(new_tag, skip_digestion=True)
                return
        super().set_tag(new_tag, skip_digestion=True)
        for member in members:
            if hasattr(member, "layer_tag"):
                member._layer_tag = self.tag
            else:
                # A region tracks membership by the layer tag string; keep it in
                # step with the rename so it is not orphaned.
                member._layer = self.tag  # noqa: SLF001
        region_sync = getattr(self._view, "_sync_region_summaries_runtime", None)
        if callable(region_sync):
            region_sync()
        scene_sync = getattr(self._view, "_sync_scene_object_summaries_for_message", None)
        if callable(scene_sync):
            # Renaming changes both membership channels. Republish every domain
            # so the Layers panel's join cannot retain the old tag.
            scene_sync({"op": "set_layer_tag", "kind": "layer"})
        else:
            self._sync_summary_runtime()

    @records_scene_history
    @signal()
    @digest()
    def show(self, skip_digestion: bool = False) -> None:
        self._hidden = False
        for member in list(self.members.values()):
            member.show(skip_digestion=True)
        self._sync_summary_runtime()

    @records_scene_history
    @signal()
    @digest()
    def hide(self, skip_digestion: bool = False) -> None:
        self._hidden = True
        for member in list(self.members.values()):
            member.hide(skip_digestion=True)
        self._sync_summary_runtime()

    @records_scene_history
    @signal()
    @digest()
    def delete(self, skip_digestion: bool = False) -> None:
        if not self._active:
            return
        for member in list(self.members.values()):
            member.delete(skip_digestion=True)
        self._active = False
        if hasattr(self._view, "_unregister_layer"):
            self._view._unregister_layer(self.tag)  # noqa: SLF001

    @records_scene_history
    @signal()
    @digest()
    def ungroup(self, skip_digestion: bool = False) -> None:
        """Dissolve this user group without deleting any member."""
        if not self._active:
            return
        for member in list(self.members.values()):
            if hasattr(member, "layer_tag"):
                if member.tag != self.tag:
                    member.set_layer_tag(member.tag, skip_digestion=True)
            else:
                member.remove_from_layer(skip_digestion=True)

        # A same-tag scene object cannot move to a differently named degenerate
        # layer. Keep its backing layer, but demote it so the UI no longer treats
        # it as a user-created group.
        if self.members:
            self.provenance = "auto"
            self._hidden = all(getattr(member, "_hidden", False) for member in self.members.values())
            self._sync_summary_runtime()
            return
        self._active = False
        self._view._unregister_layer(self.tag)  # noqa: SLF001

    @records_scene_history
    @signal()
    @digest()
    def attach(self, obj: "SceneObject | Region", *, skip_digestion: bool = False) -> None:
        """Move *obj* into this layer (top-down membership management).

        Uses ``obj.set_layer(self.tag)`` for a region and
        ``obj.set_layer_tag(self.tag)`` for other scene objects. Both handles
        must be current and belong to this view. If *obj* was the sole member of its previous
        layer and that layer shared the same tag as the object, the old layer
        is automatically cleaned up.

        Parameters
        ----------
        obj
            A live Shape, Annotation, Measurement, InteractionSet or Region
            belonging to this view.
        """
        from .regions import Region

        if not isinstance(obj, (SceneObject, Region)):
            raise TypeError("Expected a scene object or Region.")
        require_current_in_view(obj, self._view)
        if isinstance(obj, Region):
            obj.set_layer(self.tag, skip_digestion=True)
        else:
            obj.set_layer_tag(self.tag, skip_digestion=True)

    @signal()
    @digest()
    def info(self, *, skip_digestion: bool = False) -> list[dict]:
        """Return a summary of all objects in this layer."""
        self._assert_current()
        rows = []
        for (_kind, tag), obj in self.members.items():
            kind = getattr(obj, "kind", "unknown")
            rows.append(
                {
                    "kind": kind,
                    "tag": tag,
                    "visible": not getattr(obj, "_hidden", False),
                    "type": getattr(obj, "shape_type", getattr(obj, "meta", {}).get("kind", kind)),
                }
            )
        return rows

    @records_scene_history
    @signal()
    @digest()
    def detach(self, obj: "SceneObject | Region", *, skip_digestion: bool = False) -> None:
        """Detach *obj* from this layer, making it its own independent layer.

        Equivalent to ``obj.set_layer_tag(obj.tag)``.  A new layer group is
        automatically created for the object, and this layer is cleaned up if
        it becomes empty as a result.

        Parameters
        ----------
        obj
            A live Shape, Annotation, Measurement, InteractionSet or Region
            that belongs to this view and is a member of this layer.
        """
        from .regions import Region

        if not isinstance(obj, (SceneObject, Region)):
            raise TypeError("Expected a scene object or Region.")
        require_current_in_view(obj, self._view)
        membership = obj.layer if isinstance(obj, Region) else obj.layer_tag
        if membership != self.tag:
            raise ValueError(f"Object {obj.tag!r} is not a member of layer {self.tag!r}.")
        if isinstance(obj, Region):
            obj.remove_from_layer(skip_digestion=True)
        else:
            obj.set_layer_tag(obj.tag, skip_digestion=True)


class LayersManager(SceneRegistry):
    """Live registry and public manager for scene grouping layers."""

    def __init__(self, view: Any) -> None:
        super().__init__()
        self._view = view

    @records_scene_history
    @signal(tags=["layer"])
    @digest()
    def add(
        self,
        tag: str,
        *,
        kind: str | None = None,
        meta: dict[str, Any] | None = None,
        skip_digestion: bool = False,
    ) -> Layer:
        normalized = self._view._tag_managers["layer"].validate(tag)  # noqa: SLF001
        layer = Layer(
            self._view,
            normalized,
            kind=kind,
            meta=dict(meta or {}),
            provenance="user",
        )
        dict.__setitem__(self, normalized, layer)
        layer._send_create()  # noqa: SLF001
        return layer

    @signal(tags=["layer", "query"])
    @digest()
    def tags(self, skip_digestion: bool = False) -> list[str]:
        return list(self.keys())

    @signal(tags=["layer", "query"])
    @digest()
    def count(self, skip_digestion: bool = False) -> int:
        return len(self)

    @signal(tags=["layer", "query"])
    @digest()
    def contains(self, tag: str, skip_digestion: bool = False) -> bool:
        return tag in self

    @signal(tags=["layer", "query"])
    @digest()
    def get(self, tag: str, default=None, skip_digestion: bool = False):
        return super().get(tag, default)

    @signal(tags=["layer", "query"])
    @digest()
    def records(self, skip_digestion: bool = False) -> list[dict[str, Any]]:
        result = self.info(skip_digestion=True)
        return result if isinstance(result, list) else [result]

    @signal(tags=["layer", "query"])
    @digest()
    def info(self, tag: str | None = None, skip_digestion: bool = False):
        def summarize(layer: Layer) -> dict[str, Any]:
            return {
                "tag": layer.tag,
                "owner": layer.owner,
                "meta": deepcopy(layer.meta),
                "provenance": layer.provenance,
                "visible": not layer._hidden,  # noqa: SLF001
                "n_members": len(layer.members),
            }

        if tag is not None:
            layer = super().get(tag)
            if layer is None:
                raise ValueError(f"No layer found for tag {tag!r}.")
            return summarize(layer)
        return [summarize(layer) for layer in self.values()]

    @records_scene_history
    @signal(tags=["layer"])
    @digest()
    def delete(self, tag: str, skip_digestion: bool = False) -> None:
        layer = super().get(tag)
        if layer is None:
            raise KeyError(tag)
        layer.delete(skip_digestion=True)

    @records_scene_history
    @signal(tags=["layer"])
    @digest()
    def clear(self, tag: str | None = None, skip_digestion: bool = False) -> None:
        if tag is not None:
            self.delete(tag, skip_digestion=True)
            return
        for layer_tag in list(self.keys()):
            self.delete(layer_tag, skip_digestion=True)

    @records_scene_history
    @signal(tags=["layer"])
    @digest()
    def set_tag(self, tag: str, new_tag: str, skip_digestion: bool = False) -> Layer:
        layer = super().get(tag)
        if layer is None:
            raise KeyError(tag)
        layer.set_tag(new_tag, skip_digestion=True)
        return layer

    @records_scene_history
    @signal(tags=["visibility", "layer"])
    @digest()
    def show(self, tag: str, skip_digestion: bool = False) -> Layer:
        layer = super().get(tag)
        if layer is None:
            raise KeyError(tag)
        layer.show(skip_digestion=True)
        return layer

    @records_scene_history
    @signal(tags=["visibility", "layer"])
    @digest()
    def hide(self, tag: str, skip_digestion: bool = False) -> Layer:
        layer = super().get(tag)
        if layer is None:
            raise KeyError(tag)
        layer.hide(skip_digestion=True)
        return layer


class Shape(SceneObject):
    def __init__(
        self, view: Any, tag: str, *, layer_tag: str | None = None, meta: Optional[Dict[str, Any]] = None
    ) -> None:
        super().__init__(view, tag, kind="shape", layer_tag=layer_tag, meta=meta)
        self._reference = uuid4().hex
        self._site_pick_token: str | None = None
        self._derived_from: tuple[int, ...] | str | None = None

    @property
    def reference(self) -> str:
        """Opaque identity of this shape in the live view's scene history."""
        return self._reference

    @signal(tags=["shape", "query"])
    @digest()
    def info(self, skip_digestion: bool = False) -> dict:
        """Return detached metadata for this live shape."""
        self._assert_current()
        return self._view.shapes.info(self.tag, skip_digestion=True)

    def _sync_summary_runtime(self) -> None:
        sync = getattr(self._view, "_sync_shape_summaries_runtime", None)
        if callable(sync):
            sync()

    def _replace_shape_and_refresh_runtime(self, next_msg: dict, *, runtime_msg: dict | None = None) -> None:
        if hasattr(self._view, "_replace_shape_message"):
            self._view._replace_shape_message(self.tag, next_msg)  # noqa: SLF001
        if hasattr(self._view, "_send_runtime_only"):
            self._view._send_runtime_only({"op": "delete_layer", "tag": self.tag, "kind": self.kind})  # noqa: SLF001
            payload = dict(runtime_msg or next_msg)
            options = payload.get("options")
            if isinstance(options, dict):
                options = dict(options)
            else:
                options = {}
            options["tag"] = self.tag
            options["layer_tag"] = self.layer_tag
            payload["options"] = options
            self._view._send_runtime_only(payload)  # noqa: SLF001
            if getattr(self, "_hidden", False):
                self._view._send_runtime_only({"op": "hide_layer", "tag": self.tag, "kind": self.kind})  # noqa: SLF001
        self._sync_summary_runtime()

    def _require_shape_message(self) -> dict:
        self._assert_current()
        getter = getattr(self._view, "_get_shape_message", None)
        if not callable(getter):
            raise ValueError("Shape mutation requires a viewer with shape history support.")
        msg = getter(self.tag)
        if not isinstance(msg, dict):
            raise ValueError(f"No replayable shape message found for tag {self.tag!r}.")
        return msg

    def _apply_sphere_update(self, **updates: Any) -> None:
        msg = self._require_shape_message()
        if msg.get("op") != "add_sphere":
            raise NotImplementedError("Rich shape mutators are currently implemented only for spheres.")
        options = msg.get("options")
        if not isinstance(options, dict):
            options = {}
        next_options = dict(options)
        next_options.update(updates)
        next_options["tag"] = self.tag
        next_options["layer_tag"] = self.layer_tag
        next_msg = {"op": "add_sphere", "options": next_options}
        if hasattr(self._view, "_replace_shape_message"):
            self._view._replace_shape_message(self.tag, next_msg)  # noqa: SLF001
        if hasattr(self._view, "_send_runtime_only"):
            self._view._send_runtime_only({"op": "update_sphere", "tag": self.tag, "options": next_options})  # noqa: SLF001
            if getattr(self, "_hidden", False):
                self._view._send_runtime_only({"op": "hide_layer", "tag": self.tag, "kind": self.kind})  # noqa: SLF001
        self._sync_summary_runtime()

    @staticmethod
    def _normalize_to_count(values, count: int, cast) -> list[Any]:
        if count <= 0:
            raise ValueError("Shape update requires at least one geometric element.")
        if isinstance(values, (str, bytes)):
            return [cast(values)] * count
        try:
            seq = list(values)
        except TypeError:
            return [cast(values)] * count
        if len(seq) not in (1, count):
            raise ValueError(f"Expected 1 or {count} values, got {len(seq)}")
        if len(seq) == 1:
            return [cast(seq[0])] * count
        return [cast(v) for v in seq]

    def _shape_element_count(self, options: dict, *keys: str) -> int:
        for key in keys:
            values = options.get(key)
            if isinstance(values, list):
                return len(values)
        raise ValueError(f"Shape {self.tag!r} does not expose the requested editable payload.")

    def _apply_links_update(self, **updates: Any) -> None:
        msg = self._require_shape_message()
        if msg.get("op") != "add_network_links":
            raise NotImplementedError("This mutator is currently implemented only for link shapes.")
        options = msg.get("options")
        if not isinstance(options, dict):
            options = {}
        next_options = dict(options)
        next_options.update(updates)
        next_options["tag"] = self.tag
        next_options["layer_tag"] = self.layer_tag
        self._replace_shape_and_refresh_runtime({"op": "add_network_links", "options": next_options})

    def _apply_triangle_faces_update(self, **updates: Any) -> None:
        msg = self._require_shape_message()
        if msg.get("op") != "add_triangle_faces":
            raise NotImplementedError("This mutator is currently implemented only for triangle-face shapes.")
        options = msg.get("options")
        if not isinstance(options, dict):
            options = {}
        next_options = dict(options)
        next_options.update(updates)
        next_options["tag"] = self.tag
        next_options["layer_tag"] = self.layer_tag
        self._replace_shape_and_refresh_runtime({"op": "add_triangle_faces", "options": next_options})

    def _apply_channel_tube_update(self, **updates: Any) -> None:
        msg = self._require_shape_message()
        if msg.get("op") != "add_channel_tube":
            raise NotImplementedError("This mutator is currently implemented only for channel-tube shapes.")
        options = msg.get("options")
        if not isinstance(options, dict):
            options = {}
        next_options = dict(options)
        next_options.update(updates)
        next_options["tag"] = self.tag
        next_options["layer_tag"] = self.layer_tag
        from .shapes._profiles import validate_profile

        validate_profile(next_options)
        self._replace_shape_and_refresh_runtime({"op": "add_channel_tube", "options": next_options})

    def _apply_tetrahedra_update(self, **updates: Any) -> None:
        msg = self._require_shape_message()
        if msg.get("op") != "add_tetrahedra":
            raise NotImplementedError("This mutator is currently implemented only for tetrahedra shapes.")
        options = msg.get("options")
        if not isinstance(options, dict):
            options = {}
        next_options = dict(options)
        next_options.update(updates)
        next_options["tag"] = self.tag
        next_options["layer_tag"] = self.layer_tag
        self._replace_shape_and_refresh_runtime({"op": "add_tetrahedra", "options": next_options})

    def _apply_anisotropy_ellipsoid_update(self, **updates: Any) -> None:
        msg = self._require_shape_message()
        if msg.get("op") != "add_anisotropy_ellipsoids":
            raise NotImplementedError("This mutator is currently implemented only for anisotropy-ellipsoid shapes.")
        options = msg.get("options")
        if not isinstance(options, dict):
            options = {}
        next_options = dict(options)
        next_options.update(updates)
        next_options["tag"] = self.tag
        next_options["layer_tag"] = self.layer_tag
        self._replace_shape_and_refresh_runtime({"op": "add_anisotropy_ellipsoids", "options": next_options})

    def _apply_pharmacophore_update(self, **updates: Any) -> None:
        msg = self._require_shape_message()
        if msg.get("op") != "add_pharmacophore_features":
            raise NotImplementedError("This mutator is currently implemented only for pharmacophore shapes.")
        options = msg.get("options")
        if not isinstance(options, dict):
            options = {}
        next_options = dict(options)
        next_options.update(updates)
        next_options["tag"] = self.tag
        next_options["layer_tag"] = self.layer_tag
        self._replace_shape_and_refresh_runtime({"op": "add_pharmacophore_features", "options": next_options})

    def _apply_displacement_update(self, **updates: Any) -> None:
        msg = self._require_shape_message()
        if msg.get("op") != "add_displacement_vectors":
            raise NotImplementedError("This mutator is currently implemented only for displacement-vector shapes.")
        options = msg.get("options")
        if not isinstance(options, dict):
            options = {}
        next_options = dict(options)
        next_options.update(updates)
        next_options["tag"] = self.tag
        next_options["layer_tag"] = self.layer_tag
        self._replace_shape_and_refresh_runtime({"op": "add_displacement_vectors", "options": next_options})

    def _apply_pocket_update(self, **updates: Any) -> None:
        msg = self._require_shape_message()
        if msg.get("op") not in ("add_pocket_blob", "add_pocket_surface"):
            raise NotImplementedError("This mutator requires a pocket blob or surface.")
        options = msg.get("options")
        if not isinstance(options, dict):
            options = {}
        next_options = dict(options)
        next_options.update(updates)
        next_options["tag"] = self.tag
        next_options["layer_tag"] = self.layer_tag
        self._replace_shape_and_refresh_runtime({"op": msg["op"], "options": next_options})

    def _apply_alpha_sphere_style(self, options: dict, **updates: Any) -> None:
        spheres = options["alpha_spheres"]
        self._replace_shape_and_refresh_runtime(
            {
                "op": "add_alpha_sphere_set",
                "options": {**options, "alpha_spheres": {**spheres, **updates}},
            }
        )

    def _wall_points_angstrom(self, options: dict):
        """Match the set of lining atoms, retaining first-occurrence order."""
        import numpy as np

        system = self._view._molsys
        if system is None:
            raise ValueError("Pocket wall coordinates require a loaded molecular system.")
        atoms = list(dict.fromkeys(options.get("atom_indices") or []))
        structures = system.structures
        count = structures.n_atoms
        if not atoms or count is None or any(i < 0 or i >= count for i in atoms):
            raise ValueError(f"Pocket wall {self.tag!r} has invalid lining atom indices.")
        coords = structures.get_coordinates(
            indices=atoms, structure_indices=[self._view.player.index], skip_digestion=True
        )
        if coords is None:
            raise ValueError("Pocket wall coordinates are unavailable.")
        points = puw.get_value(coords, to_unit="angstrom")[0]
        if not np.isfinite(points).all():
            raise ValueError("Pocket wall coordinates must be finite.")
        return points

    @signal()
    @digest()
    def get_center(self, *, skip_digestion: bool = False):
        """Return the sphere center or the mean of fill centers or distinct lining atoms."""
        msg = self._require_shape_message()
        if msg["op"] in ("add_pocket_blob", "add_pocket_surface"):
            points = puw.get_value(self.get_coordinates(skip_digestion=True), to_unit="angstrom")
            center = points.mean(axis=0)
            if center.shape != (3,) or not all(map(math.isfinite, center)):
                raise ValueError(f"Shape {self.tag!r} has no finite center.")
            return puw.standardize(puw.quantity(center, "angstrom"))
        options = msg.get("options")
        center = options.get("center") if isinstance(options, dict) else None
        if not isinstance(center, list) or len(center) != 3:
            raise ValueError(f"Shape {self.tag!r} does not expose a geometric center.")
        return puw.standardize(puw.quantity(list(center), "angstroms"))

    @signal()
    @digest()
    def get_coordinates(self, *, skip_digestion: bool = False):
        """Return the geometric coordinates in the configured standard length unit.

        The return value depends on the shape type:

        - **sphere** — center as a ``(3,)`` array.
        - **channel tube / pharmacophore / anisotropy ellipsoids /
          displacement vectors** — center path as a ``(n, 3)`` array.
        - **network links** — coordinate pairs as a ``(n, 2, 3)`` array.
        - **triangle faces** — vertex triples as a ``(n, 3, 3)`` array.
        - **tetrahedra** — vertex quads as a ``(n, 4, 3)`` array.
        - **pocket blob / alpha sphere set** — input centers as a ``(n, 3)`` array.
        - **pocket surface** — distinct lining atoms in the current structure,
          in first-occurrence order as a ``(n, 3)`` array.
        """
        msg = self._require_shape_message()
        op = msg.get("op", "")
        options = msg.get("options") if isinstance(msg.get("options"), dict) else {}

        if op == "add_sphere":
            center = options.get("center")
            if not isinstance(center, list) or len(center) != 3:
                raise ValueError(f"Shape {self.tag!r} has no geometric center.")
            return puw.standardize(puw.quantity(center, "angstroms"))

        if op == "add_pocket_surface":
            return puw.standardize(puw.quantity(self._wall_points_angstrom(options), "angstrom"))

        if op in (
            "add_pocket_blob",
            "add_channel_tube",
            "add_pharmacophore_features",
            "add_displacement_vectors",
            "add_anisotropy_ellipsoids",
        ):
            centers = options.get("centers")
            if not isinstance(centers, list) or len(centers) == 0:
                raise ValueError(f"Shape {self.tag!r} has no centers data.")
            return puw.standardize(puw.quantity(centers, "angstroms"))

        if op == "add_network_links":
            pairs = options.get("coordinate_pairs")
            if isinstance(pairs, list) and len(pairs) > 0:
                return puw.standardize(puw.quantity(pairs, "angstroms"))
            raise ValueError(
                f"Shape {self.tag!r} is a link shape with atom-pair-only data; no explicit coordinates are stored."
            )

        if op == "add_alpha_sphere_set":
            alpha = options.get("alpha_spheres") or {}
            centers = alpha.get("centers")
            if isinstance(centers, list) and len(centers) > 0:
                return puw.standardize(puw.quantity(centers, "angstroms"))
            raise ValueError(f"Shape {self.tag!r} has no alpha-sphere centers.")

        if op == "add_triangle_faces":
            vertices = options.get("vertices")
            if not isinstance(vertices, list) or len(vertices) == 0:
                raise ValueError(f"Shape {self.tag!r} has no vertex data.")
            return puw.standardize(puw.quantity(vertices, "angstroms"))

        if op == "add_tetrahedra":
            coords = options.get("tetra_coords") or options.get("tetraCoords")
            if not isinstance(coords, list) or len(coords) == 0:
                raise ValueError(f"Shape {self.tag!r} has no tetrahedra coordinate data.")
            return puw.standardize(puw.quantity(coords, "angstroms"))

        raise NotImplementedError(f"get_coordinates is not implemented for shape op {op!r}.")

    @records_scene_history
    @signal()
    @digest()
    def set_coordinates(self, coordinates, *, skip_digestion: bool = False) -> None:
        """Replace the geometric coordinates of this shape.

        Accepts a ``puw`` quantity or a plain array in angstroms with the same layout
        as returned by :meth:`get_coordinates`.

        Shape-type mapping
        ------------------
        - **pocket blob** — one new center per input radius. Wall coordinates
          belong to the molecular system and cannot be set on a shape.
        - **sphere** — new center ``(3,)``.
        - **channel tube / pharmacophore / anisotropy ellipsoids /
          displacement vectors** — new centers ``(n, 3)``.
        - **network links** — new coordinate pairs ``(n, 2, 3)``.
        - **triangle faces** — new vertex triples ``(n, 3, 3)``.
        - **tetrahedra** — new vertex quads ``(n, 4, 3)``.
        """
        msg = self._require_shape_message()
        op = msg.get("op", "")

        coords_a = puw.get_value(coordinates, to_unit="angstroms")
        if hasattr(coords_a, "tolist"):
            coords_a = coords_a.tolist()

        if op == "add_sphere":
            self._apply_sphere_update(center=list(coords_a))
            return

        if op == "add_channel_tube":
            self._apply_channel_tube_update(centers=coords_a)
            return

        if op in ("add_pharmacophore_features",):
            self._apply_pharmacophore_update(centers=coords_a)
            return

        if op == "add_displacement_vectors":
            self._apply_displacement_update(centers=coords_a)
            return

        if op == "add_anisotropy_ellipsoids":
            self._apply_anisotropy_ellipsoid_update(centers=coords_a)
            return

        if op == "add_network_links":
            self._apply_links_update(coordinate_pairs=coords_a)
            return

        if op == "add_triangle_faces":
            self._apply_triangle_faces_update(vertices=coords_a)
            return

        if op == "add_tetrahedra":
            self._apply_tetrahedra_update(tetra_coords=coords_a)
            return

        if op in ("add_pocket_blob", "add_alpha_sphere_set"):
            import numpy as np

            # The coordinate digester accepts batches. Each shape owns one set.
            centers = np.asarray(coords_a, dtype=float)
            if centers.ndim == 3 and centers.shape[0] == 1:
                centers = centers[0]
            options = msg["options"]
            source = options if op == "add_pocket_blob" else options["alpha_spheres"]
            if centers.shape != (len(source["centers"]), 3) or not np.isfinite(centers).all():
                raise ValueError("Provide one finite coordinate triple per input sphere.")
            if op == "add_pocket_blob":
                self._apply_pocket_update(centers=centers.tolist())
            else:
                self._apply_alpha_sphere_style(options, centers=centers.tolist())
            return

        raise NotImplementedError(f"set_coordinates is not implemented for shape op {op!r}.")

    @records_scene_history
    @signal()
    @digest()
    def set_center(self, center, skip_digestion: bool = False) -> None:
        self._apply_sphere_update(center=list(puw.get_value(center, to_unit="angstroms")))

    @records_scene_history
    @signal()
    @digest()
    def set_radius(self, radius, skip_digestion: bool = False) -> None:
        self._apply_sphere_update(radius=float(puw.get_value(radius, to_unit="angstroms")))

    @records_scene_history
    @signal()
    @digest()
    def set_color(self, color, skip_digestion: bool = False) -> None:
        from .colors import normalize_color

        self._apply_sphere_update(color=normalize_color(color))

    @records_scene_history
    @signal()
    @digest()
    def set_alpha(self, alpha: float | list[float], skip_digestion: bool = False) -> None:
        """Set opacity from 0 to 1. Pocket blobs and walls also accept one value per isosurface."""
        msg = self._require_shape_message()
        op = msg.get("op")
        options = msg.get("options") if isinstance(msg.get("options"), dict) else {}
        if op == "add_sphere":
            self._apply_sphere_update(alpha=float(alpha))
            return
        if op == "add_network_links":
            self._apply_links_update(alpha=float(alpha))
            return
        if op == "add_channel_tube":
            self._apply_channel_tube_update(alpha=float(alpha))
            return
        if op == "add_tetrahedra":
            self._apply_tetrahedra_update(alphas=float(alpha))
            return
        if op == "add_anisotropy_ellipsoids":
            self._apply_anisotropy_ellipsoid_update(alpha=float(alpha))
            return
        if op == "add_pharmacophore_features":
            count = self._shape_element_count(options, "centers", "kinds", "radii", "alphas")
            self._apply_pharmacophore_update(alphas=self._normalize_to_count(alpha, count, float))
            return
        if op in ("add_pocket_blob", "add_pocket_surface"):
            count = len(options.get("iso_levels") or ()) or 1
            alphas = self._normalize_to_count(alpha, count, float)
            if not all(0 <= value <= 1 for value in alphas):
                raise ValueError("Pocket opacity must be between 0 and 1.")
            # The renderer prefers iso_alphas. Keep the overall opacity in
            # sync with the first level for consumers that read both fields.
            updates: dict[str, Any] = {"alpha": alphas[0]}
            if options.get("iso_alphas") or count > 1:
                updates["iso_alphas"] = alphas
            self._apply_pocket_update(**updates)
            return
        if op == "add_alpha_sphere_set":
            self._apply_alpha_sphere_style(options, alpha=float(alpha))
            return
        if op == "add_triangle_faces":
            self._apply_triangle_faces_update(alpha=float(alpha))
            return
        raise NotImplementedError(f"set_alpha is not implemented for shape op {op!r}.")

    @records_scene_history
    @signal()
    @digest()
    def set_colors(self, colors, skip_digestion: bool = False) -> None:
        """Set shape colors. For pocket blobs and walls, fixed level colors override any scalar palette."""
        from .colors import normalize_color

        msg = self._require_shape_message()
        op = msg.get("op")
        options = msg.get("options") if isinstance(msg.get("options"), dict) else {}

        def _cast_color(v):
            return normalize_color(v)

        if op == "add_network_links":
            count = self._shape_element_count(options, "atom_pairs", "coordinate_pairs", "colors")
            self._apply_links_update(
                color_by="link",
                color_mode="link",
                colors=self._normalize_to_count(colors, count, _cast_color),
            )
            return
        if op == "add_channel_tube":
            count = self._shape_element_count(options, "centers", "radii", "colors")
            self._apply_channel_tube_update(
                color_by="segment",
                color_mode="segment",
                colors=self._normalize_to_count(colors, count, _cast_color),
            )
            return
        if op == "add_tetrahedra":
            count = self._shape_element_count(
                options, "tetra_coords", "tetraCoords", "atom_quads", "atomQuads", "colors"
            )
            self._apply_tetrahedra_update(colors=self._normalize_to_count(colors, count, _cast_color))
            return
        if op == "add_anisotropy_ellipsoids":
            count = self._shape_element_count(options, "centers", "atom_indices", "colors")
            self._apply_anisotropy_ellipsoid_update(
                color_by="fixed",
                color_mode="fixed",
                colors=self._normalize_to_count(colors, count, _cast_color),
            )
            return
        if op == "add_pharmacophore_features":
            count = self._shape_element_count(options, "centers", "kinds", "colors")
            self._apply_pharmacophore_update(colors=self._normalize_to_count(colors, count, _cast_color))
            return
        if op == "add_triangle_faces":
            count = self._shape_element_count(options, "vertices", "atom_triplets", "atomTriplets", "colors")
            self._apply_triangle_faces_update(colors=self._normalize_to_count(colors, count, _cast_color))
            return
        if op in ("add_pocket_blob", "add_pocket_surface"):
            count = len(options.get("iso_levels") or ()) or 1
            self._apply_pocket_update(iso_colors=self._normalize_to_count(colors, count, _cast_color))
            return
        if op == "add_alpha_sphere_set":
            (color,) = self._normalize_to_count(colors, 1, _cast_color)
            self._apply_alpha_sphere_style(options, color=color)
            return
        raise NotImplementedError(f"set_colors is not implemented for shape op {op!r}.")

    @records_scene_history
    @signal()
    @digest()
    def set_radii(self, radii, skip_digestion: bool = False) -> None:
        msg = self._require_shape_message()
        op = msg.get("op")
        options = msg.get("options") if isinstance(msg.get("options"), dict) else {}
        normalized = None
        if op == "add_network_links":
            count = self._shape_element_count(options, "atom_pairs", "coordinate_pairs", "radii")
            normalized = self._normalize_to_count(
                puw.get_value(radii, to_unit="angstroms"),
                count,
                float,
            )
            self._apply_links_update(radii=normalized)
            return
        if op == "add_channel_tube":
            count = self._shape_element_count(options, "centers", "radii")
            normalized = self._normalize_to_count(
                puw.get_value(radii, to_unit="angstroms"),
                count,
                float,
            )
            self._apply_channel_tube_update(radii=normalized)
            return
        if op == "add_pharmacophore_features":
            count = self._shape_element_count(options, "centers", "kinds", "radii")
            normalized = self._normalize_to_count(
                puw.get_value(radii, to_unit="angstroms"),
                count,
                float,
            )
            self._apply_pharmacophore_update(radii=normalized)
            return
        if op == "add_pocket_blob":
            count = self._shape_element_count(options, "centers", "radii")
            normalized = self._normalize_to_count(
                puw.get_value(radii, to_unit="angstroms"),
                count,
                float,
            )
            self._apply_pocket_update(radii=normalized)
            return
        raise NotImplementedError(f"set_radii is not implemented for shape op {op!r}.")

    @records_scene_history
    @signal()
    @digest()
    def set_pocket_display(
        self,
        *,
        grid_spacing: Any | None = None,
        smoothing: float | None = None,
        radius_offset: Any | None = None,
        wireframe: bool | None = None,
        wireframe_size: float | None = None,
        skip_digestion: bool = False,
    ) -> None:
        """Edit a Gaussian fill or wall in one history step.

        Supply lengths with units. On fills, smoothing scales the Gaussian
        width and wireframe_size scales the line width. On walls, smoothing
        sets Mol* smoothness (lower is smoother) and radius_offset expands
        the atom radii for drawing. Omitted parameters retain their values.
        """
        from .shapes._pocket_display import pocket_updates

        updates = pocket_updates(
            self._require_shape_message(),
            grid_spacing=grid_spacing,
            smoothing=smoothing,
            radius_offset=radius_offset,
            wireframe=wireframe,
            wireframe_size=wireframe_size,
        )
        self._apply_pocket_update(**updates)

    @records_scene_history
    @signal()
    @digest()
    def set_radius_scale(self, radius_scale: float, skip_digestion: bool = False) -> None:
        msg = self._require_shape_message()
        op = msg.get("op")
        if op == "add_displacement_vectors":
            self._apply_displacement_update(radius_scale=float(radius_scale))
            return
        if op == "add_pocket_blob":
            self._apply_pocket_update(radius_scale=float(radius_scale))
            return
        raise NotImplementedError(f"set_radius_scale is not implemented for shape op {op!r}.")

    @records_scene_history
    @signal()
    @digest()
    def set_length_scale(self, length_scale: float, skip_digestion: bool = False) -> None:
        msg = self._require_shape_message()
        op = msg.get("op")
        if op != "add_displacement_vectors":
            raise NotImplementedError(f"set_length_scale is not implemented for shape op {op!r}.")
        self._apply_displacement_update(length_scale=float(length_scale))

    @signal()
    @digest()
    def focus(
        self,
        duration: Any = "250 ms",
        duration_ms: Any | None = None,
        extra_radius: Any = "0.5 nanometers",
        *,
        skip_digestion: bool = False,
    ) -> None:
        """Center the camera on this shape.

        Extracts all geometric coordinates from the shape message, computes
        the bounding sphere (centroid + radius), and sends a ``zoom_to_position``
        op to the frontend. Works for all shape types.

        Parameters
        ----------
        duration
            Camera transition duration with explicit time units.
        duration_ms
            Alias in milliseconds that overrides duration. Fractional milliseconds
            are truncated toward zero.
        extra_radius
            Extra padding added to the bounding radius (nm, default 0.5).
        """
        if duration_ms is not None:
            duration = duration_ms
        msg = self._require_shape_message()
        op = msg.get("op", "")
        options = msg.get("options") if isinstance(msg.get("options"), dict) else {}
        points = (
            self._wall_points_angstrom(options).tolist()
            if op == "add_pocket_surface"
            else _extract_shape_points_angstrom(options, op)
        )
        if not points:
            warnings.warn(
                f"Attempted to focus camera on empty shape {self.tag!r}; focusing on scene center instead.",
                UserWarning,
                stacklevel=2,
            )
        center_ang, radius_ang = _bounding_sphere(points, empty_radius=40.0, minimum_radius=1.0)
        if points and op == "add_sphere":
            radius_ang = max(radius_ang, float(options.get("radius", 0)))
        if points and op == "add_pharmacophore_features":
            radius_ang = max(radius_ang, _interaction_site_bound(options, points, center_ang))
        if points and op == "add_rings":
            thickness = options.get("thickness") or []
            for index, (point, radius) in enumerate(zip(points, options["radii"])):
                ring_radius = max(0.01, float(radius))
                tube_radius = thickness[index] if index < len(thickness) else 0
                if tube_radius <= 0:
                    # Use the same defaults as the frontend ring geometry.
                    tube_radius = max(0.05, ring_radius * 0.08)
                radius_ang = max(radius_ang, math.dist(point, center_ang) + ring_radius + tube_radius)
        padding_ang = quantity_value_in_unit(extra_radius, "nanometers") * _NM_TO_ANGSTROM
        radius_ang = max(radius_ang + padding_ang, 5.0)
        self._view._send(
            {  # noqa: SLF001
                "op": "zoom_to_position",
                "center": center_ang,
                "radius": radius_ang,
                "duration_ms": int(quantity_value_in_unit(duration, "milliseconds")),
            }
        )


class Annotation(SceneObject):
    def __init__(
        self, view: Any, tag: str, *, layer_tag: str | None = None, meta: Optional[Dict[str, Any]] = None
    ) -> None:
        super().__init__(view, tag, kind="annotation", layer_tag=layer_tag, meta=meta)

    @signal(tags=["annotation", "query"])
    @digest()
    def info(self, skip_digestion: bool = False) -> dict:
        """Return detached metadata for this live annotation."""
        self._assert_current()
        return self._view.annotations.info(self.tag, skip_digestion=True)

    @signal(tags=["annotation"])
    @digest()
    def set_text(self, text: str, skip_digestion: bool = False):
        """Edit text through the canonical annotation owner."""
        self._assert_current()
        return self._view.annotations.set_text(self.tag, text, skip_digestion=True)

    @signal(tags=["annotation"])
    @digest()
    def set_style(self, style: dict, skip_digestion: bool = False):
        """Edit visual style through the canonical annotation owner."""
        self._assert_current()
        return self._view.annotations.set_style(self.tag, style, skip_digestion=True)

    @signal(tags=["annotation"])
    @digest()
    def set_anchor(
        self,
        selection: Any = None,
        *,
        atom_indices: Any = None,
        position: Any = None,
        syntax: str = "MolSysMT",
        skip_digestion: bool = False,
    ):
        """Reanchor through the canonical annotation owner."""
        self._assert_current()
        return self._view.annotations.set_anchor(
            self.tag,
            selection,
            atom_indices=atom_indices,
            position=position,
            syntax=syntax,
            skip_digestion=True,
        )

    def _require_annotation_record(self) -> dict:
        self._assert_current()
        history = getattr(self._view, "_annotation_history", [])
        record = next((r for r in history if r.get("tag") == self.tag), None)
        if record is None:
            raise ValueError(f"No annotation record found for tag {self.tag!r}.")
        return record

    @signal(tags=["annotation", "camera"])
    @digest()
    def focus(
        self,
        duration: Any = "250 ms",
        duration_ms: Any | None = None,
        extra_radius: Any = "0.5 nm",
        *,
        skip_digestion: bool = False,
    ) -> None:
        """Focus the current atom centroid or absolute annotation anchor."""
        position = puw.get_value(self.get_coordinates(skip_digestion=True), to_unit="nm")
        self._focus_points_nm([position.tolist()], duration if duration_ms is None else duration_ms, extra_radius)

    @signal()
    @digest()
    def get_coordinates(self, *, skip_digestion: bool = False):
        """Return the anchor position in the configured standard length unit.

        The anchor is either the position stored in the annotation record,
        or the centroid of the atom indices evaluated at the current frame.
        """
        import numpy as _np

        record = self._require_annotation_record()
        options = record.get("options") or {}

        position = options.get("position")
        if position is not None:
            if puw.is_quantity(position):
                return puw.standardize(position)
            return puw.standardize(puw.quantity(position, "angstrom"))

        atom_indices = options.get("atom_indices")
        if not isinstance(atom_indices, list) or len(atom_indices) == 0:
            raise ValueError(f"Annotation {self.tag!r} has no anchor (no position and no atom_indices).")
        molsys = getattr(self._view, "_molsys", None)
        if molsys is None:
            raise ValueError("No molecular system loaded.")
        frame = getattr(self._view, "_current_structure_index", 0)
        coords = molsys.structures.get_coordinates(
            indices=atom_indices,
            structure_indices=[frame],
            skip_digestion=True,
        )
        # coords shape: (1, n_atoms, 3) in nm — return centroid
        arr = _np.asarray(puw.get_value(coords, to_unit="nm"))
        centroid = arr[0].mean(axis=0).tolist()
        return puw.standardize(puw.quantity(centroid, "nm"))

    @signal()
    @digest()
    def set_coordinates(self, new_pos, *, skip_digestion: bool = False) -> None:
        """Replace this annotation's anchor with one absolute physical position."""
        import numpy as np

        self._assert_current()
        values = np.asarray(puw.get_value(new_pos, to_unit="angstrom"))
        if values.size != 3:
            raise ValueError("An annotation anchor requires exactly one position.")
        self._view.annotations.set_anchor(
            self.tag,
            position=puw.quantity(values.reshape(3), "angstrom"),
            skip_digestion=True,
        )


class Measurement(SceneObject):
    @signal(tags=["measurement", "query"])
    @digest()
    def info(self, skip_digestion: bool = False) -> dict:
        """Return detached metadata for this live measurement."""
        self._assert_current()
        return self._view.measurements.info(self.tag, skip_digestion=True)

    def __init__(
        self, view: Any, tag: str, *, layer_tag: str | None = None, meta: Optional[Dict[str, Any]] = None
    ) -> None:
        super().__init__(view, tag, kind="measurement", layer_tag=layer_tag, meta=meta)

    @signal()
    @digest()
    def get_coordinates(self, *, skip_digestion: bool = False):
        """Return the effective 3D endpoint positions as a ``puw`` quantity.

        The shape is ``(n_endpoints, 3)`` in the configured standard length unit, where ``n_endpoints`` is 2
        (distance), 3 (angle), or 4 (dihedral).  Positions are resolved from
        the current structure frame.

        Measurements are read-only — endpoints are tied to atoms and cannot be
        moved independently.
        """
        import numpy as _np

        self._assert_current()
        history = getattr(self._view, "_measurement_history", [])
        record = next((r for r in history if r.get("tag") == self.tag), None)
        if record is None:
            raise ValueError(f"No measurement record found for tag {self.tag!r}.")

        options = record.get("options") or {}
        picks: list[list[int]] = options.get("picks_atom_indices") or []
        endpoint_indices: list[list[int]] = options.get("endpoint_atom_indices") or []
        if not picks or self.broken:
            raise ValueError(f"Measurement {self.tag!r} has no resolvable endpoint atoms.")
        if self._view._molsys is None:  # noqa: SLF001
            raise ValueError("No molecular system loaded.")
        policy = options.get("endpoint_policy", "centroid")
        positions = []
        for index, pick in enumerate(picks):
            resolved = endpoint_indices[index] if index < len(endpoint_indices) else []
            position = self._view.measurements._endpoint_positions_nm(  # noqa: SLF001
                pick, resolved, policy, structure_indices=[self._view.player.index]
            )
            if position is None:
                raise ValueError(f"Measurement {self.tag!r} has no resolvable endpoint atoms.")
            positions.append(position[0])
        return puw.standardize(puw.quantity(_np.asarray(positions), "nm"))

    @signal()
    @digest()
    def focus(
        self,
        duration: Any = "250 ms",
        duration_ms: Any | None = None,
        extra_radius: Any = "0.5 nanometers",
        *,
        skip_digestion: bool = False,
    ) -> None:
        """Center the camera on the atoms involved in this measurement.

        Uses the actual 3D coordinates of the endpoint atoms to compute a tight
        bounding sphere and sends a ``zoom_to_position`` op.  Falls back to
        ``view.zoom()`` if coordinates cannot be retrieved.

        Parameters
        ----------
        duration_ms
            Camera transition duration in milliseconds.
        extra_radius
            Extra padding added to the bounding radius (nm, default 0.5).
        """
        self._assert_current()
        if duration_ms is not None:
            duration = duration_ms
        if self.broken:
            raise ValueError(f"Measurement {self.tag!r} has no resolvable endpoint atoms.")
        history = getattr(self._view, "_measurement_history", [])
        record = next((r for r in history if r.get("tag") == self.tag), None)
        if record is None:
            return
        options = record.get("options", {})
        # Prefer resolved endpoint atoms; fall back to raw picks for centroid endpoints.
        endpoint_indices: list[list[int]] = options.get("endpoint_atom_indices") or []
        picks: list[list[int]] = options.get("picks_atom_indices") or []
        flat = [
            atom
            for index, pick in enumerate(picks)
            for atom in (endpoint_indices[index] if index < len(endpoint_indices) and endpoint_indices[index] else pick)
        ]
        if not flat:
            return

        molsys = getattr(self._view, "_molsys", None)
        if molsys is not None:
            try:
                import molsysmt as _msm
                import numpy as _np

                result = _msm.get(
                    molsys,
                    element="atom",
                    selection=flat,
                    structure_indices=[self._view.player.index],
                    output_type="dictionary",
                    coordinates=True,
                    skip_digestion=True,
                )
                coords = result.get("coordinates")
                if coords is not None:
                    # Convert explicitly: `asarray` on a quantity strips the
                    # unit without converting it, so the "in nm" below was an
                    # assumption about the source rather than a guarantee.
                    arr = _np.asarray(puw.get_value(coords, to_unit="nm"))
                    # shape: (n_structures, n_atoms, 3) in nm
                    frame = arr[0]
                    points = [
                        [float(frame[i, 0]), float(frame[i, 1]), float(frame[i, 2])] for i in range(frame.shape[0])
                    ]
                    if points:
                        center_nm, radius_nm = _bounding_sphere(points, empty_radius=4.0, minimum_radius=0.1)
                        radius_nm = max(radius_nm + quantity_value_in_unit(extra_radius, "nanometers"), 0.5)
                        self._view._send(
                            {  # noqa: SLF001
                                "op": "zoom_to_position",
                                "center": [v * _NM_TO_ANGSTROM for v in center_nm],
                                "radius": radius_nm * _NM_TO_ANGSTROM,
                                "duration_ms": int(quantity_value_in_unit(duration, "milliseconds")),
                            }
                        )
                        return
            except Exception:
                pass
        # Fallback: use the public zoom() path (may zoom out further than ideal)
        self._view.zoom(  # noqa: SLF001
            selection=flat,
            duration_ms=quantity_value_in_unit(duration, "milliseconds"),
            skip_digestion=True,
        )


class Section(SceneObject):
    """A world-space clipping plane applied to all structural representations.

    Access via the objects returned by ``view.scene.add_section()``.

    Coordinates are in nm.  The plane discards everything on the side the
    normal points *towards* when ``invert=False``, or the opposite side when
    ``invert=True``.

    Canvas gizmos
    -------------
    When a section is active the canvas shows two interactive handles:

    * **Centre handle** (cyan circle) — drag to translate the plane along
      its normal.  Left-click and drag in any direction; only the component
      along the normal is applied, so the plane cannot slide off its own axis.

    * **Rim handle** (yellow ↻ square, offset from centre) — drag to rotate
      the normal.  Horizontal drag rotates around the camera's vertical axis;
      vertical drag rotates around the camera's horizontal axis.  Rate: 0.4
      degrees per pixel.

    Both handles use pointer capture so they do not interfere with the
    trackball rotation.  After each drag step the Python attributes
    ``get_point()`` and ``get_normal()`` reflect the current live values.

    Gizmo handles are shown by default.  Use :meth:`disable_drag` /
    :meth:`enable_drag` to hide or re-show them without affecting the plane.
    """

    def __init__(self, view: Any, tag: str, *, meta: Optional[Dict[str, Any]] = None) -> None:
        super().__init__(view, tag, kind="section", layer_tag=None, meta=meta)

    def _require_record(self) -> dict:
        self._assert_current()
        history = getattr(self._view, "_section_history", [])
        record = next((r for r in history if r.get("tag") == self.tag), None)
        if record is None:
            raise ValueError(f"No section record found for tag {self.tag!r}.")
        return record

    def _push_update(self) -> None:
        """Re-send the full section list after an in-place record update."""
        history = getattr(self._view, "_section_history", [])
        self._view._send({"op": "set_sections", "sections": list(history)})  # noqa: SLF001
        sync = getattr(self._view, "_sync_section_summaries_runtime", None)
        if callable(sync):
            sync()

    @signal()
    @digest()
    def get_point(self, *, skip_digestion: bool = False):
        """Return the plane's anchor point in the configured standard length unit."""
        return puw.standardize(puw.quantity(list(self._require_record()["point"]), "nm"))

    @signal()
    @digest()
    def get_normal(self, *, skip_digestion: bool = False):
        """Return the plane's normal vector as a plain list ``[nx, ny, nz]``."""
        return list(self._require_record()["normal"])

    @signal()
    @digest()
    def is_inverted(self, *, skip_digestion: bool = False) -> bool:
        """Return ``True`` if the clipping side is inverted."""
        return bool(self._require_record().get("invert", False))

    @property
    def visible(self) -> bool:
        """Whether this clipping plane currently affects the scene."""
        return not bool(self._require_record().get("hidden", False))

    @records_scene_history
    @signal()
    @digest()
    def set_point(self, point, *, skip_digestion: bool = False) -> None:
        """Move the plane anchor to *point* (puw quantity or plain ``[x,y,z]`` in nm)."""
        import numpy as _np

        coords_nm = puw.get_value(point, to_unit="nm") if puw.is_quantity(point) else point
        arr = _np.asarray(coords_nm, dtype=float).tolist()
        if len(arr) != 3:
            raise ValueError("point must be a 3-element vector.")
        record = self._require_record()
        record["point"] = arr
        self._push_update()

    @records_scene_history
    @signal()
    @digest()
    def set_normal(self, normal, *, skip_digestion: bool = False) -> None:
        """Set the plane normal direction (plain list or array, no units required)."""
        import numpy as _np

        arr = _np.asarray(normal, dtype=float)
        norm = float(_np.linalg.norm(arr))
        if norm < 1e-10:
            raise ValueError("normal must be a non-zero vector.")
        record = self._require_record()
        record["normal"] = (arr / norm).tolist()
        self._push_update()

    @records_scene_history
    @signal()
    @digest()
    def set_geometry(self, *, point=None, normal=None, skip_digestion: bool = False) -> None:
        """Update point and normal as one undoable geometry mutation."""
        import numpy as _np

        record = self._require_record()
        if point is not None:
            coords_nm = puw.get_value(point, to_unit="nm") if puw.is_quantity(point) else point
            point_arr = _np.asarray(coords_nm, dtype=float).tolist()
            if len(point_arr) != 3:
                raise ValueError("point must be a 3-element vector.")
            record["point"] = point_arr
        if normal is not None:
            normal_arr = _np.asarray(normal, dtype=float)
            norm = float(_np.linalg.norm(normal_arr))
            if norm < 1e-10:
                raise ValueError("normal must be a non-zero vector.")
            record["normal"] = (normal_arr / norm).tolist()
        self._push_update()

    @records_scene_history
    @signal()
    @digest()
    def set_invert(self, invert: bool, *, skip_digestion: bool = False) -> None:
        """Flip which side of the plane is clipped."""
        record = self._require_record()
        record["invert"] = bool(invert)
        self._push_update()

    @records_scene_history
    @signal()
    @digest()
    def show(self, skip_digestion: bool = False) -> None:
        """Enable this clipping plane."""
        record = self._require_record()
        if not record.get("hidden", False):
            return
        record["hidden"] = False
        self._hidden = False
        self._push_update()

    @records_scene_history
    @signal()
    @digest()
    def hide(self, skip_digestion: bool = False) -> None:
        """Disable this clipping plane without deleting it."""
        record = self._require_record()
        if record.get("hidden", False):
            return
        record["hidden"] = True
        self._hidden = True
        self._push_update()

    @signal()
    @digest()
    def enable_drag(self, *, skip_digestion: bool = False) -> None:
        """Show the interactive gizmo handles (centre + rim) for this section.

        Both handles are visible by default.  Call this after a previous
        :meth:`disable_drag` to restore them.
        """
        self._assert_current()
        self._view._send({"op": "set_section_drag", "tag": self.tag, "enabled": True})  # noqa: SLF001

    @signal()
    @digest()
    def disable_drag(self, *, skip_digestion: bool = False) -> None:
        """Hide the interactive gizmo handles for this section.

        The clipping plane remains active; only the visual handles are hidden.
        Call :meth:`enable_drag` to restore them.
        """
        self._assert_current()
        self._view._send({"op": "set_section_drag", "tag": self.tag, "enabled": False})  # noqa: SLF001

    @records_scene_history
    @signal()
    @digest()
    def delete(self, skip_digestion: bool = False) -> None:
        """Remove this clipping plane."""
        history = getattr(self._view, "_section_history", [])
        new_history = [r for r in history if r.get("tag") != self.tag]
        self._view._section_history = new_history  # noqa: SLF001
        self._view._scene_objects.pop((self.kind, self.tag), None)  # noqa: SLF001
        self._view._send({"op": "set_sections", "sections": new_history})  # noqa: SLF001
        sync = getattr(self._view, "_sync_section_summaries_runtime", None)
        if callable(sync):
            sync()
