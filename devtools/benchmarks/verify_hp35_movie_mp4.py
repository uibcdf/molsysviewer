"""Decode the installed HP35 Movie and check it against the retained native PNGs."""

import argparse
import asyncio
import json
import zipfile
from hashlib import sha256
from io import BytesIO
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from devtools.benchmarks.rendering_181l import digest, write_json
from devtools.benchmarks.rendering_181l_cycles_movie import inspect_video
from molsysviewer.viewer._movie_sampling import _MovieSampling
from PIL import Image


async def verify(reference, received, encoder, output):
    archive = reference / "hp35-section.zip"
    png_control = json.loads((reference / "observations.json").read_text())
    mp4_control = json.loads((received / "observations.json").read_text())
    video = received / "hp35-section.mp4"
    result = mp4_control["video"]
    manifest = result["manifest"]
    assert png_control["outcome"] == mp4_control["outcome"] == "passed"
    assert digest(archive) == png_control["archive"]["archive_sha256"]
    assert digest(video) == result["video_sha256"] and video.stat().st_size == result["bytes"]
    assert manifest["encoder"]["codec"] == "libx264"
    assert digest(encoder) == manifest["encoder"]["executable_sha256"]
    assert Path(imageio_ffmpeg.get_ffmpeg_exe()).resolve(strict=True) == encoder.resolve(strict=True)

    sampling = _MovieSampling(6800, 2)
    references = []
    with zipfile.ZipFile(archive) as source:
        original = json.loads(source.read("manifest.json"))
        assert manifest["recipe"] == original["recipe"]
        assert manifest["sampling"] == original["sampling"] == sampling.record()
        for index, row in enumerate(png_control["archive"]["frames"]):
            png = source.read(row["file"])
            capture = mp4_control["captures"][index]
            assert sha256(png).hexdigest() == row["png_sha256"] == capture["png_sha256"]
            assert result["progress"][index]["time_ms"] == sampling.time_ms(index)
            with Image.open(BytesIO(png)) as image:
                assert image.size == (640, 480)
                references.append(np.asarray(image.convert("RGB"), dtype=np.int16))
    assert len(references) == len(mp4_control["captures"]) == sampling.count
    decoded = await inspect_video(encoder, video, sampling, references, manifest, size=(640, 480))
    write_json(
        output,
        decoded
        | {
            "archive_sha256": digest(archive),
            "video_sha256": result["video_sha256"],
            "encoder": manifest["encoder"],
            "sampling": sampling.record(),
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("received", type=Path)
    parser.add_argument("encoder", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    asyncio.run(verify(args.reference, args.received, args.encoder, args.output))
