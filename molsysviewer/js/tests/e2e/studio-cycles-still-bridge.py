"""Render and present one frozen Cycles still on a real MolSysViewer view."""

import argparse
import asyncio
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))

from devtools.benchmarks.cycles_cpu_worker import render_cpu_still

import molsysviewer as msv


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--serve", action="store_true")
    for name in ("session", "project", "blender", "workspace", "optix_png", "optix_receipt"):
        parser.add_argument("--" + name.replace("_", "-"), type=Path, required=True)
    args = parser.parse_args()
    cpu_image = args.workspace / "render-cpu.png"
    task = None

    def action(view, event):
        nonlocal task
        operation = event.get("cycles_fixture")
        if operation == "start":
            if task is not None:
                raise RuntimeError("The fixture owns one render")
            # The browser must apply its new camera before this real CPU
            # render finishes, including on a fast or busy receiving host.
            task = asyncio.create_task(render_cpu_still(args.blender, args.project, cpu_image, samples=96))
            return True
        if operation == "status":
            if task is None:
                raise RuntimeError("The fixture has not started Blender")
            return {"render_finished": task.done(), "receipt": task.result() if task.done() else None}
        if operation == "deliver":
            if task is None or not task.done():
                raise RuntimeError("The actual Blender render is not complete")
            view.export.show_cycles_still(cpu_image, observation=task.result())
            return True
        if operation == "deliver-optix":
            receipt = json.loads(args.optix_receipt.read_text())
            view.export.show_cycles_still(args.optix_png, observation=receipt)
            return {"receipt": receipt}
        if operation == "inspect":
            return {
                "stored_preview": any(
                    op.get("op") == "show_studio_cycles_still" for op in view._build_export_messages()
                )
            }
        return False

    fixture = Path(__file__).with_name("canvas-popup-bridge.py")
    spec = importlib.util.spec_from_file_location("studio_cycles_canvas", fixture)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.serve(msv.load_session(args.session), action, async_processing=True)


if __name__ == "__main__":
    main()
