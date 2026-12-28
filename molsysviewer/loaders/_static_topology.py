"""Shared molecular access for both display projections."""

from typing import Any

import molsysmt as msm


def _atom_attribute(molsys: Any, attribute: str, *, chemical_state: int | None = None) -> Any:
    if attribute in ("atom_name", "atom_type"):
        # Both encoders need the column's missing-value mask before any
        # string coercion. A literal "nan" and a blank are valid labels.
        topology = molsys.topology
        column = topology.atoms.get(attribute) if topology is not None else None
        return None if column is None else column.to_numpy(dtype=object, na_value=None)
    if chemical_state is not None:
        return msm.get(molsys, element="atom", chemical_state=chemical_state, skip_digestion=True, **{attribute: True})
    try:
        return msm.get(
            molsys,
            element="atom",
            skip_digestion=True,
            **{attribute: True},
        )
    except Exception:
        return None


def _state_bonds(molsys, chemical_state):
    states = molsys.chemical_states
    return (
        states.get_bonds(chemical_state="reference" if chemical_state is None else chemical_state)
        if states is not None and states.n_chemical_states > 0
        else None
    )
