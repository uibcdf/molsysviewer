"""Read the fixed TcTIM print proof with Qt PDF (PDFium), independently of librsvg."""

from pathlib import Path

from PIL import Image, ImageChops
from PySide6.QtCore import QCoreApplication, QSize
from PySide6.QtGui import QImage
from PySide6.QtPdf import QPdfDocument

from molsysviewer import read_figure_evidence


def _cell(data, sample):
    if sample["status"] == "no-contact":
        return "Beyond 8 Å"
    if sample["status"] == "omitted":
        return "Omitted"
    row = data["scalar"]["rows"][sample["scalar_row"]]
    return f"{row['distance']:.3f} {sample['nearest']}"


def check_print(png):
    """Require the physical page, selectable text, plot marks and unscaled molecular image."""
    record = read_figure_evidence(png)
    data = record["observation"]
    doc = QPdfDocument(None)
    if doc.load(str(png.with_suffix(".pdf"))) != QPdfDocument.Error.None_ or doc.pageCount() != 1:
        raise ValueError("Expected one PDF page")
    page = doc.pagePointSize(0)
    if (page.width(), page.height()) != (1152, 540) or record["size_px"] != [4800, 2250]:
        raise ValueError("Expected a 16 × 7.5 inch sheet at 300 pixels per inch")
    lines = doc.getAllText(0).text().splitlines()
    for label in ("TcTIM dimer interface", "PDB 1TCD / Frame 0", "Chain A / Distance (Å)", "Chain B / Distance (Å)"):
        if label not in lines:
            raise ValueError(f"Missing PDF label {label}")
    samples = data["samples"]
    rows = [f"{a['site']} {_cell(data, a)} {_cell(data, b)}" for a, b in zip(samples[::2], samples[1::2], strict=True)]
    if len(rows) != 35 or lines[9:44] != rows:
        raise ValueError("PDF text differs from the residue table")

    raster = doc.render(0, QSize(4800, 2250)).convertToFormat(QImage.Format.Format_RGB888)
    proof = Image.frombytes("RGB", (4800, 2250), raster.constBits())
    box = (64, 218, 2464, 2018)
    with Image.open(png) as sheet:
        if ImageChops.difference(proof.crop(box), sheet.crop(box).convert("RGB")).getbbox():
            raise ValueError("Printed molecular pixels changed")
        for sample in samples:
            if sample["status"] == "shown":
                point = (sample["x"], sample["y"])
                if proof.getpixel(point) != sheet.getpixel(point)[:3]:
                    raise ValueError(f"Wrong printed marker at {point}")
    print("PDFium recovered 35 rows, all marker colours and the 2400 × 1800 molecular raster at 300 ppi")


if __name__ == "__main__":
    import sys

    app = QCoreApplication([])
    check_print(Path(sys.argv[1]))
