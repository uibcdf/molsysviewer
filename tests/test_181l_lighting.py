"""Replay the saved 181L PNG lighting evidence without a browser or display."""

import hashlib
import json
import os
from pathlib import Path

import numpy as np
import pytest
from devtools.benchmarks.rendering_181l import REFERENCE, digest


def _read(path):
    return json.loads(path.read_text())


@pytest.fixture(scope="module")
def lighting():
    if not (root := os.environ.get("MOLSYSVIEWER_RENDERING_DATA")):
        pytest.skip("Select the shared lighting records and original MSVs")
    return Path(root) / REFERENCE.parent / "2026-12-17-181l-lighting"


def _rgb(root, sha):
    from PIL import Image

    path = root / "images" / f"{sha}.png"
    assert digest(path) == sha
    with Image.open(path) as image:
        assert image.size == (320, 240)
        return np.asarray(image.convert("RGB"), dtype=np.int16)


@pytest.mark.parametrize("folder", ["final-sw", "final-egl", "reverse-egl"])
def test_181l_native_passes_and_pixel_recovery(lighting, folder):
    software = folder == "final-sw"
    directory = lighting / folder
    source = Path(os.environ["MOLSYSVIEWER_RENDERING_DATA"]) / "qualification/0.25/visual"
    for mode in ("wall", "solid", "wireframe", "levels"):
        trials = {(route, 4, "repeatable") for route in ("ordinary", "cancellable")}
        if mode == "wall" and not software:
            trials.update((route, 4, "adaptive") for route in ("ordinary", "cancellable"))
            trials.update(("cancellable", n, "repeatable") for n in (16, 64, 256))
        ordinary, lit = set(), set()
        for route, count, policy in trials:
            record = _read(directory / f"{mode}-{route}-{count}-{policy}.json")
            assert (record["mode"], record["route"]) == (mode, route)
            assert record["scene"] == digest(source / f"181L-{mode}.msv")
            assert ("SwiftShader" if software else "RTX 2080 Ti") in record["renderer"]
            assert record["options"]["sampleLevel"] == 2
            settings = record["illumination"]
            assert settings["enabled"] and settings["denoise"]
            assert 2 ** settings["maxIterations"] == count
            assert (settings["targetFps"] == 0) == (policy == "repeatable")
            images = record["images"]
            assert [i["stage"] for i in images] == ["ordinary", "ssgi", "restored"]
            assert [i["ordinary"] for i in images] == [1, 0, 1]
            assert [i["iterations"] for i in images] == [[], list(range(1, count + 1)), []]
            assert all(i["reads"] == 1 and i["ms"] > 0 for i in images)
            before, traced, after = images
            assert before["sha256"] == after["sha256"]
            assert before["rays"] == after["rays"] == []
            ordinary.add(before["sha256"])
            delta = abs(_rgb(lighting, before["sha256"]) - _rgb(lighting, traced["sha256"]))
            assert np.count_nonzero(delta.max(axis=-1) > 3) == record["changed"] > 0
            rays = traced["rays"]
            assert [r["iteration"] for r in rays] == list(range(count))
            assert all(r["rendersPerFrame"] == 1 for r in rays)
            if policy == "repeatable":
                assert [r["steps"] for r in rays] == [min(16 + i, 32) for i in range(count)]
                assert [r["refineSteps"] for r in rays] == [min(4, max(1, i - 15)) for i in range(count)]
                if count == 4:
                    lit.add(traced["sha256"])
        assert len(ordinary) == len(lit) == 1


def test_181l_four_iterations_alone_do_not_determine_pixels(lighting):
    def image(folder, route, policy):
        return _read(lighting / folder / f"wall-{route}-4-{policy}.json")["images"][1]

    first = image("final-egl", "ordinary", "adaptive")
    second = image("final-egl", "cancellable", "adaptive")
    assert [r["steps"] for r in first["rays"]] == [16, 16, 17, 18]
    assert [r["steps"] for r in second["rays"]] == [16, 17, 18, 19]
    assert first["sha256"] != second["sha256"]
    cold = image("reverse-egl", "ordinary", "repeatable")
    for row in (first, cold):
        assert row["rays"][1]["at"] - row["rays"][0]["at"] > 300
    assert (
        np.count_nonzero(abs(_rgb(lighting, first["sha256"]) - _rgb(lighting, second["sha256"])).max(axis=-1) > 3)
        == 3481
    )
    for folder in ("final-egl", "reverse-egl"):
        for route in ("ordinary", "cancellable"):
            assert image(folder, route, "repeatable")["sha256"] == second["sha256"]


def test_181l_egl_wall_convergence_with_reversed_order(lighting):
    series = []
    for folder in ("final-egl", "reverse-egl"):
        trial = lighting / folder
        assert (trial / "cache-bytes.txt").read_text().strip() == "0"
        images = [_read(trial / f"wall-cancellable-{n}-repeatable.json")["images"][1] for n in (4, 16, 64, 256)]
        series.append([image["sha256"] for image in images])
    assert series[0] == series[1]
    *samples, reference = [_rgb(lighting, sha) for sha in series[0]]
    assert [np.count_nonzero(abs(x - reference).max(axis=-1) > 3) for x in samples] == [15217, 10773, 2114]


@pytest.fixture(scope="module")
def illumination_api(lighting):
    return lighting.with_name("2026-12-17-181l-illumination-api")


@pytest.mark.parametrize("backend,expected", [("egl", 11), ("sw", 8)])
def test_181l_production_tracing_matches_experimental_pass(lighting, illumination_api, backend, expected):
    inputs = _read(illumination_api / "inputs.json")
    assert inputs["previous_manifest_sha256"] == digest(lighting / "SHA256SUMS")
    assert _read(illumination_api / "imports.json")["molsysmt"] == _read(lighting / "imports.json")["molsysmt"]
    service = inputs["services"][backend]
    assert service["interrupt"] == {
        "steps": 2,
        "receipts": 0,
        "rejected": True,
        "error": "SSGI_UNSUPPORTED",
        "recovered": True,
    }
    assert service["picks"] == inputs["services"]["sw"]["picks"]
    picks = {p["mode"]: p for p in service["picks"]}
    assert set(picks) == {"wall", "solid", "wireframe", "levels"}
    for mode, picked in picks.items():
        assert picked["labels"] == [82] and picked["lining"] == 53
        assert picked["pickedAtoms"] == (53 if mode == "wall" else 0)
        assert sum(layer["clips"] for layer in picked["layers"]) == (2 if mode == "wall" else 0)
    reference = lighting / f"final-{backend}"
    trials = sorted((illumination_api / backend).glob("*-repeatable.json"))
    assert len(trials) == expected
    assert [p.name for p in trials] == sorted(p.name for p in reference.glob("*-repeatable.json"))
    for path in trials:
        previous = _read(reference / path.name)
        trial = _read(path)
        assert trial["scene"] == picks[trial["mode"]]["sha256"]
        for key in ("mode", "route", "scene", "renderer", "browser", "camera", "options", "illumination"):
            assert trial[key] == previous[key]
        count = 2 ** trial["illumination"]["maxIterations"]
        receipt = dict(mode="ssgi", iterations=count, denoise=True, schedule="ssgi-ramp-v1", sample_level=2)
        assert [row["records"] for row in trial["images"]] == [[], [receipt], []]
        for image, control in zip(trial["images"], previous["images"], strict=True):
            assert image["ms"] > 0
            for key in ("stage", "sha256", "reads", "ordinary", "iterations"):
                assert image[key] == control[key]
            assert digest(lighting / "images" / (image["sha256"] + ".png")) == image["sha256"]
            for ray, original in zip(image["rays"], control["rays"], strict=True):
                for key in ("iteration", "steps", "refineSteps", "rendersPerFrame"):
                    assert ray[key] == original[key]


@pytest.mark.parametrize("folder,ordinary,denoise", [("qt", "ordinary.png", True), ("jupyter", "test.png", False)])
def test_python_png_illumination_receipts_and_recovery(illumination_api, folder, ordinary, denoise):
    from PIL import Image

    directory = illumination_api / folder
    with Image.open(directory / "ssgi.png") as lit, Image.open(directory / ordinary) as before:
        assert lit.size == before.size == ((320, 240) if denoise else (160, 120))
        assert lit.convert("RGBA").tobytes() != before.convert("RGBA").tobytes()
        assert "MolSysViewer illumination" not in before.info
        receipt = json.loads(lit.info["MolSysViewer illumination"])
        request = dict(mode="ssgi", iterations=4, denoise=denoise)
        assert receipt["requested"] == request
        assert receipt["actual"] == dict(request, schedule="ssgi-ramp-v1", sample_level=4)
    if folder == "qt":
        assert digest(directory / ordinary) == digest(directory / "again.png")
    else:
        live = _read(directory / "receipt.json")
        assert live["illumination"] == receipt and live["png_recovered"] and live["panel_busy_then_recovered"]
        assert live["process_cleanup"]["survivors"] == live["process_cleanup"]["errors"] == []
        assert live["unexpected_page_errors"] == [] and live["png_cycles"] == 30
        assert [row["action"] for row in live["png_replies"]] == ["hold", "retry"] * 30
        for key in ("id_sha256", "revision_sha256"):
            assert len({row[key] for row in live["png_replies"]}) == 60
        for name in (ordinary, "ssgi.png", "witness.png"):
            with Image.open(directory / name) as image:
                assert hashlib.sha256(image.convert("RGBA").tobytes()).hexdigest() == live["rgba_sha256"][name]


@pytest.mark.parametrize(("scene", "atoms", "representations"), [("wall", 1441, 8), ("pentalanine", 62, 4)])
def test_studio_downloads_match_the_origin_and_recover(lighting, scene, atoms, representations):
    from PIL import Image

    root = lighting.parent / "2026-12-18-studio-illumination"
    inputs = _read(root / "inputs.json")
    source = Path(os.environ["MOLSYSVIEWER_RENDERING_DATA"]) / "qualification/0.25/visual/181L-wall.msv"
    assert inputs["session"] == digest(source)
    directory = root / scene
    modules = _read(directory / "imports.json")
    assert {key: len(value) for key, value in modules.items()} == inputs["modules"][scene]
    baseline = _read(directory / "ordinary.json")["before"]
    assert (baseline["atoms"], baseline["representations"]) == (atoms, representations)
    trials = {"ordinary": 0, "local-lit": 4, "detached-lit": 4, "restored": 0}
    if scene == "wall":
        trials["denoised"] = 64
    hashes = {}
    for name, count in trials.items():
        record = _read(directory / f"{name}.json")
        assert record["ms"] > 0 and record["before"] == record["after"] == baseline
        path = directory / f"{name}.png"
        with Image.open(path) as image:
            assert list(image.size) == baseline["size"] == [520, 400]
            metadata = image.info.get("MolSysViewer illumination")
            image.verify()
        if count:
            requested = {"mode": "ssgi", "iterations": count, "denoise": count == 64}
            actual = dict(requested, schedule="ssgi-ramp-v1", sample_level=4)
            assert json.loads(metadata) == record["report"] == {"requested": requested, "actual": actual}
        else:
            assert metadata is record["report"] is None
        with Image.open(path) as image:
            rgba = image.convert("RGBA").tobytes()
        assert hashlib.sha256(rgba).hexdigest() == record["pixels"]["sha256"]
        hashes[name] = digest(path)
    assert hashes["ordinary"] == hashes["restored"]
    assert hashes["local-lit"] == hashes["detached-lit"]
    assert len(set(hashes.values())) == len(set(trials.values()))
