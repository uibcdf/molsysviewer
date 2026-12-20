"""Protect the relocated 181L figure and the untouched Cycles producer pixels."""

import os
from pathlib import Path

import numpy as np
import pytest
from devtools.benchmarks import rendering_181l_cycles_figure as figure
from PIL import Image

from molsysviewer import read_figure_evidence


def test_181l_cycles_figure_reopens_and_keeps_source_pixels(tmp_path, monkeypatch):
    if not (data := os.environ.get("MOLSYSVIEWER_RENDERING_DATA")):
        pytest.skip("Select the verified shared 181L figure inputs")
    bundle = tmp_path / "original"
    figure.build(Path(data), bundle)
    folder = bundle.rename(tmp_path / "relocated")
    monkeypatch.chdir(folder)
    summary = figure.receive(folder)
    assert summary["source"] == "181L" and summary["frame"] == 0 and summary["device"] == "CPU"
    assert summary["max_anchor_drift_px"] < 0.05
    row = summary["comparison"]["coverage_thresholds"]["128"]
    assert row["intersection"] / row["union"] > 0.95

    image = folder / f"{figure.STEM}.png"
    record = read_figure_evidence(image)["observation"]
    assert [x["id"] for x in record["anchors"]] == ["lining", "mouth-1", "mouth-2"]
    assert record["anchors"][0]["source_atom_indices"] == [82]
    producer = folder / "cycles-render.png"
    with Image.open(producer) as original, Image.open(image) as composed, Image.open(folder / "overlay.png") as overlay:
        untouched = np.asarray(overlay.getchannel("A")) == 0
        assert np.count_nonzero(untouched) > 400_000
        assert np.array_equal(np.asarray(composed)[untouched], np.asarray(original)[untouched])
        # Swap one valid transparent pixel in the retained producer PNG.
        changed = original.copy()
        changed.putpixel((0, 0), (255, 0, 0, 0))
    changed.save(producer)
    with pytest.raises(ValueError, match="Changed original Cycles samples"):
        figure.receive(folder)
