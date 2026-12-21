"""Freeze and verify the measured TcTIM Blender comparison."""

import argparse
import json
from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np
from devtools.benchmarks import tctim_illustration, tctim_plot
from devtools.benchmarks.rendering_181l import canonical, digest
from devtools.benchmarks.rendering_181l_blender import BASIS, _mesh
from devtools.benchmarks.rendering_181l_wall_transfer import read_glb

FORMAT = "molsysviewer.tctim-blender@1"
SVG = "http://www.w3.org/2000/svg"


def _require(condition, description):
    if not condition:
        raise ValueError(description)


def _plot(source, observation, rows):
    original = ET.parse(source).getroot()
    left, top, width, height = observation["plot"]
    plot = ET.Element(
        "svg",
        xmlns=SVG,
        viewBox=f"{left} {top} {width} {height}",
        width=str(width),
        height=str(height),
        **{"font-family": original.attrib["font-family"]},
    )
    ET.SubElement(plot, "title").text = "1TCD minimum interchain Cα distances · source frame 0"
    for item in original:
        tag = item.tag.removeprefix("{" + SVG + "}")
        if tag in {"title", "image"}:
            continue
        item.tag = tag
        for child in item:
            child.tag = child.tag.removeprefix("{" + SVG + "}")
        plot.append(item)
    dots = {int(item.attrib["id"].removeprefix("atom-")): item for item in plot.findall("circle")}
    linked = {row["atom"]: row for row in observation["samples"] if row["status"] == "shown"}
    _require(len(plot.findall("circle")) == 68 and dots.keys() == linked.keys(), "Plot sites did not recover")
    for row in rows:
        atom = row["atom"]
        dot, sample = dots[atom], linked[atom]
        _require(
            dot.attrib["fill"] == f"#{row['color']:06x}"
            and (int(dot.attrib["cx"]), int(dot.attrib["cy"])) == (sample["x"], sample["y"])
            and dot.find("title").text.endswith(f": {row['distance']} Å"),
            f"Changed linked plot mark for atom {atom}",
        )
    return ET.tostring(plot, encoding="utf-8", xml_declaration=True)


def _contacts(session, fixture, xyz, atoms, plot):
    import molsysviewer as msv

    with msv.load_session(session) as view:
        analysis = view.interactions.get_analysis(fixture["report"]["analysis_name"])
        contacts = tctim_plot._contacts(analysis, fixture["report"])
    ordered = []
    for pair, (query_row, relation, distance) in sorted(contacts.items(), key=lambda item: item[1][0]):
        a, b = sorted(pair, key=lambda i: atoms["chain_id"][i])
        _require(
            [atoms["chain_id"][i] for i in (a, b)] == ["A", "B"]
            and all(atoms["atom_name"][i] == "CA" for i in (a, b))
            and 0 < distance <= 8
            and abs(np.linalg.norm(xyz[a] - xyz[b]) - distance) < 1e-10,
            f"Changed measured relation {relation}",
        )
        ordered.append(dict(atoms=[a, b], query_row=query_row, relation=relation, distance=distance))
    linked = {row["atom"]: row for row in plot["samples"] if row["status"] == "shown"}
    for row in fixture["rows"]:
        atom, partner = row["atom"], row["partner"]
        expect = min(
            (contact["distance"], next(i for i in contact["atoms"] if i != atom))
            for contact in ordered
            if atom in contact["atoms"]
        )
        contact = ordered[linked[atom]["query_row"]]
        _require(
            expect == (row["distance"], partner)
            and set(contact["atoms"]) == {atom, partner}
            and contact["relation"] == linked[atom]["relation"]
            and linked[atom]["partner"] == partner,
            f"Changed minimum or plot linkage for atom {atom}",
        )
    return ordered


def _opaque_faces(positions, normals, faces, colors):
    alpha = colors[faces, 3]
    _require(
        np.isin(alpha, (0, 255)).all() and (alpha == alpha[:, :1]).all(),
        "The native cartoon requires a uniform binary mask per triangle",
    )
    shown = faces[alpha[:, 0] == 255]
    _require(len(shown) > 0, "No visible native cartoon triangles")
    indices, compact = np.unique(shown, return_inverse=True)
    return positions[indices], normals[indices], compact.astype("<u4").reshape(-1, 3), colors[indices]


def prepare(data, fixture_path, native, output):
    """Freeze verified science, native cartoon buffers and editable Cα sites."""
    source, scalar, original = tctim_illustration.inputs(data)
    scene = json.loads(fixture_path.read_text())
    _require(fixture_path.read_bytes() == canonical(tctim_illustration.fixture(data)), "Changed measured fixture")
    plot = tctim_plot.verify(source, scalar / "ordinary.png", original)["observation"]
    session = scalar / "distances.msv"
    receipt = json.loads((native / "native.json").read_text())
    glb = native / "cartoon.glb"
    _require(
        receipt["scene_sha256"] == digest(fixture_path)
        and receipt["glb_sha256"] == digest(glb)
        and receipt["frame"] == 0
        and receipt["atomCount"] == 3983
        and receipt["canvas"] == [800, 600]
        and all(receipt["camera"][key] == value for key, value in scene["camera"].items()),
        "Native control lost the scene, geometry, frame or camera",
    )
    payload = next(m["payload"] for m in scene["messages"] if m["op"] == "load_molsys_payload")
    atoms = payload["atoms"]
    (structure,) = payload["structures"]
    xyz = np.asarray(structure["coordinates"])
    contacts = _contacts(session, scene, xyz, atoms, plot)
    native_sites = {row["atom"]: row for row in receipt["sites"]}
    sites = []
    _require(len(receipt["sites"]) == len(native_sites) == len(scene["rows"]) == 68, "Incomplete scalar geometry")
    for row in scene["rows"]:
        atom = row["atom"]
        native_row = native_sites[atom]
        _require(
            native_row["chain"] == row["chain"] == atoms["chain_id"][atom]
            and row["color"] == native_row["color"]
            and native_row["radius"] == 1.7
            and np.allclose(native_row["xyz"], xyz[atom], atol=8e-6, rtol=0)
            and all(0 <= p < bound for p, bound in zip(native_row["point"], receipt["canvas"], strict=True)),
            f"Changed native coordinate, material or size for atom {atom}",
        )
        sites.append(
            row
            | {
                "xyz": xyz[atom].tolist(),
                "radius": native_row["radius"],
                "screen": native_row["point"],
                "residue": atoms["residue_name"][atom] + str(atoms["residue_id"][atom]),
            }
        )

    model, buffer = read_glb(glb)
    center = np.asarray(receipt["center"])
    scale = 10.0
    _require(len(model["nodes"]) == receipt["exported"] == 2, "Unexpected TcTIM cartoon mesh count")
    meshes, masks, arrays = [], [], {}
    for index in range(len(model["nodes"])):
        positions, normals, faces, colors = _mesh(model, buffer, index, center)
        _require(
            len(positions) == len(normals) == len(colors)
            and np.isfinite(positions).all()
            and np.isfinite(normals).all()
            and faces.max() < len(positions),
            "Incomplete native cartoon mesh",
        )
        total = len(faces)
        positions, normals, faces, colors = _opaque_faces(positions, normals, faces, colors)
        masks.append({"index": index, "native_triangles": total, "hidden_triangles": total - len(faces)})
        for name, value in zip(
            ("positions", "normals", "faces", "colors"), (positions, normals, faces, colors), strict=True
        ):
            arrays[f"{index}_{name}"] = value
        meshes.append({"index": index, "vertices": len(positions), "triangles": len(faces)})
    output.mkdir()
    np.savez(output / "geometry.npz", **arrays)
    svg = output / "plot.svg"
    svg.write_bytes(_plot(original / f"{tctim_plot.STEM}.svg", plot, scene["rows"]))
    packet = {
        "format": FORMAT,
        "scene": {
            "source": {"pdb_id": "1TCD", "frame": 0, "source_frame": 0, "session_sha256": digest(session)},
            "camera": receipt["camera"],
            "size_px": receipt["canvas"],
        },
        "provenance": {
            "interface_sha256": digest(source),
            "fixture_sha256": digest(fixture_path),
            "native_sha256": digest(native / "native.json"),
            "cartoon_sha256": digest(glb),
            "original_plot_sha256": digest(original / f"{tctim_plot.STEM}.svg"),
        },
        "science": {
            "observation": scene["report"],
            "contacts": contacts,
            "sites": sites,
            "scale": {
                "range": scene["range"],
                "unit": scene["unit"],
                "legend": scene["legend"],
                "palette": scene["palette"],
            },
            "plot_samples": plot["samples"],
        },
        "meshes": meshes,
        "native_masks": masks,
        "origin_angstrom": center.tolist(),
        "angstrom_per_unit": scale,
        "world_from_source": BASIS.tolist(),
        "geometry_sha256": digest(output / "geometry.npz"),
        "plot_sha256": digest(svg),
    }
    (output / "input.json").write_bytes(canonical(packet))
    return packet


def verify(packet, receipt):
    expected = json.loads(packet.read_text())
    actual = json.loads(receipt.read_text())
    science = expected["science"]
    _require(
        actual["format"] == expected["format"] == FORMAT
        and actual["embedded_sha256"] == digest(packet)
        and actual["source"] == expected["scene"]["source"]
        and actual["external_dependencies"] == []
        and actual["plot_sha256"] == expected["plot_sha256"]
        and actual["contacts"] == len(science["contacts"]) == 103
        and actual["angstrom_per_unit"] == expected["angstrom_per_unit"]
        and actual["meshes"] == expected["meshes"],
        "The project did not recover its portable science, plot, units or geometry",
    )
    _require(len(actual["sites"]) == len(science["sites"]) == 68, "A scalar site is missing")
    for site, read in zip(science["sites"], actual["sites"], strict=True):
        atom = site["atom"]
        _require(
            all(site[key] == read[key] for key in ("atom", "chain", "residue", "distance", "partner", "color"))
            and read["material_color"] == site["color"]
            and np.allclose(site["xyz"], read["xyz"], atol=8e-6, rtol=0)
            and abs(site["radius"] - read["radius"]) < 1e-6
            and np.allclose(site["screen"], read["screen"], atol=0.05, rtol=0),
            f"Blender changed the site identity, geometry, camera or material for atom {atom}",
        )
    return actual


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    prep = commands.add_parser("prepare")
    for name in ("data", "fixture", "native", "output"):
        prep.add_argument(name, type=Path)
    check = commands.add_parser("verify")
    check.add_argument("packet", type=Path)
    check.add_argument("receipt", type=Path)
    args = parser.parse_args()
    if args.action == "prepare":
        prepare(args.data, args.fixture, args.native, args.output)
    else:
        verify(args.packet, args.receipt)
