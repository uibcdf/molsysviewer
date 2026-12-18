"""Recover the 181L print comparison, including shaded pixels and the independent colour controls."""

import json
import os
from copy import deepcopy
from pathlib import Path

import numpy as np
import pytest
from devtools.benchmarks import rendering_181l_gallery_review as study


def _swatches():
    rgb = [[255, 0, 0], [0, 255, 0], [0, 0, 255], [128] * 3]
    return {k: study.simulate(rgb, v).flatten().tolist() for k, v in study.FILTERS.items()}


def test_linear_light_and_clipping():
    assert _swatches() == {
        "grey": [127, 127, 127, 220, 220, 220, 76, 76, 76, 128, 128, 128],
        "protan": [109, 95, 0, 255, 229, 0, 0, 89, 255, 128, 128, 128],
        "deutan": [163, 144, 0, 239, 214, 58, 0, 61, 251, 128, 128, 128],
        "tritan": [255, 0, 15, 0, 247, 217, 0, 107, 150, 128, 128, 128],
    }
    assert study._alpha(np.array([0, 255], dtype="u1"), np.array([255, 255], dtype="u1")) == {
        "changed_px": 1,
        "max_code": 255,
    }


@pytest.fixture(scope="module")
def files():
    if not (data := os.environ.get("MOLSYSVIEWER_RENDERING_DATA")):
        pytest.skip("Select shared 181L panel, Studio, vector and gallery records")
    root = Path(data) / "qualification/pre-1.0"
    return root / "2026-12-18-181l-gallery-egl", root


def test_recover_gallery(files):
    folder, root = files
    measured, images = study.review(folder, root)
    assert measured == json.loads((folder / "metrics.json").read_text())
    assert len(images) == 16
    assert study.gallery(images) == (folder / "gallery.html").read_text()
    assert _swatches() == json.loads((folder / "swatches.json").read_text())
    for name, changed in (("auto", 0), ("selective", 0), ("carbon", 10), ("neutral", 152)):
        for key, count in (("A-300", 45), ("B-300", 21)):
            info = measured["variants"][name][key]
            assert info["assignments"] == dict(lining=53, nonprotein=152, changed=changed)
            samples = {row["atom"]: row for row in info["samples"]}
            assert len(samples) == count and 82 not in samples
            assert samples[1303]["identity"] == ["E", "BNZ", 400, "C5"]
            assert info["unfiltered_alpha_equal"]


def test_colour_validation_rejects_a_lining_change(files):
    folder, _ = files
    original = json.loads((folder / "auto/A-sites.json").read_text())["themes"]
    changed = deepcopy(original)
    changed[-1]["rows"][0][1] ^= 1
    lining = [i for i, _ in original[-1]["rows"]]
    with study.load_session(folder / "auto/style.msv") as view:
        payload = next(m["payload"] for m in view._build_export_messages() if m["op"] == "load_molsys_payload")
    with pytest.raises(ValueError, match="Changed lining colours"):
        study._colors("auto", payload["atoms"], lining, changed, original)
