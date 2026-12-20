"""Exercise the configured Studio Cycles job on the real 181L view."""

import argparse
import importlib.util
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))

import molsysviewer as msv


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--serve", action="store_true")
    for name in ("session", "project", "blender", "optix_png", "optix_receipt"):
        parser.add_argument("--" + name.replace("_", "-"), type=Path, required=True)
    args = parser.parse_args()
    view = msv.load_session(args.session)
    view.export.configure_cycles_still(
        args.project, session_path=args.session, blender_executable=args.blender, samples=96
    )

    def action(view, event):
        operation = event.get("cycles_fixture")
        if operation == "change-scene":
            view.shapes.add_sphere(center="[3, 3, 3] nm", radius="0.3 nm", tag="changed-scene")
            return True
        if operation == "deliver-optix":
            receipt = json.loads(args.optix_receipt.read_text())
            view.export.show_cycles_still(args.optix_png, observation=receipt)
            return {"receipt": receipt}
        if operation == "inspect":
            children = Path(f"/proc/self/task/{os.getpid()}/children").read_text().split()
            return {
                "children": [int(pid) for pid in children],
                "receipt": view.export.last_cycles_still_observation,
                "stored_preview": any(
                    "cycles" in op.get("op", "") for op in view._build_export_messages()
                )
            }
        return False

    fixture = Path(__file__).with_name("canvas-popup-bridge.py")
    spec = importlib.util.spec_from_file_location("studio_cycles_canvas", fixture)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.serve(view, action, async_processing=True)


if __name__ == "__main__":
    main()
