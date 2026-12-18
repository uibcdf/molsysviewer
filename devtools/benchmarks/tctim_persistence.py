"""Synthetic TcTIM contact persistence, missing-frame sensitivity and occurrence distances."""

import argparse
import os
import subprocess
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from xml.etree import ElementTree as ET

import numpy as np
from devtools.benchmarks.rendering_181l import canonical, digest
from devtools.benchmarks.tctim_interface_fixture import make_interface_view
from PIL import Image, ImageChops

from molsysviewer import load_session, read_figure_evidence

STEM = "TcTIM-synthetic-persistence"
FRAMES = [4, 9, 18, 25]
WEIGHTS = [2, 1, 50, 100]
COVERAGE = [("observed", 3), ("evaluated-absent", 0), ("unevaluated", None), ("excluded", None)]
DPI = 300
SIZE = (3600, 2400)


def _check(condition, reason):
    if not condition:
        raise ValueError(reason)


def _presence(report, weights):
    """Separate the observed fraction from the two possible outcomes of evaluating frame 18."""
    rows = report["frames"]
    _check([row["source_frame"] for row in rows] == FRAMES, "Changed frame identity")
    _check([(row["status"], row["count"]) for row in rows] == COVERAGE, "Changed coverage")
    _check([row["weight"] for row in rows] == [*weights[:3], None], "Incorrect weight or exclusion")
    _check((report["n_sampled"], report["n_evaluated"]) == (3, 2), "Incorrect sample")
    (pair,) = report["pairs"]
    _check(pair["group_indices"] == [0, 249] and pair["n_present"] == 1, "Wrong pair or repeated presence")
    numerator, denominator = weights[0], sum(weights[:2])
    _check((pair["numerator"], report["denominator"]) == (numerator, denominator), "Incorrect weighted counts")
    _check(pair["fraction"] == numerator / denominator, "Incorrect persistence")
    potential = denominator + weights[2]
    return dict(
        input_weights=weights,
        numerator=numerator,
        denominator=denominator,
        fraction=pair["fraction"],
        if_18_absent=numerator / potential,
        if_18_present=(numerator + weights[2]) / potential,
        potential_denominator=potential,
        frames=rows,
    )


def observation(view):
    source = view.interactions.get_analysis("contacts")
    query = view.interactions.contact_persistence
    uniform = query("interface", group_pair=(0, 249))
    weighted = query("interface", group_pair=(0, 249), weights=WEIGHTS)
    for key in ("method", "parameters", "groups", "measure_units", "analysis_revision", "query_revision", "filter"):
        _check(uniform[key] == weighted[key], f"Changed {key}")
    _check(weighted["method"] == "interface_fixture" and weighted["parameters"]["synthetic"] is True, "Wrong source")
    _check(weighted["measure_units"]["distance"] == "nm", "Wrong unit")
    _check(weighted["filter"]["structure_indices"] == [0, 1, 2], "Changed filter")
    _check(list(source.evaluated_structure_indices) == [0, 1, 3], "Changed evaluation")
    payload = next(m["payload"] for m in view._build_export_messages() if m["op"] == "load_molsys_payload")
    atoms = payload["atoms"]
    xyz = np.asarray([s["coordinates"] for s in payload["structures"]], dtype="<f8")
    _check(xyz.shape == (4, 3983, 3) and np.all(xyz == xyz[0]), "Expected four identical 1TCD structures")
    groups = weighted["groups"]
    _check(
        [(groups[i]["chain_id"], groups[i]["group_name"], groups[i]["group_id"]) for i in (0, 249)]
        == [("A", "LYS", "4"), ("B", "LYS", "4")],
        "Changed residues",
    )
    rows = []
    for i, (frame, relation, distance) in enumerate(
        zip(source.occurrence_structures, source.occurrence_relations, source.measurements["distance"], strict=True)
    ):
        pair = [int(p["atom_indices"].item()) for p in source.relation(int(relation))["participants"]]
        if [atoms["residue_index"][atom] for atom in pair] != [0, 249]:
            continue
        _check(int(frame) == 0 and int(relation) in weighted["frames"][0]["relation_indices"], "Wrong contributor")
        names = [f"{atoms['chain_id'][atom]} {atoms['atom_name'][atom]}" for atom in pair]
        rows.append(
            dict(
                occurrence=i,
                relation=int(relation),
                source_frame=FRAMES[int(frame)],
                atoms=pair,
                names=names,
                distance_nm=float(distance),
            )
        )
    _check([r["atoms"] for r in rows] == [[0, 1912], [0, 1912], [1, 1912]], "Changed atom identities")
    np.testing.assert_allclose([r["distance_nm"] for r in rows], [0.30, 0.31, 0.35], rtol=0, atol=1e-7)
    return dict(
        schema="molsysviewer.benchmark.tctim.synthetic-persistence.v1",
        synthetic=True,
        parameters=weighted["parameters"],
        method=weighted["method"],
        coordinates_angstrom_f64le_sha256=sha256(xyz.tobytes()).hexdigest(),
        atom_table_sha256=sha256(canonical(atoms)).hexdigest(),
        analysis_revision=weighted["analysis_revision"],
        query_revision=weighted["query_revision"],
        selected=weighted["filter"],
        evaluated=[int(i) for i in source.evaluated_structure_indices],
        groups=[dict(index=i, **groups[i]) for i in (0, 249)],
        uniform=_presence(uniform, [1] * 4),
        weighted=_presence(weighted, WEIGHTS),
        occurrences=rows,
        sensitivity="evaluate source 18 as absent or present, keep 25 excluded",
        scales={"persistence_percent": [0, 100], "distance_nm": [0, 0.4]},
    )


def artwork(data):
    """Use distinct labels and mark shapes so that printed coverage survives loss of hue."""
    ink, soft, line = "#142f46", "#3c5468", "#bfced6"
    teal, copper = "#006d66", "#99411d"
    root = ET.Element(
        "svg",
        xmlns="http://www.w3.org/2000/svg",
        width="12in",
        height="8in",
        viewBox="0 0 1440 960",
        **{"font-family": "DejaVu Sans"},
    )

    def draw(tag, **values):
        return ET.SubElement(root, tag, {key.replace("_", "-"): str(value) for key, value in values.items()})

    def text(x, y, label, size=20, color=ink, bold=False, anchor="start"):
        draw(
            "text", x=x, y=y, font_size=size, fill=color, font_weight=700 if bold else 400, text_anchor=anchor
        ).text = label

    def rule(x, y, x2, y2, color=line, width=2):
        draw("line", x1=x, y1=y, x2=x2, y2=y2, stroke=color, stroke_width=width)

    draw("rect", width=1440, height=960, fill="white")
    text(60, 53, "MolSysViewer   /   TcTIM     •     SYNTHETIC CONTACTS", 19, teal, True)
    text(1380, 53, "1TCD    /    LYS 4 A  +  LYS 4 B", 19, soft, True, "end")
    text(60, 112, "Contact persistence and incomplete coverage", 43, ink, True)
    text(
        60, 153, "Four copies of one structure. The contacts, distances, frame IDs and weights are synthetic.", 23, soft
    )
    names = ["Observed", "Evaluated absent", "Unevaluated", "Excluded"]
    details = ["3 occurrences", "0 occurrences", "Unknown presence", "Outside the filter"]
    for i, frame in enumerate(data["weighted"]["frames"]):
        x = 60 + 334 * i
        label_color = (teal, "#245284", copper, soft)[i]
        draw("rect", x=x, y=188, width=318, height=170, fill=("#e4f3ef", "#edf4fb", "#fcf1e5", "#f0f2f4")[i], rx=8)
        text(x + 18, 223, f"SOURCE  {frame['source_frame']}", 18, label_color, True)
        text(x + 18, 263, names[i], 25, label_color, True)
        text(x + 18, 297, details[i], 21)
        weight = data["weighted"]["input_weights"][i]
        text(x + 18, 332, f"Weight {weight}  ·  " + ("included", "included", "held out", "excluded")[i], 18, soft)
    text(60, 423, "Presence across evaluated frames", 27, ink, True)
    text(60, 461, "Dot = reported fraction    /    Ticks = two possible outcomes for frame 18", 18, soft)
    rule(835, 400, 835, 810)
    left, width = 264, 510
    for percent in (0, 25, 50, 75, 100):
        x = left + width * percent / 100
        rule(x, 504, x, 737, "#d9e2e7")
        text(x, 774, f"{percent}%", 18, soft, anchor="middle")
    for y, scheme in ((561, "uniform"), (692, "weighted")):
        values = data[scheme]
        text(60, y - 8, scheme.title(), 22, soft, True)
        text(60, y + 29, f"{values['fraction']:.2%}", 29, teal, True)
        lo, hi = (values["if_18_" + status] for status in ("absent", "present"))
        x0, x1 = left + width * lo, left + width * hi
        draw("line", x1=x0, y1=y, x2=x1, y2=y, stroke=copper, stroke_width=2, stroke_dasharray="4 6")
        for x in (x0, x1):
            rule(x, y - 12, x, y + 12, copper, 4)
        draw("circle", cx=left + width * values["fraction"], cy=y, r=13, fill=teal, stroke="white", stroke_width=3)
        text(left + width / 2, y - 26, f"{lo:.2%}  or  {hi:.2%}", 19, copper, True, "middle")
    text(875, 423, "Distances at source 4", 27, ink, True)
    text(875, 461, "Three records  /  one frame with contact", 19, soft)
    left, width = 1032, 316
    for value in (0, 0.2, 0.4):
        x = left + width * value / data["scales"]["distance_nm"][1]
        rule(x, 504, x, 737, "#d9e2e7")
        text(x, 774, f"{value:.1f}", 18, soft, anchor="middle")
    for i, record in enumerate(data["occurrences"]):
        y = 549 + 76 * i
        text(875, y + 7, " – ".join(record["names"]), 19, ink, True)
        d = record["distance_nm"]
        x = left + width * d / data["scales"]["distance_nm"][1]
        rule(left, y, x, y, "#245284", 6)
        draw("rect", x=x - 8, y=y - 8, width=16, height=16, fill="#245284")
        text(x + 14, y - 14, f"{d:.2f}", 19, "#245284", True)
    text(1190, 808, "Distance (nm)", 18, soft, True, "middle")
    rule(60, 844, 1380, 844)
    text(
        60,
        885,
        "Uniform  1 / 2     •     Weighted  2 / 3     •     Only frames 4 and 9 enter the reported fractions.",
        21,
        ink,
        True,
    )
    text(
        60,
        923,
        "The left tick assumes absence at frame 18. The right tick assumes presence. Frame 25 stays excluded.",
        19,
        soft,
    )
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def _render(svg, folder):
    png, pdf = (folder / f"{STEM}.{extension}" for extension in ("png", "pdf"))
    temp = folder / "page.png"
    subprocess.run(["rsvg-convert", "-d", str(DPI), "-p", str(DPI), "-o", temp], input=svg, check=True)
    with Image.open(temp) as image:
        _check(image.size == SIZE and image.mode == "RGB", "Unexpected print page")
        image.save(png, dpi=(DPI, DPI))
    subprocess.run(
        ["rsvg-convert", "-f", "pdf", "-o", pdf], input=svg, check=True, env={**os.environ, "SOURCE_DATE_EPOCH": "0"}
    )
    return png, pdf


def compose(folder):
    with make_interface_view(source_frames=FRAMES) as view, TemporaryDirectory(dir=folder.parent) as tmp:
        data = observation(view)
        svg = artwork(data)
        png, pdf = _render(svg, Path(tmp))
        data["pdf_sha256"] = digest(pdf)
        view.export.figure_bundle(output_directory=str(folder), stem=STEM, filename=str(png), observation=data)
        (folder / f"{STEM}.svg").write_bytes(svg)
        pdf.rename(folder / pdf.name)


def verify(folder):
    image = folder / f"{STEM}.png"
    record = read_figure_evidence(image)
    with load_session(image.with_suffix(".msv")) as saved:
        expected = observation(saved)
    svg = artwork(expected)
    _check(svg == image.with_suffix(".svg").read_bytes(), "Different chart")
    expected["pdf_sha256"] = digest(image.with_suffix(".pdf"))
    _check(canonical(expected) == canonical(record["observation"]), "Changed scientific observation")
    with TemporaryDirectory() as tmp:
        png, pdf = _render(svg, Path(tmp))
        _check(digest(pdf) == expected["pdf_sha256"], "Different PDF")
        with Image.open(png) as fresh, Image.open(image) as proof:
            _check(proof.mode == "RGB" and proof.size == SIZE, "Unexpected raster")
            _check(tuple(round(v) for v in proof.info["dpi"]) == (DPI, DPI), "Unexpected density")
            _check(ImageChops.difference(fresh, proof).getbbox() is None, "Different print pixels")
    return expected


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["compose", "verify"])
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    start = perf_counter()
    (compose if args.action == "compose" else verify)(args.folder)
    print(f"{args.action} {perf_counter() - start:.3f} s")
