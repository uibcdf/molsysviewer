"""Check that the 181L scene travels with its frame and scientific mappings."""

import os
import shutil
import stat
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import pytest
from devtools.benchmarks import portable_scene as portable
from devtools.benchmarks.rendering_181l_scene_package import create_package, verify_against_reference


@pytest.fixture(scope="module")
def archive(tmp_path_factory):
    if not (shared := os.environ.get("MOLSYSVIEWER_RENDERING_DATA")):
        pytest.skip("Select the Ixtlilton rendering evidence root")
    package = tmp_path_factory.mktemp("portable-181l") / "181L-scene.zip"
    create_package(Path(shared), package)
    return package


def members(path):
    with ZipFile(path) as package:
        return {name: package.read(name) for name in package.namelist()}


def changed_scene(original, path, change, *, change_observation=None):
    files = members(original)
    scene = portable._read_json(files["scene.json"])
    change(scene)
    manifest = portable._read_json(files["manifest.json"])
    if change_observation:
        observation = portable._read_json(files["observation.json"])
        change_observation(observation)
        files["observation.json"] = portable.json_bytes(observation)
        digest = sha256(files["observation.json"]).hexdigest()
        scene["source"]["observation_sha256"] = digest
        manifest["members"]["observation.json"] = {"bytes": len(files["observation.json"]), "sha256": digest}
    files["scene.json"] = portable.json_bytes(scene)
    data = files["scene.json"]
    manifest["members"]["scene.json"] = {"bytes": len(data), "sha256": sha256(data).hexdigest()}
    files["manifest.json"] = portable.json_bytes(manifest)
    with ZipFile(path, "w") as output:
        for name, data in files.items():
            output.writestr(name, data)


def test_frozen_scene_reopens_in_a_separate_stdlib_process(archive, tmp_path):
    import json

    reader = tmp_path / "portable_scene.py"
    shutil.copyfile(portable.__file__, reader)
    relocated = tmp_path / archive.name
    shutil.copyfile(archive, relocated)
    command = [sys.executable, "-I", "-B", "-S", str(reader), relocated.name]
    result = subprocess.run(command, cwd=tmp_path, capture_output=True, text=True, check=True, timeout=30)
    recovered = portable.read_package(relocated)
    summary = json.loads(result.stdout)
    assert summary == recovered.summary()
    assert summary["atoms"] == 1441 and summary["bonds"] == 1322
    assert summary["lining_atoms"] == 53 and summary["mouth_sizes"] == [17, 10]
    assert 0 < summary["section_retained_centres"] < 1441
    assert summary["section_retained_centres"] + summary["inverted_section_retained_centres"] == 1441
    label = recovered.scene["labels"][0]
    assert label["atom_indices"] == [82] and label["identities"] == [["A", "10", "ASP", "O"]]
    assert label["anchor_point"] == list(recovered.coordinates[82])


def test_against_the_frozen_reference_and_reproducible_archive(archive, tmp_path):
    source = Path(os.environ["MOLSYSVIEWER_RENDERING_DATA"])
    verified = verify_against_reference(source, archive)
    section = verified.scene["structure"]["section"]
    assert section["retained_side"] == "negative"
    assert section["point"] == [36.00469811320755, 18.18890566037735, 9.343471698113209]
    assert section["point"] != verified.scene["camera"]["target"]
    assert all(portable.retains(section, p, invert=True) != portable.retains(section, p) for p in verified.coordinates)
    assert all(mouth["plane"]["scope"] == "channel-wall" for mouth in verified.scene["channel"]["mouths"])
    rerun = tmp_path / "new.zip"
    create_package(source, rerun)
    assert rerun.read_bytes() == archive.read_bytes()
    with pytest.raises(FileExistsError):
        create_package(source, rerun)
    assert rerun.read_bytes() == archive.read_bytes()


@pytest.mark.parametrize(
    ("change", "error"),
    [
        (lambda scene: scene["channel"]["mouths"].pop(), "both named mouth planes"),
        (lambda scene: scene["channel"]["mouths"][1]["plane"].update(point=[0, 0, 0]), "Mouth plane disagrees"),
        (
            lambda scene: scene["channel"]["mouths"][0]["plane"].update(retained_side="nonnegative"),
            "Mouth plane disagrees",
        ),
        (lambda scene: scene["structure"]["section"].update(scope="channel-wall"), "Invalid clip scope"),
        (lambda scene: scene["structure"]["section"].update(retained_side="nonnegative"), "cut differs"),
        (lambda scene: scene["channel"]["lining"]["identities"][0].__setitem__(3, "N"), "Changed lining atom identity"),
        (lambda scene: scene["labels"][0].update(anchor_point=[0, 0, 0]), "Changed world anchor"),
        (lambda scene: scene["camera"].update(up=[0, 0, 0]), "distinct finite points"),
    ],
)
def test_rejects_changed_science_even_with_updated_member_digest(archive, tmp_path, change, error):
    path = tmp_path / "changed.zip"
    changed_scene(archive, path, change)
    with pytest.raises(portable.ScenePackageError, match=error):
        portable.read_package(path)


def test_a_valid_but_reversed_section_cannot_claim_the_reference(archive, tmp_path):
    path = tmp_path / "reversed.zip"
    changed_scene(
        archive,
        path,
        lambda scene: scene["structure"]["section"].update(retained_side="nonnegative"),
        change_observation=lambda observation: observation["scene"]["sections"][0].update(invert=True),
    )
    restored = portable.read_package(path)
    assert restored.scene["channel"]["mouths"] == portable.read_package(archive).scene["channel"]["mouths"]
    with pytest.raises(ValueError, match="differs from the source figure"):
        verify_against_reference(Path(os.environ["MOLSYSVIEWER_RENDERING_DATA"]), path)


@pytest.mark.parametrize(
    "variant", ["missing", "duplicate", "traversal", "symlink", "compressed", "changed", "new-version", "new-feature"]
)
def test_rejects_unsupported_members(archive, tmp_path, variant):
    files = members(archive)
    path = tmp_path / "invalid.zip"
    if variant == "missing":
        del files["bonds.json"]
    elif variant == "traversal":
        files["../atoms.json"] = files.pop("atoms.json")
    elif variant == "changed":
        files["coordinates.f64le"] = b"x" + files["coordinates.f64le"][1:]
    elif variant in {"new-version", "new-feature"}:
        info = portable._read_json(files["manifest.json"])
        if variant == "new-version":
            info["version"] += 1
        else:
            info["required_features"].append("baked-wall")
        files["manifest.json"] = portable.json_bytes(info)
    with ZipFile(path, "w") as output:
        for name, data in files.items():
            entry = ZipInfo(name)
            if variant == "symlink" and name == "atoms.json":
                entry.external_attr = (stat.S_IFLNK | 0o777) << 16
            if variant == "compressed" and name == "atoms.json":
                entry.compress_type = ZIP_DEFLATED
            output.writestr(entry, data)
        if variant == "duplicate":
            with pytest.warns(UserWarning, match="Duplicate name"):
                output.writestr("atoms.json", files["atoms.json"])
    with pytest.raises(portable.ScenePackageError):
        portable.read_package(path)


def test_accepts_optional_manifest_metadata(archive, tmp_path):
    files = members(archive)
    info = portable._read_json(files["manifest.json"])
    info["metadata"] = {"comment": "Later readers may use this field"}
    files["manifest.json"] = portable.json_bytes(info)
    path = tmp_path / "optional.zip"
    with ZipFile(path, "w") as output:
        for name, data in files.items():
            output.writestr(name, data)
    assert portable.read_package(path).scene == portable.read_package(archive).scene
