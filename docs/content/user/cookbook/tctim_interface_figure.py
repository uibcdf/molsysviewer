"""Create an interface figure or verify its contacts from the PNG and sibling MSV."""

import argparse
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import molsysmt as msm
import numpy as np
from molsysmt import pyunitwizard as puw
from PIL import Image

import molsysviewer as msv

STEM = "tctim-interface"
PNG_KEY = "MolSysViewer evidence"
SCHEMA = "tctim-ca-interface/v1"
METHOD = "molsysmt.structure.get_distances"
COLORS = {"A": "#d55e00", "B": "#0072b2"}
PARAMETERS = {
    "selections": [f"chain_id=='{chain}' and atom_name=='CA' and molecule_type=='protein'" for chain in COLORS],
    "cutoff": 8.0,
    "unit": "angstrom",
    "comparison": "<=",
    "pbc": False,
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def angstroms(quantity):
    return np.asarray(puw.get_value(quantity, to_unit="angstrom"), dtype=float)[0]


def prepare_scene(view):
    """Calculate contacts on the exact atom and structure axes used by the viewer."""
    molsys = view.molsys
    frame = view.player.index
    a, b = (msm.select(molsys, selection=q) for q in PARAMETERS["selections"])
    distances = angstroms(
        msm.structure.get_distances(molsys, selection=a, selection_2=b, structure_indices=[frame], pbc=False)
    )
    records = [
        {
            "structure_index": frame,
            "interaction_type": "contact",
            "participants": [{"role": "atom", "atom_indices": [int(atom)]} for atom in (a[i], b[j])],
            "measurements": {"distance": float(distances[i, j])},
        }
        for i, j in zip(*np.nonzero(distances <= PARAMETERS["cutoff"]), strict=True)
    ]
    result = msm.Interactions.from_records(
        records,
        n_atoms=molsys.get_n_atoms(),
        n_structures=molsys.structures.n_structures,
        evaluated_structure_indices=[frame],
        evaluation_mode="between",
        evaluation_atom_indices=a,
        evaluation_atom_indices_b=b,
        method=METHOD,
        parameters=PARAMETERS,
        measure_units={"distance": "angstrom"},
        software={"molsysmt": msm.__version__},
        source_id="PDB:1TCD",
    )
    view.interactions.attach(result, name="ca-contacts", assume_aligned=True)
    view.interactions.add("ca-contacts", tag="interface").hide()
    report = view.interactions.interface_report("interface")
    view.whole.set_representation("cartoon", color="#bfc5c9")
    for chain, color in COLORS.items():
        atoms = [atom for row in report["residues"] if row["chain_id"] == chain for atom in row["atom_indices"]]
        view.regions.add(atom_indices=atoms, tag=f"interface-{chain}", representation="spacefill").set_color(color)

    xyz = angstroms(msm.get(molsys, element="atom", structure_indices=[frame], coordinates=True))
    center = (xyz[a].mean(axis=0) + xyz[b].mean(axis=0)) / 2
    radius = float(np.linalg.norm(xyz[np.r_[a, b]] - center, axis=1).max())
    view.set_camera_snapshot(
        {
            "target": center.tolist(),
            "position": (center + [0, 0, 2.8 * radius]).tolist(),
            "up": [0, 1, 0],
            "radius": radius,
            "mode": "perspective",
        }
    )
    spec = msv.FigureSpec.from_view(view, width_px=900, height_px=600, scale=1, background="current", preset="current")
    view.set_figure_spec(spec)
    return spec


def scientific_record(view, tag):
    report = view.interactions.interface_report(tag)
    require(report["status"] == "evaluated", "The interface was not evaluated at the displayed frame.")
    result = view.interactions.get_analysis(report["analysis_name"])
    return {
        **{
            key: report[key]
            for key in ("tag", "analysis_name", "analysis_revision", "query_revision", "frame", "residues")
        },
        "source_id": result.source_id,
        "method": result.method,
        "parameters": result.parameters,
        "units": result.measure_units,
        "software": result.software,
        "n_contacts": result.query(structure_indices=[report["frame"]]).n_interactions,
    }


def session_hash(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def pixel_hash(image):
    return hashlib.sha256(image.convert("RGBA").tobytes()).hexdigest()


def check_interface_pixels(image):
    # Inspect the molecular canvas away from its edges and orientation axes.
    w, h = image.size
    center = image.convert("RGB").crop((w // 8, h // 8, 7 * w // 8, 7 * h // 8))
    red, green, blue = np.asarray(center, dtype=np.int16).transpose(2, 0, 1)
    orange = (red > green + 25) & (green > blue + 15)
    azure = (blue > red + 35) & (green > red + 15)
    require(orange.sum() >= 100 and azure.sum() >= 100, "The figure lacks a visible highlight for one or both chains.")


def create(directory):
    directory.parent.mkdir(parents=True, exist_ok=True)
    with msv.demo["1TCD"] as view:
        spec = prepare_scene(view)
        observation = scientific_record(view, "interface")
        description = (
            f"TcTIM (PDB 1TCD), frame {observation['frame']}. Orange (chain A) and blue (chain B) spheres "
            f"mark protein Cα atoms in {observation['n_contacts']} cross-chain pairs at or below 8 Å, "
            f"without periodic boundaries. Source: ca-contacts in {STEM}.msv."
        )
        # Check the producer's independent geometric reference before publication.
        recalculate(view, observation)
        with TemporaryDirectory(dir=directory.parent) as scratch:
            bundle = Path(scratch) / "bundle"
            png = view.export.figure_bundle(
                bundle,
                stem=STEM,
                figure_spec=spec,
                description=description,
                observation={"schema": SCHEMA, **observation, "chain_colors": COLORS},
            )
            verify(png)
            if directory.exists():
                raise FileExistsError(directory)
            bundle.rename(directory)
    return directory / png.name


def recalculate(view, observation):
    """Independently enumerate Euclidean distances from the reopened coordinates."""
    parameters = observation["parameters"]
    require(observation["method"] == METHOD and parameters == PARAMETERS, "Unknown geometric contact definition.")
    require(observation["units"] == {"distance": "angstrom"}, "Unexpected units for the stored distances.")
    frame = observation["frame"]
    molsys = view.molsys
    a, b = (msm.select(molsys, selection=q) for q in parameters["selections"])
    xyz = angstroms(msm.get(molsys, element="atom", structure_indices=[frame], coordinates=True))
    distances = np.linalg.norm(xyz[a, None] - xyz[b], axis=2)
    expected = {
        (int(a[i]), int(b[j])): distances[i, j]
        for i, j in zip(*np.nonzero(distances <= parameters["cutoff"]), strict=True)
    }
    result = view.interactions.get_analysis(observation["analysis_name"])
    require(
        result.evaluation_mode == "between"
        and np.array_equal(result.evaluation_atom_indices, a)
        and np.array_equal(result.evaluation_atom_indices_b, b)
        and np.array_equal(result.evaluated_structure_indices, [frame]),
        "Evaluation scope changed.",
    )
    raw = result.query(structure_indices=[frame]).to_dict()
    actual = {}
    for relation, distance in zip(raw["relation_indices"], raw["measurements"]["distance"], strict=True):
        item = result.relation(int(relation))
        require(item["interaction_type"] == "contact", "Unexpected relation type.")
        left, right = item["participants"]
        (atom_a,), (atom_b,) = left["atom_indices"], right["atom_indices"]
        pair = (int(atom_a), int(atom_b))
        require(pair not in actual, "Duplicate contact in the stored result.")
        actual[pair] = float(distance)
    require(actual.keys() == expected.keys(), "Recalculation found different contacting atoms.")
    error = max((abs(actual[p] - expected[p]) for p in expected), default=0.0)
    require(all(np.isclose(actual[p], expected[p], atol=2e-5, rtol=0) for p in expected), "Contact distances disagree.")
    color_layers = {region["tag"]: region["color_layer"] for region in view.export_state()["regions"]}
    for side, (chain, color) in enumerate(COLORS.items()):
        members = sorted({pair[side] for pair in expected})
        region = view.regions[f"interface-{chain}"]
        require(
            sorted(region.atom_indices) == members and region.visible and region.representation == "spacefill",
            "Figure region disagrees with contacts.",
        )
        expected_color = int(color[1:], 16)
        require(color_layers[region.tag] == {str(atom): expected_color for atom in members}, "Chain highlight changed.")
        meta = msm.get(
            molsys,
            element="atom",
            selection=members,
            output_type="dictionary",
            chain_id=True,
            group_id=True,
            group_name=True,
        )
        labels = [
            (chain_id, group_id, name, [atom])
            for chain_id, group_id, name, atom in zip(
                meta["chain_id"], meta["group_id"], meta["group_name"], members, strict=True
            )
        ]
        rows = [
            (r["chain_id"], r["group_id"], r["group_name"], r["atom_indices"])
            for r in observation["residues"]
            if r["chain_id"] == chain
        ]
        require(sorted(rows) == sorted(labels), "Residue identities disagree with the reopened topology.")
    return float(error)


def verify(png):
    with Image.open(png) as image:
        require(image.format == "PNG" and PNG_KEY in image.info, "Expected a PNG with embedded interface evidence.")
        record = json.loads(image.info[PNG_KEY])
        if record["schema"] == "molsysviewer.figure-bundle@1":
            record = msv.read_figure_evidence(png)
            observation = dict(record["observation"])
            require(observation.pop("schema") == SCHEMA, "Unknown interface observation.")
            record["chain_colors"] = observation.pop("chain_colors")
            record["observation"] = observation
        else:
            require(record["schema"] == SCHEMA, "Unknown interface evidence.")
        require(record["session"] == f"{STEM}.msv", "Unexpected interface session name.")
        require(record["chain_colors"] == COLORS, "Unexpected chain colours in the figure legend.")
        spec = record["figure"]
        require(
            image.size == (spec["width_px"], spec["height_px"]) and pixel_hash(image) == record["rgba_sha256"],
            "Figure pixels or dimensions have changed.",
        )
        check_interface_pixels(image)
    session = png.with_name(record["session"])
    require(session_hash(session) == record["session_sha256"], "Session SHA-256 differs from the figure.")
    with msv.load_session(session) as view:
        observation = scientific_record(view, record["observation"]["tag"])
        require(observation == record["observation"], "Figure and session disagree on the scientific result.")
        state = view.export_state()
        require(
            state["figure"] == {k: spec[k] for k in ("preset", "scale", "background")}
            and view.get_camera_snapshot() == spec["camera_snapshot"],
            "Figure recipe or camera changed.",
        )
        error = recalculate(view, observation)
    return {
        **observation,
        "chain_colors": record["chain_colors"],
        "max_distance_error_angstrom": error,
        "session": record["session"],
        "session_sha256": record["session_sha256"],
    }


def label_residue(view, row, caption):
    """Edit a caption by scientific row identity and select its contributing Cα."""
    tag = f"interface-c{row['chain_index']}-g{row['group_index']}"
    if tag in view.annotations.tags():
        require(view.annotations.info(tag)["atom_indices"] == row["atom_indices"], "Residue anchor changed.")
        view.annotations.set_text(tag, caption)
    else:
        view.annotations.add(caption, atom_indices=row["atom_indices"], tag=tag, leader_line=True)
    view.active_selection.set(row["atom_indices"])
    return tag


def set_story_labels(view, rows):
    """Project the producer's ordered residue/caption rows onto labels and the legend."""
    rows = list(rows)
    tags = [label_residue(view, row, caption) for row, caption in rows]
    view.scene.set_legend([(caption, int(COLORS[row["chain_id"]][1:], 16)) for row, caption in rows])
    return tags


def create_story(png, output):
    """Author two labels and a Movie from the interface table embedded in a verified figure."""
    require(output.suffix == ".msv" and not output.exists(), "Choose a new .msv output file.")
    observation = verify(png)
    session = png.with_name(observation["session"])
    with msv.load_session(session) as view:
        rows = []
        for chain in COLORS:
            row = next(row for row in observation["residues"] if row["chain_id"] == chain)
            caption = f"{chain} {row['group_name']}{row['group_id']} · interface Cα"
            rows.append((row, caption))
        labels = set_story_labels(view, rows)
        for tag in labels:
            view.annotations.hide(tag)
        view.movie.set_baseline(2000, camera=view.get_camera_snapshot())
        for index, tag in enumerate(labels):
            view.movie.add_track(
                {
                    "tag": tag,
                    "target": {"domain": "annotation", "tag": tag},
                    "property": "visible",
                    "keys": [{"time_ms": 500 + 750 * index, "value": True}],
                }
            )
        view.save_session(output)
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("create", "verify", "story"))
    parser.add_argument("path", type=Path, help="New output directory for create, or a received PNG.")
    parser.add_argument("output", nargs="?", type=Path, help="New MSV for the annotated story.")
    args = parser.parse_args()
    if (args.action == "story") != (args.output is not None):
        parser.error("Supply an output MSV exactly when using story.")
    if args.action == "create":
        print(create(args.path))
    elif args.action == "story":
        print(create_story(args.path, args.output))
    else:
        print(json.dumps(verify(args.path), indent=2, allow_nan=False))
