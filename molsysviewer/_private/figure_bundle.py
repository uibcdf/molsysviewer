"""Portable PNG receipts for producer-owned observations and sibling sessions."""

import hashlib
import json
from pathlib import Path

from .figure_observation import normalize_observation

PNG_KEY = "MolSysViewer evidence"
SCHEMA = "molsysviewer.figure-bundle@1"


def session_hash(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def pixel_hash(image):
    return hashlib.sha256(image.convert("RGBA").tobytes()).hexdigest()


def encode(source_png, output_png, session, spec, observation, description):
    from PIL import Image, PngImagePlugin

    with Image.open(source_png) as image:
        if image.format != "PNG":
            raise ValueError("Figure evidence requires a PNG.")
        record = {
            "schema": SCHEMA,
            "session": session.name,
            "session_sha256": session_hash(session),
            "rgba_sha256": pixel_hash(image),
            "size_px": list(image.size),
            "figure": spec,
            "observation": observation,
        }
        metadata = PngImagePlugin.PngInfo()
        for key, value in image.text.items():
            if key != PNG_KEY and (key != "Description" or description is None):
                metadata.add_itxt(key, value)
        if description is not None:
            metadata.add_itxt("Description", description)
        metadata.add_itxt(PNG_KEY, json.dumps(record, allow_nan=False, ensure_ascii=False))
        image.save(output_png, pnginfo=metadata)


def read(png):
    from PIL import Image

    with Image.open(png) as image:
        if image.format != "PNG" or PNG_KEY not in image.info:
            raise ValueError("Expected a PNG with embedded MolSysViewer evidence.")
        record = json.loads(image.info[PNG_KEY])
        if not isinstance(record, dict) or record.get("schema") != SCHEMA:
            raise ValueError("Unknown MolSysViewer figure evidence schema.")
        if list(image.size) != record.get("size_px") or pixel_hash(image) != record.get("rgba_sha256"):
            raise ValueError("Figure pixels or dimensions have changed.")
    name = record.get("session")
    if not isinstance(name, str) or "/" in name or "\\" in name or ":" in name or Path(name).suffix != ".msv":
        raise ValueError("Figure session must name a sibling MSV.")
    session = png.with_name(name)
    if session.resolve().parent != png.resolve().parent or session_hash(session) != record.get("session_sha256"):
        raise ValueError("Session SHA-256 or location differs from the figure.")
    normalize_observation(record.get("observation"))
    return record
