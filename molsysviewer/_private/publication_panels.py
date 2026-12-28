"""Freeze named project members, then render their detached sessions at print resolution."""

import json
import math
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from depdigest import dep_digest

from .._pyunitwizard import puw
from .._scalar_property import describe
from ..project import _ProjectSnapshot, _renderer
from ..session import _write_session, load_session
from ..viewer._movie_baseline import check_idle
from ..viewer._movie_timeline import _camera as _camera_basis
from ..viewer.frontend_requests import FrontendRequestError
from .figure_bundle import pixel_hash, session_hash
from .publication import PublicationProof, _Layer, _read_png, _save_png
from .publication_grid import low_contrast, prepare_grid


def _resolve(project, titles):
    if project.closed:
        raise ValueError("Choose an open project.")
    if len(titles) not in (2, 4) or len(set(titles)) != len(titles):
        raise ValueError("Supply two or four distinct view titles.")
    views = []
    for title in titles:
        matches = [v for v in project.views if v.title == title]
        if len(matches) != 1:
            raise ValueError(f"Expected exactly one view named {title!r}. Found {len(matches)}.")
        view = matches[0]
        if view.molsys is None:
            raise ValueError(f"Load a molecular system in {title!r} before composing panels.")
        view._require_single_viewport()
        check_idle(view.movie)
        if _renderer(view) is not None:
            raise ValueError("For live views, save_project_async and reopen the project before composing panels.")
        views.append(view)
    return views


_SCALE = ("name", "unit", "element", "value_range", "palette", "missing_color")


def _legend(view, state):
    records = [r for r in (state["whole"], *state["regions"]) if "color_property" in r and r.get("enabled", True)]
    if not records:
        return None
    if len(records) != 1:
        raise ValueError("Keep a single scalar colour property in each named panel.")
    record = records[0]
    if any(view._atom_color_map.get(int(i)) != colour for i, colour in record["color_layer"].items()):
        raise ValueError("Another layer overrides part of the scalar property. Resolve overlaps before printing.")
    prop = describe(record["color_property"])
    return {
        **{name: prop[name] for name in (*_SCALE, "source", "palette_name")},
        "region": record.get("tag"),
        "missing": prop["mask"].count(True),
        "total": len(prop["mask"]),
        "low_contrast_rgb": low_contrast(record["color_layer"].values()),
    }


def _check_shared_legend(panels):
    first = panels[0]["legend"]
    for panel in panels:
        legend = panel["legend"]
        if legend is None:
            raise ValueError(f"A shared legend needs a scalar colour property in {panel['title']!r}.")
        for field in _SCALE:
            if legend[field] != first[field]:
                raise ValueError(f"A shared legend requires matching {field} in {panel['title']!r}.")


def _geometry(view):
    frames = view.get_coordinates(structure_indices=[view.player.index], skip_digestion=True)
    xyz = np.asarray(puw.get_value(frames, to_unit="angstrom")[0], dtype="<f8")
    if not len(xyz) or not np.isfinite(xyz).all():
        raise ValueError("Panel coordinates must contain finite atom positions.")
    centre = (xyz.min(axis=0) + xyz.max(axis=0)) / 2
    radius = float(np.linalg.norm(xyz - centre, axis=1).max())
    return centre, radius, sha256(xyz.tobytes()).hexdigest()


def _cameras(panels, geometry, mode):
    # Mol* Camera.targetDistance for an orthographic camera. Leave room
    # for atom radii around the largest molecular envelope in the group.
    w, h = panels[0]["scene_rect_px"][2:]
    radius = max(g[1] for g in geometry) * 1.08 + 2.5
    half_height = radius / min(1.0, w / h)
    fov = math.pi / 4
    distance = half_height / math.tan(fov / 2)
    for panel, (centre, _, _) in zip(panels, geometry, strict=True):
        camera = panel["camera"]
        basis = np.eye(3) if camera is None else _camera_basis(camera)[1][2]
        if mode == "saved":
            if (
                not camera
                or camera.get("mode") not in ("orthographic", "perspective")
                or type(camera.get("fov")) not in (int, float)
                or not 0 < camera["fov"] < math.pi
            ):
                raise ValueError(f"Choose a saved camera with a projection and field of view in {panel['title']!r}.")
            continue
        panel["camera"] = {
            "mode": "orthographic",
            "fov": fov,
            "position": (centre + basis[:, 2] * distance).tolist(),
            "target": centre.tolist(),
            "up": basis[:, 1].tolist(),
            "radius": radius,
            "radiusMax": radius,
        }
        panel["angstrom_per_pixel"] = 2 * half_height / h


def _panel(view, state, letter, coordinate_hash):
    pose = state["view"]
    if pose.get("playback", {}).get("playing"):
        raise ValueError(f"Pause playback in {view.title!r} before composing panels.")
    structure_id = view.current_structure_id
    # Keep the correspondence, without local paths, runtime IDs or provider options.
    records = state.get("sources", {}).get("records", [])
    return {
        "letter": letter,
        "title": view.title,
        "structure": state["structure"],
        "structure_index": pose["structure_index"],
        "structure_id": structure_id.item() if isinstance(structure_id, np.generic) else structure_id,
        "sources": [{k: r[k] for k in ("index", "atom_map", "structure_map")} for r in records],
        "coordinates_angstrom_sha256": coordinate_hash,
        "camera": pose.get("camera"),
        "legend": _legend(view, state),
    }


def _render(panel, session, paper, backend):
    """Use the same offscreen ImagePass and camera checks as single-scene export."""
    w, h = panel["scene_rect_px"][2:]
    output = session.with_suffix(".png")
    if session_hash(session) != panel["session_sha256"]:
        raise ValueError(f"Frozen session for {panel['title']!r} changed before capture.")
    with load_session(session, skip_digestion=True) as restored:
        if (
            restored.player.index != panel["structure_index"]
            or _geometry(restored)[2] != panel["coordinates_angstrom_sha256"]
            or _legend(restored, restored.export_state()) != panel["legend"]
        ):
            raise ValueError(f"Reopening {panel['title']!r} changed the frame, coordinates or property.")
        backend = restored._export_image_headless(
            str(output),
            width_px=w,
            height_px=h,
            transparent=paper == "transparent",
            preset={"white": "publication-light", "dark": "publication-dark", "transparent": "current"}[paper],
            camera_snapshot=panel["camera"],
            backend=backend,
        )
    image = _read_png(output.read_bytes())
    if image.size != (w, h):
        image.close()
        raise ValueError(f"Wrong image dimensions for {panel['title']!r}.")
    return backend, image


@dep_digest("PIL")
def compose_views(spec, project, titles, height_mm, margin_mm, cameras, legends):
    views = _resolve(project, titles)
    snapshot = _ProjectSnapshot(project)
    states = [snapshot.scenes[view].state for view in views]
    geometry = [_geometry(view) for view in views]
    panels = [
        _panel(v, state, letter, g[2])
        for v, state, letter, g in zip(views, states, "ABCD"[: len(views)], geometry, strict=True)
    ]
    if legends == "shared":
        _check_shared_legend(panels)

    def validate():
        snapshot.validate(project)
        for view, state in zip(views, states, strict=True):
            check_idle(view.movie)
            # Project recovery permits passive camera and playback updates.
            # A static plate must still describe the same paused view.
            if (
                _renderer(view) is not None
                or view.player.is_playing
                or view.camera.get_snapshot(skip_digestion=True) != state["view"].get("camera")
            ):
                raise FrontendRequestError(reason="scene_changed")

    with prepare_grid(spec, panels, height_mm, margin_mm, legends) as image, TemporaryDirectory() as folder:
        _cameras(panels, geometry, cameras)
        sessions = [Path(folder) / f"{panel['letter']}.msv" for panel in panels]
        for view, state, panel, path in zip(views, states, panels, sessions, strict=True):
            _write_session(view, path, state=state, project_member=True)
            panel["session_sha256"] = session_hash(path)
        validate()
        backend = None
        for panel, path in zip(panels, sessions, strict=True):
            backend, capture = _render(panel, path, spec.paper, backend)
            with capture:
                panel["pixels_sha256"] = pixel_hash(capture)
                image.alpha_composite(capture, panel["scene_rect_px"][:2])
            validate()
        record = dict(
            schema="molsysviewer.publication-panels@1",
            recipe=dict(**asdict(spec), height_mm=height_mm, margin_mm=margin_mm, cameras=cameras, legends=legends),
            size_px=image.size,
            renderer=backend,
            panels=panels,
        )
        layer = _Layer(_save_png(image, spec.ppi), image.size)
        validate()
        return PublicationProof(
            spec, layer, None, None, image.size, (0, 0, *image.size), None, json.dumps(record, allow_nan=False).encode()
        )
