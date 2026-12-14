# MolSysViewer 0.26.0 work plan

**Approved for implementation, 2026-12-11.** The first delivery protects
scientific readings and scene ownership. The next delivery should let a
scientist select a contact, inspect its contributing structures, compare
two observations and hand the result to a colleague who can check it.
Use 0.26.0 as the working target. Choosing a producer, tagging and
publishing each require a later decision.

The starting points are the [0.25.0 source tag](next_tag_0_25.md),
the [December installed checks](checkpoints.md#december-5-installed-linux-preflight)
and the [current Forgejo queue](https://git.uibcdf.org/MolI/molsysviewer/issues).
Use the [product boundary](core_and_addon_boundary.md) and the
[scene](scene_contracts.md), [session](session_reproducibility.md) and
[figure](figure_observation_contract.md) contracts for every delivery.

## Scope review on December 14

**Recommendation. Close feature work for 0.26.0.** Keep the candidate
open for compatibility guidance, versioned exports, validation and fixes
to reproducible regressions. The comparison from `0.25.0` to
[`703ac937`](https://git.uibcdf.org/MolI/molsysviewer/src/commit/703ac937dbd8f058cd3ffc7515285ab0b5924a24)
covers 46 commits and 137 paths. The [proposed inputs](#proposed-inputs-for-0260)
still match the implementation under review.

- **Scientific scope.** A scientist can follow a contact through repeated
  frames, inspect its contributing atoms, compare it with a reference
  and reopen the result. Keep the fixes for weighted counts, measurement
  samples, circular means, selections, figures and playback. Describe
  pocket colours and the tested 181L and TIM workflows as improvements to
  existing representations. Keep Sabueso embedding experimental.
- **Compatibility.** The [installed review](development_data.md#december-14-scope-review)
  passed 241 tests with zero skips. MolSysMT `0.23.0` lacks
  `Interactions.temporal_presence()`. The `0.24.0` source supplies it.
  Clarify this requirement at the start of the
  [Interactions guide](../docs/content/user/overlays/interactions.md)
  before preparing the candidate. Keep basic interactions available at
  the current floor. The provider used here still exercises the circular
  mean fallback.
- **Known limits.** The corrected Python process retained zero closed
  views in 30 recoveries. Browser retention remains open under
  [#396](https://git.uibcdf.org/MolI/molsysviewer/issues/396). Keep the
  Mol* 5.13.1 cache safeguard under [#37](https://git.uibcdf.org/MolI/molsysviewer/issues/37).
  Defer Mol* 6, progressive trajectory rendering, the server GPU preview
  and supported native embedding. Keep visible Qt/GPU acceptance pending.

Forgejo had 45 open issues and no open pull requests. The nine
[pre-1.0 issues](checkpoints.md#candidate-acceptance-checklist) still
require their own evidence. Another 22 belonged to the post-1.0 milestone
and 14 had no milestone. The installed review leaves those issues open.

**Proposed delivery.** Repeat the [0.25.0 source tag scope](next_tag_0_25.md#maintainer-decision-for-the-0250-tag)
on Forgejo with Linux x86-64 and Python 3.14. This proposal excludes Conda
distribution, macOS and Windows runs, GitHub Release and Zenodo ingestion.
The maintainer still decides on the producer and the tag. The checks
below remain outstanding for the exact candidate.

## 0–2. Implemented in source — integrity and reproducibility

The audit used Forgejo main `d32f1da2` and MolSysMT `5e7703e57` on Linux
with Python 3.14. The [source fixes](https://git.uibcdf.org/MolI/molsysviewer/src/commit/746bd6fda0cdbe14c31da892eee865066228b761)
and the [runtime inputs](https://git.uibcdf.org/MolI/molsysviewer/src/commit/61f37ee0d3c3c11354144c2cdfc102944d06ae0f)
are separate from the earlier installed pair. Start each new run by checking
the interpreter, distribution metadata, imported source paths and runtime.
Use [shared data with verified hashes](development_data.md) for retained inputs.

| Scope | Regression to keep |
| --- | --- |
| [#391](https://git.uibcdf.org/MolI/molsysviewer/issues/391) · Contact persistence | Editing either returned page preserves the live filter, query revision, all four coverage states and the saved 2/3 weighted fraction. Only an explicit filter change produces 2/2. [TcTIM tests](../tests/test_interactions_scene.py) |
| [#392](https://git.uibcdf.org/MolI/molsysviewer/issues/392) · Measurement samples | Records, popup, embedded and static creation messages follow the current frame. A gap has no scalar. A broken measure has no samples. Capture still projects the acknowledged frame. [Geometry](../tests/test_measurement_geometry_integrity.py) · [Capture](../tests/test_moving_state_capture.py) |
| [#393](https://git.uibcdf.org/MolI/molsysviewer/issues/393) · Studio series | Signed +179° and −179° yield a half turn. Cancelled directions give an undefined mean. Preserve signs, gaps and display units. Distances and bond angles keep arithmetic means. [Panel test](../molsysviewer/js/tests/e2e/measures-subpanel.e2e.ts) |
| [#394](https://git.uibcdf.org/MolI/molsysviewer/issues/394) · Headless figures | A forced Qt timeout releases page resources and the next render succeeds. Relocating the TcTIM figure still recovers 103 contacts and 68 residues. [Resources](../tests/test_headless_export_resources.py) · [Figure](../tests/test_tctim_figure_evidence.py) |
| [#395](https://git.uibcdf.org/MolI/molsysviewer/issues/395) · Selections and events | A caller can edit its own nested data without changing the active selection, another subscriber's input or the reopened MSV. [Selection](../tests/test_active_selection.py) · [Events](../tests/test_interaction_events.py) |

Extend the [detached-read controls](../tests/test_scene_integrity.py) and
[plot lifecycle tests](../tests/test_trajectory_plot_lifecycle.py) with each
new scene domain. Exercise both a read followed by caller mutation and an
intentional edit through a handle. Include the next frame, undo, save and
independent reopen when the domain owns persistent state.

**Local validation.** The 51-file Python selection passed 1,574 cases with
one optional Playwright skip. That case passed separately using Python
Playwright 1.57 and its Linux Chromium shell for Ubuntu 24.04 on the
Ubuntu 26.04 host. All 25 Movie export cases passed with the temporary
imageio-ffmpeg 0.6.0 encoder. TypeScript, 498 Node tests and Ruff passed.
These are scoped development results. The MolSysMT checkout changed during
the work, so use the wheel receipt below for exact pair attribution.
Hosted CI remains outstanding.

## 3. Verified on the development wheels — installed integration with MolSysMT

**Headless controls passed.** The [frozen wheel pair](development_data.md#december-11-installed-integrity-checks)
uses MolSysViewer `61f37ee0` and MolSysMT `600e76ad4`. On Linux and Python
3.14.10 all 43 tests passed, including four atom-map cases, nonconsecutive
pentalanine recovery and exact atom selection. All 1,843 loaded package
files checked at exit matched their wheel members, including the native
extension. The shared signed torsion reads 43.210564°, a gap and 55.699174°.
The shared TcTIM session retained 50% uniform and 66.67% weighted persistence
across source frames 4, 9, 18 and 25 after editing a report and reopening.

Chrome 158 with software WebGL passed the Interactions and Measures
panel scenarios. The Python bridges checked imported module paths and
wheel hashes on entry and exit. The contact scenario covers stale
responses, weights, atom selection and navigation. Measures covers the
circular summary, gap, frame selection, visibility, deletion and undo.

**Installed JupyterLab.** The [December 11 receipt](development_data.md#december-11-installed-jupyter-and-documentation-checks)
uses the receiver from [MolSysMT #696](https://git.uibcdf.org/MolI/molsysmt/pulls/696)
for [#694](https://git.uibcdf.org/MolI/molsysmt/issues/694).
The continuous session passed seven scientific checks including both
popups and recovery. In the prolonged run all 30 saves and recoveries
passed on one kernel. The [December 14 comparison](pending_bugs/recovered_canvas_initial_structure_observation.md#december-14-installed-frame-feedback-and-python-retention)
reproduced retention of a closed Python view in 29 of 30 cycles.
MolSysViewer `36765dd9` deferred contended playback feedback and passed
all 30 cycles with no closed view retained. In the
[browser follow-up](pending_bugs/recovered_canvas_initial_structure_observation.md#december-14-browser-retaining-paths)
both three-cycle scientific runs passed. Plain JupyterLab reproduced
the toolbar growth and a minimal AnyWidget reproduced retention through
kernel status callbacks. Keep the default host for candidate checks.
The historical pre-save timing question remains open.

Studio Movie passed ten seek cycles, mixed Python and Studio pause,
session recovery and late cancellation. The complete Movie story
decoded six frames each from the PNG archive, MP4 and WebM. All three
retained the scientific inputs without recalculation during playback.
The offline HTML and both restored analyses passed.

The lifecycle control restored the active selection and collected the
monitored structure, model, coordinate axis and buffer. All six stationary
and eight moving state/session captures reopened independently. Two moving
requests used the public deadline and six delayed requests spanned two
frame changes each. Cancellation and timeout left no late output. MolSysMT
received the shared manifest and the passive Movie and capture observer.

The [December 14 installed follow-up](development_data.md#december-14-popup-navigation-capture-and-movie)
repeated Movie and capture after the Python feedback change on
`36765dd9`. The ordinary and delayed [popup navigation checks](pending_bugs/recovered_canvas_initial_structure_observation.md#popup-navigation-before-saving-on-december-14)
both recovered local index 1. Retain the original pre-save assertion
when testing the next pair. [Forgejo #396](https://git.uibcdf.org/MolI/molsysviewer/issues/396)
tracks collection of browser objects separately.

Keep [#27](https://git.uibcdf.org/MolI/molsysviewer/issues/27),
[#356](https://git.uibcdf.org/MolI/molsysviewer/issues/356) and
[#34–36](checkpoints.md#candidate-acceptance-checklist) tied to their actual
candidate requirements. A run on a development pair covers those inputs only.

MolSysMT owns the three remaining experimental Build decisions under
[#695](https://git.uibcdf.org/MolI/molsysmt/issues/695). Keep all three
in review. Studio delegates torsion statistics to
[`molsysmt.structure.get_circular_statistics`](https://git.uibcdf.org/MolI/molsysmt/src/commit/0a6915c2f495e2d091bfbb634db9af68c4d586fa/molsysmt/structure/get_circular_statistics.py)
when available. MolSysViewer keeps the original row indices and frame
count across gaps, passes valid angular quantities and presents the
returned direction in the selected unit. The half-turn summary is positive
even for repeated −180° inputs. Individual negative samples retain their sign.
Opposite directions have no mean.

**Compatibility review for [#393](https://git.uibcdf.org/MolI/molsysviewer/issues/393)
and [MolSysMT #739](https://git.uibcdf.org/MolI/molsysmt/issues/739).**
MolSysViewer owns the single-display fallback while the supported
MolSysMT floor includes versions without this operation. Review at the
0.26.0 dependency decision or by 2027-01-31, whichever comes first.
Remove the fallback once all supported providers expose the operation.
Errors from an available provider propagate. All 34 geometry tests passed
on the development source and separately with the older MolSysMT
`600e76ad4` wheel. The source check observed 13 real provider returns.
The [Measures panel check](development_data.md#december-11-trajectory-scale-and-kernel-control)
passed in Chromium with two valid samples and a gap. The panel process
observed the real provider return. This leaves the package floor unchanged.

## 4. Implemented — linked exploration

The [pentalanine recipe](../docs/content/user/cookbook/contact_timeline.py)
uses the existing Studio actions and a retained plot. The
[walkthrough](../docs/content/user/overlays/interactions.md#following-a-contact-across-repeated-frames)
compares the selected structure with local structure 1. Source frames
0, 8, 3, 0 and 8 correspond to five loaded positions. Counts of 1, 0,
a gap, 1 and a gap preserve the difference between an evaluated absence,
an unevaluated position and an excluded position. The duplicated source
frame contributes twice to the 2/3 presence fraction.

The [independent check](../tests/test_interactions_scene.py) reads the
original coordinates and verifies all five distance samples, selected
atoms and the saved reference after reopening. The
[Chromium check](../molsysviewer/js/tests/e2e/interactions-subpanel-scenarios.ts)
activates each timeline button with Enter and checks the displayed local
index, count or gap and fixed reference pane. Run the built
`interactions-subpanel.e2e.js` entry with `--contact-persistence` to
require a provider with temporal presence. Both checks passed with the
December 11 installed pair. The browser entry uses the source test harness.

[MolI/molsysviewer#9](https://git.uibcdf.org/MolI/molsysviewer/issues/9)
and [#17](https://git.uibcdf.org/MolI/molsysviewer/issues/17) retain the
remaining [scientific](pending_proposals/post_1.0/interactions_domain.md)
and [Studio](pending_proposals/post_1.0/studio_interactions_subpanel_ui_design.md)
proposals. The recipe deliberately creates a historical plot in Python.

## 5. Experimental embedding with Sabueso and BindingMT

The [host example](remote_rendering_plan.md#embedding-a-live-client-in-another-application)
uses the public preview service. In Chromium, two pentalanine openings
passed bidirectional selection, hide/show, layout changes and retirement
while a separate dialanine view continued to work. The 38 Python channel,
router and service tests include rejection of stale messages after an
endpoint name is reused.

The [Qt walkthrough](development_data.md#december-11-embedded-host-checks)
for [#390](https://git.uibcdf.org/MolI/molsysviewer/issues/390) distinguishes
the **fourth** row of reordered 3PTB from the **first** row of retained
3PTB. Both have five rows and open on `pose_1`, saved rank 1, frame 0.
In Qt WebEngine 6.11.2 offscreen, Enter inspected an unmapped pose and
the filter changed 3/2 to 3/0 with the stored inventory still at 3/2.
Both 3PTB inputs and the four named 181L entries restored the original
table after iframe removal. The host rejected an incorrect version, an
invalid association, a large archive without an entry and an unknown entry.

Keep [#358](https://git.uibcdf.org/MolI/molsysviewer/issues/358) open for
the supported API, camera and suspension semantics and temporary detachment.
[Public artifacts](https://git.uibcdf.org/MolI/molsysviewer/issues/357)
and [2D depiction](https://git.uibcdf.org/MolI/molsysviewer/issues/359)
are independent requests.

## 6. Measured — large trajectories and frame residency

The [December scale study](performance/trajectory_scale_20261211.md)
covers 104,856 and 314,568 atoms, ten structures per system, first draw,
seeded seeks, revisits, memory and controller disposal. A separate
two-frame cache served the exact source coordinates and periodic boxes,
kept missing times absent, and rejected cancelled and superseded reads.
The [tests](../molsysviewer/js/tests/unit/trajectory-window.test.ts) cover
missing boxes and repeated structure indices. Timings for range reads
do not include Mol* geometry or drawing.

Keep protocol v1 and the complete scientific system. Investigate native
model and geometry work under [#16](https://git.uibcdf.org/MolI/molsysviewer/issues/16)
before deciding how to bound rendering memory. Exact reconstruction and
the [4× bytes and 3× encoding targets](next_tag_0_25.md#topology-transport-decision)
still apply. The previous topology prototype reached 3.46× and 1.72×.

## 7. Verified in source — surfaces, labels and homologs

The [surface changes](https://git.uibcdf.org/MolI/molsysviewer/src/commit/d5c17383c4e43e1a1b27d8cb4eb477c0780f70e3)
and [five-scene replay](development_data.md#december-11-surface-and-comparison-replay)
cover the planned sample. The broader proposals remain open.

| Scope | Result and remaining work |
| --- | --- |
| [#20](https://git.uibcdf.org/MolI/molsysviewer/issues/20) · 181L | Solid, wireframe, two levels and clipped wall preserve the camera, coordinates, channel tag and lining region. Both mouth planes point outward. [Per-atom and per-center colors](../docs/content/user/overlays/shapes/pockets.md) now reach the native renderer. A fill carries center geometry. The separate lining region supplies atom identity. Providers own the measurements and any new geometry. |
| [#5](https://git.uibcdf.org/MolI/molsysviewer/issues/5) · Labels | A source-bound annotation and a matching legend survive save and reopen. The native label selects atom 82 in all four scenes. Keep the existing annotation path for single anchors. External tables, grouped labels and their edit lifecycle remain [MVS work](pending_proposals/post_1.0/annotations_mvs_machinery.md). |
| [#10](https://git.uibcdf.org/MolI/molsysviewer/issues/10) · Homologs | Both TIM panes recover the saved pose and the 16 supplied Cα pairs. A reference pick containing atom 6 selects atom 10 on the primary side. An unmapped pick leaves that selection alone. Other layouts and independent scenes remain [separate proposals](pending_proposals/post_1.0/multiview_split_screen.md). |

## 8. Controller maintenance

**Verified in source on December 12.** The
[controller changes](https://git.uibcdf.org/MolI/molsysviewer/src/commit/d28cb4c08233bec8d274aa151839376227f1cca0)
let the widget and remote workbench
share the [measurement projection](../molsysviewer/js/src/messages/measurement-projection.ts).
Python routes a host-stamped query and its error to the requesting window.
In [Chromium](../molsysviewer/js/tests/e2e/measures-subpanel.e2e.ts) the
widget and detached Studio each received one reply for request 1 on the
same tag. An old reply after a seek left the table empty until the new
frame arrived. Unit checks cover the remote mapping, duplicate delivery,
collapse, deletion, disposal and popup replay. Remote server delivery
remains a separate check.

The [renderer](../molsysviewer/js/src/managers/viewport-image-renderer.ts)
reserves the native image pass through restoration. The
[download owner](../molsysviewer/js/src/managers/viewport-image-downloads.ts)
retires each local or detached request. Before and after extraction,
the [detached PNG controls](../molsysviewer/js/tests/e2e/studio-image-export.e2e.ts)
matched decoded native pixels for a transparent primary, its retry and
an opaque popup. Closing the origin prevented a fallback download.
[Movie cancellation](../molsysviewer/js/tests/e2e/movie-export.e2e.ts)
kept an unrelated Mol* task running. The extended control verified busy
rejection, settings restoration, sample level 4 and a successful retry.
The Movie check used `MOLSYSVIEWER_MOVIE_NATIVE_ONLY=1`.
The [Studio walkthrough](../molsysviewer/js/tests/e2e/studio-usability.e2e.ts)
cancelled a local PNG and downloaded one image on retry. JSON and MSV
round trips used the correct camera and frame in the primary window,
canvas popup and detached Studio.

The [inventory review for #18](pending_proposals/post_1.0/viewer_mixin_contract_and_caller_resolution.md#december-12-inventory-check)
found 781 public entries and 482 digesters with no missing arguments.
The JSON matched byte for byte before and after the runtime changes.
Correcting the reporting tool then changed only three `caller` fields.
The public paths and argument lists stayed fixed.

**Local scope.** Linux, Python 3.14.10, Node 24.22.3 and Chrome
158.0.8127.88 with SwiftShader. The Python selection passed 266 tests,
followed by all 15 inventory tests including the new regression. Node
passed 505 tests before extraction, 509 after the series change and 511
after the PNG change. TypeScript, Ruff and 468 documentation and guide
checks passed. The runtime Git blob
is `1f8513c93fd7e53fe09dd514a6b77045d8acbc74`. The installed npm input
stayed on Mol* 5.13.1 for [#38 and #39](pending_proposals/qualify_molstar_5_13_1_pre_1_0.md).
The source comparison used tag `v5.13.1` at `a4e9cc79`. The local Mol*
checkout on `master` at `3e4c9b42` supplied no build inputs. The MolSysMT
development checkout had local changes. Installed pair qualification,
hosted CI and visible Qt/GPU observations remain separate.

## 9. Documentation and decision on the next tag

**Development checks complete.** The
[December 12 receipt](development_data.md#december-12-installed-studio-and-documentation-checks)
covers MolSysViewer `a0937942` and MolSysMT `600e76ad4`. Selecting the
producer and authorizing a tag remain separate decisions.

**December 12 source checks.** The [figure checks](../tests/test_tctim_figure_evidence.py)
reopened moved files in a new Python process. The TcTIM interface
recovered 103 contacts and 68 residues and the signed torsion preserved
its gap. A changed observation or mismatched coordinates failed verification.
The [headless resource checks](../tests/test_headless_export_resources.py)
covered HTTP cleanup and a successful PNG after a forced Qt 6.11.2
offscreen timeout. Six tests passed. The read-only package test requires
Python Playwright and was excluded in this environment.

**Installed walkthrough.** The [fresh notebook](../tests/_jupyter_studio_review.py)
opened local 181L with Enter on a dark background. The docked panel ended
at the left edge of the canvas. The [browser](../tests/_jupyter_studio_review.mjs)
visited **Structures → Measurements** and selected the last of 256
points with End and Enter. The independent plot used distances to atom
0 because the TIMs notebook did not retain the historical series. The
native pointer hit, active selection, kernel and annotation all identified
atom 1369 in this run. The check compares identities at the clicked pixel
so other renderers can hit a different atom. The relocated figure recovered
103 contacts and 68 residues. Python distribution metadata and loaded
files were verified in both processes. The manual TIMs review remains open.

**Documentation.** All 15 source page checks passed. The installed pair
regenerated 13 scenes in a temporary tree. Strict Sphinx and all 17
Chromium checks passed under `/release-preview/molsysviewer/`, including
four embedded pages. The downloadable contact timeline matched its source.

**December 14 site review.** [The revised deployment check](development_data.md#december-14-documentation-scene-inventory)
detected a 404 on the troubleshooting page despite a successful strict
build. The corrected site passed all 39 browser cases. Check each of
the 26 placements on 18 pages as well as the 13 direct scenes when
receiving a new runtime.

### Proposed inputs for 0.26.0

**For maintainer review.** Use the corrected MolSysViewer implementation
at [`36765dd9`](https://git.uibcdf.org/MolI/molsysviewer/src/commit/36765dd986234831fd6dafc314937b86d4e991cc)
with the documentation and tests through [`e972ec20`](https://git.uibcdf.org/MolI/molsysviewer/src/commit/e972ec2055296ccde1a671fde9773659ae32f2da).
Use this second commit as the proposed starting point for preparation. The
seven commits through `55aae1d4` kept the entire `molsysviewer/` Git tree
at `db6ad633192b4c4a08fc968c05c0421872c06c09`. The subsequent scene
check changes a browser test inside that directory. The TypeScript
implementation tree remains `b64028da474f87f400a1c1e98e95cf4e24b50c60`.
Keep Mol* 5.13.1. The development wheel version
`0.25.0+37.g36765dd9` identifies the rehearsal only.

Pair it with the [MolSysMT 0.24.0 source](https://git.uibcdf.org/MolI/molsysmt/src/commit/600e76ad4f915fea9cdb9053eda03b170e16df09).
The annotated Forgejo tag resolves to this commit. It supplied the
installed Movie, capture, recovery and documentation checks. Its local
wheel still has development metadata. Keep the declared MolSysMT floor
at 0.23.0 and the signed torsion fallback for this proposal. Neither
0.23.0 nor 0.24.0 contains the later [circular statistics implementation](https://git.uibcdf.org/MolI/molsysmt/src/commit/0a6915c2f495e2d091bfbb634db9af68c4d586fa/molsysmt/structure/get_circular_statistics.py).
Choosing a later provider requires its own installed checks.

### Before a tag

1. Confirm the inputs and delivery scope. Resolve the compatibility
   wording above. Prepare the [0.26.0 metadata](release_and_citation.md#preparing-a-release)
   and runtime in a clean tree. Verify the actual wheel, exporter version
   and runtime digest. Keep the mismatch notice enabled.
2. Regenerate the tracked scenes with that installation. Run the
   [complete site check](../docs/content/developer/documentation/web/build_and_layout.md#qualifying-the-published-scenes)
   and include the reviewed outputs before fixing the final source SHA.
3. Record the full applicable Linux and Python 3.14 checks against that
   SHA and the exact provider, including Python, TypeScript, Node and
   core browser tests. Record manual results separately from hosted CI.
   The [source pair workflow](../.github/workflows/ci-python-314-source-pair.yaml)
   defaults to MolSysMT 0.23.0, so select the provider explicitly.
   Require all three [persistence tests](../tests/test_interactions_scene.py)
   to run and the [browser scenario](#4-implemented--linked-exploration)
   to pass with `--contact-persistence`.
4. Repeat the affected installed checks. Supply the Movie encoder and
   Python Playwright in the disposable environment. Record decoded media,
   six stationary and eight moving captures, the first pre-save popup
   assertion, continuous recovery and 30 cycles on one kernel. Check the
   loaded modules against the wheels. Investigate any regression before
   selecting the tag commit. Keep publication as a separate decision.

[MolSysViewer #353](https://git.uibcdf.org/MolI/molsysviewer/issues/353)
and [MolSysMT #631](https://git.uibcdf.org/MolI/molsysmt/issues/631)
remain open for their shared 1.0 exporter identity and the two actual sites.
Keep the [joint 1.0 distribution checklist](checkpoints.md#candidate-acceptance-checklist)
separate.

## 10. Parallel work and dependencies

The [remote worker investigation](pending_proposals/post_1.0/reproducible_browser_and_render_worker_e2e_evidence.md#next-server-gpu-diagnostic)
under [#22](https://git.uibcdf.org/MolI/molsysviewer/issues/22) needs the
first disconnect, worker lifetime and video decoder events on a common
timeline. The two portable cases and the server GPU case have independent
outcomes. Resume [visible native Qt](what_needs_a_human_2026_08.md) with
an active seat and a verified driver after [Infrastructure #14](https://git.uibcdf.org/MolI/MolI-Infraestructura/issues/14).
Offscreen success covers software rendering only. Follow
[MolI #102](https://git.uibcdf.org/MolI/MolI/issues/102) for the Movie
encoder in the development environment. Remove temporary dependencies and
browser profiles after each disposable run.
