# Capability audit

**Generated — do not edit by hand.** Run
`python devtools/capability_audit.py --write`; the judgement lives in
`devtools/capability_audit.py`, everything else is read from the repository.

Each row describes a capability in the current source. `Public` and `Digested`
count its public callables. `Since` dates the anchor module using the first
eligible Git tag that contains its introduction. A row can include methods
added after that tag. The evidence labels identify test coverage and recorded
observations. See the
[installed-artifact evidence](installed_artifact_qualification.md) for exact
package versions, platforms and installed checks.

`Provenance` answers what the paper needs: whether MolSysViewer *decides* the
behaviour, delegates it, or merely hosts it.

| Capability | Public API | Public | Digested | Provenance | Docs | Evidence | Status | Since |
|---|---|---:|---:|---|---|---|---|---|
| Whole | `view.whole.` | 15 | 15 | MolSysViewer (Python authority) | [page](../docs/content/user/scene_management/whole.md) | contract-tested, browser-observed | stable | 0.5.0 |
| Regions | `view.regions.`, `view.regions[…].` | 49 | 49 | MolSysViewer (Python authority) | [page](../docs/content/user/scene_management/regions.md) | contract-tested, browser-observed | stable | 0.1.0 |
| Layers | `view.layers.` | 12 | 12 | MolSysViewer (Python authority) | [page](../docs/content/user/scene_management/layers.md) | contract-tested, browser-observed | stable | 0.1.0 |
| Selections and active selection | `view.selections.`, `view.active_selection.` | 21 | 21 | MolSysMT (scientific authority) | [page](../docs/content/user/scene_management/selections.md) | contract-tested, browser-observed | stable | 0.9.0 |
| Representations, styles and presets | `view.styles.`, `view.whole.set_representation` | 35 | 35 | Mol* (rendering authority) | [page](../docs/content/user/representations/types.md) | contract-tested, browser-observed | stable | 0.18.0 |
| Annotations | `view.annotations.` | 21 | 21 | MolSysViewer (Python authority) | [page](../docs/content/user/overlays/labels.md) | contract-tested, browser-observed | stable | 0.9.0 |
| Measurements | `view.measurements.` | 20 | 20 | MolSysViewer (Python authority) | [page](../docs/content/user/overlays/measurements.md) | contract-tested, browser-observed | stable | 0.9.0 |
| Shapes | `view.shapes.` | 52 | 52 | MolSysViewer (Python authority) | [page](../docs/content/user/overlays/shapes/index.md) | contract-tested, browser-observed | stable | 0.1.0 |
| Interactions | `view.interactions.`, `view.interactions[…].` | 48 | 48 | MolSysMT (scientific authority) | [page](../docs/content/user/overlays/interactions.md) | contract-tested, browser-observed, benchmarked | experimental | 0.24.0 |
| Trajectories and frames | `view.player.` | 11 | 11 | MolSysViewer (Python authority) | [page](../docs/content/user/movie/playback.md) | contract-tested, browser-observed, benchmarked | stable | 0.18.0 |
| Trajectory plot | `view.trajectory_plot.` | 5 | 5 | MolSysViewer (Python authority) | [page](../docs/content/user/overlays/trajectory_plot.md) | contract-tested, browser-observed | experimental | 0.19.0 |
| Movie | `view.movie.` | 31 | 31 | MolSysViewer (Python authority) | [page](../docs/content/user/movie/export.md) | contract-tested, browser-observed | experimental | 0.18.0 |
| Camera | `view.camera.`, `view.get_camera_snapshot`, `view.set_camera_snapshot`, `view.zoom` | 11 | 11 | Frontend (mirrored to Python) | [page](../docs/content/user/viewer/camera_and_controls.ipynb) | contract-tested, browser-observed | stable | 0.18.0 |
| save_state / load_state | `view.save_state`, `view.save_state_async`, `view.load_state`, `view.export_state`, `view.import_state` | 5 | 5 | MolSysViewer (Python authority) | [page](../docs/content/user/export/state.md) | contract-tested, browser-observed | stable | 0.19.0 |
| save_session / load_session | `view.save_session`, `view.save_session_async`, `molsysviewer.load_session` | 3 | 3 | MolSysViewer (Python authority) | [page](../docs/content/user/export/session.md) | contract-tested, browser-observed | experimental | 0.22.0 |
| HTML export and replay | `view.export.html` | 1 | 1 | MolSysViewer (Python authority) | [page](../docs/content/user/export/index.md) | contract-tested, browser-observed | stable | 0.9.0 |
| Popup | `view.build_popup_scene_snapshot` | 1 | 1 | MolSysViewer (Python authority) | [page](../docs/content/developer/standalone_surfaces.md) | contract-tested, browser-observed, benchmarked | stable | 0.20.1 |
| Remote sessions | `molsysviewer.remote.` | 38 | 38 | MolSysViewer (Python authority) | [page](../docs/content/user/remote/index.md) | contract-tested, browser-observed | experimental | 0.23.0 |
| Standalone (Qt host) | `molsysviewer.launch_standalone_qt0`, `molsysviewer.create_standalone_qt0_window` | 2 | 2 | MolSysViewer (Python authority) | [page](../docs/content/developer/standalone_surfaces.md) | contract-tested, browser-observed, benchmarked, human-observed | experimental | 0.19.0 |
| Add-ons | `molsysviewer.addons.`, `view.addons.` | 68 | 68 | Add-on (external owner) | [page](../docs/content/developer/addons.md) | contract-tested, browser-observed | stable | 0.10.0 |
| Managed system edits | `view.addons.manager.system_edits.` | 5 | 5 | MolSysViewer (Python authority) | [page](../docs/content/developer/addons.md) | contract-tested, browser-observed | experimental | unreleased |
| MolSysMT integration | `view.extract`, `view.whole.get`, `view.whole.convert`, `view.regions[…].get`, `view.regions[…].convert` | 5 | 5 | MolSysMT (scientific authority) | [page](../docs/content/user/introduction/molsysmt.md) | contract-tested, browser-observed | stable | 0.19.0 |
| Units | `molsysviewer.config.set_default_standard_units` | 1 | 1 | PyUnitWizard (unit authority) | [page](../docs/content/user/introduction/units.md) | contract-tested | stable | 0.5.0 |

## What a row cannot hold

- **Regions** — A region survives serialisation as the recipe that produced it, not as an index list.
- **Selections and active selection** — Selection syntax is MolSysMT's; MolSysViewer digests and forwards it.
- **Representations, styles and presets** — Type names map 1:1 to Mol* built-ins. `label`, `orientation` and `plane` are deliberately not types; see the types page.
- **Interactions** — Named scientific analyses, tagged visual sets and native Studio workflows are published in Viewer 0.24.0 with MolSysMT 0.23.0, including bounded inspection pages, named H5MSM save and observation selection/focus. The exact public pair passes 16 installed cells; scientific, browser and measured residency evidence is recorded in interactions_qualification.md. The API remains experimental before the final 1.0 compatibility decision and exact-candidate recertification in path_to_1_0.md; native-GPU throughput and arbitrary large-system limits are not certified.
- **Trajectory plot** — Observed drawing since 2026-09-05: the card, one polyline per series with a point per frame, and the labels the caller asked for.
- **Movie** — Version 1 covers the published legacy timeline. The development version-2 timeline evaluates independent tracks in Python and JavaScript, supports live Studio authoring and preview, and saves with the molecular session. The core Movie story exercises PNG ZIP, MP4, WebM, independent session recovery and offline HTML playback. Version-2 authoring and export are experimental development features.
- **Camera** — The camera cache stores frontend snapshots and explicit Python snapshots. An empty cache returns None. Contract S9 holds camera authority.
- **save_state / load_state** — The stable version-2 JSON format stores the scene and its vantage point. It can resolve saved atom references against another compatible structure. Published 0.24.0 provides synchronous state saving and loading. Development source adds asynchronous capture of a coherent live frame and view. Browser tests verify the captured presentation and its independent restoration.
- **save_session / load_session** — The experimental `.msv` container stores the scene and H5MSM molecular data for independent reopening. Published 0.24.0 provides synchronous session saving and loading. Development tests cover H5MSM schemas 0.5 and 1.0, named analyses, live capture, recovery and a saved Movie recipe. Size depends on the molecular system and trajectory included in the session.
- **HTML export and replay** — The core browser framing suite opens a relocated self-contained HTML file offline. PNG figures have their own [export API documentation](../docs/content/developer/public_api.md#exports).
- **Remote sessions** — The `molsysviewer-server` entry point is an unsupported preview for 1.0. Client and managed worker diagnostics run in the separate `remote-portable` and `server-gpu` lanes. The 2026-09-05 server-side observation on spika records working WebGL2 on that host (uibcdf/molsysviewer#84). Supported remote workflows and release qualification are post-1.0 (uibcdf/molsysviewer#100).
- **Standalone (Qt host)** — The Chromium reload suite covers the transport contract. The separate Qt workflow exercises the experimental host with software WebGL, and actual local Qt/WebEngine/NVIDIA receiving covers moving capture and resource ownership. See core_qt_qualification.md and qt_native_moving_identity_receiving_20261108.json. Native host qualification remains experimental for 1.0.
- **Add-ons** — MolSysViewer owns the host contract; each toolkit owns and ships its integration. Maturity is declared per add-on. The managed-edit source receiver is experimental and is classified separately below.
- **Managed system edits** — Source receiving for provider-owned retained-axis edits, map composition, pending-state gates and projection retry. This does not qualify every provider writer or a published package pair; molecular Undo and raw external write observation are outside the contract. Capability rows can overlap: the Add-ons navigation prefix also reaches these five controls.
- **MolSysMT integration** — Digestion is MolSysMT's; only the caller named in an error is ours. `contains` and `is_composed_of` were removed -- `get` answers both (`get(n_waters=True) > 0`, and the set of `molecule_type`) and `msm.*` still has them. See uibcdf/molsysviewer#71.
- **Units** — Physical magnitudes are quantities, never bare numbers.

## Nothing has watched these draw

No E2E suite opens these in a browser and asserts what appeared. For a viewer
that is the sharpest gap there is, and it is why `browser-observed` exists as
a label rather than as a number in a column:

- Units

`Units` is `stable`. The rationale for this classification follows.

## Declared `stable` without drawing anything

These do not render. `browser-observed` is not a label they are missing, it is
one they can never earn, and the ladder reading of these labels is what makes
that look like a gap. Each says why the level is deserved anyway, so the claim
is made on purpose rather than inherited:

- **Units** — A policy about argument values, enforced before anything reaches the frontend. There is no pixel it could be watched producing.

## Two columns, two questions

**Evidence** answers *how do we know it works*. The labels are independent, not a
ladder: a capability may be benchmarked and never browser-observed.

**They live here and nowhere else.** Four of the five are derived from what this
audit already knows, and a hand-written label elsewhere would be an assertion --
the thing this table exists to replace. No devguide document describes a
capability: all nineteen capability pages are in `docs/`. A devguide document
without an evidence label is not making a weaker claim, it is making a different
kind of claim. Decided in `uibcdf/molsysviewer#61`; the record is
`devguide/archive/evidence_labels_beyond_the_capability_audit.md`.

- `implemented` — the code path exists and is reachable from the public API
- `contract-tested` — Python tests exercise the documented behaviour
- `browser-observed` — an E2E suite drives it in a real browser and asserts what it drew
- `benchmarked` — a reproducible benchmark records environment and methodology
- `human-observed` — someone has watched it on a real screen

Adapted from MolSysMT's `DOCUMENT_POLICY.md`. Their `Parity-tested` and
`Scientifically validated` are not here: both are their questions — comparing
equivalent forms, comparing against an independent oracle. A viewer renders what
MolSysMT computes, so the equivalent question is whether anyone watched it draw.

This is a different axis from `verification` in
[`reporting_protocol.md`](reporting_protocol.md), which qualifies how well a
*report* was checked rather than how well a *capability* is verified.

**Status** answers *may I depend on it*.

- `stable` — the public surface is documented, digested and covered by tests, and
  changing it is a deliberate act.
- `experimental` — it works and is used, and one of documentation, browser-level
  coverage or environment independence is missing. The note says which.
- `roadmap` — declared and not implemented. No row is in this state today; the
  value exists so that a future one cannot be quietly recorded as `experimental`.

A capability is not `stable` merely because it has no known defect. It is stable
when someone else could depend on it and find out from us before it changed.

