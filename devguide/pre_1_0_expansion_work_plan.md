# MolSysViewer 1.0 Scope Expansion Work Plan

The [0.25.0](next_tag_0_25.md) and [0.26.0](next_tag_0_26.md) source tags
cover earlier increments. The [rendering plan](pre_1_0_rendering_work_plan.md)
adds a shared foundation and seven feature phases before 1.0.

**Proposed execution plan.** The expanded 1.0 target lets a researcher inspect a
cavity, compare structures side by side, explore interactions across a
trajectory, inspect an interface by residue, and reproduce the result as a
session, Python code, or a figure. The first scope review uses evidence from
cavity editing, the viewport proof and the interaction reduction. The adopted
release gates are defined in the [release plan](path_to_1_0.md) and
[candidate checklist](checkpoints.md#candidate-acceptance-checklist).

## First work block

Use the development interpreter specified in the repository instructions.
Check imports of Viewer, MolSysMT and pytest-receptor before running tests.
Record the Viewer and MolSysMT source revisions, actual Python import origins,
browser version and Mol* package identity. Restore the locked JavaScript
dependencies with `npm ci --prefix molsysviewer/js` where needed. Verify that
the build uses the installed Mol* 5.13.1 package and record the source revision
separately when consulting the Mol* checkout. [Repository instructions](../AGENTS.md) ·
[Engineering rules](engineering_rules.md#receiving-provenance-and-diagnostic-attribution)

1. **Deliver pocket style editing.** Reuse the Shape setters for Pocket Blob
   isosurface color and supporting-sphere color and opacity. Extend the 181L
   OpenCASTp check to assert that each of those three edits preserves the
   edited shape's logical reference, geometry, owner, tag, layer and visibility.
   The existing identity assertion covers fill opacity. Check that replacing a
   shape with one bearing the same tag fails the new identity assertion. In
   real Mol* inspect the applied color and opacity for one and several
   isosurfaces and for supporting spheres, including a set with separately
   styled contact-atom spheres. Exercise Undo/Redo in the same view and style
   restoration in a reopened session. Extend the Viewer shapes panel and
   `test_studio_cavity_appearance_can_be_configured_and_changed_live` for the
   respective browser and consumer assertions. Track the Viewer setters and
   their OpenCASTp adoption separately. The add-on calls the new setters when
   available and retains its replacement path for earlier Viewer versions.
   [Viewer #387](https://git.uibcdf.org/MolI/molsysviewer/issues/387)
2. **Prove two viewports in one WebGL context.** Use Mol* 5.13.1 in Chromium
   to compare two known frames of one system first. Observe native drawing,
   independent frame navigation, coordinate-correct picking on each side,
   resizing, camera sync in both directions, and continued rendering after one
   viewport is removed. Keep a separate live viewer as a control. Repeat with
   two independent models to verify source and selection isolation. Record the
   two outcomes separately so the same-system workflow can enter 1.0 on its own
   evidence. [Viewer #10](https://git.uibcdf.org/MolI/molsysviewer/issues/10) ·
   [Mol* 5.13.1 Canvas3D](https://github.com/molstar/molstar/blob/v5.13.1/src/mol-canvas3d/canvas3d.ts)
3. **Settle the interaction reduction contract.** Start with a small case that
   includes two occurrences of one relation in a frame, an evaluated empty
   frame, an unevaluated frame, and a frame excluded by the query. Agree with
   MolSysMT which counts the public result exposes, how relation identity is
   mapped, and which frames enter the persistence denominator. Use that result
   as the reference for the table and plot. In Viewer, advance the Studio
   filters and navigation over existing results while MolSysMT reviews the
   reduction. [Viewer #9](https://git.uibcdf.org/MolI/molsysviewer/issues/9) ·
   [Interactions contract](interactions_compatibility_contract.md)
4. **Measure the session warning.** Compare a small session and a trajectory
   session using existing demo systems. Decide what can be estimated from
   metadata and when the estimate warrants a warning. Record the difference
   between coordinate volume and compressed archive size before setting the
   warning threshold. [Session size](session_reproducibility.md#the-session-file)

Run these focused Viewer checks from the repository root after adding the
assertions for the first shape change.

```bash
python -m pytest --receptor=llm -o 'receptor_rerun_command=python -m pytest' \
  tests/shapes/test_pocket_blob.py tests/shapes/test_alpha_sphere_set.py \
  tests/test_shape_references.py
npm --prefix molsysviewer/js run build:runtime
npm --prefix molsysviewer/js run test:e2e:shapes-panel
```

### First block evidence

The #387 Viewer setters and Studio controls have source and Chromium evidence.
The browser check observes one and several isosurfaces and verifies independent
contact-atom style. The 181L acceptance passed on an isolated copy with the
OpenCASTp adaptation. The OpenCASTp checkout is awaiting authorization for the
two consumer edits. Installed-candidate qualification follows the release checklist.

The [native viewport probe](https://git.uibcdf.org/MolI/molsysviewer/issues/400)
at `789ba7bc` was [reproduced in D1](pre_1_0_consolidation_plan.md#shared-webgl-comparison-d1).
The original run used Mol*
5.13.1 from the lockfile, Chromium 158 with SwiftShader, pentalanine frames 0
and 8, and a dialanine control model. It picked atom 0 in both viewports before
and after a 400-to-640-pixel resize. Replacing the right model changed its
62-atom identity to the 22-atom dialanine identity while the left selection
stayed on pentalanine. Copying camera snapshots propagated position changes in
both directions, and the left pane rendered after disposal of the right pane.
A separate Viewer on the same page retained both atoms and its render object
after the comparison was disposed, with its WebGL context still active. The
probe uses native shape representations over the supplied atom coordinates.
Viewer frame authority, input event routing and session recovery remain
integration checks under [#10](https://git.uibcdf.org/MolI/molsysviewer/issues/10).

The reduction reference in `tests/test_interactions_api.py` retains both observed
occurrences at frame 0, evaluated-empty frame 1, unknown frame 2 and evaluated
frame 3 excluded by the selected query. Use the query's effective coverage from
`to_dict()` for that check. MolSysMT still owns the relation-count and persistence
decision. [#9](https://git.uibcdf.org/MolI/molsysviewer/issues/9)

The session preflight used MolSysMT source `a8bf1f17a94032216e7dcd9b924b2fdba6892375`
in `MolI_dev@3.14`. The reference coordinate volume uses three float64 values per
atom and frame. Measure the warning policy independently of archive compression.

| Demo | Atoms | Frames | Reference coordinate bytes | Saved MSV bytes |
| --- | ---: | ---: | ---: | ---: |
| Dialanine | 22 | 1 | 528 | 7,484 |
| Pentalanine | 62 | 5,000 | 7,440,000 | 4,123,562 |
| 1TCD | 3,983 | 1 | 95,592 | 196,337 |

The session writer and Studio now share a 256 MiB advisory based on this
coordinate estimate. Archive writes keep the original format and all loaded
structures. The Chromium `studio-live-capture` suite observed the advisory
before saving in docked Studio, the canvas popup and detached Studio. Python
reopened all 5,000 pentalanine frames and preserved the existing destination
when the warning was promoted to an error. The local validation used
`MolI_dev@3.14` with the source checkout.
[Session size policy](session_reproducibility.md#the-session-file)

## First scope review

Review the #387 native and OpenCASTp results, the two viewport outcomes and the
interaction reference case at the end of the first work block. Record any
outstanding provider decision against its owner. The principal maintainer
decides which slices to admit to the candidate, continue as experiments or
carry into post-1.0. In each owning issue or linked record, identify the
implementer, dependency, acceptance check and evidence, supported surface and
scope decision. Apply the same review to the measured topology proposal before
production integration. [Reporting protocol](reporting_protocol.md) ·
[Candidate checklist](checkpoints.md#candidate-acceptance-checklist)

The 2026-12-01 Forgejo check found #9, #10, #17 and #387 open. The imported
descriptions in #9, #10 and #17 retain their original post-1.0 scope. The
following proposals use current source evidence and await the maintainer's
candidate decision.

| Slice | Proposed scope | Evidence needed next |
| --- | --- | --- |
| Cavity style editing | Consider the Viewer setters and Studio controls. Track add-on adoption with OpenCASTp separately. | Run the 181L consumer test in its owning checkout and then on the exact installed Viewer/add-on pair. [#387](https://git.uibcdf.org/MolI/molsysviewer/issues/387) |
| Two frames of one system | Advance a live same-system comparison to integration review. | Exercise independent frame authority, input routing and close/reopen behavior in Viewer. [#10](https://git.uibcdf.org/MolI/molsysviewer/issues/10) |
| Two independent models | Keep the native same-context result as a separate experiment during same-system integration. | Exercise independent source maps, selection, loading and state restoration through Viewer. [#10](https://git.uibcdf.org/MolI/molsysviewer/issues/10) |
| Interaction reduction | MolSysMT supplies temporal presence. MolSysViewer presents group-pair persistence and counts. | Repeat the filtered map and chart on the candidate pair. [MolSysViewer #9](https://git.uibcdf.org/MolI/molsysviewer/issues/9) · [MolSysMT #665](https://git.uibcdf.org/MolI/molsysmt/issues/665) |

MolSysMT #665 supplies an executable three-structure reference. Two
occurrences of one relation in structure 0 contribute one presence.
Structure 1 is evaluated and empty, and structure 2 is unevaluated. Running
the owner's script at `4326f837d9d8d6cbd3643fc4a4e4b933e571b8d3` reproduced
the uniform fraction `1/2` and weighted fraction `2/3` after writing and
reading H5MSM. MolSysSketcher has also received the owner's packaged
reference in Chromium and Qt. Viewer's fourth frame adds the case of a
frame evaluated by the analysis and excluded by the display query. Confirm
that scope and the relation identities after filtering and remapping with
the owner before exposing general statistics. [MolSysMT #665](https://git.uibcdf.org/MolI/molsysmt/issues/665) ·
[MolSysSketcher receiving evidence](https://git.uibcdf.org/MolI/molsyssketcher/src/commit/d4816ec45f65a6e0cf67b1665ba52ca244d33566/devguide/evidence/owner_references_20261128.json)

## Feature delivery

Start selection, cavity modes and session work while the comparison proof and
interaction reduction are under review. The interface report and Studio filters
can use existing named results. Schedule the comparison and trajectory analytics
slices when their respective proofs support them.

### Selection and navigation

**Implemented in source.** The [picking checks](pending_proposals/canvas_picking_level.md)
cover atom, group, chain and entity selection. [GroupStrip](strips.md#range-dragging-and-membership-marks)
uses the same selection controller for click, shortcut and drag. A Shift drag
preserves overlapping groups. In Chromium 159 the [range gesture](../molsysviewer/js/tests/e2e/range-selection.e2e.ts)
in the widget and detached Studio selected the expected pentalanine atoms
in Python. The [dynamic region check](../molsysviewer/js/tests/e2e/scene-contracts.e2e.ts)
followed one, two and one atoms across three structures. Late replies
left the displayed membership unchanged.
[Picking #6](https://git.uibcdf.org/MolI/molsysviewer/issues/6)

**Implemented in source.** [Studio Load](../docs/content/user/viewer/studio.md#loading-a-system)
offers catalogue demos and five recent paths or PDB IDs per live form.
The user chooses when to submit and how to combine systems. The
[loading checks](../tests/test_studio_loading.py) verify atom identity and
ordered frames through replacement, append and paired addition.
[Demos #29](https://git.uibcdf.org/MolI/molsysviewer/issues/29) ·
[Host checks](pending_proposals/shared_demo_recent_loading.md)

Add an action that applies an existing focus preset to the active atom selection
through `view.styles.focus()`. Check that a subset of atoms within a residue
keeps its exact indices. Apply and remove the overlay, exercise Undo/Redo and
reopen the saved scene. Verify the preset and its scope while preserving the
base representation and other overlays. This slice can use the current selection
model before additional picking levels arrive. [Focus styles](../docs/content/user/representations/styles.md#focus-styles)

Studio now applies built-in focus styles to the exact active atom selection
and can remove each overlay by tag. Applying and removing one overlay each
create a scene history step. The dialanine check uses two atoms in one
residue, exercises both history directions, and reopens an MSV with the same
overlay, base representation and second overlay. Chromium `selection-subpanel`
received the two exact indices from the native renderer after the Python
action and verified removal from Studio.

### Cavities and surfaces

MolSysViewer owns generic shape style and rendering. OpenCASTp owns the mode
controls, scientific geometry, measurements and property provenance.

As of December 15, the [181L replay](development_data.md#december-11-surface-and-comparison-replay)
covers solid and wireframe fills, nested levels and a clipped wall. Python
and Studio can change fixed wall colors, opacity by level, grid spacing
and smoothing. The [display controls](../docs/content/user/overlays/shapes/pockets.md#adjusting-the-grid-and-switching-to-wireframe)
also switch a fill to lines, change the line scale and adjust the wall's
radius offset. The replay checks live edits, undo, redo and recovery for
the nested fill and wall. The same shape handle survives a display edit.
Mol* rebuilds the affected rendering objects.

[Cut structure here](../docs/content/user/overlays/shapes/pockets.md#looking-inside-a-buried-pocket)
adds a movable section at a wall or fill center. The structural cut
preserves the pocket's own clipping planes. It is opt-in and fixed in
world coordinates. Automatic void recognition and trajectory following
remain outside this delivery.

The [channel workflow](../docs/content/user/overlays/shapes/channels.md)
preserves sampled radii and accepts optional station references on tubes
and rings. The [browser test](../molsysviewer/js/tests/e2e/channel-profile.e2e.ts)
checks picks on the narrow station, rings, Gaussian envelope, indexed mouth
faces and their edges. See [#20 evidence](pending_proposals/post_1.0/visualization_representations_roadmap.md#channel-and-mouth-checks)
for the provider inputs and the limits of that check.

The TopoMT and OpenCASTp review branches exercise station references,
mode switches and independently styled mouths. With the 181L channel,
the OpenCASTp panel kept the camera, unrelated region and SA/MS columns
through mode switches. The [group checks](pending_proposals/post_1.0/visualization_representations_roadmap.md#channel-and-mouth-checks)
use recovered scenes. Provider integration and installed-artifact
qualification remain separate steps.
[MolSysViewer #20](https://git.uibcdf.org/MolI/molsysviewer/issues/20) ·
[OpenCASTp #22](https://git.uibcdf.org/MolI/opencastp/issues/22) · [Ownership](core_and_addon_boundary.md)

### Comparison

Viewer owns the two-pane scene and shared WebGL context. After the same-system
proof, define the frame, camera and selection owner for each pane and implement
a frame selector and camera sync control. Admit independent models separately
after their source maps and event routing pass. For each admitted variant, pick
and navigate on both sides, toggle synchronization, close one pane and reopen
the comparison state. If only the same-system proof passes, keep that scope for
the candidate and track the independent-model result under #10. If the first
proof needs further rendering work, carry the split-screen experiment under #10
and use matched-camera figure exports for the conformational example.
[Comparison design](pending_proposals/post_1.0/multiview_split_screen.md)

The live integration uses one Mol* context for the current managed scene and
a reference frame of the same trajectory. The reference applies native Whole
representations and atom colors to its own coordinates. The primary scene owns
regions and overlays. Python owns the primary frame, reference index and
camera-sync setting. Both viewports address the same canonical atom selection.
The reference has its own input subscription lifetime. Work files recover the
layout and requested frames. With synchronization off, the initiating canvas
samples both viewpoints for live saves. Earlier files with one camera seed the
reference from the restored primary viewpoint.

Chromium 158 with Mol* 5.13.1 picked native atoms in pentalanine frames 0 and
8, advanced the primary to frame 3 and retained frame 8 on the right. It
exercised independent and synchronized camera drags, resize, return to one
viewport, survival of an independent viewer and MSV recovery. The live widget
and its canvas popup restored the same comparison and received changes
initiated in the popup. A live structure-map edit remapped the primary and
reference indices in both windows. Both viewports rendered spacefill and the
same custom atom color, returned to the base color, and followed Whole
visibility. A popup with independent cameras saved an MSV that reopened in a
fresh widget at both recorded camera poses and frame indices. Python checked
extraction, removal of the reference frame, files with only the primary camera
and rejection of stale reference snapshots. The development-source tests used
the real Python scene dispatcher and MolSysMT
`4326f837d9d8d6cbd3643fc4a4e4b933e571b8d3` in `MolI_dev@3.14`.
[Studio comparison](../docs/content/user/viewer/studio.md#comparing-trajectory-frames) ·
[Browser test](../molsysviewer/js/tests/e2e/trajectory-comparison.e2e.ts)

### Trajectory interactions and interfaces

**Implemented in source.** MolSysMT owns the reduction through
`Interactions.temporal_presence()`. MolSysViewer filters observed group
pairs before pagination and presents a [navigable count chart](../docs/content/user/overlays/interactions.md#mapping-contact-persistence)
for a selected pair. The [Python checks](../tests/test_interactions_scene.py)
cover weights, coverage, reordering and pagination. The [Studio checks](../molsysviewer/js/tests/e2e/interactions-subpanel-scenarios.ts)
use TcTIM and a reopened pentalanine comparison to check source frames,
keyboard selection, evaluated zeros, gaps and the retained plot.
The threshold changes the report only. [Studio #17](https://git.uibcdf.org/MolI/molsysviewer/issues/17) ·
[Domain design](pending_proposals/post_1.0/interactions_domain.md)

Treat external import as a separate slice. Use one versioned external fixture
and an explicit atom and frame map. Check the mapped participants, roles and
coverage against a reference result. Surface missing or ambiguous mappings
before attaching the analysis. Admit the imported format on its own result.

Add a navigable interface report for a stored result with two chains. Group
participants by chain and residue using their canonical identities. Show the
source analysis and frame, and focus a residue when the user selects its row.
Compare the displayed rows with known distinct participants and check that
repeated occurrences and duplicate residue names across chains preserve the
right grouping. Reuse the stored result for the report and navigation.
[Interface report design](pending_proposals/post_1.0/proteinview_external_review_and_ideas.md#3-interface-as-an-aggregate-report-not-an-edge-set)

The report in development source works on a named set's current frame and
filter. Its headless and Studio paths use the same residue rows. The TcTIM
guard uses synthetic parallel observations on real 1TCD axes, including two
LYS 4 residues on distinct chains and a same-chain observation. Python
checks the coverage states, report limit, stale focus rejection and MSV
restoration. The report recomputes from the restored analysis and set.
Chromium 158 received both rows through the real Python action, focused the
chain B residue in Mol*, and ignored an old reply after the report closed.
The selected interaction subpanel and geometry browser suites passed.
The source checks used MolSysMT `4326f837d9d8d6cbd3643fc4a4e4b933e571b8d3`
in `MolI_dev@3.14` and the locked Mol* 5.13.1 runtime.

### Rendering and animation

**Phase 0 and all seven feature phases are in scope as of December 15, 2026.**
Continue with [live capture and the 181L baseline](pre_1_0_rendering_work_plan.md#start-here).
Compare Mol* and optional Blender renders inside MolSysViewer. Reuse the
same scientific scene for multi-panel figures, editable projects, Movie
and interactive previews. Evaluate a working WebGPU prototype against
the [performance and visual targets](pre_1_0_rendering_work_plan.md#speed-and-visual-quality).
The [delivery order and acceptance cases](pre_1_0_rendering_work_plan.md#delivery-order)
track those dependencies separately from the release gates.

### Sessions and figures

Viewer owns the size estimate, Studio feedback and write lifecycle. Reuse one
estimate for normal and live save and present its warning in Python and in the
initiating **Save in Studio** flow before the archive write. Verify a quiet
small save, a visible warning for a large save, the frame count after reopening,
and destination preservation on a failed or cancelled write before commit.
Use the measured relationship between coordinate volume and compressed archive
size to explain the estimate. [Session contract](session_reproducibility.md) ·
[Studio file actions](../molsysviewer/viewer/panel_actions/persistence.py)

**Copy Python** for Whole representations uses the accepted Python recipe in
the Whole summary. The copied call preserves the representation or preset name
and its parameters, including the structural color theme. A custom preset uses
its existing registry name. Studio offers selected source text when clipboard
access is unavailable. [Copy Python #26](https://git.uibcdf.org/MolI/molsysviewer/issues/26) ·
[Studio guide](../docs/content/user/viewer/studio.md#copying-a-figure-or-representation-to-python)

Fresh dialanine views replayed the copied calls through the public Python API.
The checks covered native representations, built-in and user presets, opacity,
quality, themes and quoted parameters. Chromium 158 copied the current
representation after a Studio edit and selected the same text on an origin
without clipboard access. [Python guard](../tests/test_phase12_whole_panel.py) ·
[Browser guard](../molsysviewer/js/tests/e2e/studio-usability.e2e.ts)

**Copy Python** for Regions requests a single current recipe from the Python
authority. Fixed regions replay through `view.regions.add` and the region's
public representation API. Dynamic regions replay through the scene state
reader with the dependency recipes needed for reevaluation. Fresh pentalanine
views recovered a coordinate query with empty membership and a compound
union, complement and duplicate that follows frame changes. The copied
fragment retains the target's style, visibility and enablement. Chromium
copied the fragment to the clipboard, selected it when clipboard access was
unavailable and ignored the reply to an earlier copy request.
[Python guard](../tests/test_region_recipes.py) ·
[Browser guard](../molsysviewer/js/tests/e2e/studio-usability.e2e.ts) ·
[Studio guide](../docs/content/user/viewer/studio.md#copying-a-figure-or-representation-to-python)

**Copy Python** for labels uses the current annotation record and the public
`view.annotations.add` call. It preserves atom or coordinate anchors, text,
style, layer membership and requested visibility. Position and world offset
use explicit length units. Replay checks include an edited atom anchor,
an absolute label on an empty view, and refusal while the anchor is broken.
Chromium copied the edited text and hidden state after a Studio edit.
[Python guard](../tests/test_annotations.py) ·
[Browser guard](../molsysviewer/js/tests/e2e/annotations-subpanel.e2e.ts) ·
[Studio guide](../docs/content/user/viewer/studio.md#copying-a-label-to-python)

**Copy Python** for named styles uses `view.styles.apply` in Whole and
`view.styles.focus` in Selections. A fresh dialanine view replayed a project
override with converted length parameters and all four Studio focus styles.
The controls compare the overlay's own atoms, the unchanged destination
selection and the style after Undo and a session round trip. Chromium 159
checked clipboard access, the selected text fallback and late replies after
switching or removing an overlay.
[Whole guard](../tests/test_phase12_whole_panel.py) ·
[Focus and session guards](../tests/test_state_focus_overlays.py) ·
[Browser guard](../molsysviewer/js/tests/e2e/studio-usability.e2e.ts)

Studio and Python share `FigureSpec`. Export requests a visual capture from
the originating canvas for each correlated copy. Replaying the two
[181L fragments](performance/181l_studio_style_20261218.md) in a fresh view
reproduced the representation, camera, preset, scale, background and lighting.
[Figure guard](../tests/test_workbench_figure_state.py) ·
[Figure workflow](../docs/content/user/cookbook/figure_export_workbench.md)

### Large systems

Viewer owns the projection, transport and benchmarks. Bring any new scientific
source API needs to MolSysMT. Before implementing topology v2, record a baseline
and agree the minimum worthwhile improvement and maximum acceptable regression
on a small control. Pick the primary measure from the baseline bottleneck and
record exact thresholds with the workload. Use the same versions, resources and
representations for A/B runs on 104,856 and 314,568 atoms and a many-frame case.
Measure transfer size, first native draw and peak and retained memory. Separate
cold and warm runs and first visits and revisits. Review the results before
production adoption and evaluate a projection cache by source generation on
the same basis. [Viewer #15](https://git.uibcdf.org/MolI/molsysviewer/issues/15) ·
[Benchmarks and execution order](pending_proposals/post_1.0/representative_scale_followups.md#9-recommended-execution-order)

Check topology, atom order, units and coordinate equality across transport paths
and source replacements. Exercise fallback and cancellation of obsolete
transfers. A production slice needs the pre-agreed improvement and correctness
results on the selected workloads.

## Runtime and file compatibility

Record the demonstrated availability of each admitted slice. Extend the runtime
checks when a feature is advertised on additional surfaces.

| Work | Core surfaces to check | Export and experimental coverage |
| --- | --- | --- |
| Selection, focus and cavities | Headless scene operations, Jupyter canvas and popup. Load demos through a live backend. | Replay saved visual state in exported HTML. Check each OpenCASTp control against the exact add-on and Viewer revisions used for delivery. |
| Comparison | Jupyter and its Python authority. Validate frame and selection routing to the popup when offered. | Record which admitted layouts and controls a reopened session or HTML export can restore. |
| Interactions and interface report | Python result queries and Studio navigation in Jupyter. Verify projection of the selected frame and residues in the popup. | Reopen the stored analysis, frame and visible results. Check recorded visual content on HTML export. |
| Sessions, figures and Copy Python | Python save and Jupyter **Save**, including the warning at its initiating surface. Verify copy and replay for the live UI that offers it. | Check the figure output and HTML replay with the backend capabilities declared by each export. |
| Rendering and animation | Recover the same scientific scene in Python and Studio with Blender absent and present. Check previews in a real Jupyter kernel and visible Qt. | Verify portable packages, editable Blender files, decoded media and the hardware comparison using the [rendering plan](pre_1_0_rendering_work_plan.md#acceptance-and-handoff). |
| Topology transport | Python projection and real Mol* in Jupyter and the popup, including the existing fallback. | Verify that the current HTML loading and replay paths still render the same scene. |

For each changed persistence contract, reopen a representative file from the
previous supported writer and round-trip a file made by the candidate. Keep the
earlier file's producer, version and digest with the test. Check expected
frames, selection, visible layers and style where applicable. Qt and embedded
hosts retain their own experimental results and exact platform evidence.
[Distribution and host scope](public_distribution_contract.md) ·
[Session files](../docs/content/user/export/session.md)

## Experimental features

Run these as independent proofs with the same supported Viewer and Mol*
baseline. Review their distribution scope when each proof has an executable
acceptance case.

| Experiment | Owner and input | Result required for consideration |
| --- | --- | --- |
| **Data-driven annotations** | Viewer and one real table with stable row-to-element mapping. | Update table-driven text or a tooltip in a running scene and observe the changed result in Mol*. Verify the adopted editing and persistence behavior before selecting the public surface. [Viewer #5](https://git.uibcdf.org/MolI/molsysviewer/issues/5) |
| **Live Python embedding** | Viewer owns the integration contract and a consumer supplies the host and reproduction. | Mount a view, map selection in both directions, and test resize, hide/show, temporary detachment and final close. Check survival of an independent view and use the corrected lifecycle receiver to attribute retained resources. [Viewer #358](https://git.uibcdf.org/MolI/molsysviewer/issues/358) · [Lifecycle #386](https://git.uibcdf.org/MolI/molsysviewer/issues/386) |
| **Terminal snapshot** | Viewer and an existing image backend in a clean prefix. | Render a chosen frame and show it in one documented terminal mode. Verify terminal state and file output on failure. [Viewer #19](https://git.uibcdf.org/MolI/molsysviewer/issues/19) |

## Integrated scientific examples

Develop the examples alongside the features and use their exact inputs for
automated runs, documentation and the human review.

1. **Cavity in 181L.** Switch between fill, wall, mouth and sphere views. Change
   style, apply a focus preset to the selected atoms, reopen the scene and
   export a figure.
2. **Conformational comparison.** Use two reproducible structures. For the
   admitted split-screen variant, synchronize the camera, change one frame and
   verify a known selection and measurement in each pane. Use matched-camera
   figures if the split-screen experiment stays open.
3. **Trajectory interactions.** Use a short reproducible trajectory and a named
   result with a recorded method and producer version. Filter and navigate
   contacts and reopen the result. Include the plot and persistence value when
   the provider reduction has been accepted. Use filters and frame navigation
   over the stored result while the reduction remains under review.
   Exercise the interface report with a stored result that has two chains and
   verified residue identities.

   The bundled 1TCD example links a rendered dimer interface to the named
   `ca-contacts` result in a sibling MSV. Its verifier starts with the PNG,
   recovers the frame, units, recipe and residue identities and compares every
   stored pair and distance with a fresh calculation from the reopened
   coordinates. This single evaluated frame covers the TcTIM interface use
   case for MolI. Multi-frame persistence has its own acceptance criteria.
   [TcTIM figure recipe](../docs/content/user/cookbook/figure_export_workbench.md#verifying-the-tctim-dimer-interface-from-a-figure)

The initial implementations and browser checks can run before the visual
review. Prepare one review round with the three examples so the maintainer can
check the distinctions between cavity modes, the comparison layout and the
trajectory plot in use. [Scientific tutorials](path_to_1_0.md#post-10--optimización-avanzada-y-distribución)

## Candidate scope and qualification

The [MolSysViewer #33](https://git.uibcdf.org/MolI/molsysviewer/issues/33)
admission review tracks the decisions below. The December 22 pass reviewed
MolSysViewer through `c42d64bd`, the associated Forgejo issues and each
receipt's recorded inputs. The maintainer agreed to continue with the
bounded documentation scope below. MolSysMT goes first with its documentation.
MolSysViewer can settle its own examples and complete the human review in the
meantime. Choosing the exact installed pair remains deferred.
[Human review](pre_1_0_human_review.md)

| Slice | Scope for the 1.0 review | Evidence and remaining action |
| --- | --- | --- |
| Ordinary Movie | Retain scientific authoring and playback in Python and Studio, save/reopen, PNG ZIP, MP4/WebM and offline HTML. | The complete scientific story passed in the covering browser run and on the development wheels. Repeat the real notebook story with decoder, coverage and source-identity checks on the candidate for [#34](https://git.uibcdf.org/MolI/molsysviewer/issues/34). [Development receiving](development_data.md#december-22-installed-jupyter-with-molsysmt-025) |
| Live capture | Retain the correlated state/session save, sampled frame and deadline contracts. | Eight moving saves passed in an installed development kernel, and the 30 PNG cancel-and-retry pairs passed. Keep the historical texture-upload result and the intermittent popup deadline evidence. Repeat moving saves with real queries and independent restoration for [#35](https://git.uibcdf.org/MolI/molsysviewer/issues/35). [Popup deadline record](pending_bugs/jupyter_moving_popup_capture_deadline.md) |
| Prolonged Jupyter recovery | Retain the agreed single-kernel recovery and retirement gate. | Thirty recoveries passed on `6ac025e2` / `3cf36e507` with restored structures and retained analyses. The original frame-zero cause remains undetermined. Repeat the guard on the selected installed pair and use its diagnostics if the divergence recurs for [#36](https://git.uibcdf.org/MolI/molsysviewer/issues/36). [Recovery record](pending_bugs/recovered_canvas_initial_structure_observation.md) |
| Cycles stills | Target stable 1.0 support for structural still preparation and CPU rendering on the primary Linux Jupyter canvas, using optional Blender 4.5 LTS. | The native pentalanine control produced an editable project, retained the camera, cut and selected atom identity, and preserved the prior still on cancellation. Repeat on the selected installation with pentalanine and 181L. [Live Blender preparation](development_data.md#december-22-live-structural-blender-preparation) |
| Cycles Movie | Target stable 1.0 support for structural preparation in Linux Jupyter and CPU MP4 rendering from Python and Studio, including single-atom callouts. | The six-sample run decoded the authored scene and verified the callout's identity, position and visibility. The separate structural run verified cancellation, reuse and single-frame repair. Repeat those and the 181L prepare, reopen and render route on the selected installation. [Studio evidence](development_data.md#december-22-studio-structural-cycles-movie-and-atom-callouts) |
| Browser rendering | Retain locked Mol* 5.13.1 and WebGL as the 1.0 baseline. The v6 and WebGPU work retains its experimental or later scope. | The assessment and adopted source work cover [#38](https://git.uibcdf.org/MolI/molsysviewer/issues/38). The 66-suite covering run passed on `a102f7fe` / `3cf36e507`. Review the finding dispositions and repeat the covering exact-pair gates under [#39](https://git.uibcdf.org/MolI/molsysviewer/issues/39). [Mol* acceptance](pending_proposals/qualify_molstar_5_13_1_pre_1_0.md#candidate-acceptance) |
| Cavity appearance | Retain generic shape styling with explicit OpenCASTp ownership for modes, geometry and scientific values. | The 181L source run received fixed wall and fill styles, undo/redo, cuts and recovery. Qualify the actual distribution pair for the provider-specific panel under [OpenCASTp #22](https://git.uibcdf.org/MolI/opencastp/issues/22). [Cavity evidence](#cavities-and-surfaces) |
| Trajectory comparison | Include two frames of the same trajectory in the 1.0 documentation scope. Independent models retain their own scope decision under [#10](https://git.uibcdf.org/MolI/molsysviewer/issues/10). | The real browser source run received independent cameras, frame authority, picks, remapping and save/reopen. Review the same-trajectory walkthrough and carry its controls into the candidate. [Comparison evidence](#comparison) |
| Persistence and interfaces | Retain the named-result chart and current-frame residue report with provider-owned reductions. | Receive evaluated-empty, unevaluated and excluded coverage, restored identities and navigation on the candidate. The development add-on recovery with the corrected H5MSM wheel passed all seven browser checks. [#9](https://git.uibcdf.org/MolI/molsysviewer/issues/9) · [#17](https://git.uibcdf.org/MolI/molsysviewer/issues/17) · [Installed development evidence](development_data.md#december-22-installed-add-on-after-the-h5msm-correction) |
| MolSysMT add-on | Retain the accepted families and the three experimental Build routes accepted by the provider. | MolSysMT #695 is closed and PR #696 is merged. Run the exact Conda pair through the integrated receiver, including both popups, atom-map cases and provenance after recovery. [#27](https://git.uibcdf.org/MolI/molsysviewer/issues/27) · [#356](https://git.uibcdf.org/MolI/molsysviewer/issues/356) · [MolSysMT #694](https://git.uibcdf.org/MolI/molsysmt/issues/694) |
| Consumer integration | Keep the scene-handle/player check and the observed experimental Sabueso Qt workflow. General public embedding retains its own scope decision. | Sabueso #154 and MolSysViewer #390 are closed for the observed H5BDM panel route. Coordinate the distribution check with DockingMT and retain the broader embedding proposal in its own record. [#357](https://git.uibcdf.org/MolI/molsysviewer/issues/357) · [#358](https://git.uibcdf.org/MolI/molsysviewer/issues/358) · [Sabueso #154](https://git.uibcdf.org/MolI/sabueso/issues/154) |
| Other scope decisions | Defer optional DataCard styling (B3.6) and scientific cost preflight (E3) until after 1.0. Remote-only E2E remains post-1.0. | The [robustness plan](pending_proposals/pre_1_0_robustness_audit_and_action_plan_20261106.md#executable-queue-at-the-recording-checkpoint) retains their design context. |
| Documentation, human review and distribution | Complete the human review of System, results, Geometry, Movie authoring and keyboard use, Jupyter recovery and the publication proofs. Retain Qt as an experimental host. | Strict Sphinx and the 26-embed inventory passed at `c42d64bd`. Rebuild the scenes with the selected runtime and verify their deployed paths before final handoff. [#353](https://git.uibcdf.org/MolI/molsysviewer/issues/353) · [Release plan](path_to_1_0.md#definition-of-done) |

MolSysMT closed #695 on December 22 after delivering the three Build paths
in [`136ed965`](https://git.uibcdf.org/MolI/molsysmt/commit/136ed96522f104405f546a91b6bbf05d4925a2a0)
with 160 passing tests and three doctests. Its combined source rehearsal at
`1e53e634` with MolSysViewer `ef571c21` passed 199 checks. The shared
MolSysMT receipt is `qualification/jupyter-696-20261222-1e53e634c`
with manifest digest
`9a701e77cc5d239d7a20a1390a5cf88a6ee64fc6b61020f49005a63dfade5fc5`.
Forgejo merged PR #696 at `61c30c92cea73d8ca53ae09ba480805a94cacde9`.
Its tree matches the full source rehearsal `43587813c` with MolSysViewer
`ef571c21`. Linux/Python 3.14.10 received 38,810 passes and 80 skips.
MolSysMT's shared receipt
`qualification/jupyter-696-full-20261222-43587813c` verifies against
manifest SHA-256
`8ac2c09b395c232367497c864f2d97709e471412832a734302cc0390828905dc`.
The exact installed pair remains under MolSysMT #694 and the producer
decision under MolSysMT #49 and MolSysViewer #33.
[Provider record](https://git.uibcdf.org/MolI/molsysmt/src/commit/eb3afa878471cc301a7fd75f856b8b6f81f68331/devguide/release_1_0_status.md#experimental-build-facade-and-installed-receiver--2026-12-22)

The original #33 discussion also cites the initial-canvas investigation by
its GitHub issue numbers. The accepted host-profile resolution for
`uibcdf/molsysviewer#384` and `uibcdf/molsysmt#615` retains
`ipykernel>=7.4.0` and the actual-renderer first-draw control. The historical
cause remains unproven. The installed initial draw and recovered-frame
checks still apply to the chosen host profile.
[Accepted initial-canvas resolution](archive/initial_jupyter_canvas_timeout_audit.md#resolution--2026-11-15)

Use the [human review](pre_1_0_human_review.md) for the 181L and TcTIM
proofs, the Jupyter workbench and the same-trajectory comparison.
The first installed contract to verify
on the agreed pair is the integrated #694 receiver, alongside the ordinary
Movie, moving captures and single-kernel recovery. Cover the full core
browser lane once on that pair. Run the structural CPU Cycles cases for its
proposed stable scope. [Candidate checklist](checkpoints.md#candidate-acceptance-checklist)

For Cycles, record the executable hashes and actual artifact import
origins. The Linux CPU profile requires Blender 4.5 LTS with Cycles and
FFmpeg with `libx264` for MP4. Qualify refusal before capture or cache
creation when a tool is incompatible. Check the editable project,
source session and exact camera and clipping against the receipt. Check
decoded video order and timing, reopened archive replay, cancellation and
cache repair. The Movie compatibility promise covers the unmodified
`molsysviewer.cycles-movie-projects@1` ZIP and its embedded structural
source MSV. A changed recipe requires a new ZIP. Generic MSV persistence,
OptiX, linked previews, other prepared-scene routes and standalone Qt
retain their own support and qualification criteria. Update the public
stability record together with the exact-candidate acceptance result.

A temporary copy of the tracked documentation at `c42d64bd` passed strict Sphinx and
the site inventory with 13 distinct scenes and 26 placements on 18 pages.
The built site carries the same runtime bytes as the reviewed checkout at
SHA-256 `5bf22ea99841f0977260142b3dca59fe5c0ad152760b15e89e18a1facb32978e`.
The inventory checks references to the existing exports. Regeneration and
browser acceptance under the deployed prefix remain part of #353.

Use the [178 mm print review](pre_1_0_human_review.md#print-proofs) to
choose the public figure examples and record the preset decision.

### Public contract before documentation

The 181L walkthrough led to the [View and Viewer design](view_and_viewer_work_plan.md#design-decisions).
Resolve [two-output routing](view_and_viewer_work_plan.md#two-outputs-in-one-kernel)
and [stale result closure](view_and_viewer_work_plan.md#closing-a-result-after-it-moves)
on the original API. Both fixes are now in the integrated `View` class.
Before freezing examples, check the
[delivery sequence](view_and_viewer_work_plan.md#delivery-sequence) and
record which tab, popup and project workflows passed with the client
libraries. Keep the current contract until the coordinated migration is
accepted and verified.

Use the [reviewed API classifications](../devtools/public_api_stability.json)
as the baseline for compatibility claims. The established factories, loading
convenience, configuration, user tools and styles retain their stable
classification. The object API retains its growing baseline and its
explicitly experimental entries. Include Movie v2, live capture, generic MSV
recovery and the accepted scientific workflows with their current experimental
contracts and documented limits. Show two frames of one trajectory in the
comparison tutorial. Use the owning add-on's documentation for producer
methods and the three experimental Build routes.

The structural CPU Cycles profile described above is the target for stable
support. Keep its current experimental classification until the exact
installed pair verifies the still and MP4 workflows. At that point, review
the specific API entries, the archive compatibility promise and the
documented host and tool requirements together. Keep the broader Blender
routes and the local Qt host experimental. Keep Mol* 6, WebGPU, remote
sessions, optional DataCard styling and scientific cost preflight outside
the admitted 1.0 scope.

Use the human review to find corrections before settling the examples and
freezing the contract. Record any change to a signature, default, persistence
rule or support claim before refreshing the API snapshot. Complete the
technical checks on the qualified pair before the final documentation handoff.

### Historical Jupyter failures

Keep the observed failures and their recorded inputs under #35 and #36.
For #35, repeat both popup startup and moving capture with pending scientific
work and reopen the saved files independently. For #36, check frame
authority before saving and the recovered structure after the first draw,
then examine resource retirement over 30 cycles in the same kernel. Compare
the lifetime observations with the matched toolbar control and track the
upstream memory report separately under
[MolSysViewer #396](https://git.uibcdf.org/MolI/molsysviewer/issues/396).
If a failure recurs, keep the first failed assertion and fix the supported
path before closing it. If the candidate passes and the original cause
remains unknown, record the affected scope, passing evidence and an explicit
maintainer disposition in #33 before closing the related issue.

### Selectors for the agreed installed pair

| Scope | Entry points |
| --- | --- |
| Installed MolSysMT tools and prolonged use | Follow the [installed add-on recipe](pending_proposals/molsysmt_tools_addon_receiving.md#actual-jupyter-and-popup-receiving). The merged provider runs `system_panel_jupyter.py` with `--installed-pair-receipt` for `continuous-session` and `prolonged-session`. The latter uses 30 cycles and also supplies #36's lifetime evidence. |
| Movie and moving captures | Select `tests/test_movie_studio.py::test_live_jupyter_movie_authoring`, `tests/test_movie_story.py::test_live_jupyter_movie_story` and `tests/test_jupyter_live_capture.py::test_live_jupyter_work_files` with actual Jupyter enabled. |
| Core browser | Run `npm run test:e2e:core` with the candidate scientific dependency and keep the source and archive identities with the result. [Staged acquisition contract](release_gate_evidence.md#acquisition-and-integrity) |
| Structural CPU Cycles | Use the live case in `tests/test_jupyter_live_capture.py::test_live_jupyter_cycles` and `tests/test_structural_cycles_video.py` with the verified Blender and encoder. The latter covers pentalanine and 181L. Replay the historical ZIP with its supplied recipe. [Development receiving and replay](development_data.md#december-22-structural-cpu-cycles-admission) |
| Documentation | Regenerate the tracked scene inventory with the agreed runtime and run the [nested-path browser recipe](../docs/content/developer/documentation/web/build_and_layout.md#qualifying-the-published-scenes) against the built site. |

Freeze the accepted public names, arguments, defaults, persistence and host
support when the admitted implementation is complete. Fix the runtime,
regenerate the documentation scenes, and qualify the exact producers and
archives. Use those inputs for the final documentation review. An ensuing
release-blocking correction identifies the affected examples and reruns the
corresponding candidate checks before publication.

Open a focused Viewer issue for the session warning, `GroupStrip`, the interface
report or Studio focus styles when the work needs its own record. Track the
remaining scope of each partially admitted feature, including the provider
contract for partial structure residency and the separate remote qualification.
[Reporting protocol](reporting_protocol.md) ·
[Structure residency #16](https://git.uibcdf.org/MolI/molsysviewer/issues/16) ·
[Remote qualification #22](https://git.uibcdf.org/MolI/molsysviewer/issues/22)

After the admitted slices have passed their focused checks, review the evidence
for the final scope, fix the Viewer runtime and regenerate the inventoried
documentation scenes. Agree the exact Viewer and MolSysMT producer revisions,
then run the applicable hosted source, installed-package, browser, Jupyter and
human checks through the existing candidate route. Include the integrated
examples on the supported surfaces and report experimental host coverage with
the exact artifacts tested. [Documentation scenes #353](https://git.uibcdf.org/MolI/molsysviewer/issues/353) ·
[Candidate checklist](checkpoints.md#candidate-acceptance-checklist) ·
[Release evidence](release_gate_evidence.md)
