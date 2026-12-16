"""Measure openings, wall highlighting or controller disposal on verified 181L using EGL."""

import argparse
import json
import os
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory, mkdtemp

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from devtools.benchmarks.rendering_181l import (
    E2E,
    JS,
    REFERENCE_ATOMS,
    REFERENCE_XYZ,
    canonical,
    digest,
    origins,
    prepare_publication,
    write_json,
)

BCIF = "d6390fe642fa865bb627635b5da136dacccc1b7ba85a331674d8ed86712344fc"


# Decoded RGBA from the verified stages/native.png and publication-egl pair.
EGL_NATIVE = "3d0c367e0f12f9d8cb814896a6a08a68718b4d8128932149cf32bb938c2acda1"
EGL_FINAL = "982e20a9b2f3af477602932ed5c185c2f42d236b55bd6a7b919b7789b0cac3b0"
EGL_LABELS = "3683c37fb3fc0c25e2c16434666cc32e282576b4bf97bc6d34c1335baa901f97"


def opening(work):
    import gzip

    import molsysmt
    import numpy as np

    import molsysviewer as msv

    path = Path(molsysmt.__file__).parent / "data/bcif_gz/181l.bcif.gz"
    if digest(path) != BCIF:
        raise ValueError("Unexpected compressed 181L input")
    (work / "181l.bcif").write_bytes(gzip.decompress(path.read_bytes()))
    with msv.new_view(str(path)) as view:
        messages = view._build_export_messages()
        atoms = next(m["payload"]["atoms"] for m in messages if m["op"] == "load_molsys_payload")
        xyz = np.asarray(msv.pyunitwizard.get_value(view.get_coordinates(), to_unit="angstrom"), dtype="<f8")
        if (
            sha256(canonical(atoms)).hexdigest() != REFERENCE_ATOMS
            or sha256(xyz.tobytes()).hexdigest() != REFERENCE_XYZ
            or "camera" in view.export_state()["view"]
        ):
            raise ValueError("Unexpected opening scene")
        return {"messages": messages, "sha256": BCIF}


def pixel_digest(path):
    from PIL import Image

    try:
        with Image.open(path) as image:
            if image.format == "PNG" and image.size == (800, 600):
                return sha256(image.convert("RGBA").tobytes()).hexdigest()
    except (OSError, ValueError):
        # The failed capture must survive even if Pillow cannot decode it.
        pass
    return None


def pixel_delta(control, actual):
    """Measure a failed stage relative to the same stage from a verified cycle."""
    import numpy as np
    from PIL import Image

    with Image.open(control) as before, Image.open(actual) as after:
        delta = np.abs(np.asarray(before.convert("RGBA"), dtype="i2") - np.asarray(after.convert("RGBA"), dtype="i2"))
    y, x = np.where(delta.any(axis=2))
    return {
        "pixels": len(x),
        "max_channel_delta": int(delta.max()),
        "bounds_xyxy": [int(x.min()), int(y.min()), int(x.max()), int(y.max())] if len(x) else None,
    }


def check_cycles(work, bundle, *, diagnostic_parent=None, stages=False):
    (data,) = json.loads((bundle / "measurements.json").read_text())
    cycles = data["cycles"]
    if [row["cycle"] for row in cycles] != list(range(1, 31)):
        raise ValueError("Expected 30 consecutive captures")
    suffixes = {"native": "-native", "labels": "-labels", "final": ""} if stages else {"final": ""}

    def paths(row):
        return {name: work / f"cycle-{row['cycle']}{suffix}.png" for name, suffix in suffixes.items()}

    expected = {"native": EGL_NATIVE, "labels": EGL_LABELS, "final": EGL_FINAL} if stages else {"final": EGL_FINAL}
    control = None
    mismatches = []
    for row in cycles:
        hashes = {name: pixel_digest(path) for name, path in paths(row).items()}
        row["rgba_sha256"] = hashes["final"]
        if stages:
            row["stage_rgba_sha256"] = hashes
        if hashes != expected:
            if stages:
                row["first_difference"] = next(name for name in expected if hashes[name] != expected[name])
            if diagnostic_parent is None:
                raise ValueError(f"Cycle {row['cycle']} differs from the 181L EGL publication")
            mismatches.append(row)
        elif control is None:
            control = row

    if stages and control:
        data["control_cycle"] = control["cycle"]
    if mismatches:
        failed = Path(mkdtemp(prefix="failed-181l-", dir=diagnostic_parent))
        if stages and control:
            for path in paths(control).values():
                path.rename(failed / path.name)
        for row in mismatches:
            for name, path in paths(row).items():
                if stages and control and row["stage_rgba_sha256"][name] != expected[name]:
                    reference = failed / paths(control)[name].name
                    detail = pixel_delta(reference, path) if row["stage_rgba_sha256"][name] else {"invalid_png": True}
                    row.setdefault("differences", {})[name] = detail
                path.rename(failed / path.name)
        write_json(failed / "failed.json", data)
        if (bundle / "inputs.json").exists():
            (bundle / "inputs.json").rename(failed / "inputs.json")
        raise ValueError(f"{len(mismatches)} divergent EGL captures. Inspect {failed}")
    if stages:
        paths(control)["native"].rename(bundle / "native.png")
    write_json(bundle / "measurements.json", [data])


def check_gallery(work, bundle):
    import numpy as np
    from PIL import Image

    launches = json.loads((bundle / "measurements.json").read_text())
    if [record["run"] for record in launches] != [1, 2, 3]:
        raise ValueError("Expected three independent gallery launches")
    for record in launches:
        images = []
        for product in ("molsysviewer", "molstar"):
            path = work / f"{product}-{record['run']}.png"
            with Image.open(path) as image:
                if image.size != (800, 600):
                    raise ValueError("Incorrect comparison size")
                rgb = np.array(image.convert("RGB"), dtype=np.int16)
                y, x = np.where((rgb != 255).any(axis=2))
                if not len(x) or min(x.min(), y.min(), 799 - x.max(), 599 - y.max()) < 12:
                    raise ValueError("Blank or cropped comparison")
                record[product]["rgb_sha256"] = sha256(rgb.astype("u1").tobytes()).hexdigest()
                images.append(rgb)
            if record["run"] == 1:
                path.rename(bundle / f"{product}-matched.png")
        record["pixels_over_three"] = int((np.abs(images[0] - images[1]).max(axis=2) > 3).sum())
    write_json(bundle / "measurements.json", launches)


def run(case, root, destination, gpu):
    if destination.exists() or destination.is_symlink():
        raise FileExistsError(destination)
    if not gpu.strip():
        raise ValueError("Specify the expected GPU model")
    with TemporaryDirectory(dir=destination.parent) as scratch:
        work = Path(scratch)
        scene = opening(work) if case == "gallery" else prepare_publication(root, work)
        write_json(work / "scene.json", scene)
        inputs = origins()
        bundle = work / "bundle"
        bundle.mkdir()
        subprocess.run(["npm", "run", "build:harness"], cwd=JS, check=True, timeout=120)
        harness = digest(E2E / "harness.bundle.js")
        subprocess.run(["node", "tests/perf/181l-review.mjs", str(work), case, gpu], cwd=JS, check=True, timeout=600)
        if inputs != origins() or harness != digest(E2E / "harness.bundle.js"):
            raise ValueError("Inputs changed while measuring")
        write_json(
            bundle / "inputs.json",
            {
                "python_inputs": inputs,
                "harness": harness,
                "molstar": json.loads((JS / "node_modules/molstar/package.json").read_text())["version"],
                "scene_sha256": digest(work / "scene.json"),
                "source_sha256": scene["sha256"],
                "coordinates_sha256": REFERENCE_XYZ,
                "atom_table_sha256": REFERENCE_ATOMS,
                "affinity": sorted(os.sched_getaffinity(0)),
            },
        )
        if case in {"reopen", "reopen-gc", "reopen-stages"}:
            check_cycles(work, bundle, diagnostic_parent=destination.parent, stages=case == "reopen-stages")
        elif case == "gallery":
            check_gallery(work, bundle)
        checks = "".join(f"{digest(file)}  {file.name}\n" for file in sorted(bundle.iterdir()))
        (bundle / "SHA256SUMS").write_text(checks)
        bundle.rename(destination)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=["gallery", "hover", "hover60", "reopen", "reopen-gc", "reopen-stages"])
    parser.add_argument("root", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--gpu", required=True)
    args = parser.parse_args()
    run(args.case, args.root, args.destination.absolute(), args.gpu)
