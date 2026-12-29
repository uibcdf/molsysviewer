"""Exercise the public 181L overlay APIs in the same kernel as the Studio input probe."""

import json

import molsysmt as msm
import numpy as np
from molsysviewer.shape_adapters import add_indexed_edges

import molsysviewer as msv


def add_layers(trial, *, comparison):
    """Draw ligand contacts and a synthetic colour scale on the initial 181L view."""
    view = trial.view
    groups = np.asarray(msm.get(view.molsys, element="atom", group_index=True), dtype=int)
    ligand = np.flatnonzero(groups == 165)
    protein = np.flatnonzero(groups < 162)
    if ligand.tolist() != list(range(1299, 1305)):
        raise ValueError("Wrong 181L ligand")
    contacts = msm.structure.get_contacts(
        view.molsys,
        selection=ligand.tolist(),
        selection_2=protein.tolist(),
        threshold="4.5 angstroms",
        pbc=False,
        use_gpu=False,
        cell_list=False,
    )
    xyz = msv.pyunitwizard.get_value(view.get_coordinates(), to_unit="angstroms")[0]
    distances = np.linalg.norm(xyz[ligand, None, :] - xyz[protein][None, :, :], axis=-1)
    np.testing.assert_array_equal(contacts, (distances <= 4.5)[None, :, :])
    pairs = [(int(ligand[a]), int(protein[b])) for a, b in zip(*np.nonzero(contacts[0]), strict=True)]
    lining = sorted({b for _, b in pairs})
    if len(pairs) != 48 or len(lining) != 24:
        raise ValueError("Wrong contact map")
    links = msv.IndexedEdgeGeometry(
        coordinates=(),
        atom_pairs=tuple(pairs),
        atom_index_space="source",
        unit="nm",
        refs=tuple({"id": i} for i in range(len(pairs))),
    )
    add_indexed_edges(view, links, radius="0.008 nm", tag="neighbors")
    view.regions.add(atom_indices=lining, tag="lining", representation="molecular-surface")
    view.annotations.add("Benzene", atom_indices=ligand.tolist(), tag="ring-label")
    ring = view.regions.add(atom_indices=ligand.tolist(), tag="ring", representation="spacefill")
    ring.set_color_by_property(
        [0, 50, None, 100, 50, 0],
        indices=ligand.tolist(),
        element="atom",
        name="Test scale",
        source="Synthetic colour control",
        palette=[0x06263F, 0x239F95, 0xFFDD56],
        value_range=[0, 100],
        missing_color="#9888aa",
    )
    if comparison:
        shift = msv.pyunitwizard.quantity([0.1, -0.2, 0.05], "nm")
        partner = msm.structure.translate(view.molsys, translation=shift)
        view.set_structure_comparison(
            partner,
            label="Translated",
            representation="spacefill",
            sync_cameras=True,
            reference_atom_pairs=[(i, i) for i in range(len(xyz))],
        )
    evidence = dict(view=view.id, pairs=pairs, ring=ligand.tolist(), surface=lining, mask=ring.color_property["mask"])
    (trial.output / "layers.json").write_text(json.dumps(evidence), encoding="utf-8")
