"""Project molecular coordinates through a received Blender perspective camera."""

import math

import numpy as np

BASIS = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]])


def perspective_position(world, matrix, fov, size):
    point = np.linalg.solve(matrix, [*world, 1])
    if point[2] >= 0:
        return None
    width, height = size
    scale = height / (2 * math.tan(fov / 2))
    x = width / 2 - scale * point[0] / point[2]
    y = height / 2 + scale * point[1] / point[2]
    return [x, y] if 0 <= x < width and 0 <= y < height else None
