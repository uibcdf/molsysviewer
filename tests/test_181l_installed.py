"""Check the installed reader boundary and optionally replay the real retained pair."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from devtools.benchmarks.rendering_181l import COMPARISON, PYTHON_INPUTS, REFERENCE, ROOT

READER = ROOT / "devtools/benchmarks/rendering_181l.py"


def replay(python, data, pair, observer, output, *flags, isolated=True):
    return subprocess.run(
        [
            python,
            *(["-I"] if isolated else []),
            "-B",
            READER,
            "verify-installed",
            data,
            "--pair",
            pair,
            "--observer",
            observer,
            "--output",
            output,
            *flags,
        ],
        text=True,
        capture_output=True,
        timeout=120,
    )


@pytest.mark.parametrize("isolated", [False, True])
def test_rejects_unisolated_reader_and_unknown_observer_before_execution(tmp_path, isolated):
    observer = tmp_path / "observer.py"
    observer.write_text("raise AssertionError('unexpected execution')")
    report = tmp_path / "result.json"
    result = replay(sys.executable, tmp_path, tmp_path / "missing", observer, report, isolated=isolated)
    assert result.returncode != 0
    assert ("Unexpected MolSysMT observer SHA-256" if isolated else "Use python -I") in result.stderr
    assert not report.exists()


def test_installed_replay_and_strict_producer_comparison(tmp_path):
    python = os.environ.get("MOLSYSVIEWER_181L_WHEEL_PYTHON")
    if not python:
        pytest.skip("Select a wheel interpreter, pair receipt, MolSysMT observer and shared rendering data")
    data = Path(os.environ["MOLSYSVIEWER_RENDERING_DATA"])
    pair = Path(os.environ["MOLSYSVIEWER_181L_PAIR"])
    observer = Path(os.environ["MOLSYSVIEWER_181L_OBSERVER"])
    packages = json.loads(pair.read_text())["packages"]

    modified = tmp_path / "invalid.json"
    invalid = json.loads(pair.read_text())
    invalid["packages"]["molsysviewer"]["sha256"] = "0" * 64
    modified.write_text(json.dumps(invalid))
    output = tmp_path / "replay.json"
    rejected = replay(python, data, modified, observer, output)
    assert rejected.returncode != 0 and "wheel does not match" in rejected.stderr
    assert not output.exists()

    result = replay(python, data, pair, observer, output)
    assert result.returncode == 0, result.stderr
    report = json.loads(output.read_text())
    assert report["wheel_sha256"] == {name: item["sha256"] for name, item in packages.items()}
    assert report["loaded_after"] >= report["loaded_before"] >= 5
    assert len(report["runtime_sha256"]) == 64
    inputs = report["python_inputs"]
    assert set(inputs) == set(PYTHON_INPUTS)
    expected = {}
    for reference in (
        REFERENCE,
        REFERENCE.parent / "2026-12-15-rendering-181l-egl",
        *(
            COMPARISON / case
            for case in (
                "ordinary-egl",
                "publication-egl",
                "ordinary-swift",
                "publication-swift",
                "ordinary2-egl",
                "publication2-egl",
            )
        ),
    ):
        frozen = json.loads((data / reference / "measurements.json").read_text())["python_inputs"]
        expected[str(reference)] = {"different_inputs": sorted(name for name in frozen if frozen[name] != inputs[name])}
    assert report["verified_figures"] == expected
    matched = all(row["different_inputs"] == [] for row in expected.values())
    assert report["same_inputs"] is matched
    # The two series have different native fingerprints. Check strict replay separately.
    for series in ("originals", "comparison"):
        subset = {
            name: row for name, row in expected.items() if (Path(name).parent == COMPARISON) == (series == "comparison")
        }
        strict = tmp_path / f"{series}.json"
        result = replay(python, data, pair, observer, strict, "--series", series, "--same-inputs")
        if all(not row["different_inputs"] for row in subset.values()):
            assert result.returncode == 0, result.stderr
            assert json.loads(strict.read_text())["verified_figures"] == subset
        else:
            assert result.returncode != 0 and "different Python inputs" in result.stderr
            assert not strict.exists()
