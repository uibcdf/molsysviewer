"""Run the frozen 181L editable project in two independent Blender processes."""

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest
from devtools.benchmarks import rendering_181l_blender as project


def _blender(executable, scratch, *args):
    outcome = subprocess.run(
        [
            str(executable),
            "--background",
            "--factory-startup",
            "--disable-autoexec",
            "--threads",
            "2",
            "--python-exit-code",
            "1",
            *map(str, args),
        ],
        cwd=scratch,
        env={
            **os.environ,
            "TMPDIR": str(scratch),
            "BLENDER_USER_RESOURCES": str(scratch / "profile"),
            "OPENBLAS_NUM_THREADS": "1",
            "OMP_NUM_THREADS": "1",
            "CUDA_VISIBLE_DEVICES": "",
        },
        capture_output=True,
        text=True,
        timeout=60,
        check=False,
    )
    assert outcome.returncode == 0, outcome.stdout + outcome.stderr


def test_editable_181l_reopens_with_independent_cut_scopes(tmp_path):
    if not (selected := os.environ.get("MOLSYSVIEWER_181L_BLENDER")):
        pytest.skip("Select an actual Blender executable for the editable 181L integration")
    exe = Path(selected).resolve(strict=True)
    data = Path(os.environ["MOLSYSVIEWER_RENDERING_DATA"]) / "qualification/pre-1.0"
    native = data / "2026-12-20-181l-wall-transfer-egl"
    inputs = tmp_path / "input"
    project.prepare(
        data / "2026-12-20-181l-scene-package/181L-scene.zip",
        native / "scene.json",
        native / "primary/geometry",
        inputs,
        angstrom_per_unit=10,
    )
    script = Path(project.__file__).with_name("blender_181l_project.py")
    packet = inputs / "input.json"
    blend = tmp_path / "original.blend"
    _blender(exe, tmp_path, "--python", script, "--", "build", packet, blend)

    receiver = tmp_path / "receiver"
    receiver.mkdir()
    moved = blend.rename(receiver / "moved.blend")
    inspector = shutil.copyfile(script, receiver / "inspect_project.py")
    # Only the project and the verifier travel to the relocated receiver.
    inputs.rename(tmp_path / "removed-from-build-path")
    receipt = receiver / "result.json"
    _blender(exe, receiver, moved, "--python", inspector, "--", "inspect", receipt)
    packet = tmp_path / "removed-from-build-path/input.json"
    observed = project.verify(packet, receipt)

    observed["planes"][1]["scope"] = "structure"
    receipt.write_text(json.dumps(observed))
    with pytest.raises(ValueError, match="Changed plane scope"):
        project.verify(packet, receipt)
