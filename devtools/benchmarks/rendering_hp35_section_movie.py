"""Author and reopen a sectioned Movie against the frozen HP35 scale control."""

import argparse
import asyncio
import json
from pathlib import Path

import molsysmt as msm
import molsysmt._rust as rust
import numpy as np
from devtools.benchmarks.rendering_181l import digest, write_json
from devtools.benchmarks.representative_scale_gate import build_representative_molsys

import molsysviewer
from molsysviewer import MolSysView, load_session
from molsysviewer import pyunitwizard as puw

KEYS = ((0, 0), (1700, 5), (3400, 9), (5100, 2))
DURATION = 6800
ATOMS = (5, 15, 4374, 104855)
SELECTION = [5, 15]
SECTION = "hp35-sweep"
FIXTURE_MANIFEST = "519cac39c379f9eb2039c4e6d2886782fb3f2072e03d9205fe12974be98402aa"


def coordinates(molsys):
    return np.asarray(puw.get_value(molsys.structures.coordinates, to_unit="angstrom"))


def module_origin(module):
    path = Path(module.__file__).resolve(strict=True)
    return {"path": str(path), "sha256": digest(path)}


async def prepare(fixture, work):
    work.mkdir(parents=True, exist_ok=True)
    manifest = fixture / "SHA256SUMS"
    assert digest(manifest) == FIXTURE_MANIFEST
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
    expected = np.fromfile(fixture / "array-0.bin", dtype="<f4").reshape(10, 3, 104856).transpose(0, 2, 1)
    molsys = build_representative_molsys("large", 10)
    np.testing.assert_allclose(coordinates(molsys), expected, atol=2e-5, rtol=0)

    center = (expected[0].min(axis=0).astype(float) + expected[0].max(axis=0)) / 2
    start, stop = center - [9, 0, 0], center + [11, 0, 0]
    normals = [[1, 0, 0], [0.8, 0.6, 0]]
    session = work / "hp35-section.msv"
    with MolSysView(background="light") as view:
        view.load(molsys)
        view.whole.set_representation("cartoon")
        view.active_selection.set(SELECTION)
        view.scene.add_section((start / 10).tolist(), normals[0], tag=SECTION).disable_drag()
        view.movie.set_baseline(
            DURATION,
            camera={
                "mode": "perspective",
                "position": (center + [-78, -130, 180]).tolist(),
                "target": center.tolist(),
                "up": [0, 0, 1],
            },
        )
        view.movie.add_track(
            {
                "tag": "structures",
                "target": {"domain": "structure"},
                "property": "index",
                "keys": [{"time_ms": time, "value": index} for time, index in KEYS],
            }
        )
        for property_name, values in [("point", [start / 10, stop / 10]), ("normal", normals)]:
            view.movie.add_track(
                {
                    "tag": f"{SECTION}-{property_name}",
                    "target": {"domain": "section", "tag": SECTION},
                    "property": property_name,
                    "keys": [{"time_ms": time, "value": list(value)} for time, value in zip((0, DURATION), values)],
                }
            )
        recipe = view.movie.to_dict()
        view.save_session(session)

    with load_session(session) as reopened:
        assert reopened.movie.to_dict() == recipe
        assert list(reopened.active_selection.atom_indices) == SELECTION
        np.testing.assert_allclose(coordinates(reopened.molsys), expected, atol=2e-5, rtol=0)
        for time, index in KEYS:
            assert reopened.movie.evaluate(time)["structure_index"] == index
        export = await reopened.movie.export_async(work / "movie.html", width_px=1024, height_px=720, timeout=180)

    write_json(
        work / "authoring.json",
        {
            "fixture_manifest_sha256": digest(fixture / "SHA256SUMS"),
            "session_sha256": digest(session),
            "offline_html_sha256": digest(work / "movie.html"),
            "runtime": export["manifest"]["assets"],
            "duration_ms": DURATION,
            "structure_keys": KEYS,
            "atom_indices": ATOMS,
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
    arguments = parser.parse_args()
    asyncio.run(prepare(arguments.fixture, arguments.output))
