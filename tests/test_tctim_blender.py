"""Protect the native cartoon's binary visibility mask during transfer."""

import numpy as np
import pytest
from devtools.benchmarks.rendering_tctim_blender import _opaque_faces


def _native_buffers(alpha):
    positions = np.arange(18, dtype="<f4").reshape(-1, 3)
    normals = np.ones_like(positions)
    faces = np.array([[3, 1, 5], [4, 2, 0]], dtype="<u4")
    colors = np.full((6, 4), 255, dtype=np.uint8)
    colors[:, 3] = alpha
    return positions, normals, faces, colors


def test_tctim_transfer_compacts_only_the_opaque_cartoon_triangles():
    buffers = _native_buffers([0, 255, 0, 255, 0, 255])
    positions, normals, faces, colors = _opaque_faces(*buffers)
    expected = [1, 3, 5]
    np.testing.assert_array_equal(positions, buffers[0][expected])
    np.testing.assert_array_equal(normals, buffers[1][expected])
    np.testing.assert_array_equal(faces, [[1, 0, 2]])
    np.testing.assert_array_equal(colors, buffers[3][expected])


@pytest.mark.parametrize("alpha", ([0, 255, 0, 255, 0, 0], [0, 128, 0, 128, 0, 128]))
def test_tctim_transfer_refuses_to_guess_a_mixed_or_fractional_mask(alpha):
    with pytest.raises(ValueError, match="binary mask per triangle"):
        _opaque_faces(*_native_buffers(alpha))
