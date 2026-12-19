"""Recover matched 181L illustration proofs without a GPU or a physical display."""

import importlib.util
import json
import os
import subprocess
import sys
from copy import deepcopy
from pathlib import Path

import pytest
from devtools.benchmarks import rendering_181l_illustration_review as study
from PIL import Image

from molsysviewer import read_figure_evidence


@pytest.fixture(scope="module")
def files():
    if not (data := os.environ.get("MOLSYSVIEWER_RENDERING_DATA")):
        pytest.skip("Select the shared 181L illustration, gallery and panel records")
    root = Path(data) / "qualification/pre-1.0"
    return (
        root / "2026-12-19-181l-illustration-egl",
        root / "2026-12-18-181l-gallery-egl",
        root / "2026-12-18-181l-panels-egl",
    )


def test_offline_reconstruction(files):
    folder, gallery, board = files
    metrics, colours, outlines = study.review(folder, gallery, board)
    assert metrics == json.loads((folder / "metrics.json").read_text())
    assert colours == (folder / "gallery.html").read_text()
    assert outlines == (folder / "outlines.html").read_text()
    for key in ("A-300", "B-300"):
        assert metrics["ignored"][key] == metrics["selective"][key]
    for key in ("A-300", "B-300", "A-600", "B-600"):
        for name, ink, bg in (("opaque", "combined", "white"), ("pearl_opaque", "pearl", "navy")):
            surface = metrics[ink][key][bg]
            opaque = metrics[name][key][bg]
            assert surface["benzene"] == opaque["benzene"]
            assert surface["water"]["mean_gradient"] > opaque["water"]["mean_gradient"]


def test_native_receipts_reject_mixed_settings(files):
    folder, gallery, _ = files
    baseline = json.loads((gallery / "selective/layers.json").read_text())["rasters"][0]
    first = json.loads((folder / "pearl/layers.json").read_text())["rasters"][0]
    for key, invalid in (("radius", 2), ("ignoreOutline", True), ("transparent", False), ("ambientIntensity", 0.4)):
        changed = deepcopy(first)
        changed["illustration"][key] = invalid
        with pytest.raises(ValueError, match="Unexpected renderer or outline state"):
            study.validate_pass(changed, baseline, "pearl")
    changed = deepcopy(first)
    changed["masked"]["clips"][0][1] += 0.1
    with pytest.raises(ValueError, match="Changed pass geometry"):
        study.validate_pass(changed, baseline, "pearl")


def test_ignored_outline_is_a_negative_control(files):
    folder, gallery, _ = files
    baseline = json.loads((gallery / "selective/layers.json").read_text())["rasters"][0]
    ignored = json.loads((folder / "ignored/layers.json").read_text())["rasters"][0]
    ignored["png"] = json.loads((folder / "ink/layers.json").read_text())["rasters"][0]["png"]
    with pytest.raises(ValueError, match="Ignored outline changed"):
        study.validate_pass(ignored, baseline, "ignored")


def test_oxygen_leader_avoids_hoh230_without_changing_the_projection(files):
    folder, gallery, board = files
    routed = folder / "routed"
    study.vector.verify(gallery / "selective/style.msv", board, routed, route_oxygen=True)
    sites = json.loads((folder / "pearl_opaque/B-sites.json").read_text())["sites"]
    water = next(s for s in sites if s["atom"] == 1360)
    assert water["hits"] == [1360] * 5
    for ppi in (300, 600):
        before, after = [study.vector._proof_paths(folder / name, ppi)[0] for name in ("pearl_opaque", "routed")]
        a, b = (read_figure_evidence(path)["observation"] for path in (before, after))
        label = b["panels"][1]["labels"][0]
        assert label["text"] == "Asp10 O"
        assert label.pop("via") == [[602, label["anchor"][1]]]
        assert a["panels"] == b["panels"]
        x, y, _, _ = b["panels"][1]["bounds"]
        center = (round(x + water["x"] * ppi / 300), round(y + water["y"] * ppi / 300))
        with Image.open(before) as old, Image.open(after) as new:
            # The original red leader ran through the right half of the water disc.
            edge = (center[0] + round(2.8 * ppi / 100), center[1])
            assert old.getpixel(edge)[3] == 255
            assert 0 < new.getpixel(edge)[3] < 255


@pytest.mark.skipif(importlib.util.find_spec("PySide6") is None, reason="Independent proof requires Qt PDF")
def test_oxygen_route_print_clearance(files):
    subprocess.run(
        [sys.executable, "-B", "-m", "devtools.benchmarks.rendering_181l_pdf", files[0] / "routed"],
        check=True,
        timeout=120,
    )
