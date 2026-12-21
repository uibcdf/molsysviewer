"""Prepare, render and verify exact samples of the HED Movie."""

import argparse
import asyncio
import fcntl
import importlib
import json
import math
import os
import sys
import time
from fractions import Fraction
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from devtools.benchmarks.rendering_181l import canonical, digest, write_json
from devtools.benchmarks.rendering_181l_blender import _mesh
from devtools.benchmarks.rendering_181l_cycles_movie import encode
from devtools.benchmarks.rendering_181l_wall_transfer import read_glb
from devtools.benchmarks.rendering_tctim_blender import _opaque_faces
from molsysviewer._private.blender_cycles_still import MOVIE_LIGHTING_PROFILE, movie_lighting
from molsysviewer._private.cycles_movie_frame import (
    BASIS,
    MOVIE_SIZE,
    RENDER_SIZE,
    SAMPLES,
    SEQUENCE_IDENTITY_REGION,
    checked_render,
    compose,
)
from molsysviewer._private.cycles_worker import render_cpu_still
from molsysviewer._pyunitwizard import puw
from molsysviewer.viewer._movie_sampling import _MovieSampling
from tests._movie_story import TIMES, make_story_view, receive_movie_story

from molsysviewer import load_session

STRUCTURES = (0, 0, 0, 1, 2, 0)


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def prepare(output, *, surface=False):
    output.mkdir()
    view, context = make_story_view()
    with view:
        if surface:
            view.movie.update_track(
                "ligand-style",
                keys=[
                    {"time_ms": 1000, "value": "molecular-surface"},
                    {"time_ms": 2500, "value": "spacefill"},
                ],
            )
            view.movie.update_track(
                "pocket",
                keys=[
                    {"time_ms": 500, "value": True},
                    {"time_ms": 1500, "value": False},
                    {"time_ms": 2000, "value": True},
                ],
            )
            view.movie.add_track(
                {
                    "tag": "ligand-opacity",
                    "target": {"domain": "region", "tag": "ligand"},
                    "property": "alpha",
                    "keys": [
                        {"time_ms": at, "value": alpha} for at, alpha in ((1000, 0.58), (2000, 0.58), (2500, 1.0))
                    ],
                }
            )
        recipe = view.movie.to_dict()
        view.save_session(output / "story.msv")
    with load_session(output / "story.msv") as reopened:
        reopened.movie.validate()
        require(reopened.movie.to_dict() == recipe, "The timeline changed on recovery.")
        origins = {}
        for name in ("molsysviewer", "molsysmt", "molsysmt._rust", "pyunitwizard"):
            source = Path(importlib.import_module(name).__file__).resolve()
            origins[name] = {"path": str(source), "sha256": digest(source)}
        sampling = _MovieSampling(reopened.movie.duration_ms, 2)
        require([sampling.time_ms(i) for i in range(sampling.count)] == TIMES, "Unexpected Movie sampling")
        with receive_movie_story(reopened, context, output, {"restored": True, "modules": origins}) as operation:
            report = asyncio.run(operation({"action": "metadata"}))
            exported = asyncio.run(reopened.movie.export_async(output / "story.html", width_px=960, height_px=680))
            require(exported["manifest"]["recipe"] == recipe, "The portable Movie changed the timeline.")
        coords = np.asarray(puw.get_value(reopened.get_coordinates(), to_unit="angstrom"), dtype="<f8")
        require(coords.shape == (3, reopened.molsys.get_n_atoms(), 3), "Unexpected coordinate inventory")
    np.save(output / "coordinates.npy", coords, allow_pickle=False)
    metadata = {
        **report,
        "sampling": sampling.record(),
        "session_sha256": digest(output / "story.msv"),
        "html_sha256": digest(output / "story.html"),
        "coordinates_sha256": digest(output / "coordinates.npy"),
        "structure_sha256": [sha256(frame.tobytes()).hexdigest() for frame in coords],
    }
    require(
        tuple(report["expected"][str(at)]["sample"]["structure_index"] for at in TIMES) == STRUCTURES,
        "The structure changes no longer match the six expected samples.",
    )
    for at, status, observed in [
        (1000, "evaluated", True),
        (1500, "evaluated", False),
        (2000, "unevaluated", False),
        (2500, "evaluated", True),
    ]:
        evidence = report["expected"][str(at)]["interaction"]
        require(
            evidence["status"] == status
            and bool(evidence["links"]) == observed
            and bool(evidence["n_observations"]) == observed,
            f"Unexpected scientific coverage or contact geometry at {at} ms.",
        )
    write_json(output / "story.json", metadata)


def sample_records(story):
    if "samples" in story:
        return story["samples"]
    records = []
    for at in TIMES:
        row = story["expected"][str(at)]
        records.append(row | {"sample": row["sample"] | {"time_ms": at}})
    return records


def resample(source, output):
    """Keep the frozen Movie and add a 24 fps plan with independently checked boundaries."""
    story = json.loads((source / "story.json").read_bytes())
    files = {"story.msv": "session_sha256", "story.html": "html_sha256", "coordinates.npy": "coordinates_sha256"}
    for name, key in files.items():
        require(digest(source / name) == story[key], f"Changed source input {name}.")
    sampling = _MovieSampling(story["sampling"]["duration_ms"], 24)
    require(sampling.count == 72, "The frozen HED Movie must be exactly three seconds.")
    times = [sampling.time_ms(i) for i in range(sampling.count)]
    with load_session(source / "story.msv") as view:
        view.movie.validate()
        require(view.movie.to_dict() == story["recipe"], "The frozen HED Movie changed on recovery.")
        with receive_movie_story(view, story["context"], output, {"restored": True}) as operation:
            report = asyncio.run(operation({"action": "metadata", "sample_times": times}))
    require(
        report["origin"]["analysis_signatures"] == story["origin"]["analysis_signatures"], "The saved analysis changed."
    )
    for index, row in enumerate(report["samples"]):
        structure, status, count = (
            (1, "evaluated", 0)
            if 36 <= index < 48
            else (2, "unevaluated", 0)
            if 48 <= index < 60
            else (0, "evaluated", 1)
        )
        sample, science = row["sample"], row["interaction"]
        require(
            (sample["time_ms"], sample["structure_index"], science["status"], science["n_observations"])
            == (times[index], structure, status, count),
            f"Unexpected scientific state at 24 fps sample {index}.",
        )
        if index % 12 == 0:
            require(row == story["expected"][str(TIMES[index // 12])], "The 24 fps plan differs at an original sample.")
    output.mkdir()
    for name in files:
        (output / name).symlink_to((source / name).resolve(strict=True))
    write_json(output / "story.json", story | {"sampling": sampling.record(), "samples": report["samples"]})


def _read_draw(story, directory, index, expected, coords):
    at, frame = (expected["sample"][key] for key in ("time_ms", "structure_index"))
    draw = json.loads((directory / "draw.json").read_bytes())
    received = draw["received"]
    require(
        draw["index"] == index
        and draw["time_ms"] == at
        and received["frame"] == frame
        and np.allclose(draw["coordinates"], coords[frame], atol=1e-5, rtol=0)
        and received["plotIndex"] == str(frame)
        and received["interaction"]["status"] == expected["interaction"]["status"]
        and received["interaction"]["count"] == expected["interaction"]["n_observations"],
        f"Unbound native draw at {at} ms.",
    )
    visibility = {(item["domain"], item["tag"]): item["visible"] for item in expected["sample"]["visibility"]}
    phase = next(row["value"] for row in expected["sample"]["appearance"] if row["tag"] == "phase")
    require(
        received["phase"] == phase
        and received["labelVisible"] == visibility["annotation", "ligand-label"]
        and received["measurementVisible"] == visibility["measurement", "candidate-distance"],
        f"A native annotation changed at {at} ms.",
    )
    scene, overlay = directory / "scene.glb", directory / "overlay.png"
    require(
        digest(scene) == draw["geometry_sha256"] and digest(overlay) == draw["overlay_sha256"], "Changed draw data."
    )
    require(
        {row["tag"] for row in draw["overlay"]["layers"]} == {"colour-legend", "candidate-distance"},
        "The legend or trajectory plot was not captured.",
    )
    context = story["context"]
    hydrogen, acceptor = coords[frame, [context["hydrogen"], context["acceptor"]]]
    require(
        abs(np.linalg.norm(hydrogen - acceptor) / 10 - expected["measurement_nm"]) < 1e-7,
        "The stored measurement differs from the bound coordinates.",
    )
    owners = {"protein"}
    owners.update(tag for tag in ("pocket", "ligand") if visibility["region", tag])
    if visibility["interaction", "contacts"] and expected["interaction"]["links"]:
        owners.add("contacts")
    require({record["owner"] for record in draw["owners"]} == owners, f"Unexpected geometry at {at} ms.")
    return draw, scene, overlay


def _sample_lighting(sample):
    return next(
        row["value"] for row in sample["appearance"] if (row["domain"], row["property"]) == ("scene", "lighting")
    )


def _meshes(draw, scene, atoms, ligand_alpha):
    model, buffer = read_glb(scene)
    require(len(model["nodes"]) == draw["nodeCount"], "The native GLB geometry inventory changed.")
    rows, arrays, ligand = [], {}, []
    for group in draw["owners"]:
        owner = group["owner"]
        for index in range(group["first"], group["first"] + group["count"]):
            positions, normals, faces, colors = _mesh(model, buffer, index, draw["center"])
            require(
                len(rows) == index
                and len(positions) == len(normals) == len(colors)
                and np.isfinite(positions).all()
                and np.isfinite(normals).all()
                and faces.max() < len(positions),
                "Invalid ordered native mesh.",
            )
            alpha = 1.0
            # The contact mesh is uniformly translucent. Molecular ownership
            # uses the same binary face mask as the prepared TcTIM cartoon.
            if owner == "contacts":
                require((colors[:, 3] == colors[0, 3]).all() and colors[0, 3] > 0, "Unexpected contact alpha.")
                alpha = int(colors[0, 3]) / 255
            else:
                if owner == "ligand" and ligand_alpha is not None:
                    alpha = ligand_alpha
                    native_alpha = math.floor(alpha * 255 + 0.5)
                    require(
                        native_alpha > 0 and np.isin(colors[:, 3], (0, native_alpha)).all(),
                        "Unexpected native ligand opacity or ownership mask.",
                    )
                    colors = colors.copy()
                    colors[:, 3] = np.where(colors[:, 3] > 0, 255, 0)
                positions, normals, faces, colors = _opaque_faces(positions, normals, faces, colors)
            if owner == "ligand":
                ligand.append(positions)
            for key, value in zip(
                ("positions", "normals", "faces", "colors"), (positions, normals, faces, colors), strict=True
            ):
                arrays[f"{index}_{key}"] = value
            rows.append({"index": index, "owner": owner, "alpha": alpha, "triangles": len(faces)})
    require(len(rows) == len(model["nodes"]), "Some native meshes have no scene owner.")
    if not ligand:
        return rows, arrays, None
    sites = np.concatenate(ligand)
    bounds = np.stack([sites.min(axis=0), sites.max(axis=0)])
    expected = np.stack([atoms.min(axis=0), atoms.max(axis=0)])
    require(np.max(np.abs(bounds - expected)) < 3, "The native HED mesh does not follow the bound atoms.")
    return rows, arrays, bounds


def transfer(source, native, output, *, follow_movie_lighting=False):
    """Freeze checked native draws before creating any Blender job."""
    story = json.loads((source / "story.json").read_bytes())
    require(digest(source / "coordinates.npy") == story["coordinates_sha256"], "Changed scientific coordinates.")
    require(digest(source / "story.msv") == story["session_sha256"], "Changed source Movie.")
    coords = np.load(source / "coordinates.npy", allow_pickle=False)
    output.mkdir()
    bounds_by_time, mesh_cache = {}, {}
    for index, info in enumerate(sample_records(story)):
        key = f"{index:02d}"
        draw, geometry, overlay = _read_draw(story, native / key, index, info, coords)
        at, frame = (info["sample"][key] for key in ("time_ms", "structure_index"))
        ligand_alpha = next(
            (
                row["value"]
                for row in info["sample"]["appearance"]
                if (row["domain"], row["tag"], row["property"]) == ("region", "ligand", "alpha")
            ),
            None,
        )
        if ligand_alpha is not None:
            require(
                math.isclose(draw["received"]["ligand"]["alpha"], ligand_alpha, abs_tol=1e-7, rel_tol=0),
                f"The native ligand opacity differs from Movie at {at:g} ms.",
            )
        ligand_atoms = story["context"]["ligand"]
        dst = output / key
        dst.mkdir()
        buffers = dst / "geometry.npz"
        signature = (
            draw["geometry_sha256"],
            frame,
            ligand_alpha,
            canonical([draw[key] for key in ("center", "owners", "nodeCount")]),
        )
        if signature in mesh_cache:
            rows, reference, bounds = mesh_cache[signature]
            os.link(reference, buffers)
        else:
            rows, arrays, bounds = _meshes(draw, geometry, coords[frame, ligand_atoms], ligand_alpha)
            np.savez(buffers, **arrays)
            mesh_cache[signature] = rows, buffers, bounds
        if bounds is not None:
            bounds_by_time[at] = bounds
        (dst / "overlay.png").write_bytes(overlay.read_bytes())
        camera = {key: draw["received"]["camera"][key] for key in ("position", "target", "up", "mode", "fov")}
        require(camera["mode"] == "perspective" and 0 < camera["fov"] < math.pi, "Unsupported Movie camera.")
        coverage = info["interaction"]
        packet = {
            "format": "molsysviewer.hed-blender-movie@1",
            "scene": {
                "camera": camera,
                "size_px": list(RENDER_SIZE),
                "source": {
                    "pdb_id": "181L",
                    "frame": frame,
                    "source_frame": 0,
                    "session_sha256": story["session_sha256"],
                },
            },
            "movie_sample": {
                "index": index,
                "time_ms": at,
                "structure": frame,
                "coordinates_sha256": story["structure_sha256"][frame],
                "coverage": coverage["status"],
                "count": coverage["n_observations"],
                "links": coverage["links"],
                "phase": draw["received"]["phase"],
                "show_contacts": draw["received"]["interaction"]["visible"],
                "plot_cursor": int(draw["received"]["plotIndex"]),
                "measurement_angstrom": draw["received"]["measurementAngstrom"]
                if draw["received"]["measurementVisible"]
                else None,
                "ligand_label_xyz": coords[frame, ligand_atoms[0]].tolist()
                if draw["received"]["labelVisible"]
                else None,
                "ligand_representation": draw["received"]["ligand"]["representation"],
            }
            | ({"sequence_frames": len(story["samples"])} if "samples" in story else {}),
            "origin_angstrom": draw["center"],
            "angstrom_per_unit": 10.0,
            "world_from_source": BASIS.tolist(),
            "geometry_sha256": digest(buffers),
            "native_sha256": draw["geometry_sha256"],
            "meshes": rows,
            "overlay_sha256": draw["overlay_sha256"],
            "layers": draw["overlay"]["layers"],
        }
        if follow_movie_lighting:
            light = _sample_lighting(info["sample"])
            received = draw["received"]["lighting"]
            movie_lighting(light)
            require(
                set(received) == set(light)
                and all(math.isclose(received[key], value, abs_tol=1e-7, rel_tol=0) for key, value in light.items()),
                f"The native lighting differs from the Movie at {at:g} ms.",
            )
            packet["movie_sample"]["lighting"] = light
        if ligand_alpha is not None:
            packet["movie_sample"]["ligand_alpha"] = ligand_alpha
        (dst / "packet.json").write_bytes(canonical(packet))
    require(
        np.allclose(bounds_by_time[1500] - bounds_by_time[1000], [100, 0, 0], atol=2e-5, rtol=0)
        and np.array_equal(bounds_by_time[1000], bounds_by_time[2000]),
        "HED did not move by 100 Å and return to the identical supplied geometry.",
    )


async def render(source, prepared, blender, output, stop_after, jobs):
    start = time.monotonic()
    story = json.loads((source / "story.json").read_bytes())
    rate = story["sampling"]["fps"]
    sampling = _MovieSampling(story["sampling"]["duration_ms"], Fraction(rate["numerator"], rate["denominator"]))
    require(sampling.record() == story["sampling"], "Changed Movie sampling.")
    require(stop_after is None or 0 < stop_after < sampling.count, "Choose a stop before the final sample.")
    output.mkdir(exist_ok=True)
    directory = os.open(output, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fcntl.flock(directory, fcntl.LOCK_EX | fcntl.LOCK_NB)
        await render_locked(prepared, blender, output, start, story, sampling, stop_after, jobs)
    finally:
        os.close(directory)


async def verified_film(folder, blender, executable_hash, index, output, *, samples=SAMPLES, denoise=False):
    packet_path, project = folder / "packet.json", folder / "scene.blend"
    packet = json.loads(packet_path.read_bytes())
    producer = {
        "packet_hash": digest(packet_path),
        "project_hash": digest(project),
        "executable_hash": executable_hash,
        "samples": samples,
        "denoise": denoise,
    }
    raw, receipt = (output / f"{index:02d}{suffix}" for suffix in (".rgba.png", ".render.json"))
    started = time.monotonic()
    if raw.exists() and receipt.exists():
        observation = json.loads(receipt.read_bytes())
        checked_render(packet, raw, observation, **producer)
        status = "reused"
    else:
        with TemporaryDirectory(dir=output, prefix=".frame-") as scratch:
            stage = Path(scratch) / "frame.png"
            observation = await render_cpu_still(
                blender,
                project,
                stage,
                width=RENDER_SIZE[0],
                height=RENDER_SIZE[1],
                samples=samples,
                denoise=denoise,
                threads=4,
                project_sha256=producer["project_hash"],
            )
            checked_render(packet, stage, observation, **producer)
            staged_receipt = Path(scratch) / "frame.json"
            write_json(staged_receipt, observation)
            os.replace(stage, raw)
            os.replace(staged_receipt, receipt)
        status = "rendered"
    return packet, raw, observation, {"index": index, "status": status, "seconds": time.monotonic() - started}


async def render_locked(prepared, blender, output, start, story, sampling, stop_after, jobs):
    images, ledger, frame_records = [], [], []
    executable_hash = digest(blender)
    records = sample_records(story)
    require(len(records) == sampling.count, "The sample plan has a different frame count.")
    animated = "lighting" in json.loads((prepared / "00/packet.json").read_bytes())["movie_sample"]

    async def compose_frame(index):
        folder = prepared / f"{index:02d}"
        packet = json.loads((folder / "packet.json").read_bytes())
        expected = records[index]["sample"]
        require(
            packet["format"] == "molsysviewer.hed-blender-movie@1"
            and packet["movie_sample"]["index"] == index
            and packet["movie_sample"]["time_ms"] == expected["time_ms"] == sampling.time_ms(index)
            and packet["movie_sample"]["structure"] == expected["structure_index"]
            and ("lighting" in packet["movie_sample"]) == animated
            and (not animated or packet["movie_sample"]["lighting"] == _sample_lighting(expected))
            and packet["scene"]["source"]["session_sha256"] == story["session_sha256"],
            "Prepared sample differs from the authoritative Movie plan.",
        )
        verified, raw, observation, event = await verified_film(folder, blender, executable_hash, index, output)
        require(verified == packet, "The prepared sample changed during rendering.")
        image = output / f"{index:02d}.png"
        controls = compose(folder / "overlay.png", packet, raw, observation, image)
        return (
            image,
            event,
            {
                "sample": packet["movie_sample"],
                "labels": controls,
                "film_sha256": observation["png_sha256"],
                "png_sha256": digest(image),
                "overlay_sha256": packet["overlay_sha256"],
            },
        )

    limit = stop_after or sampling.count
    for first in range(0, limit, jobs):
        async with asyncio.TaskGroup() as group:
            batch = [group.create_task(compose_frame(i)) for i in range(first, min(first + jobs, limit))]
        for task in batch:
            image, event, record = task.result()
            images.append(image)
            ledger.append(event)
            frame_records.append(record)
        if sampling.count == 72 and len(images) % 12 == 0:
            print(f"Verified {len(images)}/{sampling.count} Cycles films", file=sys.stderr, flush=True)
    if stop_after is not None:
        print(json.dumps({"outcome": "paused", "frames": ledger, "seconds": time.monotonic() - start}))
        return
    plan = {
        "schema": "molsysviewer.benchmark.hed.cycles-movie@1",
        "sampling": story["sampling"],
        "source": story["context"]["source"],
        "source_session_sha256": story["session_sha256"],
        "movie": story["recipe"],
        "composition": {
            "resolution": list(MOVIE_SIZE),
            "native_overlay": "trajectory plot and legend",
            "annotations": "scientific text and projected HED anchor",
            "cycles_lighting": MOVIE_LIGHTING_PROFILE if animated else "fixed preview rig",
        },
        "analyses": story["origin"]["analysis_signatures"],
        "frames": frame_records,
    }
    identity = None
    if "samples" in story:
        plan["rendering"] = {"device": "CPU", "samples": SAMPLES, "denoise": False, "motion_blur": False}
        identity = SEQUENCE_IDENTITY_REGION
    await encode(
        output,
        plan,
        sampling,
        images,
        frame_records,
        size=MOVIE_SIZE,
        filename="HED-cycles.mp4",
        identity_region=identity,
    )
    print(json.dumps({"outcome": "passed", "frames": ledger, "seconds": time.monotonic() - start}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    author = commands.add_parser("prepare")
    author.add_argument("output", type=Path)
    author.add_argument("--surface", action="store_true")
    resampling = commands.add_parser("resample")
    resampling.add_argument("source", type=Path)
    resampling.add_argument("output", type=Path)
    meshes = commands.add_parser("transfer")
    for name in ("source", "native", "output"):
        meshes.add_argument(name, type=Path)
    meshes.add_argument("--follow-movie-lighting", action="store_true")
    cinema = commands.add_parser("render")
    for name in ("source", "prepared", "blender", "output"):
        cinema.add_argument(name, type=Path)
    cinema.add_argument("--stop-after", type=int)
    cinema.add_argument("--jobs", type=int, choices=(1, 2), default=1)
    args = parser.parse_args()
    if args.action == "prepare":
        prepare(args.output, surface=args.surface)
    elif args.action == "resample":
        resample(args.source, args.output)
    elif args.action == "transfer":
        transfer(args.source, args.native, args.output, follow_movie_lighting=args.follow_movie_lighting)
    else:
        asyncio.run(
            render(
                args.source, args.prepared, args.blender.resolve(strict=True), args.output, args.stop_after, args.jobs
            )
        )
