"""Reconstruct the synthetic contact proof and check print coordinates with a second reader."""

import importlib.util
import os
import subprocess
import sys
from copy import deepcopy
from pathlib import Path

import pytest
from devtools.benchmarks import tctim_persistence as chart


def test_scenarios_preserve_missing_and_excluded_frames():
    with chart.make_interface_view(source_frames=chart.FRAMES) as view:
        data = chart.observation(view)
        weighted = view.interactions.contact_persistence("interface", group_pair=(0, 249), weights=chart.WEIGHTS)
    assert data["synthetic"] and data["parameters"]["synthetic"]
    for name, fraction, low, high in (("uniform", 1 / 2, 1 / 3, 2 / 3), ("weighted", 2 / 3, 2 / 53, 52 / 53)):
        values = data[name]
        assert [values[k] for k in ("fraction", "if_18_absent", "if_18_present")] == [fraction, low, high]
        assert [row["count"] for row in values["frames"]] == [3, 0, None, None]
    for index in (2, 3):
        invalid = deepcopy(weighted)
        invalid["frames"][index]["count"] = 0
        with pytest.raises(ValueError, match="Changed coverage"):
            chart._presence(invalid, chart.WEIGHTS)
    with pytest.raises(ValueError, match="Incorrect weighted counts"):
        chart._presence(dict(weighted, denominator=53), chart.WEIGHTS)


@pytest.fixture(scope="module")
def folder():
    if not (data := os.environ.get("MOLSYSVIEWER_RENDERING_DATA")):
        pytest.skip("Select the shared TcTIM synthetic persistence proof")
    return Path(data) / "qualification/pre-1.0/2026-12-18-tctim-persistence/print"


def test_recover_synthetic_occurrences(folder):
    record = chart.verify(folder)
    assert [r["distance_nm"] for r in record["occurrences"]] == [0.30, 0.31, 0.35]
    assert [r["names"] for r in record["occurrences"]] == [["A N", "B N"], ["A N", "B N"], ["A CA", "B N"]]
    with chart.load_session(folder / f"{chart.STEM}.msv") as view:
        query = view.interactions.get_analysis("contacts").query(structure_indices=[0]).to_dict()
        assert query["measurements"]["distance"].tolist() == [0.4, 0.3, 0.31, 0.35]
        assert [r["occurrence"] for r in record["occurrences"]] == [1, 2, 3]
        view.interactions["interface"].set_filter(structure_indices=[0, 2])
        with pytest.raises(ValueError, match="Changed filter"):
            chart.observation(view)


@pytest.mark.skipif(importlib.util.find_spec("PySide6") is None, reason="Independent proof requires Qt PDF")
def test_print_coordinates_and_labels(folder):
    subprocess.run(
        [sys.executable, "-B", "-m", "devtools.benchmarks.tctim_persistence_pdf", folder],
        check=True,
        timeout=60,
    )
