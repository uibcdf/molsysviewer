"""Synthetic contacts on four copies of the same 1TCD structure, shared by tests and print controls."""

import molsysmt as msm
from molsysviewer.demo import demo

import molsysviewer as msv


def make_interface_view(*, second_relation_frame=0, source_frames=None):
    """Parallel cross-chain observations on real TcTIM axes, with known coverage."""
    with demo["1TCD"] as source:
        view = msv.new_view(source.molsys, structure_indices=[0, 0, 0, 0])
    chain_a, next_a, chain_b = msm.get(
        view.molsys, element="group", selection=[0, 1, 249], atom_index=True, skip_digestion=True
    )
    records = [
        {
            "structure_index": frame,
            "interaction_type": "hydrophobic_contact",
            "participants": [
                {"role": "atom", "atom_indices": [a]},
                {"role": "atom", "atom_indices": [b]},
            ],
            "measurements": {"distance": distance},
        }
        for (a, b), distance, frame in zip(
            [(chain_a[0], chain_b[0]), (chain_a[0], chain_b[0]), (chain_a[1], chain_b[0]), (chain_a[0], next_a[0])],
            [0.3, 0.31, 0.35, 0.4],
            [0, 0, second_relation_frame, 0],
            strict=True,
        )
    ]
    result = msm.Interactions.from_records(
        records,
        n_atoms=view.molsys.get_n_atoms(),
        n_structures=4,
        evaluated_structure_indices=[0, 1, 3],
        source_n_structures=max(source_frames) + 1 if source_frames else None,
        structure_source_indices=source_frames,
        method="interface_fixture",
        parameters={"synthetic": True, "coordinates": "four copies of 1TCD structure 0"},
        measure_units={"distance": "nm"},
    )
    view.interactions.attach(result, name="contacts", assume_aligned=True)
    view.interactions.add("contacts", tag="interface", structure_indices=[0, 1, 2])
    return view
