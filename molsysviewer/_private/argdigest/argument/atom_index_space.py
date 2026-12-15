from ...exceptions import ArgumentError


def digest_atom_index_space(atom_index_space, caller=None):
    if atom_index_space is None or isinstance(atom_index_space, str):
        return atom_index_space
    raise ArgumentError("atom_index_space", value=atom_index_space, caller=caller)
