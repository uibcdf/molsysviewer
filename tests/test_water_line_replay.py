"""Replay the independent water-line comparison without launching a browser."""

import json
import os
from itertools import pairwise
from math import isfinite
from pathlib import Path

import numpy as np
import pytest
from devtools.benchmarks.trajectory_orbit import compare_line_writers, summarize


@pytest.fixture(scope="module")
def study():
    if not (root := os.environ.get("MOLSYSVIEWER_RENDERING_DATA")):
        pytest.skip("Select the shared HP35 and POPC water-line measurements")
    return Path(root) / "qualification/pre-1.0/2026-12-16-water-lines-egl"


def _fixture(study, name):
    if name == "popc":
        return study, "popc"
    return study.parent / "2026-12-15-hp35-state-egl/polymer/fixtures", "xlarge" if name == "hp" else "large"


def _read(path):
    return json.loads(path.read_text())


def _launch(folder):
    gpu = _read(folder / "gpu-1.json")
    assert gpu["device"].split(", ")[:3] == ["1", "00000000:03:00.0", "NVIDIA GeForce RTX 2080 Ti"]
    assert gpu["interval_ms"] == 250 and min(gpu["device_free_MiB"]) >= 750
    assert gpu["graphics_processes"] == 1
    samples = gpu["process_samples"]
    assert len(samples) >= 2 and {device for _, device, _ in samples} == {1}
    assert max(mib for _, _, mib in samples) >= 100
    assert all(b[0] > a[0] for a, b in pairwise(samples))
    assert "Finished with result: success" in (folder / "service.log").read_text()
    return _read(folder / "run-1.json")


def test_device_selection_tracks_a_real_webgl_allocation(study):
    control, isolated = _read(study / "device.json")
    for gpu, record in (("0", control), ("1", isolated)):
        assert record["angle"] == "gl-egl"
        assert record["status"] == control["status"]
        assert set(record["before"]) == set(record["during"]) == {gpu}
        delta = record["during"][gpu] - record["before"][gpu]
        assert record["diffs"] == {gpu: delta}
        assert delta >= 128


@pytest.mark.parametrize("prefix", ["", "repeat-"])
def test_standalone_native_buffers_match_across_all_five_planes(study, prefix):
    root = study / "standalone"
    provider = _read(root / "provider.json")
    assert provider["lib/mol-geo/geometry/lines/lines-builder.js"] == (
        "35d21964d5a830c8d5649d8b864fccbc42b71132916b61cd1839f67cb7349c86"
    )
    assert _read(study / "boundaries.json") == _read(study.parent / "2026-12-16-hp35-native-egl/probes/boundaries.json")
    expected = _read(root / "stock-1.json")["digest"]
    assert len(expected) == len(set(expected)) == 5
    for n in range(1, 4):
        for variant in ("stock", "bulk"):
            record = _read(root / f"{prefix}{variant}-{n}.json")
            assert record["name"] == variant and record["digest"] == expected
            assert len(record["timed"]) == 100 and all(isfinite(ms) and ms > 0 for ms in record["timed"])


@pytest.mark.parametrize("name", ["hp", "popc"])
def test_unprofiled_water_pairs_use_the_recorded_planes(study, name):
    root, case = _fixture(study, name)
    for n in (1, 2):
        pair = [_launch(study / f"{name}-plain-{variant}-{n}") for variant in ("control", "bulk")]
        assert compare_line_writers(root, case, *pair) == _read(study / "timings.json")[name][n - 1]
        if name == "hp":
            with pytest.raises(ValueError, match="standard trajectory benchmark schema"):
                summarize(root, case, [*pair, pair[0]])


def test_replay_refuses_mixed_builds_profiles_and_stale_positions(study):
    control, prototype = [_launch(study / f"popc-plain-{variant}-1") for variant in ("control", "bulk")]
    automatic = _read(study / "diagnostics/popc-plain-control-1-run-1.json")
    with pytest.raises(ValueError, match="variants"):
        compare_line_writers(study, "popc", automatic, prototype)
    draws = prototype["browser"]["revisits"]
    for table, key, value, error in (
        (prototype, "variant", "popc-plain-control", "variants"),
        (prototype["browser"], "waterLines", [52679], "variants"),
        (prototype, "cpuSampled", True, "sampling"),
        (draws[29], "sameModel", False, "reuse"),
        (draws[88]["witness"], "structureIndex", 4, "route"),
        (draws[30]["witness"]["probes"][1], "observed", [0, 0, 0], "coordinate plane"),
    ):
        present = key in table
        old = table.get(key)
        table[key] = value
        with pytest.raises(ValueError, match=error):
            compare_line_writers(study, "popc", control, prototype)
        if present:
            table[key] = old
        else:
            del table[key]


def test_popc_transfer_preserves_cell_conversion_and_water_chemistry(study):
    transfer = _read(study / "source.json")
    assert transfer["atoms"] == 78_974 and transfer["coordinates"] == 5 * 3 * 78_974
    assert transfer["waters"] == transfer["omitted_water_hh"] == 13_170
    assert transfer["original_bonds"] == 78_612 and transfer["transferred_bonds"] == 65_442
    cell = _read(study / "box-check.json")
    raw = np.array(cell["mdtraj_lengths"])
    assert (np.array(cell["mdtraj_angles"]) == 90).all()
    assert np.array_equal((raw / 10).round(6), (np.array(cell["molsysmt_angstrom"]) / 10).round(6))
    boxes = np.fromfile(study / "popc/array-1.bin", dtype="<f4").reshape(5, 3, 3)
    expected = np.array([np.diag(v) for v in (raw / 10).round(6) * 10], dtype="<f4")
    assert np.array_equal(boxes, expected)
    assert np.array_equal(boxes.diagonal(axis1=1, axis2=2), np.array(cell["molsysmt_angstrom"], dtype="<f4"))
    delta = boxes.diagonal(axis1=1, axis2=2) - raw
    assert transfer["box_changes_angstrom"] == [[i, j, delta[i, j]] for i, j in zip(*np.nonzero(delta), strict=True)]
    meta = _read(study / "popc/metadata.json")
    atoms = meta["atoms"]
    assert atoms["group_type"].count("water") == 39_510 and atoms["group_type"].count("lipid") == 39_396
    assert atoms["atom_id"] == list(range(1, 78_975))
    bonds = {tuple(sorted(edge)) for edge in zip(meta["bonds"]["indexA"], meta["bonds"]["indexB"], strict=True)}
    assert len(bonds) == 65_442
    for i in range(39_396, 78_906, 3):
        assert atoms["chain_id"][i : i + 3] == ["TIP3"] * 3
        assert atoms["atom_name"][i : i + 3] == ["O", "H1", "H2"]
        assert (i, i + 1) in bonds and (i, i + 2) in bonds and (i + 1, i + 2) not in bonds


def _check_bond(atoms, positions, record, groups):
    a, b, group, color, *xyz = record
    assert 0 <= group < groups and a != b
    assert atoms["group_type"][a] == atoms["group_type"][b] == "water"
    assert atoms["residue_index"][a] == atoms["residue_index"][b]
    assert {atoms["element_symbol"][a], atoms["element_symbol"][b]} == {"O", "H"}
    assert color == {"O": 0xFF2618, "H": 0xFFFFFF}[atoms["element_symbol"][a]]
    assert np.array_equal(positions[:, a], xyz[:3])
    assert np.array_equal((positions[:, a] + positions[:, b]) / 2, xyz[3:])


@pytest.mark.parametrize("name", ["large", "hp", "popc"])
def test_line_geometry_picking_and_return_against_input(study, name):
    root, case = _fixture(study, name)
    folders = [study / f"{name}-inspect-{variant}-1" for variant in ("control", "bulk")]
    pair = [_launch(folder) for folder in folders]
    assert compare_line_writers(root, case, *pair) is None
    checks = pair[0]["browser"]["inspection"]
    assert checks[0] == checks[2] != checks[1]
    if name == "large":
        previous = _read(study.parent / "2026-12-16-hp35-native-egl/screen-control/run-1.json")
        assert [{k: r[k] for k in ("witness", "kinds", "hits")} for r in checks] == previous["browser"]["screen"]
    atoms = _read(root / case / "metadata.json")["atoms"]
    coords = np.memmap(root / case / "array-0.bin", mode="r", dtype="<f4").reshape(-1, 3, len(atoms["atom_id"]))
    groups = 52680 if name == "popc" else 5016
    units = {"hp": 72, "large": 24, "popc": 1}[name]
    pictures = []
    for i, obs in enumerate(checks):
        png = f"frame-{i}.png"
        pictures.append((folders[0] / png).read_bytes())
        assert pictures[-1] == (folders[1] / png).read_bytes()
        assert obs["groups"] == groups and obs["units"] == len(obs["samples"]) == units
        assert obs["atoms"] == atoms["group_type"].count("water") == units * groups * 3 // 4
        assert obs["vertices"] == 4 * units * groups
        xyz = coords[obs["witness"]["structureIndex"]]
        assert len({sample[0][0] for sample in obs["samples"]}) == units
        for sample in obs["samples"]:
            assert [item[2] for item in sample] == [0, groups // 2, groups - 1]
            for item in sample:
                _check_bond(atoms, xyz, item, groups)
        hits = obs["hits"]
        assert 0 < len(hits) <= obs["kinds"]["bond-loci"] <= 31**2
        assert len({(hit[2], hit[3]) for hit in hits}) == len(hits)
        for x, y, *record in hits:
            assert x in range(645, 1276, 21) and y in range(285, 796, 17)
            _check_bond(atoms, xyz, record, groups)
    assert pictures[0] == pictures[2] != pictures[1]
    pair[1]["browser"]["inspection"][0]["hits"][0][2] += 1
    with pytest.raises(ValueError, match="Different water inspection"):
        compare_line_writers(root, case, *pair)
