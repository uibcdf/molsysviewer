"""Cross-language golden inputs from live MolSys instances."""

import base64
import json
from importlib.resources import files

import molsysmt as msm
import numpy as np
from molsysviewer.loaders.array_native_molsys import serialize_array_native_molsys

import molsysviewer as msv


def buffers(views):
    return [base64.b64encode(view).decode("ascii") for view in views]


def paired(system, state=None):
    old = serialize_array_native_molsys(system, chemical_state=state)
    new = serialize_array_native_molsys(system, chemical_state=state, topology_buffer_limit=2**24)
    assert new.metadata["topology"]["version"] == 2
    assert old.metadata["structural_arrays"] == new.metadata["structural_arrays"]
    assert old.buffers == new.buffers
    return dict(old=old.metadata, new=new.metadata, topology=buffers(new.topology_buffers), axes=buffers(old.buffers))


cases = {}
with msv.demo["dialanine"] as demo:
    cases["capped"] = paired(demo.molsys)
    with msv.View() as repeated:
        repeated.load([demo.molsys, demo.molsys], multiple=True, structure_indices=[[0], [0]])
        molsys = repeated.molsys
        top = molsys.topology
        top.chains["chain_id"] = ["A"] * len(top.chains)
        n = molsys.get_n_atoms()
        top.atoms["chain_index"] = [0] * (n // 2) + [1] * (n // 2)
        top.atoms.loc[3, "chain_index"] = None
        top.atoms.loc[5, "group_index"] = None
        top.atoms.loc[0, "atom_name"] = "αβ"
        top.atoms.loc[1, "atom_name"] = ""
        top.atoms.loc[2, "atom_name"] = None
        top.atoms.loc[3, "atom_name"] = "nan"
        top.atoms.loc[4, "atom_type"] = None
        top.groups.loc[2, "group_name"] = None
        top.molecules.loc[0, "entity_index"] = None
        cases["repeated"] = paired(molsys)
        atoms = cases["repeated"]["old"]["atoms"]
        assert atoms["atom_name"][:4] == ["αβ", "", None, "nan"]
        assert atoms["element_symbol"][4] is None
        assert atoms["unassigned_scope_atoms"] == {"group": [5], "chain": [3]}
        assert atoms["chain_index"][0] != atoms["chain_index"][-1]
        assert atoms["chain_id"][0] == atoms["chain_id"][-1] == "A"

with msv.demo["pentalanine"] as demo:
    with msv.new_view(demo.molsys, selection=[6, 2, 4, 1], structure_indices=[8, 0, 3]) as subset:
        molsys = subset.molsys
        source = subset.load_blocks[0]
        assert source["atom_map"]["runs"] == [[1, 0, 2], [4, 2, 1], [6, 3, 1]]
        np.testing.assert_array_equal(
            msm.pyunitwizard.get_value(molsys.structures.coordinates, to_unit="nm"),
            msm.pyunitwizard.get_value(demo.molsys.structures.coordinates, to_unit="nm")[[8, 0, 3]][:, [1, 2, 4, 6]],
        )
        assert source["structure_map"]["runs"] == [[8, 0, 1], [0, 1, 1], [3, 2, 1]]
        molsys.structures.box = msm.pyunitwizard.quantity(np.stack([np.eye(3) * i for i in (4, 3, 5)]), "nm")
        molsys.structures.time = msm.pyunitwizard.quantity([8.0, 0.0, 3.0], "ns")
        states = molsys.chemical_states
        state = states.append_state()
        states.add_bonds([[0, 2], [1, 3]], chemical_state=state)
        msm.set(molsys, element="bond", chemical_state=state, bond_order=[2, 1])
        msm.set(molsys, element="atom", chemical_state=state, formal_charge=[0, -1, 1, 0])
        cases["ordered"] = paired(molsys, state)
        assert cases["ordered"]["old"]["atoms"]["formal_charge"] == [0, -1, 1, 0]
        assert cases["ordered"]["old"]["bonds"]["indexB"] == [2, 3]
        assert cases["ordered"]["old"]["bonds"]["order"] == [2, 1]

# Alternate coordinates belong to Structures. Both transports display the
# same canonical sites and must leave the source alternatives intact.
pdb = str(files("molsysmt.data.pdb").joinpath("1bnf.pdb"))
molsys = msm.convert(pdb, to_form="molsysmt.MolSys", get_missing_bonds=False)
alternates = molsys.structures.alternate_location[0]
xyz = msm.pyunitwizard.get_value(alternates[480]["coordinates"], to_unit="angstrom").copy()
cases["1bnf"] = paired(molsys)
assert len(alternates) == 24 and alternates[480]["location_id"].tolist() == ["A", "B"]
np.testing.assert_array_equal(msm.pyunitwizard.get_value(alternates[480]["coordinates"], to_unit="angstrom"), xyz)
assert cases["1bnf"]["old"]["atoms"]["atom_id"][480] == 481
cases["1bnf"]["canonical"] = xyz[0].tolist()
print(json.dumps(cases, allow_nan=False))
