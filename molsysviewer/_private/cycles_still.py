"""Validate a completed Cycles image before presenting it in a live view."""

import base64
import math
import zlib
from hashlib import sha256
from pathlib import Path

from .png import _validate_canvas

_MAX_PREVIEW_BYTES = 8 * 1024 * 1024
_SCHEMA_DEVICES = {"molsysviewer.cycles-cpu-still@1": "CPU", "molsysviewer.cycles-gpu-still@1": "GPU"}


def _text(value):
    return isinstance(value, str) and 0 < len(value.strip()) <= 160


def studio_cycles_still(filename, observation):
    """Build a transient presentation from the producer's PNG and receipt."""
    if not isinstance(observation, dict):
        raise ValueError("A Cycles still requires a producer receipt.")
    schema = observation.get("schema")
    device = observation.get("device")
    size = observation.get("size_px")
    matrix = observation.get("camera_world")
    camera = observation.get("camera")
    if (
        not isinstance(schema, str)
        or schema not in _SCHEMA_DEVICES
        or device != _SCHEMA_DEVICES[schema]
        or observation.get("engine") != "CYCLES"
        or not isinstance(size, (tuple, list))
        or len(size) != 2
        or any(type(value) is not int or not 1 <= value <= 4096 for value in size)
        or not _text(camera)
        or not isinstance(matrix, (tuple, list))
        or len(matrix) != 4
        or any(
            not isinstance(row, (tuple, list))
            or len(row) != 4
            or any(
                type(value) not in (int, float) or not -1e12 <= value <= 1e12 or not math.isfinite(value)
                for value in row
            )
            for row in matrix
        )
        or list(matrix[3]) != [0, 0, 0, 1]
    ):
        raise ValueError("Invalid Cycles device, image size or camera receipt.")
    name = "CPU"
    if device == "GPU":
        gpu = observation.get("gpu")
        physical = gpu.get("physical") if isinstance(gpu, dict) else None
        if not isinstance(physical, dict) or gpu.get("backend") != "OPTIX" or not _text(physical.get("name")):
            raise ValueError("The Cycles GPU receipt must identify the OptiX device.")
        name = f"OptiX · {physical['name']}"
    source = observation.get("source")
    structure = source.get("source_frame") if isinstance(source, dict) else None
    if structure is not None and (type(structure) is not int or not 0 <= structure <= 2**53 - 1):
        raise ValueError("Invalid Cycles source structure index.")
    source_name = source.get("pdb_id") if isinstance(source, dict) else None
    if source_name is not None and not _text(source_name):
        raise ValueError("Invalid Cycles source identity.")

    with Path(filename).open("rb") as image:
        blob = image.read(_MAX_PREVIEW_BYTES + 1)
    if len(blob) > _MAX_PREVIEW_BYTES:
        raise ValueError("Use a Cycles preview PNG no larger than 8 MiB.")
    fingerprint = sha256(blob).hexdigest()
    if fingerprint != observation.get("png_sha256"):
        raise ValueError("The Cycles PNG does not match its producer receipt.")
    try:
        _validate_canvas(blob, *size, 1)
    except (ValueError, zlib.error) as error:
        raise ValueError("The Cycles preview must be a complete 8-bit RGB or RGBA PNG.") from error
    return {
        "image_data_uri": "data:image/png;base64," + base64.b64encode(blob).decode("ascii"),
        "image_sha256": fingerprint,
        "size_px": list(size),
        "camera": camera,
        "camera_world": [list(row) for row in matrix],
        "device": name,
        "source": source_name,
        "source_frame": structure,
    }
