"""Independently verify the 181L print comparison, including the transparent PNGs."""

import json
import os
from pathlib import Path

import numpy as np
import pytest
from devtools.benchmarks.rendering_181l import COMPARISON, REFERENCE, digest, publication_identity


def _read(path):
    return json.loads(path.read_text())


@pytest.fixture(scope="module")
def printing():
    if not (data := os.environ.get("MOLSYSVIEWER_RENDERING_DATA")):
        pytest.skip("Select the shared 181L session and print records")
    import molsysviewer as msv

    directory = Path(data) / REFERENCE.parent / "2026-12-18-181l-print-egl"
    source = Path(data) / COMPARISON / "publication-egl"
    identity = _read(directory / "identity.json")
    session = source / "181L-publication.msv"
    assert identity["session"] == digest(session)
    assert identity["source"] == digest(source / "181L-publication.png")
    with msv.load_session(session) as view:
        scientific = publication_identity(view)
    for key in (
        "state_sha256",
        "coordinates_angstrom_f64le_sha256",
        "atom_table_sha256",
        "sections",
        "mouths",
        "lining",
        "annotation",
        "camera",
        "anchors_px",
    ):
        assert identity[key] == scientific[key]
    return directory, identity


def _rgba(path, sha):
    from PIL import Image

    assert digest(path) == sha
    with Image.open(path) as image:
        assert image.size == (2400, 1800)
        return np.asarray(image.convert("RGBA"))


def test_studio_style_session_and_both_python_fragments_recover_the_same_181l_print(printing):
    from hashlib import sha256

    from molsysviewer.viewer.panel_actions.viewport import copy_figure_python
    from PIL import Image

    import molsysviewer as msv

    root, identity = printing
    study = root.parent / "2026-12-18-181l-preset-egl"
    directory = root.parent / "2026-12-18-181l-studio-style-egl"
    source = Path(os.environ["MOLSYSVIEWER_RENDERING_DATA"]) / COMPARISON / "publication-egl" / "181L-publication.msv"
    created = _read(directory / "create/studio.json")
    session = directory / "create/work.msv"
    (camera,) = (r["camera"] for r in created["records"] if r["name"] == "after export")
    assert camera == {**camera, **identity["camera"]}
    with msv.load_session(source) as view, msv.load_session(session) as work:
        original = view.export_state()
        assert "figure" not in original
        view.styles.apply(style=msv.Style(preset="auto", params={"color": "#9da9b8"}))
        figure = msv.FigureSpec(scale=1, illumination={"mode": "ssgi", "iterations": 64})
        view.set_figure_spec(figure)
        expected = view.export_state()
        assert expected == {**original, "whole": created["whole"], "figure": created["figure"]}
        expected["view"]["camera"] = camera
        assert work.export_state() == expected
        # JSON session keys are sorted. Restore the live key order for an exact code comparison.
        view.set_camera_snapshot(camera)
        assert created["representation"] == view._whole_summary_record()["representation_python"]
        # The original figure commands now follow a molecular input check and frame selection.
        code = copy_figure_python(view, {})
        assert code.endswith("\n" + created["recipe"])
        with msv.load_session(source) as fresh:
            exec(view._whole_summary_record()["representation_python"], {"view": fresh})  # noqa: S102
            exec(code, {"view": fresh})  # noqa: S102
            assert fresh.export_state() == expected
    clips = _read(study / "live.json")["records"][0]["clips"]
    print_control = _read(study / "neutral.json")["records"][1]
    for mode in ("create", "reopen", "python"):
        folder = directory / mode
        record = _read(folder / "studio.json")
        assert record["mode"] == mode
        for key in ("renderer", "whole", "figure", "representation", "recipe", "png"):
            assert record[key] == created[key]
        checks = record["records"]
        stages = ["initial"] + (["chain", "uniform"] if mode == "create" else [])
        assert [r["name"] for r in checks] == [*stages, "after export", "before publication", "after publication"]
        assert all(r["clips"] == clips for r in checks)
        assert all(r["camera"] == camera for r in checks[:-2])
        assert checks[-2]["camera"] == checks[-1]["camera"]
        assert checks[-1]["camera"] == {**checks[-1]["camera"], **identity["camera"]}
        with Image.open(folder / "studio.png") as image:
            assert image.size == (1200, 900)
            assert sha256(image.convert("RGBA").tobytes()).hexdigest() == record["png"]["sha256"]
        assert digest(folder / "studio.png") == digest(directory / "create/studio.png")
        assert record["publication"]["composition"] == print_control["composition"]
        assert digest(folder / "publication.png") == print_control["hashes"]["figure"]


def test_two_181l_cameras_recover_one_channel_and_plane(printing):
    from devtools.benchmarks.rendering_181l_panels import verify

    root, identity = printing
    trial = root.parent / "2026-12-18-181l-studio-style-egl"
    pair = root.parent / "2026-12-18-181l-panels-egl"
    saved = verify(trial / "create/work.msv", pair)["observation"]
    control = _read(trial / "create/studio.json")
    expected = control["records"][0]["clips"]
    assert saved["mouths"] == identity["mouths"] and saved["lining"] == identity["lining"]
    assert saved["section"] == identity["sections"][0]
    assert saved["projected_atom"] == identity["annotation"]
    for record in ("panels", "restored"):
        measured = _read(pair / f"{record}.json")
        assert measured["panels"] == saved["panels"]
        assert [run["id"] for run in measured["runs"]] == ["A", "B", "A"]
        first, detail, last = measured["runs"]
        assert first["png"] == last["png"] == digest(trial / "create/publication.png")
        assert detail["png"] != first["png"]
        assert all(run["clips"] == expected for run in measured["runs"])
    assert _read(pair / "panels.json")["png"] == _read(pair / "restored.json")["png"]


def test_explicit_auto_and_neutral_style_recover_after_live_changes(printing):
    root, identity = printing
    study = root.parent / "2026-12-18-181l-preset-egl"
    original = _read(root / "light/print.json")
    automatic = _read(study / "auto.json")
    neutral = _read(study / "neutral.json")
    fixtures = dict(line.split()[::-1] for line in (study / "fixtures.sha256.txt").read_text().splitlines())
    for name, record in (("auto", automatic), ("slate", neutral)):
        assert record["fixture"] == fixtures[f"{name}.json"]
        assert record["renderer"] == original["renderer"]
        assert record["layers"] == original["layers"]
        for stage, control in zip(record["records"], original["records"], strict=True):
            assert stage["stage"] == control["stage"] and stage["actual"] == control["actual"]
            assert stage["initial"] == stage["recovered"]
            assert stage["composition"] == control["composition"]
            if name == "auto":
                assert stage["hashes"] == control["hashes"]
            else:
                assert stage["hashes"]["native"] != control["hashes"]["native"]
                image = "ordinary" if stage["stage"] == "restored" else stage["stage"]
                for layer, expected in stage["hashes"].items():
                    assert digest(study / "neutral" / f"{image}-{layer}.png") == expected
        assert record["records"][0]["hashes"] == record["records"][-1]["hashes"]
    live = _read(study / "live.json")
    assert live["renderer"] == original["renderer"]
    first, changed, restored = live["records"]
    assert [first["name"], changed["name"], restored["name"]] == ["load", "apply", "restore"]
    assert first["hash"] == restored["hash"] == automatic["records"][0]["hashes"]["native"]
    assert changed["hash"] == neutral["records"][0]["hashes"]["native"]
    assert first["camera"] == changed["camera"] == restored["camera"]
    assert first["clips"] == changed["clips"] == restored["clips"]
    for key in ("target", "position", "up"):
        assert first["camera"][key] == identity["camera"][key]
    (section,) = identity["sections"]
    assert len(first["clips"]) == 10
    for count, x, y, z, qx, qy, qz, qw, invert in first["clips"]:
        assert count == 1 and invert == section["invert"]
        np.testing.assert_allclose([x, y, z], np.array(section["point"]) * 10, rtol=0, atol=1e-5)
        # Mol* rotates the plane's local Y axis with this quaternion.
        normal = [2 * (qx * qy - qw * qz), 1 - 2 * (qx * qx + qz * qz), 2 * (qy * qz + qw * qx)]
        np.testing.assert_allclose(normal, section["normal"], rtol=0, atol=1e-5)


@pytest.mark.parametrize("background", ["light", "dark", "transparent"])
def test_print_replays_and_recovers_all_layers(printing, background):
    root, identity = printing
    directory = root / background
    record = _read(directory / "print.json")
    assert record["background"] == background
    assert record["fixture"] == identity["fixture"]
    assert "RTX 2080 Ti" in record["renderer"]
    (layer,) = record["layers"]
    assert (layer["color"], layer["alpha"], layer["clips"]) == (0x2266CC, 0.72, 2)
    ordinary, lit, restored = record["records"]
    assert [item["stage"] for item in record["records"]] == ["ordinary", "denoised", "restored"]
    assert ordinary["hashes"] == restored["hashes"]
    assert ordinary["actual"] is restored["actual"] is None
    assert lit["requested"] == dict(mode="ssgi", iterations=64, denoise=True)
    assert lit["actual"] == dict(lit["requested"], schedule="ssgi-ramp-v1", sample_level=4)
    for item in record["records"]:
        assert item["initial"] == item["recovered"] == ordinary["initial"]
        assert item["initial"]["camera"] == record["projection"]["settled"]
        assert item["renderMs"] > 0 and item["totalMs"] >= item["renderMs"]
        assert item["sampling"]["sampleLevel"] == 4
        assert sum(item["after"].values()) > 0
        assert item["composition"] == ordinary["composition"]
    layout = lit["composition"]
    assert layout["labelScale"] == 3 and layout["projectedAtom"] == 82 and not layout["sectionDisc"]
    assert [label["text"] for label in layout["labels"]] == ["Asp10 O", "Mouth 1", "Mouth 2"]
    np.testing.assert_allclose(
        [label["anchor"] for label in layout["labels"]], identity["anchors_px"], atol=0.001, rtol=0
    )
    unlabelled = []
    for item in (ordinary, lit):

        def pixels(key, item=item):
            return _rgba(directory / f"{item['stage']}-{key}.png", item["hashes"][key])

        native = pixels("native")
        unlabelled.append(native)
        assert (
            native[0, 0].tolist()
            == {
                "light": [252, 251, 249, 255],
                "dark": [16, 16, 16, 255],
                "transparent": [0, 0, 0, 0],
            }[background]
        )
        ys, xs = np.where(np.any(native != native[0, 0], axis=-1))
        assert (xs.min(), ys.min(), xs.max(), ys.max()) == (343, 334, 1646, 1730)
        labels, figure = pixels("withoutLegend"), pixels("figure")
        stamp = layout["legend"]
        rows, columns = np.where(np.any(figure != labels, axis=-1))
        assert stamp["x"] <= columns.min() <= columns.max() < stamp["x"] + stamp["width"]
        assert stamp["y"] <= rows.min() <= rows.max() < stamp["y"] + stamp["height"]
        assert np.count_nonzero(np.all(figure[rows, columns, :3] == [34, 102, 204], axis=-1)) > 1000
        for label in layout["labels"]:
            x, y = np.rint(np.array(label["anchor"]) * layout["labelScale"]).astype(int)
            assert labels[y, x, :3].tolist() == list(bytes.fromhex(label["color"][1:]))
    delta = abs(unlabelled[1].astype(np.int16) - unlabelled[0])
    assert (
        np.count_nonzero(delta[:, :, :3].max(axis=-1) > 3)
        == {
            "light": 284420,
            "dark": 295339,
            "transparent": 303045,
        }[background]
    )
    wall = delta[350:920, 1180:1610, :3].max(axis=-1)
    assert np.count_nonzero(wall > 3) == {"light": 1155, "dark": 1305, "transparent": 2073}[background]
    alpha = delta[:, :, 3] > 3
    assert np.count_nonzero(alpha) == (7810 if background == "transparent" else 0)
    if background == "transparent":
        # All changed opacity samples lie on local alpha transitions in the original.
        y, x = np.where(alpha)
        neighbourhood = np.lib.stride_tricks.sliding_window_view(unlabelled[0][:, :, 3], (3, 3))
        assert np.all(np.ptp(neighbourhood[y - 1, x - 1], axis=(1, 2)) > 0)
