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
        "molsysviewer.viewer.core",
        "molsysmt",
        "molsysmt._rust",
    ):
        module = importlib.import_module(name)
        source = Path(object.__getattribute__(module, "__dict__")["__file__"]).resolve()
        origins[name] = str(source), hashlib.sha256(source.read_bytes()).hexdigest()
    return origins


async def _receive(root, sessions, expected):
    import asyncio
    import threading

    import molsysviewer as msv

    assert _origins() == expected
    with msv.demo["dialanine"] as other:
        other.title = "Second system"
        other.save_session("second.msv")
    owner = threading.get_ident()
    rows = []
    for member, (count, digest) in sessions.items():
        path = Path(root) / member
        assert hashlib.sha256(path.read_bytes()).hexdigest() == digest
        with msv.demo["pentalanine"] as view:
            previous = view.molsys
            view.annotations.add("original", atom_indices=[0], tag="original")
            before = view.export_state()
            for stage in ("reading_system", "checking_identity"):
                reached = asyncio.Event()
                stages = []

                def observe(record, stage=stage, stages=stages, reached=reached):
                    assert owner == threading.get_ident()
                    stages.append(record["stage"])
                    if record["stage"] == stage:
                        reached.set()

                pending = asyncio.create_task(msv.load_session_async(path, view=view, on_progress=observe))
                await asyncio.wait_for(reached.wait(), 90)
                reader = view._opening.worker
                assert not reader.done() and view.molsys is previous
                if stage == "reading_system":
                    pending.cancel()
                else:
                    await msv.load_session_async("second.msv", view=view)
                try:
                    await pending
                except asyncio.CancelledError:
                    pass
                else:
                    raise AssertionError("An obsolete session reached the destination.")
                await asyncio.wait_for(asyncio.gather(asyncio.wrap_future(reader), return_exceptions=True), 90)
                assert view._opening is None
                if stage == "reading_system":
                    assert view.molsys is previous and view.export_state() == before
                else:
                    assert view.title == "Second system" and view.molsys.get_n_atoms() == 22
                rows.append({"atoms": count, "interrupted_at": stage, "stages": stages.copy()})
            assert await msv.load_session_async(path, view=view) is view
            assert view.molsys.get_n_atoms() == count and view.player.n_structures == 10
            assert view.load_blocks and view.movie._timeline is not None and view._opening is None
            rows.append({"atoms": count, "restored": True, "structures": view.player.n_structures})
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
