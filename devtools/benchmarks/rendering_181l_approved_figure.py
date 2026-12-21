"""Compose and independently receive the 181L figure from an actual linked approval."""

import argparse
import asyncio
from copy import deepcopy
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory

import numpy as np
from devtools.benchmarks import rendering_181l_cycles_figure as figure
from devtools.benchmarks.rendering_181l import PUBLICATION, digest, verified_directory
from PIL import Image

from molsysviewer import load_session, read_figure_evidence
from molsysviewer import pyunitwizard as puw

SCHEMA = "molsysviewer.benchmark.181l.approved-figure@1"
STEM = "181L-approved"
SIZE = (1600, 1200)


def _project_molstar(view, camera, annotations):
    """Project session atom centroids independently from the linked Blender matrix."""
    import molsysmt as msm

    xyz = msm.get(view.molsys, element="atom", structure_indices=[0], coordinates=True)
    coordinates = puw.get_value(xyz, to_unit="angstrom")[0]
    points = np.array([coordinates[note["anchor"]["indices"]].mean(axis=0) for note in annotations])
    relative = points - camera["position"]
    forward = np.subtract(camera["target"], camera["position"], dtype=float)
    forward /= np.linalg.norm(forward)
    right = np.cross(forward, camera["up"])
    right /= np.linalg.norm(right)
    up = np.cross(right, forward)
    depth = relative @ forward
    if not np.all(depth > 0):
        raise ValueError("An approved callout is behind the camera")
    scale = SIZE[1] / (2 * np.tan(camera["fov"] / 2))
    return np.column_stack(
        (SIZE[0] / 2 + scale * (relative @ right) / depth, SIZE[1] / 2 - scale * (relative @ up) / depth)
    )


def _apply_approval(view, recipe):
    view.camera.set_snapshot(recipe["camera"])
    sections = view.scene.sections()
    for section, actual, approved in zip(sections, view.export_state()["sections"], recipe["sections"], strict=True):
        if any(actual.get(key, False) != approved[key] for key in ("tag", "hidden", "invert")):
            raise ValueError("A section changes visibility, identity or direction")
        section.set_point(puw.quantity(approved["point_angstrom"], "angstrom"))
        section.set_normal(approved["normal"])


def build(data, observation_path, raw_path, destination):
    reference = verified_directory(data, figure.REFERENCE, publication=True) / f"{PUBLICATION}.msv"
    package = figure._checked(data, figure.PACKAGE, "181L-scene.zip") / "181L-scene.zip"
    project = figure._checked(data, figure.PROJECT, "181L.blend", "inspection.json")
    wall = figure._checked(data, figure.WALL, "primary/geometry/native.json")
    frozen = figure.verify_against_reference(data, package)
    received = figure._json(observation_path)
    approved, rendered = received["approved"], received["final"]
    if (
        rendered["png_sha256"] != digest(raw_path)
        or rendered["project_sha256"] != digest(project / "181L.blend")
        or rendered["approved_preview"]["png_sha256"] != approved["sha256"]
        or rendered["approved_preview"]["revision"] != approved["revision"]
        or rendered["live_camera"] != approved["recipe"]["camera"]
        or rendered["live_sections"] != approved["recipe"]["sections"]
        or rendered["size_px"] != list(SIZE)
    ):
        raise ValueError("The render does not belong to the approved draft")
    center = figure._json(wall / "primary/geometry/native.json")["center"]
    inspection = figure._json(project / "inspection.json")
    anchors = figure._project_render_anchors(frozen, rendered, inspection, center)
    with load_session(reference) as view, TemporaryDirectory(dir=destination.parent) as tmp:
        _apply_approval(view, approved["recipe"])
        state = view.export_state()
        notes = state["annotations"]
        expected = _project_molstar(view, approved["recipe"]["camera"], notes)
        drift = np.linalg.norm(anchors - expected, axis=1)
        if not np.all(drift < 0.05):
            raise ValueError(f"Projected callouts exceed the terminal pixel budget: {drift}")
        historical = deepcopy(frozen.observation)
        for label, note, anchor in zip(historical["composition"]["labels"], notes, anchors, strict=True):
            if label["text"] != note["options"]["text"]:
                raise ValueError("A callout lost its session identity")
            original = np.array(label["anchor"])
            label["anchor"] = (anchor / 2).tolist()
            label["end"] = (np.array(label["end"]) - original + anchor / 2).tolist()
        overlay = figure._overlay(historical, SIZE)
        temp = Path(tmp)
        with Image.open(raw_path) as raw:
            Image.alpha_composite(raw, overlay).save(temp / "composed.png")
        observation = {
            "schema": SCHEMA,
            "approval": approved,
            "render": rendered,
            "source_session_sha256": digest(reference),
            "portable_scene_sha256": digest(package),
            "annotations": notes,
            "legend": state["legend"],
            "size_px": list(SIZE),
            "anchors_px": anchors.tolist(),
            "drift_px": drift.tolist(),
            "layout": historical,
            "overlay_rgba_sha256": figure._pixels(overlay),
        }
        bundle = temp / "bundle"
        view.export.figure_bundle(
            bundle,
            stem=STEM,
            filename=temp / "composed.png",
            observation=observation,
            description="181L · approved linked Cycles pose and scientific figure layer",
        )
        overlay.save(bundle / "overlay.png")
        copyfile(raw_path, bundle / "cycles.png")
        receive(bundle)
        if destination.exists():
            raise FileExistsError(destination)
        bundle.rename(destination)


def receive(bundle):
    png = bundle / f"{STEM}.png"
    receipt = read_figure_evidence(png)
    obs = receipt["observation"]
    if obs["schema"] != SCHEMA or digest(bundle / "cycles.png") != obs["render"]["png_sha256"]:
        raise ValueError("The image or approval has a different source")
    with load_session(bundle / receipt["session"]) as view:
        state = view.export_state()
        recipe = obs["approval"]["recipe"]
        notes = state["annotations"]
        projected = _project_molstar(view, recipe["camera"], notes)
        if (
            state["view"]["camera"] != recipe["camera"]
            or notes != obs["annotations"]
            or state["legend"] != obs["legend"]
            or not np.allclose(projected, obs["anchors_px"], rtol=0, atol=0.05)
        ):
            raise ValueError("The reopened pose, legend or anchors differ")
        for saved, approved in zip(state["sections"], recipe["sections"], strict=True):
            if (
                any(saved.get(key, False) != approved[key] for key in ("tag", "hidden", "invert"))
                or not np.allclose(np.multiply(saved["point"], 10), approved["point_angstrom"], rtol=0, atol=1e-10)
                or not np.allclose(saved["normal"], approved["normal"], rtol=0, atol=1e-10)
            ):
                raise ValueError("The reopened section differs")
    overlay = figure._overlay(obs["layout"], SIZE)
    with (
        Image.open(bundle / "cycles.png") as raw,
        Image.open(png) as final,
        Image.open(bundle / "overlay.png") as saved,
    ):
        if (
            figure._pixels(saved) != obs["overlay_rgba_sha256"]
            or saved.tobytes() != overlay.tobytes()
            or Image.alpha_composite(raw, overlay).tobytes() != final.tobytes()
        ):
            raise ValueError("The reopened figure does not reproduce the composed pixels")
    return obs["drift_px"]


async def replay(bundle, project, blender, destination, *, samples=None, denoise=None):
    """Repeat the detached Cycles render from the recovered MSV pose and section."""
    from molsysviewer._private.cycles_worker import render_cpu_still

    receive(bundle)
    png = bundle / f"{STEM}.png"
    receipt = read_figure_evidence(png)
    obs = receipt["observation"]
    render = obs["render"]
    samples = render["samples"] if samples is None else samples
    denoise = render["denoise"] if denoise is None else denoise
    with load_session(bundle / receipt["session"]) as view:
        state = view.export_state()
        camera = state["view"]["camera"]
        sections = [
            {
                "tag": section["tag"],
                "hidden": section.get("hidden", False),
                "invert": section.get("invert", False),
                "normal": section["normal"],
                "point_angstrom": [10 * value for value in section["point"]],
            }
            for section in state["sections"]
        ]
    repeated = await render_cpu_still(
        blender,
        project,
        destination,
        width=SIZE[0],
        height=SIZE[1],
        samples=samples,
        seed=render["seed"],
        threads=render["threads"],
        denoise=denoise,
        live_camera=camera,
        live_sections=sections,
        source_session_sha256=obs["source_session_sha256"],
        project_sha256=render["project_sha256"],
        executable_sha256=render["executable_sha256"],
        worker_sha256=render["script_sha256"],
        timeout=180,
    )
    if any(repeated[key] != render[key] for key in ("camera_world", "source", "section_geometry")):
        raise ValueError("Rendering from the reopened scientific session changed its scene geometry")
    if (samples, denoise) == (render["samples"], render["denoise"]) and repeated["png_sha256"] != render["png_sha256"]:
        raise ValueError("An exact replay changed the pixels")
    return repeated | {"approved_preview": render["approved_preview"]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    command = parser.add_subparsers(dest="command", required=True)
    producer = command.add_parser("build")
    for name in ("data", "observation_path", "raw_path", "destination"):
        producer.add_argument(name, type=Path)
    command.add_parser("receive").add_argument("bundle", type=Path)
    rerender = command.add_parser("replay")
    for name in ("bundle", "project", "blender", "destination"):
        rerender.add_argument(name, type=Path)
    rerender.add_argument("--samples", type=int)
    rerender.add_argument("--denoise", action=argparse.BooleanOptionalAction, default=None)
    args = vars(parser.parse_args())
    action = args.pop("command")
    if action == "build":
        build(**args)
    elif action == "replay":
        import json

        print(json.dumps(asyncio.run(replay(**args)), sort_keys=True, indent=2))
    else:
        print(receive(**args))
