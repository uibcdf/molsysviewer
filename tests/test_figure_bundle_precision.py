"""The receipt must cover the producer's precision, including the low byte."""

import subprocess
import sys
import zlib

import pytest

import molsysviewer as msv
from tests._png_samples import rgb_png


def test_missing_pillow_rejects_figure_before_creating_the_bundle(tmp_path):
    code = """
import sys
from pathlib import Path

import molsysviewer as msv
from molsysviewer._private.exceptions import LibraryNotFoundError

sys.modules["PIL"] = None
root = Path(sys.argv[1])
with msv.demo["dialanine"] as view:
    try:
        view.export.figure_bundle(root / "bundle", observation={"schema": "test.precision@1"})
    except LibraryNotFoundError as error:
        assert "Pillow" in str(error)
    else:
        raise AssertionError("Bundle accepted a missing backend")
    assert not root.exists()
    assert view.molsys.get_n_atoms() == 22
"""
    subprocess.run([sys.executable, "-B", "-c", code, str(tmp_path / "new")], check=True, timeout=60)


def test_rgb16_producer_low_bits_survive_and_are_verified(tmp_path):
    observation = {"schema": "test.precision@1"}
    pngs = []
    with msv.demo["dialanine"] as view:
        for red in (4608, 4609):
            source = tmp_path / f"{red}.png"
            original = rgb_png(bits=16, red=red)
            source.write_bytes(original)
            png = view.export.figure_bundle(
                tmp_path / str(red), filename=source, observation=observation, description="16-bit intensity"
            )
            saved = png.read_bytes()
            assert source.read_bytes() == original
            assert saved[24:26] == bytes([16, 2])
            # Read the unfiltered sample independently of the bundle reader.
            start = saved.index(b"IDAT") + 4
            assert zlib.decompress(saved[start:]) == b"\x00" + red.to_bytes(2, "big") + b"\x00\x34\x00\x56"
            assert msv.read_figure_evidence(png)["observation"] == observation
            pngs.append(png)
    first, second = pngs
    records = [msv.read_figure_evidence(png) for png in pngs]
    assert records[0]["png_sha256"] != records[1]["png_sha256"]
    # Substitute the second valid IDAT and CRC while retaining the first receipt.
    a, b = first.read_bytes(), second.read_bytes()
    first.write_bytes(a[: a.index(b"IDAT") - 4] + b[b.index(b"IDAT") - 4 :])
    with pytest.raises(ValueError, match="pixels"):
        msv.read_figure_evidence(first)


def test_legacy_bundle_and_invalid_producer_input(tmp_path):
    source = tmp_path / "plot.png"
    observation = {"schema": "test.precision@1"}
    with msv.demo["dialanine"] as view:
        source.write_bytes(rgb_png())
        saved = view.export.figure_bundle(tmp_path / "old", filename=source, observation=observation)
        assert msv.read_figure_evidence(saved)["schema"] == "molsysviewer.figure-bundle@1"
        original = rgb_png(bits=16, red=4608)
        source.write_bytes(original[:-1])
        with pytest.raises(ValueError, match="PNG"):
            view.export.figure_bundle(tmp_path / "broken", filename=source, observation=observation)
    assert not (tmp_path / "broken").exists()
