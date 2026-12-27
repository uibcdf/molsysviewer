"""A frozen reverse-order reference with two explicit camera directions."""


def save_pair(path):
    import molsysmt as msm

    import molsysviewer as msv

    with msv.demo["dialanine"] as view:
        coords = msv.pyunitwizard.get_value(view.get_coordinates(), to_unit="angstroms")[0]
        center = coords.mean(axis=0)
        order = list(reversed(range(len(coords))))
        reference = msm.permute_atoms(view.molsys, order)
        view.camera.set_snapshot(
            {"position": (center + [0, 0, 32]).tolist(), "target": center.tolist(), "up": [0, 1, 0]}
        )
        view.set_structure_comparison(
            reference,
            label="Reordered",
            representation="spacefill",
            reference_atom_pairs=[(old, new) for new, old in enumerate(order)],
            reference_camera={"position": (center + [30, 0, 0]).tolist(), "target": center.tolist(), "up": [0, 1, 0]},
        )
        view.save_session(path)
