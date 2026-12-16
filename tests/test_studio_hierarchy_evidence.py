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
    folder = results.parent / "2026-12-16-hp35-layout-egl"
    if size == "large":
        current.extend(_series(results / "memory-large", fixtures, size))
        probes = {
            folder / "isolate": "studio-layout-probe-1",
            folder / "contain": "studio-containment-1",
            folder / "flex": "studio-flex-probe-1",
            folder / "body": "studio-body-probe-1",
        }
        traces = results.parent / "2026-12-16-hp35-selection-egl"
        for launch in range(1, 4):
            probes[traces / f"trace-{launch}"] = "studio-timeline-1"
            probes[folder / f"forward-{launch}"] = "studio-timeline-1"
            probes[folder / f"indexed-{launch}"] = "studio-timeline-1"
            for case in ("reverse", "replay", "indexed-reverse"):
                probes[folder / f"{case}-{launch}"] = "studio-reverse-1"
        for launch in (1, 2):
            for case in ("before", "after", "indexed"):
                probes[folder / f"dispatch-{case}-{launch}"] = "studio-dispatch-1"
    else:
        probes = {folder / f"edges-{launch}": "water-edges-1" for launch in (1, 2)}
    for suffix in ("before", "after"):
        if size == "large":
            probes[results / f"click-{suffix}"] = "studio-clicks-1"
        else:
            probes[results / f"mount-{suffix}"] = "geometry-mount-1"

    diagnostics = []
    for path, schema in probes.items():
        row = json.loads((path / "run-1.json").read_text())
        assert row["schemaVersion"] == schema
        with pytest.raises(ValueError, match="standard trajectory benchmark schema"):
            summarize(fixtures, size, [*current[:2], row])
        diagnostics.append(row)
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


def _check_timeline(folder, browser):
    """Independently reconstruct the intervals, including nested Paint events."""
    summaries = json.loads((folder / "summary.json").read_text())
    trace = browser["timeline"]
    for sample, summary in zip(browser["samples"], summaries, strict=True):
        prefix = f"hp35:{sample['mode']}{sample['i']}:"
        assert summary["operation"] == prefix
        marks = [(name.removeprefix(prefix), start) for name, start, _ in trace if name.startswith(prefix)]
        (begin,) = [t for name, t in marks if name == "start"]
        (sent,) = [t for name, t in marks if name == "dispatched"]
        (end,) = [t for name, t in marks if name == "callback2"]
        assert summary["ms"]["dispatch"] == (sent - begin) / 1000
        ticks = zip(
            [t for name, t in marks if name == "tick-in"], [t for name, t in marks if name == "tick-out"], strict=True
        )
        assert summary["ms"]["tick"] == sum(stop - start for start, stop in ticks) / 1000
        assert summary["ms"]["elapsed"] == (end - begin) / 1000
        assert summary["ms"]["elapsed"] == pytest.approx(sample["twoFrames"], abs=1)
        draws = [t for name, t in marks if name == "didDraw"]
        assert summary["draws"] == len(draws)
        if sample["mode"] in ("select", "context", "clear"):
            assert len(draws) == (2 if sample["mode"] == "select" else 0)
        for event in ("Layout", "Paint"):
            edges = {begin, end}
            spans = [(t, t + dt) for name, t, dt in trace if name == event]
            edges.update(t for span in spans for t in span if begin < t < end)
            ordered = sorted(edges)
            covered = sum(
                b - a for a, b in zip(ordered, ordered[1:]) if any(start <= a and b <= stop for start, stop in spans)
            )
            assert summary["ms"][event] == covered / 1000


def test_studio_layout_probe_isolates_the_count_and_keeps_pane_geometry(data):
    _, results = data
    layout = results.parent / "2026-12-16-hp35-layout-egl"
    for experiment in ("isolate", "contain", "flex", "body"):
        run = json.loads((layout / experiment / "run-1.json").read_text())["browser"]
        _check_timeline(layout / experiment, run)
        assert run["total"] == 31056
        for row in run["samples"]:
            assert row["sameSize"] and row["currentGeometry"] == run["geometry"]
            assert row["calls"] == 48 and row["writes"] == 1
            assert row["scroll"] == (row["mode"] not in ("noScroll", "bothOff"))
            assert row["enabled"] == (row["mode"] not in ("noCount", "bothOff"))
            if row["enabled"]:
                assert row["badge"] == f"{len(row['atoms'])} atoms active · 0 saved"


@pytest.mark.parametrize("launch", [1, 2, 3])
@pytest.mark.parametrize("reverse", [False, True])
def test_studio_selection_order_preserves_source_and_panel_images(data, launch, reverse):
    _, results = data
    layout = results.parent / "2026-12-16-hp35-layout-egl"
    if reverse:
        control = layout / f"reverse-{launch}"
        updated = layout / f"replay-{launch}"
        indexed = layout / f"indexed-reverse-{launch}"
    else:
        control = results.parent / f"2026-12-16-hp35-selection-egl/trace-{launch}"
        updated = layout / f"forward-{launch}"
        indexed = layout / f"indexed-{launch}"
    original = json.loads((results / "click-after/run-1.json").read_text())["browser"]
    atoms = {s["i"]: s["atoms"] for s in original["samples"] if s["mode"] == "select"}
    first, second = (3, 1) if reverse else (1, 3)
    for folder in (control, updated, indexed):
        record = json.loads((folder / "run-1.json").read_text())
        assert record["browserProcessRssMb"]["missed"] == 0
        run = record["browser"]
        _check_timeline(folder, run)
        assert run["total"] == original["total"] == 31056
        assert [(s["i"], s["mode"], s["selected"]) for s in run["samples"]] == [
            (first, "select", first),
            (second, "select", second),
            (6, "context", second),
            (6, "clear", second),
        ]
        for s in run["samples"]:
            assert s["atoms"] == atoms[s["selected"]]
            assert s["retained"] == s["count"] == 38
    for name in ("selected.png", "context.png"):
        assert (updated / name).read_bytes() == (control / name).read_bytes()
        assert (indexed / name).read_bytes() == (control / name).read_bytes()
        if not reverse:
            assert (control / name).read_bytes() == (results / "click-after" / name).read_bytes()


def test_studio_dispatch_probe_checks_repeated_selection_and_context(data):
    _, results = data
    folder = results.parent / "2026-12-16-hp35-layout-egl"
    original = json.loads((results / "click-after/run-1.json").read_text())["browser"]
    for case in ("before", "after", "indexed"):
        for launch in (1, 2):
            path = folder / f"dispatch-{case}-{launch}"
            browser = json.loads((path / "run-1.json").read_text())["browser"]
            _check_timeline(path, browser)
            assert len(browser["samples"]) == 20
            for i, sample in enumerate(browser["samples"]):
                control = original["samples"][i % 4]
                assert sample["mode"] == f"{i // 4}-{control['mode']}"
                for key in ("i", "atoms", "selected", "retained", "count"):
                    assert sample[key] == control[key]
                calls, elapsed = sample["times"]["strip.refreshHighlights"]
                assert calls == 48 and 0 <= elapsed <= sample["sync"]
            for name in ("selected.png", "context.png"):
                assert (path / name).read_bytes() == (results / "click-after" / name).read_bytes()


def test_water_edge_timings_and_source_identities(data):
    reference, results = data
    layout = results.parent / "2026-12-16-hp35-layout-egl"
    atoms = json.loads((reference / "polymer/fixtures/xlarge/metadata.json").read_text())["atoms"]
    for launch in (1, 2):
        run = json.loads((layout / f"edges-{launch}/run-1.json").read_text())["browser"]
        for row in run["revisits"]:
            lines, points = row["line"]
            assert lines["name"] == "intra-bond" and points["name"] == "element-point"
            assert len(row["geo"]) == 72
            previous = lines["start"]
            for i, group in enumerate(row["geo"]):
                start, enter, loop, finish, buffers, leave, end, size, bonds, count, reused, *indices = group
                assert previous <= start <= enter <= loop <= finish <= buffers <= leave <= end <= lines["end"]
                assert (size, bonds, count, reused) == (3762, 2508, 5016, 3)
                assert len(indices) == 6
                assert {atoms["chain_index"][j] for j in indices} == {2 * i + 1}
                assert {atoms["residue_name"][j] for j in indices} == {"HOH"}
                assert [atoms["atom_name"][j] for j in indices] == ["O", "H1", "O", "H1", "H2", "O"]
                for a, b in zip(indices[::2], indices[1::2], strict=True):
                    assert atoms["residue_index"][a] == atoms["residue_index"][b]
                previous = end
