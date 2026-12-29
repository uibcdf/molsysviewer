"""Run the two pinned HP35 session openings in a fresh IPython kernel.

Invoke as python -m tests._jupyter_async_opening /path/to/qualification/pre-1.0.
The regular tests use small bundled data. This control never starts a renderer.
"""

import hashlib
import importlib
import inspect
import json
import os
import sys
import tempfile
from pathlib import Path

SESSIONS = {
    "2026-12-21-hp35-section-movie/hp35-section.msv": (
        104856,
        "be1f45cd82f8a90fac786bc6c4b87b873d5ae44f396f340edf504005d5dcb167",
    ),
    "2026-12-22-hp35-314568-movie/author-xlarge/hp35-section.msv": (
        314568,
        "590f9974e0817e2e6ee1d03df9a6593b24060df7c4a2e706b32af8d7117d5067",
    ),
}


def _origins():
    origins = {}
    for name in (
        "molsysviewer",
        "molsysviewer.widget",
        "molsysviewer.session",
        "molsysviewer.viewer.load",
        "molsysviewer.viewer._opening",
        "molsysviewer.viewer.state",
        "molsysviewer.loaders._source_records",
        "molsysviewer.viewer.core",
        "molsysmt",
        "molsysmt._rust",
    ):
        module = importlib.import_module(name)
        source = Path(object.__getattribute__(module, "__dict__")["__file__"]).resolve()
        origins[name] = str(source), hashlib.sha256(source.read_bytes()).hexdigest()
    return origins


async def _interrupt(view, path, stage, replacement=None):
    """Separate cancellation acknowledgement, native reader return and replacement."""
    import asyncio
    import threading
    import weakref
    from time import perf_counter_ns as clock

    from molsysviewer.viewer._opening import OpeningCancelled

    import molsysviewer as msv

    owner = threading.get_ident()
    loop = asyncio.get_running_loop()
    reached = asyncio.Event()
    retired = asyncio.Event()
    stamps = {}
    stages = []

    def progress(record):
        assert threading.get_ident() == owner
        stages.append(record["stage"])
        if record["stage"] == stage:
            reached.set()

    def completed(future):
        stamps["reader"] = clock()
        loop.call_soon_threadsafe(retired.set)

    previous = view.molsys
    before = view.export_state()
    start = clock()
    pending = asyncio.create_task(msv.load_session_async(path, view=view, on_progress=progress))
    await asyncio.wait_for(reached.wait(), 90)
    reader = view._opening.worker
    operation = weakref.ref(view._opening)
    worker = weakref.ref(reader)
    reader.add_done_callback(completed)
    assert not reader.done() and view.molsys is previous
    requested = clock()
    if replacement is None:
        pending.cancel()
    else:
        second = asyncio.create_task(msv.load_session_async(replacement, view=view))
    try:
        await pending
    except asyncio.CancelledError as exc:
        acknowledged = clock()
        if replacement is not None:
            assert isinstance(exc.__cause__, OpeningCancelled)
    else:
        raise AssertionError("An obsolete session reached the destination.")
    if replacement is None:
        assert view.molsys is previous and view.export_state() == before
        assert view.history.can_undo() and view.annotations.tags() == ["original"]
    else:
        assert await second is view
        stamps["replacement"] = clock()
        assert view.title == "Second system" and view.molsys.get_n_atoms() == 22
    committed = view.molsys
    state = view.export_state()
    await asyncio.wait_for(retired.wait(), 90)
    error = reader.exception()
    if error is not None and not isinstance(error, OpeningCancelled):
        raise error
    del pending, reader, error
    await asyncio.sleep(0)
    assert view._opening is None and view.molsys is committed and view.export_state() == state
    return {
        "interrupted_at": stage,
        "stages": stages,
        "request_ms": (requested - start) / 1e6,
        "ack_ms": (acknowledged - requested) / 1e6,
        **{key + "_ms": (value - requested) / 1e6 for key, value in stamps.items()},
        "operation_released": operation() is None,
        "reader_released": worker() is None,
    }


async def _receive(root, sessions, expected):
    import zipfile
    from time import perf_counter_ns as clock

    import molsysviewer as msv

    assert _origins() == expected
    with msv.demo["dialanine"] as other:
        other.title = "Second system"
        other.save_session("second.msv")
    rows = []
    for member, (count, digest) in sessions.items():
        path = Path(root) / member
        assert hashlib.sha256(path.read_bytes()).hexdigest() == digest
        with msv.demo["pentalanine"] as view:
            view.annotations.add("original", atom_indices=[0], tag="original")
            rows.append({"atoms": count, **await _interrupt(view, path, "reading_system")})
            rows.append({"atoms": count, **await _interrupt(view, path, "checking_identity", "second.msv")})
            started = clock()
            assert await msv.load_session_async(path, view=view) is view
            elapsed = (clock() - started) / 1e6
            assert view.molsys.get_n_atoms() == count and view.player.n_structures == 10
            assert view._opening is None and list(view.active_selection.atom_indices) == [5, 15]
            with zipfile.ZipFile(path) as archive:
                scene = json.loads(archive.read("state.json"))
                assert view._structure_identity() == scene["structure"]
                assert view._source_state_binding() == scene["sources"]["binding"]
                assert json.loads(json.dumps(view.load_blocks)) == scene["sources"]["records"]
                assert json.loads(json.dumps(view.movie.to_dict())) == json.loads(archive.read("movie.json"))
            rows.append({"atoms": count, "restored": True, "structures": view.player.n_structures, "retry_ms": elapsed})
    assert _origins() == expected
    return rows


def main(root):
    import nbformat
    from ipykernel.kernelspec import get_kernel_dict
    from jupyter_client import AsyncKernelManager
    from jupyter_client.kernelspec import KernelSpecManager
    from nbclient import NotebookClient

    with tempfile.TemporaryDirectory() as scratch:
        work = Path(scratch)
        kernel = work / "kernels" / "opening"
        kernel.mkdir(parents=True)
        (kernel / "kernel.json").write_text(json.dumps(get_kernel_dict()))
        specs = KernelSpecManager(kernel_dirs=[str(kernel.parent)], ensure_native_kernel=False)
        manager = AsyncKernelManager(
            kernel_name="opening",
            kernel_spec_manager=specs,
            connection_file=str(work / "connection.json"),
            transport="ipc",
            ip=str(work / "ipc"),
        )
        cell = f"""
from pathlib import Path
import hashlib, importlib, json, sys
assert Path(sys.executable).resolve() == Path({sys.executable!r}).resolve()
{inspect.getsource(_origins)}
{inspect.getsource(_interrupt)}
{inspect.getsource(_receive)}
rows = await _receive({str(root.resolve())!r}, {SESSIONS!r}, {_origins()!r})
print("C3_OK", json.dumps(rows))
"""
        notebook = nbformat.v4.new_notebook(cells=[nbformat.v4.new_code_cell(cell)])
        NotebookClient(notebook, km=manager, timeout=210, startup_timeout=35).execute(
            cwd=str(work), env={**os.environ, "IPYTHONDIR": str(work / "ipython")}, cleanup_kc=True
        )
        [report] = [o.text for o in notebook.cells[0].outputs if "C3_OK" in o.get("text", "")]
        print(report)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
