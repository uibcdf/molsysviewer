from __future__ import annotations

import math
from copy import deepcopy
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from smonitor import signal

from ._private.argdigest import digest
from ._private.image_illumination import normalize_illumination
from ._private.publication import PublicationProof
from ._private.publication import compose as _compose_publication


def _workbench_figure_spec(view, *, camera_snapshot=None):
    settings = view._current_figure_spec or {}
    options = dict(
        scale=settings.get("figure_scale", 2.0),
        background=settings.get("figure_background", "white"),
        preset=settings.get("figure_preset", "publication-light"),
        illumination=settings.get("figure_illumination"),
    )
    if camera_snapshot is not None:
        return FigureSpec(camera_snapshot=camera_snapshot, **options)
    return FigureSpec.from_view(view, **options)


@signal(tags=["export", "figure"])
@digest()
def read_figure_evidence(filename, *, skip_digestion=False) -> dict:
    """Verify PNG pixels and sibling MSV bytes and return the producer's observation and recipe."""
    from ._private.figure_bundle import read

    return read(Path(filename))


@dataclass(frozen=True)
class PublicationSpec:
    """Physical layout of a prepared molecular PNG or named molecular views.

    Use `scene`, `side-by-side` or `stacked` for layout and `white`, `dark`
    or `transparent` for paper. With prepared layers a two-panel layout
    requires a plot. With named views the default grid has two columns.
    """

    layout: str = "scene"
    paper: str = "white"
    width_mm: float = 178.0
    ppi: int = 300

    def __post_init__(self):
        if self.layout not in ("scene", "side-by-side", "stacked"):
            raise ValueError("Choose a molecular image, side-by-side or stacked layout.")
        if self.paper not in ("white", "dark", "transparent"):
            raise ValueError("Choose white, dark or transparent paper.")
        if type(self.width_mm) not in (int, float) or not 30 <= self.width_mm <= 500:
            raise ValueError("Choose a paper width from 30 to 500 mm.")
        if type(self.ppi) is not int or self.ppi not in (150, 300, 600):
            raise ValueError("Choose 150, 300 or 600 ppi.")

    @signal(tags=["export", "figure"])
    @digest()
    def compose(
        self,
        molecular_png: str | Path | bytes,
        *,
        annotations: str | Path | bytes | None = None,
        plot: str | Path | bytes | None = None,
        skip_digestion: bool = False,
    ) -> PublicationProof:
        """Validate and freeze paths or bytes as one reproducible proof.

        Annotation PNGs must have the same dimensions as the molecular PNG.
        Static SVG annotations must have the same aspect ratio. A plot can be
        either a PNG or a static SVG. The result does not depend on a live view.
        """
        return _compose_publication(self, molecular_png, annotations, plot)

    @signal(tags=["export", "figure"])
    @digest()
    def review_views(
        self, project, titles: list[str] | tuple[str, ...], *, renderer: str = "native", skip_digestion: bool = False
    ) -> dict:
        """Report content limits and blocked panels without starting a renderer.

        The final layout, installed software and visible mesh budget are
        checked when composing the proof.
        """
        from ._private.publication_panels import review_views

        return review_views(project, titles, renderer)

    @signal(tags=["export", "figure"])
    @digest()
    def compose_views(
        self,
        project,
        titles: list[str] | tuple[str, ...],
        *,
        height_mm: float | None = None,
        margin_mm: float = 3.0,
        cameras: str = "shared",
        legends: str = "independent",
        renderer: str = "native",
        samples: int | None = None,
        blender_executable: str | Path | None = None,
        bundle_path: str | Path | None = None,
        skip_digestion: bool = False,
    ) -> PublicationProof:
        """Freeze two or four named molecular views in reading order.

        Supply an offline `msv.Viewer`. Reopen a saved project to use live
        poses. Shared cameras fit all atoms at one orthographic scale while
        keeping each viewing direction. Choose `cameras="saved"` for exact
        individual poses. A shared legend requires the same property scale
        in every view. The margin also sets the gap between panels.

        Check content with `review_views`. The default uses Mol* ImagePass.
        Select `renderer="cycles"` for structural panels in Blender 4.5
        LTS on CPU (16 samples by default). A new ZIP path saves the proof,
        recipe and full molecular sessions together after all checks pass.
        """
        from ._private.publication_panels import compose_views

        return compose_views(
            self,
            project,
            titles,
            height_mm,
            margin_mm,
            cameras,
            legends,
            renderer=renderer,
            samples=samples,
            blender_executable=blender_executable,
            bundle_path=bundle_path,
        )

    @staticmethod
    @signal(tags=["export", "figure"])
    @digest()
    def replay_views(
        bundle_path: str | Path, *, blender_executable: str | Path | None = None, skip_digestion: bool = False
    ) -> PublicationProof:
        """Regenerate a trusted panel ZIP using its recorded settings and backend.

        Only local configuration selects a Blender executable. Inspect
        `proof.info()["replay"]` for pixel agreement with the original.
        """
        from ._private.publication_bundle import replay

        return replay(bundle_path, blender_executable)


@dataclass(frozen=True)
class FigureSpec:
    """Minimal reusable recipe for figure-oriented PNG export."""

    width_px: int | None = None
    height_px: int | None = None
    scale: float = 2.0
    background: str = "white"
    preset: str = "publication-light"
    camera_snapshot: dict[str, Any] | None = None
    illumination: dict[str, Any] | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "illumination", normalize_illumination(self.illumination))
        if self.width_px is not None and (not isinstance(self.width_px, int) or self.width_px <= 0):
            raise ValueError("FigureSpec.width_px must be a positive integer or None.")
        if self.height_px is not None and (not isinstance(self.height_px, int) or self.height_px <= 0):
            raise ValueError("FigureSpec.height_px must be a positive integer or None.")
        if (
            isinstance(self.scale, bool)
            or not isinstance(self.scale, (int, float))
            or not math.isfinite(self.scale)
            or self.scale <= 0.0
        ):
            raise ValueError("FigureSpec.scale must be a finite positive number.")
        if not isinstance(self.background, str) or not self.background.strip():
            raise ValueError("FigureSpec.background must be a non-empty string.")
        if not isinstance(self.preset, str) or not self.preset.strip():
            raise ValueError("FigureSpec.preset must be a non-empty string.")
        if self.camera_snapshot is not None and not isinstance(self.camera_snapshot, dict):
            raise ValueError("FigureSpec.camera_snapshot must be a dictionary or None.")

    @signal()
    @digest()
    def info(self, *, skip_digestion: bool = False) -> dict[str, Any]:
        """Return a JSON-friendly summary of the figure recipe."""
        return {
            "width_px": self.width_px,
            "height_px": self.height_px,
            "scale": float(self.scale),
            "background": self.background,
            "preset": self.preset,
            "camera_snapshot": deepcopy(self.camera_snapshot),
            **({"illumination": dict(self.illumination)} if self.illumination is not None else {}),
        }

    @classmethod
    @signal()
    @digest()
    def from_view(
        cls,
        view: Any,
        *,
        width_px: int | None = None,
        height_px: int | None = None,
        scale: float = 2.0,
        background: str = "white",
        preset: str = "publication-light",
        illumination: dict[str, Any] | None = None,
        include_camera: bool = True,
        skip_digestion: bool = False,
    ) -> "FigureSpec":
        """Build a figure recipe from the current state of a view.

        At this stage the reusable state captured from the view is intentionally
        narrow and limited to the current camera snapshot.
        """
        camera_snapshot = None
        if include_camera:
            getter = getattr(view, "get_camera_snapshot", None)
            if callable(getter):
                snapshot = getter(skip_digestion=True)
                if isinstance(snapshot, dict):
                    camera_snapshot = dict(snapshot)
        return cls(
            width_px=width_px,
            height_px=height_px,
            scale=scale,
            background=background,
            preset=preset,
            camera_snapshot=camera_snapshot,
            illumination=illumination,
        )

    @signal()
    @digest()
    def with_overrides(
        self,
        *,
        width_px: int | None = None,
        height_px: int | None = None,
        scale: float | None = None,
        background: str | None = None,
        preset: str | None = None,
        camera_snapshot: dict[str, Any] | None = None,
        illumination: dict[str, Any] | None = None,
        include_camera_snapshot: bool = True,
        skip_digestion: bool = False,
    ) -> "FigureSpec":
        """Return a new figure recipe with explicit overrides.

        ``camera_snapshot=None`` keeps the current snapshot unless
        ``include_camera_snapshot`` is set to ``False``.
        """
        updates: dict[str, Any] = {}
        if width_px is not None:
            updates["width_px"] = width_px
        if height_px is not None:
            updates["height_px"] = height_px
        if scale is not None:
            updates["scale"] = scale
        if background is not None:
            updates["background"] = background
        if preset is not None:
            updates["preset"] = preset
        if illumination is not None:
            updates["illumination"] = illumination
        if include_camera_snapshot:
            if camera_snapshot is not None:
                updates["camera_snapshot"] = dict(camera_snapshot)
        else:
            updates["camera_snapshot"] = None
        return replace(self, **updates)

    @signal()
    @digest()
    def build_variants(
        self,
        variants: dict[str, "FigureSpec | dict[str, Any]"],
        *,
        skip_digestion: bool = False,
    ) -> dict[str, "FigureSpec"]:
        """Expand a mapping of named figure variants from this base recipe."""
        if not isinstance(variants, dict) or len(variants) == 0:
            raise ValueError("FigureSpec.build_variants(...) requires a non-empty dictionary.")

        resolved: dict[str, FigureSpec] = {}
        for name, item in variants.items():
            if not isinstance(name, str) or not name.strip():
                raise ValueError("FigureSpec.build_variants(...) requires non-empty string variant names.")
            if isinstance(item, FigureSpec):
                resolved[name.strip()] = item
                continue
            if isinstance(item, dict):
                try:
                    resolved[name.strip()] = self.with_overrides(**item)
                except TypeError as exc:
                    raise ValueError(f"Invalid overrides for figure variant {name!r}: {exc}") from exc
                continue
            raise ValueError(f"Figure variant {name!r} must be a FigureSpec or a dictionary of explicit overrides.")
        return resolved

    @signal()
    @digest()
    def build_publication_variants(
        self, *, include_current: bool = False, skip_digestion: bool = False
    ) -> dict[str, "FigureSpec"]:
        """Return the standard small publication-oriented variant set."""
        variants: dict[str, FigureSpec | dict[str, Any]] = {
            "light": {"background": "white", "preset": "publication-light"},
            "dark": {"background": "dark", "preset": "publication-dark"},
            "transparent": {"background": "transparent", "preset": "publication-light"},
        }
        if include_current:
            variants["current"] = {"background": "current", "preset": "current"}
        return self.build_variants(variants)
