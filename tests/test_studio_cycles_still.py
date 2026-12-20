"""Check the preview boundary before a Cycles image reaches Studio."""

from hashlib import sha256

import pytest
from molsysviewer._private.cycles_still import studio_cycles_still
from PIL import Image


def test_completed_cycles_image_verifies_pixels_and_captured_camera(tmp_path):
    png = tmp_path / "scene.png"
    Image.new("RGBA", (8, 6), (41, 84, 160, 180)).save(png)
    digest = sha256(png.read_bytes()).hexdigest()
    matrix = [[1, 0, 0, 2], [0, 1, 0, 3], [0, 0, 1, 5], [0, 0, 0, 1]]
    receipt = {
        "schema": "molsysviewer.cycles-cpu-still@1",
        "device": "CPU",
        "engine": "CYCLES",
        "size_px": [8, 6],
        "camera": "Publication",
        "camera_world": matrix,
        "png_sha256": digest,
        "source": {"pdb_id": "181L", "source_frame": 0},
    }
    result = studio_cycles_still(png, receipt)
    assert result["camera_world"] == matrix and result["camera"] == "Publication"
    assert result["source_frame"] == 0 and result["device"] == "CPU"
    assert result["image_sha256"] == digest and result["image_data_uri"].startswith("data:image/png;base64,iVBOR")
    with pytest.raises(ValueError, match="camera receipt"):
        studio_cycles_still(png, receipt | {"camera_world": [[0] * 4] * 4})
    with pytest.raises(ValueError, match="identify the OptiX device"):
        studio_cycles_still(png, receipt | {"schema": "molsysviewer.cycles-gpu-still@1", "device": "GPU"})
    Image.new("RGBA", (8, 6), (40, 84, 160, 180)).save(png)
    with pytest.raises(ValueError, match="does not match"):
        studio_cycles_still(png, receipt)
