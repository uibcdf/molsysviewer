"""Verify the 181L overlays and split-screen controls from kernel and Mol* records."""

import math
import re

from devtools.benchmarks.opening_baseline import _read, _require
from devtools.benchmarks.startup_receiving import check_atoms

# Six source atoms, values 0, 50, missing, 100, 50 and 0.
_RGB = [6, 38, 63, 35, 159, 149, 152, 136, 170, 255, 221, 86, 35, 159, 149, 6, 38, 63]


def layer_modules(*, comparison):
    """Pin each scientific and visual input in the launcher and the notebook."""
    modules = (
        "molsysmt.structure.get_contacts",
        "molsysviewer.shape_adapters",
        "molsysviewer.shapes.links",
        "molsysviewer.regions",
        "molsysviewer.annotations",
        "molsysviewer.viewer.scene",
    )
    return (*modules, "molsysmt.structure.translate") if comparison else modules


def _pane(pane, viewport, camera, xyz):
    """Project each centre for the fixed, horizontal-orbit and zoom poses."""
    x, y, z = camera["position"]
    dx, dy, dz = (v - t for v, t in zip(camera["position"], camera["target"], strict=True))
    distance = math.hypot(dx, dz)
    near, far = pane["near"], pane["far"]
    _require(
        pane["camera"] == camera
        and camera["mode"] == "perspective"
        and abs(dy) < 1e-6
        and dz > 0
        and math.dist(camera["up"], [0, 1, 0]) < 1e-6
        and pane["viewport"] == viewport
        and pane["width"] == 1008
        and pane["draw"] > 0
        and 0 < near < far < math.inf,
        "Wrong pane or camera",
    )
    scale = math.tan(camera["fov"] / 2)
    aspect = viewport[1] / viewport[2]
    sx, sz = dx / distance, dz / distance
    for a, b, c in xyz:
        depth = (x - a) * sx + (z - c) * sz
        horizontal = (a - x) * sz - (c - z) * sx
        _require(
            near < depth < far and abs(horizontal) < aspect * depth * scale and abs(b - y) < depth * scale,
            "Atom centre outside the visible frustum",
        )


def _geometry(proof, xyz, pairs, ring):
    _require(len(proof["links"]) == len(pairs), "Incomplete contact geometry")
    for i, ((a, b), (start, end, edge)) in enumerate(zip(pairs, proof["links"], strict=True)):
        _require(
            edge["source_atom_pair"] == edge["atom_indices"] == [a, b]
            and edge["entity_ref"] == {"id": i}
            and edge["atom_index_space"] == "source"
            and math.dist(start, xyz[a]) < 0.0002
            and math.dist(end, xyz[b]) < 0.0002,
            f"Wrong contact {i}",
        )
    for layer in ("edges", "lining"):
        _require(any(n > 0 and visible for _, n, visible in proof[layer]), f"Empty {layer} geometry")
    label = proof["label"]
    _require(
        label["custom"] == label["text"] == "Benzene"
        and label["tag"] == "ring-label"
        and label["kind"] == "label"
        and label["atoms"] == ring
        and "text" in label["geometry"],
        "Wrong benzene label",
    )
    _require(any(rgb == _RGB for _, _, rgb in proof["colours"]), "Wrong native ring colours")


def receive_layers(folder, profile, source, axis, report, inputs):
    """Pair the kernel result with both browser snapshots for the requested scene."""
    path = folder / "layers.json"
    before, after = "beforeLayers" in report, "afterLayers" in report
    if profile == "studio-interaction":
        _require(not (path.exists() or before or after), "Unexpected overlay evidence")
        return [], None
    _require(path.exists() and before and after, "Missing overlay evidence")
    _require(("partner" in report["beforeLayers"]) == profile.endswith("-comparison"), "Wrong requested Studio scene")
    _require(isinstance(report["actions"], dict) == profile.startswith("interaction-"), "Wrong interaction type")
    return _verify_layers(source, axis, _read(path), report, inputs["modules"])


def _verify_layers(source, axis, layers, report, origins):
    """Reconstruct the contact map from the starting coordinates, without periodic wrapping."""
    xyz = source["angstroms"]
    ring = [i for i, group in enumerate(axis) if group == 165]
    pairs = [[a, b] for a in ring for b, g in enumerate(axis) if g < 162 and math.dist(xyz[a], xyz[b]) <= 4.5]
    surface = sorted({b for a, b in pairs})
    _require(
        layers["view"] == source["view"]
        and layers["ring"] == ring == list(range(1299, 1305))
        and layers["mask"] == [False, False, True, False, False, False]
        and len(pairs) == 48
        and layers["pairs"] == pairs
        and len(surface) == 24
        and layers["surface"] == surface,
        "Wrong source contacts, ligand or surface",
    )
    comparison = "partner" in report["beforeLayers"]
    camera = report["scene"]["camera"]
    _require(
        camera["target"][:2] == camera["position"][:2] and camera["up"] == [0, 1, 0],
        "Wrong starting orientation",
    )
    actions = report["actions"]
    end = actions["zoom"][-1]["current"] if isinstance(actions, dict) else camera
    translated = [[x + 1, y - 2, z + 0.5] for x, y, z in xyz]
    for proof, pose in ((report["beforeLayers"], camera), (report["afterLayers"], end)):
        _geometry(proof, xyz, pairs, ring)
        _require(("partner" in proof) == comparison, "Changed comparison mode")
        _pane(proof["main"], [0, 504 if comparison else 1008, 480], pose, xyz)
        if comparison:
            partner = proof["partner"]
            _require(
                partner["sync"] is True
                and partner["pairs"] == [[i, i] for i in range(len(xyz))]
                and partner["representation"] == "spacefill",
                "Wrong reference correspondence",
            )
            check_atoms(dict(source, angstroms=translated), partner["atoms"])
            _pane(partner, [504, 504, 480], pose, translated)
    if isinstance(actions, dict):
        for kind, rows in actions.items():
            for row in rows:
                _pane(row["main"], [0, 504 if comparison else 1008, 480], row["current"], xyz)
                if kind in ("atom", "group"):
                    _markers(row, row["selection"]["marked"], comparison)
                elif comparison:
                    _pane(row["reference"], [504, 504, 480], row["current"], translated)
    else:
        for row in actions:
            if row["kind"] == "range":
                _markers(row, row["marked"], comparison)
    regions = [
        dict(tag="lining", indices=surface, component=surface, visible=["molecular-surface"]),
        dict(tag="ring", indices=ring, component=ring, visible=["spacefill"]),
    ]
    required = layer_modules(comparison=comparison)
    modules = {k: h for k, (_, h) in origins.items() if k in required}
    _require(
        set(required) <= modules.keys() and all(re.fullmatch("[0-9a-f]{64}", h) for h in modules.values()),
        "Incomplete overlay module identities",
    )
    return regions, dict(modules=modules, comparison=comparison, pairs=pairs)


def _markers(row, expected, comparison):
    _require(
        row["partner"]["stored"] == expected and row["partner"]["atoms"] == (expected if comparison else []),
        "Wrong comparison markers",
    )
