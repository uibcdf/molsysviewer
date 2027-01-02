"""Own an isolated real Jupyter/kernel/browser receiving process for #319."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import re
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen

_TAB_PROFILES = ("collection-budget", "collection-stages", "collection-gpu-stages")
_STUDIO_PROFILES = ("studio-interaction", "studio-layers", "studio-comparison")
_LAYERED_CANVAS = ("interaction-layers", "interaction-comparison")
_STARTUP_PROFILES = ("startup", "interaction", *_LAYERED_CANVAS, *_STUDIO_PROFILES)
_PROFILES = (
    *_STARTUP_PROFILES,
    "full",
    "background",
    "lifecycle",
    "frame-authority",
    "scalar-properties",
    "png",
    "movie",
    "movie-story",
    "movie-timing",
    "trajectory-timing",
    "scientific-timing",
    "addon-timing",
    "scale-movie",
    "scale-movie-mount",
    "scale-baseline",
    "result-plots",
    "result-plot-routing",
    "result-plot-destinations",
    "viewer-collection",
    "collection-lifetime",
    "collection-tabs",
    "collection-comparison",
    "collection-interfaces",
    "collection-popups",
    "collection-mixed",
    *_TAB_PROFILES,
    "collection-docs",
    "site-picks",
    "point-placement",
    "point-placement-tabs",
    "studio-review",
    "publication",
    "cycles",
    "cycles-linked",
    "cycles-movie",
)


def _documented_live_state(root: Path) -> str:
    """Receive the exact named live-cell example through the actual kernel."""
    page = root / "docs/content/user/export/state.md"
    matches = re.findall(
        r"^```\{code-block\} python\n:name: live-state-capture\n:caption: [^\n]+\n\n(.*?)^```",
        page.read_text(encoding="utf-8"),
        re.MULTILINE | re.DOTALL,
    )
    assert len(matches) == 1, "State documentation must declare one live-cell example."
    return matches[0]


def _safe_browser_summary(path: Path, *, profile: str | None = None) -> dict:
    """Publish only closed diagnostic vocabulary and bounded integer counts."""
    limit = 1024 * 1024
    try:
        with path.open("rb") as stream:
            raw = stream.read(limit + 1)
    except FileNotFoundError:
        return {"status": "unavailable", "reason": "missing"}
    except OSError:
        return {"status": "unavailable", "reason": "io_error"}
    if len(raw) > limit:
        return {"status": "unavailable", "reason": "oversized"}
    try:
        report = json.loads(raw)
    except (ValueError, UnicodeError, RecursionError):
        return {"status": "unavailable", "reason": "invalid"}
    if isinstance(report, dict) and profile in _TAB_PROFILES:
        expected = "passed" if profile == "collection-budget" else "diagnostic"
        if report.get("outcome") in (expected, "budget_exceeded"):
            return {"status": "available", "outcome": report["outcome"]}
        if report.get("outcome") != "failed":
            return {"status": "unavailable", "reason": "invalid"}
    if not isinstance(report, dict) or report.get("outcome") not in ("passed", "failed"):
        return {"status": "unavailable", "reason": "invalid"}
    summary = {"status": "available", "outcome": report["outcome"]}
    if report["outcome"] == "failed":
        phases = (
            {
                "bootstrap",
                "plain-kernel baseline",
                "canvas popup",
                "popup step pending",
                "popup step pre-save",
                "popup step recovery",
                "cancel late reply",
                "autonomous capture deadline",
                "moving setup",
                "lifecycle open",
                "lifecycle close",
                "lifecycle collection",
                "lifecycle restored active selection",
                "Studio clear view and reload",
                "moving popup",
                "background state",
                "background session",
                "visible retry state",
                "visible retry session",
                "Movie notebook authoring",
                "Movie Python edit",
                "Movie notebook seek",
                "Movie popup camera",
                "Movie detached preview",
                "Movie detached export",
                "Movie session recovery",
                "Movie close cancellation",
                "Movie story launch",
                "Movie story authoring",
                "Movie story preview",
                "Movie story media",
                "Movie story save",
                "Movie story restore",
                "Movie story offline",
                "Cycles launch",
                "Cycles CPU render",
                "Cycles CPU cancellation",
                "Cycles unavailable GPU",
                "Cycles OptiX render",
                "result plot launch",
                "result plot pointer",
                "result plot keyboard",
                "result plot canvas popup",
                "result plot replacement and close",
                "site picks launch",
                "site picks notebook",
                "site picks popup",
                "site picks kernel",
                "point placement launch",
                "point placement empty",
                "point placement cancel",
                "point placement tabs",
                "point placement switch",
                "point placement confirm",
                "point placement loaded popup",
                "point placement close popup",
                "point placement clear output",
                "point placement kernel",
                "studio startup",
                "studio load",
                "studio measurements",
                "studio plot",
                "studio picking",
                "studio cartoon atom preview",
                "studio annotation",
                "studio figure",
                "publication launch",
                "publication 181L",
                "publication TcTIM",
                "publication recovery",
                "scale Movie open",
                "scale Movie seek",
                "scale Movie preview",
                "scale Movie export",
                "scale Movie recovery",
            }
            | {
                f"{api} {origin} {kind}"
                for api in ("Python", "Studio")
                for origin in ("notebook", "popup")
                for kind in ("state", "session")
            }
            | {
                f"Moving {api} {origin} {kind}"
                for api in ("Python", "Studio")
                for origin in ("notebook", "popup")
                for kind in ("state", "session")
            }
            | {f"Moving default Python notebook {kind}" for kind in ("state", "session")}
        )
        error_types = {
            "Error",
            "AssertionError",
            "TimeoutError",
            "TypeError",
            "RangeError",
            "ReferenceError",
            "SyntaxError",
        }
        for source, target, allowed in (("stage", "phase", phases), ("error_type", "error_type", error_types)):
            value = report.get(source)
            summary[target] = value if isinstance(value, str) and value in allowed else "unclassified"
        if report.get("stage") == "moving setup" and report.get("failure_code") == "moving_harness_missing":
            summary["failure_code"] = "moving_harness_missing"
        kernel = report.get("kernel_failure")
        if isinstance(kernel, dict):
            types = {
                "FrontendRequestError",
                "TimeoutError",
                "AssertionError",
                "RuntimeError",
                "ValueError",
                "TypeError",
            }
            reasons = {
                "request_timeout",
                "renderer_refused",
                "frame_changed",
                "scene_changed",
                "system_edit_pending",
                "view_closed",
                "endpoint_closed",
                "no_live_frontend",
                "capture_not_supported",
                "invalid_frame",
                "invalid_playback",
                "invalid_camera",
                "invalid_capture_version",
                "unexpected_box_display",
                "request_capacity",
            }
            summary["kernel_failure"] = {}
            for key, allowed in (("python_error_type", types), ("reason", reasons)):
                value = kernel.get(key)
                summary["kernel_failure"][key] = (
                    value if isinstance(value, str) and value in allowed else "unclassified"
                )
        moving = report.get("moving_failure")
        observation = moving.get("observed") if isinstance(moving, dict) else None
        if isinstance(observation, dict):
            safe = {}
            for key in (
                "disposed",
                "hidden",
                "updating",
                "trajectory",
                "box",
                "shapes",
                "interactions",
                "annotations",
                "movie",
            ):
                if type(observation.get(key)) is bool:
                    safe[key] = observation[key]
            for key in (
                "frame",
                "dynamic_applied",
                "dynamic_pending",
                "dynamic_inflight",
                "dynamic_requests",
                "interaction_requests",
                "requests",
                "replies",
                "held_queries",
                "draws",
            ):
                value = observation.get(key)
                if type(value) is int and -1 <= value <= 1_000_000:
                    safe[key] = value
                elif (
                    key in ("dynamic_applied", "dynamic_pending", "dynamic_inflight")
                    and key in observation
                    and value is None
                ):
                    safe[key] = None
            summary["moving_readiness"] = safe
    for key in (
        "capture_restore_cases",
        "result_plot_activations",
        "site_pick_cases",
        "point_placement_cases",
        "strong_restore_cases",
        "frame_authority_cases",
        "scalar_property_cases",
        "camera_authority_cases",
        "studio_cases",
        "publication_cases",
        "moving_capture_cases",
        "movie_authoring_cases",
        "movie_story_cases",
        "cycles_cases",
        "cycles_linked_cases",
        "cycles_movie_cases",
    ):
        value = report.get(key)
        if type(value) is int and 0 <= value <= 100:
            summary[key] = value
    return summary


def _track_owned_processes(owned):
    """Retain descendants while their known parents still own them."""
    import psutil

    errors = []
    for parent in tuple(owned.values()):
        try:
            if not parent.is_running():
                continue
            for child in parent.children(recursive=True):
                owned[(child.pid, child.create_time())] = child
        except (psutil.NoSuchProcess, psutil.ZombieProcess):
            pass
        except psutil.Error as error:
            errors.append(f"track:{parent.pid}:{type(error).__name__}")
    return errors


def _sample_scale_memory(owned, peaks, launcher):
    """RSS samples of the isolated run. The process sum can count shared pages twice."""
    import psutil

    total = browser = 0
    try:
        descendants = set(launcher.children(recursive=True))
    except psutil.NoSuchProcess:
        descendants = set()
    for process in owned.values():
        try:
            if not process.is_running():
                continue
            rss = process.memory_info().rss
            total += rss
            if process in descendants:
                browser += rss
            peaks["process_rss"] = max(peaks["process_rss"], rss)
        except (psutil.NoSuchProcess, psutil.ZombieProcess):
            continue
    peaks["browser_rss"] = max(peaks.get("browser_rss", 0), browser)
    peaks["tree_rss"] = max(peaks["tree_rss"], total)
    peaks["samples"] += 1


def _stop_owned_processes(owned):
    """Stop only recorded process identities, including reparented children."""
    import psutil

    errors = []

    def live(process):
        try:
            return process.is_running() and process.status() != psutil.STATUS_ZOMBIE
        except (psutil.NoSuchProcess, psutil.ZombieProcess):
            return False
        except psutil.Error as error:
            errors.append(f"status:{process.pid}:{type(error).__name__}")
            return True

    pending = [process for process in reversed(tuple(owned.values())) if live(process)]
    for process in pending:
        try:
            process.terminate()
        except (psutil.NoSuchProcess, psutil.ZombieProcess):
            pass
        except psutil.Error as error:
            errors.append(f"terminate:{process.pid}:{type(error).__name__}")
    try:
        _gone, pending = psutil.wait_procs(pending, timeout=3)
    except psutil.Error as error:
        errors.append(f"wait_terminate:{type(error).__name__}")
    pending = [process for process in pending if live(process)]
    for process in pending:
        if not live(process):
            continue
        try:
            process.kill()
        except (psutil.NoSuchProcess, psutil.ZombieProcess):
            pass
        except psutil.Error as error:
            errors.append(f"kill:{process.pid}:{type(error).__name__}")
    try:
        _gone, pending = psutil.wait_procs(pending, timeout=3)
    except psutil.Error as error:
        errors.append(f"wait_kill:{type(error).__name__}")
    return {"tracked": len(owned), "survivors": [process.pid for process in pending if live(process)], "errors": errors}


def _check_moving_capture_contract(observed: dict) -> None:
    """Require distinct healthy defaults and all delayed scientific controls."""
    cases = observed["moving_cases"]
    assert observed["moving_capture_cases"] == len(cases) == 8
    assert len({case["request_id"] for case in cases}) == 8

    def identity(case):
        return case["origin"], case["method"], case["kind"]

    default = [case for case in cases if case["scenario"] == "default"]
    delayed = [case for case in cases if case["scenario"] == "delayed"]
    assert len(default) == 2 and {identity(case) for case in default} == {
        ("notebook", "Python", kind) for kind in ("state", "session")
    }
    assert len(delayed) == 6 and {identity(case) for case in delayed} == {
        (origin, method, kind)
        for origin, methods in (("notebook", ("Python", "Studio")), ("popup", ("Studio",)))
        for method in methods
        for kind in ("state", "session")
    }
    for case in cases:
        assert case["independent_file_restore"] is True
        assert case["source_identity_and_coordinates_unchanged"] is True
        timeout = case["requested_timeout_ms"]
        assert type(timeout) in (int, float) and 0 < timeout <= 10_000
    for case in default:
        assert case["uses_public_default"] is True
        assert case["requested_timeout_ms"] <= 5_000
        assert case["held_real_queries"] == 0
    for case in delayed:
        assert case["uses_public_default"] is False
        assert case["requested_timeout_ms"] > 5_000
        assert case["held_real_queries"] > 0
        frames = case["frame_changes_after_request"]
        assert len(frames) == 2 and frames[0] != frames[1]


def _node_runtime(executable=None):
    """Resolve an explicit receiving runtime without falling back from a bad choice."""
    selected = executable if executable is not None else os.environ.get("MOLSYSVIEWER_NODE")
    if selected is not None:
        found = shutil.which(str(selected))
        node = Path(found) if found else Path(selected)
    else:
        node = Path(sys.executable).with_name("node.exe" if os.name == "nt" else "node")
        if not node.is_file():
            found = shutil.which("node")
            if not found:
                raise FileNotFoundError("Node is required for actual Jupyter receiving.")
            node = Path(found)
    node = node.resolve(strict=True)
    if not node.is_file():
        raise FileNotFoundError("The selected Node runtime is not a file.")
    version = subprocess.run(
        [str(node), "--version"], capture_output=True, text=True, check=True, timeout=10
    ).stdout.strip()
    if not re.fullmatch(r"v\d+\.\d+\.\d+", version):
        raise ValueError("The selected Node runtime did not report a canonical version.")
    return {"path": str(node), "version": version, "sha256": hashlib.sha256(node.read_bytes()).hexdigest()}


def run(output: Path, *, profile: str = "full", node=None) -> int:
    if profile not in _PROFILES:
        raise ValueError(f"Select a receiving profile from {_PROFILES}.")
    for name in ("jupyterlab", "ipykernel", "anywidget", "psutil"):
        if importlib.util.find_spec(name) is None:
            raise RuntimeError(f"The live Jupyter guard requires {name}.")
    import psutil

    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    directories = ("config", "runtime", "data/kernels/receiving", "notebooks", "workspaces", "settings", "ipython")
    for directory in directories:
        (output / directory).mkdir(parents=True, mode=0o700)
    root = Path(__file__).resolve().parents[1]
    module = importlib.util.find_spec("molsysviewer")
    if module is None:
        raise RuntimeError("MolSysViewer must be importable in the receiving interpreter.")
    node_runtime = _node_runtime(node)
    node = Path(node_runtime["path"])

    # A previous actual Chrome launch exceeded the Unix-socket path limit
    # under the long pytest output path. Browser scratch has a short lifetime
    # and root; caller-owned logs and media stay in output.
    scratch = tempfile.TemporaryDirectory(prefix="msv-jup-", dir="/tmp" if os.name == "posix" else None)
    env = {
        **os.environ,
        "JUPYTER_CONFIG_DIR": str(output / "config"),
        "JUPYTER_RUNTIME_DIR": str(output / "runtime"),
        "JUPYTER_PATH": str(output / "data"),
        "JUPYTER_DATA_DIR": str(output / "data"),
        "JUPYTERLAB_WORKSPACES_DIR": str(output / "workspaces"),
        "JUPYTERLAB_SETTINGS_DIR": str(output / "settings"),
        "IPYTHONDIR": str(output / "ipython"),
        "MPLCONFIGDIR": str(output / "matplotlib"),
        "TMPDIR": scratch.name,
        "TMP": scratch.name,
        "TEMP": scratch.name,
    }
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    token = secrets.token_hex(32)
    settings = output / "settings.json"
    config = output / "config/jupyter_server_config.py"
    server = browser = None
    owned = {}
    interrupted = None
    started = time.monotonic()
    scope = f"Actual Jupyter/kernel/anywidget/Mol* {profile} receiving; no installed or visible Qt claim."
    if profile in {"scale-movie", "scale-movie-mount"}:
        scope = "Actual Jupyter/kernel/anywidget/Mol* scale Movie receiving with verified Linux wheels."
    result = {
        "scope": scope,
        "profile": profile,
        "node_runtime": node_runtime,
        "state": "starting",
        "output": str(output),
    }
    try:
        settings.write_text(
            json.dumps(
                {
                    "port": port,
                    "token": token,
                    "viewer_root": str(root),
                    "output": str(output),
                    "profile": profile,
                }
            )
        )
        settings.chmod(0o600)
        env["MOLSYSVIEWER_JUPYTER_CAPTURE_SETTINGS"] = str(settings)
        # Preserve isolated installed runs across both child interpreters.
        python = [sys.executable, "-I", "-B"] if sys.flags.isolated else [sys.executable]
        (output / "data/kernels/receiving/kernel.json").write_text(
            json.dumps(
                {
                    "argv": [*python, "-m", "ipykernel_launcher", "-f", "{connection_file}"],
                    "display_name": "MolSysViewer capture receiving",
                    "language": "python",
                    "env": {key: env[key] for key in ("PYTHONPATH",) if key in env},
                }
            )
        )
        config.write_text(
            "c = get_config()\n"
            f"c.IdentityProvider.token = {token!r}\n"
            "c.ServerApp.ip = '127.0.0.1'\n"
            f"c.ServerApp.port = {port}\n"
            "c.ServerApp.port_retries = 0\nc.ServerApp.open_browser = False\n"
            f"c.ServerApp.root_dir = {str(output / 'notebooks')!r}\n"
            "c.LabApp.expose_app_in_browser = True\n"
        )
        config.chmod(0o600)
        cell = "\n".join(
            [
                "from pathlib import Path",
                "import ast, copy, json, time, zipfile, threading",
                "import numpy as np",
                "import molsysviewer as msv",
                "import molsysmt as msm",
                f"assert Path(msv.__file__).resolve() == Path({str(module.origin)!r}).resolve()",
                "with msv.demo['pentalanine'] as seed:",
                "    view = seed.extract(structure_indices=[0, 8, 3])",
                "view.player.go_to_structure(2)",
                "view.measurements.add_distance([0], [5], tag='capture-distance')",
                "view.annotations.add('Capture control', atom_indices=[0], tag='capture-label')",
                "_coordinates = msv.pyunitwizard.get_value(view.get_coordinates(), to_unit='angstrom').copy()",
                f"_output = Path({str(output / 'notebooks')!r})",
                "def inspect_file(name, kind):",
                "    path = _output / name",
                "    if kind == 'state':",
                "        state = json.loads(path.read_text())",
                "    else:",
                "        with zipfile.ZipFile(path) as archive:",
                "            state = json.loads(archive.read('state.json'))",
                "    np.testing.assert_array_equal(msv.pyunitwizard.get_value(view.get_coordinates(), to_unit='angstrom'), _coordinates)",
                "    return {'state': state, 'pending_saves': len(view._work_file_saves._pending), 'pending_captures': len(view._frontend_requests._pending)}",
                "async def save_live(name, kind):",
                "    path = _output / name",
                "    if kind == 'state':",
                "        code = compile(_documented_live_state, 'state.md#live-state-capture', 'exec', flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT)",
                "        await eval(code, {'view': view, 'path': path})",
                "    else:",
                "        await view.save_session_async(path)",
                "    return inspect_file(name, kind)",
                "view",
            ]
        )
        notebook = {
            "nbformat": 4,
            "nbformat_minor": 5,
            "metadata": {
                "kernelspec": {
                    "name": "receiving",
                    "display_name": "MolSysViewer capture receiving",
                    "language": "python",
                }
            },
            "cells": [
                {
                    "id": "capture-setup",
                    "cell_type": "code",
                    "metadata": {},
                    "source": cell.splitlines(True),
                    "execution_count": None,
                    "outputs": [],
                }
            ],
        }
        if profile == "png":
            origins = {}
            for name in (
                "molsysviewer.viewer.core",
                "molsysviewer.exports",
                "molsysviewer.widget",
                "molsysviewer.viewer.visual_capture",
                "molsysmt",
                "molsysmt._rust",
            ):
                source = Path(importlib.util.find_spec(name).origin).resolve()
                origins[name] = (str(source), hashlib.sha256(source.read_bytes()).hexdigest())
            notebook["cells"][0]["source"].insert(0, f"_png_origins = {origins!r}\n")
            notebook["cells"].append(
                {
                    "id": "independent-png",
                    "cell_type": "code",
                    "metadata": {},
                    "source": ["witness = msv.demo['dialanine']\n", "witness"],
                    "execution_count": None,
                    "outputs": [],
                }
            )
        elif profile == "lifecycle":
            import runpy

            notebook["cells"] = [
                {
                    "id": f"lifecycle-{index}",
                    "cell_type": "code",
                    "metadata": {},
                    "source": source.splitlines(True),
                    "execution_count": None,
                    "outputs": [],
                }
                for index, source in enumerate(
                    runpy.run_path(str(Path(__file__).with_name("_jupyter_widget_lifecycle.py")))["notebook_cells"]()
                )
            ]
        elif profile in {
            "movie",
            "movie-story",
            "movie-timing",
            "trajectory-timing",
            "scientific-timing",
            "addon-timing",
            "result-plots",
            "result-plot-routing",
            "result-plot-destinations",
            "viewer-collection",
            "collection-lifetime",
            "collection-tabs",
            "collection-comparison",
            "collection-interfaces",
            "collection-popups",
            "collection-mixed",
            *_TAB_PROFILES,
            "collection-docs",
            "site-picks",
            "point-placement",
            "point-placement-tabs",
            "studio-review",
            "publication",
            "cycles",
            "cycles-linked",
            "cycles-movie",
            "scale-movie",
            "scale-movie-mount",
            "scale-baseline",
            *_STARTUP_PROFILES,
        }:
            import runpy

            modules = ("molsysviewer", "molsysmt", "pyunitwizard", "molsysmt._rust")
            if profile in _STARTUP_PROFILES:
                modules += (
                    "molsysviewer.widget",
                    "molsysviewer.viewer.core",
                    "molsysviewer.loaders.load_molsysmt",
                    "molsysviewer.loaders.array_native_molsys",
                )
            if profile in ("studio-layers", "studio-comparison", *_LAYERED_CANVAS):
                from devtools.benchmarks.studio_layers import layer_modules

                modules += layer_modules(comparison=profile.endswith("-comparison"))
            if profile in ("scale-baseline", *_TAB_PROFILES):
                modules += (
                    "molsysviewer.session",
                    "molsysviewer.widget",
                    "molsysviewer.viewer.core",
                    "molsysviewer.viewer.collection",
                    "molsysviewer.viewer.collection_presentation",
                    "molsysviewer.viewer.state",
                    "molsysviewer.viewer.load",
                    "molsysviewer.loaders._composition",
                    "molsysviewer.loaders.load_molsysmt",
                    "molsysviewer.loaders.array_native_molsys",
                    "molsysviewer.loaders._static_topology",
                    "molsysviewer.loaders._typed_topology",
                )
            if profile in (*_TAB_PROFILES, "trajectory-timing", "movie-timing"):
                modules += ("molsysviewer.regions", "molsysviewer.viewer.regions", "molsysviewer.viewer.popup_snapshot")
            if profile in _TAB_PROFILES and os.environ.get("MOLSYSVIEWER_EXPERIMENTAL_TOPOLOGY_CACHE") == "1":
                modules += ("molsysviewer.transport._topology_cache",)
            if profile == "collection-interfaces":
                modules += (
                    "molsysviewer.session",
                    "molsysviewer.viewer.collection_presentation",
                    "molsysviewer.interactions",
                    "molsysviewer.viewer.panel_actions.interface_comparison",
                    "molsysviewer._private.interface_comparison",
                    "molsysmt.interactions.result",
                )
            if profile == "collection-comparison":
                modules += (
                    "molsysviewer.project",
                    "molsysviewer.session",
                    "molsysviewer.viewer.visual_capture",
                    "molsysviewer.viewer.scene",
                    "molsysviewer.viewer.collection_presentation",
                    "molsysviewer.viewer.panel_actions.comparison_tabs",
                    "molsysviewer.viewer.panel_actions._replay",
                    "molsysviewer.viewer.panel_actions.viewport",
                    "molsysviewer._private.argdigest.argument.reference_atom_pairs",
                    "molsysmt.structure.translate",
                    "molsysmt.basic.permute_atoms",
                    "molsysviewer.loaders.json_molsys",
                )
            if profile in ("collection-tabs", "collection-popups", "collection-mixed"):
                modules += (
                    "molsysviewer.project",
                    "molsysviewer.viewer.collection_presentation",
                    "molsysviewer.viewer.project_review",
                )
            if profile == "point-placement-tabs":
                modules += (
                    "molsysviewer.point_placement",
                    "molsysviewer.viewer.collection",
                    "molsysviewer_pharmacophoremt.workspace",
                    "pharmacophoremt",
                )
            if profile == "collection-mixed":
                modules += ("molsysviewer_opencastp._runtime", "molsysviewer_molsysmt.tools")
            if profile == "addon-timing":
                modules += (
                    "molsysviewer.widget",
                    "molsysviewer.addons",
                    "molsysviewer.viewer.visual_capture",
                    "opencastp",
                    "opencastp.molecular",
                    "molsysviewer_opencastp",
                    "molsysviewer_opencastp._runtime",
                )
            if profile == "scientific-timing":
                modules += (
                    "molsysviewer.widget",
                    "molsysviewer.viewer.visual_capture",
                    "molsysviewer.interactions",
                    "molsysviewer.active_selection",
                    "molsysviewer.scene_history",
                    "molsysviewer.viewer.scene",
                    "molsysmt.interactions.hbonds.get_buch_hbonds",
                )
            if profile == "trajectory-timing":
                modules += (
                    "molsysviewer.widget",
                    "molsysviewer.player",
                    "molsysviewer.trajectory_plot",
                    "molsysviewer.viewer.panel_actions",
                    "molsysviewer.viewer.scene",
                    "molsysmt.basic.select",
                    "molsysmt.basic.selector.molsysmt",
                    "molsysmt.structure.get_contacts",
                )
            if profile == "movie-story":
                modules += ("imageio", "imageio_ffmpeg")
            elif profile == "movie-timing":
                modules += (
                    "imageio",
                    "molsysviewer.widget",
                    "molsysviewer.viewer.movie",
                    "molsysviewer.viewer._movie_playback",
                    "molsysviewer.viewer._movie_seek",
                    "molsysviewer.viewer.visual_capture",
                    "molsysviewer.interactions",
                    "molsysviewer.player",
                )
            elif profile == "cycles":
                modules += ("molsysviewer.viewer._cycles_studio", "molsysviewer._private.cycles_worker")
            elif profile == "cycles-linked":
                modules += ("molsysviewer.viewer._cycles_linked", "molsysviewer._private.cycles_warm")
            elif profile == "cycles-movie":
                modules += (
                    "molsysviewer.viewer._movie_cycles",
                    "molsysviewer._private.cycles_worker",
                    "imageio_ffmpeg",
                )
            elif profile == "publication":
                modules += (
                    "molsysviewer.figures",
                    "molsysviewer._private.publication",
                    "molsysviewer.viewer.panel_actions.publication",
                )
            expected = {}
            for name in modules:
                spec = importlib.util.find_spec(name)
                if spec is None or spec.origin is None:
                    raise RuntimeError(f"The {profile} receiving profile requires {name}.")
                expected[name] = spec.origin
            fixture_profile = {
                **dict.fromkeys(_STARTUP_PROFILES, "startup"),
                "scale-movie-mount": "scale-movie",
                "movie-timing": "movie-story",
                "scale-baseline": "scale-movie",
                "collection-stages": "collection-budget",
                "collection-gpu-stages": "collection-budget",
                "result-plot-routing": "result-plots",
                "result-plot-destinations": "result-plots",
            }.get(profile, profile)
            fixture = "_jupyter_" + fixture_profile.replace("-", "_") + ".py"
            helpers = runpy.run_path(str(Path(__file__).with_name(fixture)))
            if profile == "studio-review":
                helpers["prepare_figure"](output)
            options = {"trace_mount": True} if profile == "scale-movie-mount" else {}
            if fixture_profile == "startup":
                options["profile"] = profile
            if profile == "scale-baseline":
                options.update(trace_mount=True, source=True)
            if profile == "scale-baseline" or fixture_profile in {
                "startup",
                "point-placement-tabs",
                "result-plots",
                "viewer-collection",
                "collection-lifetime",
                "collection-tabs",
                "collection-comparison",
                "collection-interfaces",
                "collection-popups",
                "collection-mixed",
                "collection-budget",
                "collection-docs",
            }:
                expected = {
                    name: (origin, hashlib.sha256(Path(origin).read_bytes()).hexdigest())
                    for name, origin in expected.items()
                }
                if fixture_profile == "result-plots":
                    options["two_outputs"] = profile == "result-plot-routing"
                    options["choose_destination"] = profile == "result-plot-destinations"
            if profile in ("scale-baseline", *_TAB_PROFILES, *_STARTUP_PROFILES):
                from molsysviewer.widget import MolSysViewerWidget

                (output / "baseline-inputs.json").write_text(
                    json.dumps({"modules": expected, "runtime": MolSysViewerWidget._viewer_js_digest}, indent=2)
                )
            cells = helpers["notebook_cells"](output, expected, **options)
            notebook["cells"] = [
                {
                    "id": f"{profile}-{index}",
                    "cell_type": "code",
                    "metadata": {},
                    "source": source.splitlines(True),
                    "execution_count": None,
                    "outputs": [],
                }
                for index, source in enumerate(cells)
            ]
        # Only the original setup cell runs the documented save. Collection
        # and benchmark notebooks replace it and can run in a source export.
        setup = notebook["cells"][0]
        if setup["id"] == "capture-setup":
            setup["source"].insert(0, f"_documented_live_state = {_documented_live_state(root)!r}\n")
        (output / "notebooks/capture.ipynb").write_text(json.dumps(notebook))
        with (output / "server.log").open("w") as log:
            (output / "server.log").chmod(0o600)
            server = subprocess.Popen(
                [*python, "-m", "jupyterlab", "--no-browser"],
                cwd=output / "notebooks",
                env=env,
                stdout=log,
                stderr=log,
            )
            process = psutil.Process(server.pid)
            owned[(process.pid, process.create_time())] = process
        deadline = time.monotonic() + 90
        while time.monotonic() < deadline:
            if _track_owned_processes(owned):
                raise RuntimeError("Could not track the isolated Jupyter process tree.")
            if server.poll() is not None:
                raise RuntimeError("The isolated Jupyter server exited before readiness.")
            try:
                request = Request(f"http://127.0.0.1:{port}/api/status", headers={"Authorization": f"token {token}"})
                with urlopen(request, timeout=1) as response:
                    if response.status == 200:
                        break
            except (URLError, TimeoutError):
                time.sleep(0.2)
        else:
            raise TimeoutError("The isolated Jupyter server did not become ready.")
        with (output / "browser.log").open("w") as log:
            (output / "browser.log").chmod(0o600)
            entry = Path(__file__).with_name(
                {
                    "background": "_jupyter_background_capture.mjs",
                    "lifecycle": "_jupyter_widget_lifecycle.mjs",
                    "full": "_jupyter_live_capture.mjs",
                    "frame-authority": "_jupyter_live_capture.mjs",
                    "scalar-properties": "_jupyter_live_capture.mjs",
                    "png": "_jupyter_live_capture.mjs",
                    "movie": "_jupyter_live_capture.mjs",
                    "movie-story": "_jupyter_live_capture.mjs",
                    "movie-timing": "_jupyter_live_capture.mjs",
                    "trajectory-timing": "_jupyter_live_capture.mjs",
                    "scientific-timing": "_jupyter_live_capture.mjs",
                    "addon-timing": "_jupyter_live_capture.mjs",
                    "scale-movie": "_jupyter_scale_movie.mjs",
                    "scale-movie-mount": "_jupyter_scale_movie.mjs",
                    "scale-baseline": "_jupyter_scale_movie.mjs",
                    **dict.fromkeys(_STARTUP_PROFILES, "_jupyter_startup.mjs"),
                    "result-plots": "_jupyter_result_plots.mjs",
                    "result-plot-routing": "_jupyter_result_plots.mjs",
                    "result-plot-destinations": "_jupyter_result_plots.mjs",
                    "viewer-collection": "_jupyter_viewer_collection.mjs",
                    "collection-lifetime": "_jupyter_viewer_collection.mjs",
                    "collection-tabs": "_jupyter_viewer_collection.mjs",
                    "collection-comparison": "_jupyter_viewer_collection.mjs",
                    "collection-interfaces": "_jupyter_viewer_collection.mjs",
                    "collection-popups": "_jupyter_viewer_collection.mjs",
                    "collection-mixed": "_jupyter_viewer_collection.mjs",
                    "collection-budget": "_jupyter_viewer_collection.mjs",
                    "collection-stages": "_jupyter_viewer_collection.mjs",
                    "collection-gpu-stages": "_jupyter_viewer_collection.mjs",
                    "collection-docs": "_jupyter_viewer_collection.mjs",
                    "site-picks": "_jupyter_site_picks.mjs",
                    "point-placement": "_jupyter_point_placement.mjs",
                    "point-placement-tabs": "_jupyter_point_placement.mjs",
                    "studio-review": "_jupyter_studio_review.mjs",
                    "publication": "_jupyter_publication.mjs",
                    "cycles": "_jupyter_live_capture.mjs",
                    "cycles-linked": "_jupyter_live_capture.mjs",
                    "cycles-movie": "_jupyter_live_capture.mjs",
                }[profile]
            )
            browser = subprocess.Popen([str(node), str(entry)], env=env, stdout=log, stderr=log)
            process = psutil.Process(browser.pid)
            owned[(process.pid, process.create_time())] = process
            # At 4 CPU, exact Node-22 receiving reaches seven moving successes
            # after all six stopped roundtrips, then the old 300-second total
            # retires the progressing eighth case (#399, control 975). Allow
            # that last roundtrip and the final camera/cancellation controls;
            # retain each operation's 30-second readiness bound, public
            # five-second capture default and explicit ten-second delays.
            # The PNG profile now includes 30 real cancellation/retry pairs
            # and Movie contention before a full native Studio download.
            result["browser_timeout_seconds"] = {
                "interaction": 600,
                **dict.fromkeys(_LAYERED_CANVAS, 900),
                **dict.fromkeys(_STUDIO_PROFILES, 720),
                "full": 420,
                "movie-story": 360,
                "movie-timing": 660,
                "trajectory-timing": 480,
                "scientific-timing": 240,
                "addon-timing": 300,
                "png": 360,
                "collection-lifetime": 420,
                # Thirty fresh WebGL contexts with stage instrumentation.
                "collection-stages": 420,
                "collection-gpu-stages": 420,
            }.get(profile, 240)
            if profile == "cycles-movie" and env.get("MOLSYSVIEWER_CYCLES_MOVIE_TEST_FPS") == "24":
                # This profile starts from 72 uncached projects and replays the
                # verified films through the API after a real Studio cancellation.
                result["browser_timeout_seconds"] = 420
            deadline = time.monotonic() + result["browser_timeout_seconds"]
            if profile in (
                "scientific-timing",
                "addon-timing",
                "trajectory-timing",
                "movie-timing",
                "scale-baseline",
                *_TAB_PROFILES,
                *_STARTUP_PROFILES,
            ):
                result["peak_bytes"] = {"process_rss": 0, "tree_rss": 0, "samples": 0}
            while browser.poll() is None:
                if _track_owned_processes(owned):
                    raise RuntimeError("Could not track the isolated browser process tree.")
                if "peak_bytes" in result:
                    _sample_scale_memory(owned, result["peak_bytes"], process)
                if time.monotonic() >= deadline:
                    raise TimeoutError("The isolated Jupyter browser guard exceeded its deadline.")
                time.sleep(0.1)
        result["browser_exit_code"] = browser.returncode
        if profile == "full" and browser.returncode == 0:
            _check_moving_capture_contract(json.loads((output / "observations.json").read_text()))
        result.update(state="completed", exit_code=browser.returncode)
    except BaseException as error:
        result.update(state="failed", exit_code=1, error_type=type(error).__name__)
        if not isinstance(error, Exception):
            interrupted = error
        # Raw logs may contain the ephemeral server URL. Keep diagnostics in
        # this owner-only workspace, not a credential-bearing pytest traceback.
    finally:
        cleanup_errors = []
        try:
            cleanup_errors.extend(_track_owned_processes(owned))
        except Exception as error:
            cleanup_errors.append(f"track:{type(error).__name__}")
        if server is not None:
            try:
                request = Request(
                    f"http://127.0.0.1:{port}/api/shutdown", method="POST", headers={"Authorization": f"token {token}"}
                )
                with urlopen(request, timeout=3):
                    pass
                server.wait(timeout=5)
            except (URLError, TimeoutError, subprocess.TimeoutExpired, OSError):
                # The recorded tree below also owns server and kernel fallback
                # termination; a failed graceful shutdown is not a process leak.
                pass
            except Exception as error:
                cleanup_errors.append(f"shutdown:{type(error).__name__}")
        try:
            result["process_cleanup"] = _stop_owned_processes(owned)
            cleanup_errors.extend(result["process_cleanup"]["errors"])
            if result["process_cleanup"]["survivors"]:
                cleanup_errors.append("owned_processes_survived")
        except Exception as error:
            cleanup_errors.append(f"process_cleanup:{type(error).__name__}")
        for child in (browser, server):
            if child is not None:
                try:
                    child.wait(timeout=1)
                except (subprocess.TimeoutExpired, OSError) as error:
                    cleanup_errors.append(f"reap:{child.pid}:{type(error).__name__}")
        for path in (settings, config):
            try:
                path.unlink(missing_ok=True)
            except OSError as error:
                cleanup_errors.append(f"credential_cleanup:{type(error).__name__}")
        try:
            scratch.cleanup()
        except OSError as error:
            cleanup_errors.append(f"scratch_cleanup:{type(error).__name__}")
        if cleanup_errors:
            result.update(state="failed", exit_code=1, cleanup_errors=cleanup_errors)
        result["browser_summary"] = _safe_browser_summary(output / "observations.json", profile=profile)
        result["seconds"] = time.monotonic() - started
        (output / "command-result.json").write_text(json.dumps(result, indent=2) + "\n")
    if interrupted is not None:
        raise interrupted
    print(json.dumps(result))
    return result["exit_code"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--profile", choices=_PROFILES, default="full")
    parser.add_argument("--node", help="Exact Node executable; otherwise MOLSYSVIEWER_NODE or the existing default.")
    arguments = parser.parse_args()
    selected = arguments.output
    if selected is None:
        parent = Path(__file__).resolve().parents[1] / ".pytest_cache" / "live-jupyter"
        parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        # run() creates this unique directory atomically with exist_ok=False.
        # Neither a previous receiving result nor caller output is reused.
        selected = parent / f"capture-{secrets.token_hex(12)}"
    raise SystemExit(run(selected.resolve(), profile=arguments.profile, node=arguments.node))
