"""Worker completions stay on the owner loop and retire with their View."""

import asyncio
import inspect
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest


async def _receive_on_async_host(kind):
    import asyncio
    from concurrent.futures import Future
    from contextvars import ContextVar
    from threading import Thread, get_ident

    from molsysviewer import MolSysView

    current_context = ContextVar("receiver_context", default="fresh")
    owner = get_ident()
    records = []
    submissions = []
    done = asyncio.Event()
    with MolSysView() as view, MolSysView() as witness:
        manager = view.addons.manager
        assert view._widget is None
        assert view._notebook_callbacks._callback_host[0] == kind

        class Deliver:
            _view = view  # A callable with a View must still enqueue during contention.

            def __init__(self, future):
                self.future = future

            def __call__(self):
                try:
                    tag = self.future.result()
                except ValueError:
                    tag = "failed"
                else:
                    view.shapes.add_sphere(tag=tag)
                records.append((tag, get_ident(), current_context.get()))
                if len(records) == 2:
                    done.set()

        def finish_jobs():
            current_context.set("worker")
            success, failure = Future(), Future()
            success.set_result("completed")
            failure.set_exception(ValueError("Worker failure"))
            submissions.extend(manager.post_to_owner(Deliver(future)) for future in (success, failure))

        with manager.system_edits._locked():
            worker = Thread(target=finish_jobs)
            worker.start()
            worker.join(timeout=10)
            assert not worker.is_alive()
            assert submissions == [True, True] and not records
        await asyncio.wait_for(done.wait(), 5)
        assert records == [("completed", owner, "fresh"), ("failed", owner, "fresh")]
        assert view.shapes.tags() == ["completed"]
        assert view._widget is None

        assert manager.post_to_owner(lambda: records.append("queued before close"))
        view.close()
        assert not view._notebook_callbacks._scheduled_callbacks
        assert view._widget is None
        late = Thread(target=lambda: submissions.append(manager.post_to_owner(lambda: records.append("late"))))
        late.start()
        late.join(timeout=5)
        assert not late.is_alive()
        barrier = asyncio.Event()
        assert witness.addons.manager.post_to_owner(barrier.set)
        await asyncio.wait_for(barrier.wait(), 5)
        assert submissions == [True, True, False] and len(records) == 2


def test_owner_completion_dispatches_workers_on_an_existing_asyncio_loop():
    asyncio.run(_receive_on_async_host("asyncio"))


def test_owner_completion_refuses_an_open_view_without_an_owner_loop():
    from molsysviewer import MolSysView

    with MolSysView() as view:
        manager = view.addons.manager
        with pytest.raises(TypeError, match="callable"):
            manager.post_to_owner(None, skip_digestion=True)
        with pytest.raises(RuntimeError, match="has no running notebook or asyncio event loop"):
            manager.post_to_owner(lambda: pytest.fail("A headless View invoked the callback"))
        assert view._widget is None
        assert not view._notebook_callbacks._scheduled_callbacks


@pytest.mark.skipif(
    os.environ.get("MOLSYSVIEWER_OWNER_KERNEL_TEST") != "1",
    reason="Select MOLSYSVIEWER_OWNER_KERNEL_TEST=1 for actual IPython kernel receiving.",
)
def test_owner_completion_dispatches_on_a_real_notebook_kernel(tmp_path):
    import nbformat
    from ipykernel.kernelspec import get_kernel_dict
    from jupyter_client import AsyncKernelManager
    from jupyter_client.kernelspec import KernelSpecManager
    from nbclient import NotebookClient

    import molsysviewer

    kernel_dir = tmp_path / "kernels" / "receiving"
    kernel_dir.mkdir(parents=True)
    (kernel_dir / "kernel.json").write_text(json.dumps(get_kernel_dict()), encoding="utf-8")
    kernels = KernelSpecManager(kernel_dirs=[str(kernel_dir.parent)], ensure_native_kernel=False)
    manager = AsyncKernelManager(
        kernel_name="receiving",
        kernel_spec_manager=kernels,
        connection_file=str(tmp_path / "connection.json"),
        transport="ipc",
        ip=str(tmp_path / "ipc"),
    )
    source = inspect.getsource(_receive_on_async_host)
    notebook = nbformat.v4.new_notebook(
        cells=[
            nbformat.v4.new_code_cell(f"""
from pathlib import Path
import sys
import molsysviewer
assert Path(sys.executable).resolve() == Path({sys.executable!r}).resolve()
assert Path(molsysviewer.__file__).resolve() == Path({molsysviewer.__file__!r}).resolve()
{source}
await _receive_on_async_host('tornado')
print('OWNER_KERNEL_OK')
""")
        ]
    )
    env = {**os.environ, "IPYTHONDIR": str(tmp_path / "ipython")}
    NotebookClient(notebook, km=manager, timeout=45, startup_timeout=25).execute(
        cwd=str(tmp_path), env=env, cleanup_kc=True
    )
    assert any("OWNER_KERNEL_OK" in output.get("text", "") for output in notebook.cells[0].outputs)


def test_owner_completion_dispatches_on_the_native_qt_window_loop():
    pytest.importorskip("PySide6.QtWidgets")
    script = r"""
from concurrent.futures import Future
from threading import Event, Thread, get_ident

from PySide6.QtCore import QCoreApplication, QEvent, QTimer
from PySide6.QtWidgets import QApplication, QWidget
from molsysviewer import MolSysView
from molsysviewer.standalone_qt.utils import QtMessageBridge
from molsysviewer.standalone_qt.view_channel import QtViewChannel

app = QApplication([])
app.setQuitOnLastWindowClosed(False)
owner = get_ident()
records = []
submissions = []
release = Event()

class Window(QWidget):
    def __init__(self):
        super().__init__()
        self.view = MolSysView(transport=QtViewChannel(QtMessageBridge(self, QTimer)))

    def closeEvent(self, event):
        self.view.close()
        super().closeEvent(event)

primary, closing = Window(), Window()
primary.show()
closing.show()
active = primary.view.addons.manager
retired = closing.view.addons.manager

def finish(future):
    try:
        tag = future.result()
    except ValueError:
        tag = 'failed'
    else:
        primary.view.shapes.add_sphere(tag=tag)
    records.append((tag, get_ident()))
    if len(records) == 2:
        QTimer.singleShot(0, app.quit)

def close_before_completion():
    submissions.append(retired.post_to_owner(lambda: records.append('queued before close')))
    closing.close()
    release.set()

def worker():
    assert release.wait(5), 'The native Qt loop must stay responsive during the job'
    submissions.append(retired.post_to_owner(lambda: records.append('late')))
    success, failure = Future(), Future()
    success.set_result('completed')
    failure.set_exception(ValueError('Worker failure'))
    for future in (success, failure):
        submissions.append(active.post_to_owner(lambda future=future: finish(future)))

orphan = QWidget()
orphan_view = MolSysView(transport=QtViewChannel(QtMessageBridge(orphan, QTimer)))
assert orphan_view.addons.manager.post_to_owner(lambda: records.append('destroyed owner'))
orphan.deleteLater()
QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
assert not orphan_view.widget._scheduled_callbacks
assert orphan_view.addons.manager.post_to_owner(lambda: None) is False
orphan_view.close()

thread = Thread(target=worker)
thread.start()
QTimer.singleShot(0, close_before_completion)
QTimer.singleShot(6000, app.quit)
app.exec()
thread.join(timeout=2)
assert not thread.is_alive()
assert records == [('completed', owner), ('failed', owner)], records
assert submissions == [True, False, True, True], submissions
assert closing.view.closed and not closing.view.widget._scheduled_callbacks
assert primary.view.shapes.tags() == ['completed']
primary.close()
print('OWNER_QT_OK', flush=True)
"""
    root = str(Path(__file__).resolve().parents[1])
    env = {
        **os.environ,
        "QT_QPA_PLATFORM": "offscreen",
        "PYTHONPATH": os.pathsep.join(filter(None, [root, os.environ.get("PYTHONPATH")])),
    }
    result = subprocess.run([sys.executable, "-c", script], env=env, capture_output=True, text=True, timeout=30)
    assert result.returncode == 0 and "OWNER_QT_OK" in result.stdout, result.stdout + result.stderr
