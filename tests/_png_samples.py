"""Small deterministic PNGs for exercising the actual file boundaries."""

import base64
import struct
import zlib


def chunk(tag, body):
    return struct.pack(">I", len(body)) + tag + body + struct.pack(">I", zlib.crc32(tag + body))


def rgb_png(width=1, height=1, *, bits=8, red=0, raw=None):
    header = struct.pack(">IIBBBBB", width, height, bits, 2, 0, 0, 0)
    pixel = struct.pack(">HHH" if bits == 16 else ">BBB", red, 52, 86)
    if raw is None:
        raw = (b"\x00" + pixel * width) * height
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")


def png_uri(*args, **kwargs):
    return "data:image/png;base64," + base64.b64encode(rgb_png(*args, **kwargs)).decode()
