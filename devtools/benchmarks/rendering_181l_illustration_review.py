"""Verify native illustration settings and compare luminosity on matched 181L views."""

import argparse
import io
import json
from hashlib import sha256
from pathlib import Path

import numpy as np
from devtools.benchmarks import rendering_181l_gallery_review as colour
from devtools.benchmarks import rendering_181l_vector as vector
from devtools.benchmarks.rendering_181l_illustration import PRINT, TRIALS, recipe
from devtools.benchmarks.rendering_181l_panels import _check
from PIL import Image, ImageFilter

LABELS = {
    "selective": "Slate protein carbons",
    "combined": "Fill and dark outlines",
    "pearl": "Fill and light outlines",
    "auto": "Automatic",
}
OUTLINE_LABELS = {
    "combined": "Dark · all surfaces",
    "opaque": "Dark · opaque only",
    "pearl": "Light · all surfaces",
    "pearl_opaque": "Light · opaque only",
}


def validate_pass(layer, baseline, name):
    """Settings sampled during the last tracing step must agree with the requested treatment."""
    art = layer["illustration"]
    spec = recipe(name)
    params = spec["outline"]
    ppi = str(layer["ppi"])
    scale = spec["scales"][ppi]
    active = params and not spec["ignoreOutline"]
    expected = dict(
        light=[
            dict(
                inclination=150, azimuth=320, color=0xFFFFFF, intensity=spec["fill"]["diffuse"] if spec["fill"] else 0.6
            )
        ],
        ambientIntensity=spec["fill"]["ambient"] if spec["fill"] else 0.4,
        ambientColor=0xFFFFFF,
        outline=dict(name="on", params=dict(params, scale=scale)) if params else dict(name="off", params={}),
        ignoreOutline=spec["ignoreOutline"],
        antialiasing=dict(name="smaa", params=dict(edgeThreshold=0.1, maxSearchSteps=16)),
        pixelRatio=1,
        radius=scale - 1 if active else None,
        transparent=params["includeTransparent"] if active else None,
    )
    _check(art == expected, "Unexpected renderer or outline state")
    geometry = colour._geometry(layer)
    del geometry["illustration"]
    _check(geometry == colour._geometry(baseline), "Changed pass geometry, cut or sampling")
    if name == "ignored":
        _check(layer["png"] == baseline["png"], "Ignored outline changed the image")


def _grey(image, background):
    page = Image.new("RGB", image.size, background)
    page.paste(image, mask=image.getchannel("A"))
    return colour.simulate(np.asarray(page), colour.FILTERS["grey"])[:, :, 0]


def _masks(sites, baseline):
    """Measure the same neighbourhoods in every image, including the unmodified control."""
    iy, ix = np.indices((600, 800))
    groups = {"benzene": [], "lining": [], "water": []}
    for site in sites:
        atom = site["atom"]
        if site["hits"] != [atom] * 5:
            continue
        if atom in (1303, 1304):
            group = "benzene"
        elif atom < 1289:
            group = "lining"
        elif atom >= 1305:
            group = "water"
        else:
            continue
        groups[group].append((site["x"] / 3, site["y"] / 3))
    _check([len(groups[key]) for key in ("benzene", "lining")] == [2, 4], "Changed visible sites")
    masks = {}
    for key, centers in groups.items():
        mask = np.zeros_like(iy, dtype=bool)
        for x, y in centers:
            mask |= (ix + 0.5 - x) ** 2 + (iy + 0.5 - y) ** 2 <= 8**2
        masks[key] = mask
    ink = baseline.getchannel("A").point(lambda a: 255 if a >= 16 else 0)
    masks["silhouette"] = np.asarray(ink.filter(ImageFilter.MaxFilter(5))) != np.asarray(
        ink.filter(ImageFilter.MinFilter(5))
    )
    return masks


def measure(image, masks):
    result = {}
    for paper, background in (("white", "#ffffff"), ("navy", "#101824")):
        grey = _grey(image, background)
        gradient = np.hypot(*np.gradient(grey.astype(float)))
        result[paper] = {
            key: dict(
                mean_gradient=round(float(gradient[mask].mean()), 3),
                range_10_90=[float(n) for n in np.percentile(grey[mask], [10, 90])],
            )
            for key, mask in masks.items()
        }
    return result


def _layer(folder, tag, ppi, printed):
    if printed:
        _, svg, _ = vector._proof_paths(folder, ppi)
        return vector.embedded(svg.read_bytes())["AB".index(tag)]
    return (folder / f"{tag}-{ppi}.png").read_bytes()


def review(folder, gallery, board):
    original = vector._read(gallery / "selective/layers.json")
    reference = {(p["id"], p["ppi"]): p for p in original["rasters"]}
    previews, metrics, masks = {}, {}, {}
    for name in ("selective", "auto", *TRIALS):
        path = (folder if name in TRIALS else gallery) / name
        printed = name in PRINT or name in ("auto", "selective")
        if printed:
            source = gallery / (name if name not in TRIALS else "selective") / "style.msv"
            vector.verify(source, board, path)
        run = vector._read(path / "layers.json")
        _check(run["renderer"] == original["renderer"], "Changed renderer")
        passes = run["rasters"]
        densities = vector.DENSITIES if printed else [300]
        _check([(p["id"], p["ppi"]) for p in passes] == [(t, d) for t in "AB" for d in densities], "Wrong pass set")
        metrics[name] = {}
        for layer in passes:
            tag, ppi = layer["id"], layer["ppi"]
            key = f"{tag}-{ppi}"
            base = reference[tag, ppi]
            if name in TRIALS:
                validate_pass(layer, base, name)
            if printed:
                previews[f"{name}-{key}"] = colour.preview(path, tag, ppi)
            sites = vector._read(gallery / f"selective/{tag}-sites.json")
            sample = vector._read(path / f"{tag}-sites.json")
            _check(sample["sites"] == sites["sites"], "Changed projected positions or canvas picks")
            if name in TRIALS:
                _check(sample["themes"] == sites["themes"], "Changed assignments or atom membership")
            native = _layer(path, tag, ppi, printed)
            _check(sha256(native).hexdigest() == layer["png"], "Different rendered layer")
            with Image.open(io.BytesIO(native)) as image:
                _check(image.mode == "RGBA" and image.size == (ppi * 8, ppi * 6), "Unexpected native resolution")
                small = image.resize((800, 600), Image.Resampling.LANCZOS)
            if name == "selective":
                masks[key] = _masks(sites["sites"], small)
            metrics[name][key] = measure(small, masks[key])

    def page(study, labels):
        selected = {key: value for key, value in previews.items() if key.split("-")[0] in labels}
        return colour.gallery(selected, study=study, labels=labels)

    return metrics, page(2, LABELS), page(3, OUTLINE_LABELS)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("folder", "gallery", "board"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    metrics, page, outlines = review(args.folder, args.gallery, args.board)
    (args.folder / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")
    (args.folder / "gallery.html").write_text(page)
    (args.folder / "outlines.html").write_text(outlines)
