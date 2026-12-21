"""Pack all frozen native 181L renderables for a browser backend comparison."""

import argparse
import json
from pathlib import Path

import numpy as np

from .rendering_181l import digest
from .rendering_181l_blender import _mesh
from .rendering_181l_wall_transfer import read_glb
from .rendering_181l_webgpu import frozen

SIZE = (384, 288)
VERTEX = np.dtype([("xyz", "<f4", (3,)), ("color", "u1", (4,))])
PICK_PIXELS = ((15, 15), (135, 104), (149, 109), (129, 117), (160, 115), (178, 119), (207, 55), (193, 60), (221, 60))


def pack(study, output):
    scene = json.loads((study / "scene.json").read_bytes())
    folder = study / "primary/geometry"
    native = json.loads((folder / "native.json").read_bytes())
    asset = folder / "native.glb"
    if digest(asset) != native["files"][asset.name] or native["fixture"] != digest(study / "scene.json"):
        raise ValueError("The frozen 181L native inputs do not match their receipt.")
    glb, buffer = read_glb(asset)
    _, matrix, _, _ = frozen(study)
    matrix[0] *= SIZE[1] / SIZE[0]
    anchor = matrix @ [*scene["anchor"], 1]
    x, y = anchor[:2] / anchor[3]
    mapped = [(x + 1) / 2, (1 - y) / 2]
    recorded = [native["anchor"]["x"] / 800, native["anchor"]["y"] / 600]
    if np.max(np.abs(np.subtract(mapped, recorded) * SIZE)) > 0.5:
        raise ValueError(f"The molecular label's projected anchor changed: {mapped} against {recorded}.")
    output.mkdir()
    batches, node_index, count = [], 0, 0
    with (output / "vertices.bin").open("wb") as stream:
        for row in native["clipped"]:
            planes = []
            for plane in row["planes"]:
                normal = np.asarray(plane["normal"]) * (-1 if plane["invert"] else 1)
                planes.append([*normal, -np.dot(plane["point"], normal)])
            if len(planes) > 2:
                raise ValueError("The frozen shader inventory only has two active planes per representation.")
            planes.extend([[0, 0, 0, -1]] * (2 - len(planes)))
            for idx in range(row["first"], row["first"] + row["count"]):
                if idx != node_index:
                    raise ValueError("The native draw order lost a renderable.")
                node_index += 1
                xyz, _, faces, colors = _mesh(glb, buffer, idx, native["center"])
                masks = colors[faces, 3]
                faces = faces[(masks > 0).all(axis=1)]
                if not len(faces):
                    continue
                vertices = faces.reshape(-1)
                rgba = colors[vertices]
                (primitive,) = glb["meshes"][glb["nodes"][idx]["mesh"]]["primitives"]
                transparent = glb["materials"][primitive["material"]]["alphaMode"] == "BLEND"
                if not (np.all(rgba[:, 3] < 255) if transparent else np.all(rgba[:, 3] == 255)):
                    raise ValueError("A renderable has an unexpected opacity class.")
                chunk = np.empty(len(vertices), dtype=VERTEX)
                chunk["xyz"], chunk["color"] = xyz[vertices], rgba
                stream.write(chunk.tobytes())
                batches.append(
                    {
                        "start": count,
                        "count": len(vertices),
                        "planes": planes,
                        "scope": row["scope"],
                        "owner": row["owner"],
                        "representation": row["representation"],
                        "ordinal": row["ordinal"],
                        "kind": row["kind"],
                        "transparent": transparent,
                    }
                )
                count += len(vertices)
    if node_index != len(glb["nodes"]) or sum(row["transparent"] for row in batches) < 2 or count // 3 >= 2**24:
        raise ValueError("The 181L scene has an incomplete representation or object-ID inventory.")
    fixture = {
        "matrix": matrix.T.ravel().tolist(),
        "size": SIZE,
        "batches": batches,
        "anchor": scene["anchor"],
        "expected_label_anchor": recorded,
        "native_glb_sha256": digest(asset),
        "binary_sha256": digest(output / "vertices.bin"),
        "triangles": count // 3,
    }
    (output / "fixture.json").write_text(json.dumps(fixture, indent=2) + "\n")


def check_picks(folder):
    """Independently intersect world-space rays against clipped source triangles."""
    fixture = json.loads((folder / "fixture.json").read_bytes())
    source = folder / "vertices.bin"
    if digest(source) != fixture["binary_sha256"]:
        raise ValueError("The full-scene pick input changed.")
    inverse = np.linalg.inv(np.array(fixture["matrix"]).reshape(4, 4, order="F"))
    points = np.fromfile(source, dtype=VERTEX)["xyz"].reshape(-1, 3, 3).astype(np.float64)
    a, b, c = points.transpose(1, 0, 2)
    edge1, edge2 = b - a, c - a
    width, height = fixture["size"]
    readers = [
        np.fromfile(folder / f"picks-{api}.rgba", dtype=np.uint8).reshape(height, width, 4)
        for api in ("webgl", "webgpu")
    ]
    observed = []
    for x, y in PICK_PIXELS:
        ndc_x, ndc_y = 2 * (x + 0.5) / width - 1, 1 - 2 * (y + 0.5) / height
        front, back = (inverse @ [ndc_x, ndc_y, depth, 1] for depth in (-1, 1))
        origin = front[:3] / front[3]
        direction = back[:3] / back[3] - origin
        cross = np.cross(direction, edge2)
        det = np.sum(edge1 * cross, axis=1)
        valid = np.abs(det) > 1e-12
        denominator = np.where(valid, det, 1)
        offset = origin - a
        u = np.sum(offset * cross, axis=1) / denominator
        traverse = np.cross(offset, edge1)
        v = traverse @ direction / denominator
        t = np.sum(edge2 * traverse, axis=1) / denominator
        hits = np.flatnonzero(valid & (u >= 0) & (v >= 0) & ((u + v) <= 1) & (t > 0) & (t <= 1))
        picked, owner = 0, None
        for index in hits[np.argsort(t[hits], kind="stable")]:
            batch = next(row for row in fixture["batches"] if row["start"] <= 3 * index < row["start"] + row["count"])
            hit = origin + direction * t[index]
            if (np.asarray(batch["planes"]) @ [*hit, 1] <= 1e-8).all():
                picked, owner = int(index) + 1, batch["owner"]
                break
        results = [int.from_bytes(image[y, x, :3].tobytes(), "little") for image in readers]
        if results != [picked, picked]:
            raise ValueError(f"Clipped ray at {(x, y)} hit {picked}, browser picks {results}.")
        observed.append({"pixel": [x, y], "primitive": picked, "owner": owner})
    (folder / "pick-reference.json").write_text(json.dumps(observed, indent=2) + "\n")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("study", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    if args.check:
        check_picks(args.output)
    else:
        pack(args.study, args.output)
