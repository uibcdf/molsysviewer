"""Compare direct wall transfer with the native Mol* GLB on the frozen 181L frame."""

import argparse
import json
import math
import struct
from pathlib import Path

from devtools.benchmarks import portable_scene as portable
from devtools.benchmarks import rendering_181l as baseline
from devtools.benchmarks.rendering_181l_scene_package import REFERENCE, verify_against_reference

VECTOR = struct.Struct("<3f")
FACE = struct.Struct("<3I")
RETAINED_GPU = "RTX 2080 Ti"
ARTIFACTS = {"native.glb", "positions.f32le", "normals.f32le", "triangles.u32le", "clipped.png", "uncut.png"}


def fixture(data, package):
    import molsysviewer as msv

    scene = verify_against_reference(data, package).scene
    session = data / REFERENCE / f"{baseline.PUBLICATION}.msv"
    with msv.load_session(session) as view:
        messages = [
            m
            for m in view._build_export_messages()
            if m["op"] not in {"set_addon_runtime_summary", "set_addon_context_items"}
        ]
    return {
        "package_sha256": baseline.digest(package),
        "camera": scene["camera"],
        "wallTag": scene["channel"]["tag"],
        "region": scene["channel"]["lining"]["id"],
        "anchor": scene["labels"][0]["anchor_point"],
        "messages": messages,
    }


def _check(ok, message):
    if not ok:
        raise ValueError(message)


def read_glb(path):
    """Read the two chunks written by the pinned Mol* exporter."""
    _check(path.stat().st_size < 64 * 1024 * 1024, "Unexpected GLB size")
    blob = path.read_bytes()
    _check(len(blob) >= 28 and struct.unpack_from("<4sII", blob) == (b"glTF", 2, len(blob)), "Invalid GLB header")
    size, tag = struct.unpack_from("<I4s", blob, 12)
    _check(tag == b"JSON" and size % 4 == 0 and 20 + size + 8 <= len(blob), "Invalid GLB JSON chunk")
    model = json.loads(blob[20 : 20 + size])
    length, tag = struct.unpack_from("<I4s", blob, 20 + size)
    _check(tag == b"BIN\x00" and length + 28 + size == len(blob), "Invalid GLB binary chunk")
    (buffer,) = model["buffers"]
    _check(set(buffer) == {"byteLength"} and 0 <= length - buffer["byteLength"] <= 3, "Invalid embedded GLB buffer")
    return model, memoryview(blob)[28 + size : 28 + size + buffer["byteLength"]]


def _attribute(model, buffer, index, kind, component, element_bytes):
    item = model["accessors"][index]
    view = model["bufferViews"][item["bufferView"]]
    _check(
        "sparse" not in item
        and item["type"] == kind
        and item["componentType"] == component
        and view["buffer"] == 0
        and view.get("byteStride", element_bytes) == element_bytes,
        "Unsupported wall accessor",
    )
    start = view.get("byteOffset", 0) + item.get("byteOffset", 0)
    size = item["count"] * element_bytes
    _check(
        0 < size <= view["byteLength"]
        and item.get("byteOffset", 0) + size <= view["byteLength"]
        and 0 <= start < start + size <= len(buffer),
        "Wall accessor exceeds embedded buffer",
    )
    return buffer[start : start + size]


def wall_geometry(model, buffer, node_index, center):
    """Read this single Mol* mesh and undo the recorded world recentering."""
    node = model["nodes"][node_index]
    matrix = node["matrix"]
    expected = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, *(-x for x in center), 1]
    _check(matrix == expected, "GLB wall node has the wrong recentering transform")
    (primitive,) = model["meshes"][node["mesh"]]["primitives"]
    _check(primitive["mode"] == 4, "Expected triangles in the GLB wall")
    attributes = primitive["attributes"]
    local = VECTOR.iter_unpack(_attribute(model, buffer, attributes["POSITION"], "VEC3", 5126, 12))
    positions = [
        tuple(p + shift + origin for p, shift, origin in zip(v, matrix[12:15], center, strict=True)) for v in local
    ]
    normals = list(VECTOR.iter_unpack(_attribute(model, buffer, attributes["NORMAL"], "VEC3", 5126, 12)))
    faces = list(FACE.iter_unpack(_attribute(model, buffer, primitive["indices"], "SCALAR", 5125, 4)))
    colors = _attribute(model, buffer, attributes["COLOR_0"], "VEC4", 5121, 4)
    _check(len(colors) == 4 * len(positions), "Wrong GLB wall color count")
    return positions, normals, faces, set(colors[3::4]), model["materials"][primitive["material"]]["alphaMode"]


def _offset(point, origin):
    return [p - q for p, q in zip(point, origin, strict=True)]


def _clip_polygon(polygon, plane):
    if not polygon:
        return []
    sign = 1 if plane["retained_side"] == "negative" else -1

    def distance(point):
        return sign * math.fsum(x * y for x, y in zip(_offset(point, plane["point"]), plane["normal"], strict=True))

    a = polygon[-1]
    da = distance(a)
    clipped = []
    for b in polygon:
        db = distance(b)
        if (da <= 0) != (db <= 0):
            fraction = da / (da - db)
            clipped.append(tuple(x + fraction * (y - x) for x, y in zip(a, b, strict=True)))
        if db <= 0:
            clipped.append(b)
        a, da = b, db
    return clipped


def _triangle_area(a, b, c):
    x, y, z = _offset(b, a)
    u, v, w = _offset(c, a)
    return math.hypot(y * w - z * v, z * u - x * w, x * v - y * u) / 2


def clipped_area(positions, faces, planes):
    """Measure the cut wall surface without generating artificial caps."""
    areas = []
    for face in faces:
        polygon = [positions[i] for i in face]
        for plane in planes:
            polygon = _clip_polygon(polygon, plane)
        if len(polygon) >= 3:
            areas.extend(_triangle_area(polygon[0], a, b) for a, b in zip(polygon[1:], polygon[2:]))
    return {"triangles": sum(area > 0 for area in areas), "area_angstrom2": math.fsum(areas)}


def _check_planes(actual, expected, label):
    _check(len(actual) == len(expected), f"Missing or extra plane on {label}")
    for native, saved in zip(actual, expected, strict=True):
        _check(native["invert"] is (saved["retained_side"] == "nonnegative"), f"Wrong retained side on {label}")
        for key, tolerance in [("point", 1e-4), ("normal", 1e-5)]:
            _check(
                all(
                    math.isclose(x, y, rel_tol=0, abs_tol=tolerance)
                    for x, y in zip(native[key], saved[key], strict=True)
                ),
                f"Wrong {key} on {label}",
            )


def structural_crossings(model, buffer, structural_nodes, center, plane):
    """Classify tessellated GLB faces against the world-space section."""
    import numpy as np

    totals = dict(retained=0, crossed=0, removed=0)
    for index in structural_nodes:
        node = model["nodes"][index]
        transform = np.asarray(node["matrix"], dtype=np.float64).reshape((4, 4), order="F")
        _check(
            np.array_equal(transform[3], [0, 0, 0, 1]) and np.isfinite(transform).all(), "Invalid structure transform"
        )
        for primitive in model["meshes"][node["mesh"]]["primitives"]:
            _check(primitive["mode"] == 4, "Expected tessellated molecular triangles")
            positions = np.frombuffer(
                _attribute(model, buffer, primitive["attributes"]["POSITION"], "VEC3", 5126, 12), dtype="<f4"
            ).reshape((-1, 3))
            indices = np.frombuffer(
                _attribute(model, buffer, primitive["indices"], "SCALAR", 5125, 4), dtype="<u4"
            ).reshape((-1, 3))
            world = positions @ transform[:3, :3].T + transform[:3, 3] + center
            distance = (world - plane["point"]) @ np.asarray(plane["normal"], dtype=np.float64)
            retained = distance < 0 if plane["retained_side"] == "negative" else distance >= 0
            vertices_inside = retained[indices].sum(axis=1)
            totals["retained"] += int(np.count_nonzero(vertices_inside == 3))
            totals["removed"] += int(np.count_nonzero(vertices_inside == 0))
            totals["crossed"] += int(np.count_nonzero((vertices_inside == 1) | (vertices_inside == 2)))
    return totals


def _check_files(folder, hashes):
    _check(
        set(hashes) == ARTIFACTS and all(baseline.digest(folder / f) == h for f, h in hashes.items()),
        "Changed native evidence",
    )


def compare(package, projection, folder, *, repeat=None):
    """Check native object mappings and reconstruct the wall with the explicit cuts."""
    import numpy as np
    from PIL import Image, ImageChops

    frozen = portable.read_package(package)
    scene = frozen.scene
    record = json.loads((folder / "native.json").read_text())
    # The projected messages and geometry share the archived package identity.
    stimulus = json.loads(projection.read_text())
    (payload,) = [m["payload"] for m in stimulus["messages"] if m["op"] == "load_molsys_payload"]
    (frame,) = payload["structures"]
    _check(
        stimulus["package_sha256"] == baseline.digest(package)
        and stimulus["camera"] == scene["camera"]
        and stimulus["anchor"] == scene["labels"][0]["anchor_point"]
        and payload["atoms"] == frozen.atoms
        and payload["bonds"] == frozen.bonds
        and tuple(map(tuple, frame["coordinates"])) == frozen.coordinates
        and record["fixture"] == baseline.digest(projection),
        "Transfer belongs to another frozen scene",
    )
    _check(
        RETAINED_GPU in record["renderer"] and record["identicalGlb"] and record["restoredPng"],
        "Incomplete native control",
    )
    _check_files(folder, record["files"])
    if repeat is not None:
        _check(json.loads((repeat / "native.json").read_text()) == record, "Independent native receipt diverged")
        _check_files(repeat, record["files"])
    direct = [
        list(fmt.iter_unpack((folder / name).read_bytes()))
        for name, fmt in [("positions.f32le", VECTOR), ("normals.f32le", VECTOR), ("triangles.u32le", FACE)]
    ]
    positions, normals, faces = direct
    _check(
        bool(positions)
        and len(normals) == len(positions)
        and bool(faces)
        and all(i < len(positions) for face in faces for i in face)
        and all(math.isfinite(x) for v in positions + normals for x in v),
        "Invalid direct geometry arrays",
    )
    model, buffer = read_glb(folder / "native.glb")
    clipped, uncut = record["clipped"], record["uncut"]
    mouth_planes = [m["plane"] for m in scene["channel"]["mouths"]]
    next_node = 0
    walls = []
    structural = []
    bounds = scene["structure"]["section"]
    objects = set()
    for row, control in zip(clipped, uncut, strict=True):
        _check(
            {k: v for k, v in row.items() if k != "planes"} == {k: v for k, v in control.items() if k != "planes"},
            "GLB node mapping changed with the cut",
        )
        _check(row["first"] == next_node and row["count"] > 0, "GLB node ranges overlap or have a gap")
        key = (row["owner"], row["representation"], row["ordinal"])
        _check(
            all(type(v) is int and v >= 0 for v in key[1:]) and key not in objects, "Unstable render object identity"
        )
        objects.add(key)
        next_node += row["count"]
        if row["scope"] == "structure":
            _check(row["owner"] in {"whole", scene["channel"]["lining"]["id"]}, "Unmapped structure object")
            _check_planes(row["planes"], [bounds], "structure")
            _check_planes(control["planes"], [], "uncut structure")
            structural.append(row)
        else:
            _check(
                row["scope"] == "channel-wall"
                and row["owner"] == scene["channel"]["tag"]
                and row["kind"] == "mesh"
                and row["count"] == 1,
                "Unmapped wall object",
            )
            _check_planes(row["planes"], mouth_planes, "channel wall")
            _check_planes(control["planes"], mouth_planes, "channel wall in the structural negative")
            walls.append(row["first"])
    _check(next_node == len(model["nodes"]) and len(walls) == 1 and structural, "Incomplete GLB object mapping")
    _check(model["scenes"] == [{"nodes": list(range(next_node))}], "GLB does not link the mapped nodes")
    _check(not model.get("cameras") and all("name" not in n for n in model["nodes"]), "Unexpected native GLB identity")
    gl_positions, gl_normals, gl_faces, opacity, mode = wall_geometry(model, buffer, walls[0], record["center"])
    _check(faces == gl_faces and len(gl_positions) == len(gl_normals) == len(positions), "Changed wall topology")
    displacement = max(math.dist(a, b) for a, b in zip(positions, gl_positions, strict=True))
    normal_error = max(
        math.dist(tuple(x / n for x in a) if (n := math.hypot(*a)) else a, b)
        for a, b in zip(normals, gl_normals, strict=True)
    )
    _check(displacement < 1e-6 and normal_error < 1e-6, "GLB changed the wall position or normal")
    _check(opacity == {round(255 * scene["channel"]["wall"]["opacity"])} and mode == "BLEND", "GLB lost wall opacity")
    _check(
        sorted(record["lining"]) == sorted(scene["channel"]["lining"]["atom_indices"]), "Changed lining atom identities"
    )
    expected_anchor = frozen.observation["scene"]["anchors_px"][0]
    projected = [record["anchor"][axis] for axis in "xy"]
    anchor_drift = math.dist(projected, expected_anchor)
    _check(anchor_drift <= 1, "Asp10 O projection drifted")
    structural_triangles = structural_crossings(
        model,
        buffer,
        [node for row in structural for node in range(row["first"], row["first"] + row["count"])],
        record["center"],
        bounds,
    )
    _check(all(n > 0 for n in structural_triangles.values()), "Structural plane missed the tessellated structure")

    clip_cases = {
        "full": [],
        "both_mouths": mouth_planes,
        "without_mouth_1": mouth_planes[1:],
        "without_mouth_2": mouth_planes[:1],
    }
    areas = {name: clipped_area(positions, faces, clip) for name, clip in clip_cases.items()}
    for name, clip in clip_cases.items():
        from_glb = clipped_area(gl_positions, gl_faces, clip)
        _check(
            math.isclose(from_glb["area_angstrom2"], areas[name]["area_angstrom2"], rel_tol=0, abs_tol=1e-6),
            "Direct and GLB wall cuts disagree",
        )
    kept = areas["both_mouths"]["area_angstrom2"]
    _check(
        0 < kept < min(areas[name]["area_angstrom2"] for name in ("without_mouth_1", "without_mouth_2")),
        "A missing mouth did not change the wall",
    )
    with Image.open(folder / "clipped.png") as clipped_png, Image.open(folder / "uncut.png") as uncut_png:
        _check(clipped_png.size == uncut_png.size == (800, 600), "Unexpected native preview dimensions")
        delta = ImageChops.difference(clipped_png.convert("RGB"), uncut_png.convert("RGB"))
        changed = int(np.count_nonzero(np.any(np.asarray(delta) != 0, axis=2)))
    _check(changed > 0, "The structural negative did not alter the rendered image")
    return {
        "renderer": record["renderer"],
        "nodes": next_node,
        "structural_render_objects": len(structural),
        "structural_triangles": structural_triangles,
        "wall_node": walls[0],
        "wall_vertices": len(positions),
        "wall_triangles": len(faces),
        "maximum_world_displacement_angstrom": displacement,
        "maximum_normal_error": normal_error,
        "changed_pixels_without_structural_cut": changed,
        "source_anchor": scene["labels"][0]["identities"][0],
        "anchor_drift_px": anchor_drift,
        "independent_replay": repeat is not None,
        "areas": areas,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    prepare = commands.add_parser("prepare")
    prepare.add_argument("data", type=Path)
    prepare.add_argument("package", type=Path)
    prepare.add_argument("projection", type=Path)
    verify = commands.add_parser("compare")
    for name in ("package", "projection", "folder"):
        verify.add_argument(name, type=Path)
    verify.add_argument("--repeat", type=Path)
    args = parser.parse_args()
    if args.action == "prepare":
        with args.projection.open("xb") as handle:
            handle.write(portable.json_bytes(fixture(args.data, args.package)))
    else:
        print(
            json.dumps(
                compare(args.package, args.projection, args.folder, repeat=args.repeat), indent=2, sort_keys=True
            )
        )
