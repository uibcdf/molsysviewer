"""Validate the native and direct 181L transfer without a browser."""

import json
import os
from pathlib import Path

import pytest
from devtools.benchmarks.rendering_181l_wall_transfer import clipped_area, compare


def test_clip_uses_the_shared_edge_intersection_when_planes_cross_a_triangle():
    vertices = [(-1, -1, 0), (1, -1, 0), (-1, 1, 0)]
    faces = [(0, 1, 2)]
    clips = [{"point": [0, 0, 0], "normal": n, "retained_side": "negative"} for n in [[1, 0, 0], [0, 1, 0]]]
    assert clipped_area(vertices, faces, [])["area_angstrom2"] == 2
    assert clipped_area(vertices, faces, clips[:1])["area_angstrom2"] == 1.5
    assert clipped_area(vertices, faces, clips) == {"triangles": 2, "area_angstrom2": 1.0}


@pytest.fixture(scope="module")
def evidence():
    if not (data := os.environ.get("MOLSYSVIEWER_RENDERING_DATA")):
        pytest.skip("Select the shared 181L frame and wall transfer experiment")
    root = Path(data) / "qualification/pre-1.0"
    package = root / "2026-12-20-181l-scene-package/181L-scene.zip"
    study = Path(os.environ.get("MOLSYSVIEWER_181L_WALL_TRANSFER", root / "2026-12-20-181l-wall-transfer-egl"))
    return package, study, study / "primary/geometry"


def test_both_direct_transfers_recover_the_same_wall(evidence):
    package, study, primary = evidence
    result = compare(package, study / "scene.json", primary, repeat=study / "independent/geometry")
    assert result == json.loads((study / "comparison.json").read_text())
    assert result["independent_replay"] and result["changed_pixels_without_structural_cut"] > 0
    assert result["source_anchor"] == ["A", "10", "ASP", "O"]
    assert result["anchor_drift_px"] < 1
    assert sum(result["structural_triangles"].values()) > 1000
    assert 0 < result["areas"]["both_mouths"]["area_angstrom2"] < result["areas"]["full"]["area_angstrom2"]


@pytest.mark.parametrize(
    ("control", "error"),
    [
        ("omit-section", "Missing or extra plane on structure"),
        ("omit-mouth", "Missing or extra plane on channel wall"),
        ("reverse-mouth", "Wrong retained side on channel wall"),
        ("recenter", "wrong recentering transform"),
        ("anchor", "Asp10 O projection drifted"),
    ],
)
def test_valid_buffers_cannot_replace_their_spatial_receipt(evidence, tmp_path, control, error):
    package, study, primary = evidence
    for source in primary.iterdir():
        if source.name != "native.json":
            (tmp_path / source.name).symlink_to(source)
    receipt = json.loads((primary / "native.json").read_text())
    if control == "omit-section":
        receipt["clipped"][0]["planes"].clear()
    elif control == "omit-mouth":
        receipt["clipped"][-1]["planes"].pop()
    elif control == "reverse-mouth":
        receipt["clipped"][-1]["planes"][0]["invert"] = True
    elif control == "recenter":
        receipt["center"][0] += 1
    else:
        receipt["anchor"]["y"] += 5
    (tmp_path / "native.json").write_text(json.dumps(receipt))
    with pytest.raises(ValueError, match=error):
        compare(package, study / "scene.json", tmp_path)
