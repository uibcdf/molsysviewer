"""Validate PNG framing without requiring the optional figure dependencies."""

import json
import math
import os
import struct
import tempfile
import zlib
from pathlib import Path

SIGNATURE = b"\x89PNG\r\n\x1a\n"
ILLUMINATION_KEY = "MolSysViewer illumination"


def chunks(blob):
    """Yield complete checked chunks, including lengths and CRCs, without copying."""
    if not blob.startswith(SIGNATURE):
        raise ValueError("Invalid PNG signature.")
    data = memoryview(blob)
    start = len(SIGNATURE)
    seen_data = False
    ended_data = False
    while start + 12 <= len(data):
        length, tag = struct.unpack_from(">I4s", data, start)
        end = start + length + 12
        if end > len(data) or zlib.crc32(data[start + 4 : end - 4]) != struct.unpack_from(">I", data, end - 4)[0]:
            raise ValueError("Truncated PNG or invalid chunk checksum.")
        if not tag.isalpha() or tag[:1].isupper() and tag not in (b"IHDR", b"PLTE", b"IDAT", b"IEND"):
            raise ValueError("Invalid or unknown critical PNG chunk.")
        if start == len(SIGNATURE):
            if tag != b"IHDR" or length != 13:
                raise ValueError("Invalid PNG header.")
        elif tag == b"IHDR":
            raise ValueError("Duplicate PNG header.")
        if tag == b"IDAT":
            if ended_data:
                raise ValueError("Nonconsecutive PNG image data.")
            seen_data = True
        elif seen_data:
            ended_data = True
        if tag == b"IEND":
            if length or not seen_data or end != len(data):
                raise ValueError("Invalid PNG end or missing image data.")
            yield tag, data[start:end]
            return
        yield tag, data[start:end]
        start = end
    raise ValueError("Incomplete PNG stream.")


def text_chunk(key, value):
    """Encode uncompressed UTF-8 iTXt, with empty language and translated keyword."""
    body = key.encode("latin-1") + bytes(5) + value.encode("utf-8")
    return struct.pack(">I", len(body)) + b"iTXt" + body + struct.pack(">I", zlib.crc32(b"iTXt" + body))


def _validate_canvas(blob, width, height, scale):
    """Check the non-interlaced, 8-bit RGB(A) stream emitted by a WebGL canvas."""
    stream = zlib.decompressobj()
    offset = 0
    for tag, chunk in chunks(blob):
        if tag == b"IHDR":
            w, h, bits, colour, compression, filtering, interlace = struct.unpack_from(">IIBBBBB", chunk, 8)
            if not w or not h or bits != 8 or colour not in (2, 6) or compression or filtering or interlace:
                raise ValueError("Unexpected canvas PNG layout.")
            if width is not None and height is not None:
                # Match Math.round on positive sizes in ViewportImageRenderer.
                expected = tuple(max(1, math.floor(n * scale + 0.5)) for n in (width, height))
                if (w, h) != expected:
                    raise ValueError(f"PNG dimensions {w}x{h} differ from {expected[0]}x{expected[1]}.")
            stride = 1 + w * (4 if colour == 6 else 3)
            size = stride * h
        elif (
            tag in (b"iTXt", b"tEXt", b"zTXt") and bytes(chunk[8:88]).partition(b"\x00")[0] == ILLUMINATION_KEY.encode()
        ):
            raise ValueError("Unexpected illumination metadata in a raw canvas PNG.")
        elif tag == b"IDAT":
            data = chunk[8:-4]
            while data:
                # Check the full stream in bounded blocks, including the filter
                # byte on every row, without allocating a second decoded canvas.
                block = stream.decompress(data, min(1 << 20, size - offset + 1))
                if (
                    stream.unused_data
                    or len(block) + offset > size
                    or any(n > 4 for n in block[-offset % stride :: stride])
                ):
                    raise ValueError("Invalid PNG image data.")
                offset += len(block)
                data = stream.unconsumed_tail
        elif tag == b"IEND" and (not stream.eof or offset != size):
            raise ValueError("Incomplete PNG image data.")


def write_canvas_png(filename, blob, width, height, scale, *, illumination=None):
    """Validate before staging and publish only a completely written PNG."""
    try:
        _validate_canvas(blob, width, height, scale)
    except zlib.error as error:
        raise ValueError("Invalid PNG compressed data.") from error
    destination = Path(filename)
    with tempfile.TemporaryDirectory(dir=destination.parent, prefix=".msv-png-") as scratch:
        temporary = Path(scratch) / "image.png"
        if illumination is None:
            temporary.write_bytes(blob)
        else:
            # Insert the receipt after the validated signature and IHDR. Preserve all image samples.
            header = len(SIGNATURE) + 12 + 13
            record = text_chunk(ILLUMINATION_KEY, json.dumps(illumination, allow_nan=False, sort_keys=True))
            with temporary.open("wb") as stream:
                stream.writelines((blob[:header], record, memoryview(blob)[header:]))
        os.replace(temporary, destination)
