"""Read the experimental single-frame scene package using only Python's standard library."""

from __future__ import annotations

import argparse
import json
import math
import stat
import struct
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_STORED, BadZipFile, ZipFile

FORMAT = "molsysviewer.frozen-scene"
VERSION = 1
FEATURES = ("ordered-atoms", "world-planes", "perspective-camera", "atom-anchors")
MEMBERS = {
    "manifest.json": 64 * 1024,
    "scene.json": 512 * 1024,
    "observation.json": 512 * 1024,
    "atoms.json": 2 * 1024 * 1024,
    "bonds.json": 2 * 1024 * 1024,
    "coordinates.f64le": 2 * 1024 * 1024,
}
XYZ = struct.Struct("<3d")


class ScenePackageError(ValueError):
    """An invalid or unsupported frozen scene."""


def require(ok, explanation):
    if not ok:
        raise ScenePackageError(explanation)


def json_bytes(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def _read_json(data):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, f"Duplicate JSON field {key!r}")
            result[key] = value
        return result

    value = json.loads(data.decode("utf-8"), object_pairs_hook=unique)
    require(isinstance(value, dict) and json_bytes(value) == data, "Expected a canonical JSON object")
    return value


def is_sha256(value):
    return isinstance(value, str) and len(value) == 64 and all(c in "0123456789abcdef" for c in value)


def _vector(value):
    require(isinstance(value, (list, tuple)) and len(value) == 3, "Expected a three-component vector")
    require(all(type(x) in (int, float) and math.isfinite(x) for x in value), "Expected finite vector components")
    return value


def _difference(a, b):
    return [x - y for x, y in zip(a, b, strict=True)]


def centroid(coordinates, indices):
    return [math.fsum(coordinates[i][axis] for i in indices) / len(indices) for axis in range(3)]


def unit_direction(delta):
    norm = math.hypot(*delta)
    require(norm > 0 and math.isfinite(norm), "A direction requires distinct finite points")
    return [value / norm for value in delta]


def retains(plane, position, *, invert=False):
    """Classify a point in world Å using the native Mol* plane convention."""
    signed = math.fsum(x * n for x, n in zip(_difference(position, plane["point"]), plane["normal"], strict=True))
    negative = plane["retained_side"] == "negative"
    return (signed < 0) if negative != invert else (signed >= 0)


def _indices(values, count):
    require(
        isinstance(values, list)
        and values
        and all(type(i) is int and 0 <= i < count for i in values)
        and len(set(values)) == len(values),
        "Invalid or duplicate source atom indices",
    )
    return values


def _plane(record, scope):
    _vector(record["point"])
    normal = _vector(record["normal"])
    require(math.isclose(math.hypot(*normal), 1.0, rel_tol=0, abs_tol=1e-10), "Clip normal must have unit length")
    require(
        record["scope"] == scope and record["retained_side"] in ("negative", "nonnegative"),
        "Invalid clip scope or retained side",
    )


def _close(a, b):
    return all(math.isclose(x, y, rel_tol=0, abs_tol=1e-10) for x, y in zip(a, b, strict=True))


def identity(atoms, index):
    return [str(atoms[key][index]) for key in ("chain_id", "residue_id", "residue_name", "atom_name")]


@dataclass(frozen=True)
class ScenePackage:
    manifest: dict
    scene: dict
    observation: dict
    atoms: dict
    bonds: dict
    coordinates: tuple[tuple[float, float, float], ...]

    def summary(self):
        channel = self.scene["channel"]
        section = self.scene["structure"]["section"]
        coordinates = self.coordinates
        return {
            "version": self.manifest["version"],
            "source": self.scene["source"],
            "atoms": len(coordinates),
            "bonds": len(self.bonds["indexA"]),
            "lining_atoms": len(channel["lining"]["atom_indices"]),
            "mouth_sizes": [len(m["atom_indices"]) for m in channel["mouths"]],
            "section_retained_centres": sum(retains(section, p) for p in coordinates),
            "inverted_section_retained_centres": sum(retains(section, p, invert=True) for p in coordinates),
            "camera": self.scene["camera"],
            "section": section,
        }


def _validate(scene, atoms, bonds, coordinates):
    source = scene["source"]
    count = len(coordinates)
    require(count > 0 and scene["structure"]["atom_count"] == count, "Mismatched atom count")
    require(
        source["atom_index_mapping"] == "zero-based-source-identity"
        and type(source["frame"]) is int
        and source["frame"] == 0
        and type(source["source_frame"]) is int
        and source["source_frame"] == 0
        and bool(source["source_id"]),
        "Unexpected source mapping or frame",
    )
    for name in ("source_wall_sha256", "session_sha256", "observation_sha256", "state_sha256", "figure_sha256"):
        require(is_sha256(source[name]), f"Invalid source digest {name}")
    for key in ("chain_id", "residue_id", "residue_name", "atom_name", "element_symbol", "atom_id"):
        require(isinstance(atoms[key], list) and len(atoms[key]) == count, f"Wrong atom column length for {key}")
    for key in ("atom_name", "residue_name", "element_symbol"):
        require(all(isinstance(value, str) and value for value in atoms[key]), f"Invalid atom column {key}")
    for a, b, order, kind in zip(bonds["indexA"], bonds["indexB"], bonds["order"], bonds["type"], strict=True):
        require(
            type(a) is int and type(b) is int and 0 <= a < count and 0 <= b < count and a != b, "Invalid bond endpoints"
        )
        require(type(order) is int and order >= 0 and isinstance(kind, str), "Invalid bond order or type")

    require(
        scene["space"] == {"unit": "angstrom", "handedness": "right", "basis": "molsysviewer-world"},
        "Unsupported coordinate space",
    )
    camera = scene["camera"]
    position, target, up = (_vector(camera[k]) for k in ("position", "target", "up"))
    forward = unit_direction(_difference(target, position))
    require(
        camera["mode"] == "perspective" and type(camera["fov"]) in (int, float) and 0 < camera["fov"] < math.pi,
        "Invalid perspective camera",
    )
    require(
        abs(math.fsum(a * b for a, b in zip(forward, unit_direction(up), strict=True))) < 1 - 1e-10,
        "Degenerate camera basis",
    )
    size = scene["size_px"]
    require(
        isinstance(size, list) and len(size) == 2 and all(type(x) is int and x > 0 for x in size), "Invalid frame size"
    )
    section = scene["structure"]["section"]
    _plane(section, "structure")
    box = scene["structure"]["box"]
    require(isinstance(box, list) and len(box) == 3, "Invalid box")
    for vector in box:
        _vector(vector)

    channel = scene["channel"]
    require(channel["provider"] == "opencastp" and bool(channel["tag"]), "Unexpected channel provider")
    lining = channel["lining"]
    indices = _indices(lining["atom_indices"], count)
    require(lining["identities"] == [identity(atoms, i) for i in indices], "Changed lining atom identity")
    lining_centre = centroid(coordinates, indices)
    wall = channel["wall"]
    grid = wall["grid"]
    require(
        wall["kind"] == "gaussian-surface-recipe"
        and type(wall["color"]) is int
        and 0 <= wall["color"] <= 0xFFFFFF
        and type(wall["opacity"]) in (int, float)
        and 0 <= wall["opacity"] <= 1,
        "Invalid wall appearance",
    )
    require(
        all(type(grid[key]) in (int, float) for key in ("resolution", "smoothness", "radius_offset"))
        and grid["resolution"] > 0
        and grid["smoothness"] > 0,
        "Invalid Gaussian wall recipe",
    )
    mouths = channel["mouths"]
    require(
        isinstance(mouths, list) and [m["id"] for m in mouths] == ["mouth-1", "mouth-2"],
        "Expected both named mouth planes",
    )
    require(set(mouths[0]["atom_indices"]) != set(mouths[1]["atom_indices"]), "Repeated mouth group")
    for mouth in mouths:
        group = _indices(mouth["atom_indices"], count)
        require(all(i in indices for i in group), "Mouth atom outside the lining")
        point = centroid(coordinates, group)
        plane = mouth["plane"]
        _plane(plane, "channel-wall")
        require(
            plane["retained_side"] == "negative"
            and _close(plane["point"], point)
            and _close(plane["normal"], unit_direction(_difference(point, lining_centre))),
            "Mouth plane disagrees with the saved atom groups",
        )

    labels = scene["labels"]
    require([label["id"] for label in labels] == ["lining", "mouth-1", "mouth-2"], "Missing or reordered label")
    for label in labels:
        indices = _indices(label["atom_indices"], count)
        require(label["identities"] == [identity(atoms, i) for i in indices], "Changed label atom identity")
        require(_close(_vector(label["anchor_point"]), centroid(coordinates, indices)), "Changed world anchor")
    require(
        [label["atom_indices"] for label in labels[1:]] == [m["atom_indices"] for m in mouths],
        "Mouth labels do not identify their plane",
    )


def _validate_observation(scene, observation, payload):
    """Bind the portable structures to the retained publication observation."""
    source, expected = scene["source"], observation["scene"]
    channel, section = scene["channel"], scene["structure"]["section"]
    (observed_cut,) = expected["sections"]
    require(
        sha256(payload["observation.json"]).hexdigest() == source["observation_sha256"]
        and observation["source_sha256"] == source["source_wall_sha256"]
        and expected["state_sha256"] == source["state_sha256"]
        and expected["coordinates_angstrom_f64le_sha256"] == sha256(payload["coordinates.f64le"]).hexdigest()
        and expected["atom_table_sha256"] == sha256(payload["atoms.json"]).hexdigest(),
        "Publication observation differs from the packaged source",
    )
    require(
        expected["frame"] == source["frame"]
        and expected["camera"] == scene["camera"]
        and expected["provider_tag"] == channel["tag"]
        and expected["lining"] == channel["lining"]["atom_indices"]
        and expected["mouths"] == [m["atom_indices"] for m in channel["mouths"]]
        and expected["grid"] == channel["wall"]["grid"]
        and expected["legend"] == scene["legend"]
        and expected["annotation"]["indices"] == scene["labels"][0]["atom_indices"],
        "Portable scene differs from the publication observation",
    )
    require(
        section["id"] == observed_cut["tag"]
        and section["point"] == [x * 10 for x in observed_cut["point"]]
        and section["normal"] == observed_cut["normal"]
        and section["retained_side"] == ("nonnegative" if observed_cut["invert"] else "negative"),
        "Structural cut differs from the publication observation",
    )


def read_package(path):
    """Validate all archive members and recover the scene without extraction."""
    path = Path(path)
    status = path.stat()
    require(
        stat.S_ISREG(status.st_mode) and 0 < status.st_size <= sum(MEMBERS.values()) + 65_536,
        "Expected a bounded regular archive",
    )
    try:
        with ZipFile(path) as archive:
            entries = archive.infolist()
            require(
                len(entries) == len(MEMBERS) and {entry.filename for entry in entries} == MEMBERS.keys(),
                "Missing, duplicate or unknown package member",
            )
            for entry in entries:
                mode = stat.S_IFMT(entry.external_attr >> 16)
                require(
                    not entry.is_dir()
                    and mode in (0, stat.S_IFREG)
                    and entry.compress_type == ZIP_STORED
                    and 0 < entry.file_size <= MEMBERS[entry.filename],
                    f"Invalid archive entry {entry.filename!r}",
                )
            manifest = _read_json(archive.read("manifest.json"))
            require(
                manifest["format"] == FORMAT and type(manifest["version"]) is int and manifest["version"] == VERSION,
                "Unsupported scene format or version",
            )
            require(manifest["required_features"] == list(FEATURES), "Unsupported scene features")
            declared = manifest["members"]
            require(
                isinstance(declared, dict) and declared.keys() == MEMBERS.keys() - {"manifest.json"},
                "Manifest does not describe all scene members",
            )
            payload = {}
            for name, declaration in declared.items():
                data = archive.read(name)
                require(
                    declaration == {"bytes": len(data), "sha256": sha256(data).hexdigest()}, f"Changed member {name!r}"
                )
                payload[name] = data
        scene, observation, atoms, bonds = (
            _read_json(payload[name]) for name in ("scene.json", "observation.json", "atoms.json", "bonds.json")
        )
        coordinates = tuple(XYZ.iter_unpack(payload["coordinates.f64le"]))
        require(all(math.isfinite(x) for triplet in coordinates for x in triplet), "Non-finite coordinate")
        _validate(scene, atoms, bonds, coordinates)
        _validate_observation(scene, observation, payload)
    except ScenePackageError:
        raise
    except (BadZipFile, KeyError, OverflowError, RuntimeError, TypeError, ValueError, struct.error) as error:
        raise ScenePackageError("Invalid scene package") from error
    return ScenePackage(manifest, scene, observation, atoms, bonds, coordinates)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("package", type=Path)
    args = cli.parse_args()
    print(json_bytes(read_package(args.package).summary()).decode("ascii"))
