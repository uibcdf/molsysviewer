"""Author and reopen a sectioned Movie against the frozen HP35 scale control."""

import argparse
import asyncio
import json
from pathlib import Path

import molsysmt as msm
import molsysmt._rust as rust
import numpy as np
from devtools.benchmarks.rendering_181l import digest, write_json
from devtools.benchmarks.representative_scale_gate import CASE_SPECS, build_representative_molsys

import molsysviewer
from molsysviewer import MolSysView, load_session
from molsysviewer import pyunitwizard as puw

KEYS = ((0, 0), (1700, 5), (3400, 9), (5100, 2))
DURATION = 6800
SELECTION = [5, 15]
SECTION = "hp35-sweep"
FIXTURE_CASES = {
    "519cac39c379f9eb2039c4e6d2886782fb3f2072e03d9205fe12974be98402aa": "large",
    "1358607303b999ffed57c60c21947becf4210549a9a6e2842a2dd63c95ace347": "xlarge",
}


def coordinates(molsys):
    return np.asarray(puw.get_value(molsys.structures.coordinates, to_unit="angstrom"))


def module_origin(module):
    path = Path(module.__file__).resolve(strict=True)
    return {"path": str(path), "sha256": digest(path)}


async def prepare(fixture, work, *, reuse_session=False):
    work.mkdir(parents=True, exist_ok=True)
    manifest = fixture / "SHA256SUMS"
    fixture_digest = digest(manifest)
    case = FIXTURE_CASES[fixture_digest]
    for line in manifest.read_text().splitlines():
        checksum, name = line.split(maxsplit=1)
        assert digest(fixture / name) == checksum, name
    meta = json.loads((fixture / "metadata.json").read_text())
    descriptor, _ = meta["structural_arrays"]
    assert (descriptor["kind"], descriptor["units"], descriptor["layout"]) == (
        "coordinates",
        "angstrom",
        "structure-planar-c",
    )
    n_structures, _, n_atoms = descriptor["shape"]
    assert (n_structures, n_atoms) == (meta["n_structures"], meta["n_atoms"])
    expected = np.fromfile(fixture / "array-0.bin", dtype="<f4").reshape(descriptor["shape"]).transpose(0, 2, 1)
    spec = CASE_SPECS[case]
    atoms_per_copy = n_atoms // spec.copies
    camera_scale = max(size / reference for size, reference in zip(spec.grid, CASE_SPECS["large"].grid, strict=True))
    center = (expected[0].min(axis=0).astype(float) + expected[0].max(axis=0)) / 2
    start, stop = center - [9, 0, 0], center + [11, 0, 0]
    normals = [[1, 0, 0], [0.8, 0.6, 0]]
    session = work / "hp35-section.msv"
    camera = {
        "mode": "perspective",
        "position": (center + camera_scale * np.array([-78, -130, 180])).tolist(),
        "target": center.tolist(),
        "up": [0, 0, 1],
    }
    tracks = [
        {
            "tag": "structures",
            "target": {"domain": "structure"},
            "property": "index",
            "keys": [{"time_ms": time, "value": index, "easing": "linear"} for time, index in KEYS],
        }
    ]
    for property_name, values in [("point", [start / 10, stop / 10]), ("normal", normals)]:
        tracks.append(
            {
                "tag": f"{SECTION}-{property_name}",
                "target": {"domain": "section", "tag": SECTION},
                "property": property_name,
                "keys": [
                    {"time_ms": time, "value": list(value), "easing": "linear"}
                    for time, value in zip((0, DURATION), values, strict=True)
                ],
            }
        )

    original_recipe = None
    if not reuse_session:
        molsys = build_representative_molsys(case, n_structures)
        np.testing.assert_allclose(coordinates(molsys), expected, atol=2e-5, rtol=0)
        with MolSysView(background="light") as view:
            view.load(molsys)
            view.whole.set_representation("cartoon")
            view.active_selection.set(SELECTION)
            view.scene.add_section((start / 10).tolist(), normals[0], tag=SECTION).disable_drag()
            view.movie.set_baseline(DURATION, camera=camera)
            for track in tracks:
                view.movie.add_track(track)
            original_recipe = view.movie.to_dict()
            view.save_session(session)

    with load_session(session) as reopened:
        recipe = reopened.movie.to_dict()
        if original_recipe is not None:
            assert recipe == original_recipe
        assert recipe["duration_ms"] == DURATION
        assert len(recipe["tracks"]) == len(tracks)
        for expected_track, track in zip(tracks, recipe["tracks"], strict=True):
            assert {key: track[key] for key in expected_track} == expected_track
        for key in ("position", "target", "up"):
            assert recipe["baseline"]["camera"][key] == camera[key]
        assert recipe["baseline"]["scene"]["whole"]["representation"] == "cartoon"
        assert list(reopened.active_selection.atom_indices) == SELECTION
        np.testing.assert_allclose(coordinates(reopened.molsys), expected, atol=2e-5, rtol=0)
        for time, index in KEYS:
            assert reopened.movie.evaluate(time)["structure_index"] == index
        export = await reopened.movie.export_async(work / "movie.html", width_px=1024, height_px=720, timeout=180)

    write_json(
        work / "authoring.json",
        {
            "fixture_manifest_sha256": fixture_digest,
            "session_sha256": digest(session),
            "reused_session": reuse_session,
            "offline_html_sha256": digest(work / "movie.html"),
            "runtime": export["manifest"]["assets"],
            "duration_ms": DURATION,
            "structure_keys": KEYS,
            "atom_indices": (*SELECTION, atoms_per_copy + 5, n_atoms - 1),
            "cartoon_mesh_count": spec.copies,
            "active_selection": SELECTION,
            "section_tag": SECTION,
            "section_endpoints_angstrom": [start.tolist(), stop.tolist()],
            "section_normals": normals,
            "origins": {
                "molsysviewer": module_origin(molsysviewer),
                "molsysmt": module_origin(msm),
                "molsysmt._rust": module_origin(rust),
            },
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--reuse-session", action="store_true", help="Validate the saved MSV and recreate its HTML.")
    arguments = parser.parse_args()
    asyncio.run(prepare(arguments.fixture, arguments.output, reuse_session=arguments.reuse_session))
