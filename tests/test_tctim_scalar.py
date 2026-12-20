"""Recover interface distances and verify native colours and sampled PNGs offline."""

import json
import os
from pathlib import Path

import numpy as np
import pytest
from devtools.benchmarks.rendering_181l import canonical, digest
from devtools.benchmarks.tctim_scalar import describe


def _read(path):
    return json.loads(path.read_text())


@pytest.fixture(scope="module")
def scalar():
    if not (data := os.environ.get("MOLSYSVIEWER_RENDERING_DATA")):
        pytest.skip("Select the shared TcTIM scalar and interface records")
    root = Path(data) / "qualification/pre-1.0"
    study = root / "2026-12-18-tctim-scalar-egl"
    source = root / "2026-12-16-tctim-hover-egl/interface.msv"
    record, messages = describe(source, study / "distances.msv")
    assert json.loads(canonical(record)) == _read(study / "observation.json")
    return study, record, messages


def test_distances_and_colours_recovered_from_both_chains(scalar):
    _, record, messages = scalar
    xyz = np.array(
        next(m["payload"] for m in messages if m["op"] == "load_molsys_payload")["structures"][0]["coordinates"]
    )
    assert record["range"] == [4.0, 8.0] and record["unit"] == "angstrom"
    assert len(record["palette"]) == 256
    rows = record["rows"]
    assert len(rows) == len({r["atom"] for r in rows}) == 68
    for row in rows:
        # Derive the closest partner from the coordinates without consulting
        # the measured distances. All partners within the cutoff are present.
        opposite = [r["atom"] for r in rows if r["chain"] != row["chain"]]
        assert len(opposite) == 34
        distances = np.linalg.norm(xyz[opposite] - xyz[row["atom"]], axis=1)
        assert opposite[np.argmin(distances)] == row["partner"]
        assert min(distances) == pytest.approx(row["distance"], rel=0, abs=2e-5)
        assert record["palette"][round(255 * (row["distance"] - 4) / 4)] == row["color"]
    assert len({r["distance"] for r in rows}) == 56
    assert len({r["color"] for r in rows}) == 49
    by_atom = {r["atom"]: r for r in rows}
    assert by_atom[768]["partner"] == 2680 and by_atom[2680]["partner"] == 768
    assert by_atom[768]["distance"] == by_atom[2680]["distance"] < by_atom[701]["distance"]
    assert by_atom[768]["color"] == by_atom[2680]["color"] != by_atom[701]["color"]


def test_scalar_print_recovery_and_native_picks(scalar):
    study, record, _ = scalar
    # The archived browser receipt belongs to the producer's complete runtime
    # snapshot, including its add-on catalogue. The live reader's messages
    # are checked independently against the scientific observation above.
    fixture, filename = (study / "fixture.sha256.txt").read_text().split()
    assert filename == "scene.json" and len(bytes.fromhex(fixture)) == 32
    expected = {(r["chain"], r["atom"]): r["color"] for r in record["rows"]}
    stages = [
        ("ordinary", 0, False),
        ("denoised", 64, True),
        ("raw", 64, False),
        ("long", 256, True),
        ("repeat", 64, True),
        ("restored", 0, False),
    ]
    first = _read(study / "primary.json")["records"][0]
    for trial in ("primary", "independent"):
        data = _read(study / f"{trial}.json")
        assert data["fixture"] == fixture and "RTX 2080 Ti" in data["renderer"]
        for item, (stage, count, denoise) in zip(data["records"], stages, strict=True):
            assert item["stage"] == stage and item["sampleLevel"] == 4 and item["ms"] > 0
            assert item["before"] == item["after"] == first["before"]
            assert item["sites"] == first["sites"]
            assert {(s["chain"], s["atom"]): s["color"] for s in item["sites"]} == expected
            assert item["labels"] == [key["label"] for key in record["legend"]]
            assert item["swatches"] == first["swatches"] and item["box"] == first["box"]
            name = {"repeat": "denoised", "restored": "ordinary"}.get(stage, stage)
            assert digest(study / f"{name}.png") == item["hash"]
            if count:
                assert item["requested"] == dict(mode="ssgi", iterations=count, denoise=denoise)
                assert item["actual"] == dict(item["requested"], schedule="ssgi-ramp-v1", sample_level=4)
            else:
                assert item["requested"] is item["actual"] is None


def test_scalar_print_key_and_fine_differences(scalar):
    from PIL import Image

    study, record, _ = scalar
    first = _read(study / "primary.json")["records"][0]
    sites = [s for s in first["sites"] if s["hits"] == [s["atom"]] * 5]
    assert [sum(s["chain"] == chain for s in sites) for chain in "AB"] == [9, 11]
    key = None
    for name in ("ordinary", "denoised", "raw", "long"):
        with Image.open(study / f"{name}.png") as image:
            assert image.size == (2400, 1800)
            pixels = np.asarray(image.convert("RGB"))
        box = first["box"]
        x, y = box["x"], box["y"]
        stamp = pixels[y : y + int(np.ceil(box["height"])), x : x + int(np.ceil(box["width"]))]
        if key is None:
            key = stamp.copy()
        np.testing.assert_array_equal(stamp, key)
        for chip, expected in zip(first["swatches"], record["legend"], strict=True):
            assert bytes(pixels[chip["y"], chip["x"]]) == expected["color"].to_bytes(3, "big")
        patches = {}
        for s in sites:
            x, y = s["x"], s["y"]
            patches[s["atom"]] = pixels[y - 2 : y + 3, x - 2 : x + 3].astype(float)
        centres = {atom: np.median(patch, axis=(0, 1)) for atom, patch in patches.items()}
        variation = np.mean([abs(np.diff(patch, axis=axis)).mean() for patch in patches.values() for axis in (0, 1)])
        assert round(float(variation), 3) == {"ordinary": 0.978, "denoised": 1.662, "raw": 6.591, "long": 0.965}[name]
        # The same measured pair differs more in the shaded image than two
        # different, nearby values. Quantitative reading requires the data.
        equal = abs(centres[768] - centres[2680]).max()
        close = abs(centres[768] - centres[701]).max()
        assert (equal, close) == {"ordinary": (26, 11), "denoised": (16, 2), "raw": (15, 2), "long": (18, 2)}[name]
