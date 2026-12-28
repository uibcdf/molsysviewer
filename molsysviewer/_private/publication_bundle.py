"""Portable publication inputs. Archive names and executable choices are local policy."""

import json
import os
import re
import shutil
from contextlib import ExitStack
from dataclasses import dataclass
from hashlib import file_digest, sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_STORED, BadZipFile, ZipFile

from depdigest import dep_digest

from .figure_bundle import pixel_hash
from .publication import _read_png

_FORMAT = "molsysviewer.publication-bundle@1"
_LIMITS = {"manifest.json": 1024, "recipe.json": 8 << 20, "figure.png": 100 << 20}
_SESSION_LIMIT = 512 << 20
_DIGEST = re.compile(r"[a-f0-9]{64}")


def destination(path):
    target = Path(path).expanduser().absolute()
    if target.suffix.lower() != ".zip":
        raise ValueError("Choose a .zip destination for the publication bundle.")
    if os.path.lexists(target):
        raise FileExistsError(target)
    if not target.parent.is_dir():
        raise FileNotFoundError(target.parent)
    return target


def _members(archive):
    names = [item.filename for item in archive.infolist()]
    count = len(names) - len(_LIMITS)
    sessions = [f"{letter}.msv" for letter in "ABCD"[:count]]
    if count not in (2, 4) or sorted(names) != sorted([*_LIMITS, *sessions]):
        raise ValueError("Expected a publication manifest, recipe, PNG and two or four distinct sessions.")
    for item in archive.infolist():
        if item.compress_type != ZIP_STORED or not 0 < item.file_size <= _LIMITS.get(item.filename, _SESSION_LIMIT):
            raise ValueError("Unexpected publication member size or compression.")
    return sessions


def _manifest(recipe, png):
    return {"schema": _FORMAT, "recipe_sha256": sha256(recipe).hexdigest(), "png_sha256": sha256(png).hexdigest()}


def publish(target, proof, sessions, validate):
    with TemporaryDirectory(prefix=".msv-proof-", dir=target.parent) as folder:
        stage = Path(folder) / "proof.zip"
        recipe = proof._panel_record
        png = proof.render()
        with ZipFile(stage, "x") as archive:
            stage.chmod(0o600)
            archive.writestr("manifest.json", json.dumps(_manifest(recipe, png)))
            archive.writestr("figure.png", png)
            archive.writestr("recipe.json", recipe)
            for path in sessions:
                archive.write(path, path.name)
        # Recheck the bytes actually staged, including the first panel after
        # the last draw. No reader ever sees a partially written destination.
        with ZipFile(stage) as archive:
            for name, panel in zip(_members(archive), proof.info()["panels"], strict=True):
                with archive.open(name) as stream:
                    if file_digest(stream, "sha256").hexdigest() != panel["session_sha256"]:
                        raise ValueError(f"Frozen session {name} changed before publication.")
        validate()
        os.link(stage, target)


@dataclass(frozen=True)
class _Replay:
    record: dict
    sessions: list[Path]
    backend: str
    executable: str | None

    def check_sources(self, size, panels):
        if list(size) != self.record["size_px"]:
            raise ValueError("The publication grid dimensions changed.")
        for panel, saved in zip(panels, self.record["panels"], strict=True):
            panel["session_sha256"] = saved["session_sha256"]
            for key, value in json.loads(json.dumps(panel, allow_nan=False)).items():
                if key not in saved or saved[key] != value:
                    raise ValueError(f"Panel {panel['letter']} differs from the recipe in {key}.")

    def compare(self, record):
        return {
            "runtime_match": record["runtime_sha256"] == self.record["runtime_sha256"],
            "pixels_match": record["pixels_sha256"] == self.record["pixels_sha256"],
            "panel_pixels_match": [
                p["pixels_sha256"] == original["pixels_sha256"]
                for p, original in zip(record["panels"], self.record["panels"], strict=True)
            ],
        }


def _read(source, folder):
    with ZipFile(source) as archive:
        names = _members(archive)
        recipe = archive.read("recipe.json")
        png = archive.read("figure.png")
        if json.loads(archive.read("manifest.json")) != _manifest(recipe, png):
            raise ValueError("The publication recipe or figure changed.")
        record = json.loads(recipe)
        if record["schema"] != "molsysviewer.publication-panels@1" or len(record["panels"]) != len(names):
            raise ValueError("Invalid publication recipe or panel count.")
        with _read_png(png) as image:
            if list(image.size) != record["size_px"] or pixel_hash(image) != record["pixels_sha256"]:
                raise ValueError("The archived figure differs from its recipe.")
        sessions = []
        for name, panel in zip(names, record["panels"], strict=True):
            path = folder / name
            with archive.open(name) as member, path.open("x+b") as target:
                shutil.copyfileobj(member, target)
                target.seek(0)
                if file_digest(target, "sha256").hexdigest() != panel["session_sha256"]:
                    raise ValueError(f"Frozen session {name} differs from the recipe.")
            sessions.append(path)
    backend = record["backend"]
    if backend not in ("Qt", "playwright"):
        raise ValueError("Unknown molecular capture backend.")
    if not _DIGEST.fullmatch(record["runtime_sha256"]):
        raise ValueError("Missing publication runtime identity.")
    options = record["recipe"]
    cycles = options["renderer"] == "cycles"
    if record["renderer"] != ("cycles" if cycles else backend):
        raise ValueError("Inconsistent publication renderer.")
    executable = None
    for panel in record["panels"]:
        if not _DIGEST.fullmatch(panel["pixels_sha256"]) or cycles != ("cycles" in panel):
            raise ValueError("Invalid publication panel receipt.")
        if cycles:
            render = panel["cycles"]["render"]
            if (
                render["samples"] != options["samples"]
                or render["source"]["session_sha256"] != panel["session_sha256"]
                or render["source"]["frame"] != panel["structure_index"]
                or render["size_px"] != panel["scene_rect_px"][2:]
                or render["device"] != "CPU"
                or render["seed"] != 181
                or render["threads"] != 2
            ):
                raise ValueError("The Cycles receipt differs from the publication recipe.")
            digest = render["executable_sha256"]
            if not _DIGEST.fullmatch(digest) or (executable is not None and executable != digest):
                raise ValueError("Expected one Blender build for the publication.")
            executable = digest
    return _Replay(record, sessions, backend, executable)


@dep_digest("PIL")
def replay(path, executable):
    from ..figures import PublicationSpec
    from ..session import load_session
    from ..viewer import Viewer
    from .argdigest.argument.cameras import digest_cameras
    from .argdigest.argument.height_mm import digest_height_mm
    from .argdigest.argument.legends import digest_legends
    from .argdigest.argument.margin_mm import digest_margin_mm
    from .argdigest.argument.samples import digest_samples
    from .publication_panels import compose_views

    with TemporaryDirectory(prefix="msv-replay-") as directory, ExitStack() as stack:
        try:
            source = _read(Path(path).expanduser(), Path(directory))
            options = source.record["recipe"]
            paper = PublicationSpec(**{k: options[k] for k in ("layout", "paper", "width_mm", "ppi")})
            titles = [p["title"] for p in source.record["panels"]]
            settings = dict(
                height_mm=digest_height_mm(options["height_mm"]),
                margin_mm=digest_margin_mm(options["margin_mm"]),
                legends=digest_legends(options["legends"]),
                cameras=digest_cameras(options["cameras"]),
                renderer=options["renderer"],
                samples=digest_samples(options["samples"], caller="molsysviewer.figures.compose_views"),
            )
        except (BadZipFile, KeyError, TypeError, AttributeError) as error:
            raise ValueError("Malformed publication bundle.") from error
        views = [stack.enter_context(load_session(session)) for session in source.sessions]
        project = stack.enter_context(Viewer(*views))
        return compose_views(paper, project, titles, **settings, blender_executable=executable, replay=source)
