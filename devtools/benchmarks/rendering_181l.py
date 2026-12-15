"""Measure the recovered 181L cut in SwiftShader or ANGLE/EGL and verify its portable figure."""

import argparse
import json
import math
import os
import platform
import runpy
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]
JS = ROOT / "molsysviewer/js"
E2E = JS / "tests/e2e"
FILES = ("181L.msv", "181L.png", "interactive.png", "measurements.json", "summary.json")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":")).encode()


def write_json(path, value):
    path.write_text(json.dumps(value, sort_keys=True, allow_nan=False, indent=2) + "\n")


def manifest(directory):
    return "".join(f"{digest(directory / name)}  {name}\n" for name in FILES)


def summarize(samples):
    """Keep each orbit independent. Three individual picks cannot estimate p95."""
    if len(samples) != 3:
        raise ValueError("Expected three independent launches")
    timings = ("mountMs", "renderMs", "pickMs")
    orbits, resources = [], []
    for run, sample in enumerate(samples, 1):
        if sample["run"] != run or len(sample["intervals"]) != 100:
            raise ValueError("Expected 100 draws per launch in launch order")
        for key in ("browser", "renderer", "size", "dpr", "settings", "layers", "rgba_sha256"):
            if sample[key] != samples[0][key]:
                raise ValueError(f"Launch {run} changed {key}")
        gpu = samples[0].get("expectedGpu")
        renderer = sample["renderer"]
        if gpu:
            software = ("swiftshader", "llvmpipe", "softpipe", "lavapipe", "software")
            if gpu not in renderer or any(word in renderer.lower() for word in software):
                raise ValueError("The requested GPU was unavailable")
        elif "SwiftShader" not in renderer:
            raise ValueError("The software reference requires SwiftShader")
        size = [1920, 1080] if gpu else [800, 600]
        if gpu != sample.get("expectedGpu") or sample["size"] != size or sample["dpr"] != 1:
            raise ValueError("Unexpected renderer or viewport")
        intervals = sample["intervals"]
        for value in intervals + [sample[key] for key in timings]:
            if type(value) not in (float, int) or not math.isfinite(value) or value <= 0:
                raise ValueError("Invalid timing sample")
        orbits.append({"median_ms": median(intervals), "p95_ms": sorted(intervals)[94]})
        totals = {}
        for stage in ("before", "afterCapture", "afterOrbit"):
            counts = sample["webglBytes"][stage]
            if any(type(v) is not int or v < 0 for v in counts.values()) or not counts.get("texture"):
                raise ValueError("Invalid WebGL resource counts")
            totals[stage] = sum(counts.values())
        resources.append(totals)
    return {
        "orbits": orbits,
        "webgl_bytes": resources,
        "medians": {key: median(s[key] for s in samples) for key in timings},
    }


def scene_identity(view):
    """Bind the measurements to the ordered coordinates and complete restored state."""
    import numpy as np

    from molsysviewer import pyunitwizard as puw

    state = view.export_state()
    (region,) = state["regions"]
    (shape,) = [s for s in state["shapes"] if s["op"] == "add_pocket_surface"]
    options = shape["options"]
    coordinates = np.asarray(puw.get_value(view.get_coordinates(), to_unit="angstrom"), dtype="<f8")
    anchor = state["annotations"][0]["anchor"]
    if (
        coordinates.shape != (1, 1441, 3)
        or not np.isfinite(coordinates).all()
        or state["view"]["structure_index"] != 0
        or len(set(region["atom_indices"])) != 53
        or region["atom_indices"] != options["atom_indices"]
        or len(options["mouth_atom_indices"]) != 2
        or anchor["identity"] != [["A", "10", "ASP", "O"]]
        or anchor["indices"] != [region["atom_indices"][0]]
    ):
        raise ValueError("Unexpected 181L structure or cavity identity")
    return {
        "state_sha256": sha256(canonical(state)).hexdigest(),
        "coordinates_angstrom_f64le_sha256": sha256(coordinates.tobytes()).hexdigest(),
        "frame": state["view"]["structure_index"],
        "camera": state["view"]["camera"],
        "provider_tag": shape["tag"],
        "lining": region["atom_indices"],
        "mouths": options["mouth_atom_indices"],
        "annotation": anchor,
        "grid": options["grid"],
        "sections": state["sections"],
    }


def origins():
    """Fingerprint the Python entry points and loaded native extension in each process."""
    files = {}
    for name in ("molsysviewer", "molsysviewer.exports", "molsysmt", "molsysmt._rust"):
        module = sys.modules.get(name)
        if module is None:
            continue
        path = Path(object.__getattribute__(module, "__dict__")["__file__"]).resolve()
        if name.startswith("molsysviewer") and path.parent != ROOT / "molsysviewer":
            raise ValueError(f"Unexpected source of {name}")
        files[name] = {"file": "/".join(path.parts[-2:]), "sha256": digest(path)}
    return files


def verify(directory, *, same_inputs=False):
    import molsysviewer as msv

    if (directory / "SHA256SUMS").read_text() != manifest(directory):
        raise ValueError("Benchmark files differ from the manifest")
    data = json.loads((directory / "measurements.json").read_text())
    samples = data["launches"]
    summary = summarize(samples)
    if summary != json.loads((directory / "summary.json").read_text()):
        raise ValueError("Summary differs from raw measurements")
    record = msv.read_figure_evidence(directory / "181L.png")
    if record["rgba_sha256"] != samples[0]["rgba_sha256"] or record["size_px"] != [800, 600]:
        raise ValueError("Decoded reference changed")
    with msv.load_session(directory / "181L.msv") as view:
        scene = scene_identity(view)
    if record["observation"] != observation(scene, data):
        raise ValueError("Restored state differs from the producer's observation")
    if same_inputs and data["python_inputs"] != origins():
        raise ValueError("The independent reader loaded different Python inputs")
    print(json.dumps(summary))


def observation(scene, data):
    first = data["launches"][0]
    return {
        "schema": "molsysviewer.rendering-181l@1",
        "source_sha256": data["source_sha256"],
        "scene": scene,
        "renderer": first["renderer"],
        "settings": first["settings"],
    }


def run(data_root, destination, *, gpu=None):
    if gpu is not None and not gpu.strip():
        raise ValueError("Specify the expected GPU model")
    if destination.exists() or destination.is_symlink():
        raise FileExistsError(destination)
    if not __debug__:
        raise RuntimeError("The surface fixture requires Python assertions")
    with TemporaryDirectory(dir=destination.parent) as work:
        staging = Path(work)
        bundle = staging / "bundle"
        fixture = runpy.run_path(str(E2E / "surface-replay-fixture.py"))
        fixture["receive"](data_root, staging / "scenes.json", wall_session=staging / "scene.msv")
        import molsysviewer as msv

        wall = json.loads((staging / "scenes.json").read_text())["wall"]
        with msv.load_session(staging / "scene.msv") as view:
            if canonical(view._build_export_messages()) != canonical(wall["messages"]):
                raise ValueError("The browser payload differs from the frozen session")
            scene = scene_identity(view)
        inputs = origins()
        command = ["npm", "run", "probe:surface-replay", "--", "--baseline", str(staging)]
        if gpu:
            command.append(gpu)
        subprocess.run(
            command,
            cwd=JS,
            check=True,
            timeout=1800,
        )
        publish(staging, bundle, wall, inputs, scene, gpu)
        subprocess.run([sys.executable, "-B", __file__, "verify", str(bundle), "--same-inputs"], check=True)
        bundle.rename(destination)


def publish(staging, bundle, wall, inputs, scene, gpu):
    from PIL import Image

    import molsysviewer as msv

    samples = []
    for run_id in range(1, 4):
        path = staging / f"launch-{run_id}"
        sample = json.loads(path.with_suffix(".json").read_text())
        if sample.get("expectedGpu") != gpu:
            raise ValueError("The browser received a different device request")
        with Image.open(path.with_suffix(".png")) as image:
            rgba = image.convert("RGBA")
            if image.size != (800, 600) or all(low == high for low, high in rgba.getextrema()[:3]):
                raise ValueError("Invalid 181L reference image")
            sample["rgba_sha256"] = sha256(rgba.tobytes()).hexdigest()
        samples.append(sample)
    summary = summarize(samples)
    data = {
        "launches": samples,
        "source_sha256": wall["sha256"],
        "python_inputs": inputs,
        "platform": platform.platform(),
        "python": platform.python_version(),
        "affinity": sorted(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else None,
        "node": subprocess.check_output(["node", "--version"], text=True).strip(),
        "molstar": json.loads((JS / "node_modules/molstar/package.json").read_text())["version"],
        "test_bundles": {name: digest(E2E / name) for name in ("harness.bundle.js", "surface-replay.probe.js")},
    }
    with msv.load_session(staging / "scene.msv") as view:
        if scene_identity(view) != scene or origins() != inputs:
            raise ValueError("The session or Python inputs changed during measurement")
        view.export.figure_bundle(
            bundle,
            stem="181L",
            filename=staging / "launch-1.png",
            observation=observation(scene, data),
            description="181L OpenCASTp channel 1, ordinary Mol* image pass from the recovered cut.",
        )
    (staging / "interactive.png").rename(bundle / "interactive.png")
    write_json(bundle / "measurements.json", data)
    write_json(bundle / "summary.json", summary)
    (bundle / "SHA256SUMS").write_text(manifest(bundle))


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    measure = commands.add_parser("run")
    measure.add_argument("data_root", type=Path)
    measure.add_argument("destination", type=Path)
    measure.add_argument(
        "--gpu", metavar="MODEL", help="Require this renderer substring using ANGLE/EGL at 1920 × 1080"
    )
    check = commands.add_parser("verify")
    check.add_argument("directory", type=Path)
    check.add_argument("--same-inputs", action="store_true")
    args = parser.parse_args()
    if args.command == "run":
        run(args.data_root, args.destination.absolute(), gpu=args.gpu)
    else:
        verify(args.directory, same_inputs=args.same_inputs)
