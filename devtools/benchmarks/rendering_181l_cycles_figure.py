"""Bind the verified 181L Cycles still to a portable MolSysViewer figure."""

import argparse
import io
import json
import math
import shutil
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from devtools.benchmarks import portable_scene as portable
from devtools.benchmarks import rendering_181l as baseline
from devtools.benchmarks.rendering_181l_blender import BASIS
from devtools.benchmarks.rendering_181l_scene_package import REFERENCE, verify_against_reference
from PIL import Image, ImageDraw, ImageFont
from PIL import __version__ as pillow_version

from molsysviewer import load_session, read_figure_evidence

SCHEMA = "molsysviewer.benchmark.181l.cycles-figure@1"
STEM = "181L-cycles"
CPU = "2026-12-20-181l-cycles-cpu"
PROJECT = "2026-12-20-181l-editable-blender"
PACKAGE = "2026-12-20-181l-scene-package"
WALL = "2026-12-20-181l-wall-transfer-egl"
VECTOR = "2026-12-18-181l-vector-egl"
SIZE = (800, 600)
SHEET = (1620, 644)
PANEL = ((0, 44), (820, 44))


def _require(ok, reason):
    if not ok:
        raise ValueError(reason)


def _json(path):
    return json.loads(path.read_bytes())


def _checked(data, study, *files):
    relative = Path("qualification/pre-1.0") / study
    inventory = dict(
        (name, digest)
        for digest, name in (
            line.split(maxsplit=1)
            for line in (baseline.ROOT / "devguide/development_data.sha256").read_text().splitlines()
        )
    )
    path = data / relative
    manifest = path / "SHA256SUMS"
    _require(baseline.digest(manifest) == inventory[str(relative / manifest.name)], f"Changed {study} manifest")
    hashes = dict(
        (name, digest) for digest, name in (line.split(maxsplit=1) for line in manifest.read_text().splitlines())
    )
    for name in files:
        _require(baseline.digest(path / name) == hashes[name], f"Changed input {study}/{name}")
    return path


def _rgba(path):
    with Image.open(path) as image:
        _require(image.format == "PNG" and image.mode == "RGBA" and image.size == SIZE, "Wrong layer layout or alpha")
        return image.copy()


def _pixels(image):
    return sha256(image.tobytes()).hexdigest()


def _rgba_after_matting(layer, color):
    return Image.alpha_composite(Image.new("RGBA", layer.size, color), layer)


def _project_render_anchors(frozen, render, inspection, center):
    camera = np.asarray(render["camera_world"])
    _require(camera.shape == (4, 4) and np.array_equal(camera[3], [0, 0, 0, 1]), "Wrong rendered camera matrix")
    inverse = np.linalg.inv(camera)
    eyes = [label["anchor_point"] for label in frozen.scene["labels"]]
    world = (np.asarray(eyes) - center) @ BASIS.T / inspection["angstrom_per_unit"]
    local = np.c_[world, np.ones(len(world))] @ inverse.T
    width, height = render["size_px"]
    camera_snapshot = render.get("live_camera", frozen.scene["camera"])
    factor = height / (2 * math.tan(camera_snapshot["fov"] / 2))
    _require(np.all(local[:, 2] < 0), "An anchor is behind the rendered camera")
    return np.c_[width / 2 - factor * local[:, 0] / local[:, 2], height / 2 + factor * local[:, 1] / local[:, 2]]


def _binding(frozen, render, inspected, project_sha, render_sha):
    source = frozen.scene["source"]
    expected = {
        "pdb_id": source["pdb_id"],
        "frame": source["frame"],
        "source_frame": source["source_frame"],
        "embedded_input_sha256": inspected["embedded_sha256"],
    }
    _require(
        render["schema"] == "molsysviewer.cycles-cpu-still@1"
        and render["source"] == expected
        and render["project_sha256"] == project_sha
        and render["png_sha256"] == render_sha
        and render["device"] == "CPU"
        and render["engine"] == "CYCLES"
        and render["size_px"] == list(SIZE)
        and render["film_transparent"],
        "The Cycles still belongs to another frame, project or render",
    )
    _require(
        inspected["anchor_indices"] == [label["atom_indices"] for label in frozen.scene["labels"]]
        and inspected["lining_identities"] == frozen.scene["channel"]["lining"]["identities"]
        and render["blender_build"] == inspected["engine_build"],
        "The Blender project did not preserve the source identities",
    )


def _overlay(historical, size=SIZE):
    """Draw the native 181L callout placement as a separate alpha layer."""
    scale = 3
    image = Image.new("RGBA", tuple(n * scale for n in SIZE))
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=17 * scale)
    subtitle_font = ImageFont.load_default(size=13 * scale)
    recipe = historical["composition"]
    key = historical["scene"]["legend"]["items"][0]

    def pt(x, y):
        return round(x * scale), round(y * scale)

    def box(x, y, width, height):
        return (*pt(x, y), *pt(x + width, y + height))

    legend = recipe["legend"]
    x, y = legend["x"], legend["y"]
    draw.rounded_rectangle(box(x, y, legend["width"], legend["height"]), radius=7 * scale, fill="#213747")
    draw.rounded_rectangle(box(x + 15, y + 17, 18, 18), radius=3 * scale, fill=f"#{key['color']:06x}")
    draw.text(pt(x + 41, y + legend["height"] / 2), key["label"], fill="white", font=font, anchor="lm")
    for spec in recipe["labels"]:
        ax, ay = spec["anchor"]
        ex, ey = spec["end"]
        text = spec["text"]
        side = 1 if ex > ax else -1
        stroke = spec["color"]
        points = (pt(ax, ay), pt(ex - 18 * side, ey), pt(ex, ey))
        draw.line(points, fill="white", width=4 * scale, joint="curve")
        draw.line(points, fill=stroke, width=2 * scale, joint="curve")
        draw.ellipse(box(ax - 4, ay - 4, 8, 8), fill=stroke, outline="white", width=scale)
        anchor = "lm" if side == 1 else "rm"
        glyphs = [(pt(ex + 8 * side, ey), text, font)]
        if text == "Asp10 O" and recipe["projectedAtom"] in historical["scene"]["annotation"]["indices"]:
            glyphs.append((pt(ex + 8 * side, ey + 19), "projected", subtitle_font))
        boxes = [draw.textbbox(position, caption, font=face, anchor=anchor) for position, caption, face in glyphs]
        lefts, tops, rights, bottoms = zip(*boxes, strict=True)
        left, top, right, bottom = min(lefts), min(tops), max(rights), max(bottoms)
        draw.rounded_rectangle(
            (left - 5 * scale, top - 4 * scale, right + 5 * scale, bottom + 4 * scale),
            radius=4 * scale,
            fill="white",
        )
        for position, caption, face in glyphs:
            draw.text(position, caption, font=face, anchor=anchor, fill=stroke)
    overlay = image.resize(size, Image.Resampling.LANCZOS)
    bounds = overlay.getbbox()
    _require(
        bounds is not None and all(v < n - 8 for v, n in zip(bounds[2:], size, strict=True)), "Cropped callout layer"
    )
    return overlay


def _sheet(native, composed, *, titles=("Mol* publication capture", "Blender Cycles CPU")):
    mat = native.getpixel((0, 0))
    result = Image.new("RGBA", SHEET, mat)
    draw = ImageDraw.Draw(result)
    font = ImageFont.load_default(size=19)
    for point, image, name in zip(PANEL, (native, composed), titles, strict=True):
        x, y = point
        draw.text((x + 24, 22), name, anchor="lm", fill="#173450", font=font)
        result.paste(_rgba_after_matting(image, mat), (x, y))
    draw.line((809, 0, 809, SHEET[1]), fill="#d6dee5", width=2)
    return result


def _alpha_comparison(vector, render, frozen):
    from devtools.benchmarks.rendering_181l_vector import embedded

    (layer,) = [r for r in _json(vector / "layers.json")["rasters"] if (r["id"], r["ppi"]) == ("A", 300)]
    blob = embedded((vector / "300/181L-channel.svg").read_bytes())[0]
    native_anchors = np.asarray(layer["anchors"]) / 3
    native_anchors[:, 1] = SIZE[1] - native_anchors[:, 1]
    _require(
        sha256(blob).hexdigest() == layer["png"]
        and layer["pose"] == frozen.scene["camera"]
        and layer["masked"]["frame"] == frozen.scene["source"]["frame"]
        and np.allclose(native_anchors, frozen.observation["scene"]["anchors_px"], atol=0.001, rtol=0),
        "The Mol* geometry layer belongs to another frame or camera",
    )
    with Image.open(io.BytesIO(blob)) as image:
        _require(image.mode == "RGBA" and image.size == (2400, 1800), "Wrong Mol* geometry layer")
        native_alpha = image.getchannel("A").resize(SIZE, Image.Resampling.BOX)
    alpha = render.getchannel("A")
    a, b = np.asarray(native_alpha), np.asarray(alpha)
    overlap = {}
    for threshold in (1, 16, 128, 230):
        left, right = a >= threshold, b >= threshold
        overlap[str(threshold)] = {
            "molstar_pixels": int(left.sum()),
            "cycles_pixels": int(right.sum()),
            "intersection": int(np.count_nonzero(left & right)),
            "union": int(np.count_nonzero(left | right)),
        }
    return {
        "molstar_alpha_png_sha256": layer["png"],
        "molstar_native_size_px": [2400, 1800],
        "downsample": "3x box alpha to 800x600",
        "molstar_bounds_px": list(native_alpha.getbbox()),
        "cycles_bounds_px": list(alpha.getbbox()),
        "coverage_thresholds": overlap,
    }


def build(data, destination):
    reference = baseline.verified_directory(data, REFERENCE, publication=True) / f"{baseline.PUBLICATION}.png"
    cpu = _checked(data, CPU, "181L.png", "render.json")
    vector = _checked(data, VECTOR, "300/181L-channel.svg", "layers.json")
    project = _checked(data, PROJECT, "181L.blend", "inspection.json")
    wall = _checked(data, WALL, "primary/geometry/native.json")
    package = _checked(data, PACKAGE, "181L-scene.zip") / "181L-scene.zip"
    frozen = verify_against_reference(data, package)
    raw_path = cpu / "181L.png"
    render = _json(cpu / "render.json")
    inspected = _json(project / "inspection.json")
    _binding(frozen, render, inspected, baseline.digest(project / "181L.blend"), baseline.digest(raw_path))
    center = _json(wall / "primary/geometry/native.json")["center"]
    anchors = _project_render_anchors(frozen, render, inspected, center)
    source_anchors = np.asarray(frozen.observation["scene"]["anchors_px"])
    drift = np.linalg.norm(anchors - source_anchors, axis=1)
    _require(
        np.all(drift < 0.05) and np.allclose(anchors, inspected["perspective_px"], atol=0.001, rtol=0),
        "The rendered Cycles camera moved an annotation anchor",
    )

    raw, native = _rgba(raw_path), _rgba(reference)
    historical = frozen.observation
    overlay = _overlay(historical)
    composed = Image.alpha_composite(raw, overlay)
    comparison = _sheet(native, composed)
    observation = {
        "schema": SCHEMA,
        "historical_observation": historical,
        "source": frozen.scene["source"],
        "render": render,
        "portable_scene_sha256": baseline.digest(package),
        "anchors": [
            {
                "id": label["id"],
                "source_atom_indices": label["atom_indices"],
                "identities": label["identities"],
                "molstar_px": a.tolist(),
                "cycles_px": b.tolist(),
                "drift_px": float(delta),
            }
            for label, a, b, delta in zip(frozen.scene["labels"], source_anchors, anchors, drift, strict=True)
        ],
        "overlay": {
            "layout": historical["composition"],
            "renderer": "Pillow",
            "version": pillow_version,
            "rgba_sha256": _pixels(overlay),
        },
        "comparison": _alpha_comparison(vector, raw, frozen)
        | {
            "sheet_rgba_sha256": _pixels(comparison),
            "molstar_publication_rgba_sha256": _pixels(native),
            "background_rgba": list(native.getpixel((0, 0))),
        },
    }
    if destination.exists():
        raise FileExistsError(destination)
    with TemporaryDirectory(dir=destination.parent, prefix=".181l-cycles-figure-") as scratch:
        scratch = Path(scratch)
        composed.save(scratch / "composed.png")
        folder = scratch / "bundle"
        with load_session(reference.with_suffix(".msv")) as view:
            view.export.figure_bundle(
                folder,
                stem=STEM,
                filename=scratch / "composed.png",
                observation=observation,
                description="181L channel 1, Cycles CPU using the frozen MolSysViewer publication frame",
            )
        shutil.copyfile(raw_path, folder / "cycles-render.png")
        overlay.save(folder / "overlay.png")
        comparison.save(folder / "comparison.png")
        receive(folder)
        folder.rename(destination)


def receive(folder):
    """Verify the relocated figure using only the bundle and MolSysViewer."""
    png = folder / f"{STEM}.png"
    record = read_figure_evidence(png)
    obs = record["observation"]
    _require(obs["schema"] == SCHEMA and record["size_px"] == list(SIZE), "Unknown Cycles figure")
    historical = obs["historical_observation"]
    source = obs["source"]
    render = obs["render"]
    _require(
        sha256(portable.json_bytes(historical)).hexdigest() == source["observation_sha256"]
        and source["state_sha256"] == historical["scene"]["state_sha256"]
        and source["frame"] == historical["scene"]["frame"],
        "Changed scientific observation",
    )
    _require(
        render["device"] == "CPU"
        and render["engine"] == "CYCLES"
        and render["film_transparent"]
        and render["size_px"] == list(SIZE)
        and all(render["source"][field] == source[field] for field in ("pdb_id", "frame", "source_frame")),
        "The render receipt belongs to another figure",
    )
    with load_session(png.with_name(record["session"])) as view:
        _require(baseline.publication_identity(view) == historical["scene"], "Changed scientific session")
        labels = view.export_state()["annotations"]
    for actual, label, expected in zip(obs["anchors"], labels, historical["scene"]["anchors_px"], strict=True):
        _require(
            actual["id"] == label["tag"]
            and actual["source_atom_indices"] == label["anchor"]["indices"]
            and actual["identities"] == label["anchor"]["identity"]
            and actual["molstar_px"] == expected
            and math.isclose(actual["drift_px"], math.dist(expected, actual["cycles_px"]), abs_tol=1e-12)
            and actual["drift_px"] < 0.05,
            "Changed figure anchor or source identity",
        )
    producer = folder / "cycles-render.png"
    overlay = _rgba(folder / "overlay.png")
    _require(baseline.digest(producer) == obs["render"]["png_sha256"], "Changed original Cycles samples")
    _require(
        obs["overlay"]["layout"] == historical["composition"] and _pixels(overlay) == obs["overlay"]["rgba_sha256"],
        "Changed overlay or native callout placement",
    )
    if obs["overlay"]["version"] == pillow_version:
        _require(_pixels(_overlay(historical)) == _pixels(overlay), "The overlay no longer matches its composition")
    raw = _rgba(producer)
    result = _rgba(png)
    _require(
        Image.alpha_composite(raw, overlay).tobytes() == result.tobytes(),
        "The figure pixels do not match the producer samples plus overlay",
    )
    for label in historical["composition"]["labels"]:
        pixel = overlay.getpixel(tuple(map(round, label["anchor"])))
        ink = bytes.fromhex(label["color"][1:])
        # The 3x downsample can move the centre by a few RGB levels.
        _require(
            pixel[3] == 255 and max(abs(a - b) for a, b in zip(pixel[:3], ink, strict=True)) <= 3,
            "Missing label at its projected anchor",
        )
    coverage = obs["comparison"]
    alpha = raw.getchannel("A")
    histogram = alpha.histogram()
    _require(
        list(alpha.getbbox()) == coverage["cycles_bounds_px"]
        and all(
            sum(histogram[int(threshold) :]) == row["cycles_pixels"]
            for threshold, row in coverage["coverage_thresholds"].items()
        ),
        "The Cycles alpha coverage has changed",
    )
    with Image.open(folder / "comparison.png") as sheet:
        compare = obs["comparison"]
        x, y = PANEL[1]
        _require(
            sheet.mode == "RGBA"
            and sheet.size == SHEET
            and _pixels(sheet) == compare["sheet_rgba_sha256"]
            and _pixels(sheet.crop((0, PANEL[0][1], SIZE[0], SHEET[1]))) == compare["molstar_publication_rgba_sha256"]
            and sheet.crop((x, y, x + SIZE[0], y + SIZE[1])).tobytes()
            == _rgba_after_matting(result, tuple(compare["background_rgba"])).tobytes(),
            "The comparison no longer shows the two verified figures",
        )
    return {
        "source": obs["source"]["pdb_id"],
        "frame": historical["scene"]["frame"],
        "device": obs["render"]["device"],
        "max_anchor_drift_px": max(a["drift_px"] for a in obs["anchors"]),
        "comparison": obs["comparison"],
        "original_rgba_sha256": _pixels(raw),
        "figure_rgba_sha256": _pixels(result),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    producer = actions.add_parser("build")
    producer.add_argument("data", type=Path)
    producer.add_argument("folder", type=Path)
    receiver = actions.add_parser("receive")
    receiver.add_argument("folder", type=Path)
    args = parser.parse_args()
    if args.action == "build":
        build(args.data, args.folder)
    else:
        print(json.dumps(receive(args.folder), sort_keys=True, indent=2))
