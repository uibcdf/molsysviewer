"""Generate an editable Cycles still from a user-selected structural MSV."""

import argparse
import asyncio
import json
import math
import os
import tempfile
from pathlib import Path
from subprocess import CalledProcessError

from molsysviewer._private.cycles_worker import _run, _sha256, render_still

from molsysviewer import load_session

ROOT = Path(__file__).resolve().parents[2]
CAPTURE = ROOT / "molsysviewer/js/tests/perf/frozen-blender-scene.mjs"
IMPORT = ROOT / "molsysviewer/_private/blender_frozen_scene.py"


def freeze(session, work):
    """Export through the ordinary HTML route without modifying the source MSV."""
    before = _sha256(session)
    with load_session(session) as view:
        state = view.export_state()
        camera_state = state.get("view", {})
        unsupported = [
            key
            for key in (
                "annotations",
                "measurements",
                "legend",
                "trajectory_plots",
                "shapes",
                "interactions",
                "box_display",
                "figure",
                "focus",
            )
            if state.get(key)
        ]
        if unsupported:
            raise ValueError(f"This structural still cannot transfer {', '.join(unsupported)}.")
        if view.molsys is None or camera_state.get("trajectory_comparison") or camera_state["playback"]["playing"]:
            raise ValueError("Choose a molecular scene with one canvas and a paused structure.")
        if any(region.get("mode") == "dynamic" for region in state["regions"]):
            raise ValueError("Choose a scene with static regions.")
        sections = [
            {
                "tag": row["tag"],
                "point_angstrom": [10 * value for value in row["point"]],
                "normal": row["normal"],
                "invert": row.get("invert", False),
            }
            for row in state["sections"]
            if not row.get("hidden", False)
        ]
        source = {
            "format": "molsysviewer.frozen-structural-still@1",
            "session_sha256": before,
            "runtime_sha256": view.widget._viewer_js_digest,
            "atom_count": view.molsys.topology.n_atoms,
            "structure_index": camera_state["structure_index"],
            "saved_camera": camera_state.get("camera"),
            "selection": state["active_selection"],
            "sections": sections,
            "angstrom_per_blender_unit": 1,
        }
        view.export.html(
            str(work / "scene.html"), include_controls=False, include_popout=False, background="transparent"
        )
    if _sha256(session) != before:
        raise ValueError("The source session changed during export.")
    (work / "source.json").write_text(json.dumps(source, allow_nan=False), encoding="utf-8")
    return source


async def render(session, output, *, node, blender, samples):
    # Stage the complete deliverable on the destination filesystem. Keep the
    # browser bootstrap and Blender profiles out of the published directory.
    if os.path.lexists(output):
        raise FileExistsError(output)
    with tempfile.TemporaryDirectory(prefix=".msv-frozen-still-", dir=output.parent) as scratch:
        work = Path(scratch)
        result = work / "result"
        result.mkdir()
        source = freeze(session, work)
        # Chrome puts a Unix socket below TMPDIR. Keep its profile separate
        # from the potentially deep path used for atomic result publication.
        with tempfile.TemporaryDirectory(prefix="msv-gl-") as browser_work:
            await _run([str(node), str(CAPTURE), str(work)], Path(browser_work), 90, None, None)
        native = json.loads((work / "native.json").read_text(encoding="utf-8"))
        camera = native["camera"]
        saved = source["saved_camera"]
        if saved is not None:
            vectors = ("position", "target", "up")
            actual = [value for key in vectors for value in camera[key]] + [camera["fov"]]
            expected = [value for key in vectors for value in saved[key]] + [saved["fov"]]
            if saved["mode"] != camera["mode"] or any(
                not math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-8) for a, b in zip(actual, expected, strict=True)
            ):
                raise ValueError("The exported canvas did not reproduce the saved camera.")
        packet = {
            **source,
            **native,
            "geometry_sha256": _sha256(work / "structure.glb"),
            "producer": {
                "capture_sha256": _sha256(CAPTURE),
                "capture_source_sha256": _sha256(CAPTURE.with_suffix(".ts")),
                "import_sha256": _sha256(IMPORT),
            },
        }
        (work / "packet.json").write_text(json.dumps(packet, allow_nan=False), encoding="utf-8")
        project = result / "scene.blend"
        await _run(
            [
                str(blender),
                "--background",
                "--factory-startup",
                "--disable-autoexec",
                "--threads",
                "2",
                "--python-exit-code",
                "1",
                "--python",
                str(IMPORT),
                "--",
                str(work / "packet.json"),
                str(project),
            ],
            work,
            90,
            None,
            None,
        )
        # Render in a second process. The saved project has no external assets.
        width, height = native["size_px"]
        observation = await render_still(
            blender,
            project,
            result / "still.png",
            width=width,
            height=height,
            samples=samples,
        )
        (result / "render.json").write_text(
            json.dumps({"scene": packet, "render": observation}, indent=2, allow_nan=False) + "\n",
            encoding="utf-8",
        )
        result.rename(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("session", type=Path)
    parser.add_argument("output", type=Path, help="A fresh output directory")
    parser.add_argument("--blender", type=Path, required=True)
    parser.add_argument("--node", type=Path, required=True)
    parser.add_argument("--samples", type=int, default=16)
    args = parser.parse_args()
    try:
        asyncio.run(
            render(
                args.session.resolve(strict=True),
                args.output.absolute(),
                node=args.node.resolve(strict=True),
                blender=args.blender.resolve(strict=True),
                samples=args.samples,
            )
        )
    except CalledProcessError as error:
        parser.exit(1, f"{error}\n{error.stderr}\n")


if __name__ == "__main__":
    main()
