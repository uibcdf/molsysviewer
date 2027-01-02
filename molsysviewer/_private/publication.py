"""Compose prepared publication layers without reading or changing a live scene."""

from __future__ import annotations

import base64
import json
import math
import os
import re
import subprocess
import xml.etree.ElementTree as ET
from dataclasses import asdict, dataclass, field
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from shutil import which
from typing import TYPE_CHECKING

from depdigest import dep_digest

if TYPE_CHECKING:
    from ..figures import PublicationSpec

MAX_ASSET_BYTES = 16 * 1024 * 1024
_MAX_CACHED_SVG_BYTES = 2 * 1024 * 1024
_PNG = b"\x89PNG\r\n\x1a\n"
_SVG = "http://www.w3.org/2000/svg"
_PAPER = {"white": "#ffffff", "dark": "#101827", "transparent": None}
_VECTOR_TAGS = frozenset("svg g title desc rect circle ellipse line polyline polygon path text tspan".split())
_VECTOR_ATTRIBUTES = frozenset(
    (
        "viewBox width height x y x1 y1 x2 y2 rx ry cx cy r dx dy d points transform "
        "fill fill-opacity fill-rule stroke stroke-opacity stroke-width stroke-linecap stroke-linejoin "
        "stroke-dasharray opacity font-family font-size font-weight font-style text-anchor dominant-baseline id"
    ).split()
)
_COLOUR = re.compile(r"(?:[A-Za-z]+|#[0-9a-fA-F]{3,8}|rgba?\([\d.,% ]+\))")
_ID = re.compile(r"[A-Za-z_][\w.-]{0,100}", re.ASCII)


def _check_size(width, height):
    if min(width, height) < 1 or max(width, height) > 8192 or width * height > 24_000_000:
        raise ValueError("Choose a smaller image or a lower print resolution (up to 8192 px and 24 megapixels).")


def _rounded(value):
    return math.floor(value + 0.5)


def _layout(spec, scene, plot):
    width = _rounded(spec.width_mm * spec.ppi / 25.4)
    margin = _rounded(width * 0.03)
    inner = width - 2 * margin
    scene_ratio = scene[0] / scene[1]
    scene_rect = (margin, margin, inner, _rounded(inner / scene_ratio))
    plot_rect = None
    if plot is not None:
        plot_ratio = plot[0] / plot[1]
        if spec.layout == "side-by-side":
            scene_width = _rounded((inner - margin) * scene_ratio / (scene_ratio + plot_ratio))
            plot_width = inner - margin - scene_width
            scene_rect = (margin, margin, scene_width, _rounded(scene_width / scene_ratio))
            plot_rect = (2 * margin + scene_width, margin, plot_width, _rounded(plot_width / plot_ratio))
        else:
            plot_rect = (margin, 2 * margin + scene_rect[3], inner, _rounded(inner / plot_ratio))
    for rect in (scene_rect, plot_rect):
        if rect is not None:
            _check_size(*rect[2:])
    height = max(scene_rect[1] + scene_rect[3], plot_rect[1] + plot_rect[3] if plot_rect else 0) + margin
    _check_size(width, height)
    return (width, height), scene_rect, plot_rect


def _read_asset(value):
    if isinstance(value, bytes):
        data = value
    else:
        with Path(value).open("rb") as stream:
            data = stream.read(MAX_ASSET_BYTES + 1)
    if not data or len(data) > MAX_ASSET_BYTES:
        raise ValueError("A publication asset must contain at most 16 MiB.")
    return data


@dep_digest("PIL")
def _read_png(data):
    from PIL import Image

    if not data.startswith(_PNG) or data[12:16] != b"IHDR" or len(data) < 25:
        raise ValueError("Choose a PNG image.")
    if data[24] > 8:
        raise ValueError("Choose a display-ready PNG with up to 8 bits per channel.")
    _check_size(int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big"))
    try:
        with Image.open(BytesIO(data), formats=("PNG",)) as image:
            if image.n_frames != 1:
                raise ValueError("Choose a single-image PNG.")
            rgba = image.convert("RGBA")
            rgba.info.clear()
            return rgba
    except OSError as exc:
        raise ValueError("The PNG image is incomplete or invalid.") from exc


def _vector(data):
    try:
        text = data.decode("utf-8")
        if "<!DOCTYPE" in text or "<!ENTITY" in text:
            raise ValueError("SVG document types and external entities are unsupported.")
        root = ET.fromstring(text)
        if root.tag != f"{{{_SVG}}}svg":
            raise ValueError("Choose a static SVG layer.")
        x, y, width, height = map(float, re.split(r"[\s,]+", root.attrib["viewBox"].strip()))
        if not all(math.isfinite(v) and abs(v) <= 32768 for v in (x, y, width, height)):
            raise ValueError("SVG layer coordinates are outside the supported range.")
        _check_size(width, height)
    except (ET.ParseError, KeyError, UnicodeError) as exc:
        raise ValueError("Choose a static UTF-8 SVG with a viewBox.") from exc
    ids = set()
    stack = [(root, 0)]
    count = 0
    while stack:
        node, depth = stack.pop()
        count += 1
        if count > 20_000 or depth > 64 or not node.tag.startswith(f"{{{_SVG}}}"):
            raise ValueError("The SVG layer contains too many nested elements or an unsupported namespace.")
        stack.extend((child, depth + 1) for child in node)
        node.tag = node.tag.removeprefix(f"{{{_SVG}}}")
        if node.tag not in _VECTOR_TAGS or (node.tag == "svg" and node is not root):
            raise ValueError(f"Unsupported SVG layer element: {node.tag}.")
        for key, value in node.attrib.items():
            if key not in _VECTOR_ATTRIBUTES or (key in {"fill", "stroke"} and _COLOUR.fullmatch(value) is None):
                raise ValueError(f"Unsupported SVG layer attribute: {key}.")
        if (identifier := node.get("id")) is not None:
            if not _ID.fullmatch(identifier) or identifier in ids:
                raise ValueError("SVG layer IDs must be unique simple names.")
            ids.add(identifier)
    return root, (width, height)


@dataclass(frozen=True)
class _Layer:
    data: bytes
    size: tuple[int | float, int | float]
    vector: bool = False

    @classmethod
    def read(cls, source, *, molecular=False):
        data = _read_asset(source)
        if molecular or data.startswith(_PNG):
            with _read_png(data) as image:
                return cls(data, image.size)
        _, size = _vector(data)
        return cls(data, size, True)


@dataclass(frozen=True)
class PublicationProof:
    """Validated, immutable layers and their resolved print layout."""

    _spec: PublicationSpec
    _molecular: _Layer
    _annotations: _Layer | None
    _plot: _Layer | None
    size_px: tuple[int, int]
    _scene_rect: tuple[int, int, int, int]
    _plot_rect: tuple[int, int, int, int] | None
    _panel_record: bytes | None = None
    _svg_cache: bytes | None = field(default=None, init=False, repr=False, compare=False)

    def info(self):
        """Return the versioned recipe, source hashes and resolved pixel rectangles."""
        if self._panel_record is not None:
            return json.loads(self._panel_record)
        return {
            "schema": "molsysviewer.publication-proof@1",
            "recipe": asdict(self._spec),
            "size_px": list(self.size_px),
            "scene_rect_px": list(self._scene_rect),
            "plot_rect_px": list(self._plot_rect) if self._plot_rect else None,
            "inputs": {
                name: {"sha256": sha256(layer.data).hexdigest(), "format": "svg" if layer.vector else "png"}
                for name, layer in (
                    ("molecular", self._molecular),
                    ("annotations", self._annotations),
                    ("plot", self._plot),
                )
                if layer is not None
            },
        }

    def _placements(self):
        yield "molecular", self._molecular, self._scene_rect
        if self._annotations is not None:
            yield "annotations", self._annotations, self._scene_rect
        if self._plot is not None:
            yield "plot", self._plot, self._plot_rect

    def _svg(self):
        if self._svg_cache is not None:
            return self._svg_cache
        width, height = self.size_px
        width_mm = self._spec.width_mm
        svg = ET.Element(
            "svg",
            {
                "xmlns": _SVG,
                "width": f"{width_mm:g}mm",
                "height": f"{height / width * width_mm:.10g}mm",
                "viewBox": f"0 0 {width} {height}",
            },
        )
        if paper := _PAPER[self._spec.paper]:
            ET.SubElement(svg, "rect", width=str(width), height=str(height), fill=paper)
        for name, layer, rect in self._placements():
            position = dict(zip(("x", "y", "width", "height"), map(str, rect), strict=True))
            if not layer.vector:
                with _read_png(layer.data) as image:
                    data = _save_png(image)
                ET.SubElement(
                    svg,
                    "image",
                    {
                        **position,
                        "preserveAspectRatio": "none",
                        "href": "data:image/png;base64," + base64.b64encode(data).decode("ascii"),
                    },
                )
                continue
            clip = ET.SubElement(svg, "clipPath", id=f"clip-{name}")
            ET.SubElement(clip, "rect", position)
            group = ET.SubElement(svg, "g", {"clip-path": f"url(#clip-{name})"})
            nested, _ = _vector(layer.data)
            for node in nested.iter():
                if (identifier := node.get("id")) is not None:
                    node.set("id", f"layer-{name}-{identifier}")
            nested.attrib.update(position, preserveAspectRatio="none")
            group.append(nested)
        data = ET.tostring(svg, encoding="utf-8", xml_declaration=True)
        # The proof owns immutable inputs. Reuse the same sanitized image and
        # plot across formats, keeping large or raster-only proofs uncached.
        if len(data) <= _MAX_CACHED_SVG_BYTES and any(layer.vector for _, layer, _ in self._placements()):
            object.__setattr__(self, "_svg_cache", data)
        return data

    def render(self, format="png", *, preview=False):
        """Return PNG, SVG or PDF bytes. A screen preview is a reduced PNG."""
        if format not in ("png", "svg", "pdf") or (preview and format != "png"):
            raise ValueError("Choose PNG, SVG or PDF. Preview is only available as PNG.")
        if format == "svg":
            return self._svg()
        if format == "pdf":
            return _render_vector(self._svg(), ["-f", "pdf"])
        if self._panel_record is not None and not preview:
            return self._molecular.data
        scale = min(1, 1000 / max(self.size_px)) if preview else 1
        size = tuple(max(1, _rounded(n * scale)) for n in self.size_px)
        if any(layer.vector for _, layer, _ in self._placements()):
            data = _render_vector(self._svg(), ["-w", str(size[0]), "-h", str(size[1])])
            with _read_png(data) as image:
                if image.size != size:
                    raise ValueError("The vector renderer returned an unexpected pixel grid.")
                return _save_png(image, None if preview else self._spec.ppi)
        return self._render_raster(size, scale, preview)

    @dep_digest("PIL")
    def _render_raster(self, size, scale, preview):
        from PIL import Image

        with Image.new("RGBA", size, _PAPER[self._spec.paper] or (0, 0, 0, 0)) as image:
            for _, layer, (x, y, w, h) in self._placements():
                left, top = _rounded(x * scale), _rounded(y * scale)
                target_size = (max(1, _rounded((x + w) * scale) - left), max(1, _rounded((y + h) * scale) - top))
                with _read_png(layer.data) as asset, asset.resize(target_size, Image.Resampling.LANCZOS) as resized:
                    image.alpha_composite(resized, (left, top))
            return _save_png(image, None if preview else self._spec.ppi)


def _save_png(image, ppi=None):
    out = BytesIO()
    image.save(out, format="PNG", **({"dpi": (ppi, ppi)} if ppi is not None else {}))
    return out.getvalue()


@dep_digest("rsvg-convert")
def _render_vector(svg, options):
    executable = which("rsvg-convert")
    result = subprocess.run(
        [executable, *options],
        input=svg,
        capture_output=True,
        timeout=30,
        check=False,
        env={**os.environ, "SOURCE_DATE_EPOCH": "0"},
    )
    if result.returncode:
        raise ValueError(
            "librsvg could not render the publication proof: " + result.stderr.decode(errors="replace")[:480]
        )
    return result.stdout


@dep_digest("PIL")
def compose(spec, molecular_png, annotations, plot):
    molecular = _Layer.read(molecular_png, molecular=True)
    notes = _Layer.read(annotations) if annotations is not None else None
    data_plot = _Layer.read(plot) if plot is not None else None
    if (data_plot is None) != (spec.layout == "scene"):
        raise ValueError("Choose a plot for a two-panel layout, or choose the molecular image layout without a plot.")
    if notes:
        aligned = (
            math.isclose(notes.size[0] / notes.size[1], molecular.size[0] / molecular.size[1], rel_tol=1e-9)
            if notes.vector
            else notes.size == molecular.size
        )
        if not aligned:
            raise ValueError("The annotation layer must align with the dimensions of the molecular PNG.")
    return PublicationProof(
        spec, molecular, notes, data_plot, *_layout(spec, molecular.size, data_plot.size if data_plot else None)
    )
