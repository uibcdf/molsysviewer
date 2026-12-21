"""Follow a trusted prepared 181L still from an interactive notebook canvas."""

import asyncio
import math
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic

from .._private.cycles_worker import render_cpu_still
from .._private.smonitor_emit import emit_suppressed_exception
from .frontend_requests import FrontendRequestError

_POLL_INTERVAL = 0.30
_REPLY_TIMEOUT = 1.2
_IMAGES = (("Draft", 320, 240, 4), ("Refined", 640, 480, 12))


def _same_recipe(left, right):
    if left is None or right is None:
        return left is right
    a, b = left["camera"], right["camera"]
    return (
        left["section"] == right["section"]
        and a["mode"] == b["mode"]
        and math.isclose(a["fov"], b["fov"], abs_tol=1e-7)
        and all(
            math.isclose(x, y, abs_tol=2e-5, rel_tol=0)
            for key in ("position", "target", "up")
            for x, y in zip(a[key], b[key], strict=True)
        )
    )


class LinkedCyclesPreview:
    """A notebook comparison pane owned by one view and one preparation."""

    def __init__(self, studio, *, reuse_worker=False):
        from ipywidgets import Button, HBox, Image, Label, VBox

        self.closed = False
        self.receipt = None
        self._studio = studio
        if reuse_worker:
            from .._private.cycles_warm import WarmCyclesWorker

            self._worker = WarmCyclesWorker(studio)
        else:
            self._worker = None
        self._revision = 0
        self._seen = self._requested = self._job = None
        self._loop = asyncio.get_running_loop()
        self.image = Image(format="png", alt="Linked Cycles image")
        self.pinned = Image(format="png", alt="Pinned Cycles image")
        self.status = Label("Waiting for the Mol* canvas.")
        self._pin = Button(description="Pin Cycles image", disabled=True)
        self._close = Button(description="Close linked preview")
        actions = HBox((self._pin, self._close))
        pictures = HBox((self.image, self.pinned))
        self.widget = VBox((self.status, actions, pictures))
        self.widget.add_class("molsysviewer-linked-cycles-preview")
        self._widgets = (self.widget, actions, pictures, self.status, self.image, self.pinned, self._pin, self._close)
        self._pin.on_click(self._pin_clicked)
        self._close.on_click(self._close_clicked)
        self._watcher = self._loop.create_task(self._watch())

    def _invalidate(self, status, *, cancel_job=True):
        self._revision += 1
        self._requested = self.receipt = None
        self.image.value = b""
        self._pin.disabled = True
        self.status.value = status
        if cancel_job and self._job is not None and not self._job.done() and not self._job.cancelling():
            self._job.cancel()

    async def _watch(self):
        missed = 0
        seen_at = monotonic()
        try:
            while not self.closed:
                try:
                    recipe = await self._studio.capture(linked=True, timeout=_REPLY_TIMEOUT)
                except (FrontendRequestError, TimeoutError):
                    missed += 1
                    if missed == 1:
                        await asyncio.sleep(_POLL_INTERVAL)
                        continue
                    recipe = None
                except ValueError:
                    recipe = None
                else:
                    missed = 0
                if self.closed:
                    return
                if not _same_recipe(recipe, self._seen):
                    self._seen = recipe
                    seen_at = monotonic()
                    self._invalidate("Waiting for the Mol* canvas." if recipe is None else "Updating Cycles preview.")
                    if recipe is None and self._worker is not None:
                        if self._job is not None:
                            await asyncio.gather(self._job, return_exceptions=True)
                        await self._worker.close()
                elif recipe is not None and self._requested is None and (self._job is None or self._job.done()):
                    self._requested = recipe
                    self._job = self._loop.create_task(self._render(self._revision, recipe, seen_at))
                await asyncio.sleep(_POLL_INTERVAL)
        finally:
            if self._job is not None:
                await asyncio.gather(self._job, return_exceptions=True)
            if self._worker is not None:
                await self._worker.close()
            self._studio = self._worker = None

    async def _render(self, revision, recipe, seen_at):
        studio = self._studio
        queue_seconds = monotonic() - seen_at
        try:
            with TemporaryDirectory(prefix="msv-linked-cycles-") as stage:
                for label, width, height, samples in _IMAGES:
                    start = monotonic()
                    image = Path(stage) / f"{label}.png"
                    pid = None
                    if self._worker is None:

                        def running(child, _line):
                            nonlocal pid
                            pid = child

                        result = await render_cpu_still(
                            studio.executable,
                            studio.project,
                            image,
                            width=width,
                            height=height,
                            samples=samples,
                            threads=2,
                            project_sha256=studio.project_sha256,
                            source_session_sha256=studio.source_sha256,
                            live_camera=recipe["camera"],
                            live_section=recipe["section"],
                            on_line=running,
                        )
                        blob = image.read_bytes()
                    else:
                        blob, result, pid = await self._worker.render(recipe, (width, height), samples)
                    confirmed = await studio.capture(linked=True, timeout=_REPLY_TIMEOUT)
                    if self.closed or self._revision != revision:
                        return
                    if not _same_recipe(confirmed, recipe):
                        self._seen = confirmed
                        self._invalidate("Updating Cycles preview.", cancel_job=False)
                        return
                    if result["executable_sha256"] != studio.executable_sha256:
                        raise ValueError("The Blender executable changed after configuration.")
                    self.receipt = {
                        "quality": label,
                        "revision": revision,
                        "observation": result,
                        "worker_pid": pid,
                        "seconds": monotonic() - start,
                        "queue_seconds": queue_seconds,
                        "seconds_since_observed_change": monotonic() - seen_at,
                    }
                    self.image.value = blob
                    self._pin.disabled = False
                    self.status.value = f"{label} · linked Cycles"
        except asyncio.CancelledError:
            raise
        except (FrontendRequestError, TimeoutError):
            if not self.closed and self._revision == revision:
                self._seen = None
                self._invalidate("Waiting for the Mol* canvas.", cancel_job=False)
                if self._worker is not None:
                    await self._worker.close()
        except Exception as error:
            emit_suppressed_exception("molsysviewer.viewer.LinkedCyclesPreview", error)
            if not self.closed and self._revision == revision:
                self.status.value = "Cycles could not verify the preview. Move the camera or section to retry."

    def _pin_clicked(self, _):
        self.pinned.value = bytes(self.image.value)
        self.pinned.alt = self.status.value

    def _close_clicked(self, _):
        self.close()

    async def wait_closed(self):
        """Wait for the pane's ongoing capture and renderer to retire."""
        await asyncio.shield(asyncio.gather(self._watcher, return_exceptions=True))

    def close(self):
        """Retire the pane while leaving the interactive canvas open."""
        if self.closed:
            return
        self.closed = True
        self._invalidate("Linked preview closed.")
        self._watcher.cancel()
        self._pin.on_click(self._pin_clicked, remove=True)
        self._close.on_click(self._close_clicked, remove=True)
        self.pinned.value = b""
        for widget in self._widgets:
            widget.close()
            for name in ("layout", "style"):
                if widget.has_trait(name) and name in widget._trait_values:
                    getattr(widget, name).close()
