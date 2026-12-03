"""Live scientific authority for the integrated Movie receiving scenario."""

import asyncio
import hashlib
import importlib
import os
import runpy
import sys
import traceback
from pathlib import Path

root = Path(__file__).resolve().parents[4]
if os.environ.get("MOLSYSVIEWER_TEST_INSTALLED") != "1":
    sys.path.insert(0, str(root))
from molsysviewer.interactions import _to_plain

import molsysviewer as msv

story_fixture = runpy.run_path(str(root / "tests/_movie_story.py"))


def main():
    work = Path(os.environ["MOLSYSVIEWER_MOVIE_STORY_WORKSPACE"])
    evidence = (
        Path(os.environ["MOLSYSVIEWER_MOVIE_EVIDENCE_DIR"])
        if os.environ.get("MOLSYSVIEWER_MOVIE_EVIDENCE_DIR")
        else None
    )
    origins = {
        name: str(Path(importlib.import_module(name).__file__).resolve())
        for name in ("molsysviewer", "molsysmt", "pyunitwizard", "molsysmt._rust")
    }
    for name, variable in (
        ("molsysviewer", "MOLSYSVIEWER_ROOT"),
        ("molsysmt", "MSV_RECEIVING_INNER_ROOT"),
        ("molsysmt._rust", "MSV_RECEIVING_INNER_ROOT"),
        ("pyunitwizard", "MSV_RECEIVING_SUPPORT_ROOT"),
    ):
        if os.environ.get(variable):
            assert Path(origins[name]).is_relative_to(Path(os.environ[variable]).resolve()), origins
    native_sha = hashlib.sha256(Path(origins["molsysmt._rust"]).read_bytes()).hexdigest()
    if os.environ.get("MOLSYSVIEWER_EXPECTED_NATIVE_SHA256"):
        assert native_sha == os.environ["MOLSYSVIEWER_EXPECTED_NATIVE_SHA256"]
    restoring = os.environ.get("MOLSYSVIEWER_MOVIE_STORY_SESSION")
    if restoring:
        view = msv.load_session(restoring)
        context = view.trajectory_plot.records()[0]["series"][0]["observation"]
    else:
        view, context = story_fixture["make_story_view"]()
    transport = runpy.run_path(str(Path(__file__).with_name("canvas-popup-bridge.py")))
    identity = {
        "python": sys.version,
        "executable": sys.executable,
        "modules": origins,
        "native_sha256": native_sha,
        "restored": bool(restoring),
    }
    with view, story_fixture["receive_movie_story"](view, context, work, identity, evidence=evidence) as operation:
        result, task = None, None

        async def receive(event):
            nonlocal result
            try:
                result = await operation(event)
            except Exception as error:
                result = {"ok": False, "error": str(error), "traceback": traceback.format_exc()}

        def action(owner, event):
            nonlocal result, task
            if "movie_story" in event:
                assert task is None or task.done()
                result = None
                task = asyncio.create_task(receive(event["movie_story"]))
                return True
            if event.get("movie_story_status"):
                return {"movie_story_result": _to_plain(result)}
            return False

        transport["serve"](view, action, async_processing=True)


if __name__ == "__main__":
    main()
