"""Produce two independent 181L views and linked panes in an actual kernel."""

import asyncio
import importlib
import os
from hashlib import file_digest
from pathlib import Path


def _sha(path):
    with Path(path).open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def notebook_cells(output, expected):
    modules = {name: (str(Path(path).resolve()), _sha(path)) for name, path in expected.items()}
    return [
        f"""import json, runpy
from IPython.display import display

fixture = runpy.run_path({str(Path(__file__).resolve())!r})
linked, linked_call = fixture["open_linked"]({modules!r})
for v, pane in linked:
    display(v)
    display(pane.widget)
"""
    ]


def open_linked(modules):
    import psutil

    import molsysviewer as msv

    base = Path(os.environ["MOLSYSVIEWER_RENDERING_DATA"]) / "qualification/pre-1.0"
    session = base / "2026-12-15-181l-publication/publication-egl/181L-publication.msv"
    project = base / "2026-12-20-181l-editable-blender/181L.blend"
    blender = Path(os.environ["MOLSYSVIEWER_181L_BLENDER"]).resolve(strict=True)
    assert _sha(session) == "a9d762649ccaf02713dbc59c835cd6fa7e99094cd7434a3e4a4a8a0fa1c82b76"
    assert _sha(project) == "a22320442a1e979372684a9259e3ccbce2baba974b591e197dcf77b92179aab4"
    assert _sha(blender) == "ea081285213e5e608131885fb35d2c5dbf986e7b1ed51c463f466639045a1355"
    for name, (origin, digest) in modules.items():
        actual = Path(importlib.import_module(name).__file__).resolve()
        assert str(actual) == origin and _sha(actual) == digest, (name, str(actual), _sha(actual))
    host = psutil.Process()
    views, images = [], [[], []]

    def image_record(pane, rows):
        def record(change):
            if change["new"]:
                rows.append(pane.receipt)

        return record

    for reuse, rows in zip((False, True), images, strict=True):
        view = msv.load_session(session)
        view.set_dimensions(width="95%", height="460px")
        view.export.configure_cycles_still(project, session_path=session, blender_executable=blender)
        pane = view.export.open_linked_cycles_preview(reuse_worker=reuse)
        pane.image.observe(image_record(pane, rows), names="value")
        views.append((view, pane))

    async def call(intent, index=0, delta=0):
        v, pane = views[index]
        if intent == "identity":
            return {"views": [v.widget.runtime_viewer_id for v, _ in views], "pid": host.pid, "origins": modules}
        if intent == "section":
            (section,) = v.scene.sections()
            # The saved Section record is explicitly in nm.
            point = v.export_state()["sections"][0]["point"]
            section.set_point([point[0], point[1], point[2] + delta])
            return v.export_state()["sections"][0]["point"]
        if intent == "ledger":
            return images
        if intent == "state":
            try:
                value = await pane._studio.capture(linked=True, timeout=2)
            except Exception as error:
                value = {"error": str(error), "reason": getattr(error, "reason", None)}
            return {"status": pane.status.value, "revision": pane._revision, "native": value, "seen": pane._seen}
        if intent == "active":
            for _ in range(300):
                if pane._job is not None and not pane._job.done():
                    for process in host.children():
                        try:
                            if process.exe() == str(blender):
                                return process.pid
                        except psutil.NoSuchProcess:
                            continue
                await asyncio.sleep(0.015)
            raise AssertionError("The linked renderer did not start.")
        if intent == "idle":
            for _ in range(120):
                pid = images[1][-1]["worker_pid"]
                if not psutil.pid_exists(pid):
                    return {"retired_pid": pid, "rss": host.memory_info().rss}
                await asyncio.sleep(0.1)
            raise AssertionError("Warm preview did not retire.")
        if intent == "retired":
            return not psutil.pid_exists(delta)
        if intent == "close":
            for v, pane in views:
                v.close()
                await pane.wait_closed()
            return all(pane.closed and all(w.comm is None for w in pane._widgets) for _, pane in views)
        raise ValueError(intent)

    return views, call
