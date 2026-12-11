"""Compare a pentalanine distance contact with an evaluated absence in Studio."""

import molsysmt as msm

import molsysviewer as msv
from molsysviewer import pyunitwizard as puw

SOURCE = [0, 8, 3, 0, 8]
ATOMS = [0, 18]
CUTOFF = 7.2  # Å, chosen to separate the two example structures


def make_view():
    """Return a live comparison with contact counts indexed by loaded structure."""
    with msv.demo["pentalanine"] as seed:
        view = seed.extract(structure_indices=SOURCE)
        source_size = seed.player.n_structures
    try:
        prepare(view, source_size)
        return view
    except BaseException:
        view.close()
        raise


def prepare(view, source_size):
    # Local 2 is untested. Local 4 is tested but outside the displayed sample.
    evaluated = [0, 1, 3, 4]
    distances = msm.structure.get_distances(
        view.molsys, selection=[ATOMS[0]], selection_2=[ATOMS[1]], structure_indices=evaluated, pbc=False
    )
    values = puw.get_value(distances, to_unit="angstrom").ravel()
    contacts = msm.Interactions.from_records(
        [
            {
                "structure_index": index,
                "interaction_type": "contact",
                "participants": [{"role": "atom", "atom_indices": [atom]} for atom in ATOMS],
                "measurements": {"distance": float(value)},
            }
            for index, value in zip(evaluated, values, strict=True)
            if value <= CUTOFF
        ],
        n_atoms=view.molsys.get_n_atoms(),
        n_structures=len(SOURCE),
        evaluated_structure_indices=evaluated,
        structure_source_indices=SOURCE,
        source_n_structures=source_size,
        source_id="pentalanine",
        measure_units={"distance": "angstrom"},
        method="molsysmt.structure.get_distances",
        parameters={"pbc": False, "cutoff_angstrom": CUTOFF},
    )
    view.interactions.attach(contacts, name="distance-cutoff", assume_aligned=True)
    view.interactions.add("distance-cutoff", tag="contact", structure_indices=[0, 1, 2, 3])
    groups = msm.get(view.molsys, element="atom", selection=ATOMS, group_index=True)
    report = view.interactions.contact_persistence("contact", group_pair=groups)
    rows = report["frames"]
    view.trajectory_plot.show(
        {"Contacts": [row["count"] for row in rows]},
        tag="contact",
        x_label="Loaded structure",
        y_label="Observations",
        observations=[
            {
                "schema": "pentalanine.contact-timeline@1",
                "source_frames": [row["source_frame"] for row in rows],
                "coverage": [row["status"] for row in rows],
                "atom_indices": ATOMS,
                "parameters": report["parameters"],
            }
        ],
    )
    view.measurements.add_distance([ATOMS[0]], [ATOMS[1]], tag="distance")
    view.set_trajectory_comparison(1)
    view.player.go_to_structure(3)
    view.active_selection.set(ATOMS)
