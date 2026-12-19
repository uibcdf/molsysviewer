"""Check 181L print pages with PDFium, without librsvg, Mol* or a display."""

import io
import json
import sys
from pathlib import Path

from devtools.benchmarks.rendering_181l import digest
from devtools.benchmarks.rendering_181l_panels import _check
from devtools.benchmarks.rendering_181l_vector import DENSITIES, _proof_paths, embedded
from PIL import Image, ImageChops, ImageDraw
from PySide6.QtCore import QCoreApplication, QSize
from PySide6.QtGui import QImage
from PySide6.QtPdf import QPdfDocument

from molsysviewer import read_figure_evidence


def _mask(native, labels, scale):
    """Exclude only vector ink and a narrow antialias margin from the pixel comparison."""
    cover = Image.new("L", native.size)
    pen = ImageDraw.Draw(cover)
    alpha = native.getchannel("A")
    for bounds in ((24, 24, 210, 64), (182, 126, 288, 154), (622, 144, 728, 172), (622, 331, 728, 379)):
        x, y, xx, yy = [n * scale for n in bounds]
        _check(alpha.crop((x, y, xx, yy)).getextrema() == (0, 0), "Caption covers existing ink or molecular pixels")
        pen.rectangle((x - 1, y - 1, xx + 1, yy + 1), fill=255)
    for label in labels:
        x, y = (round(n * scale) for n in label["anchor"])
        end, line = (n * scale for n in label["end"])
        bend = end - 18 * scale if x < end else end + 18 * scale
        points = [(x, y), (bend, line), (end, line)]
        if "via" in label:
            _check(
                label["text"] == "Asp10 O" and label["via"] == [[bend / scale, label["anchor"][1]]],
                "Unexpected oxygen leader",
            )
            points.insert(1, (bend, y))
            clearance = Image.new("L", native.size)
            ImageDraw.Draw(clearance).line(points, fill=255, width=7 * scale, joint="curve")
            _check(alpha.histogram(mask=clearance)[0] == clearance.histogram()[255], "Leader crosses molecular ink")
        pen.line(points, fill=255, width=7 * scale, joint="curve")
        # ImageDraw uses a flat end. The SVG has a round cap with a 2-unit radius.
        cap = 2 * scale + 1
        pen.ellipse((end - cap, line - cap, end + cap, line + cap), fill=255)
        radius = 6 * scale
        pen.ellipse((x - radius, y - radius, x + radius, y + radius), fill=255)
    return cover


def _compare(native, result, cover):
    diff = ImageChops.difference(native.getchannel("A"), result.getchannel("A"))
    diff.paste(0, mask=cover)
    _check(diff.getbbox() is None, "Molecular alpha changed outside the annotations")
    errors = []
    for paper in ("#ffffff", "#101824"):

        def over(im, background=paper):
            page = Image.new("RGB", im.size, background)
            page.paste(im, mask=im.getchannel("A"))
            return page

        difference = ImageChops.difference(over(native), over(result))
        difference.paste((0, 0, 0), mask=cover)
        maximum = max(high for _, high in difference.getextrema())
        _check(maximum <= 1, f"Changed molecular colour over {paper} by {maximum} levels")
        errors.append(maximum)
    return errors


def proof(folder, ppi):
    image, svg, pdf = _proof_paths(folder, ppi)
    data = read_figure_evidence(image)["observation"]
    _check(data["pdf_sha256"] == digest(pdf), "Wrong PDF companion")
    doc = QPdfDocument(None)
    _check(doc.load(str(pdf)) == QPdfDocument.Error.None_ and doc.pageCount() == 1, "Expected one PDF page")
    page = doc.pagePointSize(0)
    _check((page.width(), page.height()) == (1170, 486), "Unexpected physical page")
    lines = doc.getAllText(0).text().splitlines()
    body = ["Channel 1 wall", "Asp10 O", "projected", "Mouth 1", "Mouth 2"]
    _check(
        lines == ["A 181L overview OpenCASTp · 53 lining atoms", *body, "B Channel detail Mouths 1 and 2", *body],
        "Missing or duplicate selectable labels",
    )
    size = tuple(round(points * ppi / 72) for points in (page.width(), page.height()))
    raster = doc.render(0, QSize(*size)).convertToFormat(QImage.Format.Format_RGBA8888)
    recovered = Image.frombytes("RGBA", size, raster.constBits())
    del raster
    results = []
    with Image.open(image) as sheet:
        _check(sheet.size == size and sheet.mode == "RGBA", "Wrong print density or format")
        scale = ppi // 100
        for i, (panel, blob) in enumerate(zip(data["panels"], embedded(svg.read_bytes()), strict=True)):
            x, y, w, h = panel["bounds"]
            _check((x, y, w, h) == (825 * scale * i, 75 * scale, 8 * ppi, 6 * ppi), "Wrong crop")
            with Image.open(io.BytesIO(blob)) as native:
                _check(native.size == (w, h) and native.mode == "RGBA", "Resampled or flattened panel")
                mask = _mask(native, panel["labels"], scale)
                alpha = native.getchannel("A")
                alpha.paste(0, mask=mask)
                translucent = sum(alpha.histogram()[1:255])
                _check(translucent > 100000, "Missing translucent wall")
                result = dict(id=panel["id"], ppi=ppi, translucent=translucent)
                for key, reader in (("png", sheet), ("pdf", recovered)):
                    crop = reader.crop((x, y, x + w, y + h))
                    for label in panel["labels"]:
                        point = tuple(round(n * scale) for n in label["anchor"])
                        _check(
                            bytes(crop.getpixel(point)) == bytes.fromhex(label["color"][1:] + "ff"), "Misplaced anchor"
                        )
                    result[key] = _compare(native, crop, mask)
                results.append(result)
                print(json.dumps(result), flush=True)
    return results


if __name__ == "__main__":
    app = QCoreApplication([])
    for density in DENSITIES:
        proof(Path(sys.argv[1]), density)
