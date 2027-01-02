from __future__ import annotations

from collections.abc import Sequence
from copy import deepcopy
from pathlib import Path
from typing import Any

from depdigest import dep_digest
from smonitor import signal

from ._private.argdigest import digest
from ._private.image_illumination import normalize_illumination
from .figures import FigureSpec


def _shared_runtime_kind(value: Any) -> str:
    """Classify the runtime choice for telemetry without leaking a filesystem path."""
    if value is None:
        return "standalone"
    if isinstance(value, str):
        return "cdn" if value == "cdn" else "shared-directory"
    return "explicit-urls"


def _export_html_signal_extra(args: tuple[Any, ...], kwargs: dict[str, Any]) -> dict[str, Any]:
    def value(index: int, name: str) -> Any:
        if name in kwargs:
            return kwargs[name]
        if len(args) > index:
            return args[index]
        return None

    return {
        "output_filename": value(1, "output_filename"),
        "shared_runtime": _shared_runtime_kind(value(5, "shared_runtime")),
        "include_popout": value(4, "include_popout"),
    }


def _export_image_signal_extra(args: tuple[Any, ...], kwargs: dict[str, Any]) -> dict[str, Any]:
    def value(index: int, name: str) -> Any:
        if name in kwargs:
            return kwargs[name]
        if len(args) > index:
            return args[index]
        return None

    return {
        "output_filename": value(1, "output_filename"),
        "width_px": value(2, "width_px"),
        "height_px": value(3, "height_px"),
        "transparent": value(5, "transparent"),
        "preset": value(6, "preset"),
    }


def _export_figure_signal_extra(args: tuple[Any, ...], kwargs: dict[str, Any]) -> dict[str, Any]:
    def value(index: int, name: str) -> Any:
        if name in kwargs:
            return kwargs[name]
        if len(args) > index:
            return args[index]
        return None

    return {
        "output_filename": value(1, "output_filename"),
        "has_figure_spec": value(2, "figure_spec") is not None,
        "width_px": value(3, "width_px"),
        "height_px": value(4, "height_px"),
        "preset": value(7, "preset"),
    }


def _export_figure_variants_signal_extra(args: tuple[Any, ...], kwargs: dict[str, Any]) -> dict[str, Any]:
    def value(index: int, name: str) -> Any:
        if name in kwargs:
            return kwargs[name]
        if len(args) > index:
            return args[index]
        return None

    variants = value(2, "variants") or {}
    return {
        "output_directory": value(1, "output_directory"),
        "stem": value(3, "stem") or "figure",
        "variant_count": len(variants),
    }


def _export_publication_set_signal_extra(args: tuple[Any, ...], kwargs: dict[str, Any]) -> dict[str, Any]:
    def value(index: int, name: str) -> Any:
        if name in kwargs:
            return kwargs[name]
        if len(args) > index:
            return args[index]
        return None

    return {
        "output_directory": value(1, "output_directory"),
        "stem": value(3, "stem") or "figure",
        "include_current": value(4, "include_current") or False,
        "has_figure_spec": value(2, "figure_spec") is not None,
    }


class ExportManager:
    """Public export namespace for HTML and image outputs."""

    def __init__(self, view: Any) -> None:
        self._view = view
        self._cycles_studio = None
        self._linked_cycles_preview = None
        self._last_cycles_still_observation = None

    @signal(tags=["export", "html"], extra_factory=_export_html_signal_extra)
    @digest()
    def html(
        self,
        output_filename: str,
        *,
        title: str = "MolSysViewer",
        include_controls: bool = True,
        include_popout: bool = True,
        shared_runtime: str | Sequence[str] | None = None,
        inline_messages: bool = True,
        background: str = "auto",
        skip_digestion: bool = False,
    ) -> None:
        """Export the current viewer scene to an HTML file.

        A comparison includes both panes and the recorded atom pairs. The
        standalone page allows local picking and camera motion. Editing
        the correspondence requires a live Python session.

        One question decides the shape of the output: **do several views share a
        runtime, or does this file stand alone?**

        - ``shared_runtime=None`` (default) — a single self-contained file. Send
          it to someone, attach it to a paper, open it anywhere.
        - ``shared_runtime="<directory>"`` — a small file that loads the runtime
          from a copy placed in that directory. This is what a website with more
          than one view wants: the runtime is downloaded once and cached across
          every page.

        Two further values exist for the shared case. ``"cdn"`` addresses the
        published package instead of hosting anything, and a list of URLs gives
        explicit candidates tried in order. See ``View._write_html_impl``
        for the full argument documentation.

        ``background`` decides what the page sits on, which matters because it is
        read somewhere you cannot see:

        - ``"auto"`` (default) — follow the reader's light/dark preference.
        - ``"transparent"`` — clear the canvas with alpha so an embedded view
          shows the host page's own background, whatever colour that is. The right
          answer for a site whose theme the reader can switch by hand, which no
          preference query reports.
        - ``"white"`` / ``"dark"`` — fix it, and ignore both.
        """
        self._view._write_html_impl(  # noqa: SLF001
            output_filename,
            title=title,
            include_controls=include_controls,
            include_popout=include_popout,
            shared_runtime=shared_runtime,
            inline_messages=inline_messages,
            background=background,
        )

    @signal(tags=["export", "image"], extra_factory=_export_image_signal_extra)
    @digest()
    def image(
        self,
        output_filename: str,
        *,
        width_px: int | None = None,
        height_px: int | None = None,
        scale: float = 1.0,
        transparent: bool = False,
        preset: str = "current",
        camera_snapshot: dict[str, Any] | None = None,
        illumination: dict[str, Any] | None = None,
        skip_digestion: bool = False,
    ) -> None:
        """Export a PNG from a native or headless view. Await image_async in a live notebook.

        PNG requires a single viewport. Use HTML to share an interactive comparison.

        For progressive lighting use illumination={"mode": "ssgi", "iterations": 64}.
        Choose a power of two from 4 through 256. Denoising defaults to True.
        Omit illumination to retain the ordinary PNG path and file format.
        """
        self._view._export_image_impl(  # noqa: SLF001
            output_filename,
            width_px=width_px,
            height_px=height_px,
            scale=scale,
            transparent=transparent,
            preset=preset,
            camera_snapshot=camera_snapshot,
            illumination=normalize_illumination(illumination),
        )

    @signal(tags=["export", "image"], extra_factory=_export_image_signal_extra)
    @digest()
    async def image_async(
        self,
        output_filename: str,
        *,
        width_px: int | None = None,
        height_px: int | None = None,
        scale: float = 1.0,
        transparent: bool = False,
        preset: str = "current",
        camera_snapshot: dict[str, Any] | None = None,
        illumination: dict[str, Any] | None = None,
        timeout: float = 5.0,
        skip_digestion: bool = False,
    ) -> None:
        """Capture the live primary canvas without blocking the Jupyter kernel.

        Await this method after the view has loaded. Pause playback and keep
        the scene stable during capture. The timeout in seconds includes
        waiting for scene ownership. Progressive illumination takes the same
        settings as image(). Allow time for tracing and first use. Cancellation before publication leaves
        the destination intact. File validation and writing are synchronous.
        """
        from .viewer.visual_capture import save_live_png

        await save_live_png(
            self._view,
            output_filename,
            timeout=timeout,
            width_px=width_px,
            height_px=height_px,
            scale=scale,
            transparent=transparent,
            preset=preset,
            camera_snapshot=camera_snapshot,
            illumination=normalize_illumination(illumination),
        )

    @signal(tags=["export", "image", "cycles"])
    @digest()
    def configure_cycles_still(
        self,
        filename: str | Path,
        *,
        session_path: str | Path,
        blender_executable: str | Path | None = None,
        samples: int = 32,
        gpu_uuid: str | None = None,
        frozen_geometry: bool = False,
        skip_digestion: bool = False,
    ) -> None:
        """Enable the experimental Cycles still control in the embedded Studio.

        Supply a trusted, self-contained Blender project and its exact source
        session. Use `frozen_geometry=True` for a project prepared from a paused
        structural scene. Keep the matching structure and cuts while changing
        the camera. The default route accepts the prepared 181L and TcTIM projects.
        Studio checks that the scene still matches the source session. Blender 4.5 LTS
        is found on PATH unless an executable is supplied. Rendering uses
        CPU by default. An NVIDIA UUID explicitly selects OptiX.
        """
        studio = self._new_cycles_studio(blender_executable, samples, gpu_uuid, frozen_geometry=frozen_geometry)
        studio.bind_project(filename, session_path)
        self._install_cycles_studio(studio)

    @digest()
    def configure_live_cycles_still(
        self,
        path: str | Path,
        *,
        blender_executable: str | Path | None = None,
        samples: int = 32,
        gpu_uuid: str | None = None,
        skip_digestion: bool = False,
    ) -> None:
        """Prepare and render the current notebook scene from Studio's Export panel.

        Choose an unused ZIP path and an optional Blender 4.5 LTS executable.
        Use a paused perspective canvas with structural representations, static
        regions and structural sections. The ZIP contains an editable Blender
        project, the source session, the Cycles PNG and its provenance.
        """
        from .viewer._cycles_geometry import bundle_destination

        studio = self._new_cycles_studio(blender_executable, samples, gpu_uuid, output=bundle_destination(Path(path)))
        self._install_cycles_studio(studio)

    def _new_cycles_studio(self, blender_executable, samples, gpu_uuid, **options):
        from .viewer._cycles_studio import CyclesStudio

        if self._view.closed:
            raise RuntimeError("The MolSysViewer view is closed.")
        if self._cycles_studio is not None and self._cycles_studio.job_id is not None:
            raise RuntimeError("Cancel the current Cycles job before reconfiguring it.")
        return CyclesStudio(self._view, blender_executable, samples, gpu_uuid, **options)

    def _install_cycles_studio(self, studio):
        self._cycles_studio = studio
        if self._linked_cycles_preview is not None:
            self._linked_cycles_preview.close()
        self._cycles_studio.publish()

    @digest()
    def open_linked_cycles_preview(self, *, reuse_worker: bool = False, skip_digestion: bool = False):
        """Return an opt-in linked pane for a prepared 181L or 1TCD still.

        Configure the trusted still project first and display the returned
        object's `widget` alongside a notebook view. An application-owned
        QtAsyncio host opens a native dock. The pane renders on CPU and
        follows the settled Mol* camera and structural sections. Pin a verified
        preview and call its approved recipe's `render()` to publish a PNG.
        Notebooks can opt into a reused CPU process that retires after five
        idle seconds. Qt runs detached CPU drafts.
        """
        from .viewer._cycles_linked import LinkedCyclesPreview

        studio = self._cycles_studio
        if type(reuse_worker) is not bool:
            raise ValueError("Choose process reuse with a boolean.")
        if self._view.closed or studio is None:
            raise ValueError("Configure a prepared 181L or 1TCD Cycles still before linking a preview.")
        if studio.frozen_geometry:
            raise ValueError("A linked preview requires a project with editable structural sections.")
        pane = self._linked_cycles_preview
        if pane is not None and (not pane.closed or not pane._watcher.done()):
            raise ValueError("Close the current preview and wait for its render process to stop.")
        open_native = getattr(self._view.widget, "_open_linked_cycles_preview", None)
        self._linked_cycles_preview = (
            LinkedCyclesPreview(studio, reuse_worker=reuse_worker)
            if open_native is None
            else open_native(studio, reuse_worker=reuse_worker)
        )
        return self._linked_cycles_preview

    @property
    def last_cycles_still_observation(self) -> dict | None:
        """Return a detached receipt for the most recent completed Studio render."""
        return deepcopy(self._last_cycles_still_observation)

    @signal(tags=["export", "image"])
    @digest()
    def show_cycles_still(
        self, filename: str | Path, *, observation: dict[str, Any], skip_digestion: bool = False
    ) -> None:
        """Show a completed Cycles PNG and its render receipt in the live Studio Export panel.

        Supply the producer receipt as observation after rendering a frozen
        project. The displayed still uses the captured camera and leaves the
        live Mol* scene available for navigation.
        """
        from ._private.cycles_still import studio_cycles_still

        if self._view.closed or not self._view._ready:
            raise RuntimeError("Display the MolSysViewer view before presenting a Cycles still.")
        still = studio_cycles_still(filename, observation)
        self._view._send_runtime_only({"op": "show_studio_cycles_still", "still": still})

    @signal(tags=["export", "figure"], extra_factory=_export_figure_signal_extra)
    @digest()
    def figure(
        self,
        output_filename: str,
        *,
        figure_spec: FigureSpec | dict[str, Any] | None = None,
        width_px: int | None = None,
        height_px: int | None = None,
        scale: float = 2.0,
        background: str = "white",
        preset: str = "publication-light",
        camera_snapshot: dict[str, Any] | None = None,
        illumination: dict[str, Any] | None = None,
        skip_digestion: bool = False,
    ) -> None:
        """Export a first figure-oriented PNG using stronger defaults than raw image export."""
        resolved_width_px = width_px
        resolved_height_px = height_px
        resolved_scale = scale
        resolved_background = background
        resolved_preset = preset
        resolved_camera_snapshot = camera_snapshot

        if figure_spec is not None:
            resolved_width_px = width_px if width_px is not None else figure_spec.width_px
            resolved_height_px = height_px if height_px is not None else figure_spec.height_px
            resolved_scale = scale if scale != 2.0 else figure_spec.scale
            resolved_background = background if background != "white" else figure_spec.background
            resolved_preset = preset if preset != "publication-light" else figure_spec.preset
            if illumination is None:
                illumination = figure_spec.illumination
            resolved_camera_snapshot = camera_snapshot if camera_snapshot is not None else figure_spec.camera_snapshot

        self._view._export_figure_impl(  # noqa: SLF001
            output_filename,
            width_px=resolved_width_px,
            height_px=resolved_height_px,
            scale=resolved_scale,
            background=resolved_background,
            preset=resolved_preset,
            camera_snapshot=resolved_camera_snapshot,
            illumination=normalize_illumination(illumination),
        )

    @signal(tags=["export", "figure"])
    @dep_digest("PIL")
    @digest()
    def figure_bundle(
        self,
        output_directory,
        *,
        observation,
        stem="figure",
        figure_spec=None,
        description=None,
        filename=None,
        skip_digestion=False,
    ) -> Path:
        """Write a PNG with a recoverable observation and its sibling MSV in a new directory.

        By default the PNG is rendered from the saved scene. Pass an existing
        producer PNG as filename for a scientific plot with its own rendering.
        """
        from tempfile import TemporaryDirectory

        from ._private.figure_bundle import encode
        from ._private.figure_observation import normalize_observation
        from .figures import _workbench_figure_spec, read_figure_evidence
        from .session import load_session

        observation = normalize_observation(observation)
        if stem in {".", ".."} or any(c in stem for c in ("/", "\\", ":")):
            raise ValueError("Use a single filename stem for the figure and session.")
        if filename is not None and figure_spec is not None:
            raise ValueError("A producer-rendered PNG supplies its own rendering recipe in the observation.")
        if filename is None:
            self._view._require_single_viewport()
        directory = Path(output_directory)
        if directory.exists():
            raise FileExistsError(directory)
        directory.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=directory.parent) as scratch:
            bundle = Path(scratch) / "bundle"
            bundle.mkdir()
            session = bundle / f"{stem}.msv"
            png = bundle / f"{stem}.png"
            self._view.save_session(session)
            recipe = None
            if filename is None:
                with load_session(session) as restored:
                    spec = figure_spec or _workbench_figure_spec(restored)
                    source = Path(scratch) / "render.png"
                    restored.export.figure(str(source), figure_spec=spec)
                    recipe = spec.info()
            else:
                source = Path(filename)
            encode(source, png, session, recipe, observation, description)
            read_figure_evidence(png)
            bundle.rename(directory)
        return directory / png.name

    @signal(tags=["export", "figure"], extra_factory=_export_figure_variants_signal_extra)
    @digest()
    def figure_variants(
        self,
        output_directory: str,
        *,
        variants: dict[str, FigureSpec],
        stem: str = "figure",
        skip_digestion: bool = False,
    ) -> list[str]:
        """Export a batch of named figure recipes into one directory.

        This is intentionally narrow: callers should derive concrete
        `FigureSpec` objects first, typically from a shared base recipe.
        """
        self._view._require_single_viewport()
        outdir = Path(output_directory)
        outdir.mkdir(parents=True, exist_ok=True)

        written: list[str] = []
        for name, spec in variants.items():
            slug = "".join(ch.lower() if ch.isalnum() else "-" for ch in name).strip("-") or "variant"
            output_filename = outdir / f"{stem}-{slug}.png"
            self.figure(
                str(output_filename),
                figure_spec=spec,
                skip_digestion=True,
            )
            written.append(str(output_filename))
        return written

    @signal(tags=["export", "figure"], extra_factory=_export_publication_set_signal_extra)
    @digest()
    def figure_publication_set(
        self,
        output_directory: str,
        *,
        figure_spec: FigureSpec | dict[str, Any] | None = None,
        stem: str = "figure",
        include_current: bool = False,
        skip_digestion: bool = False,
    ) -> list[str]:
        """Export the standard publication-oriented figure set to one directory."""
        base = FigureSpec() if figure_spec is None else figure_spec
        variants = base.build_publication_variants(include_current=include_current)
        return self.figure_variants(
            output_directory,
            variants=variants,
            stem=stem,
            skip_digestion=True,
        )
