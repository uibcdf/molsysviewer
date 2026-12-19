"""Vector print proofs for the two existing 181L cameras, with native transparent layers."""

import argparse
import base64
import io
import json
import os
import subprocess
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from xml.etree import ElementTree as ET

import numpy as np
from devtools.benchmarks import rendering_181l as wall
from devtools.benchmarks.rendering_181l_panels import DETAIL, _check, _observation, _project
from PIL import Image

from molsysviewer import load_session, pyunitwizard, read_figure_evidence

STEM = "181L-channel"
DENSITIES = (300, 600)
# Hundredths of an inch. Integer PDF points keep images aligned in PDFium.
PAGE = (1625, 675)
HREF = "{http://www.w3.org/1999/xlink}href"
PREFIX = "data:image/png;base64,"


def _read(path):
    return json.loads(path.read_text())


def _stable(record):
    return {k: v for k, v in record.items() if k not in ("bytes", "ms")}


def _control(folder, control):
    """Keep the verified historical layout independent of new Canvas2D drawing."""
    original = _read(control / "panels.json")
    record = read_figure_evidence(control / "bundle/181L-panels.png")
    _check(original["panels"] == record["observation"]["panels"], "Changed annotated reference")
    run = _read(folder / "layers.json")
    _check(run["renderer"] == original["renderer"], "Changed WebGL renderer")
    _check(len(run["rasters"]) == 4, "Missing or extra native passes")
    return original, run["rasters"]


def observation(source, view, control, passes, ppi, *, route_oxygen=False):
    _check(ppi in DENSITIES, "Unsupported print density")
    d = ppi // 100
    panels = []
    data = _observation(source, view, panels)
    data.update(schema="molsysviewer.benchmark.181l.vector.v1", pixels_per_inch=ppi, size_px=[n * d for n in PAGE])
    xyz = pyunitwizard.get_value(view.get_coordinates(), to_unit="angstrom")[0]
    points = [xyz[indices].mean(axis=0) for _, _, indices, _ in wall.callouts(data["mouths"])]
    state = view.export_state()
    _check(state["legend"]["items"] == wall.KEY["items"], "Changed scientific key")
    data["legend"] = wall.KEY["items"][0]
    layers = [r for r in passes if r["ppi"] == ppi]
    _check([p["id"] for p in layers] == ["A", "B"], "Missing or duplicate pass")
    for i, (pose, ref, layer) in enumerate(
        zip((wall.PUBLICATION_CAMERA, DETAIL), control["panels"], layers, strict=True)
    ):
        _check(layer["pose"] == pose and layer["id"] == ref["id"], "Unexpected image pose")
        masked = dict(camera=ref["camera"], clips=control["runs"][i]["clips"], frame=0)
        _check(layer["masked"] == masked, "Camera, frame or world cut changed during capture")
        _check(layer["width"] == 800 * d and layer["height"] == 600 * d, "Unexpected native resolution")
        _check(16 * d < layer["margin"] < 300 * d, "Channel outside print margin")
        options = state["figure"]
        _check(
            layer["actual"] == dict(options["illumination"], schedule="ssgi-ramp-v1", sample_level=4),
            "Changed illumination",
        )
        anchors = np.array(layer["anchors"]) / d
        anchors[:, 1] = 600 - anchors[:, 1]
        labels = ref["composition"]["labels"]
        np.testing.assert_allclose(anchors, list(_project(points, pose)), atol=0.001, rtol=0)
        np.testing.assert_allclose(anchors, [r["anchor"] for r in labels], atol=0.001, rtol=0)
        if route_oxygen and layer["id"] == "B":
            # Keep all text and scientific anchor positions. Leave the projection
            # horizontally before passing the oxygen of HOH 230 in chain F.
            oxygen, *rest = labels
            _check(oxygen["text"] == "Asp10 O" and oxygen["end"] == [620, 345], "Unexpected detail label")
            labels = [dict(oxygen, via=[[oxygen["end"][0] - 18, oxygen["anchor"][1]]]), *rest]
        panels.append(
            dict(
                id=ref["id"],
                crop=ref["crop"],
                bounds=[825 * i * d, 75 * d, 800 * d, 600 * d],
                transparent=True,
                preset=options["preset"],
                labels=labels,
                native=_stable(layer),
            )
        )
    return data


def artwork(data, rasters):
    """Keep all type, leaders and swatches out of the embedded molecular PNGs."""
    root = ET.Element(
        "svg",
        {
            "xmlns": "http://www.w3.org/2000/svg",
            "xmlns:xlink": "http://www.w3.org/1999/xlink",
            "width": f"{PAGE[0] / 100}in",
            "height": f"{PAGE[1] / 100}in",
            "viewBox": f"0 0 {PAGE[0]} {PAGE[1]}",
            "font-family": "DejaVu Sans",
        },
    )
    ET.SubElement(root, "title").text = "181L · OpenCASTp channel 1 · two cameras with a common structural section"

    def mark(parent, tag, **attrs):
        return ET.SubElement(parent, tag, {k.replace("_", "-"): str(v) for k, v in attrs.items()})

    ink = "#173450"

    def text(parent, x, y, value, size=18, color=ink, anchor="start", weight=700):
        node = mark(parent, "text", x=x, y=y, font_size=size, fill=color, text_anchor=anchor, font_weight=weight)
        node.text = value

    mark(root, "rect", x=0, y=0, width=PAGE[0], height=75, fill="white")
    mark(root, "rect", x=811, y=0, width=3, height=PAGE[1], fill="#d6dee5")
    for i, (panel, image) in enumerate(zip(data["panels"], rasters, strict=True)):
        _check(sha256(image).hexdigest() == panel["native"]["png"], "Changed native layer")
        with Image.open(io.BytesIO(image)) as im:
            _check(im.mode == "RGBA" and list(im.size) == panel["bounds"][2:], "Wrong layer size or alpha")
        group = mark(root, "g", id=panel["id"], transform=f"translate({825 * i} 0)")
        mark(group, "rect", x=24, y=22, width=30, height=30, rx=3, fill="#2266cc")
        text(group, 39, 44, panel["id"], 18, "white", "middle")
        text(group, 66, 44, ("181L overview", "Channel detail")[i], 20)
        text(group, 776, 43, ("OpenCASTp  ·  53 lining atoms", "Mouths 1 and 2")[i], 15, "#425e71", "end", 400)
        base = mark(group, "g", transform="translate(0 75)")
        mark(
            base, "image", x=0, y=0, width=800, height=600, **{"xlink:href": PREFIX + base64.b64encode(image).decode()}
        )
        mark(base, "rect", x=24, y=24, width=186, height=40, rx=6, fill="#213747")
        mark(base, "rect", x=38, y=35, width=18, height=18, rx=3, fill=f"#{data['legend']['color']:06x}")
        text(base, 66, 50, data["legend"]["label"], 16, "white", weight=400)
        for spec in panel["labels"]:
            x, y = spec["anchor"]
            end, line = spec["end"]
            side = 1 if end > x else -1
            color = spec["color"]
            projected = spec["text"] == "Asp10 O"
            points = [(x, y), *spec.get("via", []), (end - 18 * side, line), (end, line)]
            for stroke, width in (("white", 4), (color, 1.7)):
                mark(
                    base,
                    "polyline",
                    points=" ".join(f"{a},{b}" for a, b in points),
                    fill="none",
                    stroke=stroke,
                    stroke_width=width,
                    stroke_linejoin="round",
                    stroke_linecap="round",
                )
            mark(base, "circle", cx=x, cy=y, r=4.5, stroke="white", stroke_width=1.5, fill=color)
            mark(
                base,
                "rect",
                x=end + 2 if side > 0 else end - 108,
                y=line - 14,
                width=106,
                height=48 if projected else 28,
                rx=5,
                fill="white",
            )
            anchor = "start" if side > 0 else "end"
            text(base, end + 9 * side, line + 6, spec["text"], 18, color, anchor)
            if projected:
                text(base, end + 9 * side, line + 26, "projected", 15, color, anchor, 400)
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def _proof_paths(folder, ppi):
    stem = folder / str(ppi) / STEM
    return stem.with_suffix(".png"), stem.with_suffix(".svg"), stem.with_suffix(".pdf")


def compose(source, control, folder, *, route_oxygen=False):
    reference, layers = _control(folder, control)
    with load_session(source) as view:
        for ppi in DENSITIES:
            start = perf_counter()
            data = observation(source, view, reference, layers, ppi, route_oxygen=route_oxygen)
            rasters = [(folder / f"{tag}-{ppi}.png").read_bytes() for tag in "AB"]
            svg = artwork(data, rasters)
            image, vector, pdf = _proof_paths(folder, ppi)
            with TemporaryDirectory(dir=folder) as tmp:
                raster = Path(tmp) / "raster.png"
                png = Path(tmp) / "sheet.png"
                proof = Path(tmp) / pdf.name
                # Request the exact pixel grid independently of physical unit rounding.
                width, height = map(str, data["size_px"])
                subprocess.run(
                    ["rsvg-convert", "-d", str(ppi), "-p", str(ppi), "-w", width, "-h", height, "-o", raster],
                    input=svg,
                    check=True,
                )
                with Image.open(raster) as im:
                    _check(
                        list(im.size) == data["size_px"] and im.mode == "RGBA",
                        f"Wrong rendered sheet {im.size}, {im.mode}",
                    )
                    im.save(png, dpi=(ppi, ppi))
                subprocess.run(
                    ["rsvg-convert", "-f", "pdf", "-o", proof],
                    input=svg,
                    check=True,
                    env={**os.environ, "SOURCE_DATE_EPOCH": "0"},
                )
                data["pdf_sha256"] = wall.digest(proof)
                drawn = perf_counter()
                view.export.figure_bundle(
                    output_directory=str(image.parent), stem=STEM, filename=str(png), observation=data
                )
                proof.rename(pdf)
                vector.write_bytes(svg)
            print(f"{ppi} ppi, draw {drawn - start:.3f} s, bundle {perf_counter() - drawn:.3f} s", flush=True)


def embedded(svg):
    root = ET.fromstring(svg)
    images = [node.get(HREF) for node in root.findall(".//{*}image")]
    _check(len(images) == 2 and all(uri.startswith(PREFIX) for uri in images), "Expected two embedded PNGs")
    return [base64.b64decode(uri.removeprefix(PREFIX), validate=True) for uri in images]


def verify(source, control, folder, *, route_oxygen=False):
    reference, layers = _control(folder, control)
    with load_session(source) as original:
        for ppi in DENSITIES:
            start = perf_counter()
            image, vector, pdf = _proof_paths(folder, ppi)
            record = read_figure_evidence(image)
            with load_session(image.with_suffix(".msv")) as view:
                _check(view.export_state() == original.export_state(), "Changed scientific session")
                expected = observation(source, view, reference, layers, ppi, route_oxygen=route_oxygen)
            expected["pdf_sha256"] = wall.digest(pdf)
            _check(wall.canonical(expected) == wall.canonical(record["observation"]), "Changed print observation")
            svg = vector.read_bytes()
            _check(svg == artwork(expected, embedded(svg)), "Changed print artwork")
            with Image.open(image) as im:
                _check(list(im.size) == expected["size_px"] and im.mode == "RGBA", "Wrong sheet size or alpha")
                _check(tuple(round(n) for n in im.info.get("dpi", ())) == (ppi, ppi), "Wrong PNG density")
            print(f"{ppi} ppi verified in {perf_counter() - start:.3f} s")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("compose", "verify"))
    parser.add_argument("source", type=Path)
    parser.add_argument("control", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--route-oxygen", action="store_true", help="Use the separate HOH 230 avoidance proof")
    args = parser.parse_args()
    {"compose": compose, "verify": verify}[args.action](
        args.source, args.control, args.folder, route_oxygen=args.route_oxygen
    )
