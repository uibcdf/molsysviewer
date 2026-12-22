"""Render three saved HP35 Movie samples from qualified native cartoon meshes."""

import argparse
import asyncio
import json
import math
import os
import subprocess
import time
from pathlib import Path

import numpy as np
from devtools.benchmarks.rendering_181l import digest, write_json
from devtools.benchmarks.rendering_181l_blender import BASIS, _mesh
from devtools.benchmarks.rendering_181l_wall_transfer import clipped_area, read_glb
from molsysviewer._private.cycles_movie_frame import camera_world
from molsysviewer._private.cycles_worker import WORKER, render_cpu_still
from PIL import Image

BLENDER_SHA256 = "ea081285213e5e608131885fb35d2c5dbf986e7b1ed51c463f466639045a1355"
BUILDER = Path(__file__).with_name("blender_hp35_cartoon.py").resolve()


def prepare(folder, source, sample, reference):
    native, camera = sample["native"], sample["geometry"]["camera"]
    assert camera["mode"] == "perspective"
    assert native["frame"] == reference["frame"] == reference["ready_frame"]
    assert native["selection"] == reference["selection"]
    np.testing.assert_array_equal(native["coordinates"], reference["coordinates"])
    for current, expected in zip(native["planes"], reference["planes"], strict=True):
        assert current["count"] == expected["count"] == 1
        assert current["type"] == expected["type"] == 1
        assert not current["invert"] and not expected["invert"]
        np.testing.assert_allclose(current["position"], expected["position"], rtol=0, atol=2e-5)
        np.testing.assert_allclose(current["normal"], expected["normal"], rtol=0, atol=2e-6)
    plane = native["planes"][0]
    asset = source / sample["file"]
    assert digest(asset) == sample["geometry_sha256"]
    model, buffer = read_glb(asset)
    assert len(model["nodes"]) == sum(row["instances"] for row in sample["geometry"]["objects"]) == 24
    assert model["scenes"] == [{"nodes": list(range(24))}]
    arrays, records = {}, []
    for index in range(24):
        xyz, normals, faces, colors = _mesh(model, buffer, index, [0, 0, 0])
        assert len(xyz) == len(normals) == len(colors) and faces.max() < len(xyz)
        assert np.isfinite(xyz).all() and np.isfinite(normals).all()
        for field, array in zip(
            ("positions", "normals", "faces", "colors"), (xyz, normals, faces, colors), strict=True
        ):
            arrays[f"{index}_{field}"] = array
        independent = clipped_area(
            xyz,
            faces,
            [
                {
                    "point": plane["position"],
                    "normal": plane["normal"],
                    "retained_side": "negative",
                }
            ],
        )
        records.append(
            {
                "index": index,
                "vertices": len(xyz),
                "triangles": len(faces),
                "expected_area_angstrom2": independent["area_angstrom2"],
            }
        )
    geometry = folder / "geometry.npz"
    np.savez(geometry, **arrays)
    packet = {
        "format": "molsysviewer.hp35-section-cycles-probe@1",
        "time_ms": sample["time_ms"],
        "structure_index": native["frame"],
        "camera": camera,
        "size_px": sample["geometry"]["size_px"],
        "plane": {"point_angstrom": plane["position"], "normal": plane["normal"], "retained_side": "negative"},
        "world_from_source": BASIS.tolist(),
        "origin_angstrom": camera["target"],
        "angstrom_per_unit": 10.0,
        "meshes": records,
        "geometry_sha256": digest(geometry),
        "glb_sha256": sample["geometry_sha256"],
    }
    write_json(folder / "scene.json", packet)
    return packet


async def run(native, movie, blender, output):
    executable = blender.resolve(strict=True)
    assert digest(executable) == BLENDER_SHA256
    transferred = json.loads((native / "native-cycles-inputs.json").read_text())
    video = json.loads((movie / "observations.json").read_text())
    assert video["outcome"] == "passed" and digest(movie / "hp35-section.mp4") == video["video"]["video_sha256"]
    assert [sample["time_ms"] for sample in transferred["samples"]] == [0, 3500, 6500]
    assert video["video"]["manifest"]["runtime"]["configured_bundle_sha256"] == transferred["runtime_sha256"]
    output.mkdir()
    results = []
    for sample in transferred["samples"]:
        index = sample["sample_index"]
        assert video["video"]["progress"][index]["time_ms"] == sample["time_ms"]
        folder = output / f"sample-{sample['time_ms']}"
        folder.mkdir()
        started = time.monotonic()
        packet = prepare(folder, native, sample, video["captures"][index]["native"])
        prepare_seconds = time.monotonic() - started
        started = time.monotonic()
        with (folder / "builder.log").open("w") as log:
            subprocess.run(
                [
                    str(executable),
                    "--background",
                    "--factory-startup",
                    "--disable-autoexec",
                    "--offline-mode",
                    "--threads",
                    "4",
                    "--python-exit-code",
                    "71",
                    "--python",
                    str(BUILDER),
                    "--",
                    str(folder),
                ],
                cwd=folder,
                env=os.environ | {"BLENDER_USER_RESOURCES": str(folder / "profile")},
                stdout=log,
                stderr=subprocess.STDOUT,
                check=True,
                timeout=120,
            )
        build_seconds = time.monotonic() - started
        received = json.loads((folder / "blender-geometry.json").read_text())
        assert received["time_ms"] == sample["time_ms"] and received["structure_index"] == packet["structure_index"]
        camera = camera_world(packet["camera"], packet["origin_angstrom"], packet["angstrom_per_unit"])
        np.testing.assert_allclose(received["camera_world"], camera, rtol=0, atol=2e-6)
        for actual, expected in zip(received["geometry"], packet["meshes"], strict=True):
            assert actual["index"] == expected["index"] and actual["input_vertices"] == expected["vertices"]
            assert math.isclose(
                actual["retained_area_angstrom2"], expected["expected_area_angstrom2"], abs_tol=2e-4, rel_tol=2e-5
            ), actual
        image = folder / "cycles.png"
        width, height = packet["size_px"]
        started = time.monotonic()
        still = await render_cpu_still(
            executable,
            folder / "sample.blend",
            image,
            width=width,
            height=height,
            samples=16,
            threads=4,
            timeout=180,
            executable_sha256=BLENDER_SHA256,
        )
        render_seconds = time.monotonic() - started
        np.testing.assert_allclose(still["camera_world"], camera, rtol=0, atol=2e-6)
        assert still["engine"] == "CYCLES" and still["device"] == "CPU" and still["png_sha256"] == digest(image)
        with Image.open(image) as rendered:
            assert rendered.mode == "RGBA" and rendered.size == (width, height)
            covered_pixels = int(np.count_nonzero(np.asarray(rendered.getchannel("A"))))
            assert 0 < covered_pixels < width * height
        results.append(
            {
                "time_ms": sample["time_ms"],
                "structure_index": packet["structure_index"],
                "prepare_seconds": prepare_seconds,
                "build_seconds": build_seconds,
                "render_seconds": render_seconds,
                "blender_geometry": received,
                "render": still,
                "foreground_pixels": covered_pixels,
            }
        )
    assert len({row["render"]["png_sha256"] for row in results}) == len(results)
    write_json(
        output / "cycles-observations.json",
        {
            "session_sha256": transferred["session_sha256"],
            "mp4_sha256": video["video"]["video_sha256"],
            "builder_sha256": digest(BUILDER),
            "worker_sha256": digest(WORKER),
            "samples": results,
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("native", "movie", "blender", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    asyncio.run(run(args.native.resolve(), args.movie.resolve(), args.blender, args.output.resolve()))
