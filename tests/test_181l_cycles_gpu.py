"""Verify an explicit OptiX selection against the physical Blender process."""

import asyncio
import csv
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest
from devtools.benchmarks.cycles_cpu_worker import render_still
from devtools.benchmarks.rendering_181l_cycles_gpu import compare


def test_optix_requires_an_explicit_complete_gpu_uuid(tmp_path):
    project, out = tmp_path / "unused.blend", tmp_path / "previous.png"
    project.touch()
    out.write_bytes(b"previous output")
    with pytest.raises(ValueError, match="complete NVIDIA GPU UUID"):
        asyncio.run(render_still(sys.executable, project, out, gpu_uuid="0", overwrite=True))
    assert set(tmp_path.iterdir()) == {project, out}
    assert out.read_bytes() == b"previous output"


def _live_processes(uuid):
    listing = subprocess.run(
        [
            "nvidia-smi",
            f"--id={uuid}",
            "--query-compute-apps=pid,gpu_uuid,used_gpu_memory",
            "--format=csv,noheader,nounits",
        ],
        check=True,
        capture_output=True,
        text=True,
        timeout=3,
    )
    return list(csv.reader(listing.stdout.splitlines(), skipinitialspace=True))


def test_181l_optix_renders_on_the_requested_physical_gpu(tmp_path):
    if not (uuid := os.environ.get("MOLSYSVIEWER_181L_OPTIX_UUID")):
        pytest.skip("Select the physical NVIDIA UUID for the 181L OptiX integration")
    executable = Path(os.environ["MOLSYSVIEWER_181L_BLENDER"]).resolve(strict=True)
    data = Path(os.environ["MOLSYSVIEWER_RENDERING_DATA"])
    project = data / "qualification/pre-1.0/2026-12-20-181l-editable-blender/181L.blend"
    out = tmp_path / "181L.png"

    async def exercise():
        pids = set()
        sampled = []
        last_samples = set()

        def progress(pid, line):
            pids.add(pid)
            if match := re.search(r"\bSample\s+(\d+)/24\b", line):
                last_samples.add(int(match[1]))

        async def observe(task):
            while not task.done():
                if pids:
                    for pid, actual, memory in await asyncio.to_thread(_live_processes, uuid):
                        if int(pid) in pids and memory.isdecimal():
                            sampled.append({"pid": int(pid), "gpu_uuid": actual, "used_mib": int(memory)})
                await asyncio.sleep(0.07)

        previous = b"previous output"
        out.write_bytes(previous)
        with pytest.raises(RuntimeError, match="unavailable"):
            await render_still(
                executable,
                project,
                out,
                gpu_uuid="GPU-00000000-0000-0000-0000-000000000000",
                overwrite=True,
            )
        assert out.read_bytes() == previous and set(tmp_path.iterdir()) == {out}
        task = asyncio.create_task(
            render_still(executable, project, out, samples=24, gpu_uuid=uuid, on_line=progress, overwrite=True)
        )
        try:
            receipt, _ = await asyncio.gather(task, observe(task))
        finally:
            if not task.done():
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)
        assert len(pids) == 1 and sampled and last_samples and max(last_samples) > 0
        assert {row["gpu_uuid"].lower() for row in sampled} == {uuid.lower()}
        assert max(row["used_mib"] for row in sampled) > 0
        with pytest.raises(ProcessLookupError):
            os.kill(next(iter(pids)), 0)
        assert set(tmp_path.iterdir()) == {out}
        render = tmp_path / "render.json"
        render.write_text(json.dumps(receipt, sort_keys=True, indent=2) + "\n")
        observation = {
            "render_pid": next(iter(pids)),
            "physical_uuid": uuid,
            "observed_compute_process": sampled,
            "render_sample_progress": sorted(last_samples),
            "worker_exited": True,
            "invalid_gpu_retained_previous_image": True,
        }
        (tmp_path / "physical-device.json").write_text(json.dumps(observation, sort_keys=True, indent=2) + "\n")
        result = compare(data, out, render)
        assert result["passed"], result["metrics"]

    asyncio.run(exercise())
