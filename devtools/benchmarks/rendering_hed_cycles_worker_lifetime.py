"""Compare cold and reused Blender processes for the same preview samples."""

import argparse
import asyncio
import json
import os
import runpy
import sys
import time
from pathlib import Path


def _warm(root, worker, plan):
    import bpy
    from mathutils import Matrix, Vector

    render = runpy.run_path(str(worker), init_globals={"bpy": bpy, "Matrix": Matrix, "Vector": Vector})["render"]
    for entry in plan:
        folder, project = root / entry["index"], Path(entry["project"])
        start = time.monotonic()
        bpy.ops.wm.open_mainfile(filepath=str(project), load_ui=False, use_scripts=False)
        render(folder)
        print(
            "MSV_WARM "
            + json.dumps(
                {
                    "index": entry["index"],
                    "pid": os.getpid(),
                    "seconds_open_render": time.monotonic() - start,
                }
            ),
            flush=True,
        )


async def compare(blender, prepared, output):
    from molsysviewer._private.cycles_movie_frame import checked_render
    from molsysviewer._private.cycles_worker import WORKER, _read_result, _run, _sha256, render_cpu_still

    recipe = {"size_px": [320, 240], "samples": 4, "threads": 4, "denoise": False, "seed": 181}
    output.mkdir()
    entries, timings = [], []
    for index in ("02", "04", "02"):
        job = str(len(entries))
        project = prepared / index / "scene.blend"
        packet = project.with_name("packet.json")
        provenance = {
            "executable_sha256": _sha256(blender),
            "script_sha256": _sha256(WORKER),
            "project_sha256": _sha256(project),
        }
        entries.append({"index": job, "project": str(project), "packet": str(packet), "provenance": provenance})
        folder = output / job
        folder.mkdir()
        (folder / "request.json").write_text(json.dumps(recipe | {"gpu": None}))
        start = time.monotonic()
        observation = await render_cpu_still(
            blender,
            project,
            folder / "cold.png",
            width=320,
            height=240,
            samples=4,
            threads=4,
            project_sha256=provenance["project_sha256"],
        )
        timings.append({"index": index, "cold_seconds": time.monotonic() - start, "cold": observation})
    (output / "plan.json").write_text(json.dumps(entries))
    receipts = []
    start = time.monotonic()

    def receive(pid, line):
        if line.startswith("MSV_WARM "):
            evidence = json.loads(line.removeprefix("MSV_WARM "))
            if evidence["pid"] != pid:
                raise ValueError("A different process supplied the warm preview.")
            receipts.append(evidence | {"seconds_since_start": time.monotonic() - start})

    await _run(
        [
            str(blender),
            "--background",
            "--factory-startup",
            "--disable-autoexec",
            "--offline-mode",
            "--threads",
            "4",
            "--python-exit-code",
            "71",
            "--python",
            str(Path(__file__).resolve()),
            "--",
            str(output),
            str(WORKER),
        ],
        output,
        90,
        receive,
        None,
    )
    wall = time.monotonic() - start
    if len({row["pid"] for row in receipts}) != 1 or len(receipts) != len(entries):
        raise ValueError("The preview comparison did not reuse one Blender process.")
    for row, entry, timing in zip(receipts, entries, timings, strict=True):
        folder = output / entry["index"]
        if entry["index"] != row["index"]:
            raise ValueError("The warm preview delivered a different sample order.")
        packet = Path(entry["packet"])
        project = Path(entry["project"])
        if _sha256(project) != entry["provenance"]["project_sha256"]:
            raise ValueError("A prepared project changed during the comparison.")
        warm = _read_result(folder, recipe) | entry["provenance"]
        checked_render(
            json.loads(packet.read_bytes()),
            folder / "still.png",
            warm,
            packet_hash=_sha256(packet),
            project_hash=_sha256(project),
            executable_hash=_sha256(blender),
            size=tuple(recipe["size_px"]),
            samples=recipe["samples"],
        )
        if warm != timing["cold"] or _sha256(folder / "cold.png") != _sha256(folder / "still.png"):
            raise ValueError("Warm and cold processes produced different results.")
        timing.update(row | {"same_png_and_receipt": True, "job": row["index"], "index": timing["index"]})
    (output / "comparison.json").write_text(
        json.dumps(
            {
                "cold_total_seconds": sum(row["cold_seconds"] for row in timings),
                "warm_process_total_seconds": wall,
                "rows": timings,
            },
            indent=2,
        )
        + "\n"
    )


if __name__ == "__main__":
    if "--" in sys.argv:
        folder, worker_path = map(Path, sys.argv[sys.argv.index("--") + 1 :])
        _warm(folder, worker_path, json.loads((folder / "plan.json").read_bytes()))
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("blender", type=Path)
        parser.add_argument("prepared", type=Path)
        parser.add_argument("output", type=Path)
        args = {name: path.resolve() for name, path in vars(parser.parse_args()).items()}
        asyncio.run(compare(**args))
