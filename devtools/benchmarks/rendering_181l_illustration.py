"""Factorial 181L illustration trial on the frozen selective gallery scene."""

import argparse
import json
from pathlib import Path

INK = dict(threshold=0.33, color=0x24364B, includeTransparent=True)
FILL = dict(ambient=0.80, diffuse=0.20)
PRINT = ("combined", "pearl", "opaque", "pearl_opaque")
TRIALS = {
    "ignored": (None, INK, True),
    "fill": (FILL, None, True),
    "ink": (None, INK, False),
    "combined": (FILL, INK, False),
    "opaque": (FILL, dict(INK, includeTransparent=False), False),
    "pearl": (FILL, dict(INK, color=0xE4ECF6), False),
    "pearl_opaque": (FILL, dict(INK, color=0xE4ECF6, includeTransparent=False), False),
}


def recipe(name):
    fill, outline, ignore = TRIALS[name]
    return dict(fill=fill, outline=outline, ignoreOutline=ignore, scales={"300": 2, "600": 3})


def prepare(workspace, gallery, names=TRIALS):
    source = json.loads((workspace / "selective/fixture.json").read_text())
    base = json.loads((gallery / "selective/layers.json").read_text())
    for name in names:
        path = workspace / name
        path.mkdir()
        case = dict(
            source,
            illustration=recipe(name),
            densities=[300, 600] if name in PRINT else [300],
            control=base["rasters"][0]["png"],
        )
        (path / "fixture.json").write_text(json.dumps(case, separators=(",", ":"), allow_nan=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("gallery", type=Path)
    args = parser.parse_args()
    prepare(args.workspace, args.gallery)
