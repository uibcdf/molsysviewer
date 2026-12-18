"""Recover the 181L proofs from shared data without Mol* or a display."""

import importlib.util
import io
import json
import os
import subprocess
import sys
from copy import deepcopy
from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np
import pytest
from devtools.benchmarks import rendering_181l_vector as vector
from PIL import Image

from molsysviewer import load_session, read_figure_evidence


@pytest.fixture(scope="module")
def study():
    if not (data := os.environ.get("MOLSYSVIEWER_RENDERING_DATA")):
        pytest.skip("Select the shared 181L vector, panel and Studio records")
    root = Path(data) / "qualification/pre-1.0"
    folder = root / "2026-12-18-181l-vector-egl"
    source = root / "2026-12-18-181l-studio-style-egl/create/work.msv"
    control = root / "2026-12-18-181l-panels-egl"
    vector.verify(source, control, folder)
    with load_session(source) as view:
        yield (
            folder,
            source,
            view,
            json.loads((control / "panels.json").read_text()),
            json.loads((folder / "layers.json").read_text())["rasters"],
        )


def test_density_changes_sampling_and_keeps_physical_positions(study):
    folder, _, _, control, layers = study
    for i, name in enumerate("AB"):
        low, high = [p for p in layers if p["id"] == name]
        assert high["margin"] == pytest.approx(2 * low["margin"])
        assert low["margin"] > 48
        np.testing.assert_allclose(high["anchors"], 2 * np.asarray(low["anchors"]), atol=0.001, rtol=0)
        for p in (low, high):
            assert p["masked"]["clips"] == control["runs"][0]["clips"]
            assert len(p["masked"]["clips"]) == 10 and p["masked"]["frame"] == 0
            assert p["masked"]["camera"] == control["panels"][i]["camera"]
        assert high["png"] != low["png"] and high["bytes"]["texture"] > low["bytes"]["texture"]
    for ppi in (300, 600):
        png, svg, _ = vector._proof_paths(folder, ppi)
        d = ppi // 100
        record = read_figure_evidence(png)
        assert record["size_px"] == [1625 * d, 675 * d]
        data = record["observation"]
        assert len(set(data["lining"])) == 53 and len(data["mouths"]) == 2
        with Image.open(png) as sheet:
            assert sheet.info["dpi"] == pytest.approx((ppi, ppi), abs=0.01)
            assert sheet.mode == "RGBA"
        root = ET.parse(svg).getroot()
        assert (root.get("width"), root.get("height")) == ("16.25in", "6.75in")
        rasters = vector.embedded(svg.read_bytes())
        for i, (group, panel) in enumerate(zip(root.findall("{*}g"), data["panels"], strict=True)):
            assert group.get("id") == "AB"[i]
            with Image.open(io.BytesIO(rasters[i])) as im:
                assert im.size == (800 * d, 600 * d)
            text = [n.text for n in group.findall(".//{*}text")]
            assert text[-5:] == ["Channel 1 wall", "Asp10 O", "projected", "Mouth 1", "Mouth 2"]
            dots = group.findall(".//{*}circle")
            lines = group.findall(".//{*}polyline")
            assert len(dots) == 3 and len(lines) == 6
            for j, (dot, label) in enumerate(zip(dots, panel["labels"], strict=True)):
                anchor = [float(dot.get(k)) for k in ("cx", "cy")]
                assert anchor == control["panels"][i]["composition"]["labels"][j]["anchor"]
                assert dot.get("fill") == label["color"]
                for line in lines[2 * j : 2 * j + 2]:
                    points = [list(map(float, p.split(","))) for p in line.get("points").split()]
                    assert points[0] == anchor and points[-1] == label["end"]


@pytest.mark.parametrize(
    "change,reason",
    [
        (lambda p: p["masked"]["clips"][0].__setitem__(4, 0.0), "world cut"),
        (lambda p: p["masked"].update(frame=1), "frame"),
        (lambda p: p.update(margin=0), "margin"),
        (lambda p: p.update(width=2400), "resolution"),
        (lambda p: p["pose"]["position"].reverse(), "pose"),
        (lambda p: p["actual"].update(iterations=16), "illumination"),
        (lambda p: p.update(ppi=300), "Missing"),
    ],
)
def test_changes_on_second_camera_are_refused(study, change, reason):
    _, source, view, control, passes = study
    edited = deepcopy(passes)
    change(edited[-1])
    with pytest.raises(ValueError, match=reason):
        vector.observation(source, view, control, edited, 600)


def test_reader_rejects_displaced_oxygen(study):
    _, source, view, control, passes = study
    edited = deepcopy(passes)
    edited[-1]["anchors"][0][0] += 1
    with pytest.raises(AssertionError, match="tolerance"):
        vector.observation(source, view, control, edited, 600)


@pytest.mark.skipif(importlib.util.find_spec("PySide6") is None, reason="PDFium proof requires Qt PDF")
def test_two_backgrounds_and_pdf_text_in_fresh_reader(study):
    folder, *_ = study
    result = subprocess.run(
        [sys.executable, "-B", "-m", "devtools.benchmarks.rendering_181l_pdf", folder],
        cwd=Path(__file__).resolve().parents[1],
        check=True,
        capture_output=True,
        text=True,
        timeout=180,
    )
    rows = [json.loads(line) for line in result.stdout.splitlines() if line.startswith("{")]
    assert [(r["id"], r["ppi"]) for r in rows] == [("A", 300), ("B", 300), ("A", 600), ("B", 600)]
    for row in rows:
        for reader in ("png", "pdf"):
            white, dark = row[reader]
            assert white == 0 and dark <= 1
