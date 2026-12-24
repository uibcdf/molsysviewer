"""Measure the recovered 181L cut in SwiftShader or ANGLE/EGL and verify its portable figure."""

import argparse
import importlib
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
PYTHON_INPUTS = ("molsysviewer", "molsysviewer.exports", "molsysmt", "molsysmt._rust")
# MolSysMT 8f4fab983, tests/molsysviewer_molsysmt/installed_jupyter_inputs.py
OBSERVER_SHA256 = "67b9faa25a6a35228d2921011f342a37cf4e7b4a3bda4a0bb3c3c2a2877017e6"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":")).encode()


def write_json(path, value):
    path.write_text(json.dumps(value, sort_keys=True, allow_nan=False, indent=2) + "\n")


def manifest(directory, publication=False):
    files = (f"{PUBLICATION}.png", f"{PUBLICATION}.msv", "no-legend.png", *FILES[2:]) if publication else FILES
    return "".join(f"{digest(directory / name)}  {name}\n" for name in files)


def summarize(samples):
    """Keep each orbit independent. Three individual picks cannot estimate p95."""
    if len(samples) != 3:
        raise ValueError("Expected three independent launches")
    timings = ("mountMs", "renderMs", "pickMs")
    if "composition" in samples[0]:
        timings += ("decodeMs", "labelMs", "legendMs", "encodeMs", "totalMs")
    orbits, resources = [], []
    for run, sample in enumerate(samples, 1):
        if sample["run"] != run or len(sample["intervals"]) != 100:
            raise ValueError("Expected 100 draws per launch in launch order")
        for key in ("browser", "renderer", "size", "dpr", "settings", "layers", "rgba_sha256"):
            if sample[key] != samples[0][key]:
                raise ValueError(f"Launch {run} changed {key}")
        if sample.get("composition") != samples[0].get("composition"):
            raise ValueError("Publication composition changed between launches")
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


def coordinate_digest(view):
    import numpy as np

    from molsysviewer import pyunitwizard as puw

    coordinates = np.asarray(puw.get_value(view.get_coordinates(), to_unit="angstrom"), dtype="<f8")
    if coordinates.shape != (1, 1441, 3) or not np.isfinite(coordinates).all():
        raise ValueError("Unexpected 181L coordinates")
    return sha256(coordinates.tobytes()).hexdigest()


def atom_table_digest(view):
    atoms = next(m["payload"]["atoms"] for m in view._build_export_messages() if m["op"] == "load_molsys_payload")
    return sha256(canonical(atoms)).hexdigest()


def scene_identity(view):
    """Bind the measurements to the ordered coordinates and complete restored state."""
    state = view.export_state()
    (region,) = state["regions"]
    (shape,) = [s for s in state["shapes"] if s["op"] == "add_pocket_surface"]
    options = shape["options"]
    anchor = state["annotations"][0]["anchor"]
    if (
        state["view"]["structure_index"] != 0
        or len(set(region["atom_indices"])) != 53
        or region["atom_indices"] != options["atom_indices"]
        or len(options["mouth_atom_indices"]) != 2
        or anchor["identity"] != [["A", "10", "ASP", "O"]]
        or anchor["indices"] != [region["atom_indices"][0]]
    ):
        raise ValueError("Unexpected 181L structure or cavity identity")
    return {
        "state_sha256": sha256(canonical(state)).hexdigest(),
        "coordinates_angstrom_f64le_sha256": coordinate_digest(view),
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
    for name in PYTHON_INPUTS:
        module = sys.modules.get(name)
        if module is None:
            continue
        path = Path(object.__getattribute__(module, "__dict__")["__file__"]).resolve()
        if name.startswith("molsysviewer") and path.parent != ROOT / "molsysviewer":
            raise ValueError(f"Unexpected source of {name}")
        files[name] = {"file": "/".join(path.parts[-2:]), "sha256": digest(path)}
    return files


# The original edited figure is immutable. Its complete state includes the
# provider's shapes, all atom maps, the topology fingerprint and the live cut.
REFERENCE = Path("qualification/pre-1.0/2026-12-15-rendering-181l")
COMPARISON = REFERENCE.parent / "2026-12-15-181l-publication"
FIGURE_SERIES = {
    "originals": (REFERENCE, REFERENCE.with_name(REFERENCE.name + "-egl")),
    "comparison": tuple(
        COMPARISON / (style + suffix) for suffix in ("-egl", "-swift", "2-egl") for style in ("ordinary", "publication")
    ),
}
REFERENCE_STATE = "740447eb997063d1cfe7ebf4afa0c75ef8e1b0f088cafd3adc323d616d2a939c"
REFERENCE_XYZ = "574179d2bed442ecba0c01cb753688e10fde4406fb40cdb7d029c9c60040f951"
REFERENCE_ATOMS = "d1cf1da6e167064297d5bc48277a4eaa9fdb1e41aeff03064292a01f90143e62"
PUBLICATION_CAMERA = {
    "mode": "perspective",
    "fov": math.pi / 4,
    "position": [32, -5, 60],
    "target": [34, 12, 9],
    "up": [-0.24, 1, 0],
}
PUBLICATION = "181L-publication"
KEY = {"items": [{"color": 0x2266CC, "label": "Channel 1 wall"}], "position": "top-left"}


def callouts(mouths):
    """The two ordered atom sets are the wall's saved mouth groups."""
    return [
        ("lining", "Asp10 O", [82], [9, -2, 3]),
        ("mouth-1", "Mouth 1", mouths[0], [-11, 5, 4]),
        ("mouth-2", "Mouth 2", mouths[1], [10, 5, 4]),
    ]


def publication_identity(view):
    """Undo only the declared presentation edits on a detached state for comparison."""
    import numpy as np

    from molsysviewer import pyunitwizard as puw

    scene = scene_identity(view)
    state = view.export_state()
    atom_digest = atom_table_digest(view)
    if scene["coordinates_angstrom_f64le_sha256"] != REFERENCE_XYZ or atom_digest != REFERENCE_ATOMS:
        raise ValueError("Ordered atoms or coordinates differ from the reference")
    if state["legend"] != KEY or scene["camera"] != PUBLICATION_CAMERA:
        raise ValueError("Unexpected publication composition")
    # Project in a second implementation from the stored camera and ordered
    # coordinates. This checks the actual image pass, including the Y flip.
    camera = scene["camera"]
    eye = np.array(camera["position"])
    forward = camera["target"] - eye
    forward = forward / np.linalg.norm(forward)
    right = np.cross(forward, camera["up"])
    right /= np.linalg.norm(right)
    up = np.cross(right, forward)
    focal = 300 / math.tan(camera["fov"] / 2)
    xyz = puw.get_value(view.get_coordinates(), to_unit="angstrom")[0]
    scene["anchors_px"] = []
    labels = state["annotations"]
    for label, (tag, text, indices, offset) in zip(labels, callouts(scene["mouths"]), strict=True):
        vector = xyz[indices].mean(axis=0) - eye
        scale = focal / np.dot(forward, vector)
        scene["anchors_px"].append(
            [float(400 + scale * np.dot(right, vector)), float(300 - scale * np.dot(up, vector))]
        )
        options = label["options"]
        if (
            label["tag"] != tag
            or label["anchor"]["indices"] != indices
            or label["broken"]
            or label["hidden"]
            or options["text"] != text
            or options["offset"] != offset
            or not options["leader_line"]
        ):
            raise ValueError("Unexpected publication annotation")
    scene.update(atom_table_sha256=atom_digest, legend=state["legend"].copy(), callouts=[a["options"] for a in labels])
    state["annotations"] = [
        {**labels[0], "options": {"text": "Channel 1 · Asp10 O", "tag": "lining", "layer_tag": "lining"}}
    ]
    state["legend"]["position"] = "bottom-left"
    state["view"]["camera"] = {"position": [40, 2, 55], "target": [26, 7, 4], "up": [0, 1, 0]}
    for item in state["shapes"] + state["layers"]:
        if item.get("op") in ("add_alpha_sphere_set", "add_triangle_faces") or item["tag"].endswith("-support"):
            if item["hidden"] is not True:
                raise ValueError("Unexpected visible support geometry")
            item["hidden"] = False
    if sha256(canonical(state)).hexdigest() != REFERENCE_STATE:
        raise ValueError("Scientific state or structural cut differs from the reference")
    return scene


def verified_directory(data_root, relative, *, publication=False):
    """Match the bundle and its inventory to this checkout before using either stimulus."""
    reference = data_root / relative
    inventory = {
        name: code
        for code, name in (
            line.split(maxsplit=1) for line in (ROOT / "devguide/development_data.sha256").read_text().splitlines()
        )
    }
    if (
        digest(reference / "SHA256SUMS") != inventory[str(relative / "SHA256SUMS")]
        or manifest(reference, publication) != (reference / "SHA256SUMS").read_text()
    ):
        raise ValueError("Unexpected 181L reference bytes")
    return reference


def prepare_publication(data_root, staging):
    """Recover the cut before changing the camera. Never run a scientific provider."""
    import molsysviewer as msv

    reference = verified_directory(data_root, REFERENCE)
    original = msv.read_figure_evidence(reference / "181L.png")["observation"]
    baseline = original["scene"]
    with msv.load_session(reference / "181L.msv") as view:
        if scene_identity(view) != baseline or baseline["state_sha256"] != REFERENCE_STATE:
            raise ValueError("Unexpected reference scene")
        state = view.export_state()
        view.camera.set_snapshot(PUBLICATION_CAMERA.copy())
        # Only one face mesh was saved. Show both openings symmetrically
        # through their actual wall clips and two atom-anchored callouts.
        for shape in state["shapes"]:
            if shape["op"] in ("add_alpha_sphere_set", "add_triangle_faces"):
                view.shapes.hide(shape["tag"])
        view.annotations.delete("lining")
        for tag, text, indices, offset in callouts(baseline["mouths"]):
            view.annotations.add(
                text,
                tag=tag,
                atom_indices=indices,
                offset=offset,
                leader_line=True,
                leader_line_style="solid",
                label_style={"size_em": 1.25, "background": True, "background_opacity": 1.0, "color": "#FFFFFF"},
            )
        view.scene.set_legend([("Channel 1 wall", 0x2266CC)], position=KEY["position"])
        expected = publication_identity(view)
        view.save_session(staging / "scene.msv")
    with msv.load_session(staging / "scene.msv") as view:
        if publication_identity(view) != expected:
            raise ValueError("Publication session changed on reload")
        return dict(
            sha256=original["source_sha256"],
            camera=expected["camera"],
            section=baseline["sections"][0],
            tag=baseline["provider_tag"],
            atoms=baseline["lining"],
            mouths=baseline["mouths"],
            legend=KEY["items"],
            region=state["regions"][0]["tag"],
            alphas=[0.72],
            redrawn=True,
            messages=view._build_export_messages(),
        )


def check_pixels(png, without_legend, composition, scene):
    """Check the actual key and the uncluttered image margins on both devices."""
    import numpy as np
    from PIL import Image

    with Image.open(png) as image, Image.open(without_legend) as control:
        if image.size != (800, 600) or control.size != image.size:
            raise ValueError("Unexpected publication size")
        rgb = np.array(image.convert("RGB"))
        base = np.array(control.convert("RGB"))
    key = composition["legend"]
    x, y = key["x"], key["y"]
    right, bottom = x + math.ceil(key["width"]), y + math.ceil(key["height"])
    if (x, y) != (24, 24) or not (180 <= right <= 244 and 66 <= bottom <= 84):
        raise ValueError("Unexpected legend bounds")
    delta = (rgb != base).any(axis=2)
    text_area = np.s_[y + 10 : bottom - 10, x + 40 : right - 6]
    changed_text = delta[text_area] & np.all(rgb[text_area] > 200, axis=2)
    delta[y:bottom, x:right] = False
    if delta.any() or np.any(base[y:bottom, x:right] != base[0, 0]):
        raise ValueError("Legend overlaps the molecule or altered unrelated pixels")
    chip = rgb[y + 17 : y + 34, x + 15 : x + 33]
    if np.all(chip == [34, 102, 204], axis=2).sum() < 180 or changed_text.sum() < 150:
        raise ValueError("Missing legend swatch or text")
    border = (rgb != rgb[0, 0]).any(axis=2)
    border[12:-12, 12:-12] = False
    if border.any():
        raise ValueError("Clipped publication image")
    for item, name, projected in zip(
        composition["labels"], ("Asp10 O", "Mouth 1", "Mouth 2"), scene["anchors_px"], strict=True
    ):
        if not math.dist(item["anchor"], projected) <= 1:
            raise ValueError("Wrong projected annotation position")
        x, y = map(round, item["anchor"])
        if item["text"] != name or not (16 < x < 784 and 16 < y < 584):
            raise ValueError("Wrong label or anchor")
        if bytes(rgb[y, x]).hex() != item["color"][1:]:
            raise ValueError("Missing anchor in the published image")
        end_x, end_y = item["end"]
        columns = slice(end_x + 6, end_x + 90) if x < end_x else slice(end_x - 90, end_x - 6)
        label = rgb[end_y - 10 : end_y + 11, columns]
        color = list(bytes.fromhex(item["color"][1:]))
        if np.all(label == color, axis=2).sum() < 150:
            raise ValueError("Missing callout text in the published image")


def verify(directory, *, same_inputs=False):
    import molsysviewer as msv

    publication = (directory / f"{PUBLICATION}.png").is_file()
    stem = PUBLICATION if publication else "181L"
    if (directory / "SHA256SUMS").read_text() != manifest(directory, publication):
        raise ValueError("Benchmark files differ from the manifest")
    data = json.loads((directory / "measurements.json").read_text())
    samples = data["launches"]
    summary = summarize(samples)
    if summary != json.loads((directory / "summary.json").read_text()):
        raise ValueError("Summary differs from raw measurements")
    record = msv.read_figure_evidence(directory / f"{stem}.png")
    if record["rgba_sha256"] != samples[0]["rgba_sha256"] or record["size_px"] != [800, 600]:
        raise ValueError("Decoded reference changed")
    with msv.load_session(directory / f"{stem}.msv") as view:
        scene = publication_identity(view) if publication else scene_identity(view)
    if publication:
        check_pixels(directory / f"{stem}.png", directory / "no-legend.png", samples[0]["composition"], scene)
    if record["observation"] != observation(scene, data):
        raise ValueError("Restored state differs from the producer's observation")
    if same_inputs and data["python_inputs"] != origins():
        raise ValueError("The independent reader loaded different Python inputs")
    return summary


def verify_installed(data_root, pair_path, observer, *, series=None, same_inputs=False):
    """Replay frozen figures with a verified wheel pair in the actual reader process."""
    if not sys.flags.isolated:
        raise RuntimeError("Use python -I for installed recovery")
    source = observer.read_bytes()
    if sha256(source).hexdigest() != OBSERVER_SHA256:
        raise ValueError("Unexpected MolSysMT observer SHA-256")
    with TemporaryDirectory() as scratch:
        # Execute exactly the reviewed bytes. Keep the raw, path-bearing records private.
        script = Path(scratch) / "installed_jupyter_inputs.py"
        script.write_bytes(source)
        guard = runpy.run_path(str(script))
        receipt = guard["read_pair_receipt"](pair_path)
        if receipt["schema"] != "molsysmt.installed-wheel-pair@1":
            raise ValueError("Expected a wheel pair")
        pair = guard["InstalledPair"](receipt)
        required = (*PYTHON_INPUTS, "molsysviewer.widget")
        for name in required:
            importlib.import_module(name)
        start = pair.record_loaded(Path(scratch) / "start.json", required_modules=required)
        inputs = {}
        for name in PYTHON_INPUTS:
            entry = start["modules"][name]
            inputs[name] = {"file": "/".join(Path(entry["origin"]).parts[-2:]), "sha256": entry["sha256"]}

        figures = {}
        controls = FIGURE_SERIES[series] if series else (*FIGURE_SERIES["originals"], *FIGURE_SERIES["comparison"])
        for relative in controls:
            directory = verified_directory(data_root, relative, publication=relative.name.startswith("publication"))
            verify(directory)
            recorded = json.loads((directory / "measurements.json").read_text())["python_inputs"]
            if recorded.keys() != inputs.keys():
                raise ValueError(f"Unexpected producer module list in {relative}")
            figures[str(relative)] = {"different_inputs": sorted(k for k in inputs if inputs[k] != recorded[k])}
        end = pair.record_loaded(Path(scratch) / "end.json", baseline=start, required_modules=required)

    matched = all(not row["different_inputs"] for row in figures.values())
    if same_inputs and not matched:
        raise ValueError("The independent reader loaded different Python inputs")
    return {
        "wheel_sha256": {k: v["sha256"] for k, v in receipt["packages"].items()},
        "observer_sha256": OBSERVER_SHA256,
        "runtime_sha256": end["runtime"]["sha256"],
        "loaded_before": len(start["loaded_modules"]),
        "loaded_after": len(end["loaded_modules"]),
        "python_inputs": inputs,
        "same_inputs": matched,
        "verified_figures": figures,
    }


def observation(scene, data):
    first = data["launches"][0]
    extra = {}
    if "composition" in first:
        extra = {"variant": PUBLICATION, "reference_state_sha256": REFERENCE_STATE, "composition": first["composition"]}
    return {
        "schema": "molsysviewer.rendering-181l@1",
        **extra,
        "source_sha256": data["source_sha256"],
        "scene": scene,
        "renderer": first["renderer"],
        "settings": first["settings"],
    }


def run(data_root, destination, *, gpu=None, publication=False):
    if gpu is not None and not gpu.strip():
        raise ValueError("Specify the expected GPU model")
    if destination.exists() or destination.is_symlink():
        raise FileExistsError(destination)
    if not __debug__:
        raise RuntimeError("The surface fixture requires Python assertions")
    with TemporaryDirectory(dir=destination.parent) as work:
        staging = Path(work)
        bundle = staging / "bundle"
        if publication:
            write_json(staging / "scenes.json", {"wall": prepare_publication(data_root, staging)})
        else:
            fixture = runpy.run_path(str(E2E / "surface-replay-fixture.py"))
            fixture["receive"](data_root, staging / "scenes.json", wall_session=staging / "scene.msv")
        import molsysviewer as msv

        wall = json.loads((staging / "scenes.json").read_text())["wall"]
        with msv.load_session(staging / "scene.msv") as view:
            if canonical(view._build_export_messages()) != canonical(wall["messages"]):
                raise ValueError("The browser payload differs from the frozen session")
            scene = publication_identity(view) if publication else scene_identity(view)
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

    publication = "section" in wall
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
        if publication:
            check_pixels(path.with_suffix(".png"), staging / f"no-legend-{run_id}.png", sample["composition"], scene)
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
        identity = publication_identity if publication else scene_identity
        if identity(view) != scene or origins() != inputs:
            raise ValueError("The session or Python inputs changed during measurement")
        view.export.figure_bundle(
            bundle,
            stem=PUBLICATION if publication else "181L",
            filename=staging / "launch-1.png",
            observation=observation(scene, data),
            description=(
                "181L OpenCASTp channel 1, publication view with mouth centroids and Asp10 O."
                if publication
                else "181L OpenCASTp channel 1, ordinary Mol* image pass from the recovered cut."
            ),
        )
    if publication:
        (staging / "no-legend-1.png").rename(bundle / "no-legend.png")
    (staging / "interactive.png").rename(bundle / "interactive.png")
    write_json(bundle / "measurements.json", data)
    write_json(bundle / "summary.json", summary)
    (bundle / "SHA256SUMS").write_text(manifest(bundle, publication))


def collection_budget(reference):
    """Use the measured cold mount, orbit and post-capture cost as the reference."""
    samples = json.loads((reference / "measurements.json").read_text())["launches"]
    summary = summarize(samples)
    if not samples[0].get("expectedGpu"):
        raise ValueError("Collection comparisons require the hardware reference")
    return {
        "cold_ms": round(1.5 * max(row["mountMs"] for row in samples), 2),
        "warm_ms": round(6 * max(row["p95_ms"] for row in summary["orbits"]), 2),
        "webgl_bytes": round(1.25 * max(row["afterCapture"] for row in summary["webgl_bytes"])),
        "rss_kib": 2 * max(row["browserRssKiB"]["afterOrbit"] for row in samples),
    }


def collection_inputs(reference, count):
    """Each view gets its own system and a distinguishable camera."""
    from contextlib import ExitStack

    import molsysviewer as msv

    with ExitStack() as stack:
        views = [stack.enter_context(msv.load_session(reference / "181L.msv")) for _ in range(count)]
        if len({id(view.molsys) for view in views}) != count:
            raise ValueError("The benchmark requires independent molecular systems")
        scenes = []
        for index, view in enumerate(views):
            identity = scene_identity(view)
            if identity["coordinates_angstrom_f64le_sha256"] != REFERENCE_XYZ:
                raise ValueError("The input coordinates have changed")
            camera = identity["camera"]
            if index:
                camera["position"][0] += index
                view.camera.set_snapshot(camera)
            scenes.append(
                {
                    "messages": view._build_export_messages(),
                    "camera": camera,
                    "frame": identity["frame"],
                    "atoms": view.molsys.get_n_atoms(),
                    "tag": identity["provider_tag"],
                    "region": view.export_state()["regions"][0]["tag"],
                    "lining": identity["lining"],
                }
            )
        return scenes


def trajectory_inputs(count):
    """Use distinct local frames of the same nonconsecutive source selection."""
    from contextlib import ExitStack

    import molsysviewer as msv

    with ExitStack() as stack:
        seed = stack.enter_context(msv.demo["pentalanine"])
        scenes = []
        for index in range(count):
            view = stack.enter_context(seed.extract(structure_indices=[0, 8, 3]))
            frame = index % 3
            view.player.go_to_structure(frame)
            camera = {"position": [index, 0, 45], "target": [0, 0, 0], "up": [0, 1, 0]}
            view.camera.set_snapshot(camera)
            messages = view._build_export_messages()
            payload = next(msg["payload"] for msg in messages if msg["op"] == "load_molsys_payload")
            if len(payload["structures"]) != 3 or view.molsys.get_n_atoms() != 62:
                raise ValueError("Unexpected pentalanine trajectory")
            scenes.append(
                {
                    "messages": messages,
                    "frame": frame,
                    "atoms": 62,
                    "camera": camera,
                    "coordinates": payload["structures"][frame]["coordinates"],
                }
            )
        return scenes


def collection_summary(report, budget):
    """Check scene correctness and teardown before comparing costs."""
    rows = report["draws"]
    if len(rows) < 2 or report["remaining_canvases"] or report["retired_live"]:
        raise ValueError(
            f"Incomplete draws or retained controllers: {len(rows)} draws, "
            f"{report['remaining_canvases']} canvases, {report['retired_live']} controllers"
        )
    for row in rows:
        if not (
            row["correct"]
            and math.isfinite(row["elapsed_ms"])
            and row["elapsed_ms"] > 0
            and row["contexts"] > 0
            and row["bytes"] > 0
        ):
            raise ValueError("Invalid collection draw")
    times = sorted(row["elapsed_ms"] for row in rows[1:] if not row.get("opening"))
    warm = sorted(row["elapsed_ms"] for row in rows[1:] if row["hit"])
    peak = max(row["bytes"] for row in rows)
    if len(times) != report["cycles"] and peak <= budget["webgl_bytes"]:
        raise ValueError("Incomplete collection sequence")
    if report["strategy"] == "reopen" and len(rows) != 2 * report["cycles"]:
        raise ValueError("Missing collection openings")
    if {row["index"] for row in rows} != set(range(report["count"])) and peak <= budget["webgl_bytes"]:
        raise ValueError("The sequence missed a view")
    rss = [sample["rssKiB"] for sample in report["memory"] if sample["rssKiB"] is not None]

    def p95(values):
        return values[math.ceil(len(values) * 0.95) - 1]

    return {
        "switches": len(times),
        "completed": len(times) == report["cycles"],
        "first_ms": rows[0]["elapsed_ms"],
        "median_ms": median(times),
        "p95_ms": p95(times),
        "warm_p95_ms": p95(warm) if warm else None,
        "peak_contexts": max(row["contexts"] for row in rows),
        "peak_webgl_bytes": peak,
        "peak_rss_kib": max(rss, default=None),
        "settled_rss_kib": report["memory"][-1]["rssKiB"],
        "within_memory": peak <= budget["webgl_bytes"] and bool(rss) and max(rss) <= budget["rss_kib"],
        "within_cold": rows[0]["elapsed_ms"] <= budget["cold_ms"],
        "within_warm": p95(warm) <= budget["warm_ms"] if warm else None,
    }


def run_collection(reference, destination, *, strategy, count, cycles, gpu, trajectory=False):
    if destination.exists() or destination.is_symlink():
        raise FileExistsError(destination)
    if count not in (1, 2, 10) or cycles < max(1, count - 1) or (strategy == "reopen" and count == 1):
        raise ValueError("Select 1, 2 or 10 independent views and at least one cycle")
    verify(reference, same_inputs=True)
    sample = json.loads((reference / "measurements.json").read_text())["launches"][0]
    if sample["expectedGpu"] != gpu:
        raise ValueError("The reference used a different renderer")
    budget = collection_budget(reference)
    with TemporaryDirectory(dir=destination.parent) as scratch:
        work = Path(scratch)
        bundle = work / "bundle"
        bundle.mkdir()
        scenes = trajectory_inputs(count) if trajectory else collection_inputs(reference, count)
        write_json(work / "scene.json", {"scenes": scenes, "strategy": strategy, "cycles": cycles, "budget": budget})
        subprocess.run(["npm", "run", "build:harness"], cwd=JS, check=True, timeout=120)
        harness = digest(E2E / "harness.bundle.js")
        subprocess.run(
            ["node", "tests/perf/181l-review.mjs", str(work), "collection", gpu], cwd=JS, check=True, timeout=600
        )
        if harness != digest(E2E / "harness.bundle.js"):
            raise ValueError("The harness changed during the measurement")
        (report,) = json.loads((bundle / "measurements.json").read_text())
        if report["browser"] != sample["browser"] or report["renderer"] != sample["renderer"]:
            raise ValueError("The browser or device changed")
        write_json(bundle / "summary.json", collection_summary(report, budget))
        write_json(
            bundle / "inputs.json",
            {
                "reference": digest(reference / "SHA256SUMS"),
                "scene_sha256": digest(work / "scene.json"),
                "python_inputs": origins(),
                "harness": harness,
                "budget": budget,
                "count": count,
                "strategy": strategy,
                "cycles": cycles,
                "fixture": "pentalanine[0,8,3]" if trajectory else "181L",
            },
        )
        (bundle / "SHA256SUMS").write_text(
            "".join(f"{digest(path)}  {path.name}\n" for path in sorted(bundle.iterdir()))
        )
        bundle.rename(destination)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    measure = commands.add_parser("run")
    measure.add_argument("data_root", type=Path)
    measure.add_argument("destination", type=Path)
    measure.add_argument(
        "--publication", action="store_true", help="Reframe the frozen edited wall and compose its key"
    )
    measure.add_argument(
        "--gpu", metavar="MODEL", help="Require this renderer substring using ANGLE/EGL at 1920 × 1080"
    )
    check = commands.add_parser("verify")
    collection = commands.add_parser("collection")
    collection.add_argument("reference", type=Path)
    collection.add_argument("destination", type=Path)
    collection.add_argument("--gpu", required=True)
    collection.add_argument("--strategy", choices=["resident", "restore", "cache", "reopen"], required=True)
    collection.add_argument("--count", type=int, required=True)
    collection.add_argument("--cycles", type=int, default=30)
    collection.add_argument("--trajectory", action="store_true", help="Use the pentalanine [0, 8, 3] control")
    check.add_argument("directory", type=Path)
    check.add_argument("--same-inputs", action="store_true")
    installed = commands.add_parser("verify-installed", help="Replay the eight fixed controls using python -I")
    installed.add_argument("data_root", type=Path)
    installed.add_argument("--pair", type=Path, required=True)
    installed.add_argument("--observer", type=Path, required=True)
    installed.add_argument("--output", type=Path, required=True)
    installed.add_argument("--series", choices=FIGURE_SERIES, help="Limit the check to one producer's native build")
    installed.add_argument("--same-inputs", action="store_true")
    args = parser.parse_args()
    if args.command == "verify-installed":
        report = verify_installed(
            args.data_root, args.pair, args.observer, series=args.series, same_inputs=args.same_inputs
        )
        with args.output.open("x") as stream:
            stream.write(json.dumps(report, sort_keys=True, indent=2) + "\n")
        sys.exit(0)
    sys.path.insert(0, str(ROOT))
    if args.command == "run":
        run(args.data_root, args.destination.absolute(), gpu=args.gpu, publication=args.publication)
    elif args.command == "collection":
        run_collection(
            args.reference,
            args.destination.absolute(),
            strategy=args.strategy,
            count=args.count,
            cycles=args.cycles,
            gpu=args.gpu,
            trajectory=args.trajectory,
        )
    else:
        print(json.dumps(verify(args.directory, same_inputs=args.same_inputs)))
