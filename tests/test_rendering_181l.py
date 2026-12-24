"""Offline controls and opt-in recovery of the shared 181L benchmark."""

import json
import os
import shutil
from pathlib import Path

import pytest
from devtools.benchmarks.rendering_181l import run, summarize


def test_collection_measurement_rejects_incomplete_or_retained_runs():
    from devtools.benchmarks.rendering_181l import collection_summary

    budget = {"cold_ms": 100, "warm_ms": 20, "webgl_bytes": 50, "rss_kib": 100}
    draw = {"correct": True, "elapsed_ms": 10, "contexts": 1, "bytes": 30, "hit": False}
    report = {
        "strategy": "restore",
        "count": 2,
        "cycles": 2,
        "draws": [{**draw, "index": index} for index in (0, 1, 0)],
        "memory": [{"rssKiB": 60}],
        "remaining_canvases": 0,
        "retired_live": 0,
    }
    assert collection_summary(report, budget)["completed"]
    with pytest.raises(ValueError, match="Incomplete"):
        collection_summary({**report, "draws": report["draws"][:2]}, budget)
    with pytest.raises(ValueError, match="retained"):
        collection_summary({**report, "retired_live": 1}, budget)
    with pytest.raises(ValueError, match="Invalid"):
        collection_summary({**report, "draws": [{**draw, "correct": False}, *report["draws"]]}, budget)
    report["draws"][1]["bytes"] = 60
    report["draws"].pop()
    rejected = collection_summary(report, budget)
    assert not rejected["completed"] and not rejected["within_memory"]


def test_publication_rejects_swapped_session_missing_key_and_wrong_anchor(tmp_path):
    from devtools.benchmarks.rendering_181l import PUBLICATION, REFERENCE, check_pixels, manifest, verify
    from PIL import Image

    import molsysviewer as msv

    root = os.environ.get("MOLSYSVIEWER_RENDERING_DATA")
    result = os.environ.get("MOLSYSVIEWER_PUBLICATION")
    if not root or not result:
        pytest.skip("Select the 181L shared data root and a publication result")
    source = Path(result)
    verify(source)
    png = source / f"{PUBLICATION}.png"
    scene = msv.read_figure_evidence(png)["observation"]["scene"]
    control = source / "no-legend.png"
    composition = json.loads((source / "measurements.json").read_text())["launches"][0]["composition"]
    with pytest.raises(ValueError, match="swatch"):
        check_pixels(control, control, composition, scene)
    # Remove the same area in both versions to isolate text from the overlay delta guard.
    blank, baseline = tmp_path / "blank.png", tmp_path / "baseline.png"
    for area, error in [((64, 34, 208, 65), "swatch"), ((626, 335, 710, 356), "callout")]:
        for path, output in [(png, blank), (control, baseline)]:
            with Image.open(path) as image:
                image.paste(image.getpixel((0, 0)), area)
                image.save(output)
        with pytest.raises(ValueError, match=error):
            check_pixels(blank, baseline, composition, scene)
    composition["labels"][0]["anchor"][0] += 3
    with pytest.raises(ValueError, match="projected"):
        check_pixels(png, control, composition, scene)
    # A valid outer inventory must not let a different, equally valid MSV through.
    wrong = shutil.copytree(source, tmp_path / "wrong")
    shutil.copyfile(Path(root) / REFERENCE / "181L.msv", wrong / f"{PUBLICATION}.msv")
    (wrong / "SHA256SUMS").write_text(manifest(wrong, publication=True))
    with pytest.raises(ValueError, match="Session SHA-256"):
        verify(wrong)


@pytest.mark.parametrize("mutation", ["camera_normal", "invert"])
def test_consistently_reopened_publication_rejects_a_different_cut(tmp_path, mutation):
    from devtools.benchmarks.rendering_181l import prepare_publication, publication_identity

    import molsysviewer as msv

    if not (root := os.environ.get("MOLSYSVIEWER_RENDERING_DATA")):
        pytest.skip("Set MOLSYSVIEWER_RENDERING_DATA to the shared data root for the 181L recovery test")
    wall = prepare_publication(Path(root), tmp_path)
    changed = tmp_path / "wrong.msv"
    with msv.load_session(tmp_path / "scene.msv") as view:
        scene = publication_identity(view)
        assert scene["sections"] == [wall["section"]]
        assert scene["annotation"]["indices"] == [82]
        (section,) = view.scene.sections()
        if mutation == "camera_normal":
            camera = scene["camera"]
            section.set_normal([p - t for p, t in zip(camera["position"], camera["target"], strict=True)])
        else:
            section.set_invert(True)
        wrong = view.export_state()
        view.save_session(changed)
    with msv.load_session(changed) as reopened:
        assert reopened.export_state() == wrong
        assert wrong["view"]["camera"] == scene["camera"]
        assert wrong["sections"] != scene["sections"]
        with pytest.raises(ValueError, match="reference"):
            publication_identity(reopened)


def launches():
    return [
        {
            "run": run_id,
            "browser": "test",
            "renderer": "SwiftShader",
            "size": [800, 600],
            "dpr": 1,
            "settings": {"illumination": False},
            "layers": [{"clips": 2}],
            "rgba_sha256": "a" * 64,
            "mountMs": 50 * run_id,
            "pickMs": 3 * run_id,
            "renderMs": 200 * run_id,
            "intervals": [i * run_id for i in range(100, 0, -1)],
            "webglBytes": {
                stage: {"texture": 1024, "attribute": 10 * i}
                for i, stage in enumerate(("before", "afterCapture", "afterOrbit"))
            },
        }
        for run_id in (1, 2, 3)
    ]


def test_nearest_rank_uses_each_complete_orbit_and_only_medians_for_single_events():
    assert summarize(launches()) == {
        "orbits": [
            {"median_ms": 50.5, "p95_ms": 95},
            {"median_ms": 101, "p95_ms": 190},
            {"median_ms": 151.5, "p95_ms": 285},
        ],
        "medians": {"mountMs": 100, "pickMs": 6, "renderMs": 400},
        "webgl_bytes": [{"before": 1024, "afterCapture": 1034, "afterOrbit": 1044}] * 3,
    }


@pytest.mark.parametrize("value", [float("nan"), float("inf"), 0, -1, True])
def test_orbit_rejects_invalid_measurements(value):
    samples = launches()
    samples[1]["intervals"][39] = value
    with pytest.raises(ValueError, match="timing"):
        summarize(samples)


@pytest.mark.parametrize("key", ["renderer", "browser", "size", "dpr", "settings", "layers", "rgba_sha256"])
def test_incompatible_runs_are_never_combined(key):
    samples = launches()
    samples[-1][key] = None
    with pytest.raises(ValueError, match=key):
        summarize(samples)


def test_missing_launch_or_draw_fails():
    samples = launches()
    with pytest.raises(ValueError, match="independent"):
        summarize(samples[:2])
    samples[1]["intervals"].pop()
    with pytest.raises(ValueError, match="100 draws"):
        summarize(samples)


def test_missing_textures_fail():
    samples = launches()
    del samples[0]["webglBytes"]["afterCapture"]["texture"]
    with pytest.raises(ValueError, match="WebGL"):
        summarize(samples)


def test_run_preserves_existing_evidence(tmp_path):
    with pytest.raises(FileExistsError):
        run(tmp_path, tmp_path)


def test_gpu_launches_require_the_requested_renderer_and_full_resolution():
    samples = launches()
    for sample in samples:
        sample.update(expectedGpu="RTX 2080 Ti", renderer="ANGLE (NVIDIA GeForce RTX 2080 Ti)")
    with pytest.raises(ValueError, match="viewport"):
        summarize(samples)
    for sample in samples:
        sample["size"] = [1920, 1080]
    assert len(summarize(samples)["orbits"]) == 3
    samples[0]["expectedGpu"] = "other device"
    with pytest.raises(ValueError, match="GPU"):
        summarize(samples)


@pytest.mark.parametrize("renderer", ["SwiftShader", "llvmpipe", "software rasterizer"])
def test_gpu_request_rejects_software_even_if_the_name_matches(renderer):
    samples = launches()
    for sample in samples:
        sample.update(expectedGpu=renderer, renderer=renderer, size=[1920, 1080])
    with pytest.raises(ValueError, match="GPU"):
        summarize(samples)


def test_review_refuses_missing_cycles_and_a_legend_free_reopen(tmp_path):
    from devtools.benchmarks.rendering_181l import verify, write_json
    from devtools.benchmarks.rendering_181l_review import check_cycles

    if not (result := os.environ.get("MOLSYSVIEWER_PUBLICATION")):
        pytest.skip("Select an 181L publication bundle to check the reopened figure")
    source = Path(result)
    verify(source)
    bundle = tmp_path / "bundle"
    bundle.mkdir()
    rows = [{"cycle": i} for i in range(1, 31)]
    report = bundle / "measurements.json"
    write_json(report, [{"cycles": rows[1:]}])
    with pytest.raises(ValueError, match="30 consecutive"):
        check_cycles(tmp_path, bundle)
    write_json(report, [{"cycles": rows}])
    shutil.copyfile(source / "no-legend.png", tmp_path / "cycle-1.png")
    with pytest.raises(ValueError, match="Cycle 1 differs"):
        check_cycles(tmp_path, bundle)
    for row in rows[1:]:
        shutil.copyfile(source / "no-legend.png", tmp_path / f"cycle-{row['cycle']}.png")
    with pytest.raises(ValueError, match="30 divergent"):
        check_cycles(tmp_path, bundle, diagnostic_parent=tmp_path)
    (diagnostic,) = tmp_path.glob("failed-181l-*")
    assert (diagnostic / "cycle-11.png").read_bytes() == (source / "no-legend.png").read_bytes()
    assert len(json.loads((diagnostic / "failed.json").read_text())["cycles"]) == 30
    assert not (diagnostic / "SHA256SUMS").exists()


def test_gallery_refuses_a_clipped_matched_export(tmp_path):
    from devtools.benchmarks.rendering_181l import PUBLICATION, verify, write_json
    from devtools.benchmarks.rendering_181l_review import check_gallery
    from PIL import Image

    if not (result := os.environ.get("MOLSYSVIEWER_PUBLICATION")):
        pytest.skip("Select an 181L publication bundle for the cropping control")
    source = Path(result)
    verify(source)
    bundle = tmp_path / "bundle"
    bundle.mkdir()
    write_json(bundle / "measurements.json", [{"run": i, "molsysviewer": {}} for i in range(1, 4)])
    with Image.open(source / f"{PUBLICATION}.png") as image:
        clipped = Image.new("RGB", (800, 600), "white")
        clipped.paste(image, (0, -30))
        clipped.save(tmp_path / "molsysviewer-1.png")
    with pytest.raises(ValueError, match="cropped"):
        check_gallery(tmp_path, bundle)


def test_reopen_localizes_first_changed_stage_without_losing_the_control(tmp_path):
    from devtools.benchmarks.rendering_181l import PUBLICATION, verify, write_json
    from devtools.benchmarks.rendering_181l_review import EGL_FINAL, EGL_NATIVE, check_cycles, pixel_digest
    from PIL import Image

    if not (result := os.environ.get("MOLSYSVIEWER_PUBLICATION")):
        pytest.skip("Select the EGL 181L publication bundle for the per-stage comparison")
    source = Path(result)
    verify(source)
    png = source / f"{PUBLICATION}.png"
    if pixel_digest(png) != EGL_FINAL:
        pytest.skip("This control requires EGL publication pixels")
    bundle = tmp_path / "bundle"
    bundle.mkdir()
    rows = [{"cycle": i} for i in range(1, 31)]
    write_json(bundle / "measurements.json", [{"cycles": rows}])
    shutil.copyfile(source / "measurements.json", bundle / "inputs.json")
    native = source.parent / "stages/native.png"
    assert pixel_digest(native) == EGL_NATIVE
    for row in rows:
        stem = f"cycle-{row['cycle']}"
        for suffix, path in (("-native", native), ("-labels", source / "no-legend.png"), ("", png)):
            shutil.copyfile(path, tmp_path / f"{stem}{suffix}.png")
    for name in ("1-labels", "1", "11-native", "20"):
        path = tmp_path / f"cycle-{name}.png"
        with Image.open(path) as image:
            changed = image.convert("RGBA")
        r, g, b, a = changed.getpixel((15, 19))
        changed.putpixel((15, 19), (r ^ 1, g, b, a))
        changed.save(path)
    (tmp_path / "cycle-24-native.png").write_bytes(b"partial PNG")
    with pytest.raises(ValueError, match="4 divergent"):
        check_cycles(tmp_path, bundle, diagnostic_parent=tmp_path, stages=True)
    (failed,) = tmp_path.glob("failed-181l-*")
    report = json.loads((failed / "failed.json").read_text())
    assert report["control_cycle"] == 2
    bad = {r["cycle"]: r for r in report["cycles"] if "first_difference" in r}
    assert {k: v["first_difference"] for k, v in bad.items()} == {1: "labels", 11: "native", 20: "final", 24: "native"}
    assert bad[1]["differences"]["final"] == {"pixels": 1, "max_channel_delta": 1, "bounds_xyxy": [15, 19, 15, 19]}
    assert bad[24]["differences"] == {"native": {"invalid_png": True}}
    assert (failed / "cycle-2.png").read_bytes() == png.read_bytes()
    assert (failed / "inputs.json").read_bytes() == (source / "measurements.json").read_bytes()
    assert len(list(failed.glob("*.png"))) == 15
    assert not (failed / "SHA256SUMS").exists()


def test_paired_polling_needs_both_scenes_complete_sweeps_and_matching_cameras():
    from devtools.benchmarks.rendering_181l_review import summarize_polling

    if not (directory := os.environ.get("MOLSYSVIEWER_PUBLICATION")):
        pytest.skip("Select the EGL publication and sibling polling bundle")
    bundle = Path(directory).parent / "polling"
    runs = json.loads((bundle / "measurements.json").read_text())
    assert summarize_polling(runs) == json.loads((bundle / "summary.json").read_text())
    with pytest.raises(ValueError, match="four independent"):
        summarize_polling(runs[:-1])
    scene = runs[1]["tctim"]
    trial = scene["trials"][0]
    for table, field, value, reason in (
        (runs[1], "rates", [30, 60], "Unbalanced"),
        (scene, "pose", runs[0]["wall"]["pose"], "Incompatible"),
        (trial["motion"], "moves", trial["motion"]["moves"][:-1], "Incomplete"),
        (trial["idle"], "hover", [12.3], "unexpected idle"),
        (trial["motion"], "hits", 0, "Incomplete"),
        (trial["idle"], "cpuSeconds", float("nan"), "Invalid time"),
        (trial["motion"], "smPercent", [{"device": 0, "sm": -1}] * 3, "GPU"),
    ):
        before = table[field]
        table[field] = value
        with pytest.raises(ValueError, match=reason):
            summarize_polling(runs)
        table[field] = before
    trial["motion"]["cpuSeconds"] = trial["motion"]["smPercent"] = None
    row = summarize_polling(runs)["tctim-60-motion"]
    assert row["cpu_percent"] is None and row["sm_percent"] is None


def test_recover_tctim_benchmark_session_and_require_both_chains(tmp_path):
    import runpy

    from devtools.benchmarks.rendering_181l import digest, write_json
    from devtools.benchmarks.rendering_181l_review import TCTIM_RECIPE, check_tctim

    import molsysviewer as msv

    if not (directory := os.environ.get("MOLSYSVIEWER_PUBLICATION")):
        pytest.skip("Select the EGL publication and sibling TcTIM bundle")
    source = Path(directory).parent / "tctim-orbit"
    inputs = json.loads((source / "inputs.json").read_text())
    assert inputs["recipe_sha256"] == digest(TCTIM_RECIPE)
    observation = inputs["observation"]
    recipe = runpy.run_path(str(TCTIM_RECIPE))
    shutil.copyfile(source / "interface.msv", tmp_path / "interface.msv")
    with msv.load_session(tmp_path / "interface.msv") as view:
        assert recipe["scientific_record"](view, "interface") == observation
        assert recipe["recalculate"](view, observation) < 2e-5
    bundle = tmp_path / "result"
    bundle.mkdir()
    launches = json.loads((source / "measurements.json").read_text())
    for row in launches:
        shutil.copyfile(source / "interface.png", tmp_path / f"tctim-{row['run']}.png")
    for table, field, change, reason in (
        (launches[1]["picks"][0], "atom", launches[1]["picks"][1]["atom"], "pick"),
        (launches[2], "intervals", [16.0] * 99, "timing"),
        (launches[0]["settings"]["multiSample"], "sampleLevel", 2, "view"),
    ):
        original = table[field]
        table[field] = change
        write_json(bundle / "measurements.json", launches)
        with pytest.raises(ValueError, match=reason):
            check_tctim(tmp_path, bundle, observation)
        table[field] = original
    write_json(bundle / "measurements.json", launches)
    check_tctim(tmp_path, bundle, observation)
    assert (bundle / "summary.json").read_bytes() == (source / "summary.json").read_bytes()


@pytest.mark.parametrize("view", ["ordinary", "publication"])
def test_msv_to_first_wall_highlight(view):
    """Cold and reused programs must pick the same wall through the original section."""
    from devtools.benchmarks.rendering_181l import (
        COMPARISON,
        PUBLICATION,
        REFERENCE,
        REFERENCE_ATOMS,
        REFERENCE_XYZ,
        digest,
        verified_directory,
    )

    import molsysviewer as msv

    if not (root := os.environ.get("MOLSYSVIEWER_RENDERING_DATA")):
        pytest.skip("Select the shared 181L session and first pick measurements")
    publication = view == "publication"
    source = verified_directory(
        Path(root), COMPARISON / "publication-egl" if publication else REFERENCE, publication=publication
    )
    stem = PUBLICATION if publication else "181L"
    session = digest(source / f"{stem}.msv")
    scene = msv.read_figure_evidence(source / f"{stem}.png")["observation"]["scene"]
    folder = (Path(root) / REFERENCE.parent) / "2026-12-16-181l-open-egl"

    def read(case):
        return json.loads((folder / f"{view}-{case}/result.json").read_text())

    target = read("target")
    point = (949, 520) if publication else (1162, 333)
    assert (target["pt"]["x"], target["pt"]["y"]) == point
    assert target["pt"]["label"] == [82]
    assert target["pt"]["lining"] == target["clicked"] == scene["lining"]
    assert len(set(target["clicked"])) == 53
    assert target["mouths"] == scene["mouths"] and len(scene["mouths"]) == target["pt"]["layer"]["count"] == 2
    assert target["msv"] == session and target["state"] == scene["state_sha256"]
    assert target["xyz"] == REFERENCE_XYZ and target["atomTable"] == REFERENCE_ATOMS
    assert target["applied"]["atoms"] == 1441
    for key in ("position", "target", "up"):
        assert target["applied"]["pose"][key] == pytest.approx(scene["camera"][key], abs=1e-5)
    (section,) = scene["sections"]
    assert target["cut"] == section
    assert len(target["clips"]) == 10
    for clip in target["clips"]:
        assert clip["count"] == 1 and clip["invert"] == section["invert"]
        assert clip["point"] == pytest.approx([v * 10 for v in section["point"]], abs=1e-4)
        x, y, z, w = clip["rotation"]
        normal = [2 * (x * y - z * w), 1 - 2 * (x * x + z * z), 2 * (y * z + x * w)]
        assert normal == pytest.approx(section["normal"], abs=1e-5)

    for repeat in "abc":
        previous = None
        for suffix in ("", "-next", "-reuse"):
            item = read(repeat + suffix)
            for key in (
                "msv",
                "messages",
                "state",
                "xyz",
                "atomTable",
                "cut",
                "clips",
                "mouths",
                "pt",
                "clicked",
                "applied",
            ):
                assert item[key] == target[key]
            assert item["changed"] >= 10
            assert item["info"]["viewport"] == [1920, 1080] and item["info"]["dpr"] == 1
            assert {entry["gpu"] for entry in item["mem"]["framebuffers"]} == {1}
            assert item["cacheBefore"] == (previous if suffix == "-reuse" else 0)
            previous = item["cacheAfter"]
            assert previous > 0
            elapsed = item["elapsed"]
            page = item["page"]
            assert 0 < elapsed["loaded"] <= elapsed["exported"] <= elapsed["encoded"] <= elapsed["fromPython"]
            assert elapsed["fromPython"] <= elapsed["decoded"] <= elapsed["mounted"] <= elapsed["request"]
            assert elapsed["request"] <= elapsed["hit"] <= elapsed["mark"]
            assert page["start"] == 0 < page["controller"] <= page["messages"] <= page["applied"]
            assert page["applied"] <= page["pointer"] <= page["hit"] <= page["mark"] <= page["read"]
            assert page["read"] <= page["exit"] <= page["empty"] <= page["clear"]
