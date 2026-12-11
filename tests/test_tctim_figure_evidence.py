"""Trace a rendered TcTIM interface to a named result in a fresh interpreter."""

import hashlib
import importlib.util
import json
import os
import runpy
import subprocess
import sys
from collections import Counter
from pathlib import Path

import molsysmt as msm
import pytest
from PIL import Image, PngImagePlugin

import molsysviewer as msv

RECIPE = Path(__file__).resolve().parents[1] / "docs/content/user/cookbook/tctim_interface_figure.py"


def test_gapped_figure_recovers_in_a_new_process_and_rejects_a_changed_observation(tmp_path):
    gap = RECIPE.with_name("trajectory_gap_figure.py")
    recipe = runpy.run_path(str(gap))
    output = tmp_path / "original"
    png = recipe["create"](output)
    received = output.rename(tmp_path / "moved") / png.name
    child = run_recipe("verify", received, tmp_path, recipe=gap)
    result = json.loads(child)
    assert result["statuses"] == ["valid", "undefined-geometry", "valid"]
    assert result["values"][1] is None
    assert all(value > 0 for value in (result["values"][0], result["values"][2]))
    key = "MolSysViewer evidence"
    receipt = msv.read_figure_evidence(received)
    receipt["observation"]["series"]["values"][1] = 0.0
    info = PngImagePlugin.PngInfo()
    info.add_itxt(key, json.dumps(receipt))
    with Image.open(received) as image:
        image.save(received.with_name("altered.png"), pnginfo=info)
    with pytest.raises(ValueError, match="scientific result"):
        recipe["verify"](received.with_name("altered.png"))


def test_reopened_tctim_matches_geometric_reference_and_rejects_changed_coordinates(tmp_path):
    recipe = runpy.run_path(str(RECIPE))
    session = tmp_path / "tctim.msv"
    with msv.demo["1TCD"] as view:
        recipe["prepare_scene"](view)
        original = recipe["scientific_record"](view, "interface")
        view.save_session(session)
    with msv.load_session(session) as view:
        record = recipe["scientific_record"](view, "interface")
        assert record == original
        assert record["source_id"] == "PDB:1TCD" and record["analysis_name"] == "ca-contacts"
        assert record["frame"] == 0 and record["n_contacts"] == 103
        assert Counter(r["chain_id"] for r in record["residues"]) == {"A": 34, "B": 34}
        assert record["units"] == {"distance": "angstrom"} and record["parameters"]["cutoff"] == 8
        assert recipe["recalculate"](view, record) < 2e-5
        # Attach the original result to a different geometry on identical atom axes.
        with msv.demo["1TCD"] as changed:
            atom = record["residues"][0]["atom_indices"][0]
            moved = changed.molsys.structures.coordinates.copy()
            moved[0, atom] += msm.pyunitwizard.quantity([20.0, 0.0, 0.0], "nm")
            msm.set(changed.molsys, element="atom", coordinates=moved)
            changed.interactions.attach(
                view.interactions.get_analysis("ca-contacts"), name="ca-contacts", assume_aligned=True
            )
            with pytest.raises(ValueError, match="different contacting atoms"):
                recipe["recalculate"](changed, record)


def run_recipe(action, path, cwd, recipe=RECIPE):
    # Exercise the CLI from an unrelated directory. Verify the scientific inputs
    # inside each child before it can contribute evidence for the parent checkout.
    files = [
        ("molsysviewer", "viewer/core.py"),
        ("molsysviewer", "viewer/state.py"),
        ("molsysmt", "interactions/result.py"),
        ("molsysmt", "structure/get_distances.py"),
    ]
    roots = {m.__name__: Path(m.__file__).resolve().parent for m in (msm, msv)}
    frozen = {}
    for name, relative in files:
        source = roots[name] / relative
        frozen[str(source)] = hashlib.sha256(source.read_bytes()).hexdigest()
    bootstrap = """
import hashlib, json, pathlib, runpy, sys
import molsysmt, molsysviewer
expected, hashes = json.loads(sys.argv[1])
for module in (molsysmt, molsysviewer):
    actual = str(pathlib.Path(module.__file__).resolve().parent)
    assert actual == expected[module.__name__], (module.__name__, actual, expected[module.__name__])
for path, digest in hashes.items():
    assert hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest() == digest
sys.argv = sys.argv[2:]
runpy.run_path(sys.argv[0], run_name="__main__")
"""
    # Preserve import precedence when one prefix contains both packages and
    # the parent imports one component from a separate source checkout.
    source_path = os.pathsep.join(dict.fromkeys(str(Path(path or ".").resolve()) for path in sys.path))
    run = subprocess.run(
        [
            sys.executable,
            "-c",
            bootstrap,
            json.dumps(({k: str(v) for k, v in roots.items()}, frozen)),
            str(recipe),
            action,
            str(path),
        ],
        cwd=cwd,
        env={**os.environ, "PYTHONPATH": source_path},
        text=True,
        capture_output=True,
        timeout=120,
    )
    assert run.returncode == 0, run.stdout + run.stderr
    return run.stdout


@pytest.mark.skipif(
    not any(importlib.util.find_spec(name) for name in ("PySide6", "PySide6_uibcdf", "playwright")),
    reason="A headless PNG renderer is required for the real figure",
)
def test_figure_is_the_entry_point_after_moving_the_files(tmp_path):
    recipe = runpy.run_path(str(RECIPE))
    bundle = tmp_path / "written"
    run_recipe("create", bundle, tmp_path)
    received = bundle.rename(tmp_path / "received")
    png = received / "tctim-interface.png"
    record = json.loads(run_recipe("verify", png, tmp_path))
    assert record["n_contacts"] == 103 and len(record["residues"]) == 68
    assert record["max_distance_error_angstrom"] < 2e-5
    story = recipe["create_story"](png, received / "story.msv")
    with msv.load_session(story) as view:
        rows = [next(row for row in record["residues"] if row["chain_id"] == chain) for chain in ("A", "B")]
        tags = view.annotations.tags()
        assert [view.annotations.info(tag)["atom_indices"] for tag in tags] == [row["atom_indices"] for row in rows]
        assert view.active_selection.atom_indices == rows[1]["atom_indices"]
        legend = view.export_state()["legend"]["items"]
        captions = [entry["label"] for entry in legend]
        assert [entry["color"] for entry in legend] == [0xD55E00, 0x0072B2]
        assert captions == [view.annotations.info(tag)["text"] for tag in tags]
        for at, expected in [(0, [False, False]), (500, [True, False]), (1250, [True, True])]:
            assert [
                row["visible"] for row in view.movie.evaluate(at)["visibility"] if row["domain"] == "annotation"
            ] == expected
        captions[0] += " (reviewed)"
        assert recipe["set_story_labels"](view, zip(rows, captions, strict=True)) == tags
        assert (
            view.annotations.info(tags[0])["text"] == view.export_state()["legend"]["items"][0]["label"] == captions[0]
        )
    with Image.open(png) as original:
        key = recipe["PNG_KEY"]
        evidence = json.loads(original.info[key])
        assert "103 cross-chain pairs" in original.info["Description"]
        assert evidence["observation"]["chain_colors"] == record["chain_colors"] == recipe["COLORS"]
        pixels = original.convert("RGBA")

    def changed(metadata, image):
        path = received / "edited.png"
        info = PngImagePlugin.PngInfo()
        info.add_itxt(key, json.dumps(metadata))
        image.save(path, pnginfo=info)
        return path

    wrong_result = {**evidence, "observation": {**evidence["observation"], "frame": 1}}
    with pytest.raises(ValueError, match="scientific result"):
        recipe["verify"](changed(wrong_result, pixels))
    pixels.putpixel((0, 0), (255, 0, 255, 255))
    with pytest.raises(ValueError, match="pixels"):
        recipe["verify"](changed(evidence, pixels))
    with msv.demo["dialanine"] as view:
        view.save_session(received / evidence["session"])
    with pytest.raises(ValueError, match="Session SHA-256"):
        recipe["verify"](png)
