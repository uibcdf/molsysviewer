"""Check four 181L proofs against the same scientific source and build a blind comparison."""

import argparse
import base64
import io
import json
from hashlib import sha256
from pathlib import Path

import numpy as np
from devtools.benchmarks import rendering_181l_panels as panels
from devtools.benchmarks import rendering_181l_vector as vector
from devtools.benchmarks.rendering_181l_gallery import SLATE, STYLES
from devtools.benchmarks.rendering_181l_panels import _check, _project
from PIL import Image

from molsysviewer import load_session

# Machado, Oliveira & Fernandes (2009), severity 100, linear sRGB.
# Sources and simulation limits in devguide/performance/181l_gallery_20261218.md.
LUMA = [0.2126, 0.7152, 0.0722]
FILTERS = {
    "grey": [LUMA] * 3,
    "protan": [[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216], [-0.003882, -0.048116, 1.051998]],
    "deutan": [[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413], [-0.011820, 0.042940, 0.968881]],
    "tritan": [[1.255528, -0.076749, -0.178779], [-0.078411, 0.930809, 0.147602], [0.004733, 0.691367, 0.303900]],
}


def _linear(rgb):
    v = np.asarray(rgb) / 255.0
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def simulate(rgb, matrix):
    light = np.clip(_linear(rgb) @ np.asarray(matrix).T, 0, 1)
    display = np.where(light <= 0.0031308, 12.92 * light, 1.055 * light ** (1 / 2.4) - 0.055)
    return np.rint(255 * display).astype(np.uint8)


def _ink(labels):
    result = {}
    for label in labels:
        rgb = list(bytes.fromhex(label["color"][1:]))
        simulated = {name: simulate(rgb, value) for name, value in FILTERS.items()}
        result[label["text"]] = {
            name: round(float(1.05 / (0.05 + _linear(color) @ LUMA)), 3)
            for name, color in dict(rgb=rgb, **simulated).items()
        }
    return result


def _assignments(themes, atoms, lining):
    global_colors, wall = {}, {}
    _check([entry["scope"] for entry in themes] == ["global"] * 4 + ["lining"], "Changed scopes")
    _check([entry["type"] for entry in themes] == ["cartoon"] + ["ball-and-stick"] * 4, "Changed representations")
    for entry in themes:
        target = wall if entry["scope"] == "lining" else global_colors
        for index, rgb in entry["rows"]:
            _check(index not in target and 0 <= rgb <= 0xFFFFFF, "Invalid colour assignment")
            target[index] = rgb
    _check(set(global_colors) == set(range(len(atoms["atom_id"]))) and set(wall) == set(lining), "Changed membership")
    return global_colors, wall


def _colors(name, atoms, lining, themes, reference):
    actual, wall = _assignments(themes, atoms, lining)
    auto, auto_wall = _assignments(reference, atoms, lining)
    _check(wall == auto_wall, "Changed lining colours")
    for row, ref in zip(themes, reference, strict=True):
        _check([a for a, _ in row["rows"]] == [a for a, _ in ref["rows"]], "Changed component")
    slate = SLATE["params"]["value"]
    protein = {i for i, kind in enumerate(atoms["group_type"]) if kind == "amino acid"}
    other = set(actual) - protein
    carbon = {i for i, symbol in enumerate(atoms["element_symbol"]) if symbol == "C"}
    if name == "neutral":
        _check(set(actual.values()) == {slate}, "Uniform assignment changed")
    if name in ("carbon", "selective"):
        _check(all(actual[i] == slate for i in protein & carbon), "Unexpected protein carbon")
        for i in other:
            expected = slate if name == "carbon" and i in carbon else auto[i]
            _check(actual[i] == expected, "Unexpected non-protein colour")
    return dict(nonprotein=len(other), changed=sum(actual[i] != auto[i] for i in other), lining=len(wall))


def _geometry(record):
    return {k: v for k, v in vector._stable(record).items() if k != "png"}


def _alpha(a, b):
    delta = np.abs(a.astype(np.int16) - b)
    return {"changed_px": int(np.count_nonzero(delta)), "max_code": int(delta.max())}


def _samples(sites, pose, atoms, xyz, image):
    """Only qualify a projected centre when all five live picks hit the same source atom."""
    indices = [site["atom"] for site in sites]
    _check(indices == sorted(set(indices)), "Duplicate or disordered sample")
    points = list(_project((xyz[i] for i in indices), pose))
    np.testing.assert_allclose(np.array(points) * 3, [[s["x"], s["y"]] for s in sites], rtol=0, atol=0.001)
    result = []
    for site in sites:
        index = site["atom"]
        if site["hits"] != [index] * 5:
            continue
        x, y = int(site["x"]), int(site["y"])
        patch = np.asarray(image.crop((x - 2, y - 2, x + 3, y + 3)))
        _check(np.all(patch[:, :, 3] > 0), "Empty colour sample")
        alpha = patch[:, :, 3:] / 255.0
        colors = {}
        for name, bg in (("white", [255] * 3), ("navy", [16, 24, 36])):
            composed = np.rint(patch[:, :, :3] * alpha + bg * (1 - alpha))
            rgb = np.median(composed, axis=(0, 1)).astype(int).tolist()
            colors[name] = dict(rgb=rgb, grey=int(simulate(rgb, FILTERS["grey"])[0]))
        identity = [atoms[k][index] for k in ("chain_id", "residue_name", "residue_id", "atom_name")]
        result.append(dict(atom=index, identity=identity, **colors))
    return result


def _evidence(path, layer, atoms, lining, xyz, native):
    folder, tag = path.parent, layer["id"]
    read = vector._read
    probe = read(path / f"{tag}-sites.json")
    standard = read(folder / "auto" / f"{tag}-sites.json")
    _check(probe["sites"] == standard["sites"], "Changed live picks")
    _check(probe["filter"] == standard["filter"] and probe["filter"]["name"] == "smaa", "Unexpected filter")
    _check(_geometry(probe["control"]) == _geometry(layer), "Changed unfiltered pass")
    off = (path / f"{tag}-300-off.png").read_bytes()
    _check(sha256(off).hexdigest() == probe["control"]["png"], "Changed unfiltered PNG")
    with Image.open(io.BytesIO(off)) as current, Image.open(folder / "auto" / f"{tag}-300-off.png") as ref:
        _check(current.mode == "RGBA" and current.size == native.size, "Invalid unfiltered layer")
        _check(current.getchannel("A").tobytes() == ref.getchannel("A").tobytes(), "Changed unfiltered alpha")
    _check(probe["themes"] == read(path / "A-sites.json")["themes"], "Camera-dependent assignments")
    colors = _colors(path.name, atoms, lining, probe["themes"], standard["themes"])
    samples = _samples(probe["sites"], layer["pose"], atoms, xyz, native)
    return dict(assignments=colors, projected=len(probe["sites"]), samples=samples, unfiltered_alpha_equal=True)


def review(folder, q):
    """Verify in a new interpreter without calling a browser or renderer."""
    neutral = q / "2026-12-18-181l-vector-egl"
    control = q / "2026-12-18-181l-panels-egl"
    source = q / "2026-12-18-181l-studio-style-egl/create/work.msv"
    original = vector._read(neutral / "layers.json")
    labels = vector._read(control / "panels.json")["panels"][0]["composition"]["labels"]
    result = {"ink_on_white": _ink(labels), "variants": {}}
    previews = {}
    baseline = {}
    with load_session(source) as view:
        lining = panels.scene(view)["lining"]
        state = view.export_state()
        payload = next(m["payload"] for m in view._build_export_messages() if m["op"] == "load_molsys_payload")
        atoms = payload["atoms"]
        xyz = payload["structures"][0]["coordinates"]
    for name, params in STYLES.items():
        path = folder / name
        files, session = (neutral, source) if name == "neutral" else (path, path / "style.msv")
        with load_session(session) as saved:
            expected = dict(state, whole=dict(state["whole"], params=params))
            _check(saved.export_state() == expected, "Changed session outside colour theme")
        vector.verify(session, control, files)
        run = vector._read(path / "layers.json")
        _check(run["renderer"] == original["renderer"], "Different renderer")
        records = result["variants"][name] = {}
        for layer, ref in zip(run["rasters"], original["rasters"], strict=True):
            _check(_geometry(layer) == _geometry(ref), "Different geometry or illumination")
            tag, ppi = layer["id"], layer["ppi"]
            key = f"{tag}-{ppi}"
            index = "AB".index(tag)
            _, svg, _ = vector._proof_paths(files, ppi)
            data = vector.embedded(svg.read_bytes())[index]
            _check(sha256(data).hexdigest() == layer["png"], "Different native PNG")
            with Image.open(io.BytesIO(data)) as native:
                alpha = np.asarray(native.getchannel("A"))
                if name == "auto":
                    baseline[key] = alpha
                entry = records[key] = {"alpha_vs_auto": _alpha(alpha, baseline[key])}
                if ppi == 300:
                    entry.update(_evidence(path, layer, atoms, lining, xyz, native))
            previews[f"{name}-{key}"] = preview(files, tag, ppi)
    return result, previews


def preview(folder, tag, ppi):
    sheet, _, _ = vector._proof_paths(folder, ppi)
    with Image.open(sheet) as image, io.BytesIO() as out:
        x = 825 * "AB".index(tag)
        bounds = tuple(v * (ppi // 100) for v in (x, 75, x + 800, 675))
        image.crop(bounds).resize((800, 600), Image.Resampling.LANCZOS).save(out, format="PNG")
        return base64.b64encode(out.getvalue()).decode("ascii")


COLOUR_LABELS = {
    "auto": "Automatic",
    "selective": "Slate protein carbons",
    "carbon": "Slate protein and ligand carbons",
    "neutral": "Uniform slate base",
}


def gallery(previews, *, study=1, labels=COLOUR_LABELS):
    """Use the same six pair positions in both four-recipe studies."""
    a, b, c, d = labels
    pairs = [[a, b], [c, d], [d, a], [b, c], [a, c], [b, d]]
    expected = {f"{name}-{tag}-{ppi}" for name in labels for tag in "AB" for ppi in vector.DENSITIES}
    _check(set(previews) == expected, "Missing or unexpected gallery images")
    _check(all(key.isidentifier() for key in labels), "Invalid recipe identifier")
    # Preserve the original offline page byte for byte, including its JS object literal.
    mapping = ", ".join(f"{key}: {json.dumps(value)}" for key, value in labels.items()).replace("<", "\\u003c")
    template = Path(__file__).with_name("181l_gallery.html").read_text()
    template = template.replace("__STUDY__", f"{study:02d}").replace("__LABELS__", "{ " + mapping + " }")
    template = template.replace("__PAIRS__", json.dumps(pairs, separators=(",", ":")))
    return template.replace("__FILTERS__", json.dumps(FILTERS)).replace("__PREVIEWS__", json.dumps(previews))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("references", type=Path)
    args = parser.parse_args()
    metrics, images = review(args.folder, args.references)
    (args.folder / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")
    (args.folder / "gallery.html").write_text(gallery(images))
