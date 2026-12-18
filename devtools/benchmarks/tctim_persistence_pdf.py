"""Check the synthetic TcTIM layout with PDFium at print resolution, without a GUI."""

import sys
from pathlib import Path

from devtools.benchmarks.tctim_persistence import SIZE, STEM, _check
from PySide6.QtCore import QCoreApplication, QSize
from PySide6.QtGui import QImage
from PySide6.QtPdf import QPdfDocument


def check(folder):
    doc = QPdfDocument(None)
    _check(doc.load(str(folder / f"{STEM}.pdf")) == QPdfDocument.Error.None_, "Unreadable PDF")
    _check(doc.pageCount() == 1 and doc.pagePointSize(0).toTuple() == (864, 576), "Wrong print size")
    text = doc.getAllText(0).text()
    for label in (
        "SYNTHETIC CONTACTS",
        "SOURCE 4",
        "SOURCE 9",
        "SOURCE 18",
        "SOURCE 25",
        "Observed",
        "Evaluated absent",
        "Unevaluated",
        "Excluded",
        "50.00%",
        "66.67%",
        "33.33% or 66.67%",
        "3.77% or 98.11%",
        "0.30",
        "0.31",
        "0.35",
        "Distance (nm)",
    ):
        _check(label in text, f"Missing PDF label {label}")
    image = doc.render(0, QSize(*SIZE)).convertToFormat(QImage.Format.Format_RGB888)

    def sample(x, y, color):
        _check(image.pixelColor(round(x * 2.5), round(y * 2.5)).name() == color, f"Wrong mark at {x}, {y}")

    for y, rate, low, high in ((561, 1 / 2, 1 / 3, 2 / 3), (692, 2 / 3, 2 / 53, 52 / 53)):
        sample(264 + 510 * rate, y, "#006d66")
        for endpoint in (low, high):
            sample(264 + 510 * endpoint, y, "#99411d")
    for y, distance in zip((549, 625, 701), (0.30, 0.31, 0.35), strict=True):
        sample(1032 + 316 * distance / 0.4, y, "#245284")


if __name__ == "__main__":
    app = QCoreApplication([])
    check(Path(sys.argv[1]))
    print("Verified one 12 × 8 inch page, selectable text, two rates, four scenario ticks and three distances")
