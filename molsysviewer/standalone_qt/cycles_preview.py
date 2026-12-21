"""Native presentation of the shared linked Cycles controller."""

import asyncio
import sys
from concurrent.futures import Future
from functools import partial
from pathlib import Path
from threading import Thread

from .._private.smonitor_emit import emit_suppressed_exception
from ..viewer._cycles_linked import LinkedCyclesPreview
from .utils import _import_qt


async def _run_cycles(operation):
    # QtAsyncio owns capture and widgets. A stock loop owns Blender's pipes
    # and process group, including cleanup after an interruption.
    owner = asyncio.get_running_loop()
    started, result = Future(), owner.create_future()

    async def run():
        started.set_result((asyncio.get_running_loop(), asyncio.current_task()))
        return await operation()

    def finish(value, error):
        if error is None:
            result.set_result(value)
        elif isinstance(error, asyncio.CancelledError):
            result.cancel()
        else:
            result.set_exception(error)

    def render():
        try:
            factory = asyncio.ProactorEventLoop if sys.platform == "win32" else asyncio.SelectorEventLoop
            with asyncio.Runner(loop_factory=factory) as runner:
                value = runner.run(run())
        except BaseException as error:
            if not started.done():
                started.set_exception(error)
            owner.call_soon_threadsafe(finish, None, error)
        else:
            owner.call_soon_threadsafe(finish, value, None)

    Thread(target=render, name="MolSysViewer Qt Cycles").start()
    try:
        return await asyncio.shield(result)
    except asyncio.CancelledError:
        if not result.done():
            loop, job = await asyncio.wrap_future(started)
            if not loop.is_closed():
                try:
                    loop.call_soon_threadsafe(job.cancel)
                except RuntimeError:
                    if not loop.is_closed():
                        raise
        # The owning thread resolves only once asyncio.run has reaped Blender.
        await asyncio.shield(asyncio.gather(result, return_exceptions=True))
        raise


class QtCyclesPresentation:
    def __init__(self, window, preview, qt):
        core, gui, widgets = qt["QtCore"], qt["QtGui"], qt["QtWidgets"]
        self._preview = preview
        self._pixmap = gui.QPixmap
        self._file_dialog_class = widgets.QFileDialog
        self._dialog = None
        self._final = None

        class Dock(widgets.QDockWidget):
            def closeEvent(self, event):  # noqa: N802
                preview.close()
                super().closeEvent(event)

        self.widget = Dock("Linked Cycles preview", window)
        self.widget.setObjectName("molsysviewerCyclesPreview")
        contents = widgets.QWidget(self.widget)
        layout = widgets.QVBoxLayout(contents)
        self.status = widgets.QLabel("Waiting for the Mol* canvas.", contents)
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.tabs = widgets.QTabWidget(contents)
        self._live, self._pinned = widgets.QLabel(), widgets.QLabel()
        for title, label in (("Live", self._live), ("Approved", self._pinned)):
            label.setAlignment(core.Qt.AlignmentFlag.AlignCenter)
            panel = widgets.QScrollArea()
            panel.setWidgetResizable(True)
            panel.setWidget(label)
            self.tabs.addTab(panel, title)
        self.tabs.setTabEnabled(1, False)
        layout.addWidget(self.tabs)

        actions = widgets.QHBoxLayout()
        self.approve_button = widgets.QPushButton("Approve current image", contents)
        self.save_button = widgets.QPushButton("Render approved PNG…", contents)
        actions.addWidget(self.approve_button)
        actions.addWidget(self.save_button)
        for button in (self.approve_button, self.save_button):
            button.setEnabled(False)
        self.approve_button.clicked.connect(preview.approve)
        self.save_button.clicked.connect(self._choose_destination)
        layout.addLayout(actions)
        self.export_status = widgets.QLabel(contents)
        self.export_status.setWordWrap(True)
        layout.addWidget(self.export_status)
        self.widget.setWidget(contents)
        window.addDockWidget(core.Qt.DockWidgetArea.RightDockWidgetArea, self.widget)

    def show(self, blob, status):
        self._put(self._live, blob)
        self.approve_button.setEnabled(bool(blob))
        self.set_status(status)

    def pin(self, blob, status):
        self._put(self._pinned, blob)
        self._pinned.setAccessibleName(status)
        self.tabs.setTabEnabled(1, True)
        self.save_button.setEnabled(self._final is None)

    def _put(self, label, blob):
        pixmap = self._pixmap()
        if blob and not pixmap.loadFromData(blob, "PNG"):
            raise ValueError("Qt could not decode the verified Cycles PNG.")
        label.setPixmap(pixmap)

    def set_status(self, message):
        self.status.setText(message)

    def _choose_destination(self):
        if self._dialog is not None:
            return
        dialog = self._dialog = self._file_dialog_class(self.widget, "Render approved Cycles PNG")
        dialog.setAcceptMode(dialog.AcceptMode.AcceptSave)
        dialog.setNameFilter("PNG (*.png)")
        dialog.setDefaultSuffix("png")
        dialog.setOption(dialog.Option.DontConfirmOverwrite)
        dialog.fileSelected.connect(self._file_selected)
        dialog.finished.connect(self._close_dialog)
        dialog.open()

    def _close_dialog(self, *_):
        dialog, self._dialog = self._dialog, None
        if dialog is not None:
            dialog.deleteLater()

    def _file_selected(self, name):
        if self._preview.closed:
            return
        target = Path(name)
        if target.suffix.lower() != ".png":
            self.export_status.setText("Choose a filename ending in .png.")
            return
        self.render_approved(target)

    def render_approved(self, path, **settings):
        if self._preview.closed or self._preview.approved is None or self._final is not None:
            raise ValueError("Approve an image and wait for any active export to finish.")
        self.save_button.setEnabled(False)
        self.export_status.setText("Rendering approved PNG.")
        self._final = asyncio.get_running_loop().create_task(self._preview.approved.render(path, **settings))
        self._final.add_done_callback(self._complete)
        return self._final

    def _complete(self, task):
        self._final = None
        try:
            task.result()
        except asyncio.CancelledError:
            status = "Approved render cancelled."
        except FileExistsError:
            status = "A file already uses that name. Choose another PNG destination."
        except Exception as error:
            emit_suppressed_exception("molsysviewer.standalone_qt.CyclesPreview.render", error)
            status = "Cycles could not publish the approved PNG."
        else:
            status = "Approved PNG saved."
        if not self._preview.closed:
            self.export_status.setText(status)
            self.save_button.setEnabled(True)

    def close(self):
        if self._dialog is not None:
            self._dialog.reject()
        if self._final is not None:
            self._final.cancel()
        parent = self.widget.parentWidget()
        if parent is not None:
            parent.removeDockWidget(self.widget)
        self.widget.hide()
        self.widget.deleteLater()

    async def wait_closed(self):
        if self._final is not None:
            await asyncio.shield(asyncio.gather(self._final, return_exceptions=True))


def open_qt_cycles_preview(window, studio):
    present = partial(QtCyclesPresentation, window, qt=_import_qt())
    preview = LinkedCyclesPreview(studio, present=present, run_render=_run_cycles)
    preview.widget.show()
    return preview
