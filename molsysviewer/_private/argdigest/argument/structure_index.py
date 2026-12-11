import numpy as np

from ...exceptions import ArgumentError

functions_with_boolean = (
    "molsysmt.basic.get.get",
    "molsysviewer.viewer.get",
    "molsysmt.basic.compare.compare",
    "molsysmt.basic.iterator.__init__",
    "iterators.__init__",
)

#: A movie keyframe may set the structure or leave it alone, and `None` is how it says the
#: latter. Every other caller here means an index into the loaded structures.
_OPTIONAL_STRUCTURE_INDEX_CALLERS = frozenset(
    {
        "molsysviewer.viewer.movie.add_keyframe",
        "molsysviewer.viewer.movie.add_structure_sweep",
    }
)


def digest_structure_index(structure_index, caller=None):
    """Checks if `structure_index` has the expected type and value.

    Parameters
    ----------
    structure_index : Any
        The `structure_index` argument for digestion.
    caller: str, optional
        Name of the function or method that is being digested.

    .. _PEP 484:
        https://www.python.org/dev/peps/pep-0484/#the-any-type

    Returns
    -------
    bool
        Either True or False when caller is `get`.

    Raises
    -------
    ArgumentError
        If the given `structure_index` has not of the correct type or value.
    """

    if caller and caller.endswith(".set_trajectory_comparison"):
        if structure_index is None or isinstance(structure_index, (int, np.integer)):
            return structure_index
        raise ArgumentError(
            "structure_index", value=structure_index, caller=caller, message="Supply a valid reference index."
        )
    if (
        caller in _OPTIONAL_STRUCTURE_INDEX_CALLERS or (caller and caller.startswith("molsysviewer.interactions."))
    ) and structure_index is None:
        return None

    if caller is not None:
        if caller.endswith(functions_with_boolean):
            if isinstance(structure_index, bool):
                return structure_index
            else:
                raise ArgumentError("structure_index", value=structure_index, caller=caller, message=None)

    if isinstance(structure_index, (int, np.int64)):
        return structure_index

    raise ArgumentError("structure_index", value=structure_index, caller=caller, message=None)
