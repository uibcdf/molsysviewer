"""Real HTTP and Chromium checks for disposable PNG rendering resources."""

import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.request import urlopen

import imageio.v3 as imageio
import molsysmt as msm
import pytest
from molsysviewer._private.html_server import runtime_html_server
from PIL import Image

import molsysviewer as msv


@pytest.mark.parametrize("fail", [False, True])
def test_html_server_releases_socket_thread_and_workspace_on_exit(tmp_path, fail):
    caller_file = tmp_path / "keep.txt"
    caller_file.write_text("caller output")
    runtime = Path(msv.__file__).parent / "viewer.js"

    def operation():
        nonlocal host
        with runtime_html_server(runtime) as host:
            (host.directory / "view.html").write_text("<html>owned scratch</html>")
            with urlopen(f"{host.origin}/view.html") as response:
                assert response.read() == b"<html>owned scratch</html>"
            with urlopen(f"{host.origin}/viewer.js") as response:
                assert response.status == 200
                assert response.read(1)
            if fail:
                raise RuntimeError("operation rejected")

    host = None
    if fail:
        with pytest.raises(RuntimeError, match="operation rejected"):
            operation()
    else:
        operation()
    assert not host.directory.exists()
    assert not host.thread.is_alive()
    assert host.server.socket.fileno() == -1
    assert caller_file.read_text() == "caller output"


@pytest.mark.qt_runtime
@pytest.mark.skipif(
    not any(importlib.util.find_spec(name) for name in ("PySide6", "PySide6_uibcdf")),
    reason="Optional Qt WebEngine backend",
)
def test_qt_timeout_cleans_page_and_next_export_can_complete(tmp_path):
    # Run Qt in its own process and reuse its application across requests.
    core = Path(msv.__file__).resolve().parent / "viewer/core.py"
    script = """
import hashlib, pathlib, sys, tempfile
import molsysmt as msm
import molsysviewer as msv
import molsysviewer.viewer.core as core
try:
    from PySide6.QtWidgets import QApplication
    from PySide6.QtWebEngineWidgets import QWebEngineView
except ImportError:
    from PySide6_uibcdf.QtWidgets import QApplication
    from PySide6_uibcdf.QtWebEngineWidgets import QWebEngineView
def check_cleanup():
    assert not list(directory.glob("molsysviewer-qt-*"))
    assert not any(isinstance(w, QWebEngineView) for w in QApplication.topLevelWidgets())
assert pathlib.Path(core.__file__).resolve() == pathlib.Path(sys.argv[1])
assert hashlib.sha256(pathlib.Path(core.__file__).read_bytes()).hexdigest() == sys.argv[2]
assert pathlib.Path(msm.__file__).resolve() == pathlib.Path(sys.argv[3])
directory = pathlib.Path(tempfile.gettempdir())
output = directory / "second.png"
with msv.demo["dialanine"] as view:
    try:
        view._export_image_headless_qt(str(output), timeout_s=0.001)
    except RuntimeError as error:
        assert "Timed out after 0.001 s while " in str(error), error
    else:
        raise AssertionError("Expected the first render to time out")
    assert not output.exists()
    check_cleanup()
    view._export_image_headless_qt(
        str(directory / "traced.png"), width_px=320, height_px=240, illumination={"mode": "ssgi", "iterations": 4},
    )
    check_cleanup()
    view._export_image_headless_qt(str(output), width_px=320, height_px=240)
    check_cleanup()
    view.export.figure_bundle(
        directory / "bundle", stem="peptide", observation={"schema": "test.lighting@1"},
        figure_spec=msv.FigureSpec(
            width_px=160, height_px=120, scale=1.0, illumination={"mode": "ssgi", "iterations": 4},
        ),
    )
    check_cleanup()
"""
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            script,
            str(core),
            hashlib.sha256(core.read_bytes()).hexdigest(),
            str(Path(msm.__file__).resolve()),
        ],
        env={
            **os.environ,
            "PYTHONPATH": os.pathsep.join(dict.fromkeys(str(Path(path or ".").resolve()) for path in sys.path)),
            "TMPDIR": str(tmp_path),
            "QT_QPA_PLATFORM": "offscreen",
        },
        cwd=tmp_path,
        text=True,
        capture_output=True,
        timeout=90,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert imageio.imread(tmp_path / "second.png").shape[:2] == (240, 320)
    with Image.open(tmp_path / "second.png") as ordinary, Image.open(tmp_path / "traced.png") as traced:
        assert "MolSysViewer illumination" not in ordinary.info
        assert json.loads(traced.info["MolSysViewer illumination"])["actual"]["iterations"] == 4
        assert ordinary.size == traced.size and ordinary.tobytes() != traced.tobytes()
    figure = tmp_path / "bundle" / "peptide.png"
    evidence = msv.read_figure_evidence(figure)
    assert evidence["observation"] == {"schema": "test.lighting@1"}
    assert evidence["figure"]["illumination"] == {"mode": "ssgi", "iterations": 4, "denoise": True}
    with Image.open(figure) as image:
        assert image.size == (160, 120)
        assert json.loads(image.info["MolSysViewer illumination"])["requested"] == evidence["figure"]["illumination"]


@pytest.mark.skipif(os.name == "nt", reason="POSIX read-only directory permission guard")
def test_real_png_export_from_read_only_package(tmp_path):
    pytest.importorskip("playwright.sync_api", reason="Optional headless PNG backend")
    package_root = tmp_path / "installed"
    package = package_root / "molsysviewer"
    shutil.copytree(
        Path(msv.__file__).parent,
        package,
        ignore=shutil.ignore_patterns("js", "__pycache__", "viewer.js.map"),
    )
    directories = [package, *(path for path in package.rglob("*") if path.is_dir())]
    for directory in directories:
        directory.chmod(0o555)
    output = tmp_path / "image.png"
    script = """
import pathlib, sys
import molsysviewer as msv
assert pathlib.Path(msv.__file__).resolve().is_relative_to(pathlib.Path(sys.argv[1]).resolve())
import molsysmt as msm
assert pathlib.Path(msm.__file__).resolve() == pathlib.Path(sys.argv[3]).resolve()
with msv.demo["dialanine"] as view:
    view._export_image_headless_playwright(
        sys.argv[2], width_px=160, height_px=120, scale=2, transparent=True, timeout_s=45,
    )
    view._export_image_headless_playwright(
        sys.argv[2] + ".lit.png", width_px=160, height_px=120, transparent=True,
        illumination={"mode": "ssgi", "iterations": 4, "denoise": False}, timeout_s=45,
    )
    from molsysviewer.viewer._cycles_geometry import structural_request, structural_receipt
    from molsysviewer.viewer.visual_capture import freeze_live_capture
    frozen = freeze_live_capture(view, version=2)
    request = structural_request(view, frozen.state)
    camera = dict(mode="orthographic", position=[4,5,18], target=[4,5,0], up=[0,1,0], fov=0.78)
    backend, reply = view._export_image_headless(
        None, width_px=160, height_px=120, camera_snapshot=camera, timeout_s=45, backend="playwright",
        structural_geometry=dict(request, frame=0),
    )
    packet, mesh = structural_receipt(
        view, frozen, {"structural_geometry": reply}, request, print_camera=camera,
    )
    assert backend == "playwright" and packet["size_px"] == [160,120]
    assert packet["atom_count"] == 22 and mesh.startswith(b"glTF")
"""
    try:
        result = subprocess.run(
            [sys.executable, "-c", script, str(package_root), str(output), str(Path(msm.__file__).resolve())],
            cwd=tmp_path,
            env={
                **os.environ,
                "PYTHONPATH": os.pathsep.join(
                    filter(
                        None,
                        [str(package_root), str(Path(msm.__file__).resolve().parents[1]), os.environ.get("PYTHONPATH")],
                    )
                ),
                "PYTHONDONTWRITEBYTECODE": "1",
            },
            text=True,
            capture_output=True,
            timeout=90,
        )
        assert result.returncode == 0, result.stdout + result.stderr
        image = imageio.imread(output)
        assert image.shape == (240, 320, 4)
        assert image[0, 0, 3] == 0
        assert (image[24:-24, 32:-32, 3] > 0).sum() > 100
        with Image.open(str(output) + ".lit.png") as traced:
            record = json.loads(traced.info["MolSysViewer illumination"])
            assert record["actual"]["denoise"] is False
            assert record["actual"]["iterations"] == 4
            assert traced.size == (160, 120) and traced.convert("RGBA").getpixel((0, 0))[3] == 0
        assert not list(package.glob("tmp*.html"))
    finally:
        for directory in directories:
            directory.chmod(0o755)
