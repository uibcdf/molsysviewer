"""Offline checks for the Studio hierarchy measurements on the tiled HP35 fixtures."""

import json
import os
from collections import Counter
from pathlib import Path

import pytest
from devtools.benchmarks.trajectory_orbit import revisit_summary, summarize


@pytest.fixture(scope="module")
def data():
    if not (root := os.environ.get("MOLSYSVIEWER_RENDERING_DATA")):
        pytest.skip("Select the HP35 Studio and trajectory measurements")
    shared = Path(root) / "qualification/pre-1.0"
    return shared / "2026-12-15-hp35-state-egl", shared / "2026-12-16-hp35-studio-egl"


def _series(folder, fixtures, size):
    launches = [json.loads((folder / f"run-{i}.json").read_text()) for i in range(1, 4)]
    assert summarize(fixtures, size, launches) == json.loads((folder / "summary.json").read_text())
    return launches


@pytest.mark.parametrize("size", ["large", "xlarge"])
def test_studio_comparison_keeps_draws_renderer_and_membership(data, size):
    reference, results = data
    fixtures = reference / "polymer/fixtures"
    before = _series(reference / "studio" / size, fixtures, size)
    current = _series(results / size, fixtures, size)
    diagnostics = []
    kind = "geometry-mount-1" if size == "xlarge" else "studio-clicks-1"
    probe = "mount" if size == "xlarge" else "click"
    for suffix in ("before", "after"):
        row = json.loads((results / f"{probe}-{suffix}/run-1.json").read_text())
        assert row["schemaVersion"] == kind
        with pytest.raises(ValueError, match="standard trajectory benchmark schema"):
            summarize(fixtures, size, [*current[:2], row])
        diagnostics.append(row)

    if size == "large":
        current.extend(_series(results / "memory-large", fixtures, size))
    control = before[0]["browser"]
    for sample in current + diagnostics:
        for key in ("fixtureFiles", "pythonPreparation", "drawCriterion", "case", "structures"):
            assert sample[key] == before[0][key]
        browser = sample["browser"]
        assert set(browser["pinned"]) == {"controller", "structure", "model", "axis", "buffer"}
        assert not browser["survivors"] and not browser["detached"]
        for key in ("drawWitnesses", "rendering"):
            assert browser[key] == control[key]
        for key in ("camera", "wholeReprs", "viewport"):
            assert browser["orbit"][key] == control["orbit"][key]
        assert revisit_summary(browser["revisits"])["same_model"] == 100
        for row, original in zip(browser["revisits"], control["revisits"], strict=True):
            assert row["witness"] == original["witness"]
            stages = row["tree"]["stages"]
            for new, old in zip(stages, original["tree"]["stages"], strict=True):
                for key in ("transformer", "component", "atoms", "representation", "visuals", "objectTypes"):
                    assert new.get(key) == old.get(key)


@pytest.mark.parametrize("series", ["memory-large", "xlarge"])
def test_graphics_samples_distinguish_missing_and_measured_memory(data, series):
    _, results = data
    rows = json.loads((results / series / "graphics.json").read_text())
    assert {row["run"] for row in rows} == {1, 2, 3}
    assert all(a["elapsed_s"] < b["elapsed_s"] for a, b in zip(rows, rows[1:]))
    for run in range(1, 4):
        samples = [row for row in rows if row["run"] == run]
        assert all(row["gpu_processes"] == 1 and len(row["fb_MB"]) <= 1 for row in samples)
        measured = [value for row in samples for value in row["fb_MB"]]
        assert measured and max(measured) > 0


def test_studio_mount_preserves_rows_and_times_all_water_units(data):
    _, results = data
    for suffix, passes in (("before", 4), ("after", 1)):
        b = json.loads((results / f"mount-{suffix}/run-1.json").read_text())["browser"]
        mount = b["mount"]
        assert mount["total"] == 93168
        assert Counter((chain, groups) for chain, groups, _ in mount["strips"]) == {
            (str(i), 1256 if i % 2 else 38): passes for i in range(144)
        }
        assert [step["open"] for step in mount["expansion"]] == [True, False, True, False]
        for step in mount["expansion"]:
            assert 0 <= step["sync"] <= step["settled"] and step["frames"] >= 2
        for row in b["revisits"]:
            (water,) = [s for s in row["tree"]["stages"] if s.get("component") == "Water"]
            lines, points = row["line"]
            assert [lines["name"], points["name"]] == water["visuals"] == ["intra-bond", "element-point"]
            assert lines["atoms"] == points["atoms"] == water["atoms"] == 270864
            assert (
                water["startMs"] <= lines["start"] < lines["end"] <= points["start"] < points["end"] <= water["endMs"]
            )
            assert len(row["geo"]) == 72
            prev = lines["start"]
            for start, links, built, end, atoms, bonds, count in row["geo"]:
                assert prev <= start <= links <= built <= end <= lines["end"]
                assert (atoms, bonds, count) == (3762, 2508, 5016)
                prev = end


def test_studio_selection_keeps_source_atoms_and_pixels(data):
    reference, results = data
    atoms = json.loads((reference / "polymer/fixtures/large/metadata.json").read_text())["atoms"]
    for suffix, retained in (("before", 0), ("after", 38)):
        b = json.loads((results / f"click-{suffix}/run-1.json").read_text())["browser"]
        assert b["total"] == 31056
        assert [(s["mode"], s["i"], s["selected"]) for s in b["samples"]] == [
            ("select", 1, 1),
            ("select", 3, 3),
            ("context", 6, 3),
            ("clear", 6, 3),
        ]
        for sample in b["samples"]:
            assert sample["count"] == 38 and sample["retained"] == retained
            assert 0 <= sample["sync"] <= sample["twoFrames"]
            expected = [i for i, residue in enumerate(atoms["residue_index"]) if residue == sample["selected"]]
            assert sample["atoms"] == expected
            assert {atoms["residue_name"][i] for i in expected} == ({"MET"} if sample["selected"] == 1 else {"SER"})
    for name in ("selected.png", "context.png"):
        assert (results / "click-before" / name).read_bytes() == (results / "click-after" / name).read_bytes()
    assert (results / "click-after/selected.png").read_bytes() != (results / "click-after/context.png").read_bytes()
