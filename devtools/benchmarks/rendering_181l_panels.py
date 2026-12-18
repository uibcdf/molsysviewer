"""Opt-in 181L two-camera control, using ordinary producer PNG evidence."""

import argparse
import json
import math
from hashlib import sha256
from pathlib import Path

import numpy as np
from devtools.benchmarks import rendering_181l as wall
from PIL import Image

from molsysviewer import load_session, pyunitwizard, read_figure_evidence

DETAIL = {
    "mode": "perspective",
    "position": [34.6, 12, 39.3],
    "target": [34.6, 19, 9.3],
    "up": [-0.18, 1, 0],
    "fov": math.pi / 4,
}
SCHEMA = "molsysviewer.benchmark.181l.panels.v1"


def _check(condition, reason):
    if not condition:
        raise ValueError(reason)


def scene(view):
    info = wall.scene_identity(view)
    _check(info["coordinates_angstrom_f64le_sha256"] == wall.REFERENCE_XYZ, "Coordinate order changed")
    _check(wall.atom_table_digest(view) == wall.REFERENCE_ATOMS, "Atom table changed")
    _check(info["camera"] == {**info["camera"], **wall.PUBLICATION_CAMERA}, "Unexpected source pose")
    return info


def prepare(source, folder):
    with load_session(source) as view:
        info = scene(view)
        state = view.export_state()
        fixture = dict(
            messages=view._build_export_messages(),
            section=info["sections"][0],
            tag=info["provider_tag"],
            mouths=info["mouths"],
            region=state["regions"][0]["tag"],
            legend=state["legend"]["items"],
            options=state["figure"],
            cameras=[wall.PUBLICATION_CAMERA, DETAIL],
        )
        (folder / "fixture.json").write_bytes(wall.canonical(fixture))


def _project(points, camera):
    # Independent perspective projection on the benchmark's logical 800 x 600 page.
    eye = np.array(camera["position"])
    forward = np.subtract(camera["target"], eye)
    forward = forward / np.linalg.norm(forward)
    right = np.cross(forward, camera["up"])
    right /= np.linalg.norm(right)
    up = np.cross(right, forward)
    for point in points:
        vector = point - eye
        distance = vector @ forward
        _check(distance > 0, "Anchor behind panel")
        scale = 300 / (math.tan(camera["fov"] / 2) * distance)
        yield [400 + scale * (vector @ right), 300 - scale * (vector @ up)]


def _observation(source, view, panels):
    info = scene(view)
    return dict(
        schema=SCHEMA,
        source_sha256=wall.digest(source),
        frame=info["frame"],
        wall_tag=info["provider_tag"],
        camera_units="angstrom",
        section=info["sections"][0],
        section_point_units="nm",
        lining=info["lining"],
        mouths=info["mouths"],
        projected_atom=info["annotation"],
        panels=panels,
    )


def bundle(source, folder):
    with load_session(source) as view:
        records = json.loads((folder / "panels.json").read_text())
        _check(records["png"] == wall.digest(folder / "panels.png"), "Unexpected composite PNG")
        _check(records["runs"][0]["png"] == wall.digest(source.with_name("publication.png")), "Unexpected overview")
        view.export.figure_bundle(
            output_directory=str(folder / "bundle"),
            stem="181L-panels",
            filename=str(folder / "panels.png"),
            observation=_observation(source, view, records["panels"]),
        )


def verify(source, folder):
    """Reopen the evidence without the renderer, its working files or its camera cache."""
    image = folder / "bundle/181L-panels.png"
    record = read_figure_evidence(image)
    data = record["observation"]
    panels = data["panels"]
    _check(len(panels) == 2 and record["size_px"] == [4812, 1980], "Unexpected two-panel layout")
    with load_session(source) as reference, load_session(image.with_suffix(".msv")) as view:
        state = view.export_state()
        _check(state == reference.export_state(), "Panel rendering changed the source session")
        _check(data == _observation(source, view, panels), "Panel observation changed")
        xyz = pyunitwizard.get_value(view.get_coordinates(), to_unit="angstrom")[0]
        points = [xyz[indices].mean(axis=0) for _, _, indices, _ in wall.callouts(data["mouths"])]
    with Image.open(image) as sheet:
        for i, (panel, pose) in enumerate(zip(panels, (wall.PUBLICATION_CAMERA, DETAIL), strict=True)):
            _check(panel["id"] == "AB"[i] and panel["frame"] == 0, "Wrong panel or frame")
            _check(panel["camera"] == {**panel["camera"], **pose}, "Incorrect panel camera")
            left = 2412 * i
            _check(panel["bounds"] == [left, 180, 2400, 1800], "Incorrect panel bounds")
            _check(panel["crop"] == ["overview", "channel detail"][i], "Unexpected crop")
            _check(panel["options"] == state["figure"], "Incorrect panel lighting or style")
            composition = panel["composition"]
            _check(composition["labelScale"] == 3, "Incorrect annotation scale")
            key = composition["legend"]
            _check(
                key["x"] == key["y"] == 72 and 0 < key["width"] <= 660 and 0 < key["height"] <= 180,
                "Missing or misplaced channel legend",
            )
            _check(composition["projectedAtom"] == 82 and not composition["sectionDisc"], "Wrong print overlays")
            labels = composition["labels"]
            _check([label["text"] for label in labels] == ["Asp10 O", "Mouth 1", "Mouth 2"], "Wrong callouts")
            np.testing.assert_allclose(
                [label["anchor"] for label in labels], list(_project(points, pose)), atol=0.001, rtol=0
            )
            crop = sheet.crop((left, 180, left + 2400, 1980)).convert("RGBA")
            _check(sha256(crop.tobytes()).hexdigest() == panel["rgba_sha256"], "Panel pixels changed")
        with Image.open(source.with_name("publication.png")) as first:
            _check(
                sheet.crop((0, 180, 2400, 1980)).convert("RGBA").tobytes() == first.convert("RGBA").tobytes(),
                "Overview differs from the Studio publication control",
            )
    return record


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("prepare", "bundle", "verify"))
    parser.add_argument("source", type=Path)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    {"prepare": prepare, "bundle": bundle, "verify": verify}[args.action](args.source, args.folder)
