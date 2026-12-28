"""The capability audit: one row per capability, and every checkable column computed.

Written so README, the documentation, the paper and a release cannot make slightly
different claims about the same capability. A table maintained by hand would drift the
week after it was written — that is the failure it exists to prevent — so only the
judgement is declared here and everything verifiable is derived from the repository.

**Declared** (below, in `CAPABILITIES`): what the capability is called, where its public
API lives, which documentation page owns it, where its authority sits, and its status.

**Derived**: how many public callables that API surface has and how many are digested,
which test files and E2E suites cover it, and the first released version that contains its
anchor module — read from git rather than remembered.

    python devtools/capability_audit.py             # the table, as Markdown
    python devtools/capability_audit.py --json      # the same as data
    python devtools/capability_audit.py --write     # regenerate devguide/capability_audit.md

`tests/test_capability_audit.py` fails when a declared path stops existing, when the
generated document falls behind, and when a status claims more than the evidence supports.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DOCUMENT = ROOT / "devguide" / "capability_audit.md"

# Historical local tags are not necessarily published releases. In particular,
# 0.8.0 exists in some developer clones but has no tag in the GitHub repository.
# Keep this explicit so the generated "Since" column is reproducible in CI.
UNPUBLISHED_TAGS = frozenset({"0.8.0"})

sys.path.insert(0, str(Path(__file__).resolve().parent))


@dataclass(frozen=True)
class RenderCheck:
    """An observed host, its executable control and the scope recorded at the time."""

    host: str
    selector: str
    record: str
    observed: str


@dataclass(frozen=True)
class Capability:
    """One row. Everything here is a judgement; everything else is measured."""

    name: str
    #: Prefixes into the public API inventory, e.g. `view.regions.`.
    api: tuple[str, ...]
    #: The module whose first release dates the capability.
    anchor: str
    #: Where the behaviour is decided. Not where the code lives — where the truth lives.
    provenance: str
    #: Documentation page that owns it, relative to the repository root.
    docs: str | None
    #: Python test files, by name.
    unit: tuple[str, ...] = ()
    #: E2E suite names, without the `.e2e.ts`.
    e2e: tuple[str, ...] = ()
    render_checks: tuple[RenderCheck, ...] = ()
    status: str = "stable"
    #: A reproducible benchmark that records environment and methodology, if one exists.
    benchmark: str | None = None
    #: Set when someone has watched this on a real screen, with the date.
    human_observed: str | None = None
    #: Set when the row's honest reading needs a sentence the columns cannot hold.
    note: str | None = None
    #: Required of a `stable` capability that nothing has watched draw: why the label is
    #: deserved anyway. `uibcdf/molsysviewer#65` exists because two rows carried `stable`
    #: with no browser evidence and no statement that this was decided rather than
    #: inherited, and 1.0 is what turns an inherited claim into a published one.
    #:
    #: It is not an escape hatch. A capability that *draws* cannot answer this sentence
    #: honestly, and the guard says so: it accepts only the reason that nothing is drawn.
    stable_without_drawing: str | None = None
    aliases: tuple[str, ...] = field(default_factory=tuple)


#: How we know a capability works. Adapted from MolSysMT's `DOCUMENT_POLICY.md` evidence
#: labels, which qualify a *feature* rather than a report — a different axis from the
#: `verification` field in `devguide/reporting_protocol.md`, which qualifies a report.
#:
#: Their `Parity-tested` and `Scientifically validated` are not here. Both are MolSysMT's
#: questions: comparing equivalent forms, and comparing results against an independent
#: oracle. A viewer renders what MolSysMT computes, so its equivalent question is **did
#: anyone watch it draw** — and that is the one that has caught real defects here. A
#: headless harness that draws once when idle reports everything fine; Chrome's
#: `--virtual-time-budget` fast-forwards the clock without running frames; nobody had ever
#: opened an exported page and looked at its camera until a suite did.
#:
#: The labels are independent, not a ladder. A capability may be benchmarked and never
#: browser-observed.
EVIDENCE = {
    "implemented": "the code path exists and is reachable from the public API",
    "contract-tested": "Python tests exercise the documented behaviour",
    "browser-suite": "a browser scenario is registered in the JavaScript test runner",
    "browser-observed": "a linked JupyterLab run records the Chromium observation",
    "render-observed": "a linked run records a native Qt or Blender result",
    "benchmarked": "a reproducible benchmark records environment and methodology",
    "human-observed": "someone has watched it on a real screen",
}

#: Provenance vocabulary. The distinction the paper needs: what MolSysViewer decides,
#: what it delegates, and what it merely hosts.
PYTHON = "MolSysViewer (Python authority)"
MOLSTAR = "Mol* (rendering authority)"
BROWSER = "Frontend (mirrored to Python)"
MOLSYSMT = "MolSysMT (scientific authority)"
ADDON = "Add-on (external owner)"
JUPYTER = "JupyterLab / Chromium"
QT = "Qt WebEngine"
CYCLES = "Blender Cycles"
PROJECT_RUN = "devguide/pre_1_0_consolidation_plan.md#project-close-and-recovery-b3-and-b4"
COMPARISON_RUN = "devguide/pre_1_0_consolidation_plan.md#comparison-recovery-and-export-d4"
FIGURE_RUN = "devguide/pre_1_0_consolidation_plan.md#portable-publication-figures-f4-and-f5"
QT_PROJECT_CHECK = RenderCheck(
    QT,
    "tests/test_qt_presentations.py::test_project_close_with_a_live_native_canvas",
    PROJECT_RUN,
    "Save on close recovered 1,441 atoms, the camera and two Movie keys on Ixtlilton.",
)
POPUP_CHECK = RenderCheck(
    JUPYTER,
    "tests/test_viewer_collection.py::test_collection_popup_targets_in_jupyterlab",
    "devguide/view_and_viewer_implementation.md#independent-popup-targets-and-transfers",
    "Pinned and following windows switch targets and retire old provider bindings.",
)


CAPABILITIES: tuple[Capability, ...] = (
    Capability(
        name="Views and collection ownership",
        api=(
            "view.show",
            "view.close",
            "molsysviewer.Viewer.show",
            "molsysviewer.Viewer.close",
            "molsysviewer.Viewer.add_view",
            "molsysviewer.Viewer.remove_view",
            "molsysviewer.Viewer.activate_view",
            "molsysviewer.Viewer.activate_view_async",
            "molsysviewer.Viewer.move_view",
            "molsysviewer.Viewer.move_view_async",
            "molsysviewer.Viewer.rejoin_view",
        ),
        anchor="molsysviewer/viewer/collection.py",
        provenance=PYTHON,
        docs="docs/content/user/viewer/collections.md",
        unit=("test_viewer_collection.py", "test_view_close_failure.py", "test_addon_panel_endpoints.py"),
        render_checks=(
            RenderCheck(
                JUPYTER,
                "tests/test_viewer_collection.py::test_independent_collection_tabs_in_jupyterlab",
                PROJECT_RUN,
                "Two collections kept independent frames through redisplay and reviewed closure.",
            ),
            RenderCheck(
                JUPYTER,
                "tests/test_viewer_collection.py::test_collection_lifetime_in_jupyterlab",
                PROJECT_RUN,
                "The final sample after 30 cycles retained zero tracked browser controllers.",
            ),
        ),
        status="experimental",
        note="A View owns its scene and subscriptions. A Viewer owns ordered membership and the active tab. "
        "Closing a collection detaches the members. Manual window review remains open.",
    ),
    Capability(
        name="Collection projects (MSVP)",
        api=("molsysviewer.Viewer.save_project", "molsysviewer.Viewer.save_project_async", "molsysviewer.load_project"),
        anchor="molsysviewer/project.py",
        provenance=PYTHON,
        docs="docs/content/user/export/session.md",
        unit=("test_viewer_project.py", "test_project_close.py", "test_session_movie_recovery.py"),
        render_checks=(
            RenderCheck(
                JUPYTER,
                "tests/test_viewer_collection.py::test_collection_mixed_in_jupyterlab",
                PROJECT_RUN,
                "A fresh kernel recovered five members including live cameras, atom selections and frames.",
            ),
            QT_PROJECT_CHECK,
        ),
        status="experimental",
        note="MSVP stores membership, titles, independent scenes and optional provider data. Reopening assigns "
        "fresh identities. Live saves require a responding renderer for each displayed member.",
    ),
    Capability(
        name="Structure comparison",
        api=("view.set_structure_comparison",),
        anchor="molsysviewer/viewer/scene.py",
        provenance=PYTHON,
        docs="docs/content/user/viewer/studio.md",
        unit=("test_tab_comparison.py", "test_comparison_recovery.py"),
        e2e=("trajectory-comparison",),
        render_checks=(
            RenderCheck(
                JUPYTER,
                "tests/test_tab_comparison.py::test_compare_tabs_in_jupyterlab",
                COMPARISON_RUN,
                "The project recovered both cameras, 1,441 pairs and a mapped pick after the source closed.",
            ),
            RenderCheck(
                QT,
                "tests/test_qt_presentations.py::test_reopen_comparison_with_a_live_native_canvas",
                COMPARISON_RUN,
                "Clicking right atom 16 selected left atom 5 in a reopened dialanine session.",
            ),
        ),
        status="experimental",
        note="Single-view PNG and Movie exports reject a comparison. Use named panels for a paired figure.",
    ),
    Capability(
        name="Whole",
        api=("view.whole.",),
        anchor="molsysviewer/whole.py",
        provenance=PYTHON,
        docs="docs/content/user/scene_management/whole.md",
        unit=("test_whole_api.py", "test_phase12_whole_panel.py"),
        e2e=("global-reprs-across-loads",),
    ),
    Capability(
        name="Regions",
        api=("view.regions.", "view.regions[…]."),
        anchor="molsysviewer/regions.py",
        provenance=PYTHON,
        docs="docs/content/user/scene_management/regions.md",
        unit=(
            "test_region_api_completeness.py",
            "test_region_recipes.py",
            "test_dynamic_regions.py",
            "test_color_layers.py",
        ),
        e2e=("region-hide", "region-subpanel", "range-selection"),
        note="A region survives serialisation as the recipe that produced it, not as an index list.",
    ),
    Capability(
        name="Layers",
        api=("view.layers.",),
        anchor="molsysviewer/layers.py",
        provenance=PYTHON,
        docs="docs/content/user/scene_management/layers.md",
        unit=("test_scene_object_summaries.py", "test_scene_object_identity.py"),
        e2e=("layers-subpanel", "scene-object-identity"),
    ),
    Capability(
        name="Selections and active selection",
        api=("view.selections.", "view.active_selection."),
        anchor="molsysviewer/selections.py",
        provenance=MOLSYSMT,
        docs="docs/content/user/scene_management/selections.md",
        unit=("test_selections.py", "test_active_selection.py"),
        e2e=("selection-subpanel", "range-selection"),
        note="Selection syntax is MolSysMT's; MolSysViewer digests and forwards it.",
    ),
    Capability(
        name="Representations, styles and presets",
        api=("view.styles.", "view.whole.set_representation"),
        anchor="molsysviewer/viewer/representations.py",
        provenance=MOLSTAR,
        docs="docs/content/user/representations/types.md",
        unit=("test_styles.py", "test_documented_representation_types.py", "test_project_style_config.py"),
        e2e=("scene-contracts",),
        note="Type names map 1:1 to Mol* built-ins. `label`, `orientation` and `plane` "
        "are deliberately not types; see the types page.",
    ),
    Capability(
        name="Annotations",
        api=("view.annotations.",),
        anchor="molsysviewer/annotations.py",
        provenance=PYTHON,
        docs="docs/content/user/overlays/labels.md",
        unit=("test_annotations.py",),
        e2e=("annotations-interaction", "annotations-subpanel"),
    ),
    Capability(
        name="Measurements",
        api=("view.measurements.",),
        anchor="molsysviewer/measurements.py",
        provenance=PYTHON,
        docs="docs/content/user/overlays/measurements.md",
        unit=("test_measurements.py",),
        e2e=("measurements-interaction", "measures-subpanel"),
    ),
    Capability(
        name="Shapes",
        api=("view.shapes.",),
        anchor="molsysviewer/shapes/__init__.py",
        provenance=PYTHON,
        docs="docs/content/user/overlays/shapes/index.md",
        unit=("test_shape_digesters.py", "test_geometry_payloads.py", "test_shape_render_status.py"),
        e2e=("shapes-subpanel", "shape-trajectory"),
    ),
    Capability(
        name="Interactions",
        api=("view.interactions.", "view.interactions[…]."),
        anchor="molsysviewer/interactions.py",
        provenance=MOLSYSMT,
        docs="docs/content/user/overlays/interactions.md",
        unit=("test_interactions_api.py", "test_interactions_scene.py", "test_interactions_qualification.py"),
        e2e=("interactions-subpanel", "interactions-geometry", "interactions-calculation"),
        render_checks=(
            RenderCheck(
                JUPYTER,
                "tests/test_tab_comparison.py::test_compare_interfaces_in_jupyterlab",
                "devguide/pre_1_0_consolidation_plan.md#comparing-stored-interfaces-e4",
                "Reopened TcTIM observations retained their frame coverage and interface comparison.",
            ),
        ),
        status="experimental",
        benchmark="interactions_performance.md",
        note="Named scientific analyses, tagged visual sets and native Studio workflows are published "
        "in Viewer 0.24.0 with MolSysMT 0.23.0, including bounded inspection pages, named H5MSM "
        "save and observation selection/focus. The exact public pair passes 16 installed cells; "
        "scientific, browser and measured residency evidence is recorded in interactions_qualification.md. "
        "The API remains experimental before the final 1.0 compatibility decision and exact-candidate "
        "recertification in path_to_1_0.md; native-GPU throughput and arbitrary large-system limits "
        "are not certified.",
    ),
    Capability(
        name="Trajectories and frames",
        api=("view.player.",),
        anchor="molsysviewer/player.py",
        provenance=PYTHON,
        docs="docs/content/user/movie/playback.md",
        unit=("test_playback_digesters.py", "test_structure_stream_ordering.py"),
        e2e=("shape-trajectory", "array-native-load"),
        benchmark="performance/trajectory_transport_baseline_2026_07.md",
    ),
    Capability(
        name="Trajectory plot",
        api=("view.trajectory_plot.",),
        anchor="molsysviewer/trajectory_plot.py",
        provenance=PYTHON,
        docs="docs/content/user/overlays/trajectory_plot.md",
        unit=("test_trajectory_plot.py", "test_trajectory_plot_series.py"),
        e2e=("trajectory-plot",),
        status="experimental",
        note="Observed drawing since 2026-09-05: the card, one polyline per series with "
        "a point per frame, and the labels the caller asked for.",
    ),
    Capability(
        name="Movie",
        api=("view.movie.",),
        anchor="molsysviewer/viewer/movie.py",
        provenance=PYTHON,
        docs="docs/content/user/movie/export.md",
        unit=("test_movie.py", "test_movie_timeline.py", "test_movie_export.py", "test_movie_story.py"),
        e2e=("movie-playback", "movie-seek", "movie-studio", "movie-story"),
        render_checks=(
            RenderCheck(
                JUPYTER,
                "tests/test_movie_studio.py::test_live_jupyter_prepared_cycles_movie",
                "devguide/development_data.md#december-20-native-jupyter-cycles-movie-at-24-fps",
                "Studio exported the prepared HED Cycles Movie at 24 fps with a decoder receipt.",
            ),
        ),
        status="experimental",
        note="Version 1 covers the published legacy timeline. The development version-2 "
        "timeline evaluates independent tracks in Python and JavaScript, supports live Studio "
        "authoring and preview, and saves with the molecular session. The core Movie story "
        "exercises PNG ZIP, MP4, WebM, independent session recovery and offline HTML playback. "
        "Version-2 authoring and export are experimental development features.",
    ),
    Capability(
        name="Camera",
        api=("view.camera.", "view.get_camera_snapshot", "view.set_camera_snapshot", "view.zoom"),
        anchor="molsysviewer/viewer/camera.py",
        provenance=BROWSER,
        # Found by writing the pages the audit said were missing: this one never was.
        # `docs=None` was recorded after looking for `user/scene/camera.md`, without
        # checking whether another page already owned the capability.
        docs="docs/content/user/viewer/camera_and_controls.ipynb",
        unit=("test_camera_snapshot_request.py", "test_zoom.py"),
        e2e=("exported-page-framing",),
        note="The camera cache stores frontend snapshots and explicit Python snapshots. "
        "An empty cache returns None. Contract S9 holds camera authority.",
    ),
    Capability(
        name="save_state / load_state",
        api=("view.save_state", "view.save_state_async", "view.load_state", "view.export_state", "view.import_state"),
        anchor="molsysviewer/viewer/state.py",
        provenance=PYTHON,
        docs="docs/content/user/export/state.md",
        unit=(
            "test_state_serialization.py",
            "test_state_v2.py",
            "test_state_sections.py",
            "test_state_structure_identity.py",
            "test_state_view_state.py",
            "test_state_focus_overlays.py",
            "test_live_state_capture.py",
        ),
        e2e=("moving-state-capture", "moving-capture-lifecycle"),
        note="The stable version-2 JSON format stores the scene and its vantage point. "
        "It can resolve saved atom references against another compatible structure. "
        "Published 0.24.0 provides synchronous state saving and loading. Development "
        "source adds asynchronous capture of a coherent live frame and view. Browser "
        "tests verify the captured presentation and its independent restoration.",
    ),
    Capability(
        name="save_session / load_session",
        api=(
            "view.save_session",
            "view.save_session_async",
            "molsysviewer.load_session",
            "molsysviewer.load_session_async",
        ),
        anchor="molsysviewer/session.py",
        provenance=PYTHON,
        docs="docs/content/user/export/session.md",
        unit=("test_session_bundle.py", "test_session_h5msm_migration.py"),
        e2e=("moving-state-capture", "moving-capture-lifecycle", "movie-story"),
        render_checks=(
            RenderCheck(
                JUPYTER,
                "tests/test_jupyter_live_capture.py::test_live_jupyter_work_files",
                "devguide/development_data.md#december-14-popup-navigation-capture-and-movie",
                "Moving session capture and recovery ran with a browser and a live kernel.",
            ),
        ),
        status="experimental",
        note="The experimental `.msv` container stores the scene and H5MSM molecular "
        "data for independent reopening. Published 0.24.0 provides synchronous session "
        "saving and loading. Development tests cover H5MSM schemas 0.5 and 1.0, named "
        "analyses, live capture, recovery and a saved Movie recipe. Size depends on "
        "the molecular system and trajectory included in the session.",
    ),
    Capability(
        name="PNG and single-view figures",
        api=(
            "view.export.image",
            "view.export.image_async",
            "view.export.figure",
            "view.export.figure_bundle",
            "view.export.figure_variants",
            "view.export.figure_publication_set",
        ),
        anchor="molsysviewer/exports.py",
        provenance=MOLSTAR,
        docs="docs/content/user/cookbook/figure_export_workbench.md",
        unit=("test_image_export_request.py", "test_figure_bundle_precision.py", "test_figure_observations.py"),
        e2e=("studio-image-export", "studio-illumination"),
        render_checks=(
            RenderCheck(
                JUPYTER,
                "tests/test_image_export_request.py::test_live_jupyter_png_cancellation_and_recovery",
                "devguide/development_data.md#december-17-progressive-lighting",
                "Two 160 × 120 images and two Movie frames matched the earlier RGBA hashes.",
            ),
        ),
        status="experimental",
        note="The live asynchronous path depends on its selected canvas. A saved figure bundle pairs a PNG "
        "with an MSV and an observation.",
    ),
    Capability(
        name="Publication figures and replay",
        api=("molsysviewer.PublicationSpec.",),
        anchor="molsysviewer/figures.py",
        provenance=PYTHON,
        docs="docs/content/user/cookbook/figure_export_workbench.md",
        unit=("test_publication_proof.py", "test_publication_panels.py", "test_publication_replay.py"),
        render_checks=(
            RenderCheck(
                QT,
                "tests/test_publication_replay.py::test_native_replay_with_relocated_inputs_and_late_changes",
                FIGURE_RUN,
                "Native replay reproduced the two-panel and four-panel PNGs after relocation.",
            ),
            RenderCheck(
                CYCLES,
                "tests/test_publication_replay.py::test_cycles_replay_and_cross_renderer_witnesses",
                FIGURE_RUN,
                "CPU replay matched its own PNGs. Cross-engine checks compared masks and atom projections.",
            ),
        ),
        status="experimental",
        note="Named offline views can use native capture or structural Cycles. The replay records cover "
        "small peptide fixtures and the declared renderer versions.",
    ),
    Capability(
        name="Studio Cycles stills",
        api=(
            "view.export.configure_cycles_still",
            "view.export.configure_live_cycles_still",
            "view.export.open_linked_cycles_preview",
            "view.export.show_cycles_still",
        ),
        anchor="molsysviewer/exports.py",
        provenance=CYCLES,
        docs="docs/content/user/viewer/studio.md",
        unit=("test_studio_cycles_still.py", "test_181l_cycles_figure.py"),
        render_checks=(
            RenderCheck(
                JUPYTER,
                "tests/test_jupyter_live_capture.py::test_live_jupyter_cycles",
                "devguide/development_data.md#december-20-native-jupyter-cycles",
                "Studio displayed the completed 181L stills alongside Mol*. The run includes CPU and OptiX receipts.",
            ),
        ),
        status="experimental",
        note="Blender is optional. CPU and OptiX availability depend on the selected executable and device.",
    ),
    Capability(
        name="HTML export and replay",
        api=("view.export.html",),
        anchor="molsysviewer/exports.py",
        provenance=PYTHON,
        docs="docs/content/user/export/index.md",
        unit=(
            "test_write_html.py",
            "test_export_runtime_source.py",
            "test_exported_page_opens_from_disk.py",
            "test_static_export_snapshot.py",
        ),
        e2e=("export-replay", "exported-page-framing", "exported-page-colour"),
        note="The core browser framing suite opens a relocated self-contained HTML "
        "file offline. PNG figures have their own "
        "[export API documentation](../docs/content/developer/public_api.md#exports).",
    ),
    Capability(
        name="Popup",
        api=("view.build_popup_scene_snapshot",),
        anchor="molsysviewer/viewer/popup_snapshot.py",
        provenance=PYTHON,
        docs="docs/content/developer/standalone_surfaces.md",
        unit=(
            "test_popup_snapshot.py",
            "test_popup_snapshot_fidelity.py",
            "test_popup_snapshot_completeness.py",
            "test_transport_ownership.py",
        ),
        e2e=("popup-channel", "endpoint-lifecycle", "panel-popup-welcome"),
        render_checks=(POPUP_CHECK,),
        benchmark="performance/qt_payload_copies_and_endpoint_isolation_2026_08.md",
    ),
    Capability(
        name="Remote sessions",
        api=("molsysviewer.remote.",),
        anchor="molsysviewer/remote/__init__.py",
        provenance=PYTHON,
        docs="docs/content/user/remote/index.md",
        unit=(
            "test_remote_session_service.py",
            "test_remote_view_channel.py",
            "test_remote_session_router.py",
            "test_remote_render_worker.py",
            "test_remote_protocol.py",
            "test_remote_cli.py",
        ),
        e2e=("remote-client-rendering", "remote-session"),
        status="experimental",
        note="The `molsysviewer-server` entry point is an unsupported preview for 1.0. "
        "Client and managed worker diagnostics run in the separate `remote-portable` "
        "and `server-gpu` lanes. The 2026-09-05 server-side observation on spika "
        "records working WebGL2 on that host (uibcdf/molsysviewer#84). Supported remote "
        "workflows and release qualification are post-1.0 (uibcdf/molsysviewer#100).",
    ),
    Capability(
        name="Standalone (Qt host)",
        api=("molsysviewer.launch_standalone_qt0", "molsysviewer.create_standalone_qt0_window"),
        anchor="molsysviewer/standalone_qt/__init__.py",
        provenance=PYTHON,
        docs="docs/content/developer/standalone_surfaces.md",
        unit=("test_standalone.py", "test_qt_transport_contract.py", "test_qt_live_capture.py"),
        e2e=("qt-live-reload",),
        render_checks=(QT_PROJECT_CHECK,),
        status="experimental",
        benchmark="performance/qt_transport_baseline_2026_07.md",
        human_observed="2026-07-04 — rendering, transport, the persistent view, context "
        "menus and camera interaction. The session also found the live "
        "reload defect (#35), which is what a person watching is for.",
        note="The Chromium reload suite covers the transport contract. The separate "
        "Qt workflow exercises the experimental host with software WebGL, and actual "
        "local Qt/WebEngine/NVIDIA receiving covers moving capture and resource "
        "ownership. See core_qt_qualification.md and "
        "qt_native_moving_identity_receiving_20261108.json. Native host qualification "
        "remains experimental for 1.0.",
    ),
    Capability(
        name="Add-ons",
        api=("molsysviewer.addons.", "view.addons."),
        anchor="molsysviewer/addons.py",
        provenance=ADDON,
        docs="docs/content/developer/addons.md",
        unit=("test_addons.py", "test_readme_addon_table.py", "test_addon_panel_endpoints.py"),
        e2e=("panel-popup-welcome",),
        render_checks=(POPUP_CHECK,),
        note="MolSysViewer owns the host contract; each toolkit owns and ships its "
        "integration. Maturity is declared per add-on. The managed-edit source "
        "receiver is experimental and is classified separately below.",
    ),
    Capability(
        name="Managed system edits",
        api=("view.addons.manager.system_edits.",),
        anchor="molsysviewer/system_edits.py",
        provenance=PYTHON,
        docs="docs/content/developer/addons.md",
        unit=("test_managed_system_edits.py",),
        e2e=("coordinate-edits",),
        status="experimental",
        note="Source receiving for provider-owned retained-axis edits, map composition, "
        "pending-state gates and projection retry. This does not qualify every "
        "provider writer or a published package pair; molecular Undo and raw external "
        "write observation are outside the contract. Capability rows can overlap: "
        "the Add-ons navigation prefix also reaches these five controls.",
    ),
    Capability(
        name="MolSysMT integration",
        # `view.get`, `view.select` and `view.convert` were here until 2026-09-04 and had
        # not existed since the 0.22 API simplification removed them. `view.convert`
        # matched nothing; `view.get` was worse -- prefix matching absorbed ten unrelated
        # `view.get_*` event accessors into a row whose provenance is MolSysMT's
        # (uibcdf/molsysviewer#79).
        api=("view.extract", "view.whole.get", "view.whole.convert", "view.regions[…].get", "view.regions[…].convert"),
        anchor="molsysviewer/viewer/molsysmt_interface.py",
        provenance=MOLSYSMT,
        docs="docs/content/user/introduction/molsysmt.md",
        unit=("test_argument_name_normalization.py", "test_support_integrations.py", "test_tools_basic.py"),
        e2e=("structure-data-relay",),
        note="Digestion is MolSysMT's; only the caller named in an error is ours. "
        "`contains` and `is_composed_of` were removed -- `get` answers both "
        "(`get(n_waters=True) > 0`, and the set of `molecule_type`) and `msm.*` "
        "still has them. See uibcdf/molsysviewer#71.",
    ),
    Capability(
        name="Units",
        api=("molsysviewer.config.set_default_standard_units",),
        anchor="molsysviewer/_pyunitwizard.py",
        provenance="PyUnitWizard (unit authority)",
        docs="docs/content/user/introduction/units.md",
        unit=("test_public_output_units.py", "test_boundary_digesters.py"),
        stable_without_drawing="A policy about argument values, enforced before anything "
        "reaches the frontend. There is no pixel it could be watched "
        "producing.",
        note="Physical magnitudes are quantities, never bare numbers.",
    ),
)


def _first_release_containing(path: str) -> str:
    """The first tag that contains the commit which added `path`.

    Read from git because a hand-written 'available since' is the column most likely to be
    wrong and least likely to be noticed. Search every retained history: this repository
    has paths whose pre-0.20 and current lineages contain distinct add commits, while the
    release tags that preserve the older lineage remain authoritative for ``Since``.
    """
    adding = subprocess.run(
        ["git", "log", "--all", "--diff-filter=A", "--format=%H", "--", path],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    ).stdout.split()
    if not adding:
        return "unknown"

    containing = set()
    for commit in adding:
        containing.update(
            subprocess.run(
                ["git", "tag", "--contains", commit],
                cwd=ROOT,
                capture_output=True,
                text=True,
                check=False,
            ).stdout.split()
        )
    if not containing:
        return "unreleased"

    tags_by_date = subprocess.run(
        ["git", "tag", "--sort=creatordate"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    ).stdout.split()
    return next((tag for tag in tags_by_date if tag in containing and tag not in UNPUBLISHED_TAGS), "unreleased")


def _api_evidence(capability: Capability, inventory: dict[str, Any]) -> tuple[int, int]:
    matching = [
        item
        for item in inventory["callables"]
        if any(
            item["path"].startswith(entry) if entry.endswith(".") else item["path"] == entry for entry in capability.api
        )
    ]
    return len(matching), sum(1 for item in matching if item["digested"])


def _evidence(capability: Capability) -> list[str]:
    """Keep registered browser coverage separate from recorded results."""
    labels = ["implemented"]
    if capability.unit:
        labels.append("contract-tested")
    if capability.e2e:
        labels.append("browser-suite")
    hosts = {check.host for check in capability.render_checks}
    if JUPYTER in hosts:
        labels.append("browser-observed")
    if hosts.intersection({QT, CYCLES}):
        labels.append("render-observed")
    if capability.benchmark:
        labels.append("benchmarked")
    if capability.human_observed:
        labels.append("human-observed")
    return labels


def build_audit() -> dict[str, Any]:
    from public_api_inventory import build_inventory

    inventory = build_inventory()
    rows = []
    for capability in CAPABILITIES:
        public, digested = _api_evidence(capability, inventory)
        rows.append(
            {
                "capability": capability.name,
                "api": list(capability.api),
                "public_callables": public,
                "digested": digested,
                "provenance": capability.provenance,
                "docs": capability.docs,
                "unit_tests": list(capability.unit),
                "e2e_suites": list(capability.e2e),
                "render_checks": [asdict(check) for check in capability.render_checks],
                "status": capability.status,
                "evidence": _evidence(capability),
                "benchmark": capability.benchmark,
                "human_observed": capability.human_observed,
                "since": _first_release_containing(capability.anchor),
                "note": capability.note,
            }
        )
    return {"rows": rows}


def _markdown(audit: dict[str, Any]) -> str:
    lines = [
        "# Capability audit",
        "",
        "**Generated — do not edit by hand.** Run",
        "`python devtools/capability_audit.py --write` to refresh the table.",
        "The declarations live in `devtools/capability_audit.py`.",
        "",
        "Each row describes a capability in the current source. `Public` and `Digested`",
        "count its public callables. `Since` dates the anchor module using the first",
        "eligible Git tag that contains its introduction. A row can include methods",
        "added after that tag. The evidence labels identify test coverage and recorded",
        "observations. See the",
        "[installed-artifact evidence](installed_artifact_qualification.md) for exact",
        "package versions, platforms and installed checks.",
        "",
        "`Provenance` identifies the component responsible for the behaviour.",
        "A capability may span several hosts. Run the generator with `--json`",
        "to see the individual test files, browser suites and recorded checks.",
        "",
        "| Capability | Public API | Public | Digested | Provenance | Docs | Evidence | Status | Since |",
        "|---|---|---:|---:|---|---|---|---|---|",
    ]
    for row in audit["rows"]:
        docs = f"[page]({_relative(row['docs'])})" if row["docs"] else "—"
        # The evidence set is the column that answers "how do we know"; the test and
        # suite counts that produce it are in the JSON for anyone who wants them.
        evidence = ", ".join(label for label in row["evidence"] if label != "implemented")
        lines.append(
            f"| {row['capability']} | `{'`, `'.join(row['api'])}` | {row['public_callables']} "
            f"| {row['digested']} | {row['provenance']} | {docs} | {evidence or '—'} "
            f"| {row['status']} | {row['since']} |"
        )

    undocumented = [row["capability"] for row in audit["rows"] if not row["docs"]]
    if undocumented:
        lines += [
            "",
            "## Capabilities with no user documentation page",
            "",
            "Implemented and undocumented is a different state from experimental, so the",
            "status column does not absorb it. These have a public API and tests, and a",
            "reader has nowhere to be sent:",
            "",
        ]
        lines += [f"- {name}" for name in undocumented]

    notes = [row for row in audit["rows"] if row["note"]]
    if notes:
        lines += ["", "## What a row cannot hold", ""]
        for row in notes:
            lines.append(f"- **{row['capability']}** — {row['note']}")

    lines += [
        "",
        "## Recorded rendering checks by host",
        "",
        "Each record describes the inputs and environment of an earlier run. A test",
        "can require a live notebook, a physical display or an external executable.",
        "Generating this audit runs none of them. Skipped tests provide no new evidence.",
        "Native Qt capture can be offscreen. Human observations carry their own dates.",
        "",
        "| Capability | Host | Pytest selector | Observation |",
        "|---|---|---|---|",
    ]
    for row in audit["rows"]:
        for check in row["render_checks"]:
            path = check["selector"].split("::")[0]
            lines.append(
                f"| {row['capability']} | {check['host']} | [`{check['selector']}`]({_relative(path)}) "
                f"| {check['observed']} [Record]({_relative(check['record'])}) |"
            )
    for row in audit["rows"]:
        if row["human_observed"]:
            lines.extend(["", f"**{row['capability']}** — {row['human_observed']}"])

    unobserved = [row["capability"] for row in audit["rows"] if not row["render_checks"] and not row["human_observed"]]
    if unobserved:
        lines += [
            "",
            "## Capabilities without a linked observation",
            "",
            "The audit links no host result or dated human observation for these",
            "rows. The table identifies registered browser scenarios separately.",
            "",
        ]
        lines += [f"- {name}" for name in unobserved]
        lines += [
            "",
            _experimental_sentence(audit, unobserved),
        ]

    # A capability that draws nothing can never earn `browser-observed`, and saying so
    # here is the point of `uibcdf/molsysviewer#65`: the reason was written in
    # `devtools/capability_audit.py` where a reader of this document never meets it,
    # which left the claim looking inherited rather than chosen.
    undrawable = [c for c in CAPABILITIES if c.stable_without_drawing]
    if undrawable:
        lines += [
            "",
            "## Declared `stable` without drawing anything",
            "",
            "These capabilities act outside the rendering path.",
            "",
        ]
        for capability in undrawable:
            lines.append(f"- **{capability.name}** — {capability.stable_without_drawing}")

    lines += [
        "",
        "## Two columns, two questions",
        "",
        "**Evidence** describes coverage and recorded observations independently.",
        "A capability may have a benchmark without a linked browser run.",
        "The capability labels live in this audit. Each row links the documentation",
        "for the public API. See the decision in `uibcdf/molsysviewer#61` and",
        "`devguide/archive/evidence_labels_beyond_the_capability_audit.md`.",
        "",
    ]
    lines += [f"- `{label}` — {meaning}" for label, meaning in EVIDENCE.items()]
    lines += [
        "",
        "Adapted from MolSysMT's `DOCUMENT_POLICY.md`. The scientific provider",
        "owns independent validation of its results. MolSysViewer checks their display.",
        "The separate `verification` field in [`reporting_protocol.md`](reporting_protocol.md)",
        "describes the evidence behind a defect report.",
        "",
        "**Status** answers *may I depend on it*.",
        "",
        "- `stable` — the public surface is documented, digested and covered by tests, and",
        "  changing it is a deliberate act.",
        "- `experimental` — it works and is used, and one of documentation, browser-level",
        "  coverage or environment independence is missing. The note says which.",
        "- `roadmap` — declared and not implemented. No row is in this state today; the",
        "  value exists so that a future one cannot be quietly recorded as `experimental`.",
        "",
        "A capability is not `stable` merely because it has no known defect. It is stable",
        "when someone else could depend on it and find out from us before it changed.",
        "",
    ]
    return "\n".join(lines)


def _experimental_sentence(audit: dict[str, Any], unobserved: list[str]) -> str:
    """How many of the unwatched capabilities own up to it, counted rather than typed.

    This sentence was a literal "Two of them", which was true when it was written and
    silently wrong the first time a capability was added to the list -- the same decay
    the audit exists to catch, in the audit itself.
    """
    by_name = {row["capability"]: row["status"] for row in audit["rows"]}
    experimental = [name for name in unobserved if by_name.get(name) == "experimental"]
    stable = [name for name in unobserved if by_name.get(name) == "stable"]
    sentences = []
    if experimental:
        count = len(experimental)
        verb = "is" if count == 1 else "are"
        sentences.append(f"{count} of these capabilities {verb} `experimental`.")
    if not stable:
        return " ".join(sentences)
    quoted = [f"`{name}`" for name in stable]
    named = quoted[0] if len(quoted) == 1 else ", ".join(quoted[:-1]) + f" and {quoted[-1]}"
    sentences.append(
        f"{named} {'is' if len(stable) == 1 else 'are'} `stable`. The rationale for this classification follows."
    )
    return " ".join(sentences)


def _relative(path: str) -> str:
    """Link from `devguide/` to a repository path."""
    return "../" + path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--write", action="store_true", help="regenerate devguide/capability_audit.md")
    arguments = parser.parse_args()

    audit = build_audit()
    if arguments.json:
        print(json.dumps(audit, indent=2))
        return
    document = _markdown(audit)
    if arguments.write:
        DOCUMENT.write_text(document + "\n", encoding="utf-8")
        print(f"wrote {DOCUMENT.relative_to(ROOT)}")
        return
    print(document)


if __name__ == "__main__":
    main()
