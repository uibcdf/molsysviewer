from .._quantity import digest_length_quantity


def digest_grid_spacing(grid_spacing, caller=None):
    if grid_spacing is None:
        return None
    return digest_length_quantity(grid_spacing, "grid_spacing", caller=caller)
