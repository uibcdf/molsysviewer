"""Portable PNG receipts for producer-owned observations and sibling sessions."""

import hashlib
import io
import json
from pathlib import Path

from depdigest import dep_digest

from .figure_observation import normalize_observation
from .png import SIGNATURE, chunks, text_chunk

PNG_KEY = "MolSysViewer evidence"
SCHEMA = "molsysviewer.figure-bundle@1"
PRECISE_SCHEMA = "molsysviewer.figure-bundle@2"


def session_hash(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def pixel_hash(image):
    return hashlib.sha256(image.convert("RGBA").tobytes()).hexdigest()


def _without_evidence(blob, description=None):
    """Keep original samples and colour metadata, omitting only replaced text."""
    keys = {PNG_KEY.encode("ascii")}
    if description is not None:
        keys.add(b"Description")
    yield SIGNATURE
    for tag, chunk in chunks(blob):
        if tag in (b"iTXt", b"tEXt", b"zTXt") and bytes(chunk[8:88]).partition(b"\x00")[0] in keys:
            continue
        yield chunk
        if tag == b"IHDR" and description is not None:
            yield text_chunk("Description", description)


def _png_hash(parts):
    digest = hashlib.sha256()
    for part in parts:
        digest.update(part)
    return digest.hexdigest()


@dep_digest("PIL")
def encode(source_png, output_png, session, spec, observation, description):
    from PIL import Image

    blob = Path(source_png).read_bytes()
    parts = list(_without_evidence(blob, description))
    with Image.open(io.BytesIO(blob)) as image:
        if image.format != "PNG":
            raise ValueError("Figure evidence requires a PNG.")
        image.load()
        # RGB16 is exposed as RGB8 by Pillow. Verify the complete encoded PNG
        # before inserting this receipt, including the original 16-bit IDAT.
        precise = blob[24] == 16
        record = {
            "schema": PRECISE_SCHEMA if precise else SCHEMA,
            "session": session.name,
            "session_sha256": session_hash(session),
            "size_px": list(image.size),
            "figure": spec,
            "observation": observation,
        }
        if precise:
            record["png_sha256"] = _png_hash(parts)
        else:
            record["rgba_sha256"] = pixel_hash(image)
    # Insert after signature and IHDR. Keep even large IDAT chunks as views.
    parts.insert(2, text_chunk(PNG_KEY, json.dumps(record, allow_nan=False, ensure_ascii=False)))
    with output_png.open("wb") as stream:
        stream.writelines(parts)


@dep_digest("PIL")
def read(png):
    from PIL import Image

    blob = png.read_bytes()
    with Image.open(io.BytesIO(blob)) as image:
        if image.format != "PNG" or PNG_KEY not in image.info:
            raise ValueError("Expected a PNG with embedded MolSysViewer evidence.")
        record = json.loads(image.info[PNG_KEY])
        if not isinstance(record, dict) or record.get("schema") not in (SCHEMA, PRECISE_SCHEMA):
            raise ValueError("Unknown MolSysViewer figure evidence schema.")
        if record["schema"] == PRECISE_SCHEMA:
            image.load()
            matches = blob[24] == 16 and _png_hash(_without_evidence(blob)) == record.get("png_sha256")
        else:
            matches = pixel_hash(image) == record.get("rgba_sha256")
        if list(image.size) != record.get("size_px") or not matches:
            raise ValueError("Figure pixels or dimensions have changed.")
    name = record.get("session")
    if not isinstance(name, str) or "/" in name or "\\" in name or ":" in name or Path(name).suffix != ".msv":
        raise ValueError("Figure session must name a sibling MSV.")
    session = png.with_name(name)
    if session.resolve().parent != png.resolve().parent or session_hash(session) != record.get("session_sha256"):
        raise ValueError("Session SHA-256 or location differs from the figure.")
    normalize_observation(record.get("observation"))
    return record
