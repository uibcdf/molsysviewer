"""Check the inputs, atomic publication and regeneration of a portable panel figure."""

import json
import os
import subprocess
import sys
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

import molsysmt as msm
import numpy as np
import pytest
from molsysviewer._private import publication_panels as panels
from molsysviewer.viewer.frontend_requests import FrontendRequestError

import molsysviewer as msv
from tests.test_publication_panels import Image, _crop, _hits, _origins, mobility, project

PAIR = ["Free peptide", "Reference"]
GRID = ["Front", "Left", "Back", "Right"]
PALETTE = [0x317CF5, 0x219253, 0xFFCA18]
MISSING = 0xE94575
BLENDER = os.environ.get("MSV_BLENDER_EXE")


def test_review_blocks_unsupported_last_panel_before_opening_blender(tmp_path):
    paper = msv.PublicationSpec()
    path = tmp_path / "blocked.zip"
    with project(*GRID) as owner:
        owner.views[-1].annotations.add("N", atom_indices=[0], tag="site")
        report = paper.review_views(owner, GRID, renderer="cycles")
        assert all(row["problem"] is None for row in report["panels"][:-1])
        assert "annotations" in report["panels"][-1]["problem"]
        assert any("lighting" in limit for limit in report["limits"])
        with pytest.raises(ValueError, match="Right.*annotations"):
            paper.compose_views(
                owner, GRID, renderer="cycles", blender_executable=tmp_path / "missing", bundle_path=path
            )
        assert not path.exists()
        with pytest.raises(ValueError, match="runnable Blender"):
            paper.compose_views(
                owner, GRID[:2], renderer="cycles", blender_executable=tmp_path / "missing", bundle_path=path
            )
    assert not list(tmp_path.iterdir())


def test_panel_options_and_existing_files_are_checked_before_capture(tmp_path):
    paper = msv.PublicationSpec()
    path = tmp_path / "prior.zip"
    path.write_bytes(b"earlier edition")
    with project(*PAIR) as owner:
        for name, bad in (("samples", True), ("samples", 4097), ("bundle_path", "output.pdf"), ("renderer", "auto")):
            with pytest.raises(ValueError, match=name):
                paper.compose_views(owner, PAIR, **{name: bad})
        with pytest.raises(ValueError, match="Blender settings"):
            paper.compose_views(owner, PAIR, samples=16)
        with pytest.raises(FileExistsError):
            paper.compose_views(owner, PAIR, bundle_path=path)
        with pytest.raises(ValueError, match="4096 px"):
            msv.PublicationSpec(width_mm=200, ppi=600, layout="stacked").compose_views(
                owner, PAIR, height_mm=140, renderer="cycles", blender_executable=tmp_path / "missing"
            )
    assert path.read_bytes() == b"earlier edition"
    assert list(tmp_path.iterdir()) == [path]


def _produce(renderer, settings):
    options = dict(renderer=renderer, **settings)
    if renderer == "cycles":
        options["samples"] = 4
    paper = msv.PublicationSpec(width_mm=154, ppi=150, paper="transparent")
    with (
        msv.demo["dialanine"] as ref,
        msv.new_view(msm.systems["pentalanine"]["traj_pentalanine.h5msm"], structure_indices=[0, 8, 3]) as free,
        msv.Viewer(ref, free) as owner,
    ):
        free.title, ref.title = PAIR
        free.player.go_to_structure(2)
        mobility(ref.whole)
        original = free.load_blocks
        proof = paper.compose_views(owner, PAIR, height_mm=87, bundle_path="pair.zip", **options)
        assert free.load_blocks == original
        with Image.open(BytesIO(proof.render())) as image:
            a, b = proof.info()["panels"]
            assert _hits(image, a, free, 2) >= 60 and _hits(image, a, free, 0) < 30
            assert _hits(image, b, ref, 0) == 22
    with project(*GRID) as owner:
        for i, (view, (dx, dz)) in enumerate(zip(owner.views, [(0, 18), (-18, 0), (0, -18), (18, 0)], strict=True)):
            view.camera.set_snapshot(
                dict(
                    mode="perspective" if i == 3 else "orthographic",
                    fov=np.pi / 4,
                    radius=7,
                    radiusMax=7,
                    position=[4 + dx, 5, dz],
                    target=[4, 5, 0],
                    up=[0, 1, 0],
                )
            )
            view.whole.set_color_by_property(
                [0, None if i else 50, 100],
                name="pLDDT",
                source=f"Example {i}",
                element="group",
                indices=[0, 1, 2],
                palette=PALETTE,
                missing_color=MISSING,
                value_range=[0, 100],
            )
        paper.compose_views(
            owner, GRID, height_mm=154, cameras="saved", legends="shared", bundle_path="plate.zip", **options
        )


def _replay(settings):
    for name in ("pair", "plate"):
        path = Path(name + ".zip")
        proof = msv.PublicationSpec.replay_views(path, **settings)
        repeated = proof.info()
        assert repeated["replay"] == {
            "runtime_match": True,
            "pixels_match": True,
            "panel_pixels_match": [True] * len(repeated["panels"]),
        }
        with ZipFile(path) as archive:
            assert proof.render() == archive.read("figure.png")
            record = json.loads(archive.read("recipe.json"))
            assert repeated["recipe"] == record["recipe"]


def _changed_during_render():
    paper = msv.PublicationSpec(width_mm=88, ppi=150)
    output = Path("cancelled.zip")
    original = panels._render
    for change in ("source", "session", "destination"):
        calls = []

        def interrupt(panel, path, *args, calls=calls, change=change):
            calls.append(path)
            result = original(panel, path, *args)
            if panel["letter"] == "B":
                if change == "source":
                    owner.views[0].title = "Renamed"
                elif change == "session":
                    calls[0].write_bytes(path.read_bytes())
                else:
                    output.write_bytes(b"concurrent publication")
            return result

        with project("A", "B") as owner, pytest.MonkeyPatch.context() as patch:
            patch.setattr(panels, "_render", interrupt)
            expected = {"source": FrontendRequestError, "session": ValueError, "destination": FileExistsError}
            with pytest.raises(expected[change]):
                paper.compose_views(owner, ["A", "B"], bundle_path=output)
        assert len(calls) == 2 and not calls[0].parent.exists()
        assert not list(Path.cwd().glob(".msv-proof-*"))
        if change == "destination":
            assert output.read_bytes() == b"concurrent publication"
        else:
            assert not output.exists()


def _run(folder, phase, renderer):
    folder.mkdir(exist_ok=True)
    result = subprocess.run(
        [sys.executable, str(Path(__file__).resolve()), phase, renderer, _origins()],
        cwd=folder,
        env={
            **os.environ,
            "QT_QPA_PLATFORM": "offscreen",
            "TMPDIR": str(folder),
            "PYTHONPATH": os.pathsep.join(dict.fromkeys(str(Path(p or ".").resolve()) for p in sys.path)),
        },
        text=True,
        capture_output=True,
        timeout=300,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    for pattern in ("molsysviewer-qt-*", "msv-replay-*", ".msv-proof-*", "msv-blender-probe-*"):
        assert not list(folder.glob(pattern))


def _relocate(tmp, renderer):
    producing = tmp / "producing"
    receiving = tmp / "receiving"
    _run(producing, "produce", renderer)
    receiving.mkdir()
    for key in ("pair.zip", "plate.zip"):
        (producing / key).rename(receiving / key)
    _run(receiving, "replay", renderer)
    return receiving


@pytest.fixture(scope="module")
def native(tmp_path_factory):
    import importlib.util

    if not any(importlib.util.find_spec(name) for name in ("PySide6", "PySide6_uibcdf")):
        pytest.skip("Optional Qt WebEngine backend")
    return _relocate(tmp_path_factory.mktemp("native"), "native")


def _inspect(path, renderer):
    with ZipFile(path) as archive:
        blob = archive.read("recipe.json")
        assert str(Path.home()).encode() not in blob and b"blender_executable" not in blob
        record = json.loads(blob)
        rows = record["panels"]
        titles = PAIR if path.stem == "pair" else GRID
        assert [(r["letter"], r["title"]) for r in rows] == list(zip("ABCD", titles))
        assert record["backend"] == "Qt" and record["renderer"] == ("cycles" if renderer == "cycles" else "Qt")
        assert record["recipe"]["renderer"] == renderer
        assert record["size_px"] == ([909, 514] if titles == PAIR else [909, 909])
        with Image.open(BytesIO(archive.read("figure.png"))) as image:
            assert image.info["dpi"][0] == pytest.approx(150, abs=0.02)
            assert image.size == tuple(record["size_px"])
            assert sha256(image.tobytes()).hexdigest() == record["pixels_sha256"]
            areas = []
            for row in rows:
                session = archive.read(row["letter"] + ".msv")
                assert sha256(session).hexdigest() == row["session_sha256"]
                with ZipFile(BytesIO(session)) as frozen:
                    state = json.loads(frozen.read("state.json"))
                    assert all(r["origin"]["reference"] is None for r in state["sources"]["records"])
                    assert state["structure"] == row["structure"]
                scene = _crop(image, row)
                alpha = scene[:, :, 3]
                if titles == GRID:
                    # Inspect the molecular pixels as well as the legend. In
                    # panel A the middle group is green, elsewhere it is pink.
                    red, green, blue = scene[alpha > 200, :3].astype(float).T
                    has_middle = np.count_nonzero(green > np.maximum(red, blue) * 1.18) > 100
                    has_missing = np.count_nonzero((red > green * 1.25) & (blue > green * 1.25)) > 100
                    assert has_middle == (row["letter"] == "A")
                    assert has_missing == (row["letter"] != "A")
                assert alpha.max() == 255 and not alpha[[0, -1], :].any() and not alpha[:, [0, -1]].any()
                header = _crop(image, row, "header")
                assert header[:, :, :3].min() < 50 and header[:, :, :3].max() == 255
                areas.append((header, scene))
                if renderer == "cycles":
                    info = row["cycles"]["render"]
                    assert info["source"]["session_sha256"] == row["session_sha256"]
                    assert info["source"]["frame"] == row["structure_index"]
                    assert (info["samples"], info["seed"], info["threads"], info["device"]) == (4, 181, 2, "CPU")
                    assert info["size_px"] == row["scene_rect_px"][2:]
            if titles == PAIR:
                assert rows[0]["structure_index"] == 2
                assert rows[0]["sources"][0]["structure_map"]["runs"][-1] == [3, 2, 1]
                assert rows[0]["angstrom_per_pixel"] == rows[1]["angstrom_per_pixel"]
                assert rows[1]["legend"]["missing"] == 1
            else:
                assert [r["legend"]["missing"] for r in rows] == [0, 1, 1, 1]
                assert all(r["legend"]["value_range"] == [0, 100] for r in rows)
                assert len({tuple(r["legend_rect_px"]) for r in rows}) == 1
                assert len({r["pixels_sha256"] for r in rows}) == 4
                assert rows[-1]["camera"]["mode"] == "perspective"
            key = _crop(image, rows[-1], "legend")
            if titles == GRID:
                for value in (*PALETTE, MISSING):
                    assert np.count_nonzero(np.all(key[:, :, :3] == list(value.to_bytes(3)), axis=2)) > 25
    return rows, areas, key


@pytest.mark.qt_runtime
def test_native_replay_with_relocated_inputs_and_late_changes(native, tmp_path):
    for name in ("pair.zip", "plate.zip"):
        _inspect(native / name, "native")
    _run(tmp_path, "interrupt", "native")


@pytest.mark.qt_runtime
@pytest.mark.parametrize(
    ("changed", "reason"),
    [
        ("A.msv", "session A"),
        ("recipe.json", "recipe or figure changed"),
        ("figure.png", "recipe or figure changed"),
        ("path", "distinct sessions"),
        ("camera", "differs from the recipe in camera"),
    ],
)
def test_replay_refuses_changed_inputs_before_rendering(native, tmp_path, changed, reason):
    with ZipFile(native / "pair.zip") as archive:
        files = {name: archive.read(name) for name in archive.namelist()}
    if changed == "camera":
        # Even a consistently rehashed edit must agree with the stored MSV.
        recipe = json.loads(files["recipe.json"])
        recipe["panels"][1]["camera"]["position"][0] += 1
        files["recipe.json"] = json.dumps(recipe).encode()
        manifest = json.loads(files["manifest.json"])
        manifest["recipe_sha256"] = sha256(files["recipe.json"]).hexdigest()
        files["manifest.json"] = json.dumps(manifest).encode()
    elif changed == "path":
        files["../A.msv"] = files.pop("A.msv")
    else:
        files[changed] += b"x"
    path = tmp_path / "edited.zip"
    with ZipFile(path, "w") as archive:
        for name, blob in files.items():
            archive.writestr(name, blob)
    with pytest.raises(ValueError, match=reason):
        msv.PublicationSpec.replay_views(path)


@pytest.mark.qt_runtime
@pytest.mark.skipif(not BLENDER, reason="Select Blender 4.5 LTS for the optional publication test")
def test_cycles_replay_and_cross_renderer_witnesses(native, tmp_path):
    cycles = _relocate(tmp_path, "cycles")
    with pytest.raises(ValueError, match="executable changed"):
        msv.PublicationSpec.replay_views(cycles / "pair.zip", blender_executable=sys.executable)
    for name in ("pair.zip", "plate.zip"):
        a, native_areas, key = _inspect(native / name, "native")
        b, cycles_areas, other_key = _inspect(cycles / name, "cycles")
        assert np.array_equal(key, other_key)
        for left, right, (header, scene), (other_header, other_scene) in zip(
            a, b, native_areas, cycles_areas, strict=True
        ):
            for k in (
                "title",
                "letter",
                "structure",
                "structure_id",
                "structure_index",
                "sources",
                "coordinates_angstrom_sha256",
                "camera",
                "atom_colors_sha256",
                "legend",
                "header_rect_px",
                "scene_rect_px",
            ):
                assert left[k] == right[k], k
            assert np.array_equal(header, other_header)
            mask, other_mask = scene[:, :, 3] >= 128, other_scene[:, :, 3] >= 128
            overlap = (mask & other_mask).sum() / (mask | other_mask).sum()
            assert overlap > 0.90, (name, left["letter"], overlap)
            assert left["pixels_sha256"] != right["pixels_sha256"]


@pytest.mark.qt_runtime
@pytest.mark.skipif(not BLENDER, reason="Select Blender 4.5 LTS for the optional publication test")
def test_cycles_rejects_an_empty_final_section_without_publishing(tmp_path):
    _run(tmp_path, "cut", "cycles")


if __name__ == "__main__":
    phase, renderer, origins = sys.argv[1:]
    assert _origins() == origins
    settings = dict(blender_executable=BLENDER) if renderer == "cycles" else {}
    if phase == "produce":
        _produce(renderer, settings)
    elif phase == "replay":
        _replay(settings)
    elif phase == "cut":
        with project(*PAIR) as owner:
            owner.views[1].scene.add_section([-10, 0, 0], [1, 0, 0], tag="outside")
            with pytest.raises(RuntimeError, match="Panel B.*no visible mesh"):
                msv.PublicationSpec(width_mm=85, ppi=150).compose_views(
                    owner, PAIR, renderer="cycles", samples=1, bundle_path="empty.zip", **settings
                )
            assert not Path("empty.zip").exists()
    else:
        assert phase == "interrupt"
        _changed_during_render()
    assert _origins() == origins
