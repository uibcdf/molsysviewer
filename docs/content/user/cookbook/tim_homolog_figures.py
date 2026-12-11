"""Produce two recoverable, matched-camera TIM dimer figures from pinned PDB mmCIFs."""

import argparse
import gzip
import hashlib
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory

import molsysmt as msm
import numpy as np

import molsysviewer as msv
from molsysviewer import pyunitwizard as puw

SOURCES = {
    "1TCD": "3a7739711d1dbe65556690c706234b60f615f1efec0f6c7323d82c3b9bed640e",
    "1HTI": "14553d15f510d7bc728f54c56c26e0074b26eabeced2fd31e80ed9ab2712cc24",
}
# Chain A author residue numbers and names from the coordinate-bearing sequences.
# Explicit landmarks sampled across the global BLOSUM62 alignment (gap open 10, extend 0.5).
LANDMARKS = [
    (5, 2, "PRO"),
    (28, 27, "THR"),
    (49, 48, "ILE"),
    (74, 73, "ALA"),
    (91, 90, "TRP"),
    (100, 99, "ARG"),
    (121, 120, "GLY"),
    (137, 136, "ALA"),
    (163, 160, "VAL"),
    (173, 170, "ILE"),
    (183, 180, "GLN"),
    (194, 191, "TRP"),
    (215, 212, "VAL"),
    (236, 233, "GLY"),
    (246, 243, "ILE"),
    (249, 246, "ALA"),
]
UNPAIRED = {"1TCD": [57, 156, 157], "1HTI": [5, 6, 68]}


def open_input(path, accession, scratch):
    data = path.read_bytes()
    if data[:2] == b"\x1f\x8b":
        data = gzip.decompress(data)
    if hashlib.sha256(data).hexdigest() != SOURCES[accession]:
        raise ValueError(f"Input differs from the pinned {accession} mmCIF.")
    cif = scratch / f"{accession}.cif"
    cif.write_bytes(data)
    return msv.new_view(msm.convert(str(cif), to_form="molsysmt.MolSys"))


def landmarks(view, accession):
    atoms = msm.select(view.molsys, "chain_id=='A' and atom_name=='CA' and molecule_type=='protein'")
    ids, names = msm.get(view.molsys, element="atom", selection=atoms, group_id=True, group_name=True)
    lookup = {(int(resid), name): int(atom) for resid, name, atom in zip(ids, names, atoms, strict=True)}
    if len(lookup) != len(atoms):
        raise ValueError(f"Ambiguous Cα identity in {accession}.")
    return [lookup[(tc if accession == "1TCD" else human, name)] for tc, human, name in LANDMARKS]


def xyz(view):
    return np.asarray(puw.get_value(view.get_coordinates(), to_unit="angstrom"))[0]


def fit(reference, moving):
    a, b = reference.mean(axis=0), moving.mean(axis=0)
    u, _, vt = np.linalg.svd((moving - b).T @ (reference - a))
    correction = np.diag([1, 1, np.linalg.det(u @ vt)])
    rotation = u @ correction @ vt
    translation = a - b @ rotation
    rmsd = float(np.sqrt(np.mean(np.sum((moving @ rotation + translation - reference) ** 2, axis=1))))
    if not np.isclose(np.linalg.det(rotation), 1) or rmsd >= 4:
        raise ValueError(f"Unexpected proper-rotation fit, Cα landmark RMSD {rmsd:g} Å.")
    return rotation, translation, rmsd


def run(action, tc_path, hs_path, directory):
    directory.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=directory.parent) as folder, ExitStack() as stack:
        scratch = Path(folder)
        views = {
            key: stack.enter_context(open_input(path, key, scratch))
            for key, path in zip(SOURCES, (tc_path, hs_path), strict=True)
        }
        indices = {key: landmarks(view, key) for key, view in views.items()}
        raw = {key: xyz(view).copy() for key, view in views.items()}
        rotation, translation, rmsd = fit(raw["1TCD"][indices["1TCD"]], raw["1HTI"][indices["1HTI"]])
        registered = {"1TCD": raw["1TCD"], "1HTI": raw["1HTI"] @ rotation + translation}
        reference = raw["1TCD"][msm.select(views["1TCD"].molsys, "molecule_type=='protein' and atom_name=='CA'")]
        center = reference.mean(axis=0)
        radius = float(np.linalg.norm(reference - center, axis=1).max())
        camera = {
            "target": center.tolist(),
            "position": (center + [0, 0, 3 * radius]).tolist(),
            "up": [0, 1, 0],
            "radius": radius,
            "mode": "perspective",
        }
        common = {
            "schema": "tim.ca-homolog-comparison@1",
            "sources_sha256": SOURCES,
            "chain": "A",
            "atom": "CA",
            "author_residue_pairs": [list(pair) for pair in LANDMARKS],
            "unpaired_author_residues": UNPAIRED,
            "method": "unweighted proper-rotation least squares on 16 chain-A Cα landmarks",
            "moving": "1HTI",
            "reference": "1TCD",
            "coordinate_convention": "row @ rotation + translation",
            "rotation": rotation.tolist(),
            "translation": translation.tolist(),
            "unit": "angstrom",
            "landmark_rmsd": rmsd,
            "original_frame": 0,
            "display_camera": camera,
        }
        if action == "compare":
            if directory.exists():
                raise FileExistsError(directory)
            views["1HTI"].set_coordinates(puw.quantity(registered["1HTI"][None], "angstrom"))
            primary = views["1TCD"]
            primary.whole.set_representation("cartoon")
            primary.set_camera_snapshot(camera)
            primary.set_structure_comparison(
                views["1HTI"].molsys,
                label="Human TIM (1HTI)",
                representation="cartoon",
                reference_atom_pairs=list(zip(indices["1TCD"], indices["1HTI"], strict=True)),
                sync_cameras=True,
                observation=common,
            )
            primary.save_session(directory)
            with msv.load_session(directory) as restored:
                comparison = restored.export_state()["view"]["trajectory_comparison"]
                assert comparison["reference"]["observation"] == common
                np.testing.assert_allclose(
                    comparison["reference"]["payload"]["structures"][0]["coordinates"],
                    registered["1HTI"],
                    rtol=0,
                    atol=1e-4,
                )
                np.testing.assert_allclose(xyz(restored), registered["1TCD"], rtol=0, atol=1e-4)
            return rmsd
        if action == "create":
            if directory.exists():
                raise FileExistsError(directory)
            target = scratch / "pair"
            target.mkdir()
            views["1HTI"].set_coordinates(puw.quantity(registered["1HTI"][None], "angstrom"))
            for key, view in views.items():
                view.whole.set_representation("cartoon", color="#bfc5c9")
                view.regions.add(atom_indices=indices[key], tag="paired-chain-A", representation="spacefill").set_color(
                    "#0072b2"
                )
                view.set_camera_snapshot(camera)
                spec = msv.FigureSpec.from_view(
                    view, width_px=900, height_px=600, scale=1, background="current", preset="current"
                )
                view.set_figure_spec(spec)
                view.export.figure_bundle(
                    target / key,
                    stem=key,
                    figure_spec=spec,
                    observation={**common, "accession": key},
                    description=f"{key} dimer. Blue spheres mark the 16 matched chain-A Cα atoms.",
                )
        else:
            target = directory
        for key in SOURCES:
            png = target / key / f"{key}.png"
            receipt = msv.read_figure_evidence(png)
            observed = dict(receipt["observation"])
            expected = {**common, "accession": key}
            for field in ("rotation", "translation", "landmark_rmsd"):
                np.testing.assert_allclose(observed.pop(field), expected.pop(field), atol=1e-8)
            if observed != expected or receipt["figure"]["camera_snapshot"] != camera:
                raise ValueError(f"{key} figure correspondence or camera differs.")
            with msv.load_session(png.with_name(receipt["session"])) as restored:
                np.testing.assert_allclose(xyz(restored), registered[key], rtol=0, atol=1e-4)
                if restored.get_camera_snapshot() != camera or sorted(
                    restored.regions["paired-chain-A"].atom_indices
                ) != sorted(indices[key]):
                    raise ValueError(f"{key} recovered landmarks or camera differ.")
        if action == "create":
            target.rename(directory)
    return rmsd


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("create", "verify", "compare"))
    for name in ("tctim", "hstim", "directory"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    print(f"16 paired Cα atoms; RMSD {run(args.action, args.tctim, args.hstim, args.directory):.4f} Å")
