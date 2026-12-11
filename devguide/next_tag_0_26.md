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

## 3. In progress — installed integration with MolSysMT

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

**Next.** Supply the shared pair receipt to the installed Jupyter receiver
in [MolSysMT #696](https://git.uibcdf.org/MolI/molsysmt/pulls/696) with
`--installed-pair-receipt`. Verify the files imported in the actual kernel
before and after recovery. Run both popups, the complete Movie story with decoded outputs,
eight moving captures and 30 recoveries in one kernel. Share the installed
receipt with [MolSysMT #694](https://git.uibcdf.org/MolI/molsysmt/issues/694).
Keep [#27](https://git.uibcdf.org/MolI/molsysviewer/issues/27),
[#356](https://git.uibcdf.org/MolI/molsysviewer/issues/356) and
[#34–36](checkpoints.md#candidate-acceptance-checklist) tied to their actual
candidate requirements. A run on a development pair covers those inputs only.

MolSysMT owns the three remaining experimental Build decisions under
[#695](https://git.uibcdf.org/MolI/molsysmt/issues/695). Keep all three
in review. The local circular calculation is confined to one Studio display.
MolSysMT owns the reusable operation under
[#739](https://git.uibcdf.org/MolI/molsysmt/issues/739). Compare signs,
units, valid counts and cancellation before replacing that display code
when a supported provider offers the operation.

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

## 5–8. Proposed increments for the next source checkpoint

Work in order of scientific value. Each row can land independently once
its example and rejection cases work through Python and the relevant host.

| Order and owner | Deliverable and acceptance |
| --- | --- |
| 5. MolSysViewer with Sabueso and BindingMT · embedding | Turn the [#390](https://git.uibcdf.org/MolI/molsysviewer/issues/390) receipt into a repeatable host example for [#358](https://git.uibcdf.org/MolI/molsysviewer/issues/358). Reopen both original 3PTB files and four 181L inputs after iframe retirement. Require five saved poses, pose_1 at position 4 and frame 0, Enter inspection and 3/2 → 3/0 filtering with inventory unchanged. Preserve host policy and reject late messages from the retired endpoint. Treat [public artifact](https://git.uibcdf.org/MolI/molsysviewer/issues/357) and [2D depiction](https://git.uibcdf.org/MolI/molsysviewer/issues/359) requests separately. |
| 6. MolSysViewer with MolSysMT · trajectory scale | Measure first draw, random seek, revisit, cancellation and peak and retained memory at 104,856 and 314,568 atoms. Prototype bounded frame residency under [#16](https://git.uibcdf.org/MolI/molsysviewer/issues/16). Reject stale responses after replacement, preserve source maps and handle missing boxes and times. Keep protocol v1 until exact reconstruction and the [4× bytes and 3× encoding targets](next_tag_0_25.md#topology-transport-decision) hold. The earlier prototype reached 3.46× and 1.72×. |
| 7. MolSysViewer with OpenCASTp and TopoMT · surfaces and annotations | Reuse the shared 181L scenes for [#20](https://git.uibcdf.org/MolI/molsysviewer/issues/20). Compare solid, wireframe and level surfaces with identical coordinates and camera. Verify picked cavity, lining atoms, units, legend and session identity. Providers own geometry and analysis. Evaluate source-bound labels under [#5](https://git.uibcdf.org/MolI/molsysviewer/issues/5) and homolog comparison under [#10](https://git.uibcdf.org/MolI/molsysviewer/issues/10). |
| 8. MolSysViewer · maintainability | Extract one controller responsibility at a time, starting with measurement series transport and PNG lifecycle. Compare the public inventory, Python message producers, TypeScript consumers, cancellation and stale replies before and after extraction. Evaluate [#18](https://git.uibcdf.org/MolI/molsysviewer/issues/18) against the existing inventory. Keep Mol* 5.13.1 fixed while comparing behavior under [#38 and #39](pending_proposals/qualify_molstar_5_13_1_pre_1_0.md). |

## 9. Documentation and decision on the next tag

Refresh the 13 scenes with the selected runtime and repeat the 17 browser
checks under the nested deployment path for [#353](https://git.uibcdf.org/MolI/molsysviewer/issues/353).
Review the TIMs walkthrough, visible picking, annotations and the relocated
figure with a fresh kernel. Record the exact producer, Python metadata,
runtime hash, browser, provider and any excluded checks. Prepare Linux
and Python 3.14 source evidence first. Keep the [joint 1.0 distribution
checklist](checkpoints.md#candidate-acceptance-checklist) separate.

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
