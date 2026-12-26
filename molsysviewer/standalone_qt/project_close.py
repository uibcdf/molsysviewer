"""Nonblocking project decisions on the local Qt application's existing event loop."""

from pathlib import Path

from ..viewer.collection import _MEMBERSHIP_LOCK
from ..viewer.project_review import ProjectReview


class WindowProjectGuard:
    def __init__(self, window, owner, qt):
        self.window = window
        self.owner = owner
        self.qt = qt
        self.dialog = None
        self.review = None

    def indicate(self, changes):
        marker = self.window._molsysviewer_chrome.project_marker
        marker.setVisible(bool(changes["collection"] or changes["views"]))

    def cancel(self):
        if self.review is not None:
            self.review.cancel()
            self.review = None
        if self.dialog is not None:
            dialog, self.dialog = self.dialog, None
            dialog.close()
            dialog.deleteLater()

    def _open(self, dialog, complete):
        self.dialog = dialog

        def finished(result):
            if self.dialog is not dialog:
                return
            self.dialog = None
            dialog.deleteLater()
            complete(result)

        dialog.finished.connect(finished)
        dialog.open()

    def _message(self, text):
        box = self.qt["QMessageBox"](self.window)
        box.setWindowTitle("Close project")
        box.setTextFormat(self.qt["QtCore"].Qt.TextFormat.PlainText)
        box.setText(text)
        return box

    def _fail(self, message):
        self.cancel()
        box = self._message(message)
        box.setStandardButtons(box.StandardButton.Ok)
        self._open(box, lambda _: None)

    def request(self):
        if self.dialog is not None:
            self.dialog.raise_()
            return
        if self.owner.closed:
            return
        try:
            with _MEMBERSHIP_LOCK:
                review = ProjectReview(self.owner, scope="project", target=self.owner.active_view.id)
        except Exception:
            self._fail("Could not check the project. Finish pending edits and try again.")
            return
        self.review = review
        if not review.lines:
            self._commit()
            return
        box = self._message("Save this project before closing the window?")
        box.setInformativeText("\n".join([*review.lines, review.omissions, review.blocked]).strip())
        buttons = box.StandardButton
        box.setStandardButtons(buttons.Save | buttons.Discard | buttons.Cancel)
        box.setDefaultButton(buttons.Cancel)
        box.setEscapeButton(buttons.Cancel)
        box.button(buttons.Save).setEnabled(not review.blocked)

        def decided(choice):
            if choice == buttons.Discard:
                self._commit()
            elif choice == buttons.Save:
                self._choose()
            else:
                self.cancel()

        self._open(box, decided)

    def _commit(self):
        with _MEMBERSHIP_LOCK:
            try:
                self.review.validate(self.owner)
            except Exception:
                self._fail("The project changed. Review it again before closing.")
                return
            self.cancel()
            self.window.close()

    def _choose(self):
        picker = self.qt["QFileDialog"](self.window, "Save a new project before closing")
        picker.setAcceptMode(picker.AcceptMode.AcceptSave)
        picker.setNameFilter("MolSysViewer project (*.msvp)")
        picker.setDefaultSuffix("msvp")
        picker.selectFile("project.msvp")

        def selected(result):
            files = picker.selectedFiles()
            if not result or not files:
                self.cancel()
                return
            path = Path(files[0])
            if path.suffix.lower() != ".msvp" or path.exists():
                self._fail("Choose a new .msvp file. Existing files are kept.")
                return
            progress = self._message("Capturing and saving the project…")
            progress.setStandardButtons(progress.StandardButton.Cancel)
            self._open(progress, lambda _: self.cancel())
            review = self.review

            def saved(error):
                if review is not self.review:
                    return
                if error is not None:
                    self._fail(
                        "Could not save the project. Check the file name, current scene and renderer, then retry."
                    )
                    return
                self.cancel()
                self.window.close()

            try:
                with _MEMBERSHIP_LOCK:
                    review.save(self.owner, path, saved)
            except Exception as error:
                saved(error)

        self._open(picker, selected)
