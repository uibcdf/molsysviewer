"""Prepare and check the editable 181L Blender experiment in development Python."""

import argparse
import json
import math
from pathlib import Path

import numpy as np
from devtools.benchmarks import portable_scene as portable
from devtools.benchmarks import rendering_181l_wall_transfer as transfer
from devtools.benchmarks.rendering_181l import digest

FORMAT = "molsysviewer.181l-blender@1"
# Proper rotation about X, from the frozen world axes to Blender Z-up.
BASIS = np.asarray(((1, 0, 0), (0, 0, -1), (0, 1, 0)))


def _require(ok, description):
    if not ok:
        raise ValueError(description)


def _mesh(model, buffer, index, center):
    node = model["nodes"][index]
    transform = np.asarray(node["matrix"]).reshape((4, 4), order="F")
    # The 181L native exporter has already tessellated its instanced
    # representations. This importer supports its recorded translation.
    _require(
        np.array_equal(transform[:3, :3], np.eye(3)) and np.array_equal(transform[:3, 3], -np.asarray(center)),
        "Unexpected native node transform",
    )
    (primitive,) = model["meshes"][node["mesh"]]["primitives"]
    _require(primitive["mode"] == 4, "Expected one triangle primitive")

    def accessor(field, kind, component, dtype, width, attribute=True):
        index = primitive["attributes"][field] if attribute else primitive[field]
        mem = transfer._attribute(model, buffer, index, kind, component, np.dtype(dtype).itemsize * width)
        return np.frombuffer(mem, dtype=dtype).reshape(-1, width)

    return (
        accessor("POSITION", "VEC3", 5126, "<f4", 3),
        accessor("NORMAL", "VEC3", 5126, "<f4", 3),
        accessor("indices", "SCALAR", 5125, "<u4", 1, attribute=False).reshape(-1, 3),
        accessor("COLOR_0", "VEC4", 5121, "u1", 4),
    )


def prepare(package, projection, geometry, out, *, angstrom_per_unit):
    _require(math.isfinite(angstrom_per_unit) and 0.01 <= angstrom_per_unit <= 100, "Invalid Å per Blender unit")
    report = transfer.compare(package, projection, geometry)
    frozen = portable.read_package(package)
    native = json.loads((geometry / "native.json").read_text())
    model, buffer = transfer.read_glb(geometry / "native.glb")
    arrays = {}
    rows = []
    for row in native["clipped"]:
        for index in range(row["first"], row["first"] + row["count"]):
            xyz, normals, faces, colors = _mesh(model, buffer, index, native["center"])
            if index == report["wall_node"]:
                xyz = np.fromfile(geometry / "positions.f32le", dtype="<f4").reshape(-1, 3)
                normals = np.fromfile(geometry / "normals.f32le", dtype="<f4").reshape(-1, 3)
                faces = np.fromfile(geometry / "triangles.u32le", dtype="<u4").reshape(-1, 3)
            _require(
                len(xyz) == len(normals) == len(colors)
                and faces.max() < len(xyz)
                and np.isfinite(xyz).all()
                and np.isfinite(normals).all(),
                "Incomplete source mesh",
            )
            for name, array in zip(
                ("positions", "normals", "faces", "colors"), (xyz, normals, faces, colors), strict=True
            ):
                arrays[f"{index}_{name}"] = array
            samples = [0, len(xyz) // 2, len(xyz) - 1]
            rows.append(
                {
                    "index": index,
                    "scope": row["scope"],
                    "owner": row["owner"],
                    "representation": row["representation"],
                    "ordinal": row["ordinal"],
                    "vertices": len(xyz),
                    "triangles": len(faces),
                    "samples": (xyz[samples] - native["center"]).tolist(),
                    "normal": normals[0].tolist(),
                }
            )
    # Ordered non-coplanar positions of chain A Asp10 are a handedness witness.
    landmarks = {
        atom[3]: i
        for i in range(len(frozen.coordinates))
        if (atom := portable.identity(frozen.atoms, i))[:3] == ["A", "10", "ASP"]
    }
    witness = [landmarks[k] for k in ("CA", "N", "C", "CB")]
    section = frozen.scene["structure"]["section"]
    scene = {
        "format": FORMAT,
        "source_hashes": {
            "package": digest(package),
            "projection": digest(projection),
            "geometry": digest(geometry / "native.glb"),
            "mapping": digest(geometry / "native.json"),
        },
        "world_from_source": BASIS.tolist(),
        "origin_angstrom": native["center"],
        "angstrom_per_unit": angstrom_per_unit,
        "scene": frozen.scene,
        "atoms": frozen.atoms,
        "bonds": frozen.bonds,
        "coordinates_angstrom": frozen.coordinates,
        "source_anchors_px": frozen.observation["scene"]["anchors_px"],
        "lining_identities": [
            portable.identity(frozen.atoms, i) for i in frozen.scene["channel"]["lining"]["atom_indices"]
        ],
        "chiral_witness": witness,
        "meshes": rows,
        "expected": {
            "wall_areas": {key: value["area_angstrom2"] for key, value in report["areas"].items()},
            "retained_centres": [
                sum(portable.retains(section, x, invert=invert) for x in frozen.coordinates) for invert in (False, True)
            ],
        },
    }
    out.mkdir()
    np.savez(out / "geometry.npz", **arrays)
    scene["geometry_sha256"] = digest(out / "geometry.npz")
    (out / "input.json").write_bytes(portable.json_bytes(scene))


def verify(packet, receipt):
    ready = json.loads(packet.read_text())
    got = json.loads(receipt.read_text())
    _require(got["format"] == FORMAT and got["embedded_sha256"] == digest(packet), "Changed embedded input")
    _require(got["external_dependencies"] == [], "Blender project refers to external assets or scripts")
    scale = ready["angstrom_per_unit"]
    basis = np.asarray(ready["world_from_source"])
    origin = np.asarray(ready["origin_angstrom"])
    scene = ready["scene"]
    coords = np.asarray(ready["coordinates_angstrom"])
    world = (coords - origin) @ basis.T / scale
    _require(
        got["angstrom_per_unit"] == scale and got["camera_size"] == scene["size_px"], "Changed units or output size"
    )
    _require(got["lining_identities"] == ready["lining_identities"], "Changed lining identities")
    _require(got["anchor_indices"] == [x["atom_indices"] for x in scene["labels"]], "Changed source label anchors")
    _require(
        np.allclose(got["perspective_px"], ready["source_anchors_px"], atol=0.05, rtol=0),
        "Perspective camera no longer matches the frozen observation",
    )
    camera = scene["camera"]
    center = np.asarray(camera["target"])
    forward = np.asarray(portable.unit_direction(center - camera["position"]))
    right = np.cross(forward, camera["up"])
    right /= np.linalg.norm(right)
    up = np.cross(right, forward)
    width, height = scene["size_px"]
    pixels_per_angstrom = height / (2 * math.dist(center, camera["position"]) * math.tan(camera["fov"] / 2))
    expected_ortho = [
        [width / 2 + (p - center) @ right * pixels_per_angstrom, height / 2 - (p - center) @ up * pixels_per_angstrom]
        for p in map(np.asarray, (label["anchor_point"] for label in scene["labels"]))
    ]
    _require(np.allclose(got["orthographic_px"], expected_ortho, atol=0.05, rtol=0), "Wrong orthographic framing")
    landmarks = np.asarray(got["chiral_world"])
    expected = world[ready["chiral_witness"]]
    _require(np.allclose(landmarks, expected, rtol=0, atol=2e-6), "Changed coordinate basis or origin")
    volume = np.linalg.det(landmarks[1:] - landmarks[0]) * scale**3
    source = coords[ready["chiral_witness"]]
    _require(
        math.isclose(volume, np.linalg.det(source[1:] - source[0]), abs_tol=1e-4, rel_tol=0),
        "Mirrored or rescaled chiral landmark",
    )
    planes = [scene["structure"]["section"], *(m["plane"] for m in scene["channel"]["mouths"])]
    for expected, actual in zip(planes, got["planes"], strict=True):
        _require(
            expected["retained_side"] == actual["retained_side"]
            and actual["scope"] == expected["scope"]
            and np.allclose(actual["position"], (expected["point"] - origin) @ basis.T / scale, atol=2e-6, rtol=0)
            and np.allclose(actual["normal"], np.asarray(expected["normal"]) @ basis.T, atol=2e-6, rtol=0),
            "Changed plane scope, side, position or orientation",
        )
    _require(
        got["retained_centres"] == ready["expected"]["retained_centres"],
        "Inversion changed the atom selection contract",
    )
    for expected, actual in zip(ready["meshes"], got["sources"], strict=True):
        for field in ("index", "scope", "owner", "representation", "ordinal", "vertices", "triangles"):
            _require(expected[field] == actual[field], f"Changed source mesh {field}")
        _require(np.allclose(actual["samples"], expected["samples"], atol=4e-6, rtol=0), "Moved source mesh")
        _require(
            np.allclose(actual["normal"], np.asarray(expected["normal"]) @ basis.T, atol=5e-4, rtol=0),
            "Changed source normal",
        )
    _require(
        math.isclose(got["wall_alpha"], scene["channel"]["wall"]["opacity"], rel_tol=0, abs_tol=1e-7),
        "Changed native wall opacity",
    )
    a, b, recovered = got["states"]
    _require(
        a == recovered and a["inverted"] is False and b["inverted"] is True,
        "Inversion did not restore the initial state",
    )
    _require(a["wall"] == b["wall"] and a["indices"] == b["indices"], "Inversion changed the wall or its scope")
    _require(
        a["indices"] == [x["index"] for x in ready["meshes"] if x["scope"] == "structure"], "Incomplete structural view"
    )
    for key, actual in got["wall_areas"].items():
        _require(
            math.isclose(actual, ready["expected"]["wall_areas"][key], rel_tol=0, abs_tol=0.002),
            f"Wrong wall area after {key}",
        )
    _require(set(got["wall_areas"]) == set(ready["expected"]["wall_areas"]), "A mouth control is missing")
    _require(a["structure"] != b["structure"], "Structural cut did not change geometry")
    for initial, inverted in zip(a["structure"], b["structure"], strict=True):
        full = initial["source_area"]
        _require(
            inverted["source_area"] == full
            and abs(initial["area"] + inverted["area"] - full) < max(0.002, full * 1e-5)
            and initial["wrong_side_vertices"] == inverted["wrong_side_vertices"] == 0,
            "Structural cuts are not complementary half-spaces",
        )
    return got


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    producer = actions.add_parser("prepare")
    for name in ("package", "projection", "geometry", "out"):
        producer.add_argument(name, type=Path)
    producer.add_argument("--angstrom-per-unit", type=float, default=10)
    receiver = actions.add_parser("verify")
    receiver.add_argument("packet", type=Path)
    receiver.add_argument("receipt", type=Path)
    args = parser.parse_args()
    if args.action == "prepare":
        prepare(args.package, args.projection, args.geometry, args.out, angstrom_per_unit=args.angstrom_per_unit)
    else:
        verify(args.packet, args.receipt)
