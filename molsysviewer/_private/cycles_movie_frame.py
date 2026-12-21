"""Prepared HED Movie film verification and composition shared by both receivers."""

import math
import textwrap

import numpy as np

from .blender_cycles_still import AMBIENT_COLOR, LIGHTS, MOVIE_LIGHTING_PROFILE, movie_lighting
from .cycles_worker import WORKER
from .cycles_worker import _sha256 as digest

BASIS = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]])
MOVIE_SIZE = (1024, 576)
RENDER_SIZE = (640, 480)
ORIGIN_PX = (8, 48)
SEQUENCE_IDENTITY_REGION = (slice(546, 575), slice(20, 130))
SAMPLES = 24


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def camera_world(pose, origin, scale):
    """Project camera vectors into the frozen project's Blender basis."""
    position, target, up = (np.asarray(pose[key]) for key in ("position", "target", "up"))
    backward = BASIS @ (position - target)
    backward /= np.linalg.norm(backward)
    right = np.cross(BASIS @ up, backward)
    right /= np.linalg.norm(right)
    matrix = np.eye(4)
    matrix[:3, :3] = np.column_stack((right, np.cross(backward, right), backward))
    matrix[:3, 3] = BASIS @ ((position - origin) / scale)
    return matrix


def checked_render(
    packet, image, observation, *, packet_hash, project_hash, executable_hash, samples=SAMPLES, denoise=False,
    size=RENDER_SIZE,
):
    source = packet["scene"]["source"]
    expected = {key: source[key] for key in ("pdb_id", "frame", "source_frame")}
    expected["embedded_input_sha256"] = packet_hash
    camera = camera_world(packet["scene"]["camera"], packet["origin_angstrom"], packet["angstrom_per_unit"])
    require(
        observation["source"] == expected
        and observation["device"] == "CPU"
        and observation["engine"] == "CYCLES"
        and observation["executable_sha256"] == executable_hash
        and observation["script_sha256"] == digest(WORKER)
        and observation["blender_frame"] == 1 + packet["movie_sample"]["index"]
        and np.allclose(observation["camera_world"], camera, atol=2e-6, rtol=0)
        and observation["project_sha256"] == project_hash
        and observation["size_px"] == list(size)
        and observation["samples"] == samples
        and observation["denoise"] is denoise
        and (not denoise or observation["denoiser"] == "OPENIMAGEDENOISE")
        and observation["film_transparent"]
        and digest(image) == observation["png_sha256"],
        f"Changed Cycles input, camera or image at {packet['movie_sample']['time_ms']} ms.",
    )
    _check_lighting(packet["movie_sample"], observation["lighting"])
    if "ligand_alpha" in packet["movie_sample"]:
        actual = observation.get("ligand_geometry", [])
        expected = [row for row in packet["meshes"] if row["owner"] == "ligand"]
        require(
            "ligand_geometry" in observation
            and len(actual) == len(expected)
            and all(
                got[:2] == [row["index"], row["triangles"]] and np.isclose(got[2], row["alpha"], atol=1e-6, rtol=0)
                for got, row in zip(actual, expected, strict=True)
            ),
            f"Blender changed the ligand geometry or opacity at {packet['movie_sample']['time_ms']} ms.",
        )


def _check_lighting(sample, observed):
    if "lighting" not in sample:
        require("mapping" not in observed, "The fixed Cycles rig received a Movie lighting mapping.")
        return
    ambient, direct = movie_lighting(sample["lighting"])
    actual = observed["sun_rig_camera_space"]
    require(
        observed.get("mapping") == MOVIE_LIGHTING_PROFILE
        and observed.get("sample") == sample["lighting"]
        and np.allclose(observed["ambient_linear"], AMBIENT_COLOR, atol=1e-6, rtol=0)
        and np.isclose(observed["ambient_strength"], ambient, atol=1e-6, rtol=0)
        and len(actual) == len(LIGHTS)
        and all(
            row[0] == expected[0]
            and tuple(row[1]) == expected[1]
            and np.allclose(row[2:], (energy, expected[3]), atol=1e-6, rtol=0)
            for row, expected, energy in zip(actual, LIGHTS, direct, strict=True)
        ),
        f"Blender applied different Movie lighting at {sample['time_ms']} ms.",
    )


def project_label(xyz, matrix, packet):
    world = BASIS @ ((np.asarray(xyz) - packet["origin_angstrom"]) / packet["angstrom_per_unit"])
    point = np.linalg.solve(matrix, [*world, 1])
    if point[2] >= 0:
        return None
    width, height = RENDER_SIZE
    scale = height / (2 * math.tan(packet["scene"]["camera"]["fov"] / 2))
    x, y = width / 2 - scale * point[0] / point[2], height / 2 + scale * point[1] / point[2]
    return (round(x) + ORIGIN_PX[0], round(y) + ORIGIN_PX[1]) if 0 <= x < width and 0 <= y < height else None


def compose(overlay, packet, raw, observation, output):
    from PIL import Image, ImageDraw, ImageFont

    sample = packet["movie_sample"]
    ink, quiet, orange = "#19324a", "#4a6072", "#c66918"
    with Image.open(raw) as source, Image.open(overlay) as layer:
        require(
            source.size == RENDER_SIZE
            and source.mode == "RGBA"
            and layer.size == MOVIE_SIZE
            and layer.mode == "RGBA"
            and digest(overlay) == packet["overlay_sha256"],
            "Invalid molecular or overlay image.",
        )
        frame = Image.new("RGBA", MOVIE_SIZE, "white")
        frame.alpha_composite(source, ORIGIN_PX)
        frame.alpha_composite(layer)
    text = ImageDraw.Draw(frame)
    text.text((22, 22), "181L · Lysozyme and HED", font=ImageFont.load_default(28), fill=ink, anchor="lt")
    text.line((650, 46, 650, 524), fill="#d6e0e6", width=1)
    title = textwrap.fill(sample["phase"], width=33)
    text.multiline_text((661, 27), title, font=ImageFont.load_default(21), fill=ink, spacing=5)
    visible = sample["show_contacts"]
    status = (
        "Not evaluated"
        if sample["coverage"] == "unevaluated"
        else (
            "Evaluated · no candidates"
            if not sample["count"]
            else (f"Evaluated · {sample['count']} candidate" if visible else "Candidate display off")
        )
    )
    text.text((661, 96), status, font=ImageFont.load_default(18), fill=quiet)
    measurement = sample["measurement_angstrom"]
    if measurement is not None:
        text.text((661, 374), f"H-A distance   {measurement / 10:.3f} nm", font=ImageFont.load_default(19), fill=ink)
    anchor = sample["ligand_label_xyz"]
    at = project_label(anchor, observation["camera_world"], packet) if anchor is not None else None
    if at is not None:
        x, y = at
        tx, ty = min(x + 16, ORIGIN_PX[0] + RENDER_SIZE[0] - 106), max(y - 16, ORIGIN_PX[1] + 10)
        text.line((x, y, tx, ty), fill=orange, width=2)
        text.ellipse((x - 3, y - 3, x + 3, y + 3), fill=orange, outline="white")
        text.text(
            (tx, ty), "HED ligand", font=ImageFont.load_default(17), fill=ink, stroke_fill="white", stroke_width=1
        )
    text.line((22, 538, 1003, 538), fill="#d6e0e6", width=1)
    if "sequence_frames" in sample:
        timing = f"Frame {sample['index'] + 1:02d}/{sample['sequence_frames']}   ·   {sample['time_ms']:08.3f} ms"
    else:
        timing = f"Movie time {sample['time_ms']} ms"
    text.text(
        (22, 551),
        f"{timing}   ·   control structure {sample['structure']}",
        font=ImageFont.load_default(16),
        fill=quiet,
    )
    frame.save(output, format="PNG")
    return {
        "phase": title,
        "coverage": status,
        "measurement_angstrom": measurement,
        "ligand_anchor_px": None if at is None else list(at),
    }
