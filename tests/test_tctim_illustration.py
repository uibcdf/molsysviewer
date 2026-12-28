"""Read the side-by-side print experiment and reject drift in native receipts."""

import json
import os
from pathlib import Path

import pytest
from devtools.benchmarks.rendering_181l import canonical
from devtools.benchmarks.tctim_illustration import _check_replay, checked_run, inputs, review
from PIL import Image, ImageChops


@pytest.fixture(scope="module")
def evidence():
    if not (root := os.environ.get("MOLSYSVIEWER_RENDERING_DATA")):
        pytest.skip("Select the shared measured TcTIM figure and illustration study")
    data = Path(root)
    _, scalar, bundle = inputs(data)
    path = Path(
        os.environ.get(
            "MOLSYSVIEWER_TCTIM_ILLUSTRATION",
            data / "qualification/pre-1.0/2026-12-20-tctim-illustration-egl",
        )
    )
    reference = json.loads((scalar / "primary.json").read_text())["records"][0]
    return data, path, bundle, reference


def test_compare_and_reopen_without_a_gpu(evidence, tmp_path):
    data, path, bundle, _ = evidence
    regenerated = tmp_path / "proofs"
    review(data, path / "scene.json", path / "primary/images", regenerated, repeat=path / "independent/images")
    assert (regenerated / "summary.json").read_bytes() == (path / "proofs/summary.json").read_bytes()
    for picture in regenerated.glob("*.png"):
        with Image.open(picture) as result, Image.open(path / "proofs" / picture.name) as expected:
            assert ImageChops.difference(result, expected).getbbox() is None
    with Image.open(bundle / "TcTIM-interface.png") as original:
        for background in ("white", "navy"):
            with Image.open(regenerated / f"light-combined-{background}.png") as figure:
                assert (
                    ImageChops.difference(
                        original.crop((2530, 218, 4736, 2018)), figure.crop((2530, 218, 4736, 2018))
                    ).getbbox()
                    is None
                )


def test_december_replay_requires_exact_summaries_and_observations(evidence):
    _, path, _, _ = evidence
    recorded = (path / "scene.json").read_bytes()
    scene = json.loads(recorded)
    summaries = {msg["op"]: msg for msg in scene["messages"]}
    whole, interactions = summaries["set_whole_summary"], summaries["set_interaction_summaries"]
    whole["has_atom_colors"] = False
    interactions["system_revision"] = 1
    _check_replay(recorded, scene)
    current = canonical(scene)
    _check_replay(current, scene)
    with pytest.raises(ValueError, match="replay input"):
        _check_replay(recorded + b"\n", scene)
    for entry, key, changed in (
        (whole, "has_atom_colors", True),
        (interactions, "system_revision", 2),
        (scene["rows"][0], "atom", -1),
    ):
        saved, entry[key] = entry[key], changed
        for original in (recorded, current):
            with pytest.raises(ValueError, match="replay input"):
                _check_replay(original, scene)
        entry[key] = saved


@pytest.mark.parametrize("field", ["pick", "outline", "provenance"])
def test_receipts_reject_changed_controls(evidence, tmp_path, field):
    _, path, _, reference = evidence
    run = path / "primary/images"
    for source in run.glob("*.png"):
        (tmp_path / source.name).symlink_to(source)
    data = json.loads((run / "print.json").read_text())
    if field == "pick":
        data["records"][1]["sites"][0]["hits"][0] = -1
    elif field == "outline":
        data["records"][1]["illustration"]["outline"]["params"]["color"] = 0
    else:
        data["fixture"] = "0" * 64
    (tmp_path / "print.json").write_text(json.dumps(data))
    with pytest.raises(ValueError, match="Changed science|Unexpected native outline|Incorrect projection"):
        checked_run(tmp_path, path / "scene.json", reference)
