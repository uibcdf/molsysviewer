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


def check_cycles(work, bundle, *, diagnostic_parent=None):
    from PIL import Image

    (data,) = json.loads((bundle / "measurements.json").read_text())
    if [row["cycle"] for row in data["cycles"]] != list(range(1, 31)):
        raise ValueError("Expected 30 consecutive captures")
    mismatches = []
    for row in data["cycles"]:
        path = work / f"cycle-{row['cycle']}.png"
        with Image.open(path) as image:
            pixels = sha256(image.convert("RGBA").tobytes()).hexdigest()
            if image.size != (800, 600) or pixels != "982e20a9b2f3af477602932ed5c185c2f42d236b55bd6a7b919b7789b0cac3b0":
                if diagnostic_parent is None:
                    raise ValueError(f"Cycle {row['cycle']} differs from the 181L EGL publication")
                mismatches.append(path)
            row["rgba_sha256"] = pixels
    if mismatches:
        # Never publish a failed series. Keep the divergent pixels available
        # for diagnosis when the temporary staging directory is removed.
        failed = Path(mkdtemp(prefix="failed-181l-", dir=diagnostic_parent))
        for path in mismatches:
            path.rename(failed / path.name)
        write_json(failed / "failed.json", data)
        raise ValueError(f"{len(mismatches)} divergent EGL captures. Inspect {failed}")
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
        if case in {"reopen", "reopen-gc"}:
            check_cycles(work, bundle, diagnostic_parent=destination.parent)
        elif case == "gallery":
            check_gallery(work, bundle)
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
        checks = "".join(f"{digest(file)}  {file.name}\n" for file in sorted(bundle.iterdir()))
        (bundle / "SHA256SUMS").write_text(checks)
        bundle.rename(destination)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=["gallery", "hover", "hover60", "reopen", "reopen-gc"])
    parser.add_argument("root", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--gpu", required=True)
    args = parser.parse_args()
    run(args.case, args.root, args.destination.absolute(), args.gpu)
