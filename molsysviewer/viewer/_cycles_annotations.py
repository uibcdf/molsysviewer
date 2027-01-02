"""Receive single-atom callouts and compose them through the Blender camera."""

import math

import numpy as np
from depdigest import dep_digest

from .._private.cycles_projection import BASIS, perspective_position
from .._pyunitwizard import puw


def annotation_requirements(view, state):
    if 1 not in view._frontend_capabilities.get("structural_annotation_capture", []):
        raise ValueError("Open a primary notebook canvas with Blender callout capture.")
    hidden_layers = {row["tag"] for row in state["layers"] if row.get("hidden")}
    requirements = []
    for row in state["annotations"]:
        options = row["options"]
        if row.get("hidden") or options.get("layer_tag") in hidden_layers:
            continue
        anchor = row["anchor"]
        indices = anchor.get("indices", [])
        text = options["text"].strip()
        if (
            row.get("broken")
            or anchor["type"] != "atoms"
            or len(indices) != 1
            or options.get("leader_line") is not True
            or not 0 < len(text) <= 160
            or len(text.splitlines()) != 1
        ):
            raise ValueError(
                "Blender Movie supports visible single-atom callouts with a leader line and one line of text."
            )
        requirements.append({"tag": row["tag"], "atom_index": indices[0], "text": text})
    if len(requirements) > 16:
        raise ValueError("Blender Movie supports up to 16 visible atom callouts.")
    return requirements


def _finite_point(point):
    return (
        isinstance(point, list)
        and len(point) == 3
        and all(type(value) in (int, float) and math.isfinite(value) for value in point)
    )


def checked_callouts(view, captured, expected, received):
    if not isinstance(received, list) or len(received) != len(expected):
        raise ValueError("The structural draw did not return all its atom callouts.")
    if not expected:
        return []
    indices = sorted({row["atom_index"] for row in expected})
    quantity = view.get_coordinates(
        selection=indices,
        structure_indices=[captured.state["view"]["structure_index"]],
        skip_digestion=True,
    )
    coordinates = dict(zip(indices, puw.get_value(quantity, to_unit="angstrom")[0], strict=True))
    anchors = {row["tag"]: row["anchor"] for row in captured.state["annotations"]}
    result = []
    for request, row in zip(expected, received, strict=True):
        atom = request["atom_index"]
        if (
            not isinstance(row, dict)
            or any(row.get(key) != value for key, value in request.items())
            or (
                not _finite_point(row.get("anchor_angstrom"))
                or not _finite_point(row.get("position_angstrom"))
                or not np.allclose(row["anchor_angstrom"], coordinates[atom], rtol=0, atol=3e-5)
                or type(row.get("color")) is not int
                or not 0 <= row["color"] <= 0xFFFFFF
                or type(row.get("size")) not in (int, float)
                or not 0 < row["size"] <= 32
                or type(row.get("background")) is not bool
                or type(row.get("background_opacity")) not in (int, float)
                or not 0 <= row["background_opacity"] <= 1
                or row.get("pattern") not in ("solid", "dashed", "dotted")
            )
        ):
            raise ValueError(f"The drawn callout {request['tag']!r} does not match its saved atom and structure.")
        result.append({**row, "atom_identity": (anchors[request["tag"]].get("identity") or [None])[0]})
    return result


def project_callouts(capture, camera_world):
    result = []
    for row in capture.get("annotations", []):
        projection = {}
        for key in ("anchor", "position"):
            pixel = perspective_position(
                BASIS @ row[f"{key}_angstrom"],
                camera_world,
                capture["camera"]["fov"],
                capture["size_px"],
            )
            projection[f"{key}_px"] = (
                [min(round(value), extent - 1) for value, extent in zip(pixel, capture["size_px"], strict=True)]
                if pixel is not None
                else None
            )
        result.append({**row, **projection})
    return result


@dep_digest("PIL")
def paint_callouts(image, callouts):
    from PIL import Image, ImageDraw, ImageFont

    overlay = Image.new("RGBA", image.size)
    draw = ImageDraw.Draw(overlay)
    for row in callouts:
        anchor, label = row["anchor_px"], row["position_px"]
        if anchor is None or label is None:
            continue
        color = f"#{row['color']:06x}"
        distance = math.dist(anchor, label)
        pattern = row["pattern"]
        if pattern == "solid" or distance <= 4:
            draw.line([tuple(anchor), tuple(label)], fill=color, width=2)
        else:
            step, length = (9, 5) if pattern == "dashed" else (5, 1)
            for start in range(0, math.ceil(distance), step):
                end = min(start + length, distance)
                line = [
                    tuple(a + fraction / distance * (b - a) for a, b in zip(anchor, label, strict=True))
                    for fraction in (start, end)
                ]
                draw.line(line, fill=color, width=2)
        x, y = anchor
        draw.ellipse((x - 4, y - 4, x + 4, y + 4), fill=color, outline="white", width=1)
        font = ImageFont.load_default(max(10, min(42, round(row["size"] * 24))))
        if row["background"]:
            left, top, right, bottom = draw.textbbox(tuple(label), row["text"], font=font, anchor="mm")
            draw.rounded_rectangle(
                (left - 3, top - 3, right + 3, bottom + 3),
                radius=3,
                fill=(255, 255, 255, round(row["background_opacity"] * 255)),
            )
        draw.text(tuple(label), row["text"], font=font, anchor="mm", fill=color, stroke_width=1, stroke_fill="white")
    image.alpha_composite(overlay)
