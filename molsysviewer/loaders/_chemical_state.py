"""Validation for a view's static chemical-state projection."""

from numbers import Integral

from .._private.exceptions import ArgumentError


def projection_state_index(chemical_state):
    """Normalize the display selector, keeping ``None`` for the reference policy."""
    if chemical_state is None or isinstance(chemical_state, str) and chemical_state == "reference":
        return None
    if isinstance(chemical_state, Integral) and not isinstance(chemical_state, bool) and chemical_state >= 0:
        return int(chemical_state)
    raise ArgumentError(
        "chemical_state", value=chemical_state, message=" Use 'reference' or a nonnegative state index."
    )


def require_projection_state(molsys, index):
    """Verify an explicit index before adopting or serializing a system."""
    if index is None:
        return
    states = None if molsys is None else molsys.chemical_states
    if states is None or index >= states.n_chemical_states:
        raise ArgumentError("chemical_state", value=index, message=" The loaded system has no such chemical state.")
