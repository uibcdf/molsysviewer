"""An optional notebook pane for samples of a frozen Cycles Movie."""

import asyncio
from pathlib import Path
from tempfile import TemporaryDirectory

from .._private.smonitor_emit import emit_suppressed_exception
from ._movie_playback import _revisions

_QUALITIES = (("Draft", (320, 240), 4), ("Refined", (640, 480), 12))


class MovieCyclesPreview:
    """Scrub a prepared Movie while its Cycles images arrive independently."""

    def __init__(self, movie, profile):
        from ipywidgets import Button, HBox, Image, Label, SelectionSlider, VBox

        self._loop = asyncio.get_running_loop()
        self._movie, self._profile = movie, profile
        self._generation = 0
        self._pending = self._queue = self._active = None
        self.closed = False
        self.receipt = None
        options = [(f"{profile.sampling.time_ms(i):.3f} ms", i) for i in range(profile.sampling.count)]
        self.slider = SelectionSlider(options=options, description="Movie", continuous_update=True)
        self.status = Label("Select a prepared sample.")
        self.image = Image(format="png", alt="Cycles Movie sample")
        self.pinned = Image(format="png", alt="Pinned Cycles Movie sample")
        self._render_button = Button(description="Render sample")
        self._cancel = Button(description="Cancel preview", disabled=True)
        self._pin = Button(description="Pin result", disabled=True)
        self._close = Button(description="Close preview")
        actions = HBox((self._render_button, self._cancel, self._pin, self._close))
        pictures = HBox((self.image, self.pinned))
        self.widget = VBox((self.slider, actions, self.status, pictures))
        self._widgets = (
            self.widget,
            actions,
            pictures,
            self.slider,
            self.status,
            self.image,
            self.pinned,
            self._render_button,
            self._cancel,
            self._pin,
            self._close,
        )
        self.slider.observe(self._selected, names="value")
        self._render_button.on_click(self._render_clicked)
        self._cancel.on_click(self._cancel_clicked)
        self._pin.on_click(self._pin_clicked)
        self._close.on_click(self._close_clicked)

    @property
    def rendering(self):
        return self._queue is not None

    def _selected(self, change):
        self._request(change["new"])

    def _request(self, index):
        if self.closed:
            return
        self.cancel()
        self.status.value = f"Queued · {self._profile.sampling.time_ms(index):.3f} ms"
        self._cancel.disabled = False
        self._pending = self._generation, index
        if self._queue is None:
            self._queue = self._loop.create_task(self._drain())

    def _matches(self, generation, movie, revision, revisions=None):
        return (
            self._generation == generation
            and not self.closed
            and not movie._view.closed
            and self._profile.available(movie)
            and movie._studio.cycles.get(self._profile.sampling.rate) is self._profile
            and movie._studio_revision == revision
            and (revisions is None or _revisions(movie._view) == revisions)
        )

    async def _drain(self):
        try:
            while self._pending is not None:
                generation, index = self._pending
                self._pending = None
                self._active = self._loop.create_task(self._render(generation, index))
                try:
                    await self._active
                except asyncio.CancelledError:
                    pass
                except Exception as error:
                    emit_suppressed_exception("molsysviewer.viewer.MovieCyclesPreview", error)
                    if not self.closed and self._generation == generation:
                        self.status.value = "The prepared sample could not be verified. Select a sample to retry."
                finally:
                    self._active = None
        finally:
            self._queue = None
            if not self.closed:
                self._cancel.disabled = True

    async def _render(self, generation, index):
        # Only the settled slider intent submits a seek and a worker request.
        await asyncio.sleep(0.15)
        movie, profile = self._movie, self._profile
        revision = movie._studio_revision
        if not self._matches(generation, movie, revision):
            return
        at = profile.sampling.time_ms(index)
        sample = await movie.seek_async(at)
        revisions = _revisions(movie._view)
        if sample["time_ms"] != at or not self._matches(generation, movie, revision, revisions):
            return
        with TemporaryDirectory(prefix="msv-cycles-preview-") as stage:
            for label, size, samples in _QUALITIES:
                if not self._matches(generation, movie, revision, revisions):
                    return
                if self.receipt is None:
                    self.status.value = f"Rendering draft · {at:.3f} ms"
                png, observed = await profile.preview_image(
                    index, Path(stage) / f"{label}.png", size=size, samples=samples
                )
                if not self._matches(generation, movie, revision, revisions):
                    return
                self.receipt = {"sample": index, "time_ms": at, "quality": label, "observation": observed}
                self.image.value = png
                self._pin.disabled = False
                self.status.value = f"{label} · {at:.3f} ms"

    def _pin_clicked(self, _):
        self.pinned.value = bytes(self.image.value)
        self.pinned.alt = self.status.value

    def _render_clicked(self, _):
        self._request(self.slider.value)

    def _cancel_clicked(self, _):
        self.cancel()

    def _close_clicked(self, _):
        self.close()

    def cancel(self):
        """Invalidate the current request and retire any child before another starts."""
        if self.closed:
            return
        self._generation += 1
        self._pending = None
        self.receipt = None
        self.image.value = b""
        self._cancel.disabled = self._pin.disabled = True
        self.status.value = "Choose a Movie sample."
        if self._active is not None:
            self._loop.call_soon_threadsafe(self._active.cancel)

    async def wait_idle(self):
        """Wait for the current request and any child-process cleanup."""
        if self._queue is not None:
            await asyncio.shield(self._queue)

    def close(self):
        """Close the notebook comms and release this pane's Movie reference."""
        if self.closed:
            return
        self.cancel()
        self.closed = True
        self.slider.unobserve(self._selected, names="value")
        self._render_button.on_click(self._render_clicked, remove=True)
        self._cancel.on_click(self._cancel_clicked, remove=True)
        self._pin.on_click(self._pin_clicked, remove=True)
        self._close.on_click(self._close_clicked, remove=True)
        self.pinned.value = b""
        for widget in self._widgets:
            widget.close()
            for name in ("layout", "style"):
                if widget.has_trait(name) and name in widget._trait_values:
                    getattr(widget, name).close()
        self._movie = self._profile = None
