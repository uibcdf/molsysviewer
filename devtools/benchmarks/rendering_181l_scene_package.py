"""Export the verified 181L publication frame as a portable scene experiment."""

import argparse
import os
import tempfile
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile, ZipInfo

from devtools.benchmarks import portable_scene as portable
from devtools.benchmarks import rendering_181l as baseline

REFERENCE = Path("qualification/pre-1.0/2026-12-15-181l-publication/publication-egl")


def _scene_members(data_root):
    import molsysviewer as msv

    reference = baseline.verified_directory(data_root, REFERENCE, publication=True)
    figure = reference / f"{baseline.PUBLICATION}.png"
    session = figure.with_suffix(".msv")
    evidence = msv.read_figure_evidence(figure)
    observation = evidence["observation"]
    expected = observation["scene"]
    with msv.load_session(session) as view:
        if baseline.publication_identity(view) != expected:
            raise ValueError("The reopened frame differs from the publication evidence")
        state = view.export_state()
        (payload,) = [msg["payload"] for msg in view._build_export_messages() if msg["op"] == "load_molsys_payload"]

    (frame,) = payload["structures"]
    coordinates = frame["coordinates"]
    atoms = payload["atoms"]
    encoded = b"".join(portable.XYZ.pack(*point) for point in coordinates)
    atoms_json = portable.json_bytes(atoms)
    if (
        sha256(encoded).hexdigest() != expected["coordinates_angstrom_f64le_sha256"]
        or sha256(atoms_json).hexdigest() != expected["atom_table_sha256"]
    ):
        raise ValueError("The ordered payload differs from the verified figure")
    (source,) = state["sources"]["records"]
    if source["atom_map"] != {"encoding": "runs", "runs": [[0, 0, len(coordinates)]]} or source["structure_map"] != {
        "encoding": "runs",
        "runs": [[0, 0, 1]],
    }:
        raise ValueError("This experiment requires direct source indexing")

    (lining,) = state["regions"]
    (wall,) = [shape for shape in state["shapes"] if shape["op"] == "add_pocket_surface"]
    (section,) = state["sections"]
    if wall["owner"] != lining["owner"] or wall["hidden"] or section.get("hidden"):
        raise ValueError("Expected a visible provider wall and structural cut")
    centre = portable.centroid(coordinates, lining["atom_indices"])
    mouths = []
    for n, group in enumerate(wall["options"]["mouth_atom_indices"], start=1):
        point = portable.centroid(coordinates, group)
        mouths.append(
            {
                "id": f"mouth-{n}",
                "atom_indices": group,
                "plane": {
                    "scope": "channel-wall",
                    "point": point,
                    "normal": portable.unit_direction([x - c for x, c in zip(point, centre, strict=True)]),
                    "retained_side": "negative",
                },
            }
        )

    labels = []
    for label in state["annotations"]:
        anchor = label["anchor"]
        if label["op"] != "add_label" or anchor["type"] != "atoms":
            raise ValueError("This experiment requires atom-anchored labels")
        labels.append(
            {
                "id": label["tag"],
                "atom_indices": anchor["indices"],
                "identities": anchor["identity"],
                "anchor_point": portable.centroid(coordinates, anchor["indices"]),
                "presentation": label["options"],
            }
        )

    scene = {
        "source": {
            "pdb_id": "181L",
            "source_id": source["source_id"],
            "source_wall_sha256": observation["source_sha256"],
            "session_sha256": evidence["session_sha256"],
            "figure_sha256": baseline.digest(figure),
            "observation_sha256": sha256(portable.json_bytes(observation)).hexdigest(),
            "state_sha256": expected["state_sha256"],
            "frame": expected["frame"],
            "source_frame": 0,
            "atom_index_mapping": "zero-based-source-identity",
        },
        "space": {"unit": "angstrom", "handedness": "right", "basis": "molsysviewer-world"},
        "size_px": evidence["size_px"],
        "camera": state["view"]["camera"],
        "structure": {
            "atom_count": len(coordinates),
            "box": frame["box"],
            "representation": state["whole"],
            "section": {
                "id": section["tag"],
                "scope": "structure",
                "point": [10 * x for x in section["point"]],
                "normal": section["normal"],
                "retained_side": "nonnegative" if section["invert"] else "negative",
            },
        },
        "channel": {
            "provider": wall["owner"],
            "tag": wall["tag"],
            "lining": {
                "id": lining["tag"],
                "atom_indices": lining["atom_indices"],
                "identities": lining["identity"],
                "representation": lining["representation"],
            },
            "wall": {
                "kind": "gaussian-surface-recipe",
                "layer": wall["options"]["layer_tag"],
                "grid": wall["options"]["grid"],
                "color": wall["options"]["iso_colors"][0],
                "opacity": wall["options"]["alpha"],
            },
            "mouths": mouths,
            "hidden_objects": [
                {"id": shape["tag"], "kind": shape["op"]} for shape in state["shapes"] if shape["hidden"]
            ],
        },
        "labels": labels,
        "legend": state["legend"],
    }
    return {
        "scene.json": portable.json_bytes(scene),
        "observation.json": portable.json_bytes(observation),
        "atoms.json": atoms_json,
        "bonds.json": portable.json_bytes(payload["bonds"]),
        "coordinates.f64le": encoded,
    }


def create_package(data_root, destination):
    """Publish a checked archive atomically and refuse to replace an existing file."""
    if os.path.lexists(destination):
        raise FileExistsError(destination)
    members = _scene_members(data_root)
    manifest = {
        "format": portable.FORMAT,
        "version": portable.VERSION,
        "required_features": list(portable.FEATURES),
        "members": {name: {"bytes": len(data), "sha256": sha256(data).hexdigest()} for name, data in members.items()},
    }
    with tempfile.TemporaryDirectory(dir=destination.parent, prefix=".scene-package-") as folder:
        candidate = Path(folder) / "scene.zip"
        with ZipFile(candidate, "w", allowZip64=False) as archive:
            archive.writestr(ZipInfo("manifest.json"), portable.json_bytes(manifest))
            for name, data in sorted(members.items()):
                archive.writestr(ZipInfo(name), data)
        portable.read_package(candidate)
        os.link(candidate, destination)


def verify_against_reference(data_root, package):
    """Check every packaged field and array against the immutable input."""
    scene = portable.read_package(package)
    expected = _scene_members(data_root)
    for name, data in expected.items():
        if scene.manifest["members"][name] != {"bytes": len(data), "sha256": sha256(data).hexdigest()}:
            raise ValueError(f"Package differs from the source figure in {name}")
    return scene


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("create", "verify"))
    cli.add_argument("data_root", type=Path)
    cli.add_argument("package", type=Path)
    args = cli.parse_args()
    if args.action == "create":
        create_package(args.data_root, args.package)
    else:
        scene = verify_against_reference(args.data_root, args.package)
        print(portable.json_bytes(scene.summary()).decode("ascii"))
