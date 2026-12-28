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


def _atom_colors(view):
    assigned = sorted((int(index), int(value)) for index, value in view._atom_color_map.items())
    return sha256(json.dumps(assigned).encode()).hexdigest()


def _portable_state(state):
    # MSV stores its molecular system. A loader reference can point into
    # the author's home directory and is never needed to replay this copy.
    sources = state.get("sources")
    if not sources:
        return state
    records = [
        dict(item, origin={"form": item["origin"].get("form"), "reference": None}) for item in sources["records"]
    ]
    return dict(state, sources=dict(sources, records=records))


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
        "atom_colors_sha256": _atom_colors(view),
    }


def _render(panel, session, paper, backend, *, cycles=None):
    """Use the same offscreen ImagePass and camera checks as single-scene export."""
    w, h = panel["scene_rect_px"][2:]
    output = session.with_suffix(".png")
    if session_hash(session) != panel["session_sha256"]:
        raise ValueError(f"Frozen session for {panel['title']!r} changed before capture.")
    with load_session(session, skip_digestion=True) as restored:
        if (
            restored.title != panel["title"]
            or restored.player.index != panel["structure_index"]
            or _atom_colors(restored) != panel["atom_colors_sha256"]
            or _geometry(restored)[2] != panel["coordinates_angstrom_sha256"]
            or _legend(restored, restored.export_state()) != panel["legend"]
        ):
            raise ValueError(f"Reopening {panel['title']!r} changed the frame, coordinates or property.")
        if cycles is not None:
            backend = cycles.capture(restored, panel, output, backend)
        else:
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
    if image.getbbox() is None:
        image.close()
        raise ValueError(f"No visible image for {panel['title']!r}. Check the camera and sections.")
    return backend, image


def _content(views, states, renderer):
    if renderer not in ("native", "cycles"):
        raise ValueError("Choose the native or cycles renderer.")
    limits = [
        "Panel labels and scalar keys are composed separately.",
        "Studio, HTML overlays, hover and selection markers are excluded.",
    ]
    if renderer == "cycles":
        from ..viewer._cycles_geometry import structural_request

        limits.extend(
            [
                "Only structural meshes, spheres and cylinders with static regions and planar sections.",
                "Cycles replaces native lighting, fog and depth clipping. Use sections for deliberate cuts.",
                "At most 4096 px per side, 1.5 million draw indices and 12 MiB per mesh export.",
            ]
        )
    else:
        limits.append("Mol* ImagePass includes WebGL layers. Panel settings replace the Workbench layout.")
    panels = []
    for view, state in zip(views, states, strict=True):
        problem = None
        if renderer == "cycles":
            try:
                structural_request(view, state)
            except ValueError as error:
                problem = str(error)
        else:
            overlays = [key for key in ("trajectory_plots", "legend") if state.get(key)]
            if overlays:
                problem = f"These overlays are outside the native image pass: {', '.join(overlays)}."
        panels.append({"title": view.title, "problem": problem})
    return {"renderer": renderer, "limits": limits, "panels": panels}


def review_views(project, titles, renderer):
    views = _resolve(project, titles)
    return _content(views, [view.export_state() for view in views], renderer)


@dep_digest("PIL")
def compose_views(
    spec,
    project,
    titles,
    height_mm,
    margin_mm,
    cameras,
    legends,
    *,
    renderer,
    samples,
    blender_executable,
    bundle_path=None,
    replay=None,
):
    from .publication_bundle import destination, publish

    views = _resolve(project, titles)
    snapshot = _ProjectSnapshot(project)
    states = [snapshot.scenes[view].state for view in views]
    content = _content(views, states, renderer)
    problems = [f"{row['title']!r} — {row['problem']}" for row in content["panels"] if row["problem"]]
    if problems:
        raise ValueError("Resolve blocked panels before rendering. " + " ".join(problems))
    if renderer == "native" and (blender_executable is not None or samples is not None):
        raise ValueError("Only the cycles renderer accepts Blender settings.")
    if renderer == "cycles" and samples is None:
        samples = 16
    target = destination(bundle_path) if bundle_path is not None else None
    geometry = [_geometry(view) for view in views]
    panels = [
        _panel(v, state, letter, g[2])
        for v, state, letter, g in zip(views, states, "ABCD"[: len(views)], geometry, strict=True)
    ]
    if legends == "shared":
        _check_shared_legend(panels)

    def validate():
        snapshot.validate(project)
        for view, state, panel in zip(views, states, panels, strict=True):
            check_idle(view.movie)
            # Project recovery permits passive camera and playback updates.
            # A static plate must still describe the same paused view.
            if (
                _renderer(view) is not None
                or view.player.is_playing
                or view.player.index != panel["structure_index"]
                or _geometry(view)[2] != panel["coordinates_angstrom_sha256"]
                or view.camera.get_snapshot(skip_digestion=True) != state["view"].get("camera")
            ):
                raise FrontendRequestError(reason="scene_changed")

    with prepare_grid(spec, panels, height_mm, margin_mm, legends) as image, TemporaryDirectory() as folder:
        _cameras(panels, geometry, cameras)
        if renderer == "cycles" and max(panels[0]["scene_rect_px"][2:]) > 4096:
            raise ValueError("Reduce the panel dimensions to at most 4096 px for Cycles.")
        if replay is None:
            sessions = [Path(folder) / f"{panel['letter']}.msv" for panel in panels]
            for view, state, panel, path in zip(views, states, panels, sessions, strict=True):
                _write_session(view, path, state=_portable_state(state), project_member=True)
                panel["session_sha256"] = session_hash(path)
        else:
            sessions = replay.sessions
            replay.check_sources(image.size, panels)
        validate()
        cycles = None
        if renderer == "cycles":
            from .publication_cycles import PrintCycles

            cycles = PrintCycles.prepare(blender_executable, samples, replay.executable if replay else None)
        backend = replay.backend if replay else None
        for panel, path in zip(panels, sessions, strict=True):
            options = {"cycles": cycles} if cycles is not None else {}
            backend, capture = _render(panel, path, spec.paper, backend, **options)
            with capture:
                panel["pixels_sha256"] = pixel_hash(capture)
                image.alpha_composite(capture, panel["scene_rect_px"][:2])
            validate()
        from ..widget import MolSysViewerWidget

        record = dict(
            schema="molsysviewer.publication-panels@1",
            recipe=dict(
                **asdict(spec),
                height_mm=height_mm,
                margin_mm=margin_mm,
                cameras=cameras,
                legends=legends,
                renderer=renderer,
                samples=samples,
            ),
            size_px=image.size,
            renderer="cycles" if cycles else backend,
            backend=backend,
            runtime_sha256=MolSysViewerWidget._viewer_js_digest,
            limits=content["limits"],
            panels=panels,
            pixels_sha256=pixel_hash(image),
        )
        layer = _Layer(_save_png(image, spec.ppi), image.size)
        if replay is not None:
            record["replay"] = replay.compare(record)
        proof = PublicationProof(
            spec, layer, None, None, image.size, (0, 0, *image.size), None, json.dumps(record, allow_nan=False).encode()
        )
        validate()
        if target is not None:
            publish(target, proof, sessions, validate)
        return proof
