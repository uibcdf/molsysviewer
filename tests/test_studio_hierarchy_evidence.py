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
    native = results.parent / "2026-12-16-hp35-native-egl"
    if size == "large":
        current.extend(_series(results / "memory-large", fixtures, size))
        probes = {
            folder / "isolate": "studio-layout-probe-1",
            folder / "contain": "studio-containment-1",
            folder / "flex": "studio-flex-probe-1",
            folder / "body": "studio-body-probe-1",
        }
        traces = results.parent / "2026-12-16-hp35-selection-egl"
        pointer = results.parent / "2026-12-16-hp35-hover-egl"
        openings = results.parent / "2026-12-16-hp35-open-egl"
        shaded = results.parent / "2026-12-16-hp35-shade-egl"
        warm = results.parent / "2026-12-16-hp35-warm-egl"
        for case in _PRODUCT_CASES:
            for variant in ("original", "integrated"):
                probes[warm / f"{variant}-{case}"] = "studio-warm-product-1"
        for control in ("ribbon-1", "sticks-reverse-1"):
            probes[warm / control] = "studio-shade-hover-1"
        for case in _PREPARATION_PAIRS:
            schema = "studio-warm-1"
            if case.startswith("settle-"):
                schema = "studio-warm-settled-1"
            elif case.startswith(("repeat-", "intact-")):
                schema = "studio-warm-compare-1"
            elif case.startswith("first-"):
                schema = "studio-warm-first-1"
            for variant in ("cold", "warm"):
                probes[warm / f"{variant}-{case}"] = schema
        for style in _SHADE_STYLES:
            for order in ("", "-reverse"):
                probes[shaded / f"{style}{order}-1"] = "studio-shade-hover-1"
                if style != "space":
                    probes[shaded / f"ordinary-{style}{order}-1"] = "studio-shade-ordinary-1"
        for name in _OPENING_CASES:
            probes[openings / name] = "studio-open-1"
        for name in _RESIZE_CASES:
            probes[openings / name] = "studio-resize-1"
        resize = results.parent / "2026-12-16-hp35-resize-egl"
        for name in _RESIZE_PROBES:
            probes[resize / name] = "studio-resize-1"
        for name in _RESIZE_SERIES:
            probes[resize / name] = "studio-resize-series-1"
        for name in _ORDINARY_RESIZE:
            probes[resize / name] = "studio-resize-ordinary-1"
        for name in _POINTER_PROBES + _POINTER_PAIRS:
            probes[pointer / name] = "studio-hover-1"
        for order in ("", "-reverse"):
            probes[pointer / f"ordinary{order}-1"] = "studio-pointer-ordinary-1"
            probes[openings / f"ordinary{order}-1"] = "studio-pointer-ordinary-1"
        probes[native / "direct-1"] = "studio-timeline-1"
        probes[native / "direct-reverse-1"] = "studio-reverse-1"
        probes[native / "screen-control"] = "screen-native-1"
        probes[native / "screen-bulk"] = "screen-write-1"
        for launch in range(1, 4):
            probes[traces / f"trace-{launch}"] = "studio-timeline-1"
            probes[folder / f"forward-{launch}"] = "studio-timeline-1"
            probes[folder / f"indexed-{launch}"] = "studio-timeline-1"
            for case in ("reverse", "replay", "indexed-reverse"):
                probes[folder / f"{case}-{launch}"] = "studio-reverse-1"
        for launch in (1, 2):
            for case in ("before", "after", "indexed"):
                probes[folder / f"dispatch-{case}-{launch}"] = "studio-dispatch-1"
            for order in ("", "-reverse"):
                for case in ("base", "ready", "settle"):
                    probes[native / f"native-{case}{order}-{launch}"] = "studio-native-1"
        for order in ("", "-reverse"):
            probes[native / f"native-prepare{order}-1"] = "studio-native-1"
    else:
        probes = {folder / f"edges-{launch}": "water-edges-1" for launch in (1, 2)}
        for launch in (1, 2):
            probes[native / f"water-{launch}"] = "water-samples-1"
            probes[native / f"bulk-{launch}"] = "water-write-prototype-1"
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
        assert browser["drawWitnesses"] == control["drawWitnesses"]
        ratio = browser.get("dock", {}).get("evidence", {}).get("ratio", 1)
        assert browser["rendering"] == {**control["rendering"], "devicePixelRatio": ratio}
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
    comparisons = [updated, indexed]
    if launch == 1:
        direct = "direct-reverse-1" if reverse else "direct-1"
        comparisons.append(results.parent / "2026-12-16-hp35-native-egl" / direct)
    for folder in [control, *comparisons]:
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
        for folder in comparisons:
            assert (folder / name).read_bytes() == (control / name).read_bytes()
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


@pytest.mark.parametrize("reverse", [False, True])
def test_native_selection_links_and_marks_the_requested_atoms(data, reverse):
    from PIL import Image, ImageChops

    _, results = data
    root = results.parent / "2026-12-16-hp35-native-egl"
    order = "-reverse" if reverse else ""
    ref = root / f"native-base{order}-2"
    previous = results.parent / f"2026-12-16-hp35-layout-egl/indexed{order}-1"
    control = json.loads((previous / "run-1.json").read_text())["browser"]
    with Image.open(ref / "cleared.png") as clean, Image.open(ref / "context.png") as selected:
        assert clean.size == selected.size == (1920, 1080)
        # Ignore Studio and its toggle. The selected atoms are behind water.
        delta = ImageChops.difference(clean, selected).crop((605, 0, 1920, 1080))
        assert delta.getbbox() == ((368, 751, 395, 787) if reverse else (344, 770, 369, 798))

    variants = Counter(["mesh", "mesh", "lines", "points", "spheres"])
    for case in ("base-1", "base-2", "prepare-1", "ready-1", "ready-2", "settle-1", "settle-2"):
        name, launch = case.split("-")
        folder = root / f"native-{name}{order}-{launch}"
        run = json.loads((folder / "run-1.json").read_text())["browser"]
        assert run["parallel"] and run["total"] == 31056
        _check_timeline(folder, run)
        assert (folder / "selected.png").read_bytes() == (previous / "selected.png").read_bytes()
        assert (folder / "context.png").read_bytes() == (ref / "context.png").read_bytes()
        if name in ("ready", "settle") or launch == "2":
            assert (folder / "cleared.png").read_bytes() == (root / "native-base-2/cleared.png").read_bytes()

        def programs(events, step):
            return {e[5]: e[4] for e in events if e[0] == step and e[3] == "marking"}

        early = programs(run["preflight"], "link")
        assert not programs(run["preflight"], "finalize")
        if early:
            first_pass = next(e[1] for e in run["preflight"] if e[0] == "multi")
            first_link = next(e[1] for e in run["preflight"] if e[0] == "link")
            assert (first_pass < first_link) == (name == "settle")
        for i, (row, prior) in enumerate(zip(run["samples"], control["samples"], strict=True)):
            for key in ("mode", "i", "selected", "atoms", "retained", "count"):
                assert row[key] == prior[key]
            assert [m["atoms"] for m in row["markers"]] == [[idx] for idx in row["atoms"]]
            assert all(m["kind"] == "element-loci" and m["marker"] == 2 for m in row["markers"])
            events = row["native"]
            assert all(e[1] <= e[2] for e in events)
            marks = [e for e in events if e[0] == "mark"]
            assert len(marks) == int(i < 2)
            if marks:
                assert marks[0][1:6] == sorted(marks[0][1:6]) and marks[0][6] > 0
            links, finalized = programs(events, "link"), programs(events, "finalize")
            if i == 0:
                assert Counter(finalized.values()) == variants
                assert (early, links) == (({}, finalized) if name == "base" else (finalized, {}))
                assert any(e[0] == "finalize" and e[3:5] == ["compute", "overlay"] for e in events)
            else:
                assert not links and not finalized


_POINTER_PROBES = (
    "probe-cull-1",
    "probe-layer-1",
    "probe-live-1",
    "sweep-1",
    "live-depth-1",
    "live-shift-1",
    "live-two-1",
)
_POINTER_PAIRS = tuple(
    f"{version}{order}-{launch}" for version in ("hover", "final") for order in ("", "-reverse") for launch in (1, 2)
)


@pytest.fixture(scope="module")
def strip_residues(data):
    atoms = json.loads((data[0] / "polymer/fixtures/large/metadata.json").read_text())["atoms"]
    groups = {}
    for group, name in ((1, "MET"), (3, "SER")):
        indices = [i for i, residue in enumerate(atoms["residue_index"]) if residue == group]
        assert all(atoms["chain_index"][i] == 0 and atoms["residue_name"][i] == name for i in indices)
        groups[group] = indices
    assert groups == {1: list(range(6, 23)), 3: list(range(42, 53))}
    return groups


_SHADE_STYLES = {"space": "spacefill", "sticks": "ball-and-stick", "ribbon": "cartoon"}


def _expected_style_markers(style, marked_groups, bonds):
    expected = Counter()
    for atoms, bits in marked_groups:
        if style == "ribbon":
            expected["mesh", "element-loci", bits, tuple(atoms)] += 1
            continue
        for idx in atoms:
            expected["spheres", "element-loci", bits, (idx,)] += 1
        if style == "sticks":
            for a, b in bonds:
                if a in atoms and b in atoms:
                    expected["cylinders", "bond-loci", bits, ((a, b), (b, a))] += 1
                    expected["cylinders", "bond-loci", bits, ((b, a), (a, b))] += 1
    return expected


def _check_group_markers(rows, order, strip_residues, style, bonds=(), *, live=True):
    # Hover sets bit 1. Selection sets bit 2 and can refer to another
    # group. Each bond cylinder reports both orientations of its edge.
    selected = None
    for slot, idx in enumerate(order, 1):
        for action in ("hover", "click", "leave"):
            row = rows[f"{action}{slot}"]
            assert row["i"] == idx and row["atoms"] == strip_residues[idx]
            if action == "click":
                selected = idx
            assert row["selected"] == ([strip_residues[selected]] if selected else [])
            bits = {selected: 2} if selected else {}
            if live and action != "leave":
                bits[idx] = bits.get(idx, 0) | 1
            expected = _expected_style_markers(style, [(strip_residues[group], v) for group, v in bits.items()], bonds)
            actual = Counter(
                (m["type"], m["kind"], m["marker"], tuple(tuple(x) if isinstance(x, list) else x for x in m["atoms"]))
                for m in row["markers"]
            )
            assert actual == expected
            assert row["t"] <= row["eventAt"] <= row["dispatched"] <= row["eventAt"] + row["twoFrames"]


@pytest.mark.parametrize("name", _POINTER_PROBES + _POINTER_PAIRS)
def test_strip_after_seek_distinguishes_hover_from_selection(data, name, strip_residues):
    root = data[1].parent / "2026-12-16-hp35-hover-egl"
    folder = root / name
    dock = json.loads((folder / "run-1.json").read_text())["browser"]["dock"]
    assert dock["count"] == 31056
    control = json.loads((root / "hover-1/run-1.json").read_text())["browser"]["dock"]
    assert dock["geometry"] == control["geometry"]
    live = name.startswith("final-") or "live" in name
    order = (3, 1) if "reverse" in name else (1, 3)
    rows = {r["phase"]: r for r in dock["rows"]}
    assert list(rows) == [
        "open1",
        "hover1",
        "click1",
        "leave1",
        "hover2",
        "click2",
        "leave2",
        "close1",
        "open2",
        "close2",
        "open3",
    ]
    _check_group_markers(rows, order, strip_residues, "space", live=live)
    overlays = [
        r["phase"]
        for r in rows.values()
        for e in r["native"]
        if e[0] == "finalize" and e[3:5] == ["compute", "overlay"]
    ]
    assert overlays == ["hover1" if live else "click1"]
    if "calls" in dock:
        for slot in (1, 2):
            focus, mark = [c for c in dock["calls"] if c["phase"] == f"hover{slot}"]
            assert focus["op"] == "focus" and not focus["same"] and not focus["sameModel"]
            assert mark["op"] == "mark" and mark["action"] == 1
            assert mark["same"] == mark["sameModel"] == live


@pytest.mark.parametrize("reverse", [False, True])
def test_strip_pointer_pixels_and_clear(data, reverse):
    from PIL import Image, ImageChops

    root = data[1].parent / "2026-12-16-hp35-hover-egl"
    order = "-reverse" if reverse else ""
    clean = root / "hover-1/cleared.png"
    traced = json.loads((root / f"final{order}-1/run-1.json").read_text())["browser"]["dock"]
    for study in (root, root.parent / "2026-12-16-hp35-open-egl"):
        ordinary = study / f"ordinary{order}-1"
        replay = json.loads((ordinary / "run-1.json").read_text())["browser"]["dock"]
        assert replay["occlusion"] == "on"
        assert [r["shading"] for r in replay["rows"][:2]] == ["off", "ssao"]
        assert replay["count"] == traced["count"] and replay["geometry"] == traced["geometry"]
        for actual, expected in zip(replay["rows"], traced["rows"], strict=True):
            for key in ("phase", "i", "atoms", "selected"):
                assert actual.get(key) == expected.get(key)
        for png in ("hover.png", "selected.png", "cleared.png"):
            assert (root / f"final{order}-1" / png).read_bytes() == (ordinary / png).read_bytes()
    for case in ("hover", "final"):
        first = root / f"{case}{order}-1"
        second = root / f"{case}{order}-2"
        assert (first / "cleared.png").read_bytes() == clean.read_bytes()
        for mode in ("hover", "selected", "cleared"):
            png = f"{mode}.png"
            assert (first / png).read_bytes() == (second / png).read_bytes()
            if case == "final" and not reverse:
                assert (first / png).read_bytes() == (root / "probe-live-1" / png).read_bytes()
        with (
            Image.open(clean) as base,
            Image.open(first / "hover.png") as hover,
            Image.open(first / "selected.png") as selected,
        ):
            # Exclude Studio, its toggle and the residue tooltip at the left edge.
            def changed(a, b):
                return ImageChops.difference(a, b).crop((720, 0, 1920, 1080)).getbbox()

            bbox = (229, 770, 254, 798) if reverse else (253, 751, 280, 787)
            assert changed(selected, base) == bbox
            assert changed(hover, base) == (bbox if case == "final" else None)
            assert changed(selected, hover) == bbox


_OPENING_CASES = (
    "base-1",
    "base-2",
    "rest-1",
    "quiet-1",
    "layer-1",
    "layer-2",
    "row-1",
    "row-2",
    "final-1",
    "final-2",
    "base-gc",
    "row-gc",
    "final-gc",
)
_RESIZE_CASES = ("resize-1", "resize-bound-1")
_RESIZE_PROBES = _RESIZE_CASES + tuple(
    f"{variant}-1" for variant in "plain frame dock auto strict handles flat boxes flow size layout".split()
)
_RESIZE_SERIES = tuple(f"{stage}-{run}" for stage in ("before", "after") for run in ("1", "2", "fractional-1")) + (
    "guard-fractional-1",
)
_ORDINARY_RESIZE = tuple(f"{stage}-ordinary-{run}" for stage in ("before", "after") for run in (1, 2, 3)) + (
    "guard-ordinary-1",
)


@pytest.mark.parametrize("name", _OPENING_CASES + _RESIZE_CASES)
def test_reopening_preserves_the_current_frame_and_all_group_controls(data, strip_residues, name):
    shared = data[1].parent
    folder = shared / "2026-12-16-hp35-open-egl" / name
    control = shared / "2026-12-16-hp35-hover-egl/final-1"
    _check_reopening(folder, control, strip_residues, row_listeners=name.startswith(("row-", "final-", "resize-")))


def _check_reopening(folder, control, strip_residues, *, row_listeners, cycles=5, fractional=False):
    name = folder.name
    browser = json.loads((folder / "run-1.json").read_text())["browser"]
    dock = browser["dock"]
    reference = json.loads((control / "run-1.json").read_text())["browser"]["dock"]
    assert browser["orbit"]["frame"] == 6
    expected_geometry = [box.copy() for box in reference["geometry"]]
    if fractional:
        expected_geometry[0][-1] -= 216  # The same physical height uses 864 CSS pixels at 1.25.
        expected_geometry[-1] = [568, 8, 976, 864]
    assert dock["initial"] == dock["final"] == expected_geometry
    assert dock["count"] == reference["count"] == 31_056
    assert dock["quiet"] == (name == "quiet-1")
    assert dock["rest"] == (name == "rest-1")
    toggles = [row for row in dock["rows"] if "doToggle" in row]
    expected = ["open1"] + [phase for n in range(1, cycles + 1) for phase in (f"close{n}", f"open{n + 1}")]
    assert [r["phase"] for r in toggles] == expected
    assert [r["at"] for r in toggles] == [0, *range(5000, 5000 + cycles * 2000, 1000)]
    transitions = [kind for _, kind, prop, _ in dock["changes"] if prop == "transform"]
    assert transitions == ["transitionstart", "transitionend"] * (1 if dock["rest"] else len(toggles))
    assert [r["doToggle"] for r in toggles] == [True] + [not dock["rest"]] * (cycles * 2)
    selected = []
    pointer = [r for r in dock["rows"] if "selected" in r]
    assert [r["phase"] for r in pointer] == ["hover1", "click1", "leave1", "hover3", "click3", "leave3"]
    for r in pointer:
        assert (r["eventAt"] is None) == dock["quiet"]
        if not dock["quiet"] and r["phase"].startswith("click"):
            selected = [strip_residues[int(r["phase"][-1])]]
        assert r["selected"] == selected
    if fractional:
        control = folder.parent / "before-fractional-1"
    assert (control / "selected.png").read_bytes() != (control / "cleared.png").read_bytes()
    for mode in ("selected", "cleared", "end"):
        image = "selected" if mode == "selected" and not dock["quiet"] else "cleared"
        assert (folder / f"{mode}.png").read_bytes() == (control / f"{image}.png").read_bytes()
    samples = dock["samples"]
    labels = ["initial", *expected, "end"]
    if name.endswith("-gc"):
        labels += ["beforeCollection", "collected"]
    assert [r["label"] for r in samples] == labels
    if name in _ORDINARY_RESIZE:
        assert all(set(sample) == {"label", "t"} for sample in samples)
        assert "timeline" not in dock and "sizes" not in dock
        return dock
    # The historical control kept several listeners per group. The row
    # implementation keeps the hierarchy and a bounded set of listeners.
    assert samples[0]["Nodes"] > dock["count"]
    assert (samples[0]["JSEventListeners"] < dock["count"]) == row_listeners
    return dock


@pytest.mark.parametrize("name", _RESIZE_CASES)
def test_canvas_and_host_widths_match_during_each_transition(data, name):
    folder = data[1].parent / "2026-12-16-hp35-open-egl" / name
    dock = json.loads((folder / "run-1.json").read_text())["browser"]["dock"]
    _check_canvas_sizes(dock, name, 1920)


def _check_canvas_sizes(dock, name, full_width):
    assert dock["bounded"] == (name == "resize-bound-1")
    for row in dock["rows"]:
        if "doToggle" not in row:
            continue
        opening = row["phase"].startswith("open")
        target = full_width - 560 if opening else full_width
        reads = [(kind, value) for phase, kind, _, _, value in dock["sizes"] if phase == row["phase"]]
        host = [w for kind, w in reads if kind == "host"]
        surface = [w for kind, w in reads if kind == "surface"]
        assert host and surface and host[-1] == surface[-1] == target
        assert host == sorted(host, reverse=opening)
        assert surface == sorted(surface, reverse=opening)
        assert set(host) == set(surface)
        assert all(full_width - 560 <= w <= full_width for w in host)


@pytest.mark.parametrize("name", _RESIZE_PROBES + _RESIZE_SERIES + _ORDINARY_RESIZE)
def test_studio_canvas_resize_keeps_selection_and_draw_geometry(data, strip_residues, name):
    shared = data[1].parent
    folder = shared / "2026-12-16-hp35-resize-egl" / name
    control = shared / "2026-12-16-hp35-hover-egl/final-1"
    series = name in _RESIZE_SERIES + _ORDINARY_RESIZE
    fractional = "fractional" in name
    dock = _check_reopening(
        folder, control, strip_residues, row_listeners=True, cycles=12 if series else 5, fractional=fractional
    )
    if name not in _ORDINARY_RESIZE:
        _check_canvas_sizes(dock, name, 1536 if fractional else 1920)
    if series:
        evidence = dock["evidence"]
        assert evidence["frame"] == 6
        assert evidence["originalPose"] == evidence["finalPose"]
        assert evidence["ratio"] == (1.25 if fractional else 1)
        expected = {"size", "layout"} if name.startswith("after-") else {"none"}
        assert set(evidence["contain"].split()) == expected
    elif name not in _RESIZE_CASES:
        metrics = dock["metrics"]
        assert metrics["strategy"] == name.split("-")[0]
        assert set(metrics["before"]) == {124}
        assert (metrics["before"] != metrics["after"]) == (name == "auto-1")


def _check_overlay_program(rows):
    programs = [
        (r["phase"], e)
        for r in rows
        for e in r["native"]
        if e[0] in ("link", "finalize") and e[3:5] == ["compute", "overlay"]
    ]
    assert [(phase, e[0]) for phase, e in programs] == [("hover1", "link"), ("hover1", "finalize")]
    link, finalize = (e for _, e in programs)
    assert link[5] == finalize[5] and link[2] <= finalize[1]
    for label, interval in (("overlay-update", link), ("overlay-render", finalize)):
        assert any(
            event[0] == label and event[3] == "ssao" and event[1] <= interval[1] <= interval[2] <= event[2]
            for event in rows[1]["native"]
        )


@pytest.mark.parametrize("style", _SHADE_STYLES)
@pytest.mark.parametrize("order", ("", "-reverse"))
def test_first_shaded_hover_keeps_source_atoms_bonds_and_camera(data, strip_residues, style, order):
    from PIL import Image, ImageChops

    shared = data[1].parent
    study = shared / "2026-12-16-hp35-shade-egl"
    trace = study / f"{style}{order}-1"
    plain = (
        shared / "2026-12-16-hp35-open-egl" / f"ordinary{order}-1"
        if style == "space"
        else study / f"ordinary-{style}{order}-1"
    )
    browser = json.loads((trace / "run-1.json").read_text())["browser"]
    dock = browser["dock"]
    replay = json.loads((plain / "run-1.json").read_text())["browser"]["dock"]
    live = dock["liveStyle"]
    assert live["frame"] == browser["orbit"]["frame"] == 6
    assert live["occlusion"] == replay.get("occlusion") == "on"
    assert dock["count"] == replay["count"] == 31_056
    assert dock["geometry"] == replay["geometry"]
    (representation,) = live["styles"]
    assert representation["name"] == _SHADE_STYLES[style]
    assert representation["typeParams"]["quality"] == "medium"
    assert live["originalPose"] == live["before"] == dock["after"]
    for axis in ("position", "up", "target"):
        assert dock["after"][axis] == pytest.approx(browser["orbit"]["camera"][axis], abs=1e-10)
    if style != "space":
        assert live == replay["liveStyle"] and dock["after"] == replay["after"]
    rows = dock["rows"]
    assert [r["shading"] for r in rows] == ["off"] + ["ssao"] * (len(rows) - 1)
    _check_overlay_program(rows)
    for a, b in zip(rows, replay["rows"], strict=True):
        for key in ("phase", "shading", "i", "atoms", "selected"):
            assert a.get(key) == b.get(key)

    topology = json.loads((data[0] / "polymer/fixtures/large/metadata.json").read_text())["bonds"]
    indices = set(strip_residues[1] + strip_residues[3])
    bonds = [
        (a, b) for a, b in zip(topology["indexA"], topology["indexB"], strict=True) if a in indices and b in indices
    ]
    assert len(bonds) == 26
    sequence = (3, 1) if order else (1, 3)
    _check_group_markers({r["phase"]: r for r in rows}, sequence, strip_residues, style, bonds)

    crops = []
    for mode in ("hover", "selected", "cleared"):
        file = f"{mode}.png"
        assert (trace / file).read_bytes() == (plain / file).read_bytes()
        with Image.open(trace / file) as frame:
            crops.append(frame.convert("RGB").crop((720, 0, 1920, 1080)))
    for a, b in ((0, 2), (1, 2), (0, 1)):
        assert ImageChops.difference(crops[a], crops[b]).getbbox()


_PREPARATION_PAIRS = {
    "ribbon-1": "ribbon-1",
    "sticks-reverse-1": "sticks-reverse-1",
    "space-1": "space-1",
    "quick-space-reverse-1": "space-reverse-1",
    "restore-ribbon-1": "ribbon-1",
    "settle-restore-ribbon-1": "ribbon-1",
    "intact-restore-ribbon-1": "ribbon-1",
    "repeat-restore-ribbon-1": "ribbon-1",
    "first-intact-restore-ribbon-1": "ribbon-1",
}


@pytest.mark.parametrize("case,reference", _PREPARATION_PAIRS.items())
def test_early_overlay_link_preserves_the_scene_and_reuses_the_native_program(data, case, reference):
    shared = data[1].parent
    study = shared / "2026-12-16-hp35-warm-egl"
    original = shared / "2026-12-16-hp35-shade-egl" / reference
    previous = json.loads((original / "run-1.json").read_text())["browser"]["dock"]
    control = None
    for prepared, prefix in ((False, "cold"), (True, "warm")):
        folder = study / f"{prefix}-{case}"
        dock = json.loads((folder / "run-1.json").read_text())["browser"]["dock"]
        prep = dock["preparation"]
        assert prep["warm"] is prepared and prep["quick"] == case.startswith("quick-")
        assert prep["calls"] == 3
        for key in ("liveStyle", "after", "geometry", "count"):
            assert dock[key] == previous[key]
        for row, before in zip(dock["rows"], previous["rows"], strict=True):
            for key in ("phase", "i", "atoms", "selected", "shading", "markers"):
                assert row.get(key) == before.get(key)
        for filename in ("hover.png", "selected.png", "cleared.png"):
            captured = (folder / filename).read_bytes()
            assert captured == (study / f"cold-{case}" / filename).read_bytes()
            same_as_previous = captured == (original / filename).read_bytes()
            assert same_as_previous != (prep["quick"] and filename == "hover.png")
        states = {sample["label"]: sample for sample in prep["states"]}
        for label, state in states.items():
            assert not state["selected"]
            assert bool(state["markers"]) == (label == "hover")
        assert states["open"]["shading"] == "off"
        assert states["hover"]["shading"] == "ssao"
        # These pre-repair receipts measure a second independent problem.
        # Hi-Z discards its old levels on every restore in 5.13.1.
        for before, after in (("open", "prepared"), ("clear", "used")):
            if after in states:
                counts = states[before]["counts"].copy()
                counts["texture"] += 11
                counts["framebuffer"] += 11
                assert states[after]["counts"] == counts
        assert states["end"]["counts"] == states.get("used", states["clear"])["counts"]
        if not prepared:
            assert not prep["reservations"]
            _check_overlay_program(dock["rows"])
            control = states
        else:
            reservations = prep["reservations"]
            assert [e["phase"] for e in reservations] == ["open1", "open2", "open3"]
            assert all(e["was"] == e["now"] and e["mode"] == "ssao" for e in reservations)
            programs = [(r["phase"], e) for r in dock["rows"] for e in r["native"] if e[3:5] == ["compute", "overlay"]]
            assert [(phase, e[0]) for phase, e in programs] == [("open1", "link"), ("hover1", "finalize")]
            link, finalize = (event for _, event in programs)
            assert {e["program"] for e in reservations} == {link[5]} == {finalize[5]}
            assert reservations[0]["start"] <= link[1] <= link[2] <= reservations[0]["end"] <= finalize[1]
            for label in states:
                # The final dock inset precedes the next native viewport commit.
                if label != "open":
                    assert states[label]["bytes"] == control[label]["bytes"]
                counts = control[label]["counts"].copy()
                if label in ("open", "prepared"):
                    counts["program"] += 1
                    counts["shader"] += 2
                assert states[label]["counts"] == counts
        reports = prep["reports"]
        if "restore-" in case and "intact-" not in case:
            assert [r["label"] for r in reports] == ["prepared", "used"]
            for report in reports:
                assert report["messages"] == ["webgl_context_lost", "webgl_context_restored"]
                assert report["start"] <= report["lost"] < report["sent"] <= report["back"] <= report["draw"]
        else:
            assert not reports
        if "accumulation" in dock:
            _check_converged_captures(study, folder, dock)


def _check_converged_captures(study, folder, dock):
    import zlib

    from PIL import Image

    acc = dock["accumulation"]
    labels = {c["label"]: c["last"] for c in acc["captures"]}
    assert {"before", "recovered", "reused"} <= labels.keys()
    for name, last in labels.items():
        sample = acc["samples"][last]
        assert sample["label"] == name and sample["out"] == -2
        file = folder / f"{name}.png"
        with Image.open(file) as frame:
            crop = frame.crop((800, 200, 1760, 880)).convert("RGBA").transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            assert zlib.crc32(crop.tobytes()) == sample["crc"]
        reference = "again" if name in ("redraw", "first") else "cleared"
        assert file.read_bytes() == (folder / f"{reference}.png").read_bytes()
    assert (folder / "again.png").read_bytes() == (study / "cold-intact-restore-ribbon-1/again.png").read_bytes()
    assert acc["markers"] == dock["rows"][1]["markers"]
    if "redraw" in labels:
        assert not acc["active"] and acc["markers"] == acc["redrawn"]
    if "first" in labels:
        assert not acc["prior"] and acc["first"] == acc["refreshed"] == acc["markers"]


_PRODUCT_CASES = ("ribbon-1", "sticks-reverse-1", "space-1", "restore-ribbon-1", "ribbon-2", "space-2", "space-3")


@pytest.mark.parametrize("case", _PRODUCT_CASES)
def test_bundled_overlay_and_depth_recovery_match_real_residue_picks(data, case):
    study = data[1].parent / "2026-12-16-hp35-warm-egl"
    restoration = case.startswith("restore-")
    style = case.rsplit("-", 1)[0]
    reference = study / ("cold-repeat-restore-ribbon-1" if restoration else f"cold-{style}-1")
    trace = json.loads((reference / "run-1.json").read_text())["browser"]["dock"]
    for variant in ("original", "integrated"):
        folder = study / f"{variant}-{case}"
        dock = json.loads((folder / "run-1.json").read_text())["browser"]["dock"]
        for key in ("liveStyle", "after", "count", "geometry"):
            assert dock[key] == trace[key]
        expected_images = {p.name: p.read_bytes() for p in reference.glob("*.png")}
        assert {p.name: p.read_bytes() for p in folder.glob("*.png")} == expected_images
        for row, picked in zip(dock["rows"], trace["rows"], strict=True):
            for key in ("phase", "shading", "i", "atoms", "selected"):
                assert row.get(key) == picked.get(key)
            if "markers" in row:
                assert all(m["instanceId"] == 0 for m in picked["markers"])
                assert row["markers"] == [
                    dict(type=m["type"], k=m["groupId"], marker=m["marker"]) for m in picked["markers"]
                ]
        prep = dock["preparation"]
        usage = prep["programs"]
        assert len({e["id"] for e in usage}) == 1
        assert {e["shading"] for e in usage} == {"ssao"}
        phases = ["open1", "hover1", "open2", "open3"] if variant == "integrated" else ["hover1"]
        assert [e["phase"] for e in usage] == phases
        states = {e["label"]: e for e in prep["states"]}
        assert all(not e["selected"] for e in prep["states"])
        assert states["open"]["shading"] == "off"
        assert states["open"]["counts"]["program"] == states["start"]["counts"]["program"] + (variant == "integrated")
        assert states["end"]["counts"] == states.get("used", states["clear"])["counts"]
        if restoration:
            _check_converged_captures(study, folder, dock)
            assert [r["label"] for r in prep["reports"]] == ["prepared", "used"]
            for report in prep["reports"]:
                assert report["messages"] == ["webgl_context_lost", "webgl_context_restored"]
            for before, after in (("open", "prepared"), ("clear", "used")):
                expected = states[before]["counts"].copy()
                assert states[after]["size"] == [1360, 1080]
                if variant == "original":
                    expected["texture"] += 11
                    expected["framebuffer"] += 11
                assert states[after]["counts"] == expected
            extra = states["used"]["bytes"]["texture"] - states["clear"]["bytes"]["texture"]
            assert extra == (5592404 if variant == "original" else 0)
        else:
            assert not prep["reports"]


def test_water_vertices_colors_and_directed_bond_picks(data):
    import numpy as np

    pair, studio = data
    root = studio.parent / "2026-12-16-hp35-native-egl"
    fixtures = pair / "polymer/fixtures/xlarge"
    metadata = json.loads((fixtures / "metadata.json").read_text())
    xyz = metadata["structural_arrays"][0]
    assert (xyz["kind"], xyz["layout"], xyz["units"]) == ("coordinates", "structure-planar-c", "angstrom")
    assert xyz["dtype"] == "float32" and xyz["endianness"] == "little" and xyz["buffer_index"] == 0
    coordinates = np.memmap(fixtures / "array-0.bin", dtype="<f4", mode="r", shape=tuple(xyz["shape"]))
    baseline = json.loads((root / "water-1/run-1.json").read_text())["browser"]["revisits"]
    for case in ("water-1", "water-2", "bulk-1", "bulk-2"):
        record = json.loads((root / case / "run-1.json").read_text())
        assert record["cpuSampled"]
        for row, original in zip(record["browser"]["revisits"], baseline, strict=True):
            assert len(row["geo"]) == 72
            assert [g[7:] for g in row["geo"]] == [g[7:] for g in original["geo"]]
            assert all(g[7:13] == [3762, 2508, 5016, 3, 0, 1] for g in row["geo"])
            assert row.get("water") == original.get("water")

    # Resolve the picked indices against the fixture, independently of Mol*.
    atoms = metadata["atoms"]
    for row in baseline:
        if row["pass"] != 0:
            assert "water" not in row
            continue
        frame = coordinates[row["witness"]["structureIndex"]]
        for i, (pick, group) in enumerate(zip(row["water"], row["geo"], strict=True)):
            assert pick["type"] == "group" and pick["n"] == 5016
            assert [j for target in pick["targets"] for j in target[:2]] == group[13:]
            for a, b, color, *vertices in pick["targets"]:
                assert atoms["chain_index"][a] == atoms["chain_index"][b] == 2 * i + 1
                assert atoms["residue_name"][a] == atoms["residue_name"][b] == "HOH"
                assert atoms["residue_index"][a] == atoms["residue_index"][b]
                assert color == {"O": 0xFF2618, "H2": 0xFFFFFF}[atoms["atom_name"][a]]
                assert np.array_equal(frame[:, a], vertices[:3])
                assert np.array_equal((frame[:, a] + frame[:, b]) / 2, vertices[3:])


def test_screen_picks_recover_the_same_water_after_returning_to_a_frame(data):
    import numpy as np

    pair, studio = data
    root = studio.parent / "2026-12-16-hp35-native-egl"
    fixtures = pair / "polymer/fixtures/large"
    metadata = json.loads((fixtures / "metadata.json").read_text())
    atoms = metadata["atoms"]
    shape = tuple(metadata["structural_arrays"][0]["shape"])
    xyz = np.memmap(fixtures / "array-0.bin", dtype="<f4", mode="r", shape=shape)
    control, prototype = [
        json.loads((root / folder / "run-1.json").read_text())["browser"]["screen"]
        for folder in ("screen-control", "screen-bulk")
    ]
    assert control == prototype
    assert control[0] == control[2]
    assert [row["witness"]["structureIndex"] for row in control] == [6, 9, 6]
    for row in control:
        frame = xyz[row["witness"]["structureIndex"]]
        assert len(row["hits"]) == row["kinds"]["bond-loci"] > 0
        assert len({(p[0], p[1]) for p in row["hits"]}) == len(row["hits"])
        for x, y, a, b, group, color, *vertices in row["hits"]:
            assert x in range(645, 1276, 21) and y in range(285, 796, 17)
            assert 0 <= group < 5016
            assert atoms["residue_index"][a] == atoms["residue_index"][b]
            assert atoms["residue_name"][a] == atoms["residue_name"][b] == "HOH"
            assert color == (0xFF2618 if atoms["atom_name"][a] == "O" else 0xFFFFFF)
            assert np.array_equal(frame[:, a], vertices[:3])
            assert np.array_equal((frame[:, a] + frame[:, b]) / 2, vertices[3:])
