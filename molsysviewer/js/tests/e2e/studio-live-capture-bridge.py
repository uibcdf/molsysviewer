"""One real Studio authority, with its connector loop alive between requests."""

import hashlib
import importlib.util
import json
import sys
import threading
import zipfile
from pathlib import Path

import molsysmt as msm
import numpy as np

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))

from molsysviewer._private import scale_budget

import molsysviewer as msv
from molsysviewer import FigureSpec

_readers_free = threading.Event()


def inspect_artifact(view, event):
    if "busy_readers" in event:
        # Occupy both real slots until the browser cancels a queued request.
        # A bounded wait also releases them if the browser disconnects.
        from molsysviewer.viewer._opening import _READERS

        if event["busy_readers"]:
            _readers_free.clear()
            for _ in range(2):
                _READERS.submit(_readers_free.wait, 45)
        else:
            _readers_free.set()
        return True
    if event.get("style_wall"):
        from devtools.benchmarks.rendering_181l import scene_identity

        scene = scene_identity(view)
        payload = next(m for m in view._build_export_messages() if m["op"] == "load_molsys_payload")
        return {
            "wall": {
                "section": scene["sections"][0],
                "tag": scene["provider_tag"],
                "mouths": scene["mouths"],
                "legend": view.export_state()["legend"]["items"],
                "messages": [payload],
            }
        }
    if "studio_navigation" in event:
        if event["studio_navigation"] == "reset":
            view.camera.reset()
        elif event["studio_navigation"] == "zoom":
            view.camera.zoom(selection=[0, 1, 2], duration="0 ms")
        else:
            raise ValueError("Unknown Studio navigation fixture action")
        return True
    if event.get("studio_inspect"):
        return {"authority_state": view.export_state()}
    if "studio_artifact" not in event:
        return False
    path = Path(event["studio_artifact"])
    if event.get("file_kind") == "session":
        with zipfile.ZipFile(path) as archive:
            return {
                "saved_state": json.loads(archive.read("state.json")),
                "session_manifest": json.loads(archive.read("manifest.json")),
                "session_members": archive.namelist(),
            }
    return {"saved_state": json.loads(path.read_text())}


def replay_style_copy(view, path):
    """Execute only matching library-generated code on the original 181L scene."""
    from devtools.benchmarks.rendering_181l import publication_identity
    from molsysviewer.viewer.panel_actions.viewport import copy_figure_python

    expected = publication_identity(view)
    receipt = json.loads(path.read_text())
    (camera,) = (record["camera"] for record in receipt["records"] if record["name"] == "after export")
    assert camera == {**camera, **expected["camera"]}
    with msv.load_session(path.with_name("work.msv")) as work:
        assert work.get_camera_snapshot() == camera
        # Recover the same key order as the live reply after canonical MSV serialization.
        work.set_camera_snapshot(camera)
        representation = work._whole_summary_record()["representation_python"]
        recipe = copy_figure_python(work, {})
        assert (representation, recipe) == (receipt["representation"], receipt["recipe"])
        exec(representation, {"view": view})  # noqa: S102
        exec(recipe, {"view": view})  # noqa: S102
        assert view.export_state() == work.export_state()


def main():
    if "--style-181l" in sys.argv:
        from devtools.benchmarks.rendering_181l import (
            REFERENCE_ATOMS,
            REFERENCE_XYZ,
            atom_table_digest,
            coordinate_digest,
        )

        path = Path(sys.argv[sys.argv.index("--style-181l") + 1])
        view = msv.load_session(path)
        assert atom_table_digest(view) == REFERENCE_ATOMS and coordinate_digest(view) == REFERENCE_XYZ
        if "--style-copy" in sys.argv:
            replay_style_copy(view, Path(sys.argv[sys.argv.index("--style-copy") + 1]))
        return serve(view)
    if "--exercise-session-size-advisory" in sys.argv:
        scale_budget.DEFAULT_SESSION_COORDINATE_BUDGET_BYTES = 4096
    if "--lighting-181l" in sys.argv:
        path = Path(sys.argv[sys.argv.index("--lighting-181l") + 1])
        assert hashlib.sha256(path.read_bytes()).hexdigest() == (
            "a71c1027ed1ff74b605f159ab36266c2ef1cf282510b3e231652f2a99e78e512"
        )
        view = msv.load_session(path)
        view.set_figure_spec(FigureSpec(scale=1, background="current"))
        return serve(view)
    source = msv.demo["pentalanine"]
    try:
        view = msv.new_view(source.molsys, structure_indices=[0, 8, 3], controls_mode="compact")
    finally:
        source.close()
    if "--studio-replay" in sys.argv:
        view.interactions.hbonds.get_buch_hbonds(
            name="live-review", structure_indices="all", distance_threshold="0.4 nm"
        )
        view.interactions.add("live-review", tag="live-hbonds", structure_indices=[2, 0])
        view.set_figure_spec(FigureSpec(scale=1.5, background="white"))
        camera = {"position": [10, 20, 30], "target": [1, 2, 3], "up": [0, 1, 0]}
        view.movie.set_baseline(1500, camera=camera)
        view.movie.add_track(
            {
                "tag": "sweep",
                "target": {"domain": "structure"},
                "property": "index",
                "keys": [{"time_ms": 800, "value": 2}],
            }
        )
        with msv.demo["dialanine"] as reference:
            view.set_structure_comparison(
                reference.molsys, label="O'Brien", reference_atom_pairs=[[4, 0], [0, 3]], reference_camera=camera
            )
        return serve(view)
    cells = np.array([np.diag([length, length + 1, length + 2]) for length in [3.0, 4.0, 5.0]])
    msm.set(view.molsys, box=msv.pyunitwizard.quantity(cells, "nm"))
    view.apply_system_edit(view.molsys, skip_digestion=True)
    view.show_box(color="red", width=msv.pyunitwizard.quantity(0.125, "nm"), alpha=0.7)
    view.whole.set_representation("ball-and-stick")
    view.set_figure_spec(FigureSpec(scale=1.5, background="white"))
    view.annotations.add("Saved live canvas", position="[1, 2, 3] nm", tag="live-note")
    view.interactions.hbonds.get_buch_hbonds(name="live-review", structure_indices="all", distance_threshold="0.4 nm")
    view.interactions.add("live-review", tag="live-hbonds")
    serve(view)


def serve(view):
    module_path = Path(__file__).with_name("canvas-popup-bridge.py")
    spec = importlib.util.spec_from_file_location("studio_canvas_fixture", module_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.serve(view, inspect_artifact, async_processing=True)


if __name__ == "__main__":
    main()
