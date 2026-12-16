"""Prepare separate 181L stimuli and independently check two Studio session saves."""

import argparse
import csv
import math
import shutil
from pathlib import Path

from devtools.benchmarks.rendering_181l import (
    PUBLICATION,
    REFERENCE,
    REFERENCE_ATOMS,
    REFERENCE_STATE,
    REFERENCE_XYZ,
    atom_table_digest,
    coordinate_digest,
    digest,
    scene_identity,
    verified_directory,
    verify,
)

FIGURE = REFERENCE.parent / "2026-12-15-181l-publication/publication-egl"
STEPS = ("open", "channel", "oxygen", "labelled_png", "reopen")
FIELDS = (
    "trial",
    "step",
    "host_class",
    "display_px",
    "version",
    "elapsed_s",
    "outcome",
    "help_requested",
    "coached",
    "abandoned",
    "wrong_atom",
    "wrong_opening",
    "errors",
    "silent_identity_change",
    "silent_frame_change",
    "silent_pose_change",
    "recovered",
    "keyboard",
    "focus",
    "undo",
    "cancel",
    "retry",
    "preference_after_scoring",
)


def prepare(root, destination):
    """Give each route one unchanged file. Keep all scoring prompts out of both."""
    original = verified_directory(root, REFERENCE)
    figure = verified_directory(root, FIGURE, publication=True)
    verify(original)
    verify(figure)
    destination.mkdir(mode=0o700)
    for folder, source, name in (
        ("reader", figure / f"{PUBLICATION}.png", "figure.png"),
        ("studio", original / "181L.msv", "start.msv"),
    ):
        directory = destination / folder
        directory.mkdir()
        target = directory / name
        shutil.copyfile(source, target)
        if digest(target) != digest(source):
            raise ValueError(f"Copy failed for {folder}")
    observer = destination / "observer"
    observer.mkdir()
    with (observer / "studio.csv").open("x", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS)
        writer.writeheader()
        for trial in range(1, 6):
            writer.writerows({"trial": trial, "step": step} for step in STEPS)
    with (observer / "reading.csv").open("x", newline="") as stream:
        csv.writer(stream).writerow(
            [
                "reading",
                "display_px",
                "native_size",
                "first_colours",
                "first_leaders",
                "channel",
                "opening_1",
                "opening_2",
                "oxygen",
                "marker_meaning",
                "key",
                "errors",
                "preference_after_scoring",
            ]
        )


def _observation(state):
    """Keep the provider's identities and geometry independent of visibility and colour."""
    regions = [
        {key: r[key] for key in ("tag", "owner", "mode", "provenance", "identity", "atom_indices")}
        for r in state["regions"]
        if r["owner"] == "opencastp"
    ]
    shapes = [
        (
            s["op"],
            s["tag"],
            s["layer_tag"],
            {k: v for k, v in s["options"].items() if k not in {"alpha", "colors", "iso_colors"}},
        )
        for s in state["shapes"]
        if s["owner"] == "opencastp"
    ]
    layers = [
        {k: v for k, v in layer.items() if k != "hidden"} for layer in state["layers"] if layer["owner"] == "opencastp"
    ]
    return regions, shapes, layers


def _check_state(state, reference, target):
    if state["view"]["structure_index"] != 0:
        raise ValueError("Wrong 181L frame")
    if state["sections"] != reference["sections"]:
        raise ValueError("The structural cut changed")
    if _observation(state) != _observation(reference):
        raise ValueError("OpenCASTp observation changed")
    anchor = reference["annotations"][0]["anchor"]
    if not any(not item["broken"] and item["anchor"] == anchor for item in state["annotations"]):
        raise ValueError("Asp10 O anchor lost")
    expected = (
        reference["regions"][0]
        if target == "lining"
        else {"identity": anchor["identity"], "atom_indices": anchor["indices"]}
    )
    selection = state["active_selection"]
    for field in ("atom_indices", "identity"):
        if selection.get(field) != expected[field]:
            raise ValueError(f"Wrong active selection for {target}")
    return state["view"]["camera"]


def _check_camera(first, second):
    for key in ("position", "target", "up"):
        a, b = first[key], second[key]
        if len(a) != 3 or len(b) != 3 or any(not math.isclose(x, y, rel_tol=0, abs_tol=1e-5) for x, y in zip(a, b)):
            raise ValueError(f"Camera {key} changed")
    for key in ("mode", "fov", "radius", "radiusMax", "clipFar", "minNear", "minFar", "fog"):
        if first.get(key) != second.get(key):
            raise ValueError(f"Camera {key} changed")


def check(root, saved, reopened, target):
    """Open both MSVs in a separate reader. Never infer a participant's intent."""
    import molsysviewer as msv

    if target not in ("oxygen", "lining"):
        raise ValueError("Declare oxygen or lining")
    if saved.samefile(reopened):
        raise ValueError("Two separate saves required")
    original = verified_directory(root, REFERENCE)
    with msv.load_session(original / "181L.msv") as view:
        if scene_identity(view)["state_sha256"] != REFERENCE_STATE:
            raise ValueError("Unexpected reference state")
        reference = view.export_state()
    cameras = []
    for path in (saved, reopened):
        with msv.load_session(path) as view:
            if coordinate_digest(view) != REFERENCE_XYZ:
                raise ValueError("181L coordinates changed")
            if atom_table_digest(view) != REFERENCE_ATOMS:
                raise ValueError("181L atom table changed")
            cameras.append(_check_state(view.export_state(), reference, target))
    _check_camera(*cameras)
    return cameras[0]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    prep = commands.add_parser("prepare")
    prep.add_argument("root", type=Path)
    prep.add_argument("destination", type=Path)
    compare = commands.add_parser("check")
    compare.add_argument("root", type=Path)
    compare.add_argument("saved", type=Path)
    compare.add_argument("reopened", type=Path)
    compare.add_argument("--target", choices=("oxygen", "lining"), required=True)
    args = parser.parse_args()
    if args.command == "prepare":
        prepare(args.root, args.destination)
    else:
        check(args.root, args.saved, args.reopened, args.target)
        print("Both files match the declared selection, 181L observation and saved pose.")
