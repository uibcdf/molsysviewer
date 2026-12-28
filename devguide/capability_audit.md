# Capability audit

**Generated — do not edit by hand.** Run
`python devtools/capability_audit.py --write` to refresh the table.
The declarations live in `devtools/capability_audit.py`.

Each row describes a capability in the current source. `Public` and `Digested`
count its public callables. `Since` dates the anchor module using the first
eligible Git tag that contains its introduction. A row can include methods
added after that tag. The evidence labels identify test coverage and recorded
observations. See the
[installed-artifact evidence](installed_artifact_qualification.md) for exact
package versions, platforms and installed checks.

`Provenance` identifies the component responsible for the behaviour.
A capability may span several hosts. Run the generator with `--json`
to see the individual test files, browser suites and recorded checks.

| Capability | Public API | Public | Digested | Provenance | Docs | Evidence | Status | Since |
|---|---|---:|---:|---|---|---|---|---|
| Views and collection ownership | `view.show`, `view.close`, `molsysviewer.Viewer.show`, `molsysviewer.Viewer.close`, `molsysviewer.Viewer.add_view`, `molsysviewer.Viewer.remove_view`, `molsysviewer.Viewer.activate_view`, `molsysviewer.Viewer.activate_view_async`, `molsysviewer.Viewer.move_view`, `molsysviewer.Viewer.move_view_async`, `molsysviewer.Viewer.rejoin_view` | 11 | 11 | MolSysViewer (Python authority) | [page](../docs/content/user/viewer/collections.md) | contract-tested, browser-observed | experimental | unreleased |
| Collection projects (MSVP) | `molsysviewer.Viewer.save_project`, `molsysviewer.Viewer.save_project_async`, `molsysviewer.load_project` | 3 | 3 | MolSysViewer (Python authority) | [page](../docs/content/user/export/session.md) | contract-tested, browser-observed, render-observed | experimental | unreleased |
| Structure comparison | `view.set_structure_comparison` | 1 | 1 | MolSysViewer (Python authority) | [page](../docs/content/user/viewer/studio.md) | contract-tested, browser-suite, browser-observed, render-observed | experimental | 0.19.0 |
| Whole | `view.whole.` | 16 | 16 | MolSysViewer (Python authority) | [page](../docs/content/user/scene_management/whole.md) | contract-tested, browser-suite | stable | 0.5.0 |
| Regions | `view.regions.`, `view.regions[…].` | 50 | 50 | MolSysViewer (Python authority) | [page](../docs/content/user/scene_management/regions.md) | contract-tested, browser-suite | stable | 0.1.0 |
| Layers | `view.layers.` | 12 | 12 | MolSysViewer (Python authority) | [page](../docs/content/user/scene_management/layers.md) | contract-tested, browser-suite | stable | 0.1.0 |
| Selections and active selection | `view.selections.`, `view.active_selection.` | 22 | 22 | MolSysMT (scientific authority) | [page](../docs/content/user/scene_management/selections.md) | contract-tested, browser-suite | stable | 0.9.0 |
| Representations, styles and presets | `view.styles.`, `view.whole.set_representation` | 35 | 35 | Mol* (rendering authority) | [page](../docs/content/user/representations/types.md) | contract-tested, browser-suite | stable | 0.18.0 |
| Annotations | `view.annotations.` | 21 | 21 | MolSysViewer (Python authority) | [page](../docs/content/user/overlays/labels.md) | contract-tested, browser-suite | stable | 0.9.0 |
| Measurements | `view.measurements.` | 21 | 21 | MolSysViewer (Python authority) | [page](../docs/content/user/overlays/measurements.md) | contract-tested, browser-suite | stable | 0.9.0 |
| Shapes | `view.shapes.` | 52 | 52 | MolSysViewer (Python authority) | [page](../docs/content/user/overlays/shapes/index.md) | contract-tested, browser-suite | stable | 0.1.0 |
| Interactions | `view.interactions.`, `view.interactions[…].` | 52 | 52 | MolSysMT (scientific authority) | [page](../docs/content/user/overlays/interactions.md) | contract-tested, browser-suite, browser-observed, benchmarked | experimental | 0.24.0 |
| Trajectories and frames | `view.player.` | 11 | 11 | MolSysViewer (Python authority) | [page](../docs/content/user/movie/playback.md) | contract-tested, browser-suite, benchmarked | stable | 0.18.0 |
| Trajectory plot | `view.trajectory_plot.` | 5 | 5 | MolSysViewer (Python authority) | [page](../docs/content/user/overlays/trajectory_plot.md) | contract-tested, browser-suite | experimental | 0.19.0 |
| Movie | `view.movie.` | 37 | 37 | MolSysViewer (Python authority) | [page](../docs/content/user/movie/export.md) | contract-tested, browser-suite, browser-observed | experimental | 0.18.0 |
| Camera | `view.camera.`, `view.get_camera_snapshot`, `view.set_camera_snapshot`, `view.zoom` | 11 | 11 | Frontend (mirrored to Python) | [page](../docs/content/user/viewer/camera_and_controls.ipynb) | contract-tested, browser-suite | stable | 0.18.0 |
| save_state / load_state | `view.save_state`, `view.save_state_async`, `view.load_state`, `view.export_state`, `view.import_state` | 5 | 5 | MolSysViewer (Python authority) | [page](../docs/content/user/export/state.md) | contract-tested, browser-suite | stable | 0.19.0 |
| save_session / load_session | `view.save_session`, `view.save_session_async`, `molsysviewer.load_session`, `molsysviewer.load_session_async` | 4 | 4 | MolSysViewer (Python authority) | [page](../docs/content/user/export/session.md) | contract-tested, browser-suite, browser-observed | experimental | 0.22.0 |
| PNG and single-view figures | `view.export.image`, `view.export.image_async`, `view.export.figure`, `view.export.figure_bundle`, `view.export.figure_variants`, `view.export.figure_publication_set` | 6 | 6 | Mol* (rendering authority) | [page](../docs/content/user/cookbook/figure_export_workbench.md) | contract-tested, browser-suite, browser-observed | experimental | 0.9.0 |
| Publication figures and replay | `molsysviewer.PublicationSpec.` | 4 | 4 | MolSysViewer (Python authority) | [page](../docs/content/user/cookbook/figure_export_workbench.md) | contract-tested, render-observed | experimental | 0.12.0 |
| Studio Cycles stills | `view.export.configure_cycles_still`, `view.export.configure_live_cycles_still`, `view.export.open_linked_cycles_preview`, `view.export.show_cycles_still` | 4 | 4 | Blender Cycles | [page](../docs/content/user/viewer/studio.md) | contract-tested, browser-observed | experimental | 0.9.0 |
| HTML export and replay | `view.export.html` | 1 | 1 | MolSysViewer (Python authority) | [page](../docs/content/user/export/index.md) | contract-tested, browser-suite | stable | 0.9.0 |
| Popup | `view.build_popup_scene_snapshot` | 1 | 1 | MolSysViewer (Python authority) | [page](../docs/content/developer/standalone_surfaces.md) | contract-tested, browser-suite, browser-observed, benchmarked | stable | 0.20.1 |
| Remote sessions | `molsysviewer.remote.` | 38 | 38 | MolSysViewer (Python authority) | [page](../docs/content/user/remote/index.md) | contract-tested, browser-suite | experimental | 0.23.0 |
| Standalone (Qt host) | `molsysviewer.launch_standalone_qt0`, `molsysviewer.create_standalone_qt0_window` | 2 | 2 | MolSysViewer (Python authority) | [page](../docs/content/developer/standalone_surfaces.md) | contract-tested, browser-suite, render-observed, benchmarked, human-observed | experimental | 0.19.0 |
| Add-ons | `molsysviewer.addons.`, `view.addons.` | 68 | 68 | Add-on (external owner) | [page](../docs/content/developer/addons.md) | contract-tested, browser-suite, browser-observed | stable | 0.10.0 |
| Managed system edits | `view.addons.manager.system_edits.` | 5 | 5 | MolSysViewer (Python authority) | [page](../docs/content/developer/addons.md) | contract-tested, browser-suite | experimental | 0.25.0 |
| MolSysMT integration | `view.extract`, `view.whole.get`, `view.whole.convert`, `view.regions[…].get`, `view.regions[…].convert` | 5 | 5 | MolSysMT (scientific authority) | [page](../docs/content/user/introduction/molsysmt.md) | contract-tested, browser-suite | stable | 0.19.0 |
| Units | `molsysviewer.config.set_default_standard_units` | 1 | 1 | PyUnitWizard (unit authority) | [page](../docs/content/user/introduction/units.md) | contract-tested | stable | 0.5.0 |

## What a row cannot hold

- **Views and collection ownership** — A View owns its scene and subscriptions. A Viewer owns ordered membership and the active tab. Closing a collection detaches the members. Manual window review remains open.
- **Collection projects (MSVP)** — MSVP stores membership, titles, independent scenes and optional provider data. Reopening assigns fresh identities. Live saves require a responding renderer for each displayed member.
- **Structure comparison** — Single-view PNG and Movie exports reject a comparison. Use named panels for a paired figure.
- **Regions** — A region survives serialisation as the recipe that produced it, not as an index list.
- **Selections and active selection** — Selection syntax is MolSysMT's; MolSysViewer digests and forwards it.
- **Representations, styles and presets** — Type names map 1:1 to Mol* built-ins. `label`, `orientation` and `plane` are deliberately not types; see the types page.
- **Interactions** — Named scientific analyses, tagged visual sets and native Studio workflows are published in Viewer 0.24.0 with MolSysMT 0.23.0, including bounded inspection pages, named H5MSM save and observation selection/focus. The exact public pair passes 16 installed cells; scientific, browser and measured residency evidence is recorded in interactions_qualification.md. The API remains experimental before the final 1.0 compatibility decision and exact-candidate recertification in path_to_1_0.md; native-GPU throughput and arbitrary large-system limits are not certified.
- **Trajectory plot** — Observed drawing since 2026-09-05: the card, one polyline per series with a point per frame, and the labels the caller asked for.
- **Movie** — Version 1 covers the published legacy timeline. The development version-2 timeline evaluates independent tracks in Python and JavaScript, supports live Studio authoring and preview, and saves with the molecular session. The core Movie story exercises PNG ZIP, MP4, WebM, independent session recovery and offline HTML playback. Version-2 authoring and export are experimental development features.
- **Camera** — The camera cache stores frontend snapshots and explicit Python snapshots. An empty cache returns None. Contract S9 holds camera authority.
- **save_state / load_state** — The stable version-2 JSON format stores the scene and its vantage point. It can resolve saved atom references against another compatible structure. Published 0.24.0 provides synchronous state saving and loading. Development source adds asynchronous capture of a coherent live frame and view. Browser tests verify the captured presentation and its independent restoration.
- **save_session / load_session** — The experimental `.msv` container stores the scene and H5MSM molecular data for independent reopening. Published 0.24.0 provides synchronous session saving and loading. Development tests cover H5MSM schemas 0.5 and 1.0, named analyses, live capture, recovery and a saved Movie recipe. Size depends on the molecular system and trajectory included in the session.
- **PNG and single-view figures** — The live asynchronous path depends on its selected canvas. A saved figure bundle pairs a PNG with an MSV and an observation.
- **Publication figures and replay** — Named offline views can use native capture or structural Cycles. The replay records cover small peptide fixtures and the declared renderer versions.
- **Studio Cycles stills** — Blender is optional. CPU and OptiX availability depend on the selected executable and device.
- **HTML export and replay** — The core browser framing suite opens a relocated self-contained HTML file offline. PNG figures have their own [export API documentation](../docs/content/developer/public_api.md#exports).
- **Remote sessions** — The `molsysviewer-server` entry point is an unsupported preview for 1.0. Client and managed worker diagnostics run in the separate `remote-portable` and `server-gpu` lanes. The 2026-09-05 server-side observation on spika records working WebGL2 on that host (uibcdf/molsysviewer#84). Supported remote workflows and release qualification are post-1.0 (uibcdf/molsysviewer#100).
- **Standalone (Qt host)** — The Chromium reload suite covers the transport contract. The separate Qt workflow exercises the experimental host with software WebGL, and actual local Qt/WebEngine/NVIDIA receiving covers moving capture and resource ownership. See core_qt_qualification.md and qt_native_moving_identity_receiving_20261108.json. Native host qualification remains experimental for 1.0.
- **Add-ons** — MolSysViewer owns the host contract; each toolkit owns and ships its integration. Maturity is declared per add-on. The managed-edit source receiver is experimental and is classified separately below.
- **Managed system edits** — Source receiving for provider-owned retained-axis edits, map composition, pending-state gates and projection retry. This does not qualify every provider writer or a published package pair; molecular Undo and raw external write observation are outside the contract. Capability rows can overlap: the Add-ons navigation prefix also reaches these five controls.
- **MolSysMT integration** — Digestion is MolSysMT's; only the caller named in an error is ours. `contains` and `is_composed_of` were removed -- `get` answers both (`get(n_waters=True) > 0`, and the set of `molecule_type`) and `msm.*` still has them. See uibcdf/molsysviewer#71.
- **Units** — Physical magnitudes are quantities, never bare numbers.

## Recorded rendering checks by host

Each record describes the inputs and environment of an earlier run. A test
can require a live notebook, a physical display or an external executable.
Generating this audit runs none of them. Skipped tests provide no new evidence.
Native Qt capture can be offscreen. Human observations carry their own dates.

| Capability | Host | Pytest selector | Observation |
|---|---|---|---|
| Views and collection ownership | JupyterLab / Chromium | [`tests/test_viewer_collection.py::test_independent_collection_tabs_in_jupyterlab`](../tests/test_viewer_collection.py) | Two collections kept independent frames through redisplay and reviewed closure. [Record](../devguide/pre_1_0_consolidation_plan.md#project-close-and-recovery-b3-and-b4) |
| Views and collection ownership | JupyterLab / Chromium | [`tests/test_viewer_collection.py::test_collection_lifetime_in_jupyterlab`](../tests/test_viewer_collection.py) | The final sample after 30 cycles retained zero tracked browser controllers. [Record](../devguide/pre_1_0_consolidation_plan.md#project-close-and-recovery-b3-and-b4) |
| Collection projects (MSVP) | JupyterLab / Chromium | [`tests/test_viewer_collection.py::test_collection_mixed_in_jupyterlab`](../tests/test_viewer_collection.py) | A fresh kernel recovered five members including live cameras, atom selections and frames. [Record](../devguide/pre_1_0_consolidation_plan.md#project-close-and-recovery-b3-and-b4) |
| Collection projects (MSVP) | Qt WebEngine | [`tests/test_qt_presentations.py::test_project_close_with_a_live_native_canvas`](../tests/test_qt_presentations.py) | Save on close recovered 1,441 atoms, the camera and two Movie keys on Ixtlilton. [Record](../devguide/pre_1_0_consolidation_plan.md#project-close-and-recovery-b3-and-b4) |
| Structure comparison | JupyterLab / Chromium | [`tests/test_tab_comparison.py::test_compare_tabs_in_jupyterlab`](../tests/test_tab_comparison.py) | The project recovered both cameras, 1,441 pairs and a mapped pick after the source closed. [Record](../devguide/pre_1_0_consolidation_plan.md#comparison-recovery-and-export-d4) |
| Structure comparison | Qt WebEngine | [`tests/test_qt_presentations.py::test_reopen_comparison_with_a_live_native_canvas`](../tests/test_qt_presentations.py) | Clicking right atom 16 selected left atom 5 in a reopened dialanine session. [Record](../devguide/pre_1_0_consolidation_plan.md#comparison-recovery-and-export-d4) |
| Interactions | JupyterLab / Chromium | [`tests/test_tab_comparison.py::test_compare_interfaces_in_jupyterlab`](../tests/test_tab_comparison.py) | Reopened TcTIM observations retained their frame coverage and interface comparison. [Record](../devguide/pre_1_0_consolidation_plan.md#comparing-stored-interfaces-e4) |
| Movie | JupyterLab / Chromium | [`tests/test_movie_studio.py::test_live_jupyter_prepared_cycles_movie`](../tests/test_movie_studio.py) | Studio exported the prepared HED Cycles Movie at 24 fps with a decoder receipt. [Record](../devguide/development_data.md#december-20-native-jupyter-cycles-movie-at-24-fps) |
| save_session / load_session | JupyterLab / Chromium | [`tests/test_jupyter_live_capture.py::test_live_jupyter_work_files`](../tests/test_jupyter_live_capture.py) | Moving session capture and recovery ran with a browser and a live kernel. [Record](../devguide/development_data.md#december-14-popup-navigation-capture-and-movie) |
| PNG and single-view figures | JupyterLab / Chromium | [`tests/test_image_export_request.py::test_live_jupyter_png_cancellation_and_recovery`](../tests/test_image_export_request.py) | Two 160 × 120 images and two Movie frames matched the earlier RGBA hashes. [Record](../devguide/development_data.md#december-17-progressive-lighting) |
| Publication figures and replay | Qt WebEngine | [`tests/test_publication_replay.py::test_native_replay_with_relocated_inputs_and_late_changes`](../tests/test_publication_replay.py) | Native replay reproduced the two-panel and four-panel PNGs after relocation. [Record](../devguide/pre_1_0_consolidation_plan.md#portable-publication-figures-f4-and-f5) |
| Publication figures and replay | Blender Cycles | [`tests/test_publication_replay.py::test_cycles_replay_and_cross_renderer_witnesses`](../tests/test_publication_replay.py) | CPU replay matched its own PNGs. Cross-engine checks compared masks and atom projections. [Record](../devguide/pre_1_0_consolidation_plan.md#portable-publication-figures-f4-and-f5) |
| Studio Cycles stills | JupyterLab / Chromium | [`tests/test_jupyter_live_capture.py::test_live_jupyter_cycles`](../tests/test_jupyter_live_capture.py) | Studio displayed the completed 181L stills alongside Mol*. The run includes CPU and OptiX receipts. [Record](../devguide/development_data.md#december-20-native-jupyter-cycles) |
| Popup | JupyterLab / Chromium | [`tests/test_viewer_collection.py::test_collection_popup_targets_in_jupyterlab`](../tests/test_viewer_collection.py) | Pinned and following windows switch targets and retire old provider bindings. [Record](../devguide/view_and_viewer_implementation.md#independent-popup-targets-and-transfers) |
| Standalone (Qt host) | Qt WebEngine | [`tests/test_qt_presentations.py::test_project_close_with_a_live_native_canvas`](../tests/test_qt_presentations.py) | Save on close recovered 1,441 atoms, the camera and two Movie keys on Ixtlilton. [Record](../devguide/pre_1_0_consolidation_plan.md#project-close-and-recovery-b3-and-b4) |
| Add-ons | JupyterLab / Chromium | [`tests/test_viewer_collection.py::test_collection_popup_targets_in_jupyterlab`](../tests/test_viewer_collection.py) | Pinned and following windows switch targets and retire old provider bindings. [Record](../devguide/view_and_viewer_implementation.md#independent-popup-targets-and-transfers) |

**Standalone (Qt host)** — 2026-07-04 — rendering, transport, the persistent view, context menus and camera interaction. The session also found the live reload defect (#35), which is what a person watching is for.

## Capabilities without a linked observation

The audit links no host result or dated human observation for these
rows. The table identifies registered browser scenarios separately.

- Whole
- Regions
- Layers
- Selections and active selection
- Representations, styles and presets
- Annotations
- Measurements
- Shapes
- Trajectories and frames
- Trajectory plot
- Camera
- save_state / load_state
- HTML export and replay
- Remote sessions
- Managed system edits
- MolSysMT integration
- Units

3 of these capabilities are `experimental`. `Whole`, `Regions`, `Layers`, `Selections and active selection`, `Representations, styles and presets`, `Annotations`, `Measurements`, `Shapes`, `Trajectories and frames`, `Camera`, `save_state / load_state`, `HTML export and replay`, `MolSysMT integration` and `Units` are `stable`. The rationale for this classification follows.

## Declared `stable` without drawing anything

These capabilities act outside the rendering path.

- **Units** — A policy about argument values, enforced before anything reaches the frontend. There is no pixel it could be watched producing.

## Two columns, two questions

**Evidence** describes coverage and recorded observations independently.
A capability may have a benchmark without a linked browser run.
The capability labels live in this audit. Each row links the documentation
for the public API. See the decision in `uibcdf/molsysviewer#61` and
`devguide/archive/evidence_labels_beyond_the_capability_audit.md`.

- `implemented` — the code path exists and is reachable from the public API
- `contract-tested` — Python tests exercise the documented behaviour
- `browser-suite` — a browser scenario is registered in the JavaScript test runner
- `browser-observed` — a linked JupyterLab run records the Chromium observation
- `render-observed` — a linked run records a native Qt or Blender result
- `benchmarked` — a reproducible benchmark records environment and methodology
- `human-observed` — someone has watched it on a real screen

Adapted from MolSysMT's `DOCUMENT_POLICY.md`. The scientific provider
owns independent validation of its results. MolSysViewer checks their display.
The separate `verification` field in [`reporting_protocol.md`](reporting_protocol.md)
describes the evidence behind a defect report.

**Status** answers *may I depend on it*.

- `stable` — the public surface is documented, digested and covered by tests, and
  changing it is a deliberate act.
- `experimental` — it works and is used, and one of documentation, browser-level
  coverage or environment independence is missing. The note says which.
- `roadmap` — declared and not implemented. No row is in this state today; the
  value exists so that a future one cannot be quietly recorded as `experimental`.

A capability is not `stable` merely because it has no known defect. It is stable
when someone else could depend on it and find out from us before it changed.

