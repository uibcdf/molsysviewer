"""Print geometry and scalar keys for named molecular panels."""

import math

from depdigest import dep_digest

from .publication import _PAPER, _check_size, _rounded


def _rgb(colour):
    return colour >> 16, (colour >> 8) & 255, colour & 255


def _luminance(colour):
    def linear(component):
        v = component / 255
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4

    r, g, b = map(linear, _rgb(colour))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def low_contrast(colours):
    """Flag assigned sRGBs below 3:1 against reference backgrounds before 3D lighting."""
    samples = [(rgb, _luminance(rgb) + 0.05) for rgb in sorted(set(colours))]
    result = {}
    for paper, background in (("white", 0xFFFFFF), ("dark", 0x101010)):
        base = _luminance(background) + 0.05
        result[paper] = [rgb for rgb, y in samples if max(y, base) / min(y, base) < 3]
    return result


@dep_digest("PIL")
def _font(size, *, bold=False):
    from PIL import ImageFont

    try:
        return ImageFont.truetype("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf", size)
    except OSError:
        try:
            return ImageFont.load_default(size=size)
        except TypeError as error:
            raise ValueError("Install DejaVu Sans or Pillow 10.1 or later for print-size labels.") from error


def _label(draw, rect, text, font, ink, *, align="left"):
    x, y, w, h = rect
    if not text.isprintable() or len(text) > w:
        raise ValueError(f"Choose a shorter, single-line panel label. {text[:60]!r}")
    missing = bytes(font.getmask("\uffff"))
    if any(bytes(font.getmask(char)) == missing for char in set(text) if char != " "):
        raise ValueError(f"Choose a supported panel label or install DejaVu Sans. {text!r}")
    left, top, right, bottom = draw.textbbox((0, 0), text, font=font)
    width, height = right - left, bottom - top
    if width > w or height > h:
        raise ValueError(f"Increase the paper size or shorten the panel label. {text!r}")
    offset = {"left": 0, "center": (w - width) // 2, "right": w - width}[align]
    draw.text((x + offset - left, y + (h - height) // 2 - top), text, font=font, fill=ink)
    return width


def _key(draw, rect, legend, font, ink, paper):
    x, y, w, h = rect
    draw.rectangle((x, y, x + w - 1, y + h - 1), fill=paper)
    pad = h // 10
    x, w = x + pad, w - pad * 2
    unit = legend["unit"]
    name = legend["name"] + (f" ({unit})" if unit != "dimensionless" else "")
    row = h * 2 // 5
    count = f"Missing {legend['missing']}/{legend['total']}"
    swatch = row // 2
    length = _label(draw, (x, y, w, row), count, font, ink, align="right")
    sx, sy = x + w - length - pad - swatch, y + (row - swatch) // 2
    draw.rectangle((sx, sy, sx + swatch, sy + swatch), fill=_rgb(legend["missing_color"]), outline=ink)
    _label(draw, (x, y, sx - x - pad, row), name, font, ink)
    lo, hi = legend["value_range"]
    palette = legend["palette"]
    # Use the scalar layer's nearest palette entry. A constant field uses entry zero.
    for i in range(w):
        index = 0 if hi == lo else round(i / (w - 1) * (len(palette) - 1))
        draw.line((x + i, y + row, x + i, y + h - row - 1), fill=_rgb(palette[index]))
    draw.rectangle((x - 1, y + row - 1, x + w, y + h - row), outline=ink)
    if lo == hi:
        _label(draw, (x, y + h - row, w, row), f"{lo:g}", font, ink, align="center")
    else:
        bounds = [f"{v:g}" for v in (lo, hi)]
        if bounds[0] == bounds[1]:
            bounds = [str(v) for v in (lo, hi)]
        for i, text in enumerate(bounds):
            _label(
                draw,
                (x + i * (w // 2 + pad), y + h - row, w // 2 - pad, row),
                text,
                font,
                ink,
                align="right" if i else "left",
            )


@dep_digest("PIL")
def prepare_grid(spec, panels, height_mm, margin_mm, legends):
    """Lay out and paint every text label before starting a renderer."""
    from PIL import Image, ImageDraw

    if len(panels) == 4 and spec.layout != "scene":
        raise ValueError("Use the default layout for four panels in a two-by-two grid.")
    columns = 1 if spec.layout == "stacked" else 2
    rows = len(panels) // columns
    p = spec.ppi / 25.4
    width, gap, heading = map(_rounded, (spec.width_mm * p, margin_mm * p, 8 * p))
    key = _rounded(14 * p) if any(panel["legend"] for panel in panels) else 0
    shared = key if legends == "shared" else 0
    panel_w = (width - (columns + 1) * gap) // columns
    occupied = (rows + 1) * gap + rows * (heading + key - shared) + shared
    height = occupied + rows * _rounded(0.78 * panel_w) if height_mm is None else _rounded(height_mm * p)
    _check_size(width, height)
    panel_h = (height - occupied) // rows
    if min(panel_w, panel_h) < math.ceil(15 * p):
        raise ValueError("Increase the paper size or reduce the margins to leave at least 15 mm for each scene.")

    ink, paper = ("#ffffff", _PAPER["dark"]) if spec.paper == "dark" else (_PAPER["dark"], "#ffffff")
    image = Image.new("RGBA", (width, height), _PAPER[spec.paper] or (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    title_font = _font(_rounded(10 * spec.ppi / 72), bold=True)
    key_font = _font(_rounded(8 * spec.ppi / 72))
    for i, panel in enumerate(panels):
        row, column = divmod(i, columns)
        x = gap + column * (panel_w + gap)
        y = gap + row * (heading + panel_h + key - shared + gap)
        draw.rectangle((x, y, x + panel_w - 1, y + heading - 1), fill=paper)
        draw.rectangle((x, y, x + heading - 1, y + heading - 1), fill=ink)
        _label(draw, (x, y, heading, heading), panel["letter"], title_font, paper, align="center")
        pad = heading // 4
        _label(draw, (x + heading + pad, y, panel_w - heading - 2 * pad, heading), panel["title"], title_font, ink)
        panel["header_rect_px"] = (x, y, panel_w, heading)
        panel["scene_rect_px"] = (x, y + heading, panel_w, panel_h)
        if panel["legend"] is not None and not shared:
            rect = (x, y + heading + panel_h, panel_w, key)
            _key(draw, rect, panel["legend"], key_font, ink, paper)
            panel["legend_rect_px"] = rect
    if shared:
        rect = (gap, height - gap - key, width - 2 * gap, key)
        merged = dict(panels[0]["legend"])
        for field in ("missing", "total"):
            merged[field] = sum(panel["legend"][field] for panel in panels)
        _key(draw, rect, merged, key_font, ink, paper)
        for panel in panels:
            panel["legend_rect_px"] = rect
    return image
