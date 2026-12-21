"""Render and independently receive a Movie of three measured pentalanine conformers."""

import argparse
import asyncio
import fcntl
import json
import os
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from devtools.benchmarks import rendering_pentalanine_cycles as conformers
from devtools.benchmarks.rendering_181l import canonical, digest, write_json
from devtools.benchmarks.rendering_181l_cycles_figure import _checked
from devtools.benchmarks.rendering_181l_cycles_movie import encode, require
from molsysviewer._private.cycles_worker import WORKER, render_cpu_still
from molsysviewer.viewer._movie_sampling import _MovieSampling
from PIL import Image, ImageDraw, ImageFont

from molsysviewer import load_session

STUDY = "2026-12-21-native-molstar-and-approved-figures"
ORDER = (0, 8, 3)
HOLD_MS = 1000
FPS = 24
FILM = (640, 480)
VIDEO = (640, 576)
FONT = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
FILENAME = "pentalanine-cycles.mp4"


def prepare(folder, output, sampling):
    source = folder / "pentalanine.msv"
    science = conformers.source(source)
    packet_path = folder / "source.json"
    packet = json.loads(packet_path.read_bytes())
    require(json.loads(canonical(science)) == packet, "The Blender packet differs from the measured MSV.")
    source_indices = {frame: index for index, frame in enumerate(science["source_structures"])}
    session = output / "movie.msv"
    with load_session(source) as view:
        view.player.go_to_structure(source_indices[ORDER[0]])
        origin = np.asarray(science["origin"])
        view.movie.set_baseline(
            float(sampling.duration * 1000),
            camera={
                "position": (origin + [7, -13, 18]).tolist(),
                "target": origin.tolist(),
                "up": [0, 0, 1],
            },
        )
        view.movie.add_track(
            {
                "tag": "measured-conformers",
                "target": {"domain": "structure"},
                "property": "index",
                "keys": [
                    {"time_ms": slot * HOLD_MS, "value": source_indices[frame]} for slot, frame in enumerate(ORDER)
                ],
            }
        )
        recipe = view.movie.to_dict()
        if not session.exists():
            view.save_session(session)
    recovered_science = conformers.source(session)
    require(
        {key: value for key, value in recovered_science.items() if key != "session_sha256"}
        == {key: value for key, value in science.items() if key != "session_sha256"},
        "The reopened Movie changed pentalanine's scientific data.",
    )
    frames = []
    with load_session(session) as reopened:
        reopened.movie.validate()
        require(reopened.movie.to_dict() == recipe, "The saved Movie recipe changed.")
        for index in range(sampling.count):
            at = sampling.time_ms(index)
            sample = reopened.movie.evaluate(at)
            local_index = sample["structure_index"]
            frame = science["source_structures"][local_index]
            require(
                frame == ORDER[int(at // HOLD_MS)], f"The recovered Movie selected a different conformer at {at:g} ms."
            )
            frames.append(
                {
                    "index": index,
                    "time_ms": at,
                    "structure_index": local_index,
                    "source_structure": frame,
                    "phi_degrees": science["phi_degrees"][local_index],
                }
            )
    return packet, digest(packet_path), recipe, frames


def compose(film, output, frame, phi, font):
    with Image.open(film) as raw:
        require(
            raw.mode == "RGBA" and raw.size == FILM and raw.getchannel("A").getbbox(), "Invalid Cycles conformer film."
        )
        image = Image.new("RGBA", VIDEO, "white")
        image.alpha_composite(raw)
    draw = ImageDraw.Draw(image)
    draw.line([(36, 480), (604, 480)], fill="#d7dce2")
    phi_label = f"{phi:.4f}".replace("-", "−")
    draw.text(
        (36, 495),
        f"Source frame {frame}    Backbone φ = {phi_label}°",
        font=ImageFont.truetype(str(font), 24),
        fill="#162639",
    )
    draw.text(
        (36, 534),
        "Ordered atom indices    14 C   16 N   18 Cα   24 C",
        font=ImageFont.truetype(str(font), 18),
        fill="#162639",
    )
    image.save(output)


async def render_conformer(blender, project, packet, packet_hash, index, output, font, plan):
    frame = packet["source_structures"][index]
    film = output / f"source-{frame}-film.png"
    composed = output / f"source-{frame}.png"
    record_path = output / f"source-{frame}-render.json"
    native_path = output / f"source-{frame}-inspect.json"
    rendering = plan["rendering"]
    project_hash = plan["project_sha256"][str(frame)]
    require(digest(project) == project_hash, "The prepared Blender project changed.")
    binding = {
        "project_sha256": project_hash,
        "executable_sha256": rendering["blender_sha256"],
        "script_sha256": rendering["worker_sha256"],
    }
    try:
        receipt = json.loads(record_path.read_bytes())
        native = json.loads(native_path.read_bytes())
        angle = conformers.verify_conformer(native, packet, index, packet_hash)
        require(
            all(receipt[key] == value for key, value in binding.items())
            and receipt["size_px"] == list(FILM)
            and receipt["samples"] == rendering["samples"]
            and receipt["engine"] == "CYCLES"
            and receipt["device"] == "CPU"
            and receipt["threads"] == 2
            and receipt["png_sha256"] == digest(film)
            and receipt["native_sha256"] == digest(native_path),
            "Saved conformer receipt differs from the prepared inputs.",
        )
        reused = True
    except (OSError, ValueError, TypeError, KeyError):
        subprocess.run(
            [
                str(blender),
                "-b",
                "--factory-startup",
                "--disable-autoexec",
                "--offline-mode",
                "-t",
                "2",
                "--python-exit-code",
                "5",
                str(project),
                "--python",
                conformers.__file__,
                "--",
                "inspect",
                str(native_path),
            ],
            check=True,
            timeout=30,
            capture_output=True,
        )
        native = json.loads(native_path.read_bytes())
        angle = conformers.verify_conformer(native, packet, index, packet_hash)
        receipt = await render_cpu_still(
            blender,
            project,
            film,
            width=FILM[0],
            height=FILM[1],
            samples=rendering["samples"],
            threads=2,
            project_sha256=project_hash,
            executable_sha256=binding["executable_sha256"],
            worker_sha256=binding["script_sha256"],
            overwrite=film.exists(),
        )
        reused = False
    require(digest(font) == plan["composition"]["font_sha256"], "The Movie caption font changed.")
    compose(film, composed, frame, packet["phi_degrees"][index], font)
    receipt.update(
        source_structure=frame,
        phi_from_blender_degrees=angle,
        native_sha256=digest(native_path),
        composed_sha256=digest(composed),
    )
    write_json(record_path, receipt)
    return composed, receipt, reused


async def run(data, blender, output, font, stop_after):
    paths = ["pentalanine.msv", "source.json", *(f"source-{frame}.blend" for frame in ORDER)]
    folder = _checked(data, STUDY, *(f"pentalanine/{path}" for path in paths)) / "pentalanine"
    sampling = _MovieSampling(len(ORDER) * HOLD_MS, FPS)
    output.mkdir(exist_ok=True)
    rendering = {"blender_sha256": digest(blender), "worker_sha256": digest(WORKER), "samples": 16, "device": "CPU"}
    owner = os.open(output, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fcntl.flock(owner, fcntl.LOCK_EX | fcntl.LOCK_NB)
        packet, packet_hash, recipe, frames = prepare(folder, output, sampling)
        plan = {
            "schema": "molsysviewer.benchmark.pentalanine.cycles-movie@1",
            "source": {
                "session_sha256": packet["session_sha256"],
                "packet_sha256": packet_hash,
                "movie_msv_sha256": digest(output / "movie.msv"),
                "atom_count": len(packet["atoms"]),
                "bond_count": len(packet["bonds"]),
                "quartet": packet["quartet"],
            },
            "sampling": sampling.record(),
            "movie": recipe,
            "frames": frames,
            "rendering": rendering,
            "composition": {"film_px": list(FILM), "video_px": list(VIDEO), "font_sha256": digest(font)},
            "project_sha256": {str(frame): digest(folder / f"source-{frame}.blend") for frame in ORDER},
        }
        path = output / "plan.json"
        if path.exists():
            require(path.read_bytes() == canonical(plan), "The prepared conformer Movie plan changed.")
        else:
            with TemporaryDirectory(dir=output, prefix=".plan-") as stage:
                staged = Path(stage) / "plan.json"
                staged.write_bytes(canonical(plan))
                os.link(staged, path)
        films = {}
        for frame in list(dict.fromkeys(row["source_structure"] for row in frames))[:stop_after]:
            index = packet["source_structures"].index(frame)
            films[frame] = await render_conformer(
                blender,
                folder / f"source-{frame}.blend",
                packet,
                packet_hash,
                index,
                output,
                font,
                plan,
            )
        ledger = {frame: "reused" if item[2] else "rendered" for frame, item in films.items()}
        if stop_after is not None:
            print(json.dumps({"outcome": "paused", "conformers": ledger}))
            return
        images = [films[row["source_structure"]][0] for row in frames]
        observations = [films[row["source_structure"]][1] for row in frames]
        await encode(
            output,
            plan,
            sampling,
            images,
            observations,
            size=VIDEO,
            filename=FILENAME,
            identity_region=np.s_[: FILM[1], :],
            caption_region=np.s_[FILM[1] :, :],
        )
        video = json.loads((output / "video.json").read_bytes())
        video["decoded_source_structures"] = [
            ORDER[int(np.argmin(row))] for row in video["identity_rgb_mae_by_reference"]
        ]
        write_json(output / "video.json", video)
        with load_session(output / "movie.msv") as view:
            await view.movie.export_async(output / "movie.html", width_px=960, height_px=680, overwrite=True)
        print(json.dumps({"outcome": "passed", "conformers": ledger, "encoded_frames": len(frames)}))
    finally:
        os.close(owner)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("data", "blender", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--font", type=Path, default=FONT)
    parser.add_argument("--stop-after", type=int, choices=range(1, len(ORDER)))
    args = parser.parse_args()
    asyncio.run(run(args.data, args.blender.resolve(strict=True), args.output, args.font, args.stop_after))
