import numpy as np
import pytest
from molsysviewer._pyunitwizard import puw
from molsysviewer.loaders.json_molsys import serialize_json_molsys

from molsysviewer import demo


def test_json_payload_uses_the_same_canonical_topology_as_array_native():
    from molsysviewer.loaders.array_native_molsys import serialize_array_native_molsys

    view = demo["dialanine"]
    json_payload = serialize_json_molsys(view.molsys)
    array_payload = serialize_array_native_molsys(view.molsys)

    assert json_payload["atoms"] == array_payload.metadata["atoms"]
    assert json_payload["bonds"] == array_payload.metadata["bonds"]


@pytest.mark.parametrize(("name", "count"), [("dialanine", 22), ("pentalanine", 62), ("chicken_villin_HP35", 605)])
def test_capped_peptide_identity_survives_both_transports(name, count):
    import molsysmt as msm
    from molsysviewer.loaders.array_native_molsys import serialize_array_native_molsys

    with demo[name] as original:
        molsys = msm.extract(original.molsys, structure_indices=0)
        expected = msm.get(molsys, element="atom", entity_type=True)
        atoms = serialize_json_molsys(molsys)["atoms"]
        assert atoms == serialize_array_native_molsys(molsys).metadata["atoms"]
        assigned = [atoms["entity_types"][i] for i in atoms["entity_index"]]
        assert assigned == list(expected)
        assert assigned.count("peptide") == count
        assert [t for t, g in zip(assigned, atoms["group_type"]) if g == "terminal capping"] == ["peptide"] * 12


def test_entity_membership_spans_chains_and_survives_missing_assignments():
    import molsysmt as msm
    from molsysviewer.loaders.array_native_molsys import serialize_array_native_molsys

    with demo["1TCD"] as view:
        molsys = view.molsys
        chains = msm.get(molsys, element="atom", chain_index=True)
        for missing in (False, True):
            if missing:
                molecules = molsys.topology.molecules
                molecules["entity_index"] = molecules["entity_index"].astype(object)
                molecules.loc[0, "entity_index"] = None
            expected = msm.get(molsys, element="atom", entity_index=True)
            assert set(expected) == ({None, 0, 1} if missing else {0, 1})
            if not missing:
                assert {c for c, e in zip(chains, expected) if e == 0} == {0, 1}
            assert serialize_json_molsys(molsys)["atoms"]["entity_index"] == expected
            assert serialize_array_native_molsys(molsys).metadata["atoms"]["entity_index"] == expected


def test_json_payload_preserves_coordinates_without_inventing_box_or_time():
    view = demo["dialanine"]
    payload = serialize_json_molsys(view.molsys)
    expected = puw.get_value(view.molsys.structures.coordinates, to_unit="angstroms")

    assert len(payload["structures"]) == view.molsys.structures.n_structures
    np.testing.assert_allclose(payload["structures"][0]["coordinates"], expected[0])
    assert "box" not in payload["structures"][0]
    assert "time" not in payload["structures"][0]


def test_json_payload_preserves_aligned_box_and_time_with_explicit_units():
    view = demo["dialanine"]
    molsys = view.molsys.copy()
    n_structures = molsys.structures.n_structures
    box_nm = np.broadcast_to(np.eye(3) * 3.0, (n_structures, 3, 3)).copy()
    time_ps = np.arange(n_structures, dtype=np.float64) * 0.5
    molsys.structures.box = puw.quantity(box_nm, "nm")
    molsys.structures.time = puw.quantity(time_ps, "ps")

    payload = serialize_json_molsys(molsys)

    np.testing.assert_allclose(payload["structures"][0]["box"], np.eye(3) * 30.0)
    assert [record["time"] for record in payload["structures"]] == time_ps.tolist()


def test_json_payload_rejects_nonfinite_coordinates():
    view = demo["dialanine"]
    molsys = view.molsys.copy()
    coordinates = puw.get_value(molsys.structures.coordinates, to_unit="nm").copy()
    coordinates[0, 0, 0] = np.nan
    molsys.structures.coordinates = puw.quantity(coordinates, "nm")

    with pytest.raises(ValueError, match="coordinates must contain only finite"):
        serialize_json_molsys(molsys)


@pytest.mark.parametrize("level", ["group", "chain"])
@pytest.mark.parametrize("partial", [False, True])
def test_rendering_fallbacks_do_not_declare_native_scope_membership(level, partial):
    from molsysviewer.loaders.array_native_molsys import serialize_array_native_molsys

    view = demo["dialanine"]
    try:
        molsys = view.molsys.copy()
        column = f"{level}_index"
        if partial:
            molsys.topology.atoms[column] = molsys.topology.atoms[column].astype(object)
            molsys.topology.atoms.loc[0, column] = None
        else:
            molsys.topology.atoms[column] = None
        payload = serialize_json_molsys(molsys)
        binary = serialize_array_native_molsys(molsys)
        scopes = payload["atoms"]["unassigned_scope_atoms"]
        assert scopes[level] == ([0] if partial else "all")
        assert scopes["chain" if level == "group" else "group"] == []
        assert scopes == binary.metadata["atoms"]["unassigned_scope_atoms"]
        # These remain usable geometry defaults, not proof of native membership.
        assert payload["atoms"]["residue_index" if level == "group" else "chain_index"][0] == 0
    finally:
        view.close()
