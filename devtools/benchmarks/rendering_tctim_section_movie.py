"""Render the edited, saved TcTIM Movie with two independent structural sections."""

import argparse
import asyncio
import json
from pathlib import Path

import numpy as np
from devtools.benchmarks.rendering_181l import digest, write_json
from devtools.benchmarks.rendering_181l_cycles_figure import _checked
from molsysviewer._private.cycles_movie_frame import camera_world
from molsysviewer._private.cycles_worker import WORKER, render_cpu_still

from molsysviewer import load_session

TIMES = (0, 400, 800, 1200, 1600, 2000)
SIZE = (640, 480)
PLANES = (
    ("interface-x", 0, -4, 4, 0, 800, False),
    ("interface-y", 1, 4, -4, 800, 2000, True),
)


def point_nm(center, axis, offset):
    point = center.copy()
    point[axis] += offset
    return [coordinate / 10 for coordinate in point]


def author_movie(source, work, center, camera):
    with load_session(source) as view:
        state = view.export_state()
        assert not state["sections"]
        saved_camera = state["view"]["camera"]
        assert saved_camera["mode"] == camera["mode"] == "perspective"
        assert all(saved_camera[key] == camera[key] for key in ("position", "target", "up"))
        for tag, axis, start, _, _, _, invert in PLANES:
            normal = [int(i == axis) for i in range(3)]
            view.scene.add_section(point_nm(center, axis, start), normal, invert=invert, tag=tag).disable_drag()
        view.movie.set_baseline(2400, camera=camera)
        for tag, axis, start, stop, begin, end, _ in PLANES:
            keys = [{"time_ms": begin, "value": point_nm(center, axis, start)}]
            view.movie.add_track(
                {"tag": tag, "target": {"domain": "section", "tag": tag}, "property": "point", "keys": keys}
            )
            view.movie.update_track(tag, keys=[*keys, {"time_ms": end, "value": point_nm(center, axis, stop)}])
        recipe = view.movie.to_dict()
        view.save_session(work / "movie.msv")
    return recipe


def movie_samples(view, center):
    assert view.molsys.get_n_atoms() == 3983
    frames = []
    baseline = view.movie.to_dict()["baseline"]["scene"]["sections"]
    for index, at in enumerate(TIMES):
        sample = view.movie.evaluate(at)
        assert sample["time_ms"] == at and sample["structure_index"] == 0
        appearance = {
            row["tag"]: row["value"]
            for row in sample["appearance"]
            if row["domain"] == "section" and row["property"] == "point"
        }
        assert tuple(appearance) == tuple(row[0] for row in PLANES)
        sections = []
        for record, (tag, axis, start, stop, begin, end, invert) in zip(baseline, PLANES, strict=True):
            assert record["tag"] == tag and record.get("invert", False) == invert
            assert record["normal"] == [int(i == axis) for i in range(3)] and not record.get("hidden", False)
            position = np.multiply(appearance[tag], 10)
            expected = center.copy()
            expected[axis] += np.interp(at, [begin, end], [start, stop])
            np.testing.assert_allclose(position, expected, rtol=0, atol=1e-12)
            sections.append(
                {
                    "tag": tag,
                    "point_angstrom": position.tolist(),
                    "normal": record["normal"],
                    "invert": invert,
                    "hidden": False,
                }
            )
        frames.append({"index": index, "time_ms": at, "live_sections": sections})
    return frames


async def run(data, blender, work):
    study = _checked(data, "2026-12-20-tctim-blender", "./receiver/1TCD.blend", "./packet/input.json")
    source = _checked(data, "2026-12-18-tctim-scalar-egl", "distances.msv") / "distances.msv"
    project = study / "receiver/1TCD.blend"
    packet = json.loads((study / "packet/input.json").read_bytes())
    center = packet["origin_angstrom"]
    camera = {key: packet["scene"]["camera"][key] for key in ("position", "target", "up", "mode", "fov")}
    sites = sorted([row["atom"], row["color"]] for row in packet["science"]["sites"])
    assert len(sites) == 68 and len(packet["science"]["contacts"]) == 103
    work.mkdir()
    recipe = author_movie(source, work, center, camera)
    with load_session(work / "movie.msv") as view:
        view.movie.validate()
        assert view.movie.to_dict() == recipe
        frames = movie_samples(view, center)
        await view.movie.export_async(work / "movie.html", width_px=960, height_px=680)
    inputs = {"project_sha256": digest(project), "source_session_sha256": digest(source)}
    provenance = {
        **inputs,
        "movie_msv_sha256": digest(work / "movie.msv"),
        "executable_sha256": digest(blender),
        "worker_sha256": digest(WORKER),
    }
    write_json(work / "plan.json", {"atoms": 3983, "camera": camera, "frames": frames, "source": provenance})
    expected_pose = camera_world(camera, center, packet["angstrom_per_unit"])
    counts = []
    for frame in frames:
        image = work / f"{frame['index']:02}.png"
        receipt = await render_cpu_still(
            blender,
            project,
            image,
            width=SIZE[0],
            height=SIZE[1],
            samples=16,
            seed=103,
            threads=3,
            live_camera=camera,
            live_sections=frame["live_sections"],
            **inputs,
        )
        assert receipt["live_sections"] == frame["live_sections"] and receipt["png_sha256"] == digest(image)
        np.testing.assert_allclose(receipt["camera_world"], expected_pose, rtol=0, atol=2e-6)
        geometry = receipt["section_geometry"]
        assert geometry["scalar_sites"] == sites
        assert all(len(margins) == 2 and max(margins) <= 2e-4 for _, _, margins in geometry["structure"])
        counts.append(sum(faces for _, faces, _ in geometry["structure"]))
        write_json(image.with_suffix(".json"), receipt)
    assert all(left < right for left, right in zip(counts, counts[1:])), counts
    write_json(work / "result.json", {"structure_faces": counts, "scalar_sites": len(sites), "frames": len(frames)})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("data", "blender", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    asyncio.run(run(args.data, args.blender.resolve(strict=True), args.output))
