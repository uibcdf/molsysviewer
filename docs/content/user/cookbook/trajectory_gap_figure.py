"""Create or independently verify a signed dihedral figure with one undefined frame."""

import argparse
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

import molsysviewer as msv
from molsysviewer import pyunitwizard as puw

TAG = "signed-torsion"
ATOMS = [0, 5, 9, 18]


def observation(view):
    series = view.measurements.frame_series(TAG)
    revision = hashlib.sha256(json.dumps(series, sort_keys=True, allow_nan=False).encode()).hexdigest()
    return {
        "schema": "pentalanine.signed-dihedral@1",
        "series": series,
        "series_sha256": revision,
        "method": "signed dihedral about the central bond",
        "atom_indices": ATOMS,
        "pbc": False,
        "fixture": "Pentalanine source frames 0, 8, 3. At local frame 1 atoms 5 and 9 were made coincident.",
    }


def create(directory):
    from matplotlib.figure import Figure

    with msv.demo["pentalanine"] as original, original.extract(structure_indices=[0, 8, 3]) as view:
        view.measurements.add_dihedral(*[[atom] for atom in ATOMS], tag=TAG)
        view.partial_coordinates_update(
            puw.quantity(np.zeros((2, 3)), "angstrom"), selection=[5, 9], structure_indices=[1]
        )
        record = observation(view)
        series = record["series"]
        view.trajectory_plot.show(series["values"], y_label="Signed dihedral (degree)", tag=TAG, observations=[record])
        view.player.go_to_structure(1)
        with TemporaryDirectory() as scratch:
            png = Path(scratch) / "dihedral.png"
            fig = Figure(figsize=(6.4, 3.2), layout="constrained")
            ax = fig.subplots()
            ax.plot(range(3), series["values"], "o-", color="#0072b2")
            ax.set(
                xlabel="Pentalanine source frame",
                ylabel="Signed dihedral (degree)",
                xticks=[0, 1, 2],
                xticklabels=["0", "8", "3"],
                xlim=(-0.25, 2.25),
            )
            ax.text(1, 0.12, "Undefined geometry", ha="center", transform=ax.get_xaxis_transform())
            fig.savefig(png, dpi=160)
            return view.export.figure_bundle(
                directory,
                stem=TAG,
                observation=record,
                filename=png,
                description="Signed torsion on three frames. The central bond has zero length at source frame 8.",
            )


def verify(png):
    receipt = msv.read_figure_evidence(png)
    with msv.load_session(png.with_name(receipt["session"])) as view:
        record = receipt["observation"]
        if observation(view) != record:
            raise ValueError("Figure and session disagree on the scientific result.")
        series = record["series"]
        card = view.trajectory_plot.records()[0]["series"][0]
        if card["values"] != series["values"] or card["observation"] != record:
            raise ValueError("The historical plot disagrees with the measurement.")
        xyz = puw.get_value(view.get_coordinates(selection=ATOMS), to_unit="angstrom")
        for frame, (p, q, r, s) in enumerate(xyz):
            axis = r - q
            length = np.linalg.norm(axis)
            if length == 0:
                if series["values"][frame] is not None or series["statuses"][frame] != "undefined-geometry":
                    raise ValueError("The zero-length axis must produce a gap.")
                continue
            axis /= length
            v, w = p - q, s - r
            v -= axis * np.dot(v, axis)
            w -= axis * np.dot(w, axis)
            expected = np.degrees(np.arctan2(np.dot(np.cross(axis, v), w), np.dot(v, w)))
            if series["statuses"][frame] != "valid" or not np.isclose(expected, series["values"][frame], atol=1e-5):
                raise ValueError(f"Independent signed dihedral disagrees at frame {frame}.")
    return series


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("create", "verify"))
    parser.add_argument("path", type=Path)
    args = parser.parse_args()
    print(create(args.path) if args.action == "create" else json.dumps(verify(args.path), allow_nan=False))
