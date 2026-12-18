"""TcTIM print benchmark. Join the fixed molecular panel to paired residue plots."""

import argparse
import base64
import os
import subprocess
from pathlib import Path
from time import perf_counter
from xml.etree import ElementTree as ET

from devtools.benchmarks.rendering_181l import canonical, digest
from devtools.benchmarks.tctim_scalar import LIMITS, TICKS, describe
from PIL import Image, ImageChops

from molsysviewer import load_session, read_figure_evidence

SIZE = [4800, 2250]
DPI = 300
MOLECULE = [64, 218, 2400, 1800]
PLOT = [2530, 218, 2206, 1800]
START = {"A": 2760, "B": 3790}
SPAN = 568
RADIUS = 14
PANEL_SHA = "abeded41b886bb1d6bf2e26a84dbe97430a2a2b0bde3588b599804b83c63d023"
STEM = "TcTIM-interface"


def _check(ok, message):
    if not ok:
        raise ValueError(message)


def _contacts(analysis, report):
    """Index the single-frame query independently of selection and display order."""
    query = analysis.query(structure_indices=[report["frame"]]).to_dict()
    relations = query["relation_indices"]
    _check(len(relations) == report["n_contacts"] == 103, "Unexpected contact count")
    contacts = {}
    for row, (index, value) in enumerate(zip(relations, query["measurements"]["distance"], strict=True)):
        pair = analysis.relation(int(index))["participants"]
        (a,), (b,) = [p["atom_indices"] for p in pair]
        key = frozenset((int(a), int(b)))
        _check(len(key) == 2 and key not in contacts, "Ambiguous contact")
        contacts[key] = (row, int(index), float(value))
    return contacts


def _label(residue):
    return residue["group_name"].title() + residue["group_id"]


def _evaluated_sites(analysis, messages):
    """Absence from a thresholded query has meaning only for evaluated atoms."""
    atoms = next(m["payload"]["atoms"] for m in messages if m["op"] == "load_molsys_payload")
    sites = {}
    for chain, indices in (("A", analysis.evaluation_atom_indices), ("B", analysis.evaluation_atom_indices_b)):
        for i in indices:
            _check(atoms["atom_name"][i] == "CA" and atoms["chain_id"][i] == chain, "Wrong Cα selection")
            key = (chain, int(atoms["residue_id"][i]))
            _check(key not in sites, "Ambiguous Cα site")
            sites[key] = (int(i), atoms["residue_name"][i].title() + str(key[1]))
    return sites


def layout(scalar, analysis, messages, *, omit=None):
    """The optional omission is one particular atom, never a row number."""
    report = scalar["report"]
    _check(
        scalar["range"] == LIMITS and scalar["unit"] == report["units"]["distance"] == "angstrom",
        "Expected one 4–8 Å scale",
    )
    _check(report["frame"] == 0 and report["source_id"] == "PDB:1TCD", "Wrong frame or structure")
    contacts = _contacts(analysis, report)
    residues = {r["atom_indices"][0]: r for r in report["residues"]}
    sites = {}
    for residue in residues.values():
        site = int(residue["group_id"])
        _check(sites.setdefault(site, _label(residue)) == _label(residue), "Mismatched residue names")
    rows = {s["atom"]: (i, s) for i, s in enumerate(scalar["rows"])}
    _check(
        len(rows) == len(scalar["rows"]) == len(report["residues"]) == 68 and rows.keys() == residues.keys(),
        "Missing or duplicate scalar sample",
    )
    _check(omit is None or type(omit) is int and omit in rows, "Unknown omission")
    _check(len(sites) == 35, "Unexpected interface coverage")
    by_site = _evaluated_sites(analysis, messages)
    samples = []
    for line, site in enumerate(sorted(sites)):
        y = 386 + 47 * line
        for chain, start in START.items():
            _check((chain, site) in by_site, "Unevaluated site")
            atom, name = by_site[chain, site]
            _check(name == sites[site], "Mismatched evaluated residue")
            cell = dict(chain=chain, atom=atom, site=name, frame=report["frame"], y=y)
            samples.append(cell)
            if atom not in rows:
                cell["status"] = "no-contact"
                continue
            i, row = rows[atom]
            partner = row["partner"]
            _check(chain == row["chain"] and residues[partner]["chain_id"] != chain, "Wrong chain")
            query_row, relation, distance = contacts[frozenset((atom, partner))]
            lo, hi = LIMITS
            _check(lo <= distance <= hi and distance == row["distance"], "Wrong distance")
            cell.update(
                partner=partner,
                nearest=_label(residues[partner]),
                scalar_row=i,
                query_row=query_row,
                relation=relation,
                status="omitted" if atom == omit else "shown",
            )
            if atom != omit:
                cell["x"] = start + round(SPAN * (distance - lo) / (hi - lo))
    _check({s["atom"] for s in samples if "scalar_row" in s} == rows.keys(), "Incomplete plot")
    data = dict(
        schema="molsysviewer.benchmark.tctim-plot.v1",
        size_px=SIZE,
        pixels_per_inch=DPI,
        molecule=MOLECULE,
        plot=PLOT,
        panel_sha256=PANEL_SHA,
        scalar={k: v for k, v in scalar.items() if k != "session"},
        axes=START,
        span=SPAN,
        ticks=TICKS,
        omit=omit,
        samples=samples,
    )
    _bounds(data)
    return data


def _bounds(data):
    _check(data["size_px"] == SIZE, "Unexpected sheet size")
    for x, y, w, h in (data["molecule"], data["plot"]):
        _check(0 <= x < x + w <= SIZE[0] and 0 <= y < y + h <= SIZE[1], "Panel overflow")
    x, y, w, h = data["plot"]
    _check(data["molecule"][0] + data["molecule"][2] <= x, "Panels overlap")
    for sample in data["samples"]:
        if sample["status"] == "shown":
            _check(
                x + RADIUS <= sample["x"] <= x + w - RADIUS and y + RADIUS <= sample["y"] <= y + h - RADIUS,
                "Marker overflow",
            )


def validate(data, expected):
    """Reject incomplete cells, bad bounds and drift from the recovered query."""
    _bounds(data)
    _check(canonical(data) == canonical(expected), "Changed plot or scientific observation")


def artwork(data, panel):
    """Keep text and marks as vectors and carry the complete native raster."""
    _check(digest(panel) == PANEL_SHA, "Unexpected molecular panel")
    ink, quiet, teal = "#162e43", "#425e71", "#00695e"
    root = ET.Element(
        "svg",
        {
            "xmlns": "http://www.w3.org/2000/svg",
            "xmlns:xlink": "http://www.w3.org/1999/xlink",
            "width": f"{SIZE[0] / DPI:g}in",
            "height": f"{SIZE[1] / DPI:g}in",
            "viewBox": f"0 0 {SIZE[0]} {SIZE[1]}",
            "font-family": "DejaVu Sans",
        },
    )
    ET.SubElement(root, "title").text = "TcTIM interface and minimum distances to the opposite chain"

    def mark(tag, **attrs):
        return ET.SubElement(root, tag, {k.replace("_", "-"): str(v) for k, v in attrs.items()})

    def text(x, y, value, size=33, color=ink, bold=False, anchor="start"):
        mark(
            "text", x=x, y=y, fill=color, font_size=size, font_weight=700 if bold else 400, text_anchor=anchor
        ).text = value

    def line(x, y, xx, yy, color="#cbd8df", width=2):
        mark("line", x1=x, y1=y, x2=xx, y2=yy, stroke=color, stroke_width=width)

    mark("rect", width=SIZE[0], height=SIZE[1], fill="white")
    text(64, 112, "TcTIM dimer interface", 86, ink, True)
    text(64, 177, "Minimum Cα distance to the opposite chain", 47, quiet)
    text(4736, 101, "PDB  1TCD     /     Frame 0", 53, teal, True, "end")
    text(4736, 173, "103 contacting pairs    ·    68 residues    ·    8 Å cutoff", 44, quiet, anchor="end")
    x, y, w, h = data["molecule"]
    mark(
        "image",
        x=x,
        y=y,
        width=w,
        height=h,
        **{"xlink:href": "data:image/png;base64," + base64.b64encode(panel.read_bytes()).decode()},
    )
    left, top, w, h = data["plot"]
    right = left + w
    bottom = top + h
    mark("rect", x=left, y=top, width=w, height=136, fill="#e8f2f3")
    for i in range(0, 35, 2):
        mark("rect", x=left, y=363 + 47 * i, width=w, height=47, fill="#f2f6f8")
    text(left + 16, 326, "Site", 36, quiet, True)
    for chain, start in data["axes"].items():
        other = "B" if chain == "A" else "A"
        text(start, 274, f"Chain {chain}    /    Distance (Å)", 40, teal, True)
        text(start + 923, 326, f"Nearest {other}", 31, quiet, True, "end")
        for i, tick in enumerate(data["ticks"]):
            x = start + i * data["span"] / (len(data["ticks"]) - 1)
            if i % 2 == 0:
                text(x, 333, f"{tick:.0f}", 34, quiet, anchor="middle")
            line(x, 359, x, bottom - 10, "#c3d3d9" if i % 2 == 0 else "#e1eaee")
    line(3730, top, 3730, bottom - 10)
    for sample in data["samples"]:
        start, y = data["axes"][sample["chain"]], sample["y"]
        if sample["chain"] == "A":
            text(left + 16, y + 12, sample["site"], 34)
        if sample["status"] != "shown":
            message = "Beyond 8 Å" if sample["status"] == "no-contact" else "Omitted"
            mark("rect", x=start - 18, y=y - 22, width=data["span"] + 36, height=44, fill="#e8edef")
            text(start + data["span"] / 2, y + 11, message, 30, quiet, True, "middle")
            continue
        x = sample["x"]
        row = data["scalar"]["rows"][sample["scalar_row"]]
        line(start, y, x, y, "#79919e", 4)
        dot = mark(
            "circle",
            id=f"atom-{sample['atom']}",
            cx=x,
            cy=y,
            r=RADIUS,
            fill=f"#{row['color']:06x}",
            stroke=ink,
            stroke_width=2,
        )
        ET.SubElement(
            dot, "title"
        ).text = f"{sample['chain']} {sample['site']} to {sample['nearest']}: {row['distance']} Å"
        text(start + 728, y + 12, f"{row['distance']:.3f}", 34, ink, anchor="end")
        text(start + 923, y + 12, sample["nearest"], 34, quiet, anchor="end")
    line(64, 2056, right, 2056, teal, 5)
    text(64, 2132, "Interchain Cα pairs at or below 8 Å", 42, ink, True)
    text(64, 2193, "Protein atoms only. Distances use the deposited coordinates without periodic wrapping.", 37, quiet)
    text(left, 2132, "One minimum per contacting residue", 42, ink, True)
    text(left, 2193, "Dots and spheres share the 4–8 Å colour scale. Shading changes the apparent colour.", 37, quiet)
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def _pixels(path, panel, data):
    with Image.open(path) as image, Image.open(panel) as reference:
        _check(list(image.size) == SIZE, "Unexpected raster size")
        _check(tuple(round(d) for d in image.info.get("dpi", ())) == (DPI, DPI), "Missing or changed PNG density")
        x, y, w, h = data["molecule"]
        actual = image.crop((x, y, x + w, y + h)).convert("RGBA")
        diff = ImageChops.difference(actual, reference.convert("RGBA"))
        _check(diff.getbbox(alpha_only=False) is None, "Molecular crop changed")
        for sample in data["samples"]:
            if sample["status"] != "shown":
                continue
            row = data["scalar"]["rows"][sample["scalar_row"]]
            pixel = image.getpixel((sample["x"], sample["y"]))
            _check(bytes(pixel[:3]) == row["color"].to_bytes(3, "big"), "Changed marker colour")


def _observation(scalar, view, messages, omit):
    analysis = view.interactions.get_analysis(scalar["report"]["analysis_name"])
    return layout(scalar, analysis, messages, omit=omit)


def compose(source, session, panel, folder, *, omit=None):
    from tempfile import TemporaryDirectory

    start = perf_counter()
    scalar, messages = describe(source, session)
    with load_session(session) as view:
        data = _observation(scalar, view, messages, omit)
        svg = artwork(data, panel)
        prepared = perf_counter()
        with TemporaryDirectory(dir=folder.parent) as tmp:
            png = Path(tmp) / "sheet.png"
            pdf = Path(tmp) / f"{STEM}.pdf"
            raster = Path(tmp) / "raster.png"
            subprocess.run(["rsvg-convert", "-d", str(DPI), "-p", str(DPI), "-o", raster], input=svg, check=True)
            # librsvg uses the requested density for conversion but omits PNG pHYs.
            with Image.open(raster) as image:
                _check(image.mode == "RGB", "Expected an opaque RGB8 print raster")
                image.save(png, dpi=(DPI, DPI))
            subprocess.run(
                ["rsvg-convert", "-f", "pdf", "-o", pdf],
                input=svg,
                check=True,
                env={**os.environ, "SOURCE_DATE_EPOCH": "0"},
            )
            data["pdf_sha256"] = digest(pdf)
            drawn = perf_counter()
            _pixels(png, panel, data)
            view.export.figure_bundle(output_directory=str(folder), stem=STEM, filename=str(png), observation=data)
            pdf.rename(folder / pdf.name)
        (folder / f"{STEM}.svg").write_bytes(svg)
    print(
        f"prepare {prepared - start:.3f} s, draw {drawn - prepared:.3f} s, check and export {perf_counter() - drawn:.3f} s"
    )


def verify(source, panel, folder, *, omit=None, projection=None):
    """Read only the original interface, molecular control and delivered files."""
    start = perf_counter()
    image = folder / f"{STEM}.png"
    record = read_figure_evidence(image)
    _check(record["size_px"] == SIZE, "Unexpected figure size")
    session = image.with_suffix(".msv")
    scalar, messages = describe(source, session)
    with load_session(session) as view:
        expected = _observation(scalar, view, messages, omit)
    expected["pdf_sha256"] = digest(image.with_suffix(".pdf"))
    validate(record["observation"], expected)
    _check(image.with_suffix(".svg").read_bytes() == artwork(expected, panel), "Changed SVG")
    _pixels(image, panel, expected)
    if projection is not None:
        projection.write_bytes(canonical({**scalar, "messages": messages}))
    print(f"verified in {perf_counter() - start:.3f} s")
    return record


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("compose", "verify"))
    parser.add_argument("source", type=Path)
    parser.add_argument("panel", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--session", type=Path)
    parser.add_argument("--omit", type=int)
    parser.add_argument("--projection", type=Path)
    args = parser.parse_args()
    if args.action == "compose":
        if not args.session or args.projection:
            parser.error("compose needs --session and does not use --projection")
        compose(args.source, args.session, args.panel, args.folder, omit=args.omit)
    else:
        if args.session:
            parser.error("verify reads the session in the bundle")
        verify(args.source, args.panel, args.folder, omit=args.omit, projection=args.projection)
