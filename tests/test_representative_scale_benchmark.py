import json
import os
import shutil
import statistics
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

import pytest
from devtools.benchmarks.representative_scale_gate import (
    CASE_SPECS,
    _current_rss_bytes,
    _peak_rss_bytes,
    build_representative_molsys,
)


def test_representative_scale_matrix_uses_intact_molecular_supercells():
    assert CASE_SPECS["small"].resource_name == "181l.bcif.gz"
    assert CASE_SPECS["medium"].resource_name == "traj_chicken_villin_HP35_solvated.h5msm"
    assert CASE_SPECS["large"].copies == 24
    assert CASE_SPECS["xlarge"].copies == 72
    for spec in CASE_SPECS.values():
        assert spec.copies == spec.grid[0] * spec.grid[1] * spec.grid[2]


def test_small_representative_fixture_preserves_atoms_and_does_not_invent_time():
    molsys = build_representative_molsys("small", 2)

    assert molsys.get_n_atoms() == 2882
    assert molsys.structures.n_structures == 2
    assert molsys.structures.box is not None
    assert molsys.structures.time is None


def test_browser_benchmark_medians_match_independent_reference():
    node = shutil.which("node")
    assert node, "The frontend benchmark guard requires the development Node installation"
    cases = [[1, 3], [4, 1, 3, 2], [9, 1, 3], [0], [-4, -1], [1e308, 1e308], [5e-324, 1e-323]]
    expected = [float(statistics.median([Fraction(value) for value in case])) for case in cases]
    code = """
import {readFileSync} from 'node:fs';
import {transformSync} from 'esbuild';
const source=readFileSync('tests/perf/summary-statistics.ts','utf8');
const code=transformSync(source,{loader:'ts',format:'esm'}).code;
const {median,medianOrNull}=await import('data:text/javascript;base64,'+Buffer.from(code).toString('base64'));
const cases=JSON.parse(readFileSync(0,'utf8'));
let rejected=0;
for(const input of [[],[NaN],[Infinity],[-Infinity]]){
    try{median(input);}catch(error){if(error instanceof RangeError)rejected++;else throw error;}
}
console.log(JSON.stringify({values:cases.map(median),empty:medianOrNull([]),rejected}));
"""
    result = subprocess.run(
        [node, "--input-type=module", "-e", code],
        cwd=Path(__file__).resolve().parents[1] / "molsysviewer/js",
        env={**os.environ, "GOMAXPROCS": "1"},
        input=json.dumps(cases),
        text=True,
        capture_output=True,
        check=True,
        timeout=20,
    )
    actual = json.loads(result.stdout)
    assert actual == {"values": expected, "empty": None, "rejected": 4}
    # The four benchmark entrypoints share this tested statistic.
    perf = Path(__file__).resolve().parents[1] / "molsysviewer/js/tests/perf"
    for name in ["representative-scale", "trajectory-transport", "exclusive-ownership", "message-toll"]:
        caller = (perf / (name + ".perf.ts")).read_text()
        assert 'from "./summary-statistics.js"' in caller
        assert "function median(" not in caller


@pytest.mark.skipif(sys.platform != "win32", reason="Windows process memory API")
def test_windows_benchmark_memory_counters_are_available():
    current = _current_rss_bytes()
    peak = _peak_rss_bytes()
    assert 0 < current <= peak


@pytest.mark.parametrize("case", ["large", "xlarge"])
def test_verified_egl_orbit_and_trajectory_planes(case):
    from devtools.benchmarks.trajectory_orbit import summarize

    if not (root := os.environ.get("MOLSYSVIEWER_RENDERING_DATA")):
        pytest.skip("Select the shared HP35 fixtures and EGL orbit receipts")
    base = Path(root) / "qualification/pre-1.0"
    fixtures = base / "2026-12-11-scale/fixtures"
    results = base / "2026-12-15-scale-egl" / case
    rows = [json.loads((results / f"run-{i}.json").read_text()) for i in range(1, 4)]
    assert summarize(fixtures, case, rows) == json.loads((results / "summary.json").read_text())
    b = rows[1]["browser"]
    point = b["drawWitnesses"][2]["probes"][0]
    # A matching but stale expected/observed pair must fail against the original file.
    stale = b["drawWitnesses"][0]["probes"][0]["observed"]
    original = point["observed"]
    assert stale != original
    point["observed"] = point["expected"] = stale
    with pytest.raises(ValueError, match="coordinate plane"):
        summarize(fixtures, case, rows)
    point["observed"] = point["expected"] = original
    for table, key, value, error in (
        (b["orbit"], "frame", 0, "Incompatible"),
        (b["orbit"], "intervalsMs", b["orbit"]["intervalsMs"][:-1], "Incomplete orbit"),
        (b["orbit"], "p95Ms", 0, "nearest-rank"),
        (b["timingsMs"], "frameFirstVisits", [True] * 7, "first visit"),
        (b, "survivors", ["buffer"], "ownership"),
    ):
        before = table[key]
        table[key] = value
        with pytest.raises(ValueError, match=error):
            summarize(fixtures, case, rows)
        table[key] = before


def test_egl_revisits_require_a_complete_route_and_independent_draw_witnesses():
    from devtools.benchmarks.trajectory_orbit import summarize

    if not (root := os.environ.get("MOLSYSVIEWER_RENDERING_DATA")):
        pytest.skip("Select the shared HP35 fixtures and EGL revisit receipts")
    base = Path(root) / "qualification/pre-1.0"
    fixtures = base / "2026-12-11-scale/fixtures"
    results = base / "2026-12-15-revisits-egl"
    rows = [json.loads((results / f"run-{i}.json").read_text()) for i in range(1, 4)]
    assert summarize(fixtures, "large", rows) == json.loads((results / "summary.json").read_text())
    browser = rows[2]["browser"]
    series = browser["revisits"]
    for table, key, value, error in (
        (browser, "revisits", series[:-1], "Incomplete revisit"),
        (series[2], "pass", 1, "route"),
        (series[17], "taskMs", series[17]["commandMs"] + 1, "timing"),
        (series[94]["witness"]["probes"][1], "observed", [0.0] * 3, "coordinate plane"),
    ):
        old = table[key]
        table[key] = value
        with pytest.raises(ValueError, match=error):
            summarize(fixtures, "large", rows)
        table[key] = old
    del browser["revisits"]
    with pytest.raises(ValueError, match="combine"):
        summarize(fixtures, "large", rows)


@pytest.mark.parametrize("case", ["large", "xlarge"])
def test_physical_hp35_state_updates_have_one_complete_native_timing_series(case):
    from devtools.benchmarks.trajectory_orbit import revisit_summary, summarize

    if not (root := os.environ.get("MOLSYSVIEWER_RENDERING_DATA")):
        pytest.skip("Select the shared HP35 plane and state update receipts")
    base = Path(root) / "qualification/pre-1.0"
    results = base / "2026-12-15-hp35-state-egl" / case
    fixtures = base / "2026-12-11-scale/fixtures"
    rows = [json.loads((results / f"run-{i}.json").read_text()) for i in range(1, 4)]
    assert summarize(fixtures, case, rows) == json.loads((results / "summary.json").read_text())
    rows[0]["cpuSampled"] = True
    with pytest.raises(ValueError, match="CPU sampling"):
        summarize(fixtures, case, rows)
    del rows[0]["cpuSampled"]
    series = rows[1]["browser"]["revisits"]
    tree = series[0]["tree"]
    cells = tree["stages"]
    rep = next(c for c in cells if "representation" in c)
    for table, field, value, reason in (
        (tree, "queueDepth", -1, "Unattributed"),
        (tree, "leftMs", series[0]["taskMs"] + 1, "Unattributed"),
        (cells[2], "startMs", cells[1]["endMs"] - 1, "Overlapping"),
        (rep, "retainedObjects", rep["objectsBefore"] + 1, "Impossible"),
        (rep, "component", "wrong", "Changed transform"),
        (rep, "geometryAfter", rep["geometryBefore"] - 1, "Impossible"),
    ):
        old = table[field]
        table[field] = value
        with pytest.raises(ValueError, match=reason):
            revisit_summary(series)
        table[field] = old
    del series[3]["tree"]
    with pytest.raises(ValueError, match="Partial"):
        revisit_summary(series)
    for r in series:
        r.pop("tree", None)
    with pytest.raises(ValueError, match="Incompatible native"):
        summarize(fixtures, case, rows)


@pytest.mark.parametrize("case", ["large", "xlarge"])
def test_capped_hp35_comparison_keeps_original_planes_and_all_copies(case):
    from devtools.benchmarks.trajectory_orbit import summarize

    if not (root := os.environ.get("MOLSYSVIEWER_RENDERING_DATA")):
        pytest.skip("Select the paired HP35 state update receipts")
    base = Path(root) / "qualification/pre-1.0"
    original = base / "2026-12-11-scale/fixtures" / case
    comparison = base / "2026-12-15-hp35-state-egl"
    fixtures = comparison / "polymer/fixtures"
    for plane in ("array-0.bin", "array-1.bin"):
        assert (fixtures / case / plane).read_bytes() == (original / plane).read_bytes()
    topology = json.loads((fixtures / case / "metadata.json").read_text())
    indices = topology["atoms"].pop("entity_index")
    types = topology["atoms"].pop("entity_types")
    assert topology == json.loads((original / "metadata.json").read_text())
    copies = CASE_SPECS[case].copies
    assert types.count("peptide") == copies
    groups = topology["atoms"]["group_type"]
    for index, group in zip(indices, groups, strict=True):
        assert types[index] == ("peptide" if group in {"amino acid", "terminal capping"} else group)

    results = comparison / "polymer" / case
    rows = [json.loads((results / f"run-{i}.json").read_text()) for i in range(1, 4)]
    updated = summarize(fixtures, case, rows)
    assert updated == json.loads((results / "summary.json").read_text())
    unchanged_badge = comparison / "studio" / case
    confirmed = summarize(
        fixtures, case, [json.loads((unchanged_badge / f"run-{i}.json").read_text()) for i in range(1, 4)]
    )
    assert confirmed == json.loads((unchanged_badge / "summary.json").read_text())
    previous = json.loads((comparison / case / "summary.json").read_text())
    for data, label, style in (
        (previous, "Ligand", "ball-and-stick"),
        (updated, "Polymer", "cartoon"),
        (confirmed, "Polymer", "cartoon"),
    ):
        for launch in data["revisits"]:
            parts = [s for s in launch["tree"]["stages"] if "representation" in s]
            assert [(s["component"], s["atoms"]) for s in parts] == [
                (label, copies * 605),
                ("Water", copies * 3762),
                ("Ion", copies * 2),
            ]
            assert parts[0]["representation"] == style


def test_water_diagnostic_matches_verified_draws_and_stays_out_of_timing_series():
    from devtools.benchmarks.trajectory_orbit import revisit_summary, summarize

    if not (root := os.environ.get("MOLSYSVIEWER_RENDERING_DATA")):
        pytest.skip("Select the independent HP35 water diagnostic")
    base = Path(root) / "qualification/pre-1.0"
    paired = base / "2026-12-15-hp35-state-egl"
    probe = base / "2026-12-15-hp35-water-egl"
    sample = json.loads((probe / "run-1.json").read_text())
    summary = json.loads((probe / "summary.json").read_text())
    controls = [json.loads((paired / f"studio/xlarge/run-{i}.json").read_text()) for i in range(1, 4)]
    fixtures = paired / "polymer/fixtures"
    summarize(fixtures, "xlarge", controls)
    assert sample["schemaVersion"] == "line-diagnostic-1"
    with pytest.raises(ValueError, match="standard trajectory benchmark schema"):
        summarize(fixtures, "xlarge", [*controls[:2], sample])
    for key in ("fixtureFiles", "pythonPreparation", "drawCriterion", "case", "structures"):
        assert sample[key] == controls[0][key]
    browser = sample["browser"]
    assert not browser["survivors"] and not browser["detached"]
    for key in ("drawWitnesses", "rendering"):
        assert browser[key] == controls[0]["browser"][key]
    rows = browser["revisits"]
    assert revisit_summary(rows)["same_model"] == 100
    times = {"water": [], "intra-bond": [], "element-point": []}
    fractions = []
    for row, control in zip(rows, controls[0]["browser"]["revisits"], strict=True):
        assert row["witness"] == control["witness"]
        (water,) = [s for s in row["tree"]["stages"] if s.get("component") == "Water"]
        lines, points = row["line"]
        assert [lines["name"], points["name"]] == water["visuals"] == ["intra-bond", "element-point"]
        assert lines["atoms"] == points["atoms"] == water["atoms"] == 270864
        assert water["startMs"] <= lines["start"] < lines["end"] <= points["start"] < points["end"] <= water["endMs"]
        if row["pass"]:
            times["water"].append(water["endMs"] - water["startMs"])
            for part in (lines, points):
                times[part["name"]].append(part["end"] - part["start"])
            fractions.append(times["intra-bond"][-1] / times["water"][-1])
    assert len(fractions) == summary["measured"] == 100
    assert {k: statistics.median(v) for k, v in times.items()} == summary["median_ms"]
    assert statistics.median(fractions) == summary["median_intra_bond_fraction"]
