"""Independently locate TcTIM plot samples in the query, coordinates and delivered artwork."""

import importlib.util
import os
import subprocess
import sys
from copy import deepcopy
from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np
import pytest
from devtools.benchmarks.tctim_plot import STEM, validate, verify
from PIL import Image, ImageChops

from molsysviewer import load_session, pyunitwizard


@pytest.fixture(scope="module")
def sheet():
    if not (data := os.environ.get("MOLSYSVIEWER_RENDERING_DATA")):
        pytest.skip("Select the shared TcTIM plot, scalar map and interface")
    root = Path(data) / "qualification/pre-1.0"
    source = root / "2026-12-16-tctim-hover-egl/interface.msv"
    panel = root / "2026-12-18-tctim-scalar-egl/ordinary.png"
    folder = root / "2026-12-18-tctim-plot-egl"
    full = verify(source, panel, folder / "full/bundle")["observation"]
    gap = verify(source, panel, folder / "gap/bundle", omit=768)["observation"]
    return folder, full, gap


def _art(folder, variant, suffix):
    return folder / variant / "bundle" / (STEM + suffix)


def test_samples_recover_the_evaluated_pairs_and_plot_positions(sheet):
    folder, data, _ = sheet
    graph = ET.parse(_art(folder, "full", ".svg"))
    assert graph.getroot().get("width") == "16in"
    assert graph.getroot().get("height") == "7.5in"
    assert graph.getroot().get("viewBox") == "0 0 4800 2250"
    with Image.open(_art(folder, "full", ".png")) as sheet_png:
        assert sheet_png.info["dpi"] == pytest.approx((300, 300), abs=0.01)
    dots = {node.get("id"): node for node in graph.findall(".//{*}circle")}
    labels = {(int(float(node.get("x"))), int(node.get("y"))): node.text for node in graph.findall(".//{*}text")}
    assert len(dots) == 68 and len(data["samples"]) == 70
    assert data["ticks"] == list(np.arange(4, 8.5, 0.5))
    assert data["scalar"]["range"] == [4, 8] and data["scalar"]["unit"] == "angstrom"
    assert [tick["label"] for tick in data["scalar"]["legend"]] == [f"{t:.1f} Å" for t in data["ticks"]]
    with load_session(_art(folder, "full", ".msv")) as view:
        xyz = pyunitwizard.get_value(view.get_coordinates(), to_unit="angstrom")[0]
        analysis = view.interactions.get_analysis("ca-contacts")
        query = analysis.query(structure_indices=[0]).to_dict()
        sets = {"A": analysis.evaluation_atom_indices, "B": analysis.evaluation_atom_indices_b}
        assert [len(v) for v in sets.values()] == [248, 249]
        by_atom = {r["atom_indices"][0]: r for r in data["scalar"]["report"]["residues"]}
        gaps = {}
        for i, sample in enumerate(data["samples"]):
            chain = "AB"[i % 2]
            atom = sample["atom"]
            assert sample["frame"] == 0 and sample["chain"] == chain and atom in sets[chain]
            start = (2760, 3790)[i % 2]
            y = 386 + 47 * (i // 2)
            assert sample["y"] == y and labels[2546, y + 12] == sample["site"]
            opposite = sets["BA"[i % 2]]
            distances = np.linalg.norm(xyz[opposite] - xyz[atom], axis=1)
            distance = distances.min()
            if distance > 8:
                assert sample["status"] == "no-contact" and labels[start + 284, y + 11] == "Beyond 8 Å"
                assert "x" not in sample and "query_row" not in sample
                gaps[chain, sample["site"]] = distance
                continue
            partner = sample["partner"]
            assert sample["status"] == "shown" and opposite[distances.argmin()] == partner
            for index, label in ((atom, sample["site"]), (partner, sample["nearest"])):
                residue = by_atom[index]
                assert residue["group_name"].title() + residue["group_id"] == label
            row = sample["query_row"]
            relation = sample["relation"]
            assert query["relation_indices"][row] == relation
            assert {p["atom_indices"][0] for p in analysis.relation(relation)["participants"]} == {atom, partner}
            value = query["measurements"]["distance"][row]
            scalar = data["scalar"]["rows"][sample["scalar_row"]]
            assert distance == pytest.approx(value, abs=1e-10) and scalar["distance"] == value
            assert scalar["atom"] == atom and scalar["partner"] == partner
            assert labels[start + 728, y + 12] == f"{value:.3f}" and labels[start + 923, y + 12] == sample["nearest"]
            dot = dots[f"atom-{atom}"]
            assert abs(int(dot.get("cx")) - (start + 142 * (distance - 4))) <= 0.5
            assert int(dot.get("cy")) == y and dot.get("fill") == f"#{scalar['color']:06x}"
        assert gaps == pytest.approx({("A", "Trp13"): 8.0340511574, ("B", "Gly174"): 11.5273145615}, abs=1e-8)


@pytest.mark.skipif(importlib.util.find_spec("PySide6") is None, reason="The independent PDF proof uses Qt PDF")
@pytest.mark.parametrize("variant", ["full", "gap"])
def test_pdf_recovers_physical_page_text_and_pixels(sheet, variant):
    folder, _, _ = sheet
    subprocess.run(
        [sys.executable, "-B", "-m", "devtools.benchmarks.tctim_print", _art(folder, variant, ".png")],
        cwd=Path(__file__).resolve().parents[1],
        check=True,
        timeout=60,
    )


def test_deliberate_omission_preserves_the_query_and_every_other_cell(sheet):
    folder, full, gap = sheet
    assert full["scalar"] == gap["scalar"]
    edits = [(a, b) for a, b in zip(full["samples"], gap["samples"], strict=True) if a != b]
    ((before, after),) = edits
    assert before["atom"] == 768 and before["partner"] == 2680 and before["site"] == "Tyr103"
    assert after == {k: v for k, v in dict(before, status="omitted").items() if k != "x"}
    svg = ET.parse(_art(folder, "gap", ".svg"))
    assert len(svg.findall(".//{*}circle")) == 67
    assert [n.text for n in svg.findall(".//{*}text")].count("Omitted") == 1
    with Image.open(_art(folder, "full", ".png")) as a, Image.open(_art(folder, "gap", ".png")) as b:
        x0, y0, x1, y1 = ImageChops.difference(a.convert("RGB"), b.convert("RGB")).getbbox()
        assert 2742 <= x0 < before["x"] < x1 <= 3684
        assert before["y"] - 23 <= y0 < before["y"] < y1 <= before["y"] + 23


@pytest.mark.parametrize(
    "change",
    [
        lambda d: d["samples"].pop(),
        lambda d: d["samples"][0].update(frame=1),
        lambda d: d["samples"][0].update(query_row=d["samples"][1]["query_row"]),
        lambda d: d["samples"][0].update(chain="B"),
        lambda d: d["samples"][0].update(partner=768),
        lambda d: d["samples"][0].update(status="omitted"),
        lambda d: d["samples"][0].update(x=4735),
        lambda d: d["plot"].__setitem__(2, 2300),
        lambda d: d["plot"].__setitem__(0, 2400),
        lambda d: d["scalar"].update(unit="nm"),
        lambda d: d["scalar"].update(range=[0, 8]),
        lambda d: d["ticks"].pop(),
        lambda d: d.update(pixels_per_inch=600),
        lambda d: d.update(pdf_sha256="0" * 64),
    ],
)
def test_reader_refuses_changed_plot(sheet, change):
    _, full, _ = sheet
    changed = deepcopy(full)
    change(changed)
    with pytest.raises(ValueError):
        validate(changed, full)
