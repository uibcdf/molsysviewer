"""Scientific and print invariants of proofs assembled from project views."""

import importlib.util
import json
import os
import subprocess
import sys
from contextlib import ExitStack, contextmanager
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from shutil import which

import molsysmt as msm
import numpy as np
import pytest
from molsysviewer._private import publication_grid
from molsysviewer._private import publication_panels as panels
from molsysviewer._pyunitwizard import puw
from molsysviewer.viewer.frontend_requests import FrontendRequestError

import molsysviewer as msv
from tests.test_scalar_properties import MISSING, PALETTE, mobility, paint

Image = pytest.importorskip("PIL.Image")


@contextmanager
def project(*titles):
    with ExitStack() as stack:
        views = [stack.enter_context(msv.demo["dialanine"]) for _ in titles]
        for view, title in zip(views, titles, strict=True):
            view.title = title
        yield stack.enter_context(msv.Viewer(*views))


def test_named_panels_require_unambiguous_molecular_sources():
    spec = msv.PublicationSpec()
    with project("Bound", "Free", "Free") as owner:
        with pytest.raises(ValueError, match="Free"):
            spec.compose_views(owner, ["Bound", "Free"])
        with pytest.raises(ValueError, match="Missing"):
            spec.compose_views(owner, ["Missing", "Bound"])
        with msv.View() as empty:
            empty.title = "Empty"
            owner.add_view(empty)
            with pytest.raises(ValueError, match="molecular system"):
                spec.compose_views(owner, ["Bound", "Empty"])
    with pytest.raises(ValueError, match="open project"):
        spec.compose_views(owner, ["Bound", "Free"])


def test_prepared_layers_and_explicit_bypass_keep_their_call_forms():
    spec = msv.PublicationSpec()
    for name in ("molecular_png", "annotations", "plot"):
        with pytest.raises(ValueError, match=name):
            spec.compose(**{"molecular_png": b"", name: 11})
    stream = BytesIO()
    with Image.new("RGB", (3, 2), "salmon") as image:
        image.save(stream, format="PNG")
    content = stream.getvalue()
    assert spec.compose(content).info() == spec.compose(content, skip_digestion=True).info()


def test_panel_arguments_and_preflight_reject_clipping():
    spec = msv.PublicationSpec()
    titles = ["Apo", "Bound"]
    with project(*titles) as owner:
        with pytest.raises(ValueError, match="project"):
            spec.compose_views(owner.active_view, titles)
        for bad in ("AB", ["Apo"], titles + ["Third"], ["Apo", "Apo"]):
            with pytest.raises(ValueError, match="titles"):
                spec.compose_views(owner, bad)
        with pytest.raises(ValueError, match="titles"):
            spec.compose_views(owner, titles + ["Third"], skip_digestion=True)
        for name, bad in (("height_mm", np.nan), ("margin_mm", -1), ("cameras", "auto"), ("legends", None)):
            with pytest.raises(ValueError, match=name):
                spec.compose_views(owner, titles, **{name: bad})
        with pytest.raises(ValueError, match="15 mm"):
            spec.compose_views(owner, titles, height_mm=20)
        with pytest.raises(ValueError, match="8192"):
            msv.PublicationSpec(width_mm=500, ppi=600).compose_views(owner, titles)
        with pytest.raises(ValueError, match="saved camera"):
            spec.compose_views(owner, titles, cameras="saved")
        with pytest.raises(ValueError, match="shared legend"):
            spec.compose_views(owner, titles, legends="shared")
        owner.active_view.player.play()
        with pytest.raises(ValueError, match="Pause playback"):
            spec.compose_views(owner, titles)
        owner.active_view.player.pause()
        for label in ("A" * 90, "New\nline", "Box \uffff"):
            owner.views[0].title = label
            with pytest.raises(ValueError, match="label"):
                spec.compose_views(owner, [label, "Bound"])
    with project("A", "B", "C", "D") as owner:
        with pytest.raises(ValueError, match="two-by-two"):
            msv.PublicationSpec(layout="stacked").compose_views(owner, list("ABCD"))


def test_shared_key_checks_the_full_palette_units_and_owners():
    spec = msv.PublicationSpec()
    titles = ["First", "Second"]
    with project(*titles) as owner:
        first, second = owner.views
        palette = [0 for _ in range(513)]
        paint(first.whole, palette=palette)
        for field, value in (
            ("name", "B"),
            ("missing_color", 1),
            ("element", "group"),
            ("value_range", [0, 110]),
            ("palette", [0, 1, *palette[2:]]),
        ):
            paint(second.whole, **{"palette": palette, field: value})
            with pytest.raises(ValueError, match=field):
                spec.compose_views(owner, titles, legends="shared")
        mobility(first.whole)
        second.whole.set_color_by_property(
            puw.quantity([2, 0, np.nan], "angstrom"),
            name="RMSF",
            source="run 4",
            element="group",
            indices=[2, 0, 1],
            palette=PALETTE,
            missing_color=MISSING,
            value_range=puw.quantity([0, 4], "angstrom"),
        )
        with pytest.raises(ValueError, match="unit"):
            spec.compose_views(owner, titles, legends="shared")
        region = second.regions.add(atom_indices=[0, 1, 2], tag="overlay")
        paint(region)
        with pytest.raises(ValueError, match="single scalar"):
            spec.compose_views(owner, titles)
        region.set_color("#cc1122")
        with pytest.raises(ValueError, match="overrides"):
            spec.compose_views(owner, titles)


@pytest.mark.parametrize("change", ["camera", "title", "session", "playback"])
def test_frozen_sources_checked_before_render_and_temporaries_retired(monkeypatch, change):
    titles = ["First", "Second"]
    written = []
    original = panels._write_session

    def interrupt(*args, **kwargs):
        original(*args, **kwargs)
        written.append(args[1])
        if len(written) == 2:
            if change == "camera":
                owner.views[0].camera.set_snapshot({"position": [5, 0, 30], "target": [0, 0, 0], "up": [0, 1, 0]})
            elif change == "title":
                owner.views[0].title = "Changed"
            elif change == "playback":
                owner.views[1].player.play()
            else:
                written[0].write_bytes(written[1].read_bytes())

    monkeypatch.setattr(panels, "_write_session", interrupt)
    with project(*titles) as owner:
        error = (
            pytest.raises(ValueError, match="Frozen session")
            if change == "session"
            else pytest.raises(FrontendRequestError)
        )
        with error:
            msv.PublicationSpec().compose_views(owner, titles)
    assert [p.name for p in written] == ["A.msv", "B.msv"]
    assert not written[0].parent.exists()


def _crop(image, panel, area="scene"):
    x, y, w, h = panel[area + "_rect_px"]
    assert x >= 0 and y >= 0 and x + w <= image.width and y + h <= image.height
    return np.asarray(image)[y : y + h, x : x + w]


def _hits(image, panel, view, index):
    # Independent screen-space witness. The default fit looks down the Z axis.
    coords = puw.get_value(view.get_coordinates(structure_indices=[index]), to_unit="angstrom")[0]
    scene = _crop(image, panel)
    h, w = scene.shape[:2]
    local = coords - panel["camera"]["target"]
    xy = local[:, :2] * [1, -1] / panel["angstrom_per_pixel"] + [w / 2, h / 2]
    x, y = np.rint(xy).astype(int).T
    return np.count_nonzero(scene[y, x, 3])


def _native_pair(folder):
    with (
        msv.demo["dialanine"] as view_a,
        msv.new_view(msm.systems["pentalanine"]["traj_pentalanine.h5msm"], structure_indices=[0, 8, 3]) as view_b,
        msv.Viewer(view_a, view_b) as owner,
    ):
        view_a.title, view_b.title = "Reference", "Free peptide"
        view_b.player.go_to_structure(2)
        mobility(view_a.whole)
        owner.save_project(folder / "original.msvp")
        proof = msv.PublicationSpec(width_mm=150, ppi=150, paper="transparent").compose_views(
            owner, ["Free peptide", "Reference"], height_mm=83, margin_mm=3
        )
        assert owner.active_view is view_a and owner.project_changes == {"collection": (), "views": ()}
        info = proof.info()
        assert info["renderer"] == "Qt" and info["schema"] == "molsysviewer.publication-panels@1"
        assert "traj_pentalanine" not in json.dumps(info)
        a, b = info["panels"]
        assert [(r["letter"], r["title"]) for r in (a, b)] == [("A", "Free peptide"), ("B", "Reference")]
        assert (a["structure_index"], b["structure_index"]) == (2, 0)
        assert a["sources"][0]["structure_map"]["runs"][-1] == [3, 2, 1]
        assert a["structure"]["n_atoms"] == 62 and b["structure"]["n_atoms"] == 22
        assert a["angstrom_per_pixel"] == b["angstrom_per_pixel"] > 0
        assert a["legend"] is None and b["legend"]["unit"] == "nanometer"
        assert b["legend"]["low_contrast_rgb"]["dark"] == [PALETTE[0]]
        assert b["legend"]["missing"] == 1 and b["legend"]["total"] == 3
        png = proof.render()
        (folder / "pair.png").write_bytes(png)
        with Image.open(BytesIO(png)) as image:
            assert image.size == (886, 490) and image.info["dpi"] == pytest.approx([150, 150], abs=0.02)
            assert image.getpixel((0, 0))[3] == 0
            assert a["header_rect_px"][:2] == [18, 18]
            for panel in (a, b):
                alpha = _crop(image, panel)[:, :, 3]
                assert not alpha[[0, -1]].any() and not alpha[:, [0, -1]].any()
                assert _crop(image, panel, "header")[:, :, 3].min() == 255
            assert _hits(image, a, view_b, 2) >= 60 and _hits(image, a, view_b, 0) < 30
            assert _hits(image, b, view_a, 0) == 22
        view_b.player.go_to_structure(0)
        view_a.whole.reset_colors()
        a["camera"]["target"][0] = -1000
    assert proof.render() == png and proof.info()["panels"][0]["camera"]["target"][0] != -1000
    assert b"data:image/png" in proof.render("svg")
    if which("rsvg-convert"):
        assert proof.render("pdf").startswith(b"%PDF")


def _native_white(folder):
    with ExitStack() as stack:
        owner = stack.enter_context(msv.load_project(folder / "original.msvp"))
        for view in owner.views:
            stack.callback(view.close)
        other = owner.views[1]
        other.whole.set_color_by_property(
            [1, 1],
            name="Constant",
            source="Test data",
            element="atom",
            indices=[0, 1],
            palette=PALETTE,
            value_range=[1, 1],
        )
        proof = msv.PublicationSpec(width_mm=102, ppi=150, layout="stacked").compose_views(
            owner, ["Reference", "Free peptide"], height_mm=145
        )
    a, b = proof.info()["panels"]
    assert a["legend"]["name"] == "RMSF" and b["legend"]["name"] == "Constant"
    assert a["legend"]["low_contrast_rgb"]["white"] != a["legend"]["low_contrast_rgb"]["dark"]
    assert a["legend_rect_px"][1] < b["header_rect_px"][1]
    with Image.open(BytesIO(proof.render())) as image:
        assert image.getpixel((0, 0)) == (255, 255, 255, 255)
        for panel in (a, b):
            header = _crop(image, panel, "header")
            assert header[:, :, 0].min() == 16 and header[:, :, 0].max() == 255
            scene = _crop(image, panel)
            assert scene[:, :, :3].min() < 100
            assert scene[[0, -1], :, :3].min() > 200 and scene[:, [0, -1], :3].min() > 200
        key = _crop(image, b, "legend")
        assert np.all(key[key.shape[0] // 2, 12:-12, :3] == list(PALETTE[0].to_bytes(3)))


def _native_grid(folder):
    titles = ["Front", "Left", "Back", "Right"]
    poses = []
    palette = [0x669FFF, 0x239F95, 0xFFDD56]
    with project(*titles) as owner:
        for i, (view, (dx, dz)) in enumerate(zip(owner.views, [(0, 18), (-18, 0), (0, -18), (18, 0)], strict=True)):
            poses.append(
                {
                    "mode": "orthographic",
                    "fov": np.pi / 4,
                    "radius": 7,
                    "radiusMax": 7,
                    "position": [4 + dx, 5, dz],
                    "target": [4, 5, 0],
                    "up": [0, 1, 0],
                }
            )
            view.camera.set_snapshot(poses[-1])
            view.whole.set_color_by_property(
                [0, None if i else 5, 100],
                name="pLDDT",
                source=f"Example {i}",
                element="group",
                indices=[0, 1, 2],
                palette=palette,
                missing_color=MISSING,
                value_range=[0, 100],
            )
        proof = msv.PublicationSpec(width_mm=178, ppi=150, paper="dark").compose_views(
            owner, titles, height_mm=156, cameras="saved", legends="shared"
        )
    data = proof.info()["panels"]
    assert [p["camera"] for p in data] == poses
    assert [p["letter"] for p in data] == list("ABCD")
    assert [p["legend"]["missing"] for p in data] == [0, 1, 1, 1]
    assert len({tuple(p["legend_rect_px"]) for p in data}) == 1
    assert len({p["pixels_sha256"] for p in data}) == 4
    png = proof.render()
    (folder / "grid.png").write_bytes(png)
    with Image.open(BytesIO(png)) as image:
        assert image.size == (1051, 921)
        assert image.getpixel((0, 0)) == (16, 24, 39, 255)
        for p in data:
            scene = _crop(image, p)
            assert sha256(scene.tobytes()).hexdigest() == p["pixels_sha256"]
            assert scene[:, :, :3].max() > 120 and scene[:, :, 3].min() == 255
            assert not (scene[[0, -1], :, :3] > 50).any() and not (scene[:, [0, -1], :3] > 50).any()
            assert _crop(image, p, "header")[:, :, 0].max() == 255
        key = _crop(image, data[0], "legend")
        for rgb in [*palette, MISSING]:
            assert np.count_nonzero(np.all(key[:, :, :3] == list(rgb.to_bytes(3)), axis=2)) > 25
        assert data[0]["scene_rect_px"][1] == data[1]["scene_rect_px"][1] < data[2]["scene_rect_px"][1]
        assert data[0]["scene_rect_px"][0] == data[2]["scene_rect_px"][0] < data[3]["scene_rect_px"][0]
    with Image.open(BytesIO(proof.render(preview=True))) as preview:
        assert preview.width == 1000 and "dpi" not in preview.info


def _native_late_failure():
    original = panels._render
    calls = []

    def intervene(panel, path, paper, backend):
        calls.append((panel["letter"], backend, path))
        if panel["letter"] == "A":
            assert (path.parent / "B.msv").is_file()
            path.with_name("B.msv").write_bytes(path.read_bytes())
        return original(panel, path, paper, backend)

    with project("First", "Second") as owner, pytest.MonkeyPatch.context() as patch:
        patch.setattr(panels, "_render", intervene)
        spec = msv.PublicationSpec(width_mm=110, ppi=150, layout="stacked")
        with pytest.raises(ValueError, match="Frozen session for 'Second'"):
            spec.compose_views(owner, ["First", "Second"])
    assert [(letter, backend) for letter, backend, _ in calls] == [("A", None), ("B", "Qt")]
    assert not calls[0][2].parent.exists()


@pytest.mark.qt_runtime
@pytest.mark.skipif(
    not any(importlib.util.find_spec(name) for name in ("PySide6", "PySide6_uibcdf")),
    reason="Optional Qt WebEngine backend",
)
def test_named_panels_on_native_qt(tmp_path):
    # Keep Qt offscreen and its QApplication isolated from the rest of pytest.
    result = subprocess.run(
        [sys.executable, str(Path(__file__).resolve()), _origins()],
        cwd=tmp_path,
        env={
            **os.environ,
            "QT_QPA_PLATFORM": "offscreen",
            "TMPDIR": str(tmp_path),
            "PYTHONPATH": os.pathsep.join(dict.fromkeys(str(Path(p or ".").resolve()) for p in sys.path)),
        },
        text=True,
        capture_output=True,
        timeout=150,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert (tmp_path / "pair.png").is_file() and (tmp_path / "grid.png").is_file()
    assert not list(tmp_path.glob("molsysviewer-qt-*"))


def _origins():
    modules = (msm, msv, panels, publication_grid, sys.modules[msv.View.__module__])
    paths = [Path(module.__file__).resolve() for module in modules]
    return json.dumps({str(path): sha256(path.read_bytes()).hexdigest() for path in paths})


if __name__ == "__main__":
    assert _origins() == sys.argv[1]
    _native_pair(Path.cwd())
    _native_white(Path.cwd())
    _native_grid(Path.cwd())
    _native_late_failure()
    assert _origins() == sys.argv[1]
