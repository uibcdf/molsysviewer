---
summary: Qualify the redesigned MolSysMT addon host and molecular-edit reconciliation.
issue: uibcdf/molsysviewer#264
status: partial
opened: 2026-10-22
closed:
verification: measured
area: [addons, editing, api]
guard:
normative:
blocked_by: [uibcdf/molsysviewer#304]
supersedes: []
---

# Receiving the redesigned MolSysMT tools addon

The [December 22 installed preflight](../development_data.md#december-22-installed-add-on-after-the-h5msm-correction)
passes the four atom-map cases, the native edit prefix, ten H5MSM
migrations and the continuous Jupyter case with both popups. The strict
comparison reproduced the original H5MSM failure before the correction
from [MolSysMT #43](https://git.uibcdf.org/MolI/molsysmt/issues/43).
The definitive installed pair still needs candidate receiving.

## Candidate test selection — 2026-11-29

[MolSysViewer #27](https://git.uibcdf.org/MolI/molsysviewer/issues/27) uses the
accepted [D6 families](pre_1_0_robustness_audit_and_action_plan_20261106.md#d--scientific-prerequisites-and-the-complete-approved-task-ledger)
and the owner's [task-family plan](https://git.uibcdf.org/MolI/molsysmt/issues/59).
The source rehearsal uses MolSysViewer `f296d0a56eb39b8eff4a94f86de4adf15ef485cf`
and a frozen copy of MolSysMT `a8bf1f17a94032216e7dcd9b924b2fdba6892375`,
with the already received ABI3 module. The nine current Studio panels route
their task groups exactly once. The full selected provider set passes **243**
cases with zero skips. The separate Viewer host set passes **85** cases with
one legacy-entry-point skip. Origin checks before and after pytest verify
the add-on, package and ABI3 inputs in the provider set.

The first fixture-only copy omitted transitive fixtures under `tests/build`
and `tests/native`. Use the full owner `tests/` tree. When the editable
MolSysMT checkout moved to a development branch, the fixed-source run
replaced that attempt as evidence for `main`. The working branch was
preserved. The installed-artifact import guard rejects the fixed-source
overlay. Rehearsal logs, JUnit, origin hashes and raw inventory are retained
under `.pytest_cache/addon27-preflight.yTIKrvp0/`.

### Expert facade inventory

The owner collector identifies **253 exposed of 260 implemented** paths in
its reviewed scopes. Two further native paths are unconditional MD stubs
and have an explicit exclusion. [MolSysMT #693](https://git.uibcdf.org/MolI/molsysmt/issues/693)
tracks the H5MSM column reader. The six remaining implemented paths concern
Build and PBC and now have [MolSysMT #695](https://git.uibcdf.org/MolI/molsysmt/issues/695).
They require an owner disposition and parity evidence. The exposure inventory
and the accepted graphical families keep their own completion criteria.

### Headless receiving from a clean installation

Use a clean receiving environment for an applicable cell of the agreed
16-cell pair. Install the same two exact archives with the test and engine
prerequisites from the owner's maintained test environment, including
Pytest Receptor, OpenMM, PDBFixer and RDKit. Verify the package URLs,
versions, builds and SHA-256 records after solving and retain the receiving
environment's explicit package list. Use absolute paths for the candidate
interpreter and the two checked-out producer revisions. Run from a neutral
directory with a private evidence destination. Reuse the host's
installed-mode checks and the owner's test fixtures in separate processes.

| Scope | Test selection |
| --- | --- |
| Viewer host | `test_addons.py`, `test_addon_panel_endpoints.py`, `test_addon_factory_failures.py`, `test_managed_system_edits.py`, `test_session_h5msm_migration.py` under the Viewer's `tests/`. Use `devtools/qualify_installed_interactions.py --tests` with the exact distribution versions and a JUnit destination. |
| Provider routing, edit recovery and independent results | `test_module_panels.py`, `test_continuous_session.py`, and `test_system_panel.py` nodes `test_stale_review_rejects_before_science`, `test_projection_failure_exposes_completed_science_and_core_retry_only`, and `test_independent_result_tasks_preserve_source_and_order`. |
| D6.1–D6.3 · rotation, references, cells | `test_geometry_panel.py::test_rotation_centers_selection_order_units_and_independent_ownership`, `test_geometry_panel.py::test_principal_axis_panel_matches_independent_tensor_invariants`, `test_external_reference_panel.py::test_external_reference_matches_analytic_pose_and_preserves_both_systems`, `test_periodic_panel.py::test_gui_general_wrapping_uses_the_stored_row_basis`, and `test_periodic_panel.py::test_gui_general_unwrap_uses_each_previous_selected_cell`. |
| D6.4–D6.6 · preparation, construction, refinement | `test_chemistry_repair_panel.py::test_explicit_native_output_source_preservation_and_bounded_provenance`, `test_construction_panel.py::test_water_cell_starts_empty_with_explicit_typed_cell`, `test_construction_panel.py::test_ion_counts_native_seed_and_full_report_survive_in_result`, and `test_minimization_panel.py::test_independent_minimum_matches_direct_openmm_and_preserves_source`. |
| D6.7–D6.8 · observables and reports | `test_analysis_panel.py::test_native_distances_extrema_order_and_units_against_coordinate_oracle`, `test_contacts_panel.py::test_contact_maps_match_coordinates_retain_boolean_axes_and_units`, and `test_property_analysis_panel.py::test_native_reports_keep_source_axes_and_original_system`. |
| D6.9–D6.10 · interactions, mechanics, visual adoption | `test_interaction_analysis_panel.py::test_nine_native_detectors_keep_sparse_axes_units_and_independent_result`, `test_physical_model_panel.py::test_every_mechanical_report_retains_separate_inspection_and_source_structure`, `test_analysis_visual_adoption.py::test_quantity_colors_use_exact_destination_order_units_and_one_core_undo`, and `test_analysis_panel.py::test_deliberate_structure_plot_uses_core_axis_ownership_and_survives_clear`. |

For the provider slice, populate a private fixture directory with
`git archive "$MSM_SHA" tests` from the MolSysMT producer. Insert only that
directory into the isolated Python process's search path. Pass its absolute
nodes under `tests/molsysviewer_molsysmt` to pytest with
`--receptor=llm --import-mode=importlib`, the exact owner's pytest config and
`--confcutdir` set to that test directory. Reuse
`qualify_installed_interactions.verify_imports` before and after pytest for
the two distribution versions and require the add-on and native module to
resolve to the same installed prefix. Record their origins and hashes along
with JUnit. Keep the [four atom-map cases](../checkpoints.md#receiving-the-remaining-pre-10-milestone-issues)
in the same installed receiving. The accepted headless selection exercises
real outcomes across families; the broader family gates retain their scope.

### Actual Jupyter and popup receiving

The owner suite already supplies `test_actual_continuous_scientific_session_and_recovery`
and `test_actual_jupyter_prolonged_memory_campaign` in
`tests/molsysviewer_molsysmt/jupyter_receiving_guard.py`. The continuous case
receives the scientific workflow and both popups. The prolonged case receives
the installed host and same-kernel lifecycle scope shared with
[MolSysViewer #36](https://git.uibcdf.org/MolI/molsysviewer/issues/36).
Run the applicable checks once on the exact installed pair and retain
inner-kernel import and runtime evidence.

The owner merged [MolSysMT PR #696](https://git.uibcdf.org/MolI/molsysmt/pulls/696)
in `61c30c92`. The source launcher keeps its explicit checkout import
assertions. For the installed route, pass the exact Conda matrix receipt
via `--installed-pair-receipt` to `system_panel_jupyter.py`. Run
`continuous-session` and `prolonged-session` with the selected installed
prefix. Keep the kernel import evidence at startup and through recovery.
The focused and full source evidence and earlier wheel receiving retain
their original identities. Actual Jupyter acceptance of the exact Conda
pair remains under MolSysMT #694.
[Admission review](../pre_1_0_expansion_work_plan.md#candidate-scope-and-qualification)

### Installed Linux wheel preflight on 4 December 2026

On Linux x86-64 and CPython 3.14.10, 100 host checks passed for add-on
loading, panel endpoints, H5MSM recovery, widget dimensions and shape
styles. The retired add-on entry point was skipped because it was absent.
The four canonical atom-map checks and the nonconsecutive pentalanine
session recovery test also passed using the test sources from MolSysMT
`600e76ad4`. The application, add-on and native provider modules resolved
to the same installed prefix and matched their wheel members by SHA-256.

The local MolSysViewer wheel `0.25.0+3.g2a85400f` has SHA-256
`b100dbd743a308138b9108457b6ea4d6bb648757011a820db3497521805665f4`.
The MolSysMT review wheel `0.23.0+1123.g3b9ecaf4a` has SHA-256
`d84e3c050cc1f313937c3d63b926cf62eac17ef736025fae068d3a2abb0d30bb`.
The environment inherited support dependencies from `MolI_dev@3.14`.
JUnit and import provenance are in the shared receipt directory
`qualification/0.25/evidence/rehearsal-0.25/qualification/issue-27-356-installed/`.
[Shared development data inventory](../development_data.md#validation-evidence)

[MolSysViewer #356](https://git.uibcdf.org/MolI/molsysviewer/issues/356)
retains the exact final-pair atom-map check.
[MolSysViewer #27](https://git.uibcdf.org/MolI/molsysviewer/issues/27)
also retains the continuous Jupyter and same-kernel lifetime checks on
the final installed pair, using the receiver from
[MolSysMT PR #696](https://git.uibcdf.org/MolI/molsysmt/pulls/696).

### Exact development wheels in JupyterLab

**December 11.** The [new installed pair](../development_data.md#december-11-installed-jupyter-and-documentation-checks)
uses MolSysViewer `61f37ee0` with MolSysMT `600e76ad4` and the same
receiver from PR #696. The seven scientific controls and all 30 same-kernel
recoveries passed. The continuous session verified 1,091 modules on entry
and 2,493 after recovery. The prolonged run verified 1,823 modules at
each recovery. [Browser and Python retention](../pending_bugs/recovered_canvas_initial_structure_observation.md#december-11-installed-development-pair)
remains under review.

**Earlier pair.**
The local Linux x86-64 and CPython 3.14.10 pair used MolSysViewer
`2a85400f59aeff6d03586a5aa064d91b5709c5c9` and MolSysMT
`600e76ad4f915fea9cdb9053eda03b170e16df09`. The [development data
manifest](../development_data.sha256) records the MolSysViewer wheel.
The MolSysMT wheel has SHA-256
`04ba05b4182d1e94125e7196df0dfd1adf1c30a5f41bebb18423bc9d26ac3e6d`.
The receiver is [MolSysMT PR #696](https://git.uibcdf.org/MolI/molsysmt/pulls/696)
at `45b0a46f3a8e6ba4c241d94c1d32cf507bbac8bc`.

All four atom-map cases passed with both wheels installed. The continuous
JupyterLab and Chromium test passed all seven checks in 119.68 seconds,
including both popups and recovery in the original kernel. The receiver
verified 1,091 loaded modules at startup and 2,493 after recovery. The first
launch identified missing JupyterLab frontend registrations in the test
environment. The successful launch used the anywidget and Jupyter Widgets
manager assets from `MolI_dev@3.14`, with the same wheels and deadlines.

The prolonged test passed 30 cycles and 30 same-kernel recoveries in
2,064.69 seconds. The kernel verified up to 1,823 loaded modules against the
wheel bytes. Chromium reported zero JavaScript errors and the cgroup rejected
zero tasks. The unit peaked at 2.4 GiB with zero swap. The shared validation
directory `qualification/0.25/evidence/installed-600e76ad4-2a85400f/` holds
the paired hashes, JUnit reports and kernel receipts. These results qualify
the development wheel pair. See the
[shared development data inventory](../development_data.md#validation-evidence).
The final installed-pair checks
remain tracked under [#27](https://git.uibcdf.org/MolI/molsysviewer/issues/27)
and [#356](https://git.uibcdf.org/MolI/molsysviewer/issues/356).

## Empty workspace and popups after the H5MSM import fix

**2026-11-29.** [MolSysMT #691](https://git.uibcdf.org/MolI/molsysmt/issues/691)
closed on `5e1e6e450bdaf1218b8b92a7a118b55d43e05c6c`. In separate
fresh Python processes, the previous `58d663af` still raises the
`DIGEST_OPTIONS` import error, and the corrected source exposes
`msm.h5msm.read_layers` before loading `molsysmt.native`. All ten named-column
tests pass, including the two import orders and the on-disk round trips
with nonconsecutive repeated structure indices and units.

On MolSysViewer `77cd77123df159ad886b30c9e616280a9f0c5214` and the corrected
MolSysMT source, `npm run test:e2e:panel-popup-welcome` passes in Chrome
158.0.8127.36 with Mol* 5.13.1. The empty primary canvas and its popup show
Quick Start. Studio opens on the empty canvas and keeps molecular
calculation disabled. The detached Studio/Add-ons panel has no welcome
overlay, and the header correctly follows replayed modes. Render, Clear and
remount work in the workspace while preserving the caller's independent
shape, and loading dialanine updates both canvases. The same pair passes
the four provider atom-map cases, including signature, digestion,
absent/generated indices and native errors.

The Python worker that served Chromium reports source imports from both
detached checkouts, including the corrected H5MSM and argument-registry
modules. The bundled Viewer runtime has SHA-256
`ca4f26ee7a4b3b18ba3a1a5726842184a989eff5ae3bed406d946d6df0cd4647`. The
reused ABI3 extension and its build inputs match the earlier receiving
below. The browser run used two logical CPUs, a 3 GiB cap and no scope swap.
The scope peaked at 1.20 GiB. Logs and origin evidence are in
`.pytest_cache/receive-691-20261129.frv9M2C2/checks/`; the browser log's
SHA-256 is `1318332450aa05b62cf14727e7d2ccfb0fd01994b147bc491c82e0eecef5faa9`.
[MolSysViewer #27](https://git.uibcdf.org/MolI/molsysviewer/issues/27) and
[#356](https://git.uibcdf.org/MolI/molsysviewer/issues/356) retain the
installed-pair and applicable host checks. The continuous actual JupyterLab
session below retains its earlier source identities.

## Managed edits and atom maps on Forgejo main — 2026-11-29

The earlier scoped receiving for [MolSysViewer #27](https://git.uibcdf.org/MolI/molsysviewer/issues/27)
and [#356](https://git.uibcdf.org/MolI/molsysviewer/issues/356) uses clean,
detached MolSysViewer `0bcf315db698b5d3bfe704d56ab60efeceb5d032` and
MolSysMT `33a454e00068f5c4770b8f0bb2ffafe0c969c35f`. The test processes
confirmed the origins and hashes of the two packages and the provider-owned
`molsysviewer_molsysmt` package. Entry-point metadata comes from the
`MolI_dev@3.14` development environment and matches the provider declaration.
The reused ABI3 extension has SHA-256
`4ffb82e4250a1862fff17dbe7725fb8f0770d613ffef2648370389a66983d345`.
The Rust tree `298cdaead60a5710551d575cb0e30eb04317b319`, toolchain file
and build metadata are byte-identical to MolSysMT `853e97600`, where that
extension was built and received.

| Selection | Result |
| --- | --- |
| Four targeted cases in the provider's `test_map_and_file_tools.py` | 4 pass. The canonical `element.atom` route works before loading a system, preserves generated and absent positions, leaves the input maps unchanged and retains native errors. |
| MolSysViewer edits, composition, source records, H5MSM sessions, Interactions and add-on lifecycle | 281 pass. The retired-entry-point case skips because the legacy add-on is absent. |
| MolSysMT add-on maps, file operations, composition, bond edits, independent results, element utilities, continuous-session prefix and System panel | 382 pass, including the four map cases above. The first collection attempt found the other repository's top-level `tests` package. Running the provider selection with its own pytest configuration and test import root corrected collection without changing either checkout. |

JUnit and origin evidence is retained locally in the `checks/` directory
under `.pytest_cache/receive-27-356-20261129.VrtLDGfU/`. The headless runs
were sequential with one thread per numerical backend and a 3 GiB memory
limit with no scope swap.

The original continuous JupyterLab scenario confirmed composition, removal
with review and cancellation, independent preparation and scientific queries.
At the fifth step, the external canvas opened with Add-ons visible under a
header marking Studio active. The Studio selection was a noninteractive
current label, and the Interactions control was present in a hidden body.
The failure occurred before detaching Studio or recovering the session.
The initial kernel observation identifies MolSysViewer and MolSysMT, with the
provider add-on and native extension still unloaded at that observation.

The shared header was rebuilt before workspace replay applied its panel
mode. The controller now updates the header when it records each panel-mode
transition. The new assertion in
`molsysviewer/js/tests/e2e/panel-popup-welcome.e2e.ts` reproduces the mismatched
header on the original controller. It checks the active Add-ons marker and
the return to Studio through the header control.

With the controller correction, JupyterLab and Chrome 158 pass all seven
continuous-session steps and record nine scientific checkpoints. Both popups
inspect the named interactions. Reopening the session preserves the scene
and named analysis, and subsequent coordinate editing invalidates the
affected coverage while preserving evaluated structure zero. The kernel
observer matches all four expected module paths and hashes after editing
and again after recovery. The browser reports zero uncaught errors.
The outcome JSON has SHA-256
`1ea163bf23b3c58f99d4b2a9a046ff84e598715e5566772900648fb4930d4e9a`.
The corrected Jupyter run used two logical CPUs and peaked at 2.38 GiB
with no swap. On the original run, the requested systemd CPU affinity did
not take effect, so the processes were pinned explicitly during the run.

TypeScript and 498 JavaScript tests pass. The Chromium replay assertion passes
with the corrected controller. The covering suite with MolSysMT `33a454e00`
then stops before the empty-view popup opens. Its readiness snapshot fails
while resolving `molsysmt.h5msm.read_layers`, leaving the canvas controls
hidden. The public H5MSM-first import also fails in a fresh process without
MolSysViewer on `33a454e00` and `58d663af`. Native-first and the earlier
provider `853e97600` pass the corresponding controls.
[MolSysMT #691](https://git.uibcdf.org/MolI/molsysmt/issues/691) tracked the
import cycle. The complete popup suite passes with MolSysMT `853e97600` and
the corrected runtime, including the empty canvas, shape ownership and both
popup lifecycles. The bundle used for this Chromium run matches the committed
artifact, SHA-256
`ca4f26ee7a4b3b18ba3a1a5726842184a989eff5ae3bed406d946d6df0cd4647`.
The [later run](#empty-workspace-and-popups-after-the-h5msm-import-fix)
receives the provider correction.

Carry the [installed atom-map check](../checkpoints.md#receiving-the-remaining-pre-10-milestone-issues)
into the coordinated 1.0 qualification. The broader #27 acceptance also
retains candidate host and installed-package checks.

## Public post-integration receiving — 2026-11-09

The current pair is public MolSysMT `efbe67e1c6042078144bce1db24aa80bb565dbd2`
and Viewer `ce9163dff8d82b870e6ef599ef57f7416f596a5b`. PR #543 is already merged;
the owner also delivered and closed #665. Keep the superseded local wrapper
proposal separate. Four newly exposed expert tools and explicit H5MSM writer
options pass 132 current directed controls. Actual Jupyter passes four scenarios
and 35 checks covering native Analysis, reviewed removal, independent result
views, diagnostics and both popup types. The complete current-addon collection
plus required preflights passes 5,603 cases with zero omissions and fixed inputs;
35 inherited native examples pass. The
[current receipt](../molsysmt_public_pair_receiving_20261109.json) additionally
receives D1 through 59 native/facade controls and seven actual-Jupyter rotation
checks. PR #668 changes only the six controlled-source pin files; 160 post-change
route controls pass, with owner review and hosted acceptance pending. These
automated Linux source results are not installed-package,
hosted-matrix or postponed human acceptance.

Closed owner #602 and #605–#608 no longer represent undelivered external
dependencies. Their current consumer acceptance remains explicit in the
[active action ledger](pre_1_0_robustness_audit_and_action_plan_20261106.md),
along with C's remaining host/qualification exits and every accepted task family.
Owner #666 / uibcdf/pyunitwizard#143 retain the unresolved physical/numerical
contact-cutoff contract; no downstream widening or graphical acceptance follows
from expert exposure. Earlier receipts below keep their original source scopes.

## Full collection recovery and conformation prerequisite — 2026-11-06

The [full collection receipt](../molsysmt_reference_full_recovery_20261106.json)
retains 4,966 passes/eight strict-namespace failures on af8eabcd8 with all 5,288
inputs/heads/statuses unchanged. Published PR correction 8ab2f5474 adds only
assess_protonation to the expected set; 63 affected and 36 preflight cases pass.
This is not one green complete run. Isolated new conformation tasks are not
published: actual Jupyter reaches plotted/navigation/popup observations but
the final Python index assertion identifies [#314](../archive/trajectory_plot_seek_skips_python_authority.md).
Keep that core repair and complete receiving required; do not remove the tasks
or weaken their scientific/session acceptance. Human/publication remain paused.

## Expert reference/protonation receiving — 2026-11-06

PR #543 publishes `af8eabcd8`, including owner main `40bb54d05`. The expert
facade receives exact atom-name correspondence, explicit CCD references and the
native protonation assessment object. Managed in-place reconciliation consumes
one public decision and its positional maps under the host edit lock; independent
defaults, sparse analyses, no-ops and synchronization-only recovery are retained.
The [reference receipt](../molsysmt_reference_receiving_20261106.json) separates
333 affected/preflight, 99 native controls, 67 final protonation and two deposited
composition passes from the 117-case merged-owner receiving. Guide/help and
course-preservation checks pass. Source exposure is 246/248, omitting only native
MD stubs; this does not close mode/scientific/GUI qualification. Complete frozen
addon/hosted/installed gates, owner acceptance and every remaining approved task
family remain required. Human acceptance and publications remain postponed.

## Expert force reader and complete reconciled baseline — 2026-11-06

PR #543 publishes `38147a9f8`, adding the explicit native #572 force reader.
The [force receipt](../molsysmt_force_receiving_20261106.json) retains 149
mechanical and 175 native/affected/preflight passes, one guide block and six
help doctests. Complete-model selection, explicit structure order/repetition,
empty axes, force quantities, pending reads and replacement/close lifetime
preserve scientific domains, saved analyses, scene and history. Independent
CPU/Reference, central energy-gradient and selected Reference PME checks do
not imply arbitrary-model/GPU or graphical force-arrow qualification.

Its clean `2bb52b77c` parent now passes the complete 4,827-case addon collection,
with 5,001 unchanged selected inputs and both source heads. This receives the
reconciled Analysis baseline, not the later force head. The next three native
API admissions and all remaining GUI/scientific-session families stay required.
Latest-source full/hosted, owner/installed and postponed human acceptance remain
separate; publications stay paused.

## Analysis and scientific-session receiving — 2026-11-06

Published contribution `2bb52b77c` reconciles owner main `882b65b9c` and
retains explicit Analysis row selection/focus/live core Measures. Its frozen
pre-merge contribution `fa119ac12` passes 4,821 complete addon cases without
failures/skips and with 4,957 unchanged selected inputs. The newer merged
owner source separately passes 121 Analysis/preflight cases and 12 actual
TcTIM/three-structure Jupyter steps through both popups. Its complete 4,827-case integrated parent gate subsequently passes as recorded
above; latest-source hosted/owner/installed gates remain separate. Counts
from different scopes are not combined. The
[row-adoption receipt](../molsysmt_analysis_scene_receiving_20261106.json)
keeps independent numerical/actual geometry checks, plain-Jupyter diagnostic
controls and all qualification limits. Source exposure is 242/248; four new
native capabilities need bound receiving and two MD entries remain stubs.


Viewer #308–#313 repair measurement boundaries needed by Analysis row
actions. Published `239c8dd7` passes complete local Python and all 44 core
browser suites, plus hosted E2E and all four Linux Python cells. MacOS and the
remaining source-pair/owner/installed gates are separate pending work.
[Independent and actual-browser receiving](../measurement_geometry_receiving_20261106.json)
keeps that source correction distinct from the existing addon/hosted pins;
Analysis scene adoption is now implemented and source-received above; no approved
task family is removed.

Complete implemented-task actual-Jupyter receiving on clean b18d5d823 / Viewer
737f9bc3 now passes 11 scenarios and 76 steps in 671.62 s, with all selected
inputs unchanged. The receipt retains actual code identities, initial-cell
timings and plain-Jupyter debugger-error classification; #615 remains open.
The current five controlled routes use the published Viewer #307 fix. Hosted,
owner, remaining-family, installed and postponed human gates remain separate.


PR #543 publishes Analysis runtime 8f8c442e with four native distance-family
tasks and bounded pages. The [receipt](../molsysmt_analysis_receiving_20261106.json)
records the complete clean 4,775-case addon gate (no skips, 1094.35 s), 4,209
unchanged inputs, original host identities and warnings. That full run precedes
the later Viewer #307 correction and two new session guards. Scoped Analysis
Jupyter receiving passes seven real Mol*/popup steps; the combined earlier
three-case attempt retains two passes and an unrelated first-canvas timeout.
MolSysMT #614 proposes the shared header/helper correction; #615 retains the
unexplained initialization observation and diagnostic trace requirements.

Viewer #307 fixes numeric region metadata during state/session recovery, with
31 focused and 102 broader passes. Two headless molecular-session guards use
actual TcTIM and a real three-conformation ensemble: exact retained and edited
coordinates, independent numerical controls, full chemical/structural values,
H5MSM and independent scene recovery, nonempty native H-bond observations and
coverage/occurrence identity. Eighty-seven affected addon/preflight cases pass;
final session assertions pass separately. These are expert/source acceptance,
not full GUI, installed or human qualification.

Native MolSysMT #616 owns a reproduced continuation limitation: canonical H5MSM
component string storage makes compatible source append fail, while a fresh-
native control succeeds. Scientific-value comparisons allow the format's stated
nullable string representation only; they do not bypass that append guard.
#613 separately tracks native concurrent configuration leakage. No scientific
algorithm, hidden preparation, expert default or generic result-store change is
introduced. Remaining families and complete GUI session receiving stay required;
owner/latest hosted/installed and postponed human gates remain separate.

## Explicit Chemistry preparation receiving — 2026-11-06

MolSysMT PR #543 now publishes 4f1710c5e66f7c9d5e9065fc82a7bd602824e611 on native
ed09f6453 and controlled Viewer 177e19a8. Chemistry creates independent heavy-atom
and hydrogen completion results through unchanged expert/native build tools.
Whole-group/all-structure heavy completion and template-pH versus prepared-state
RDKit H generation retain explicit prerequisites, attribute policies and native
diagnostics. No implicit extraction, molecular preparation or readiness claim
is added to inspection actions.

Use in this view copies the reviewed candidate and uses #306 to condition scene-
reset replacement on original source identity/revision. Back and stale managed
source/candidate requests preserve current work. Unpresented results and tokens
expire on unmount; presented result Views remain independent. External raw edits
remain unobserved. Local receiving passes 250 affected task/preflight cases,
then 69 final affected cases after explicit token-lifetime refinement. Actual
TcTIM/Jupyter plus pending-reader recovery passes two scenarios/14 steps in
192.66 s: 3,983 source atoms remain unchanged through Back, a separate 7,868-atom
result exposes B-factor/occupancy losses and explicit adoption is inspected in
both popup hosts. Owner documentation and source receipts retain the details.

The earlier 699fc69be complete addon gate passes 4,699 cases; its smoke
42215709274 passes both tiers with optional skips retained. Neither qualifies
the new preparation head. Complete-source matrix 42215709260 has four Linux
failures and four macOS jobs queued. Existing uibcdf/molsysmt#594–#598 and the
new native fidelity/preflight follow-up uibcdf/molsysmt#612 retain the causes;
no native workaround or weakened test is added. Owner/latest hosted/installed
and postponed human qualification remain pending. Further Geometry, Chemistry
assignments/construction, Analysis and the full save/recover session remain
required; both 1.0 publications stay paused.

## Chemistry inspection receiving — 2026-11-06

The [pending-reader follow-up](../molsysmt_pending_reader_receiving_20261106.json)
now adds the interactive recovery sheet and fixes editing-stage refresh
lifecycle without changing the native methods. Eight synchronized scenarios
pass; the new three-host pending case passes after its driver navigation
correction. Keep those scopes and the original failed full attempt separate.

The packaging follow-up 9739f8dee adds exactly the two reviewed Chemistry
modules to the explicit distribution inventory. Smoke run 42208445163 on
408195fe8 failed before science (35 preflight passes, one missing-inventory
failure); all 36 exact preflight cases now pass locally. Scientific/GUI inputs
remain those of 408195fe8; hosted recovery is pending. The original failure
and source-qualified results are retained separately.

Owner PR #543 publishes `9739f8dee1f8c71ae4e0043a19eb67acab8939ad`, with two
explicit-state native chemical-readiness/hydrogen reports. The
[receipt](../molsysmt_chemistry_receiving_20261106.json) retains 42 focused cases,
363 native/panel controls, 65 route/reporting/course guards and eight actual
Jupyter/Mol*/popup scenarios (55 steps). Unknown counts, native coverage,
connectivity scope, explicit units and unassessed checks stay distinct. One
private mounted report supplies bounded 50-row pages; no preparation, molecular
edit, scene adoption or generic H5MSM store follows. Original course code,
outputs, IDs and metadata remain unchanged.

Controlled host 63e79096 adds incoming declared reader transport under Viewer
#304. The two requests rejected by the old guard now pass; source/scene indices
remain separated during pending synchronization. The interactive recovery follow-up now provides source and actual
Jupyter/both-popup pointer/keyboard receiving; #304 remains partial on
hosted/owner qualification. All five
owner source routes pin the published host; public package floors and installed
compatibility are unchanged. Owner/latest-hosted/full-new-source, postponed
human and installed gates remain pending. The earlier clean periodic source
passed all 4,657 addon cases; that result does not qualify the new Chemistry
source. Preparation/construction, Analysis and full-session persistence remain
required work.

## Periodic coordinate receiving — 2026-11-06

PR #543 publishes `dd34c371cbe78ba2ddd884266c0915d0783fb831`, adding reviewed
Wrap coordinates and Unwrap trajectory through public native operations and
the existing current-edit/independent-result adapters. Explicit reference points,
units, component/atomwise grouping, selected structure order, coverage and fixed
boxes retain their native semantics. The [receipt](../molsysmt_periodic_receiving_20261106.json)
records 58 periodic panel cases within 356 affected System/Geometry/PBC cases,
63 route/reporting controls and seven actual Jupyter/Mol*/popup scenarios
(48 steps). A title receiving race, uibcdf/molsysmt#609, is corrected by waiting
for actual presentation acknowledgement, retaining exact titles and deadlines.

Periodic readiness remains partial: native uibcdf/molsysmt#605/#606/#607/#608
cover invalid cell factories, changing-cell temporal classification, rotated
box orientation and near-zero origin unit dependence. The addon implements no
scientific repair. Temporary lower-triangular/fixed-temporal-cell admission has
a 2026-11-13-or-owner-fix review/removal checkpoint; #608 remains an unrepaired
qualification blocker. General periodic support and the cell editor remain
required. The clean published periodic source completed all 4,657 addon cases
without skips in 1072.21 s; this does not qualify subsequent Chemistry changes.
Owner integration,
exact-head hosted, postponed human and installed gates remain pending.

## Superposition receiving — 2026-11-06

PR #543 publishes `de8cc8605bc23a0f86c5f7e3a02294142ef944be`, adding reviewed
native unweighted Kabsch fitting with explicit moving/fitting populations,
same-system reference structure and declared positional correspondence. The
[receipt](../molsysmt_fit_receiving_20261106.json) records 315 native/panel and
63 route controls; six actual Jupyter scenarios plus final caption/independent
saved-choice checks pass. Mol* positions and native trajectories match an
independent SVD oracle. The prior clean Center source completed all 4,568 cases;
its result is not a full gate on the new slice. Sequence/reference/orientation,
periodic/cell, Chemistry/Analysis and whole-session persistence remain work.
Owner integration, exact-head CI, postponed human and installed gates stay open.

## Whole-session milestone and Center receiving — 2026-11-06

The accepted objective covers System, Geometry, Chemistry, Analysis and a real
1TCD/ensemble workflow through save/readback; the [milestone ledger](../molsysmt_tools_addon_plan.md#accepted-product-milestone--2026-11-06)
keeps the full scope and separate acceptance states. PR #543 publishes Center
at `55cb9f58f5fe84e1bfd506871f5bbc8ed8fa85c7`, preserving native ed09f6453 and
Viewer runtime 49dba88a. The [Center receipt](../molsysmt_center_receiving_20261106.json)
records 114 panel cases, 172 native/route cases and all five actual Jupyter
scenarios (32 steps), with overlapping scopes and original failures retained.
Shared rejected-operation diagnostics (#603) now survive automatic refresh;
Rotate requests its native constructor in #602. The full addon collection and
new-head hosted CI are in progress, not complete. Owner integration, remaining
task families, postponed human review and installed qualification remain pending.

## Actual Jupyter and native repair receiving — 2026-11-05

PR #543 `1c88e785b` receives native `e614ba367` with Viewer `36ab93b7`.
The [receipt](../molsysmt_jupyter_final_receiving_20261105.json) distinguishes
4,485 earlier complete addon passes from the new native/consumer scopes and
actual-Jupyter guard. Viewer #300 is closed; owner #590/#591 fixes remain
proposed for integration. The generated-index conflict is resolved; no native
algorithm or incoming course executable content is changed by the contribution.
Human Jupyter/visible Qt review is explicitly postponed, with exact-head CI,
owner acceptance, remaining graphical tasks and installed qualification pending.

## Execution-platform receiving and shared warning — 2026-11-05

PR #543 e3d5d21a5 receives native 50854766d (#559). The
[receipt](../molsysmt_platform_receiving_20261105.json) records 4,512 addon
passes, 481 native/tool checks, CPU/Reference references and real browser
receiving. Original failures and earlier snapshots retain their inputs.
The #587 tool fix and accepted local inventory-completeness instruction are
proposed with 64 reporting guards; shared notices are delivered to
uibcdf/molsyssuite#171 and uibcdf/moli#85, without claiming canonical adoption.
Native #583/#584, owner review, exact-head CI, remaining tasks, live hosts and
installed qualification stay pending. Both 1.0 publications remain paused.

## Native model/ion source received — 2026-11-05

PR #543 `8725a460c` receives native 8c2661293 and resolves its document conflicts.
The [receipt](../molsysmt_native_model_ion_receiving_20261105.json) records the
242/245 functional inventory, independent ion replacement and new solvation
flags, native model/constraint/resource repairs and original failures. The
complete source gate passes 4,506 cases; 362 native and 321 Viewer checks pass
separately. Real Mol*/ESM/Python System-panel receiving passes without a host
runtime change. Native #583/#584 are reported, without consumer workarounds.
Owner review/queued CI, #582/#572/#576, live hosts, remaining tasks and installed
qualification remain pending. Both 1.0 publications stay paused.

## First graphical System task received — 2026-11-05

The [source receipt](../molsysmt_system_panel_receiving_20261105.json) covers
native selection/review/removal, actual Mol*/ESM/Python actions and generic
host #297/#298 corrections in ecf4635e. Only System / Remove atoms is registered;
other tasks remain proposed. The complete addon gate passes 4,470 cases;
321 host/reporting controls, 86 owner documentation controls and 12 route checks
pass in their distinct scopes. Expert signatures/defaults and native algorithms
are unchanged. Drafts survive navigation; executable tokens do not. The existing
canvas Update view action recovers projection without repeating science.

Owner review, exact-head CI, live Jupyter/visible Qt/popups, newer native source
receiving and clean installed qualification remain pending. Both 1.0 publications
remain paused. Historical design-only and earlier source receipts below retain
their original scope.

## Combined metadata and export-name projection received — 2026-11-04

[MolSysMT PR #543](https://github.com/uibcdf/molsysmt/pull/543) publishes
`d257b67893c9f673f315462a1308d4ee7df44723`, retaining owner `8b6e6d10e` and both
integrated metadata contributions. Source inventory is 216/244: element 57/57,
build 15/30, supported 4/4 and attribute 7/7. Fifteen build and six mechanics
paths, aliases/bridge decisions, GUI and installed qualification remain.

`build.project_atom_names` is primary-bound independent export-label projection,
with a required naming constraint, full axes/IDs and composable identity maps.
It does not write a file, infer chemistry, recertify assignments, adopt results
or synchronize pending edits. Native protected geometry can remain shared until
a public edit detaches it; mutable domains retain native ownership.

Frozen contribution `953ef4633` passes all 3,618 addon cases with zero failures,
errors or skips. The subsequent owner merge changes only four native docstrings
in executable source; AST equivalence and a 1,081-case follow-up retain their
separate proof. Six guide blocks and sixteen new native examples execute;
246 docstrings, 156 course notebooks, dependency checks and Ruff pass.
Module 06 changes only its documented prose cell. No scientific algorithm,
reference table, Rust input or backend correction is authored here.

The [receipt](../molsysmt_name_projection_receiving_20261104.json) retains
original matrix 41753549618 as failed, with all eight original ZIP digests and
JUnit identities. Native #552 repairs its two obsolete test expectations in
received source; it does not qualify an old failed run. Native #548/#550 are
received too; #549/#554 remain explicit without facade repairs. New PR-head CI,
owner review/integration and package qualification remain separate. #264 stays
partial. No Viewer runtime, dependency floor, package, candidate or publication
change is introduced by this receiving increment.

## Detached preparation and native label-repair receiving — 2026-11-03

[MolSysMT PR #543](https://github.com/uibcdf/molsysmt/pull/543) publishes
`3889ad75ab8def7ad20ac5dcee1fe7bd28bc9466` after receiving native `333d0808c` through merge
`e05cc9185`. Canonical XLE/J and XAA/X, protected peptide-end cap classification
and the coordinated native consumer/resources are received. The identical #546
docstring fix/guard is now integrated and closed by the owner. Ancestor Pandas,
H5MSM structure-index and runtime API-floor repairs retain their own ownership;
all producer input hashes and the unchanged Rust backend agree. No native
algorithm/data change is authored in the facade.

Three build methods bind the current primary through the serialized reader:
infer_covalent_bonds, assign_autodock_atom_types and assign_partial_charges.
They return native independent systems/reports without adoption or scene/history/
pending synchronization. Required methods/schemes, states, structures, providers,
units and provenance remain explicit. Inference invalidates only output analyses;
mechanical assignments preserve snapshots and experimental storage. No implicit
chemistry, full-parameterization or out-of-core claim is added. H5MSM 0.5 rejects
MolecularMechanics persistence.

Complete addon receiving passes 3,368 without failures/errors/skips, including
44 new cases. Native repairs/preparation/API controls pass 446; final changed-area
receiving passes 63 and structural package/inventory/license/notebook controls
534. A final 44-case build-module follow-up strengthens three replacement guards
with changed coordinates; runtime and other tests stay unchanged. Four guide
blocks execute, canonical course validation passes 156 notebooks,
and Module 06 code/output/counts/IDs/schema remain preserved. The
[receipt](../molsysmt_build_assignments_receiving_20261103.json) retains exact
source/backend/result hashes and test/example corrections.

Old XLE and cap warnings are replaced by received native semantics. Legacy
protonation-name vocabulary remains uibcdf/molsysmt#549, with template return
and NumPy input limits under uibcdf/molsysmt#548 and uibcdf/molsysmt#550.
Earlier receipts keep their original input limits rather than retroactively
claiming repair qualification.

Branch exposure is 204/244 (element 57/57, build 14/30). Independent #538/#540
are absent; 215/244 is hypothetical until owner integration. Final-head hosted,
owner integration, remaining build/mechanics, bridge/alias decisions, GUI,
actual archives and installed qualification remain separate. #264 stays partial.
No host runtime, authored runtime floor, candidate, tag or publication change.

## Reference-template utilities complete element exposure — 2026-11-03

[MolSysMT PR #543](https://github.com/uibcdf/molsysmt/pull/543) publishes
`807dde8a530a486bfb80a8200ba86e40c2fe751b`. Fourteen additional
explicit queries expose bond pairs, five family databases and expected amino-acid heavy/hydrogen names. Index labels
and chemical context stay caller-owned; there is no primary molecular reader,
assignment, graph inference, preparation, protonation, caching or scene/history
synchronization. Native containers/layouts, fallback, family support and errors
remain. Two native skip controls pass through; twelve local controls are
keyword-only. Fixed pH rules do not predict environment-dependent pKa values.

Complete addon regression passes 3,314 without failures/errors/skips, including
338 new cases; final element/integration/examples pass 861, native element 239
and structural package/inventory/license/notebook controls 534. Guide examples
execute and canonical course validation passes 156 notebooks with code/output/
counts/IDs/schema preserved. The
[receipt](../molsysmt_element_templates_receiving_20261103.json) retains exact
sources, hashes, invocation diagnostics and qualification limits.

Authorized uibcdf/molsysmt#548 records name/string-pair documentation versus
actual integer index pairs; native docs/tests resolution stays with the owner.
Separate uibcdf/molsysmt#550 records valid NumPy atom-name arrays failing in
three bond helper families. Working list routes and failing array routes stay
explicit, with no facade coercion. Existing uibcdf/molsysmt#545 and
uibcdf/molsysmt#547, and the uibcdf/molsysmt#546 docstring-only candidate repair,
retain their separate scope. This increment authors no new native scientific/data/docstring patch.

Branch exposure is 201/244, including all 57 element paths: 21 primary and
36 explicit. #538/#540 remain independent; 212/244 is a hypothetical union.
Final-head hosted results and owner integration remain separate from local
receiving; #264 stays partial. Build/mechanics, bridge/alias decisions, GUI tasks,
actual archives, optional-engine/platform and installed qualification remain.
No host runtime, floor, frozen candidate or publication change.

## Explicit label utilities delivered in the owner PR — 2026-11-03

[MolSysMT PR #543](https://github.com/uibcdf/molsysmt/pull/543) publishes
`b41810c26c36984a68781e7706f3e933e8589c66`. Fourteen explicit name/type/code
helpers work on an open empty or loaded view without reading the primary,
preparing chemistry, assigning results or synchronizing scene/history. Native
scalar inputs, case/aliases, values, errors and None conventions remain intact;
locally consumed skip controls are keyword-only. Catalogue membership is not
chemical validation or a query of the displayed system.

Complete addon regression passes 2,976 cases without failures/errors/skips,
including 171 new label cases. Final element/integration/native-example controls
pass 524; distribution/inventory/license/notebook structural controls pass 552.
Guide examples execute and course code/output/counts/IDs remain unchanged. The
[receipt](../molsysmt_element_labels_receiving_20261103.json) retains exact
sources, result hashes, corrected consumer-fixture assertions and all scopes.
Owner build-metadata repair `c0e8742d` is received through merge `787a4d656`;
no native scientific algorithm/data or Rust change is authored by this increment.

MolSysMT#545 records the unreachable XLE-to-J mapping; #547 records the cap
N/C table/help contradiction. The addon preserves native behavior and documents
these limits, without qualifying end-specific preparation. #546 has a docstring-
only candidate correction and a four-example red/green guard in the PR; native
integration and issue closure remain owner work. All three issues are open.

Branch exposure is 187/244, including 43/57 element paths: all 21 primary paths
and 22 explicit utilities. Fourteen explicit group-data/template utilities remain.
The union with independent #538/#540 would be 198/244; it is not integrated or
qualified. Final-head hosted checks are queued at delivery. #264 stays partial;
owner integration, actual archives, optional engines/platforms, installed
packages and GUI tasks retain separate gates. Host runtime and publication
remain unchanged.

## All primary-element paths delivered in the owner PR — 2026-11-03

[MolSysMT PR #543](https://github.com/uibcdf/molsysmt/pull/543) now publishes
`506805c890d409085f3d954c8d6f14e751af1fc7`. Twelve further paths add five
molecule readers, five component readers, group type and the legacy amino-acid
name heuristic. All 21 primary-input element paths now have explicit bindings;
eight label utilities remain independent of the primary. Stable topology and
state-local components stay distinct, with native reference/selector, unknown,
projection and error behavior. No assignment, hidden chemistry, frame-state
choice or scene/history reconciliation is introduced. The legacy name pattern
is explicitly not chemical/stereochemical validation.

Owner source `55f18aef` is received by merge `8e2f2c1f1`, with no authored
scientific/Rust patch. Its graph/donor/reference regressions pass 354 cases and
the molecule/component/group baseline passes 117. Complete addon regression
passes 2,805 without failures/errors/skips, including 118 new cases. The final
352 element/integration controls pass after import-order-only lint polish;
original broad input hashes and unchanged function/class bodies are retained.
Structural package/inventory/notebook controls pass 530, guide examples execute,
course code/output/IDs are preserved and Ruff passes. The
[receipt](../molsysmt_element_domains_receiving_20261103.json) keeps scopes,
fixture corrections and exact provenance separate from hosted qualification.

Branch exposure is 173/244, including 29/57 element paths. The independent
metadata PRs #538/#540 remain unintegrated here: 184/244 is a hypothetical union.
Twenty-eight explicit-input element utilities remain for review. #264 is still
partial; final-head hosted CI, owner integration, actual archives, optional
engines/platforms, installed packages and GUI tasks retain separate gates.
No host runtime, floor, candidate, tag or publication changes. Earlier records
below keep their original frozen native source rather than claiming these fixes.

## Chain/entity readers delivered in the element PR — 2026-11-03

[MolSysMT PR #543](https://github.com/uibcdf/molsysmt/pull/543) is expanded at
`2cb4c8f01eea474d3959f1117f11c2291e49512f`: four chain readers and five entity
readers bind the current primary through the managed reader. Native selection,
output levels, IDs/unknowns, containers and redefine_* projections remain
unchanged; they do not assign results or reconcile scene/history. The original
eight explicit-input utilities keep empty-view access without molecular reading.

Complete addon receiving passes 2,687 cases without failures/errors/skips,
including 93 new hierarchy cases and the earlier 132 utility cases. Focused
receiving passes 234, the native chain/entity baseline 54 and structural
package/inventory/notebook controls 530. Examples execute; course code, outputs,
execution counts and IDs stay unchanged. The
[receipt](../molsysmt_element_hierarchy_receiving_20261103.json) retains exact
sources, result hashes, contracts and validation limits. Branch exposure is
161/244, including 17/57 element paths; 172/244 with #538/#540 is hypothetical
until owner integration. Twelve primary-input and 28 explicit element paths
still need review. #264 remains partial.

The initial #543 hosted smoke failed because the new utility test module was
missing from its explicit command. `c6d0b9ecb` repairs it with a red/green guard;
the final increment lists both element modules and retains the same fail-closed
single invocation. Original failure and incomplete replacement CI remain
separate from the complete local result. Owner main, host runtime, scientific
sources, dependency floors, candidates and publication are unchanged.

## Explicit element utilities delivered by owner PR — 2026-11-03

[MolSysMT PR #543](https://github.com/uibcdf/molsysmt/pull/543) delivers
`6ca857e81d5a28a95e37ed40c59450719f8f9e00`, based on frozen owner `03050a16`.
Eight explicit-input utilities retain native labels, validation, warnings and
returns with open-empty-view lifetime binding. They do not read the molecular
system, flush edits, assign chemistry or affect scene/history. Element-level
composition remains distinct from actual-system basic composition and its
existing root alias; locally consumed skip flags are keyword-only.

Complete addon receiving passes 2,594 cases without failures/errors/skips,
including 132 new cases. Native element baseline passes 69, focused/inventory
133 and package/inventory/notebook structure 530; guide examples, course
preservation, docstrings, Ruff and devguide controls pass. The
[receipt](../molsysmt_element_utilities_receiving_20261103.json) retains hashes
and qualification limits. This branch exposes 152/244, including 8/57 element
paths. PR #538/#540 remain independent: 163/244 is their hypothetical union,
not an owner-integrated result. The 21 primary-input and 28 remaining explicit
utilities require per-tool review; #264 remains partial.

Owner main subsequently published native #542 repair `dbdbc9bfe`, outside the
frozen local test source. Receive its exact-source CI separately; neither these
utilities nor structural archive controls qualify that repair, a new package,
GUI panels or publication. Owner review and integration retain all three
contribution namespaces; the host runtime is unchanged.

## Attribute helpers delivered by owner PR — 2026-11-03

[MolSysMT PR #540](https://github.com/uibcdf/molsysmt/pull/540) delivers commit
`c31e7658db3f8308fbd084f4279c00e65e6f8207`, based on published `639ec85d8`.
All seven helpers retain explicit inputs, native validation/returns and an
open-empty-view lifetime without molecular reading or scene/history effects.
The committed #534/#535 repair `13f72af2` is received rather than emulated in
the facade; owning issue closure remains separate.

Complete addon receiving passes 2,579 cases without failures/errors/skips,
including 126 new cases. Native baseline 340, package/CI structure 36 and notebook
schema 496 pass separately. The [receipt](../molsysmt_attribute_tools_receiving_20261103.json)
retains source/result hashes and successful examples/course checks. This branch
exposes 151/244; integration with independent #538 requires 155/244 and retains
both namespaces. No combined or installed qualification is claimed. Actual
archive fix #537 and benchmark investigation #539 remain separate. Review and
integration belong to MolSysMT; #264 remains partial.

## Supported reports implemented on owner branch — 2026-11-03

The maintainer authorized the four `supported` reports as an independent source
increment while #269's installed receiving waits. Owner commit
`4e1a06ee1ba698937696fd9b1e9dbb5f072a17b4` on
`addon/supported-reports-20261103` provides explicit forms, conversions,
dependencies and syntax reports with an open-empty-view contract. The Viewer
host needs no code change. Owner `main` is unchanged by this increment;
branch exposure is 148/244 while the earlier main-source inventory stays
144/244 until integration.

The complete owner-addon selection passes 2,527 cases without failures/errors/
skips, including 74 new metadata cases. Five help-doctest/inventory checks,
519 native-report/notebook-schema checks and 32 package/CI controls pass in
separate scopes. The guide example executes and course code/outputs/schema are
preserved. Cold-process guards retain the actual native alias outcome before
and after the facade; no #534/#535 workaround is introduced. Metadata reads do
not synchronize pending edits or change molecular data, scene or history.

The [receiving receipt](../molsysmt_supported_tools_receiving_20261103.json)
records commit, hashes, initial test/manifest corrections and limits. Source
smoke 41685357103 succeeds on the exact owner commit: 2,523 addon cases pass,
four attribution cases skip because optional Ackredit is absent. Local receiving
above executes all 2,527. The code is published
on the contribution branch, delivered in
[MolSysMT PR #538](https://github.com/uibcdf/molsysmt/pull/538). Its development
team owns review and integration; Viewer contributors do not push to its main
branch or merge the PR.
#264 stays partial. There is no new installed, package, platform or release claim.

PR #538's performance audit fails before timings while preparing the catalogued
H5 reference. MolSysMT#539 retains the CI traceback and successful same-input
local conversion on the PR branch, with the cause explicitly unverified.
Owner investigation and integration remain separate from #269 receiving.

A separate follow-up at `3c13ba1a5` fixes MolSysMT#537: the sdist validator
mistook real tar directory entries for unreviewed addon files. Four new cases
fail before and pass after the correction; 36 distribution/CI controls pass,
and the same real source archive validates without accepting retired/unknown
files or directories in place of required files. The hosted source smoke above
uses the earlier feature commit and is not evidence for this later validator
change. Both owner commits await integration; #537 remains open.

## Metadata block prepared — 2026-11-03

The [receiving review](../molsysmt_metadata_tools_review_20261103.md) refreshes
the owner's actual collector at committed provider `f72ab0e6`. Exposure remains
144/244: all 100 unexposed paths have an explicit next disposition, with
per-tool scientific/engine effects still pending where unreviewed. Element
helpers split into 21 primary-input candidates and 36 explicit-input utilities.

Eleven proposed metadata tools need an open owner but no molecular system.
Their contract preserves native defaults, types and errors, empty-view access,
closed-view refusal, unchanged pending edits and independent report data.
Native supported tests pass 23 cases; native attribute tests pass ten and fail
one existing cold alias-collision test. Independent probes pass eleven and
retain four stable-inventory/bond-requirement failures. These findings now have
owners MolSysMT#534/#535. No consumer repair or new addon method is introduced.
The installed prerequisite remains MolSysMT#533 under #269; this is useful
contract preparation while receiving waits, not completed expert growth.

## Current chemical-domain receiving — 2026-11-02

Viewer `481319a9` receives provider `de7ffad2` in the shared Python 3.14.7
environment. All 2,453 addon nodes execute: 2,452 pass in the initial invocation
from Viewer; the one relative-template fixture passes when selectively rerun
from the provider repository's documented working directory. No scientific or
assertion changes are made. This is an original run plus selective recovery,
not one fresh complete passing suite. Native `chemical_states` graph paths,
deferred edits and retry-without-replaying-science remain active.

The provider's maintained inventory tool still finds 144 exposed / 244 reviewed
callable paths. The nine graph paths are under `chemical_states`; two sequence
paths remain under `topology`. Unreceived paths are 19 build/preparation, six
mechanics, 57 element helpers, seven attribute helpers, four capability reports,
four historical hbond aliases, `basic.view` and two explicit native MD stubs.
These are not 100 implemented scientific algorithms waiting for generic wrappers.
Keep explicit inputs for utilities without a primary system; classify aliases,
the View bridge and native stubs deliberately. No automatic mirror is introduced.

Continue expert growth on a fixed, received provider after the installed-source
blocker in #269 is repaired. Graphical task design remains after expert contracts;
source exposure does not imply a panel, package or optional-engine qualification.
The exact pair, original JUnit and scoped inventory are retained in
`devguide/chemical_domain_receiving_20261102.json`. #264 remains partial.

**Reported:** 2026-10-22, accepted maintainer direction after reviewing the
[addon plan](../molsysmt_tools_addon_plan.md).
**Status:** partial implementation: the new discovery route, closed-view boundary
and actionable state-factory failures are delivered for initial read-tool source
receiving. Explicit retained-structure maps now extend live adoption and
independent extraction. Retained-axis removal, coordinate/box setting,
copy/conversion/preflight, composition/comparison/identity readers, all eleven
current topology readers, eighteen structure calculations, native translation/rotation/reflection/fitting/centering/displacement/principal-axis alignment/dihedral editing,
all 34 reviewed physchem tools, eleven build diagnostics, fifteen canonical
interaction tools, four system-composition methods and synchronization now have source receiving; other namespaces/edit families, task panels and installed
qualification remain pending. Native repairs under uibcdf/molsysmt#439,
uibcdf/molsysmt#440, uibcdf/molsysmt#441 and uibcdf/molsysmt#442 are now received.
Minimum-weight/neighbor-source repairs under uibcdf/molsysmt#444 and
uibcdf/molsysmt#445 now have authorized local working-tree receiving, including
the requested native pytest matrix. Owner commit/CI and issue closure remain
separate; no published-file compatibility is inferred.

## What

Receive the provider-owned tools addon under `view.addons.molsysmt` with safe
host registration, lifecycle and molecular reconciliation. MolSysMT owns the
scientific facade and its tools under uibcdf/molsysmt#421. Viewer owns its
reusable host and scene correspondence boundaries. Its current backend remains
available independently of addon panels.

## How

The [receiving contract draft](../molsysmt_addon_receiving_contract.md)
specifies the state model, proposed facade integration controls, mapping and
failure cases to qualify. It extends the accepted plan rather than promising a
general observer or restoring the retired module wholesale. The provider source
ledger covers all 267 exports in its stability registry's tracked scopes at
`fe5036c1f4c145ec2eecf1627e80eb70fc995618`. It includes root aliases and support
objects; it is not 267 independent scientific tools or implemented wrappers.
Untracked namespace contents and per-function effects still require disposition.

Inspect Viewer at `e8ed36d3`:

- `molsysviewer/addons.py` refuses the legacy namespace/module and silently
  substitutes an empty namespace when a state factory fails.
- `molsysviewer/viewer/core.py::apply_system_edit` accepts atom correspondence,
  not general structure correspondence. Same counts declare unchanged structure
  order. The method installs the new system before finishing the rebuild.
- Interaction invalidation defaults conservatively to clearing coverage, and
  the rebuild clears scene history. Neither gives molecular rollback.
- `close` releases widgets/transport; addon calls need a qualified closed-view
  boundary, not inference from a browser window disappearing.

## Why

A scientific edit must not leave live controls addressing old indices. An edit
that succeeded must not run twice because synchronization failed. The API also
needs to remain usable headlessly, with cached tool references following later
loads, while panel activation remains a presentation choice.

## What was refuted

Reverting the legacy retirement does not supply the new expert API or lifecycle.
Passing every edit through unchanged `apply_system_edit` cannot certify frame
reorders, repeated structures or selective scientific invalidation. A new generic
observer is unnecessary; uibcdf/molsysmt#413 remains withdrawn and closed.
An integration flag does not provide molecular Undo or a universal transaction.

## Acceptance criteria

Close after compatible discovery and factory diagnostics, lifecycle guards,
headless reconciliation, pending-state safety, operation-specific maps and
scientific validity are implemented and tested with real systems. Include
replacement/cached facade, disable/close, partial writes, failed synchronization,
nonconsecutive/repeated structures, source records, anchored objects and recovery
without repeated science. Qualify actual Jupyter/popup receiving and installed
compatibility separately; do not substitute source/export counts for those gates.

## Dependencies and risks

Coordinate with uibcdf/molsysmt#421. The current backend minimum is unchanged.
The source-ledger baseline is not a release candidate or public dependency floor.
Generic factory-failure handling must retain actionable diagnostics for every
addon while preserving legitimate factories returning their intended values.
Do not include unrelated local work or change legacy guards before the new
compatibility route exists.

## Initial read-tool receiving

The host admits `molsysviewer_molsysmt.tools` while ignoring retired root entry
points before loading and refusing explicit legacy-module registration. The
provider declares the new entry point; no hardcoded known-module entry is added.
Addon state factories now record/propagate original failures, remain retryable
and clear their record after a successful retry. `view.closed` explicitly
exposes view lifetime for bound expert API calls and close is idempotent.

Provider `tests/molsysviewer_molsysmt/test_read_tools.py` receives actual basic
queries, signatures/defaults/help, native result/error parity, nonconsecutive
structure coordinates with units, replacement/cached methods, panel deactivation,
two views, empty/closed targets and standard metadata discovery in a fresh
process. These tests exercise the real provider and demos; they are not proof of
new edit/map APIs, task panels or installed artifact qualification. Viewer
`tests/test_addon_factory_failures.py` guards the failure/retry boundary and
`tests/test_view_lifecycle.py` guards explicit closure and widget release.

The [dated source receipt](../molsysmt_addon_read_receiving_20261022.json)
records the 46 provider read/packaging checks, host focused receiving and the
full core result: 3,235 pass, 21 skips and the known #263 fixture failure.
That full run is not green. Both Sphinx builds complete; provider warnings
remain visible. Development editable metadata now exposes the actual new entry
point, observed with a real dialanine view; this is not clean solver or release
artifact qualification. Preserved concurrent provider changes remain explicit
in the receipt's provenance.

The initial provider delivery is published in MolSysMT commit
`fa2f3aa9232372e5fa7db8bbf4ebd9e2ad481056`, tracked by uibcdf/molsysmt#421.
Its routine Viewer source pin is `7449675aa8407e94136357f11da1256188e46183`;
that formatting-only follow-up has the same Python AST as the tested host logic.
Provider developer-guide validation passes on a clean checkout of the delivery.
Both issues remain partial: scientific edits, synchronization and task panels
still require implementation and qualification. No package publication follows
from this source delivery.

## Retained structure correspondence

`apply_system_edit` now accepts `structure_index_map`: entry `j` names the old
structure retained at new position `j`. This supports subsets, reordering and
repetition, unlike an injective old-to-new dictionary. Validation uses the last
projected axis even when native science has already mutated the same MolSys.
Invalid correspondence is rejected before adoption/invalidation, including with
`skip_digestion=True`. Original maps remain unverified when an axis changes
without explicit correspondence, preserving the existing default contract.

Live adoption and independent extraction share structure remapping for shapes,
interaction filters, trajectory cards/events and playhead. Source runs retain
all mapped destinations; scientific analyses must already match the result.
The focused guard is `tests/test_structure_edit_correspondence.py`, with actual
MolSys extraction/removal, combined atom/structure maps and session round-trips.
This does not implement managed scientific execution, deferral, failed-rebuild
recovery, unknown/new structure origins or task panels. Those remain open under
this issue and uibcdf/molsysmt#421.

The [structure receiving receipt](../molsysmt_addon_structure_receiving_20261022.json)
retains the focused source checks and the once-run full core result: 3,257 pass,
21 skips and two administrative failures (untracked archive link and stale
digester count). Tracking the new source and regenerating the inventory resolves
both in an 18-case focused run; that is not a replacement green full-suite run.
The separately reported #263 box fixture now passes its complete 44-case file.
Prior hosted core/source-pair failures at `7449675a` instead concern three
warning-strict documentation pages and deprecated native pandas `inplace`
operations, reported to uibcdf/molsysmt#431. Do not hide that receiving gap by
suppressing the warnings or treating the local source environment as the same
installed dependency composition.


## Managed removal source receiving — 2026-10-22

The provider now admits native `basic.remove` with its False default and
independent result; True mutates the actual bound MolSys and retains native
None. The keyword-only `update_view` controls projection only. The shared host
service composes retained atom/structure maps and preserves existing handles;
`get_sync_status` and `sync_view` expose state and projection-only retry.
Provider preparation uses owned selection/index validation and the qualified
native candidate-publication contract. Other writers are not silently admitted.

Pending/failed edits block old-index commands before digestion/history and at
the frontend event authority, including notebook calls with skip_digestion=True.
A state sheet disables canvas/panel input and offers Update view. A newly
requested popup receives a correlated state-only snapshot; closing it does not
cancel science. The source metadata checkpoint excludes molecular domains,
coordinate/analysis arrays and arbitrary extension attributes. On failed rebuild,
it restores scene metadata before applying maps again, preventing double remaps.
Uncertain scientific writes require explicit replacement; ordinary load cannot
silently discard them. Native reads remain available against pending data.

Receiving tests exposed two existing remapping gaps: active atom picks retained
old indices/hierarchy metadata, and region queries supplied as explicit atom
lists were reevaluated as new indices. Rebuild now resolves active metadata and
remaps explicit region lists/provenance; textual region queries retain their
intentional reevaluation behavior. Actual native subset tests protect this
without changing that established textual-query contract.

Provider receiving has 17 remove/control cases, 20 prior read/extract cases and
30 packaging guards passing. The host has six coordinator cases, including
actual coordinate writes, conflict rejection, uncertain recovery and correlated
popup requests. JS units pass 332 cases. The coordinate-edits browser lane uses
real Mol*/Chromium and a persistent Python owner to receive an Update view
command from a later second controller. This is not an independent qualification
of the complete popup bootstrap/relay stack or live Jupyter.

The once-run full core has 3,266 pass, 21 skips and two failures: the generated
capability inventory and a TypeScript playback-action literal. Both are corrected
and their focused guards pass; the full run is retained as failed, not relabelled
or rerun. The managed receiver has its own experimental capability row, rather
than inheriting a stable label from the existing addon navigation group.
See [the source receipt](../molsysmt_addon_remove_receiving_20261022.json).
Other edit families, full namespace coverage, graphical task panels and installed
artifacts remain pending. Neither 1.0 publication is authorized.


### Published source checkpoints and hosted receiving

Viewer code is published at `9da52e5500c9f8637e2f6f76eea0eb81ce783882`;
MolSysMT delivers the addon at `0629fc941f9224e9d6ac54eaeff875f49589cc74`,
with explicit smoke receiving added in `af560ab4ba5810b2dc2bf02ef91db4d2b9dc330d`.
Provider run 39894101759 passes on Linux/Python 3.14 with the exact Viewer pin,
including the reader and removal receiving files; a preflight import prevents
an optional-host skip from substituting for that receiver. Provider dependency,
policy and publication-governance checks pass. A clean checkout of the provider
feature commit passes developer-guide validation.

Viewer run 39893548732 is not green: the observed Linux/Python 3.14 cell reports
3,267 pass, 24 skips and four failures. Three are the existing warning-strict
examples on the public MolSysMT 0.23.0 dependency (uibcdf/molsysmt#431). Provider
main already contains its separate pandas correction in `128a0bbb9`, but that is
not qualification of a corrected public package. The fourth is the capability
inventory's generated Since value: its new anchor became `unreleased` once
committed, whereas the pre-commit generation had said `unknown`. Regeneration
and its specific guard correct that metadata without changing runtime code.
The passing documentation-notebook, Ruff, policy and Conda-governance workflows
retain their own scopes; remaining core/browser jobs require terminal inspection.

Experimental Qt run 39893548672 fails while waiting for bridge readiness in the
software-rendering host. The receptor's D-Bus line alone does not establish its
cause; native logs also show Vulkan/Mesa diagnostics and the readiness assertion.
Keep this with the existing experimental Qt investigation (uibcdf/molsysviewer#35)
and the compact-diagnostic limitation (uibcdf/gh-run-receptor#62), not as a green
core or a demonstrated new molecular-edit regression. No tags, packages or
publications were produced by these source checkpoints.


## Geometry setter receiving — 2026-10-23

The source adds the coordinates/box subset of native `basic.set` with its native
signature/None result plus keyword-only update_view. Native validation remains
owned by MolSysMT; its attribute catalogue is reused by addon ArgDigest before
checking received effects. Other attributes/axis initialization are explicitly
unreceived, not silently forwarded as unknown mutations. Named analyses retain
native invalidation only on edited structures; no detector runs automatically.

The host executor now accepts an explicit rejection_check token reader. A nested
geometry edit can change protected storage and analysis snapshots without a new
MolSys dictionary. Comparing those family-owned tokens distinguishes unchanged
rejection from potentially partial writes, without claiming multi-attribute
atomicity. An older executor rejects the keyword before native execution.
Full-scene synchronization and broader effect-family qualification remain open;
no scoped trajectory-transfer guarantee follows from this delivery.

The [geometry source receipt](../molsysmt_addon_set_receiving_20261023.json)
records 23 setter cases, 37 existing addon read/remove cases, 30 packaging
guards, eight host coordinator cases and the once-run Viewer core result
(3,278 passed, 21 skipped). Real Chromium receives addon coordinates and box
in two controllers. These are source checks; full popup/Jupyter and installed
artifact qualification remain separate. The prior Viewer checkpoint cef99ec6
now has successful core/browser runs 39948407994 and 39948928788; those runs
do not qualify the new setter implementation.


## Independent conversion and portability receiving — 2026-10-23

MolSysMT source `7367e68ae25230bbe981efdf8a8c563126849e8f` adds bound
`basic.copy`, `basic.convert` and `basic.get_conversion_report` with native
signatures/root aliases. They reuse the host serialized reader: no implicit
adoption or scene projection, including while admitted science is pending.
Files address the Python host. Native sharing, reporting/audited scope,
validation, optional converter dependencies and partial multi-file failures are
not redefined. The provider's per-function effects, source hashes and dated
receipt remain owned under uibcdf/molsysmt#421.

Receiving passes the 122-case addon/packaging/route regression, then three
file-route/option cases (one overlapping) and all six provider guide blocks.
These cover the final conversion file's 23 cases, actual H5MSM 0.5 named analyses,
nonconsecutive/repeated structures, destination-byte preservation at preflight,
copy ownership, pending reads, replacement and closed-view output rejection.
Optional file/engine qualification is not inferred. The provider source smoke
now includes the conversion file; new hosted gates are pending.

The previous exact Viewer runtime's browser run 39992310736 passes. Core
39992310828 and source-pair 39992310747 expose three strict documentation failures
from public MolSysMT/pandas deprecations (uibcdf/molsysmt#431) and one new fixture
portability error: its token assumed replacement of coordinate storage, while
0.23.0 updates in place. The generic receiver itself trusts only the provider's
reviewed token; changing the fixture to read a bounded edited value removes
that unjustified storage assumption. Eight coordinator guards now pass both
with current provider source and cached public 0.23.0 build-0 runtime. This
cached-byte check uses the selected development interpreter and PYTHONPATH;
it is not a clean solver installation or broad package qualification.

The once-run local Viewer core passes 3,278 tests with 21 skips (139.60 s).
The pandas finding remains open rather than being muted in documentation tests.
Experimental Qt 39992310795 separately fails bridge readiness/WebGL setup; native
logs name both no exported WebGL canvas and loading readiness timeouts, alongside
Vulkan/D-Bus diagnostics. D-Bus alone does not identify the cause. Keep the
existing uibcdf/molsysviewer#35 and uibcdf/gh-run-receptor#62 tracking; this is not
green core evidence. No tag, release, package or 1.0 publication is produced.


## Composition and explicit-reference comparison — 2026-10-23

MolSysMT `5911dace61c667138e0596ff631dc628d9b85ac1` adds native bound
`contains`, `is_composed_of` and `compare(redefine_indices=False)`, including
root aliases and exact signatures minus the primary system. The second system
and its separate atom/structure selectors remain explicit. These calls reuse
the serialized reader, including for pending scientific data, without scene
projection or attached results. Auxiliary systems remain caller-owned; this
is not a two-view transaction or automatic cross-view lock.

The native `redefine_indices=True` branch rebuilds topology in both inputs and
stays unreceived, rejected before writes even for trusted calls. The provider
re-scopes its existing ArgDigest alias table before forwarding defaults;
`attributes_type` works without converting a wrapper default into an explicit
user argument, while an actual alias/canonical collision still fails, including
canonical None. There is no independent scientific comparator or alias registry.

The provider receipt under uibcdf/molsysmt#421 records 33 focused cases, 157
addon/packaging/route regression cases, all seven guide blocks and unchanged
course Module 14 code/outputs. Source/wheel/sdist metadata guards include the
new normalization source (13 addon Python files). Clean-checkout devguide
validation passes. Hosted predicate receiving is newly activated; installed
compatibility and wider scientific/GUI coverage remain pending. No host runtime,
frontend, message schema, public package or release changes in this block.

The previous exact host `4b5a0888` has successful policy 39997487212 and browser
39997486583 gates. Source pair 39997486648 reports only the three known strict
documentation failures from public MolSysMT/pandas (uibcdf/molsysmt#431); its
storage-variant guard no longer fails. Experimental Qt 39997486452 still reports
no WebGL canvas / loading readiness failures under its separate #35 scope.
Do not describe either failed campaign as globally green or infer D-Bus as the
cause from the receptor's bounded summary alone.


## Identification utilities and native warning report — 2026-10-23

At the maintainer's explicit request, the native quantity-downcast warning is
now reported as uibcdf/molsysmt#435, with a reproduction that needs no Viewer.
Structural self-comparison emits six UnitStrippedWarning entries with an always
filter while all dictionary results remain True; coordinates-only comparison
does not warn in that exercise. This is distinct from positional-index units
in closed uibcdf/molsysmt#433. The report does not claim a wrong scientific result
or include the separate pending compression-option finding.

Provider `c17869f5ae57b87d1302b7a7fa408e1ecfec2ebd` receives bound get_form,
is_a_molecular_system and where_is_attribute, plus the explicitly supplied
are_multiple_molecular_systems utility. The first three resolve the current
loaded target through serialized reads. The collection utility requires no
loaded primary, never inserts the current MolSys, and leaves caller-owned inputs
stable/unlocked. It does not choose a loading/composition policy or adopt data.
Its owning view must remain open. Native input inspection is preserved.

The three native identification/classification helpers deliberately lack
skip_digestion. Their addon wrappers add the keyword-only boundary control but
never pass it or add native decorators. where_is_attribute retains its ordinary
native skip argument and its live owner/form result. Cached calls, pending reads,
empty/closed views, input collections and native validation all have receiving.

Provider evidence under uibcdf/molsysmt#421 records 28 focused cases, 239 applicable
addon/packaging/dependency/devguide cases and eight executable guide blocks.
Course Module 04 gains narrative only; code cells and outputs remain unchanged.
The working-source checks preserve concurrent native namespace/documentation
changes and do not claim an exact clean full-provider or installed artifact pair.
There is no host runtime change; its public API and browser protocol remain intact.
New source gates, broader namespaces/effects and GUI panels remain pending.


## First topology readers and inventory refresh — 2026-10-23

Provider `3e799c0fc7e8c9c52480cfec0489181990087e76` receives four explicit native
`topology` wrappers: bond graphs, covalent blocks/paths and dihedral quartets.
They share the existing serialized reader with `basic`, bind the current primary
and return native scientific values without edits, preparation, adoption or
scene projection. Hypothetical graph cuts do not remove bonds. No topology root
aliases are invented; the two native helpers without declared skip_digestion
receive an addon-only keyword that is not forwarded into scientific kwargs.

The provider receipt under uibcdf/molsysmt#421 records 32 focused cases, one
271-case applicable regression (176 addon, 30 packaging, 11 dependency-route,
54 devguide), nine executable guide blocks and clean-checkout devguide validation.
Source/wheel/sdist guards include all 14 addon Python files. Course Module 13
adds narrative only; executable cells and outputs remain unchanged. These are
working-source checks, not clean solver-installed artifact qualification.

The original 267-export AST ledger remains a dated snapshot. A name-only refresh
at provider `2d5fbb7d5` finds 271 exported paths across the same 21 scopes, with
no removals. New basic/root compose_atom_maps and build project_atom_names /
merge_nonpolar_hydrogens paths remain pending adaptation: their map/collection
inputs, preparation effects and lineage need individual review. This is not a
new qualification of all signatures or scientific behavior. Seven other topology
exports and broader namespaces/effects/GUI remain pending; #264 and #421 stay
partial. Native unspecified path/quartet patterns retain current native error
behavior rather than being silently guessed by the addon.

The prior exact host `26141464` browser 40008519291, policy 40008520013 and
publication-governance 40008519951 gates pass. New provider CI smoke 40012474771
is active for this topology delivery; its result remains pending. Provider Ruff,
dependency, policy, publication-governance and devguide gates pass on that exact
commit. Viewer reporting/link/index guards pass 276 cases; generated queue
indexes are current. Existing
public-backend pandas documentation failures (uibcdf/molsysmt#431) and Qt #35
retain their separate scope. No host runtime change, candidate freeze, package,
tag or release is part of this delivery.


## Topology namespace mirror completed in source — 2026-10-23

Provider `5dab4fa005ac54621db668e47cfd6ef112c8cc2c` receives the seven remaining
baseline topology exports: rings, rigid fragments, rotatable bonds, SMARTS,
atom correspondences, sequence alignment and sequence identity. All eleven
functions now have explicit native signatures and current-primary binding.
The host serialized reader is reused without new public API or frontend logic.

The provider's completion receipt under uibcdf/molsysmt#421 records 39 focused
cases and a single 310-case applicable regression (215 addon, 30 packaging,
11 dependency-route, 54 devguide). All eleven guide examples and 37 docstring
examples pass, as do Ruff and clean-checkout devguide validation. The 14-file
addon packaging inventory remains unchanged. Module 13 gains availability and
limit prose only; executable cells and outputs are preserved. Concurrent
provider stereo/documentation changes were preserved and excluded from this
commit; the working-source checks do not qualify a frozen full-provider or
solver-installed artifact pair.

Native self-comparison of capped pentalanine reports 71.428571 percent and
shifted group indices although alignment returns identical five-letter strings.
The maintainer authorized its native report, now uibcdf/molsysmt#439. This is
independent of Viewer. The wrapper preserves native output and documents the
explicit amino-acid selection route; the defect remains open without a local
scientific workaround. Native quantity-warning issue #435 has since been fixed
in source by provider `3c43a9554`; this does not qualify a corrected public package.

The earlier topology smoke 40012474771 was cancelled on main advancement, not
passed. New exact-provider smoke 40014485194 is active; hosted receiving remains
pending. Viewer `4b58da6b` policy 40012719594 and governance 40012719690 pass;
its browser run 40012719491 was still active at the last inspection. Other
namespaces/effects, general edits, lazy utilities, GUI and installed compatibility
remain pending. #264/#421 stay partial; no freeze, tag or release is introduced.
The host documentation update passes 276 reporting/link guards and the generated
queue-index check; unrelated local notebook and #259 work remains preserved.


## Six structure readers and native heavy defects — 2026-10-23

Provider `8ebb1b4d5bec058e3be837a35e29ef649f0a5333` adds six explicit structure
wrappers: distances, vectors, centers, radius of gyration, angles and dihedrals.
The current view.molsys is implicit; secondary systems/scopes remain explicit.
They reuse the existing serialized reader and return native scientific values
without edits, preparation, result attachment, measurements or scene projection.
Physical quantities, index metadata, PBC and CPU/configuration choices stay native.
The dihedral skip flag is addon-only and never enters scientific named flags.

The provider receipt under uibcdf/molsysmt#421 records 54 focused cases and a
single 364-case applicable regression, fourteen executed guide blocks and sixteen
native-docstring examples. Independent coordinate references check supported
nonperiodic distances/vectors and weighted centers/radii; broader native parity
has its own stated scope. Ruff and clean-checkout devguide validation pass.
Wheel/sdist/source guards now require fifteen addon Python files. Course Module
16 adds narrative only, preserving existing executable cells/outputs and all
protected transformation/RMSD topics.

Two native scientific defects were reproduced without Viewer and filed with
explicit maintainer authorization: uibcdf/molsysmt#440 (forced radius relabels nm
values as alternate standard units) and uibcdf/molsysmt#441 (forced same-system distances
ignore the second atom population). These affected-route parity results are
not scientific validation. The addon retains native options without silently
rerouting calculations or replacing units/formulas. Native fixes remain pending.
Owning AST discovery accounts for 28 structure exports: six received, 22 pending.
No full-provider, clean solver-installed artifact pair, optional GPU/engine or
universal RAM bound is claimed; concurrent native PDBQT work was preserved.

The prior provider c4b71b206 topology smoke 40014551589 now passes, including
all eleven topology wrappers. That scope does not qualify the new structure
commit. Its new hosted receiving is pending. Viewer 9fdd8010 policy/governance
pass; browser 40014718166 remained active at the last inspection.
uibcdf/molsysviewer#264 and uibcdf/molsysmt#421 stay partial; other
namespaces/edits, task panels, installed compatibility,
freeze and publication remain pending.

The structure commit's provider smoke 40016357086 is active. Its Ruff,
dependency-contract, policy, publication-governance and devguide gates pass.
The host documentation update passes 276 reporting/link guards and the generated
queue-index check. These checks do not replace the pending scientific smoke.


## Independent comparison readers while waiting for MolSysMT — 2026-10-23

The maintainer explicitly requires waiting for the MolSysMT development team
on uibcdf/molsysmt#441. This task neither fixes that scientific implementation
nor provides a hidden routing/formula alternative. Min/max distances, contacts
and neighbors remain pending. Reviewed direct RMSD, minimum RMSD, principal axes
and least-squares plane routes avoid the defective matrix in the exercised
numeric/property-selection scenarios; rich selectors and optional engines keep
their native dependencies.

Provider `b236c6e1206f791cfdedd2d44b9587d02bc79405` receives those four explicit
wrappers. They bind the current primary and reuse the same host reader, without
changing either coordinate domain, attaching analyses, creating shapes or
projecting a scene update. References remain caller-owned/stable. Minimum RMSD
is a scientific value, not an in-place coordinate fit. Native missing RMSD skip
control receives an addon-only keyword that is not forwarded. Axes/moments keep
native arrays and conventions; plane results keep source memberships, typed
empty scopes, physical quantity fields and normal-sign semantics.

The provider receipt under uibcdf/molsysmt#421 records 36 focused cases and one
400-case applicable regression (305 addon, 30 packaging, 11 dependency-route,
54 devguide). All seventeen guide examples and twenty-six native-docstring
examples pass, with Ruff and clean-checkout devguide validation. NumPy norms,
SVD/Kabsch, weighted covariance and plane residuals protect actual numbers in
addition to native parity. Source inventory remains fifteen addon Python files.
Module 16 receives availability/limitation prose only; its code/output and
protected native transformation topics remain unchanged. Concurrent PDBQT work,
including its shared manifest change, is preserved outside this commit.

A separate native RMSF forced-unit discrepancy was reproduced without Viewer,
filed with explicit authorization as uibcdf/molsysmt#442 and left to the scientific
team. RMSF remains unreceived. The structure inventory now accounts for ten
received and eighteen pending exports; no optional-GPU, arbitrary selector,
universal RAM or clean installed-artifact qualification is claimed.

Previous structure smoke 40016357086 passes on provider 8ebb1b4d5, covering the
first six readers. It does not qualify this new four-reader commit; exact-head
hosted receiving remains pending. Viewer 3b908582 policy/governance pass;
browser 40016645007 was still active at the last inspection. Overall receiving
under uibcdf/molsysviewer#264 and uibcdf/molsysmt#421 stays partial. Other
namespaces/edits, panels, installed compatibility, freeze and publication remain
outside this delivered scope.

Exact-provider smoke 40018415983 is active; Ruff and dependency-contract gates
pass, while other hosted gates remain pending. The host documentation update
passes 276 reporting/link guards and the generated queue-index check. These
results do not replace the pending source smoke or qualify an installed package.


## Native corrections received; relation readers extended — 2026-10-24

Provider `41388ce99d02eefaab92b1dc290545f002d3a8c6` receives the scientific
repairs from bae6d0101 and 1123eeb7d through bc2142831, plus three new explicit
structure wrappers: maxima, contacts and RMSF. The native sequence flag is now
declared keyword-only and forwarded; actual contributing source-group mapping,
heavy distance populations and radius/RMSF length attribution are received.
No addon formula, argument substitution or hidden routing correction is added.

The new receipt under uibcdf/molsysmt#421 records 47 focused tests and a single
535-case applicable regression including the three owning native repair guards,
all addon/packaging/dependency/devguide checks. Eighteen guide blocks and 74
native-context docstring examples pass. Ruff and clean-checkout devguide
validation pass. Independent norms, weighted centroid/variance, thresholds and
argmax/index calculations protect actual scientific values in nm/angstrom/pm
and repeated structure scopes. Input science, reference ownership, saved analyses
and scene state remain separate from returned results. The source inventory
remains fifteen addon Python files. Course Modules 13/16 gain only current
receiving prose; executable cells/outputs stay unchanged. Historical source
receipts remain immutable.

Two additional forwarding defects were independently reproduced without Viewer:
minimum distances reuse first-population weights for the second center
(uibcdf/molsysmt#444), and neighbors ignore an explicit second system in fallback
(uibcdf/molsysmt#445). The maintainer authorized both reports and explicitly
requested a native pytest contract matrix for all four distance/neighbor/extrema
functions in both issues. That request covers source populations, independent
weights, structure correspondence, PBC/units, execution modes, output/index
metadata, errors and preservation, with numeric/index references independent of
shared implementations. No scientific fixes are implemented here; the two new
wrappers remain pending. The current structure inventory is thirteen received
and fifteen pending exports, not a complete or fully scientifically certified
module. Overall uibcdf/molsysviewer#264 / uibcdf/molsysmt#421 remain partial.

Provider smoke 40123084475 passes on bc2142831 for the repaired previous readers;
its 833-case owner qualification has its own scope. It does not qualify these
three newly added wrappers. Exact new-head smoke 40125052535 remains active;
dependency, guide, publication governance, Ruff and suite-policy gates pass.
The host reconciliation passes 276 reporting/link guards and its generated
queue-index check. This is source receiving, not clean solver-installed
artifacts, optional-GPU qualification,
universal RAM bounds, version freeze, tag, Release or package publication.


## Local minimum and neighbor receiving — 2026-10-24

The maintainer authorizes receiving the provider working tree before its owner
commit. Explicit get_minimum_distances and get_neighbors wrappers preserve the
native signatures after primary binding, including native skip_digestion. The
neighbor wrapper re-scopes the native criterion-admission contract before
forwarding defaults; absent criteria stay absent and explicit incompatible calls
still fail. No scientific formula, weight substitution or fallback is added.

The local receiving record under uibcdf/molsysmt#421 retains provider base
3502232d802ee2927f6b6f5d19f0ae045777ecb5, host base f9a87cb55f9041cffab415fa3b3ddaded54c647a,
file/extension SHA-256 values and original JUnit digests. The source is unchanged
during the 1001-case applicable regression: all pass without errors or skips.
It includes 424 cases from the native family matrix and the 89-case bound
relation file. Nineteen guide blocks and 74 native-context docstring examples
pass, as do Ruff and the sixteen-file packaging inventory. The addon receiving
paragraph in Course Module 16 changes narrative only; the scientific team owns
its independent course changes.

Independent physical-value/index references cover separate endpoint weights,
translated auxiliary systems, repeated structures, units and supported sparse
outputs. View state, analyses, pending-edit status, lifetime and replacement
binding remain guarded. Structure now has fifteen received and thirteen pending
exports; other namespaces, task panels and installed qualification remain partial.
Provider commit/CI and the owner's closure of uibcdf/molsysmt#444 and
uibcdf/molsysmt#445 remain separate. No tag, package, dependency-floor change,
release candidate freeze or public publication is implied.

Host reconciliation passes 276 reporting/link guards and the generated-index
check. Provider developer-guide validation also passes on the local tree.


After this stable regression, the scientific team updated the five native public
function files while extending their documentation. Those later file hashes are
recorded separately; the earlier 1001-case result is not automatically transferred
to changed bytes. The updated documentation passes 19 guide blocks and 90
native-context docstring examples. Final owner-commit/CI reconciliation remains
pending. Host reporting/link guards pass 276 cases and both guide/index checks
pass.


## Structural-analysis source receiving — 2026-10-24

The provider working tree adds get_symmetry_corrected_rmsd,
get_secondary_structure and principal_component_analysis through the existing
serialized primary reader. Native signatures, explicit references, chemical
states, map/constraint scope and execution choices remain intact. The native
secondary-structure helper has no skip flag; its addon-only keyword is not
forwarded. The other native flags retain their ordinary semantics. No host
runtime, wire protocol, coordinate edit or result attachment is introduced.

The provider receipt under uibcdf/molsysmt#421 records 1099 passing
applicable regression cases and 44 focused real-view cases, zero failures/errors/
skips, plus 22 guide blocks and 103 native-context docstring examples. Original
JUnit digests, exact source hashes and source copies are retained. The watched
scientific and addon sources stay unchanged during this regression. Only the
generated version module changed when the owner committed those scientific
corrections; result version strings retain their initial-import provenance. Native/packaging/lifecycle
checks and Ruff pass; this does not qualify clean solver-installed artifacts.

Independent weighted covariance reconstruction and pose geometry over explicitly
declared maps protect values and units; MDTraj codes and actual group/structure
correspondence protect the DSSP integration. Tests retain saved analyses, scene
state, pending updates and cached reader binding after replacement. Discovery
does not import the optional engines. Numerical degeneracy, dense PCA memory,
engine prerequisites and experimental symmetry scope stay explicit.

Native PCA's documented list weights reproduce a Rust type failure independently
of Viewer. The authorized owner report is uibcdf/molsysmt#448. The received CPU
routes use default or float64 ndarray weights, with no addon normalization or
scientific workaround. Eighteen structure readers/calculations are now received;
ten coordinate-changing exports remain pending. The course addon paragraph gains
only current receiving prose; other provider course changes are separately owned.
Overall uibcdf/molsysviewer#264 / uibcdf/molsysmt#421 remain partial, and local
source receiving does not authorize publication or imply completed exact-head CI.


The native scientific owner subsequently committed 5710cc0cff1f3f468823699104e51e6fe029c3b2 and closed
uibcdf/molsysmt#444 and uibcdf/molsysmt#445. This reconciles the earlier local
receiving without rewriting its original hash-scoped evidence. The pending PCA
weight-container defect stays under uibcdf/molsysmt#448. Addon-head CI remains
separate from the native commit and the local applicable regression.

The five newly received readers (minimum distances, neighbors and the three
structural analyses) are integrated in provider main at
`5f1411ac319d10f510c2ba305fb80aeed9825ef4`, over the native scientific fixes and
synchronized integration guides. This head includes the new analysis file in
hosted smoke. Host reconciliation passes 276 reporting/link guards and the
generated-index check; provider guide validation passes. Exact new-head hosted
CI is pending at integration, without a duplicate dispatch or package rebuild.

## Exact provider-head CI completed — 2026-10-24

Provider `5f1411ac319d10f510c2ba305fb80aeed9825ef4` passes all six applicable
hosted checks. [Smoke 40133538822](https://github.com/uibcdf/molsysmt/actions/runs/40133538822)
passes the native bounded tier (499 cases) and the bound-addon tier (439 cases),
with no failures, errors or skips in either summary. Its command includes
`test_structure_analysis_tools.py`; the installed test environment provisions
MDTraj and RDKit. Import, API stability, docstrings, forms and Rust-runtime checks
also pass. Dependency contract 40133538774, Ruff 40133538846, guide integrity
40133538992, publication governance 40133539039 and suite policy 40133539191 pass.

The first final gh-run-receptor request did not execute because automatic
permission review timed out. Native read-only GitHub inspection and the original
job log independently confirm success; this is not a receptor or test failure.
The log is retained locally at `/tmp/msm-addon-5f1411-smoke.log`, SHA-256
`fa7aa78dd7c9b5b4ec930373d460e13c8613df41a24d4a97c51c319889f4b747`. No rerun,
publication dispatch, package reconstruction, version freeze or promotion was
performed. The new PCA weight-container report uibcdf/molsysmt#448 remains
separate; the qualified default/float64-array CPU routes are unchanged.


## Translation and PCA weight repair received — 2026-10-24

The explicit structure.translate wrapper preserves native defaults and returns,
including independent in_place=False output. In-place calls add only keyword-only
update_view=True over the existing coordinator. Family preflight resolves retained
target/selection/structure scope and active-edit exclusion; native science owns
displacement, broadcasting and publication. Independent results are not adopted.
No host runtime, protocol, alternate scientific calculation or full scientific
recovery snapshot is added.

Targeted receiving passes 35 translation cases and 79 structural-analysis cases.
The one applicable 1274-case regression records 1268 passes and six failures from
the obsolete assertion that translate must be absent. The expected public
inventory was updated; all 89 cases in the two affected files pass, including
all six original failures. The full local suite was not repeated. Original
JUnit digests and source snapshots distinguish the initial run and focused
correction; they are not mislabeled as a single green full-suite run. Runtime
scientific/addon files remain fixed during that initial run; only the generated
version module changes. Ruff and 23 guide blocks/105 native-context docstring
examples pass. Exact-head hosted CI remains a separate gate.

Independent displacement and weighted covariance references guard physical
values/units, source ownership, repeated/nonconsecutive axes and repaired PCA
containers/dtypes from 306e91dda (uibcdf/molsysmt#448). Native setter invalidation
preserves unaffected named-analysis coverage. Tests retain scene handles, source
records and navigation, compose pending geometry/removal, and exercise real
transport failure after science with synchronization-only retry. Possible partial
publication becomes uncertain rather than implying rollback or repeat execution.

The authorized native report uibcdf/molsysmt#451 records center's partial-reference
target and in-place return inconsistency without Viewer. Center remains absent;
its scientific owner decides the supported population contract. Source now
provides eighteen structural readers/calculations plus one native coordinate
editor; nine coordinate-changing exports and the broader addon remain partial
under uibcdf/molsysmt#421 / uibcdf/molsysviewer#264. No package, public floor,
version freeze or release is implied.

Native translation and the extended PCA receiving are integrated in provider
`dcc2ca4e1e7a06f1abaed51dd8dd61933ba16933`. The clean exact-commit checkout passes
developer-guide validation and canonical queue-index checks independently of
concurrent file-copy work under uibcdf/molsysmt#450. The committed CI/manifest
hunks and issue index include only this receiving. Host reconciliation passes
276 reporting/link guards. Exact new-head CI remains pending at integration.


## Translation receiving CI completed on descendant head — 2026-10-24

Smoke 40142340045 on `dcc2ca4e1e7a06f1abaed51dd8dd61933ba16933` was cancelled
during the native test tier. GitHub and gh-run-receptor preserve cancellation
with unknown termination cause; it is not a passing result. The workflow uses
`cancel-in-progress: true`, and the subsequent provider push created the existing
replacement run. No cancellation, duplicate dispatch or rerun was requested here.

Descendant `04be76b63fa09cc9713ff20c7c78c46f855df817` retains the translation/PCA
addon sources and tests unchanged, adds the native file-copy repair, and extends
the native bounded CI tier with its guards.
[Smoke 40142480213](https://github.com/uibcdf/molsysmt/actions/runs/40142480213)
passes 655 native cases and 509 bound-addon cases, with no failures, errors or
skips in either summary. The original command includes both
`test_structure_analysis_tools.py` and `test_structure_transform_tools.py`.
Dependency contract 40142480167, Ruff 40142480155, guide integrity 40142480154,
publication governance 40142480426 and suite policy 40142480388 also pass. This
qualifies that descendant source head, not a completed smoke run on its parent.

The original job 121016921506 log is retained at
`/tmp/msm-addon-04be76-smoke.log`, SHA-256
`bb0d3f2490265bc782cf3b60a68e00a801f58211da28eb172c097cc494f83ee1`.
Native GitHub metadata and log summaries agree with gh-run-receptor's successful
offline replay. Its initial inspect found an already-existing cache bundle;
replay used that bundle without overwriting it. No package qualification, public
publication or change to the pending center report uibcdf/molsysmt#451 is implied.


## Rotation and reflection received — 2026-10-24

Explicit structure.rotate and structure.flip wrappers mirror native scientific
parameters, independent in_place=False outputs and in-place None returns. The
existing retained-axis coordinator owns synchronization; no Viewer runtime,
protocol or scientific normalization is added. Flip's keyword-only
skip_digestion controls addon validation only, because the native callable has
no declared flag. Native public validation remains active.

Independent Cartesian quarter-turn/plane references and inverse/involution and
distance invariants receive proper rotations and explicit-unit-normal reflections.
Matrix lists, strided/read-only per-structure stacks, per-atom stacks and actual
SciPy Rotation objects retain native behavior. nm/angstrom/pm contexts, repeated
and nonconsecutive atom/structure axes, untouched boxes and exact edited-structure
interaction invalidation are exercised with real bundled views. Deferred mixed
rotation/translation/removal/reflection retains scene handles, selections, source
accounting and navigation. A real transport interruption after completed science
is recovered by synchronization without executing the transformation twice.

The focused transform file passes 93 cases. The single applicable regression
passes all 733 cases, with zero failures/errors/skips. Scientific/addon source
hashes remain fixed during the regression; only the generated version module
changes. Ruff check/format and 24 guide blocks/110 native-context docstring
examples pass. Original JUnit digests, scope and before/after source snapshots
are retained in the provider's rotation receiving record. Host reporting/link
checks pass 280 cases. Exact committed-head CI remains a separate pending gate.

Native flip independently rejects vector=None before its implementation fallback;
nonunit vectors are not normalized and change distances, while a zero vector is
accepted as a no-op. This receiving certifies only explicit unit normals and
retains the defects visibly in runtime help and owning documentation. The addon
supplies no hidden alternate formula. Center stays absent pending
uibcdf/molsysmt#451. Twenty-one structure tools are now available in source:
eighteen calculations and three coordinate editors; seven reviewed edits and
the broader API/panels remain partial under uibcdf/molsysmt#421 and
uibcdf/molsysviewer#264. This does not qualify installed artifacts or authorize
any tag, release or public promotion.


Provider integration is committed at
`fd2b28a1d4f299466964fd0bf69f5358973b7af4`. Its clean exact-commit checkout
passes developer-guide and canonical index validation, excluding the concurrent
native center report/test edits. The host requires no runtime changes. Hosted
CI on this source head remains pending at integration.


## Exact rotation/reflection provider-head CI completed — 2026-10-24

All five applicable hosted checks pass for
`fd2b28a1d4f299466964fd0bf69f5358973b7af4`.
[Smoke 40143949434](https://github.com/uibcdf/molsysmt/actions/runs/40143949434)
passes 655 native bounded-tier cases and 567 bound-addon cases, with no failures,
errors or skips in either summary. The command includes the extended
`test_structure_transform_tools.py`. Ruff 40143949368, guide integrity
40143949534, suite policy 40143949630 and publication governance 40143949637
also pass. This is the applicable source-head campaign; no extra matrix or
installed-artifact qualification was dispatched.

gh-run-receptor's successful terminal report agrees with native GitHub metadata
and the original job 121021255617 log. The log is retained at
`/tmp/msm-addon-fd2b28-smoke.log`, SHA-256
`c41479e63d7515a4ad5d77832eb7990159274f7a68c5716e1858656940bf4f9c`.
These passing qualified-input tests do not clear the native default/nonunit/zero
normal reflection findings above. Their owning issue draft is prepared, and the
explicit offer to open it awaits the maintainer's answer. No native scientific
fix, package publication or completion of the broader addon is inferred.


## Native rigid fitting and sequence alignment received — 2026-10-24

Explicit structure.least_rmsd_fit and structure.least_rmsd_align preserve native
scientific signatures, independent defaults/results and in-place None returns.
Only keyword-only update_view is added over the existing geometry coordinator.
Fit anchors and moved populations remain distinct; sequence-derived alignment
moves whole selected components. Caller-owned references remain stable inputs,
without locking or synchronizing another view. Independent outputs and conversion
stay in Python; native setters own exact edited-structure analysis invalidation.
No alternate correspondence, fitting, periodic reimaging or host runtime is added.

Independent Cartesian poses protect physical values, partial and whole-component
movement, reference indices and mixed-unit native reference forms. Repeated and
nonconsecutive structures, native CPU precision, cached facade/replacement,
source/scene identities, pending mixed edits and actual transport failure are
received. Synchronization-only retry preserves coordinate storage; an exception
after a real scientific publication enters uncertain state instead of rollback
or repeated science.

The final focused file passes 49 cases. The single 956-case applicable regression
records 952 passes and four failures from a historical assertion that
least_rmsd_fit must still be absent. Only that inventory expectation was corrected;
all 85 cases in the two affected files then pass, explicitly including all four
original failing nodes. The full local suite was not repeated or relabeled green.
Initial fixture corrections and the native numeric-selection reproduction retain
separate original JUnits in the provider's fitting receiving record.

Concurrent native center/get_center and related scientific/documentation work was
present in the local tree. Watched hashes record center.py and generated version
changes during regression; bound-addon/fitting-test sources remain fixed. The
run is scoped working-tree evidence, not one clean immutable native head. Other
native edits and shared-page hunks are excluded from this integration. Exact
committed-head hosted CI remains a separate gate. Ruff and 25 guide blocks/114
native-context docstring examples pass; host reporting/link checks pass 280 cases.

The authorized native reports uibcdf/molsysmt#452 and uibcdf/molsysmt#453 record
None-reference failure and numeric atom/group-index confusion in least_rmsd_align.
Its received route uses explicit references and MolSysMT expression selections;
no silent reference replacement or index-to-expression rewrite is introduced.
Native least_rmsd_fit's implicit self-reference is received separately. Optional
GPU forwarding is not GPU qualification. Earlier reflection limits and the
unreceived center under uibcdf/molsysmt#451 remain separate. The source facade now
exposes twenty-three structure tools: eighteen calculations and five coordinate
editors, with five other reviewed edits and broader coverage/panels pending under
uibcdf/molsysmt#421 / uibcdf/molsysviewer#264. No installed package qualification,
public floor, tag, release, version freeze or promotion is implied.


This receiving is integrated in provider
`5afb557eb6f9304ab48e2df2b6c2d1a0be000b77`. A clean exact-commit checkout passes
developer-guide and canonical queue-index validation. Only the fitting-related
course paragraph, manifest description, workflow addition and generated #452/#453
index delta were staged from shared files; unrelated native-center hunks remain
local to their owner. Exact hosted CI is pending at integration.


## Fitting receiving CI completed on descendant head — 2026-10-24

Smoke 40147023405 on `5afb557eb6f9304ab48e2df2b6c2d1a0be000b77` was cancelled
during toolchain provisioning. GitHub and gh-run-receptor retain unknown
termination cause; the workflow declares cancel-in-progress, and a subsequent
native-owner push created the replacement campaign. The cancellation is not a
passing result; no manual cancellation or duplicate dispatch was requested here.

Descendant `5814dc534cecf179df8bf8f8009c8e21f1593c6e` preserves all bound-addon
sources and tests from the fitting commit unchanged. It separately integrates
the owner's center/get_center contract and related callers/docs, and adds native
center/documentation guards to the bounded CI tier. Native uibcdf/molsysmt#451
is closed; receiving its redesigned center wrapper remains a separate addon task.

[Smoke 40147106374](https://github.com/uibcdf/molsysmt/actions/runs/40147106374)
passes 853 native cases and 616 bound-addon cases, with no failures, errors or
skips in either summary. Its command includes `test_structure_fitting_tools.py`.
Dependency contract 40147106336, Ruff 40147106353, guide integrity 40147106351,
suite policy 40147106563 and publication governance 40147106623 also pass. This
qualifies that descendant source head; it does not relabel the cancelled parent
smoke or the original locally failed inventory assertion as successful.

gh-run-receptor's successful terminal report agrees with native GitHub metadata
and original job 121030682024. The original log is retained at
`/tmp/msm-addon-5814dc-fitting-smoke.log`, SHA-256
`526d3774e0575a995db02ce9a07ac9df2563cfc0eefd4081de9fcc8be0ee4390`.
Native alignment limitations under uibcdf/molsysmt#452 / uibcdf/molsysmt#453 remain
open and explicit. No installed qualification, package reconstruction, version
freeze or public publication is implied.


## Explicit native centering received — 2026-10-24

The bound structure.center mirrors the new native moving/source/initial-target
contract, with source containment, source-only weights, physical destination
units, repeated-scope rules and retired-name rejection. Keyword-only update_view
is the only addition. Native computation, independent default/output ownership,
in-place None returns and edited-structure interaction invalidation remain in
MolSysMT. The existing coordinator retains scene identities and composes pending
edits; no centroid calculation, periodic preparation, molecular snapshot or host
runtime is introduced.

Sixty-eight focused cases pass on real bundled views. The single applicable
regression runs in an isolated checkout based on
99cb83107, applying only the centering reception: **1007 passed**, no failures,
errors or skips, and no watched source changes during execution. Import-origin
assertions confirm isolated Python sources; the existing in-environment native
Rust extension is reused and its path/digest recorded. This is source evidence,
not a new solver installation or compiled-artifact qualification.

Independent weighted/geometric means, coordinate displacements and rigid pair
vectors cover units, defaults, mass weights, repeated atoms and structures,
point/per-structure destinations and overlapping/disjoint/contained initial
targets. Tests distinguish an initial destination snapshot from a final-center
constraint, retain untouched coordinates/box and native named-analysis scope,
exercise real transport interruption, and reject invalid populations/targets
without publication. Deferred center/removal/translation retains scene/source
identities and navigation; synchronization never repeats the science. A real
native publication followed by a pipeline exception becomes uncertain.

Ruff check/format passes six Python files. Twenty-six guide blocks and 120
native-context docstring examples pass. Host reporting/link checks pass 280
cases. Original JUnits, import origins and source snapshots are retained in the
provider's centering receiving record. The native owner separately integrates
alignment repairs in a38c00d19; their scientific/admission/docs changes are
preserved when applying this reception. Exact integrated-head CI remains a
separate gate, and the full local regression is not repeated.

At the maintainer's explicit request uibcdf/molsysmt#451 was reopened with the
missing closure-traceability appreciation; its scientific fix in 5814dc534 and
archived evidence remain accepted. Reopening does not block this addon work or
reopen its numerical diagnosis. Native uibcdf/molsysmt#454 documents the separate
executed course-preparation correction. The facade now has twenty-four structure
tools: eighteen calculations and six coordinate editors, with four reviewed
geometry editors and broader namespaces/task panels still pending under
uibcdf/molsysmt#421 / uibcdf/molsysviewer#264. No public floor, version freeze,
release, package reconstruction or promotion is implied.


The bound centering reception is integrated in provider
`fc2936bf9efd198f02f1d195107e5a5e6f62d13b`, preserving parent a38c00d19's
separate native alignment repairs. A clean exact-commit checkout passes
developer-guide and canonical index validation. No host runtime changed.
Hosted qualification of this integrated head remains pending at integration.


## Exact integrated centering-head CI completed — 2026-10-24

All six applicable hosted controls pass for
`fc2936bf9efd198f02f1d195107e5a5e6f62d13b`.
[Smoke 40150164745](https://github.com/uibcdf/molsysmt/actions/runs/40150164745)
passes 1018 native bounded-tier cases and 696 bound-addon cases, with no failures,
errors or skips in either summary. The command includes
`test_structure_center_tools.py`. Dependency contract 40150164749, guide integrity
40150164737, publication governance 40150165026, Ruff 40150164740 and suite policy
40150164976 also pass. The initial scheduling delay had runner_id=0; no manual
cancellation, rerun or duplicate dispatch was performed.

gh-run-receptor's successful terminal report agrees with native GitHub metadata
and original job 121039854054. The original log is retained at
`/tmp/msm-addon-fc2936-center-smoke.log`, SHA-256
`3f198d372b2520eae7ed99b02fa27334e04c1c44ef7282c9359c684463d10ba8`.
This qualifies the exact integrated source head, including the independently
owned alignment repairs inherited from a38c00d19; it does not substitute for
installed-artifact or full supported-platform qualification.

The maintainer-requested reopening of uibcdf/molsysmt#451 is confirmed at
https://github.com/uibcdf/molsysmt/issues/451#issuecomment-6391625013. It remains
open for its missing closure comment; no scientific regression or revocation
of 5814dc534's archived centering evidence is asserted. The new wrapper is
received under uibcdf/molsysmt#421 / uibcdf/molsysviewer#264, whose broader scope
remains partial. Tags, packages, public floors and promotions are unchanged.


## Single-structure displacement receiving — 2026-10-25

The provider implements structure.move_away through the existing retained-axis
coordinator with native defaults/returns and explicit reference inputs. No host
runtime changes are required. The namespace exposes 25 structure tools:
18 calculations and seven coordinate editors. align_principal_axes and the two
dihedral editors remain pending; broader namespaces/panels and installed
qualification are separate.

The focused guard tests/molsysviewer_molsysmt/test_structure_move_away_tools.py
in the provider passes 38 cases with independent NumPy displacement oracles.
It covers weighted source/reference centers, both modes, non-default unit policies,
copy/in-place ownership, current-primary rebinding, selected-structure analysis
invalidation, scene maps and synchronization retry without repeating science.
The native all-default/degenerate-direction route remains unqualified under
uibcdf/molsysmt#456; multi-structure explicit rejection after partial publication
is tracked under uibcdf/molsysmt#457. Both are reproduced without Viewer and opened
with the maintainer's explicit authorization. No scientific workaround is added.
Broader regression, source identity and CI completion follow separately; no
package or release is implied.


### Completed local displacement qualification — 2026-10-25

The focused guard passes 38 cases. Local regression covers 1061 distinct cases
without a full-suite rerun: the first campaign passed 964, then was interrupted
(exit 2) in a documentary matplotlib Qt plt.show loop inherited from DISPLAY=:0.
The remaining 97 previously unexecuted cases pass with MPLBACKEND=Agg (exit 0).
Both original JUnits are preserved; this is composite evidence, not a single green
run. Scientific/addon source hashes and the compiled backend remain unchanged;
the developer packaging tests regenerate ignored molsysmt/_version.py metadata.
All 27 addon-guide blocks and 125 native-context doctests pass; Viewer
reporting/link guards pass 280 cases. Ruff and provider guide/index validation
pass. MolSysMT's source receipt is
`devtools/data/molsysviewer_tools_move_away_receiving_20261025.json`.
It retains JUnit digests, source/import origins, the native-only reproductions
and actual uncertain-state receiving of #457; sync_view refuses to bless the
partial write. These are not live Qt/window rendering observations.

The independently owned ArgDigest receiving commit 9135cee1fd29f8591d29d802562c34cc27c44353
is preserved as integration parent; its source tests/docs are not bundled as our
changes. Hosted exact-head qualification remains pending at this checkpoint.
No installed compatibility or release is asserted; #456/#457 require the
scientific owner's repair.


### Integrated displacement source — 2026-10-25

Provider a5fb4e2f0eac2c0b7139a8453122335b175d92e3 is pushed to main.
Its actual immediate parent is 9135cee1fd29f8591d29d802562c34cc27c44353,
which adds only three supported-inventory test assertions and preserves the
separate ArgDigest receiving. Clarification: the source receipt's
integration_parent field captured afd906b577d74ad574063efd3177ea16e833a088
at receipt preparation; that field is not the final immediate Git parent. The
concurrent supported-inventory test commit landed before the feature commit.
No scientific/addon source changed between local qualification and integration.
Both independent owner commits and the three unrelated generated-RST edits are
preserved. The exact source CI is now running; no manual heavy dispatch, package
publication or tag change is implied.


## Exact integrated displacement CI completed — 2026-10-25

All six applicable hosted controls pass for
`a5fb4e2f0eac2c0b7139a8453122335b175d92e3`.
[Smoke 40240550036](https://github.com/uibcdf/molsysmt/actions/runs/40240550036)
passes 1018 native bounded-tier cases and 734 bound-addon cases, with no failures,
errors or skips in either summary. The command explicitly includes the new
`test_structure_move_away_tools.py`. Dependency contract 40240549993, guide
integrity 40240549971, publication governance 40240550224, Ruff 40240549961 and
suite policy 40240550251 also pass. No duplicate/manual heavy campaign was launched.

gh-run-receptor's terminal PASS agrees with native GitHub metadata and original
job 121311208884. The original log is retained at
`/tmp/msm-addon-a5fb4e2f-move-away-smoke.log`, SHA-256
`e497c8ec510822b4619febf57c069a99b224fc75c5f3c8cb3280703facd15e86`.
The CLI required explicit escape-sequence permission to save the original log;
only sanitized summary lines were displayed. Native source qualification uses
the workflow's declared Viewer pin deaba4cbea43015859544b1b393ecbe02dd2ee19.
It is separate from local receiving against the current Viewer checkout and
from installed-artifact, full-platform or live-GUI qualification. The prior
receipt's pending-CI state describes preparation; this is its terminal closure.

uibcdf/molsysmt#456 and uibcdf/molsysmt#457 remain open, confirmed after CI.
They retain the two native reproductions and scientific acceptance criteria.
Single-structure nondegenerate displacement is received; the dangerous default/
zero-direction and partial multi-structure routes are not qualified by this
green source CI. Three structure editors and broader addon coverage remain
pending under uibcdf/molsysmt#421 / uibcdf/molsysviewer#264. No tag, package,
public dependency floor, promotion or publication changed.


## Principal-axis alignment and repaired displacement receiving — 2026-10-25

The provider adds explicit structure.align_principal_axes under the existing
retained-axis receiver. Native scientific parameters/defaults/returns remain
unchanged; keyword-only skip_digestion controls the addon only because the
native function has no bypass, and update_view controls projection only.
The namespace now exposes 26 structure tools (18 calculations, eight editors);
the two dihedral editors remain pending. No host runtime code changes.

The focused guard in tests/molsysviewer_molsysmt/test_structure_axes_tools.py
passes 73 initial cases plus two separately selected disjoint-population cases.
Independent NumPy covariance/eigenvalue, center, distance and signed-volume
checks cover geometric/inertial definitions, native weights, proper target row
bases, non-default units and repeated/nonconsecutive structures. Actual view
checks cover defaults/return ownership, clean and degenerate rejection,
scene/source correspondence, lifetime and sync-only recovery after a failed
transport. No GPU, molecular preparation, periodic reconstruction or box
transformation is added or qualified.

The scientific owner has closed uibcdf/molsysmt#456 / uibcdf/molsysmt#457 in
native e6677e4c6; current checks reject undefined directions and unsupported axes
before writes. Its native and real-view guards join this local regression.
The previous dated NaN/partial-write reproductions remain historical evidence,
not current unresolved-defect claims. uibcdf/molsysmt#451 also has its requested
administrative closing comment. Broader local and exact-head CI results follow
separately. Packages, floors, installed qualification and releases are unchanged.


### Completed local principal-axis qualification — 2026-10-25

The focused guard passes 73 cases plus two separately selected disjoint-fitting
cases. A single executed regression on fixed source 7b1604ec3 plus the owned
alignment patch passes 1299 cases, zero failures/errors/skips, in 272.85 seconds.
Scientific/addon source hashes do not change during execution. Generated ignored
version metadata is recorded separately; the existing Rust binary matches the
initial shared-checkout observation. No fresh backend build is claimed.
All 28 guide blocks and 138 native-context doctests pass; Viewer reporting/link
guards pass 280 cases. Ruff and isolated guide/index validation pass.

Source receipt: `devtools/data/molsysviewer_tools_axes_receiving_20261025.json`
in MolSysMT. It retains original JUnit digests, source/import origins, unit audits,
and the two failed runner preflights (no tests executed), rather than presenting
those attempts as passing campaigns. Documentary tests use MPLBACKEND=Agg, with
no claim of live Qt/window observation. Native #456/#457 guards are received;
concurrent scientific reflection work under uibcdf/molsysmt#460 is excluded from
this isolated local campaign and preserved in the shared checkout. Integrated
source identity and exact-head hosted CI follow separately. No release follows.


### Integrated principal-axis source — 2026-10-25

Provider `e568a62693619414fed6b237357e7c34f60e5736` is pushed to main,
with immediate parent `98b10ad2d` preserving the independently owned
uibcdf/molsysmt#460 reflection repair. Its staged files were kept separate from
our changes. The tested facade, geometry receiver and new guard match the fixed
local checkout; the shared documentation/tests retain the owner's reflection
changes. The source receipt distinguishes preparation/test base 7b1604ec3 from
the reviewed integration parent. Three unrelated generated-RST edits remain
untouched. Exact integrated-head hosted qualification is pending after push; no
manual matrix, package rebuild, floor, tag or publication is introduced.


## Exact integrated principal-axis CI completed — 2026-10-25

All six applicable hosted controls pass for
`e568a62693619414fed6b237357e7c34f60e5736`.
[Smoke 40252866723](https://github.com/uibcdf/molsysmt/actions/runs/40252866723)
passes 1258 native bounded-tier cases and 830 bound-addon cases, with no failures,
errors or skips in either summary. The original command includes the new
`test_structure_axes_tools.py` and the owner's `test_reflection_contract.py`.
Dependency contract 40252866773, guide integrity 40252866813, publication
governance 40252867247, Ruff 40252866956 and suite policy 40252867221 also pass.
No duplicate or manual heavy matrix was dispatched.

gh-run-receptor's terminal PASS agrees with GitHub metadata and original job
121348336519. The original log is retained at
`/tmp/msm-addon-e568a626-axes-smoke.log`, SHA-256
`12ee80a0cfa72e03c2e59f9f4470d515717b9553ed49d5e3e33f5ccddacba968`.
The original terminal escapes were saved only to that file; displayed summaries
were sanitized. Routine hosted receiving uses declared Viewer source
deaba4cbea43015859544b1b393ecbe02dd2ee19, distinct from local receiving against
the current checkout and from final installed-artifact qualification.

This qualifies the integrated source including the independently owned native
reflection repair 98b10ad2d under uibcdf/molsysmt#460: default z normals, scaled
nonzero normals and pre-write plane rejection are now exercised together with
the addon. The earlier isolated local regression intentionally excluded those
then-uncommitted changes; its 1299-case receipt retains that scope. Native
#456/#457 repair guards are included too. No scientific workaround was added to
the addon, and no new principal-axis defect was found.

The preparation receipt's pending-CI status is superseded by this terminal
source checkpoint. Two reviewed structure editors remain pending:
set_dihedral_angles and shift_dihedral_angles. Other namespaces, GUI panels,
all-platform/installed compatibility, dependency floors and releases retain
their separate scopes. Both 1.0 publications remain paused. The staged isolated
checkout is retained as dated receiving evidence; unrelated local work and
immutable artifacts are preserved.


## Dihedral editor source receiving — 2026-10-25

The provider implements set_dihedral_angles and shift_dihedral_angles with native
parameters/defaults/returns and explicit integration controls. Native graph cuts,
quartet order, blocks, angles and PBC remain scientific-owner behavior. Admission
declares retained axes and possible coordinate publication from system dimensions,
without inventing selection/syntax arguments or repeating block calculations.
No host runtime change is needed. The 28 current structure function exports are
now exposed: 18 calculations and ten coordinate editors. Complete exposure is
not complete scientific or installed-artifact qualification.

The focused real-view guard passes 61 cases with independent quaternion and
atan2 torsion references, unit policies, multiple quartets, repeated structures,
setter broadcasting/explicit blocks, triclinic/orthogonal periodic images,
missing-box fallback, native ownership/rejection and sync-only scene recovery.
Native reproduction shows nonfinite angle publication and explicit blocks ignored
by shift_dihedral_angles. Those routes remain unqualified; two owning reports
were offered and await maintainer authorization at this checkpoint. No silent
scientific correction is added in the addon. Broader local regression and exact
integrated-head CI follow separately. Other namespaces, GUI panels, compatibility,
public floors and releases remain pending.


### Completed local torsion qualification — 2026-10-25

The focused real-view guard passes 61 cases. One executed full applicable
regression on fixed bb6283ce7 plus the owned torsion patch passes 1469 cases,
zero failures/errors/skips, in 281.87 seconds. Scientific/addon source hashes and
the existing compiled backend do not change during execution. Generated version
metadata is recorded separately. All 29 guide blocks and 146 native-context
doctests pass; Viewer reporting/link guards pass 280 cases. Ruff and isolated
guide/index validation pass. Documentary plots use MPLBACKEND=Agg; this is not
live Qt/window qualification.

MolSysMT's source receipt is
`devtools/data/molsysviewer_tools_dihedrals_receiving_20261025.json`.
It retains original JUnit digests, source/backend hashes, native-only reproductions,
periodic-image quaternion checks and the status of the offered provider reports.
NaN reproduction is confirmed in both editors and copy/in-place modes. Explicit
blocks are ignored by native shifting. Those limitations remain unqualified;
reporting authorization is pending, not assumed. No molecular/scientific
workaround is introduced. Exact integrated-head source CI follows separately;
source exposure, scientific qualification and installed/public availability remain
separate claims. No release, tag or dependency-floor change follows.


### Integrated torsion source — 2026-10-25

Provider `8511e910d8acccc4497f440fdacd76d5c4fcf096` is pushed to main on the reviewed bb6283ce7 baseline.
The staged tree was verified identical to the isolated reviewed tree before
commit. Three unrelated generated-RST edits and all independent owner commits
are preserved. Source wrappers now expose the reviewed complete structure
namespace, with the native nonfinite-input and explicit-block shifting findings
still unqualified and reporting authorization pending. Exact-head automated
qualification follows; no package, floor, tag or release changes.


## Exact integrated torsion CI completed — 2026-10-25

All six applicable hosted controls pass for
`8511e910d8acccc4497f440fdacd76d5c4fcf096`.
[Smoke 40274546653](https://github.com/uibcdf/molsysmt/actions/runs/40274546653)
passes 1258 native bounded-tier cases and 891 bound-addon cases, with no failures,
errors or skips in either summary. Its command explicitly includes the new
`test_structure_dihedral_tools.py`. Dependency contract 40274546617, guide
integrity 40274546650, publication governance 40274547092, Ruff 40274546680 and
suite policy 40274547023 also pass. No duplicate/manual heavy matrix was launched.

gh-run-receptor's terminal PASS agrees with official GitHub metadata and original
job 121414393639. The original log is retained at
`/tmp/msm-addon-8511e910-dihedrals-smoke.log`, SHA-256
`1e8842b3d5bea26fb8ab8e39870eeaf818afe3cd0230ac0e5dabcf07f4af4a51`.
Original terminal escapes were saved only to the file; displayed summaries were
sanitized. Routine hosted receiving uses the declared Viewer source pin
deaba4cbea43015859544b1b393ecbe02dd2ee19. This is distinct from local current-host
receiving and final installed/all-platform qualification.

All 28 reviewed structure function exports are now explicitly available in the
source facade. The new torsion receiver adds no graph cut, rotation formula,
argument substitution or automatic scientific preparation. The 61-case guard
covers finite valid routes, explicit setter blocks, periodic images, ordinary
rejections and managed scene recovery. This green source CI does not qualify
nonfinite angular edits or the explicit-block shifter route. Those findings
remain confirmed in the native-only audit, with provider-report authorization
pending at this checkpoint. Proposed issue bodies are prepared locally; no
GitHub issue was opened without a reply. The pending question remains separate
from completed implementation/validation.

The receipt's pending-CI state described preparation and is superseded by this
terminal source checkpoint. Other namespaces, GUI panels, scientific repairs,
installed package compatibility, public floors and releases remain separate.
Both 1.0 publications remain paused. The fixed receiving checkout and original
evidence are retained; unrelated local work and immutable artifacts are preserved.


### Native torsion reports filed — 2026-10-26

The maintainer-directed continuation authorizes the two prepared reports.
Duplicate checks find no equivalent open or closed issue. uibcdf/molsysmt#461
tracks explicit blocks ignored by native shift_dihedral_angles;
uibcdf/molsysmt#462 tracks NaN angular edits publishing nonfinite coordinates in
both native editors and both output modes. The native scientific source hashes
still match the original receiving audit. Their reports require owning pytest
guards; no scientific correction is added to the addon. The previous dated
pending-authorization notes retain their historical scope. Full scientific
receiving of those routes waits for provider repair and new evidence.

### Periodic-box expert tools — 2026-10-26

The provider adds ten explicit `pbc` queries/factories without a host runtime
change. Only `has_pbc` binds the current primary, including pending box edits.
Nine explicit-input utilities require only a live owning view, preserve native
quantities/rounding/shape semantics and do not assign a box or adopt a result.
Native methods without a skip parameter retain ordinary public validation.
Independent references cover row-vector norms, dot-product angles, determinants,
analytical volume and factory metric geometry across length/angle unit policies
and reordered/repeated box observations. All 33 specific cases pass; 31 guide
blocks and 158 inherited native docstring examples pass. The one broader isolated
addon/native-PBC/packaging regression passes 1,077 tests in 298.19 seconds, with
no failures/errors/skips or source/backend mutation. Host reporting/link checks
pass 280 cases. Provider 9061e21494a1f50c1b4f5126edc4e938dbb0b2c2 is pushed
to main, integrating the independently committed ParmEd repair parent 37ca03de9.
The local receiving checkout remains fixed at c7fb92a62 plus delivered PBC files;
its native PBC hashes agree with the integrated parent. All six original
exact-source controls pass; smoke 40386788168/job 121797066424 records
1,258 native and 924 addon cases, including all 33 PBC cases. Dependency
40386787152, Ruff 40386787130, guide integrity 40386787075, suite policy
40386788769 and Conda governance 40386789041 also pass. GH Run Receptor
confirms GitHub terminal success. The original log is
`/tmp/msm-addon-9061e214-pbc-smoke.log`, SHA-256
`e5d076fbd4752f89261148c8a93251d21df8f538d861d73cf67d43b1e42fdd10`.
The pre-CI local receipt remains provider-owned under uibcdf/molsysmt#421;
this terminal evidence supersedes its pending-CI status. No host runtime is added.

Two limitations stay visible: the native declared default
`get_box_from_lengths_and_angles(..., box_angles=None)` rejects, and the
Biophysics course's PBC module requests an absent membrane H5MSM demo key.
Reports were offered and await maintainer authorization. The latter is another
occurrence of the demo-source mistake fixed for PCA under uibcdf/molsysmt#449;
that closed issue did not cover this PBC module. Explicit angles are received;
wrapping/unwrapping, GUI tasks and installed qualification remain separate.

### Host closure audit tail — 2026-10-26

Host documentation head aacf425279ccb5c142391a983564bc443dbaba5b triggers
Core E2E 40388498107, which fails before browser execution at npm audit.
The fresh public advisory GHSA-27r3-jxmh-p828 covers locked body-parser 2.3.0;
it is distinct from the earlier advisory set closed under uibcdf/molsysviewer#242.
No browser result is claimed for that stopped execution. Its original job log
is `/tmp/msv-pbc-host-close-e2e.log`, SHA-256
`b2c2324611006461572c2410391fdae23ae50550ac57afd515e2af0d2a21c58b`.

A minimal lockfile-only repair moves body-parser to the patched 2.4.0 and its
required qs to 6.16.1. All other locked package entries, Mol* and direct package
metadata are unchanged. npm ci succeeds, the corrected lockfile's live audit
reports zero vulnerabilities at every severity and all 332 JS unit cases pass
without skips. Hosted validation of this correction remains pending at
this checkpoint. An owning issue was offered and awaits maintainer authorization;
no new report is filed without that answer. Original PBC provider source CI
9061e2149 remains six controls green with its separate scope.

Advisory: https://github.com/advisories/GHSA-27r3-jxmh-p828

### Follow-up reports authorized and filed — 2026-10-26

The maintainer authorizes all three offered reports. uibcdf/molsysmt#465 owns
the native default-angle contract; uibcdf/molsysmt#466 owns the remaining
Biophysics PBC course fixture. uibcdf/molsysviewer#266 records the new
body-parser advisory, the already delivered lockfile repair and the offline
known-range guard extension. These explicit report identities supersede the
earlier pending-authorization notes. Scientific repairs remain with MolSysMT;
Viewer closes its own advisory only after the required receiving evidence.

The #266 offline guard rejects the new observed 2.x advisory range; two focused
cases and 286 combined guard/reporting/link cases pass. npm audit is clean and
332 JS cases pass after the locked repair 5246d409. Its hosted audit step has
succeeded, but original Core E2E 40389716226 and broader source qualification
remain in progress/queued; #266 stays partial. Qt experimental 40389716287
fails transport/WebGL observations and is retained separately, not counted as
a passing core result. No rerun, cancellation or duplicate dispatch is made.

### Host advisory receiving completed — 2026-10-26

uibcdf/molsysviewer#266 is resolved in source: fix 5246d409, known-range guard
4be459a4 and exact-head Core E2E 40391698362 pass with clean live audit and
44/44 suites. The [archived record](../archive/body_parser_compressed_request_advisory.md)
preserves original logs/digests and explicit boundaries. Main CI 40391698358
and Python-3.14 source pair 40391697507 fail only the three already tracked
warning-strict documentation pages with the historical MolSysMT/pandas
composition (uibcdf/molsysmt#431); experimental Qt remains separate. Neither
all-green source CI nor corrected-public-package receiving is claimed. Provider
issues uibcdf/molsysmt#465 and uibcdf/molsysmt#466 remain open for native box/default and course repairs.

### Periodic coordinate-edit source receiving — 2026-10-26

The provider adds explicit pbc.wrap_to_pbc, pbc.wrap_to_mic and pbc.unwrap
wrappers, preserving the current primary, scientific parameters/defaults and
independent/in-place outputs. The existing private coordinate receiver now
resolves admitted module/name pairs, retaining structure's original default.
It preserves scene/source identities, serializes molecular writes, defers scene
projection when requested and retries reconciliation without scientific replay.
The addon introduces no lattice kernel, covalent reconstruction or centering.

All 94 focused cases pass against independent bounded lattice enumeration,
primitive-cell formulas and temporal-continuity references across nm/angstrom/pm,
ordered nonconsecutive/repeated scopes, atom-wise/component modes and native
ownership. Four periodic guide blocks and twelve inherited PBC docstring
examples pass. A broader isolated addon/PBC/packaging regression remains active
at this checkpoint. Other developers' scientific torsion work is preserved;
this local receiving snapshot does not silently certify their changed source.

The maintainer authorizes uibcdf/molsysmt#467: both native wrapping tools rebind
the centered in-place target to a detached copy and leave the original intact.
Four native-only centered/uncentered controls reproduce it. The addon rejects
center_of_selection with in_place=True before effects; independent centered
output remains received. This is an explicit integration limit pending owning
repair, not a scientific workaround. Issues uibcdf/molsysmt#465 and
uibcdf/molsysmt#466 retain their separate native/default and course scopes.

The isolated PBC edit regression completes 1,171 cases in 371.30 seconds with
zero failures/errors/skips and no scientific/addon source mutation. Existing
native extension bytes were copied into that checkout and remain unchanged,
protecting the measurement from concurrent owner work. Four PBC guide blocks
and twelve inherited PBC docstring examples pass; all four course code-cell
sequences are preserved by the prose-only links. The provider receipt retains
the exact tested snapshot and does not substitute for integrated-head CI.

The provider delivery is 4590545fd2c843f5823a717d33ebe7ba459cce2e, integrating
owning torsion parent 6f6ed6bf1. Its 198-case focused PBC/dihedral receiving
passes after the help correction; PBC native source hashes still match the
frozen 1,171-case snapshot. All source fields and original logs remain in the
provider receipt. Initial exact-head checks pass 5/6, with smoke 40408393902
in progress. The public-baseline pandas gap remains separate, as does
experimental Qt. Both 1.0 publications and package qualification remain paused.

### Integrated periodic-editor source CI completed — 2026-10-26

Provider 4590545fd2c843f5823a717d33ebe7ba459cce2e passes all six original
controls. Smoke 40408393902/job 121871993740 passes 1,576 native and 1,028 addon
cases with no failures/errors/skips. Dependency 40408393948, Ruff 40408393648,
guide integrity 40408393764, suite policy 40408394283 and Conda governance
40408394299 also pass. GH Run Receptor confirms GitHub terminal success.
The original log is `/tmp/msm-addon-4590545f-pbc-edits-smoke.log`, SHA-256
`1259ef82c610582f174a5ec91cec1dc6f9ec3ad84453025129e4c37a2cd30cb4`.

This supersedes the earlier pending producer-CI status and complements, rather
than relabels, the frozen 1,171-case and integrated 198-case local observations.
The producer incorporates 6f6ed6bf1's native torsion repairs and the corrected
addon help. The routine workflow host pin retains its scope; Viewer runtime
code is unchanged by this delivery. Native uibcdf/molsysmt#465,
uibcdf/molsysmt#466 and uibcdf/molsysmt#467 remain separate limits. Viewer
public-baseline pandas receiving under uibcdf/molsysmt#431 and experimental
Qt are not described as green by this result. Installed artifacts, dependency
floors and both 1.0 publications remain separate and paused.


### First physchem property slice received locally — 2026-10-26

Provider 2b777e554e7b382453ba0e2752fe726406f2dcab adds seven explicit property
readers: get_mass, get_charge, get_atomic_radius, get_electronegativity,
get_hydrophobicity, get_polarity and get_transmembrane_tendency under
view.addons.molsysmt.physchem. Their primary is resolved through the existing
serialized reader. Native signatures/defaults, validation, scientific definitions,
units and containers remain native; no assignment, coloring, implicit preparation,
adoption or scene update is added. No host runtime changes are needed.

Local receiving passes 109 focused and one 1,272-case scoped regression in
356.98 seconds with no failures/errors/skips. All 3,034 audited Python sources
and the frozen existing backend remain unchanged. The native baseline is
e395e52646dab2ecb480d3d67aa7254be99b8524; live scientific/addon sources match
the frozen snapshot. One new user-guide example runs. The provider receipt
`devtools/data/molsysviewer_tools_physchem_properties_receiving_20261026.json`
under uibcdf/molsysmt#421 records exact hashes, arguments, native-only audits,
7 received / 23 pending exports and independent references versus parity.

References include elemental constants, hierarchy mass sums, diverse protein
amino-acid values, all 15 hydrophobicity definitions, both polarity and both
transmembrane definitions, ProtOr and explicit OpenMM charge on a single-frame
capped peptide. Lifecycle/replacement, selection order/repetition, empty atomic
populations, pending scientific reads, named analyses and scene retention are
covered. Tabulated group charge is distinct from force-field partial charges.
Native OpenMM mass on MolSys remains unsupported; multi-frame periodic charge
conversion is rejected without silently choosing a structure.

Maintainer-authorized native reports uibcdf/molsysmt#470 and uibcdf/molsysmt#471
separately own lost selector syntax and inconsistent unsupported element levels.
Only actual atom/group table scopes and the received mass/charge hierarchies
are qualified. The addon adds no selection translator or aggregation formula.
The full physchem module, panels, installed artifacts, dependency floors and
both 1.0 publications remain pending or paused. Committed-head CI remains a
separate gate after this local source observation. The existing historical-public
backend pandas gap and experimental Qt are unchanged by this delivery.

At the first committed-head inspection, five provider controls pass:
Ruff 40413403765, dependency contract 40413403966, developer guide 40413403822,
suite policy 40413404345 and Conda governance 40413404537. Original
[smoke 40413404006](https://github.com/uibcdf/molsysmt/actions/runs/40413404006)
remains in progress; GH Run Receptor reports PENDING. This is not an all-green
CI claim. Viewer receiving-document guards pass 286 cases.

The preceding Viewer checkpoint 84b08909 completes Core E2E
[40410125887](https://github.com/uibcdf/molsysviewer/actions/runs/40410125887)
with 44/44 suites, confirmed by GH Run Receptor and the original log
`/tmp/msv-84b08909-core-e2e.log`, SHA-256
`ae60e0baee457325c6126a4a5233163eefa9da649d998dbd2b6e5121054102a7`.
This closes that documentary-checkpoint browser observation, not the separate
historical-public-backend Python or experimental Qt gaps.


### Physchem source CI completed — 2026-10-26

Producer 2b777e554e7b382453ba0e2752fe726406f2dcab passes all six original
controls. [Smoke 40413404006](https://github.com/uibcdf/molsysmt/actions/runs/40413404006),
job 121889543344, passes 1,576 native and 1,137 addon cases with no failures,
errors or skips. Ruff 40413403765, dependency 40413403966, developer guide
40413403822, suite policy 40413404345 and Conda governance 40413404537 pass.
GH Run Receptor confirms terminal success. Original log
`/tmp/msm-addon-2b777e55-physchem-smoke.log` has SHA-256
`64a00b665449213d4daf86a79122c8b3683310ced10b64cac452c57ebc058983`.

This supersedes the pending-CI status in the immutable local physchem receipt;
it does not relabel local source evidence as installed qualification. Native
uibcdf/molsysmt#470 and uibcdf/molsysmt#471 remain open limitations. The 23
remaining physchem exports, panels, installed artifacts, dependency floors and
both 1.0 publications retain their separate scope. Concurrent native periodic
repairs are not part of this exact producer. No host runtime change is needed.


### ProtOr/reference tables and repaired PBC receiving — 2026-10-26

Six explicit physchem wrappers add get_protor_atom_type, get_protor_vdw_radius,
get_surface_area, get_volume, get_area_buried and get_buried_fraction. They use
the existing serialized primary reader, return native arrays/lists/quantities
and add no chemistry preparation, assignments, coloring or scene update.
get_volume adds only addon-owned keyword digestion; get_area_buried gains no
invented native syntax parameter. Thirteen of thirty reviewed physchem exports
are exposed, with 17 pending. The 67 new focused cases pass.

The same receiver removes its temporary centered-in-place rejection after native
d7c82e92f repairs PBC ownership. Twenty-four focused cases pass independent
weighted-center/lattice references, native parity, nm/angstrom/pm, repeated
structure axes, trusted/ordinary digestion, exact named-analysis invalidation,
primary owner retention and deferred synchronization. Native omitted/None box
angles now delegate to orthogonal construction, without addon angle synthesis.
The repaired native course/dictionary axes retain their owning source evidence
under uibcdf/molsysmt#465 / uibcdf/molsysmt#466 / uibcdf/molsysmt#467 / uibcdf/molsysmt#472.

Broadened native selector/element observations remain within the authorized
uibcdf/molsysmt#470 / uibcdf/molsysmt#471 themes. The maintainer separately authorizes
uibcdf/molsysmt#473: the raw Collantes surface list is not certified here as an
nm-squared quantity. Raw table numeric receiving is distinguished from physical
unit qualification or actual conformational SASA/volume. The four owning course
notebooks retain every existing code cell/output; only conceptual addon notes
are added. These prose changes do not qualify legacy scientific examples.

The combined regression is isolated on d7c82e92f plus explicitly owned addon
changes, protecting it from concurrent scientific-owner edits. Source hashes,
arguments and terminal evidence will be retained in the provider receipt under
uibcdf/molsysmt#421. Committed-head CI and installed artifacts remain separate.
No Viewer runtime, public floor, package, tag or 1.0 publication changes here.


Producer 3c2dfcf651e2b6a8505cd7d88b38686811079f4a is committed and pushed. The single full
local attempt reports 1,726 passes and ten failures, all caused by a temporary
get_transmembrane_tendency call altered while expanding the namespace. That
call is restored; all 329 cases in the four affected files then pass. No second
clean full local run is claimed. Existing native-parity/reference guards catch
the regression. The committed-source whole addon CI is the final post-fix gate.

The [immutable provider receipt](https://github.com/uibcdf/molsysmt/blob/3c2dfcf651e2b6a8505cd7d88b38686811079f4a/devtools/data/molsysviewer_tools_physchem_tables_receiving_20261026.json)
records both outcomes, source hashes and the exact frozen parent. Five PBC guide
blocks, 33 native docstring examples and the new property block execute. Every
existing code cell/output remains unchanged in the four property-course paths.
The producer excludes the concurrent native uibcdf/molsysmt#470 / uibcdf/molsysmt#471 repairs; their reception
must use their later committed identity and keep its own evidence.


### Descriptor code qualified; native query repair received — 2026-10-26

Producer 3c2dfcf651e2b6a8505cd7d88b38686811079f4a passes all six original source
controls. Smoke 40418549676/job 121906860117 passes 1,576 native and 1,230 addon
cases with no failures/errors/skips. Ruff 40418549659, dependency 40418549584,
developer guide 40418549611, suite policy 40418550369 and Conda governance
40418550276 pass. GH Run Receptor confirms terminal success. Original log
`/tmp/msm-addon-3c2dfcf6-tables-smoke.log` has SHA-256
`f103d16bd6de793eb21fe1a50b5a067bae62b40af54e128da445e9fdc5cd269c`.
This is the definitive whole-addon post-fix gate, without relabeling the first
failed local attempt as green.

Native repair 825a66d39efa91d18b8495bf71f861c056fd77a0 then resolves the scientific
selection/scope contracts under uibcdf/molsysmt#470 and uibcdf/molsysmt#471.
Receiving passes all 627 targeted native/addon cases in 183.33 seconds with no
failures/errors/skips, plus 40 inherited property docstring examples. Alternate
syntax is now required to succeed and match explicitly resolved intended atom/
group indices. Unsupported fixed levels reject before invalid selection parsing,
with ordinary/trusted flags. Current help and user-guide warnings are reconciled.
The native property contract guard is included in both aligned smoke tiers.

Receiver producer 77657b030ac0e0a7858e6a3db70628e93b5c0c8c is pushed; its final CI is pending.
The [new immutable receipt](https://github.com/uibcdf/molsysmt/blob/77657b030ac0e0a7858e6a3db70628e93b5c0c8c/devtools/data/molsysviewer_tools_physchem_query_repairs_receiving_20261026.json)
records this separate composition and prior terminal CI. Collantes unit review
uibcdf/molsysmt#473, remaining tool families, GUI, installed artifacts, dependency
floors and both 1.0 publications remain separate. No Viewer runtime change is
introduced. The host's earlier pandas/public-backend and experimental Qt gaps
are not claimed resolved here.


### Exact-source fixed-ref qualification completed — 2026-10-26

Producer 77657b030ac0e0a7858e6a3db70628e93b5c0c8c completes source qualification. Five original
controls pass on that exact SHA: Ruff 40420418943, dependency 40420418946,
developer guide 40420419175, suite policy 40420419530 and Conda governance
40420419490. Original main smoke 40420419017 and later composed main smoke
40420849878 remain cancelled by legitimate concurrent main-branch commits;
neither is counted as a passing test result.

Exactly one replacement [smoke 40421689803](https://github.com/uibcdf/molsysmt/actions/runs/40421689803)
runs on fixed source ref qualification/viewer-tools-77657b0, independently of
main concurrency. GitHub run/ref metadata both resolve to 77657b030ac0e0a7858e6a3db70628e93b5c0c8c.
Job 121917427555 passes 2,011 native and 1,246 addon cases with no
failures/errors/skips. GH Run Receptor confirms terminal success. Original log
`/tmp/msm-addon-77657b03-fixed-smoke.log` has SHA-256
`12494e500201f3875ba486e89f62dd04ae99447eb461dfbf7fd7f6f742973b25`. The reference stays fixed as a source-CI record; it is
not a release tag, artifact producer, promotion or package qualification.

This supersedes the pending-CI state of the query-repair receipt, without
rewriting its snapshot or the earlier full-local-run failure. The thirteen
physchem paths and received native PBC/query repairs have completed this source
gate. Native unit review uibcdf/molsysmt#473, the other seventeen physchem
exports, panels and installed compatibility remain separate. Later owner
I/O, fixture and course commits retain their own qualification; this record
does not label every later main revision green. Both 1.0 publications stay paused.


## Conformational SASA receiving — 2026-10-26

The next provider-owned wrapper is `physchem.get_sasa`: source exposure is now
14/30 reviewed physchem exports, with sixteen pending. Scientific arguments and
results remain native; the serialized reader binds only the actual current
primary. All primary atoms remain occluders, with selection filtering the output.
It introduces no scene object, molecular preparation or automatic synchronization.
No Viewer runtime changes are required.

Native-only reproductions open uibcdf/molsysmt#478 for incorrect non-nm
native-engine areas and uibcdf/molsysmt#479 for the implicit different periodic
semantics of the native and MDTraj engines. Both have analytical reproductions;
the consumer does not compensate. Bounded CPU receiving and source CI must remain
separate from unresolved scientific combinations, GPU and installed qualification.
Provider 9442e0df20a659b9d8fa6c9a8a6bc0d115a074fc implements the explicit
wrapper and hosted test registration. Its frozen local receiving passes 56 new
SASA cases and one applicable 1,414-case regression (zero failures/errors/skips;
1,250 retained warnings), with unchanged source/backend hashes. All 36 guide
blocks and 40 inherited native-context examples pass. The provider receipt
retains the corrected pending-export test error and nonqualifying initial
example import route. Integration preserves concurrent GRO changes on 04b1b41a;
only the preserved documentation-manifest context differs in the candidate
files. Exact-producer hosted CI is pending. Viewer reporting/link/architecture
checks pass 286 cases; no new Viewer runtime is introduced.
Both 1.0 publications remain paused.


## SASA source gate and detached chemistry reports — 2026-10-26

The six exact-source controls of 9442e0df20a659b9d8fa6c9a8a6bc0d115a074fc
complete successfully. [Smoke 40427400657](https://github.com/uibcdf/molsysmt/actions/runs/40427400657)
passes 2,011 native and 1,302 addon cases with zero failures/errors/skips.
Dependency 40427400706, Conda governance 40427401058, Ruff 40427400528, guide
integrity 40427400665 and suite policy 40427400994 also pass. This supersedes
the preceding pending-CI state, without rewriting the bounded source receipt.

Native d8bda65ec14ccde99925a85a3dadc008b0154a40 closes uibcdf/molsysmt#478 /
uibcdf/molsysmt#479. Its scientific owner also updates the bound SASA reader,
help and guards: corrected squared working units, explicit keyword-only `pbc`,
Cartesian requests for either engine, MIC with a box for native, and explicit
rejection of unsupported periodic MDTraj. Native MIC excludes self-images; no
universal all-images surface or GPU support is qualified. All 61 focused SASA
receiver cases pass on the incoming repair.

Two new bound readers expose `physchem.get_hydrogen_inventory` and
`get_chemical_readiness`: 16/30 reviewed physchem paths, fourteen pending.
They return detached native reports, bind the current resident primary and
preserve explicit single-structure/state selection, sorted unique atom indices,
unknown counts, indexed versus virtual H and incident/crossing bonds. They do
not prepare, certify, color or synchronize the system. Reference-state external
readiness syntax is independently reproduced under uibcdf/molsysmt#480; no
consumer translation masks it. Numeric and MolSysMT selections remain available.
Provider d0563c61ddf70ef62e08f4676c1fe4ba1b11a15b integrates the two readers
on the incoming SASA repair. One frozen regression passes 1,760 cases, including
all 66 new report cases, with zero failures/errors/skips and unchanged native,
addon and backend hashes. All 37 guide blocks and 53 inherited native-context
examples pass. The receipt retains the native #480 discovery and the corrected
reference-test mistake, without claiming unsupported syntax as received.
Native repair d8bda65ec passes five applicable source controls; smoke
40429148780 has 2,011 native / 1,307 addon cases. This is not final hosted
qualification of the additional two wrappers. Their own exact producer d0563c61d
now completes all six source controls: [smoke 40430386606](https://github.com/uibcdf/molsysmt/actions/runs/40430386606)
passes 2,033 native and 1,373 addon cases with zero failures/errors/skips; suite
policy 40430387125, Conda governance 40430387183, guide integrity 40430386488,
dependency 40430386549 and Ruff 40430386451 also pass. The provider's terminal
receipt preserves job/step identity and the original log digest, superseding
its local snapshot's pending state. #480 remains open; no unsupported syntax or
chemical-validity/GPU/installed guarantee is inferred from these results.
Viewer reporting/link/architecture checks pass 286 cases. No Viewer runtime,
dependency floor, installed artifact or release changes.


## Aromatic participants and detached flags received — 2026-10-26

Provider `eeaf1cab8e9a1ea24113cc131da39a5f834a8217` adds explicit native
`physchem.get_aromatic_rings` and `get_aromaticity` wrappers: 18/30 reviewed
physchem exports, twelve remaining. Scientific signatures, defaults, digestion,
units and source-indexed returns stay native. Stored sparse ring membership
requires declared chemistry and whole-ring selections; optional RDKit perception
returns detached flags and attribution without assigning them. Full-graph,
fused/perimeter, tied-basis, resource-bound and state/frame scope limits remain
visible. Neither reader prepares chemistry, renders, attaches analyses or
synchronizes the view. Cached methods resolve the current primary after replacement.

The [immutable source receipt](https://github.com/uibcdf/molsysmt/blob/eeaf1cab8e9a1ea24113cc131da39a5f834a8217/devtools/data/molsysviewer_tools_aromatic_receiving_20261026.json)
separates sequential validation phases. The one frozen applicable regression
passed 1,935 cases on 35ef8f5f plus the initial 51 new cases, before incoming
provider fixes. The f234396bb graph-repair follow-up passed 363 cases, including
the expanded 93-case aromatic addon file. The final 8cf8b0107 changed-area
follow-up passed 910 cases, with zero failures/errors/skips and 143 legacy
H5MSM warnings. All 38 guide blocks and 65 inherited native-context docstring
examples also passed. The backend was retained, not rebuilt. These observations
are not a second full regression or installed-artifact qualification on final HEAD.

Native readiness #480 is repaired by f27406cd6; c4b7abacd repairs unequal-population
H5MSM association maps under #481. Native #482/#483 are closed by f234396bb:
default-reference external selections are supported and explicit invalid ring
structure indices reject. Explicit and structure-associated state syntax retains
native restrictions. Positive intended-population, invalid positional/ID and
state-restriction guards cover all three graph-reader paths. No selector or
range-checking compensation is implemented downstream. The corrected opening
reproduction excludes incomplete hierarchy and the independently broken >=
comparator; the receipt retains both refuted paths and our fixture/test mistakes.

The provider also changes `get_surface_area` to return a native standardized
quantity using a provisional Å² table convention. The addon preserves it;
original-paper units, normalization and values remain unverified under
uibcdf/molsysmt#473. This lookup is not conformational SASA. Additional authorized
reports are uibcdf/molsysmt#484 (installed MDTraj 1.11.1 / PyParsing 3.3.3 symbolic
>=/<= compatibility) and uibcdf/pytest-receptor#46 (collection error displayed as
an executed failure, while exit 2 stays correct). Neither establishes a wider
dependency range or blocks the received numeric/MolSysMT and supported external
selection routes. Their owners retain the corrections.

All six exact-source controls of eeaf1cab8 now complete successfully.
[Smoke 40438923814](https://github.com/uibcdf/molsysmt/actions/runs/40438923814)
passes 2,117 native and 1,467 addon cases, zero failures/errors/skips. Dependency
40438923826, Ruff 40438923843, guide integrity 40438923895, suite policy
40438924145 and Conda governance 40438924176 also pass. The
[terminal provider receipt](https://github.com/uibcdf/molsysmt/blob/69b53456b1230f3204674d122cd1068270a2ba4d/devtools/data/molsysviewer_tools_aromatic_source_ci_20261026.json)
retains exact source/job/step identity and original log SHA-256
`7d2855acf0d26894597ee420c46aade0df316bc25c5cc772d49d49fdeb9e9094`.
This supersedes the immutable local receipt's pending CI state; earlier phases
retain their original source identities. The subsequent receipt commit changes
only evidence/docs and is not a new scientific qualification target.
Viewer reporting/link/architecture checks pass 286 cases. No Viewer runtime,
package floor, GUI panel, installed artifact, tag, release or publication changes.


## Formal-charge, hydrophobic and halogen features — 2026-10-26

Provider 02671792f3b90de654b467683a8d394118dc4ccb adds three explicit physchem mirrors:
`get_charge_centers`, `get_hydrophobic_sites`, `get_halogen_bond_sites`.
Current source exposure is 21/31, ten remaining after af8264049 adds native
bulkiness. The new wrappers bind the current resident primary and retain native
scientific signatures/defaults, results, digestion and explicit optional engine
contracts. Known declared graphs verify charge-center whole memberships versus
geometry-reference atoms, elementary-charge units, hydrophobic atom populations
and halogen pair column roles. No chemical preparation, assignment, interaction
attachment, rendering or automatic synchronization is added.

One frozen applicable regression on 5b5aaeeb4 plus the initial 62 consumer cases
passes 2,812 cases, zero failures/errors/skips, with unchanged scientific/addon
source and retained ABI3 backend hashes. This predates the SMARTS repair and
retains the known native syntax rejection. Native-only isolation identified the
custom branch omitted by #482; follow-up uibcdf/molsysmt#488 preserves the original
archived aromatic/ring resolution. The initial reopen of #482 was restored to
that resolved scope instead of keeping conflicting active/archive identities.

The provider's #488 repair then passes 390 targeted cases, including the expanded
81-case feature-reader module and native SMARTS/reference, aromatic and topology
receiving. Positive comparisons now cover default/None reference MDTraj versus
intended numeric populations, empty subsets and a nonzero declared reference
independent of structure associations. Explicit/associated SMARTS state requests
retain native selector restrictions. Full-source matching, complete pairs,
whole-center cuts and match caps keep their scientific meaning; the addon has
no selector or chemical-state workaround.

All 39 guide blocks and 83 inherited native-context examples pass. The effective
parser and Conda record are PyParsing 3.3.2, while old 3.3.3 distribution metadata
also remains discoverable; metadata alone is not the executed parser version.
No clean environment or installed artifact is claimed. A subsequent test attempt
used a non-exported error name in a test; its import was corrected without a
runtime change. The native selector failure and the test mistake remain separate.

The [source receiving receipt](https://github.com/uibcdf/molsysmt/blob/02671792f3b90de654b467683a8d394118dc4ccb/devtools/data/molsysviewer_tools_feature_sites_receiving_20261026.json)
retains test phases, corrections and source/backend digests. All four tested
native repair files match the owning commit c64e3599c2b772320b8bb4ec5e1842d3f997a63b
byte for byte. The same-source recovered hosted CI completes below.
The earlier Viewer core browser gate
[40440002711](https://github.com/uibcdf/molsysviewer/actions/runs/40440002711)
passes on d168986bd8229b8d1f895652be05164ea7a755c4; it is not relabeled as a
new source or remote-preview gate. Scientific/provider absence limits, the ten
remaining exports, GUI, installed qualification and paused publications retain
their separate scope. No Viewer runtime or dependency-floor change.


### Remaining native reference-metadata ownership — 2026-10-26

Final source review independently reproduces mutable `method_reference` aliasing
across hydrophobic and halogen calls, reported under uibcdf/molsysmt#490 with
maintainer approval. Numeric feature outputs and primary/scene isolation are
received; independence of every returned metadata dictionary is not. The
provider owns the fix. No consumer deepcopy or scientific-data transformation
is introduced. This is distinct from repaired #488 and remains a qualification
limit for producer 02671792f.

Its original main smoke 40445094772 is cancelled during addon receiving. A
subsequent documentation-only push starts main smoke 40445888472; the workflow
has cancel-in-progress enabled for its main ref. Cancellation remains an official
non-success result, not a product failure or a passing gate. One manual recovery
40446657873 uses fixed ref `receiving/physchem-sites-02671792f` at the exact same
02671792f source, isolating that gate from concurrent main pushes. It does not
create a release candidate, artifact, tag or public promotion. The recovered run
now completes successfully: 2,293 native and 1,548 addon cases, zero failures,
errors or skips. Original source controls dependency 40445094701, Ruff
40445094654, guide integrity 40445094707, suite policy 40445095033 and Conda
governance 40445095086 also pass. The
[terminal provider receipt](https://github.com/uibcdf/molsysmt/blob/cff1f8fe0acb0728d5b4374ba531a47db33309a1/devtools/data/molsysviewer_tools_feature_sites_source_ci_20261026.json)
retains both official runs, the five controls, exact ref/source/job/step identity
and original-log SHA-256
`7d2c3ee12b8bbd4ebff4a00214cac570eb3b145509e9d7208b73a2d3eef014e5`.
This supersedes the immutable local receipt's pending CI state, without relabeling
the cancelled run or qualifying #490's metadata ownership. The subsequent receipt
commit changes guidance/evidence only, not the qualified scientific source.


Native 5681f5e78 subsequently adds get_secondary_structure_propensity, bringing
its public inventory to 32. The addon still exposes 21; eleven are pending,
including this reader and bulkiness. The source gate stays fixed at 02671792f
and its 31-export baseline; it does not qualify the subsequent native addition.


Viewer reporting/link/architecture checks pass 286 cases. The provider's
maintained usage guide distinguishes independent numeric feature arrays from
#490's mutable reference-metadata limit for the qualified baseline. No Viewer
runtime, dependency floor, GUI panel, installed package, tag or publication change.


### #490 provider repair received locally — 2026-10-26

Native 6eebcd4ec30e8ed3fbb76ea6e36cbfca5f326c9f resolves #490. A clean source
snapshot at that identity passes 172 directed cases: native reference ownership
and existing bound feature/table receiving, zero failures/errors/skips and 77
legacy H5MSM warnings. A bound-reader check edits one hydrophobic reference;
later hydrophobic and halogen results retain separate canonical 2.2.2 references
and the scene is unchanged. The native guard covers nested references and empty
outputs. The provider detaches small metadata; no consumer copy is introduced.
The [receiving receipt](https://github.com/uibcdf/molsysmt/blob/39bb09715cfcc2bc44269d4309b16303c0cca594/devtools/data/molsysviewer_tools_reference_metadata_receiving_20261026.json)
retains source/JUnit digests and observations. This removes the metadata limit
when using the received repair, without rewriting the older 02671792f gate.
No additional full regression, new hosted CI, installed artifact, GUI or release
qualification is claimed. The source API remains 21 wrappers; the 32-function
native inventory includes eleven not yet received by this addon.


### Bulkiness and propensity mirrors received — 2026-10-26

Provider `efc9b94f37bbad8af251b58f81bbb17db029793f` adds two explicit readers under
`view.addons.molsysmt.physchem`: `get_bulkiness()` and
`get_secondary_structure_propensity(conformation, ...)`. The facade now exposes
23 functions; native `97a8dc08c` has 33 public physchem exports, leaving ten
unreceived, including the newly added TPSA. These counts describe source
coverage, not equivalent scientific algorithms or installed compatibility.

The wrappers omit only the primary system, resolving current `view.molsys` at
call time. Native signatures, digestion, selection syntax/order/repetitions,
scalar/empty axes, strict group-only/name validation, units/results and optional
attribution are retained. Bulkiness is a reference area quantity, not a measured
molecular surface. Levitt weighted propensities are detached dimensionless
float64 frequency ratios with a required category; they are not probabilities,
predictions or coordinate-based secondary-structure assignments. No cap filtering,
parent substitution, sum, normalization, preparation, coloring or scene sync is
introduced. Rich selectors retain their native coordinate requirements.

The [provider receipt](https://github.com/uibcdf/molsysmt/blob/efc9b94f37bbad8af251b58f81bbb17db029793f/devtools/data/molsysviewer_tools_reference_scales_receiving_20261026.json) separates
119 focused cases and one 3,144-case frozen regression on `39bb09715` plus the
new readers from the subsequent 596-case focused receiving on incoming
`97a8dc08c`. All pass without failures/errors/skips. The native group-free repair
and reference-metadata ownership guard are included in the new bounded CI tier.
All 40 guide blocks and 90 inherited examples also pass after the incoming merge.
Two mistaken test expectations and an authored Markdown prefix were corrected
before integration; the receipt retains those attempts. No second full local
regression, TPSA receiving or universal scientific qualification is claimed.

All six exact-source controls now pass for this producer. Smoke
[40453242375](https://github.com/uibcdf/molsysmt/actions/runs/40453242375)
passes 2,576 native and 1,666 addon cases, zero failures/errors. Two native and
one addon attribution tests are skipped because optional Ackredit is absent in
CI; local receiving executes them without relabeling the hosted omissions.
Dependency, Ruff, guide integrity, suite policy and Conda governance pass on the
same source. The [terminal provider receipt](https://github.com/uibcdf/molsysmt/blob/c905d8ac753e98ec11959fac5ccbe049311d2068/devtools/data/molsysviewer_tools_reference_scales_source_ci_20261026.json) preserves
job/step identities, exact Viewer deaba4cbea source, counts, logs and complete
receptor-bundle file digests. The evidence-only closeout is c905d8ac7; it does
not change the qualified runtime. The independent scheduled Zenodo probe is
excluded from these six source controls. Viewer reporting/link/architecture
receiving passes 286 cases.

GUI, remaining native functions, installed qualification and both paused
publications retain their separate scope. No Viewer runtime or dependency-floor
change.


### Molecular TPSA receiving — 2026-10-27

Provider `f55d7c2f77057ae97b7cb0219d427f41132b8f0c` adds
`view.addons.molsysmt.physchem.get_tpsa(...)`. The experimental facade exposes
24 of 33 physchem exports in this reviewed committed baseline; nine remain
unreceived. Parallel native molecular-descriptor development is preserved and
has not been included or relabeled as qualified by this slice.

The thin reader retains the native signature minus current `view.molsys`,
digestion, molecule-order/repetition/scalar/empty axes, complete covalent
boundaries, declared chemical states and nonconsecutive structure context,
squared area units and explicit N/O versus N/O/S/P variant. The optional detached
report preserves molecule/atom maps, method, parameters and provenance. It adds
no H preparation, fragment capping, source hierarchy repair, selector translation,
aggregation, scene coloring, adoption or synchronization. TPSA is a topological
descriptor; it does not measure conformational exposure or predict permeability.

The [source receipt](https://github.com/uibcdf/molsysmt/blob/f55d7c2f77057ae97b7cb0219d427f41132b8f0c/devtools/data/molsysviewer_tools_tpsa_receiving_20261027.json) records 53 directed consumer cases and the one
3,294-case frozen regression on c905d8ac7 plus this wrapper, all passing with
zero failures/errors/skips and unchanged runtime/backend hashes. All 41 guide
blocks and 94 inherited native-context doctests pass. Bundled caffeine is
explicitly read with RDKit to supply its declared H inventory; native SDF input
with unspecified CTAB evidence retains rejection rather than hidden inference.
Initial fixture/selector/input observations and corrections are retained.

Two independently reproduced native defects have maintainer-authorized reports:
uibcdf/molsysmt#494 duplicates molecule rows when adding groups to a populated
builder; uibcdf/molsysmt#495 fails MDTraj selection of group-free topology with
NAType. The adapter adds no workaround and does not claim those repairs received.
Numeric/native-expression molecule selection is received; the external group-free
adapter remains a native limit. Continue owner repairs and their later receiving.

All six applicable exact-source controls pass for f55d7c2f7. Fixed-ref smoke
[40549539065](https://github.com/uibcdf/molsysmt/actions/runs/40549539065)
passes 2,645 native / 1,718 addon cases with three native and two addon skips
because optional Ackredit is absent. Those tests execute locally; the hosted
omissions remain omissions. Our automatic main smoke 40549383525 was intentionally
cancelled during setup to execute one canonical gate independently of concurrent
main pushes; it is not a pass. The [terminal source receipt](https://github.com/uibcdf/molsysmt/blob/69f357e7eb0f53151e60de294ea58791e2f2dd59/devtools/data/molsysviewer_tools_tpsa_source_ci_20261027.json)
retains both official runs, controls, source/ref/job/step identity and complete
log/receptor-bundle digests.

The owner then commits native refactor 4e2e18ce71d64256baf3c0a7fd52f89e6aa9b792,
sharing TPSA internals with the new get_lipophilicity. The TPSA wrapper stays
unchanged. A clean incoming-source snapshot passes 158 directed cases and all
41 guide blocks / 94 inherited examples, zero failures/errors/skips. No second
full regression is claimed. Owner smoke
[40549946055](https://github.com/uibcdf/molsysmt/actions/runs/40549946055)
passes 2,645 native / 1,718 addon cases with the same five optional skips; Ruff,
guide integrity, suite policy and Conda governance pass on that same source.
The unchanged dependency declarations and CI pins retain their earlier applicable
f55d7c2f7 check; no separate dependency-contract workflow ran for 4e2e18ce7.
The [incoming receipt](https://github.com/uibcdf/molsysmt/blob/69f357e7eb0f53151e60de294ea58791e2f2dd59/devtools/data/molsysviewer_tools_tpsa_refactor_receiving_20261027.json)
keeps this receiving separate from the frozen 3,294-case older-source regression.
The inspected inventory now has 34 native physchem exports; the addon stays at
24, with ten pending including lipophilicity. Its model is not automatically
exposed or scientifically qualified by this TPSA slice. Both original owner
issues #494/#495 remain unreceived repairs. New uncommitted molecular-descriptor
work stays outside these source identities. Evidence is published in 69f357e7e.

Viewer reporting/link/architecture checks pass 286 cases. GUI, optional-provider
absence, installed packages, universal model accuracy and publication retain
separate scope; both 1.0 publications stay paused.

The previously pending Viewer core browser run
[40454434547](https://github.com/uibcdf/molsysviewer/actions/runs/40454434547)
passes all 44 suites on 386ed937. This closes that earlier observation without
qualifying new TPSA source, installed artifacts or remote preview.


### Lipophilicity and descriptor contributions received — 2026-10-27

Provider `ea9fff3395157389b3a245cf70f58517973e76b8` adds
`view.addons.molsysmt.physchem.get_lipophilicity(...)` and receives the widened
TPSA/native contribution contract from 010c489aa. The experimental facade exposes
25 of 34 reviewed physchem exports; nine remain unreceived. Native science stays
in MolSysMT; the addon omits only the primary and resolves current view.molsys.
No host runtime or public dependency-floor change is introduced.

Both readers preserve seven native output levels, source order/repetitions,
scalar element axes, scalar system sums and typed empty selections. Complete
parent chemistry is evaluated before output filtering; element_* maps identify
outputs and molecular maps identify calculation contexts. Indexed H retains its
row; nonindexed H is attributed to its source attachment atom. TPSA retains
squared area units and explicit N/O versus N/O/S/P; lipophilicity retains
float64 dimensionless scores and charged-site metadata, including net-neutral
charged graphs. Contributions are not measured exposed areas, group properties,
mixture logP or pH/logD predictions. No source/H preparation, neutralization,
counterion stripping, fragment recalculation, implicit aggregation, color,
result adoption or scene synchronization is added.

The [provider receipt](https://github.com/uibcdf/molsysmt/blob/ea9fff3395157389b3a245cf70f58517973e76b8/devtools/data/molsysviewer_tools_molecular_descriptors_receiving_20261027.json) records all 122 directed cases and the one
frozen 3,589-case applicable regression on 010c489aa plus the wrappers, zero
failures/errors/skips and unchanged source/backend hashes. All 43 bound-guide
blocks and 98 inherited native-context doctests pass. Fixtures include reversed
explicit group/chain membership, native positive external syntax with real
hierarchy, H-presentation conservation, explicit state/structure associations,
charged sources, bundled caffeine, detached nested metadata, named coverage,
scene preservation and cached pending/replacement/lifetime behavior. Broader
predictive validity, optional-provider absence, GUI and installed artifacts are
not inferred from these source checks.

The initial fixed-source smoke
[40570840482](https://github.com/uibcdf/molsysmt/actions/runs/40570840482)
ended officially cancelled at the 15-minute maximum. Both pytest tiers had
completed successfully (2,807 native / 1,845 bound passes, four / three optional
Ackredit skips); that does not make the workflow green. Its GitHub timeout
annotation and original outputs are retained under uibcdf/molsysmt#501. Five
other source controls pass. The earlier automatic main run was separately
cancelled during setup to isolate that fixed-source run.

Owner source 3781031d0 repairs uibcdf/molsysmt#494/#495. Directed receiving
passes 324 cases with one strict expected failure for the separate native
atom-insertion defect uibcdf/molsysmt#499. Six positive bound MDTraj checks
(TPSA/lipophilicity at atom/molecule/system levels) preserve source hierarchy,
context and scene. All 43 guide blocks / 98 inherited examples pass again.
Owner CI 40571118517 fails because older fixtures group disconnected inherited
molecules together: six failures / 123 setup errors, with the bound tier not
reached. That failure remains recorded as such.

Correction 4ad988584 adapts both fixture factories to public molecule membership,
without changing scientific assertions or readers (210 focused cases pass).
It raises the bounded CI budget to 25 minutes without removing tests, under
uibcdf/molsysmt#500/#501, and adds the native hierarchy guards to both selected
tiers. Seven integration-tool checks, Ruff, shell syntax and devguide validation
pass. The [directed receipt](https://github.com/uibcdf/molsysmt/blob/4ad988584ec1409fb9f90e2e8ce2aab05a638473/devtools/data/molsysviewer_tools_descriptor_hierarchy_receiving_20261027.json)
keeps each source and result separate. The one 3,589-case local regression is
not repeated or relabelled as a later-source full regression.

The corrected-source gate
[40575948453](https://github.com/uibcdf/molsysmt/actions/runs/40575948453)
passes on fixed ref receiving/descriptor-ci-4ad988584: 2,847 native passes,
four optional Ackredit skips and one strict #499 xfail on that frozen source;
1,845 bound passes and three optional Ackredit skips. Five additional source
controls pass. uibcdf/molsysmt#500/#501 are closed with guard/normative records
and receipt 4a51f327e. The intentionally cancelled automatic run remains non-pass.
Later owner #499 repair ab165135e receives 80 native builder cases without
expected failures; it is not retroactively included in the earlier source CI.
Viewer E2E 40576276877 passes on a7dcd4cc. Source receiving does not qualify
installed packages. Both 1.0 publications remain paused.


### Explicit chemical readers received — 2026-10-27

Provider `63600396584f78aef05500cd13a1c5fd37b75728` adds the expert paths
`view.addons.molsysmt.physchem.get_autodock_atom_types(...)`,
`get_cip_stereochemistry(...)` and `get_partial_charges(...)`. This brings the
reviewed physchem facade to 28 of 34 native exports, six pending. The current
primary is implicit; required AutoDock scheme and charge method, keyword-only
CIP coordinate inference, scientific validation and skip_digestion remain native.
No host runtime or public dependency floor changes.

Full graph evaluation precedes sorted unique atom output. AutoDock labels remain
separate from element symbols and stored force-field types. CIP retains complete
context, S/R and E/Z labels, source atom/bond maps and declared versus coordinate
evidence; coordinate inference needs one explicit 3D structure. Partial charges
retain native units, Gasteiger-Marsili or explicit OpenMM force-field prerequisites
and full-source total checks. These readers do not prepare chemistry, place H,
select a visible structure implicitly, assign results, color or synchronize the
scene. Pending reads, cached primary replacement and closed/empty lifetimes use
the existing managed read boundary.

All 69 directed consumer cases pass within one frozen 3,819-case applicable
regression, zero failures/errors/skips, unchanged runtime and backend hashes.
A final test-declaration line wrap has an identical AST. Independent checks
include bounded chemical reference labels, reflected 3D conformers, pinned
Gasteiger values and real OpenMM alanine template charges, alongside native
parity. All 45 guide blocks and 109 inherited native-context doctests pass;
four course module-39 updates preserve code and outputs. Scoped Ruff, shell
syntax and devguide validation pass. The [provider receipt](https://github.com/uibcdf/molsysmt/blob/63600396584f78aef05500cd13a1c5fd37b75728/devtools/data/molsysviewer_tools_chemical_readers_receiving_20261027.json)
keeps the prior #499 receiving and earlier source CI separate.

Native uibcdf/molsysmt#503 remains open: CIP plain-reference author lists share
mutable canonical metadata, and edits can pollute later bibliography/attribution.
This is independently reproduced without Viewer and explicitly documented; the
addon adds no deepcopy. Numeric and scalar-metadata independence does not qualify
every nested reference. No predictive-accuracy, docking-readiness or installed
compatibility certificate is inferred.

Hosted smoke
[40580219002](https://github.com/uibcdf/molsysmt/actions/runs/40580219002)
ends officially failure, exit 126: the new consumer module was a standalone
shell command rather than a pytest argument. It completed 2,963 native passes /
nine optional Ackredit skips and 1,845 earlier consumer passes / three optional
skips, but omitted the 69 new consumer cases. Those partial successes do not
qualify the workflow or the omitted module. Its five other source controls pass;
the intentionally cancelled automatic counterpart remains non-pass. The command
repair and full-list guard are received in the next phase, without weakening tests.
This is not a candidate freeze; both 1.0 publications remain paused.


### Complete physchem and initial build tools — 2026-10-27

Provider `511fafb54708f34d55ca311c1a4fec0787210efd` completes all 34 reviewed
physchem function paths and introduces three build diagnostics. Whole indexed
water and bounded metal/ligand recognition return participants, not observations
or assigned bonds. Template assessment keeps explicit provenance, source/template
maps and context policies. Application and aromatic normalization return
independent native systems/reports and never adopt results into view.molsys.
Invalidation/history affects the returned copy. The peptide-template factory
keeps its explicit sequence/terminal/link inputs and can run before a system is
loaded, producing no coordinates or inferred stereochemistry. Forty directed
consumer cases pass, preserving native parameters, digestion and result contracts.

The build namespace exposes get_residue_chemical_coverage,
get_covalent_bond_candidates and get_peptide_bond_candidates, 3/30 native exports.
Eighteen directed cases pass with real demos, independent alanine edges and
positive 181L C/N geometry/units. Native atom/group selection axes and explicit
single-structure requirements remain intact. The legacy pentalanine demo has
atom-chain indices -1 and remains without peptide candidates; no chain is inferred.
The metadata absence is observed, but its origin is not established.

The initial eleven-scope provider audit records 108 exposed of 231 inspected
public paths. The final fourteen-scope audit adds attribute/supported metadata
and legacy molecular_dynamics declarations: 108 of 244 paths are exposed, 136
unexposed, including two explicit unimplemented native MD stubs. Callable
supported.syntaxes compatibility is retained despite import-order differences.
These paths include aliases/utilities, not independent scientific algorithms. Native classes, format adapters, configuration, datasets
and third-party bridges are excluded explicitly. The canonical expansion
inventory remains owned by uibcdf/molsysmt#421; the [dated source snapshot](https://github.com/uibcdf/molsysmt/blob/511fafb54708f34d55ca311c1a4fec0787210efd/devtools/data/molsysviewer_tools_api_inventory_20261027.json)
records every inspected signature, input kind, exposed route and missing path.
Complete topology/structure/PBC/physchem exposure does not finish the whole addon.

The one frozen 4,283-case applicable regression records 4,282 passes and one
source-file allowlist failure: _build.py was not yet admitted by the packaging
contract. The file is admitted without weakening the guard. All 32 focused
source/wheel/sdist/command/inventory controls then pass. No full regression
rerun is inferred. A subsequent help-only clarification passes all 115 selected
signature/help cases. All 49 guide blocks / 155 inherited native-context examples
pass; five course Markdown updates preserve code and outputs. Ruff, shell syntax
and devguide validation pass. The [receiving receipt](https://github.com/uibcdf/molsysmt/blob/511fafb54708f34d55ca311c1a4fec0787210efd/devtools/data/molsysviewer_tools_complete_physchem_build_receiving_20261027.json)
retains the initial failed run, later corrections, source/backend hashes and scope.

The CI command now includes every addon test module in one pytest invocation.
An early guard rejects orphan test-file commands and missing modules; real API
inventory and source package guards also run before science. All native/consumer
guards remain, with the finite 25-minute job budget. Five additional source
controls pass. Corrected exact-source smoke
[40585977458](https://github.com/uibcdf/molsysmt/actions/runs/40585977458)
passes on main/511fafb54, including cleanup: nine early controls, 3,365 native
passes / eleven optional Ackredit skips and 1,971 addon passes / four optional
Ackredit skips. All five additional source controls pass. The prior Viewer E2E
40580448080 passes on 196c47b0. Native uibcdf/molsysmt#503 remains open, without
a consumer metadata copy.
Additional CI/data reports have been offered; no new issue approval is assumed.
GUI tasks, broader edits, installed artifacts and both 1.0 publications remain
separate. Python remains the primary expert interface.

Follow-up 4e544cb12 expands only developer auditing/records, with no scientific
package/runtime binding changes from the qualified producer. Nine focused
command/inventory/package controls, Ruff, dependency and devguide checks pass.
The CI marker suppresses redundant scientific reruns for this bounded follow-up;
it neither relabels it as an exact scientific-head rerun nor clears whole-suite
debt. The [final inventory](https://github.com/uibcdf/molsysmt/blob/4e544cb12dd6bb7738da651827f3b69fa5847a9c/devtools/data/molsysviewer_tools_full_api_inventory_20261027.json)
and [CI closeout](https://github.com/uibcdf/molsysmt/blob/4e544cb12dd6bb7738da651827f3b69fa5847a9c/devtools/data/molsysviewer_tools_complete_api_ci_closeout_20261027.json)
retain the original 231-path snapshot, expanded callable/stub classification,
actual source identities and unsuccessful evidence. Do not add nonfunctional
wrappers for native MD placeholders merely to claim complete exposure.


### Eleven build audits received in source — 2026-10-27

Provider `11e7ab7f031830c8b4324152efd0dc35879f2110` adds eight explicit readers to the initial three
`view.addons.molsysmt.build` tools: missing heavy atoms/bonds/residues/terminal
cappings, nonstandard-group suggestions, disulfide candidates, hydrogen presence
and solvation. All eleven remain serialized native reads of current view.molsys,
including pending scientific edits. They do not repair chemistry, insert bonds,
adopt results or synchronize the scene. Native scientific signatures/defaults
are preserved; four legacy readers have an addon-only keyword digestion flag.

The provider inventory is now 116/244 inspected callable paths, build 11/30,
with 19 construction/preparation/editing paths still pending in build. Counts
include utilities/aliases and two native MD stubs; they are not universal
scientific or installed-package qualification. The next scientific namespace is
raw canonical interactions, followed by independent/basic utilities and molecular
mechanics under the accepted expansion plan. Broader GUI tasks remain separate.

All 62 new directed cases and a single 4,414-case frozen joint regression pass,
with zero failures/errors/skips and unchanged source/backend hashes during that
run. All 50 guide blocks / 163 inherited examples pass. The first added external
selection test incorrectly treated pentalanine atom zero as heavy; native
inspection proves H1, so the test now selects an explicit non-H atom. The initial
remote docstring example was interrupted after sandbox DNS retry evidence; a
separate network-enabled execution passes. Ruff, inventory/index and native
developer-guide validation pass. Runtime/source details and receipt are owned
under uibcdf/molsysmt#421; root runtime needs no change.

Native uibcdf/molsysmt#504 tracks multi-structure boxed-water is_solvated
ValueError. No first/any/all reduction is invented. Missing sequence reference
produces a native warning/empty report rather than a completeness certificate;
selected-group terminal scope, group versus atom indices, and singular
structure_index stay visible. CIP metadata ownership remains uibcdf/molsysmt#503.
Five exact-runtime source controls pass: Ruff, dependencies, developer guide,
suite policy and Conda governance. Main smoke 40598293439 is cancelled during
package installation, with both scientific tiers skipped. Single recovery
40598751459 is pending on fixed receiving/build-audits-11e7ab7f0 at the same
producer. Original cancellation evidence remains preserved, without a duplicate
main dispatch or a success claim. Provider follow-up 446f765b8 records the handoff;
its documentation-only changes do not clear full-suite backlog. 511fafb54's
earlier success is not qualification of the new wrappers. Source receiving is
not a package/release, and both 1.0 publications remain paused.


### Build source CI completed and hydrogen-bond sites received — 2026-10-27

Earlier producer 11e7ab7f0 now completes single fixed-ref recovery 40598751459:
3,431 native and 2,033 addon cases pass, with 11+4 optional Ackredit skips.
The five exact-runtime source controls already pass. Original main cancellation
40598293439 is preserved separately; it executed neither scientific tier.
Provider records this terminal build receiving independently of later work.

New provider b50edcc52d9556038f6c8af9d6da60a79da65b9e exposes four explicit methods
under view.addons.molsysmt.interactions.hbonds: get_donor_atoms,
get_acceptor_atoms, get_hbond_sites and get_hbond_site_directions. These read
current view.molsys through the serialized owner, including pending scientific
edits, without preparation, occurrence detection, named attachment or scene
update. Core view.interactions retains its independent visualization ownership.
Legacy extra digestion controls remain local; source graphs, scientific rules,
selection differences, states and structure requests stay native.

All 44 directed cases and 32 package/command/inventory guards pass. One frozen
regression passes 4,536 cases with zero failures/errors/skips and unchanged
source/backend hashes during execution. All 52 guide blocks and 184 inherited
examples pass. The owner User Guide and four course narratives preserve all
code/output cells. Whole-tree Ruff and format pass (4,186 Python files formatted),
as does developer-guide validation. The 9a9546df4 documentation/governance parent
is preserved; scientific package sources match the frozen 40a8ac2ea basis.

Native uibcdf/molsysmt#506 tracks caller rule-list mutation; #507 tracks internal
role rules with external selection syntax; #508 tracks empty covalent-path
indices/shapes and custom donors without H; #509 tracks resident/H5MSM site-frame
validation differences. All have independent native reproductions and owning
records. No wrapper copy, selector translation, frame policy, graph algorithm,
synthetic direction or virtual H is added to hide them. #503/#504 remain open.
The local environment pip check has unrelated AmberTools-family missing or
incompatible dependencies; no clean solver/artifact environment is claimed.

The source inventory is now 120/244 inspected callable paths, interactions 4/15.
These counts include aliases/utilities and native MD stubs, not independent
universally qualified scientific capabilities. Eleven raw canonical detector
paths remain next. New exact-source Ruff 40608186203, dependency 40608186380,
developer guide 40608186210, suite 40608186621 and Conda governance 40608186651
pass. Scientific smoke 40608186286 is cancelled: early guards and 3,501 native
cases pass, with thirteen optional Ackredit skips; the addon tier has no
completed pytest result. The superseding detector campaign below retains that
unsuccessful conclusion and includes the prior guards without duplicating it. The earlier 11e7ab7f0 success is not qualification of these new wrappers.
Runtime/capability documentation remains owned under uibcdf/molsysmt#421.
Core host runtime, GUI, dependency floor, packages and release status do not
change; both 1.0 publications remain paused.


### Expert hydrogen-bond and disulfide detectors received — 2026-10-27

Provider `8d129124e951c9fcdb3d05d3369535ada6fe6298` adds four explicit paths:
`view.addons.molsysmt.interactions.hbonds.get_buch_hbonds`,
`get_luzard_chandler_hbonds`, `get_hbonds`, and
`view.addons.molsysmt.interactions.disulfides.get_disulfide_candidates`.
They preserve native signatures, defaults, scientific choices and result types.
The current primary is implicit and read through the serialized owner, including
pending edits. Secondary systems and precomputed roles remain explicit. There
is no preparation, automatic named storage, bond insertion, visual selection or
scene update. Core `view.interactions` retains its visualization responsibility.

All 65 directed cases and 32 package/command/inventory guards pass. One frozen
joint regression passes 4,710 cases, with zero failures/errors/skips and unchanged
source/backend hashes during execution. All 54 guide blocks and 214 inherited
doctests pass. Two directed cases use real pentalanine views. Native scientific
sources match the frozen 050375083 basis; integration preserves the published
documentation/governance parents and all concurrent working-tree content,
including heading changes in four course notebooks. Whole-tree Ruff/format
and native developer-guide validation pass. This is source receiving in the
routine Python 3.14 environment, not a clean solver or installed-package matrix.

Tests exercise native tuple and sparse outputs, nonconsecutive/repeated
structures, evaluated-empty versus unevaluated coverage, all four selection
modes, five modern methods/profiles, explicit indexed sites, units under an
alternate policy, periodic row-box images, occurrence references, lifetime and
replacement. Saving a calculated analysis is explicit: a validated named-map
setter on an independent MolSys copy, followed by H5MSM persistence. A result is
not automatically attached to `view.molsys`. Sulfur proximity candidates are
not covalent assignments. Resource estimates are not universal RAM guarantees.

Native uibcdf/molsysmt#511 independently reproduces supplied-donor shape failures
in the two classic detectors. Automatic roles and precomputed acceptors work;
no flattening, reconstructed donor-H pairs or scientific correction is added
in the facade. Earlier native #503, #504 and #506–#509 retain their own scope.
The first four focused attempts exposed a cutoff-boundary fixture, a comparison
helper's read-only-mapping assumption, native #511 and attempted item assignment
to the native read-only named map. Only the fixtures/comparison/persistence
usage were corrected; native numerical behavior is unchanged.

The owning [source receipt](https://github.com/uibcdf/molsysmt/blob/8d129124e951c9fcdb3d05d3369535ada6fe6298/devtools/data/molsysviewer_tools_interaction_detectors_receiving_20261027.json)
records hashes and evidence; the [inventory](https://github.com/uibcdf/molsysmt/blob/8d129124e951c9fcdb3d05d3369535ada6fe6298/devtools/data/molsysviewer_tools_interaction_detectors_inventory_20261027.json)
records 124/244 inspected callable paths, canonical interactions 8/15. Counts
include aliases/utilities and native MD stubs, not independent scientifically
qualified algorithms. Seven raw families remain: ionic, hydrophobic, halogen
bonds, metal coordination, pi-pi, cation-pi and water bridges. Broad graphical
tasks remain separate; scientific usage documentation stays in MolSysMT.

The prior b50edcc52 smoke 40608186286 is cancelled, with 3,501 native passes and
thirteen optional Ackredit skips but no completed addon tier. Its five other
source controls pass. The [supersession receipt](https://github.com/uibcdf/molsysmt/blob/8d129124e951c9fcdb3d05d3369535ada6fe6298/devtools/data/molsysviewer_tools_hbond_sites_ci_supersession_20261027.json)
preserves this distinction. New exact-source Ruff 40613617600, dependencies 40613617596, developer guide
40613617581, suite 40613618063 and Conda governance 40613618052 pass. Scientific smoke 40613617586 later completes successfully: 3,595 native / 2,142
addon passes and thirteen/four optional-provider skips. The separate closeout
below retains its exact source and scope. No duplicate scientific dispatch is started. Earlier source
success does not qualify the new wrappers. Provider ownership remains
uibcdf/molsysmt#421 and receiving uibcdf/molsysviewer#264; neither issue is closed
by a partial expert-API increment. Core runtime, GUI, dependency floor, packages
and releases are unchanged; both 1.0 publications remain paused.


### Ionic, hydrophobic and halogen detector families received — 2026-10-27

Provider `24ee46486fec5c19da847a61229f553f5200921e` adds explicit expert methods under
`view.addons.molsysmt.interactions.ionic.get_ionic_interactions`,
`interactions.hydrophobic.get_hydrophobic_interactions` and
`interactions.halogen_bonds.get_halogen_bonds`. The current primary is implicit;
all other native scientific parameters, keyword-only arguments, defaults,
digestion, result types, errors and optional providers remain intact. Results
are detached calculations. No preparation, molecular edit, automatic named
storage or scene update is introduced. Core `view.interactions` retains its
independent visualization responsibility.

All 76 directed cases and one frozen joint regression of 4,915 cases pass, with
zero failures/errors/skips and unchanged source/backend hashes during execution.
The regression includes 32 package/command/inventory guards. All 57 executable
guide blocks and 241 inherited doctests pass. Full-tree Ruff/format and provider
developer-guide validation pass. Positive fixtures declare chemistry explicitly;
the real legacy pentalanine demo is a rejection case because formal-charge/bond
chemistry is missing. Initial tests wrongly treated it as a prepared positive
case and then used a nonexistent direct structure-count method. Both test errors
are corrected, without a scientific repair in the wrapper or native code.

Coverage includes required unit-bearing ionic cutoff, whole compound charge
centers and their distance references, canonical unordered hydrophobic pairs,
all four D-X-A-R halogen roles, two angular intervals, native three calculation
scope modes, reversed selections, repeated/nonconsecutive structure indices,
evaluated-empty versus unevaluated coverage, alternate unit policy, rotated/skew
row-box images and native error propagation. Typed output and explicit H5MSM
persistence on an independent copied system preserve occurrence references and
attribution. Pending reads, cached handles, replacement and closed/empty-view
rejection are received. No process-RAM or public out-of-core guarantee is added.

The [local source receipt](https://github.com/uibcdf/molsysmt/blob/24ee46486fec5c19da847a61229f553f5200921e/devtools/data/molsysviewer_tools_contact_detectors_receiving_20261027.json)
retains frozen basis 8d129124e plus reviewed files and backend identity; this is
routine Python 3.14 source receiving, not a clean solver or installed matrix.
The parallel documentation parent cf4f41550 changes no scientific/addon sources;
its published headings and new documentation guards are preserved. All eleven
integrated heading/documentation controls pass, and whole-tree lint/format
checks pass on the integrated source. Four course
cross-reference notes retain every original cell, ID and output. Source exposure
is 127/244 inspected callable paths, canonical interactions 11/15, as recorded
in the [inventory](https://github.com/uibcdf/molsysmt/blob/24ee46486fec5c19da847a61229f553f5200921e/devtools/data/molsysviewer_tools_contact_detectors_inventory_20261027.json).
Counts include aliases/utilities/stubs and do not establish universal scientific
accuracy or stable compatibility. Native uibcdf/molsysmt#511 remains separate;
no donor-shape workaround is added. Earlier native reports retain their scope.

Previous detector source 8d129124e completes smoke 40613617586, with 3,595 native
and 2,142 addon passes. Thirteen native skips are eleven optional Ackredit,
one Unyt and one Astropy; four addon skips are optional Ackredit. All five
source controls pass. The [CI closeout](https://github.com/uibcdf/molsysmt/blob/24ee46486fec5c19da847a61229f553f5200921e/devtools/data/molsysviewer_tools_interaction_detectors_ci_closeout_20261027.json)
retains native job/step conclusions independently from earlier cancellation and
from this new extension. New exact-source Ruff 40618125677, dependency 40618125652, developer guide
40618125634, suite 40618126087 and Conda governance 40618125960 pass. Scientific smoke 40618125703 is cancelled during native pytest, with no
completed native verdict and addon tier skipped. Later source 2083a105b passes
its own smoke 40619213988 (3,722 native / 2,219 addon cases, fifteen/four
optional-provider skips), preserved separately from the original cancellation.
No duplicate dispatch or release is authorized by those earlier results.

Four canonical families remain: metal coordination, pi-pi, cation-pi and water
bridges, followed by independent/basic utilities and mechanics under the plan.
Scientific usage documentation remains in MolSysMT; broader graphical tasks
are separate. Ownership remains uibcdf/molsysmt#421 and receiving
uibcdf/molsysviewer#264. Core runtime, GUI, dependency floor, packages and release
status do not change; both 1.0 publications remain paused.


### Canonical interaction expert paths completed in source — 2026-10-28

Provider `b0f21e58d110e7447b1cdccc3eea421675c67222` adds explicit native mirrors for
`view.addons.molsysmt.interactions.metal_coordination.get_metal_coordination`,
`interactions.pi_pi.get_pi_pi_interactions`,
`interactions.cation_pi.get_cation_pi_interactions` and
`interactions.water_bridges.get_water_bridges`. These complete fifteen
inventoried canonical function paths across nine family namespaces. They bind
only the current primary, keep native signatures/defaults/keyword-only choices,
digestion, units, diagnostics and result types, and return independent analyses.
No preparation, assignment, automatic named storage or scene effect is added;
core visualization ownership remains separate.

All 133 directed cases pass. One frozen bb808a8b1 joint regression passes 5,840
cases with zero failures/errors/skips and unchanged source/backend hashes.
After preserving the owner's later e4691b16d source, 1,004 affected-route,
reader and schema checks pass with unchanged hashes. Those include native
uibcdf/molsysmt#506/uibcdf/molsysmt#507 repairs, all four new detector routes, the FASTA readers and 496 raw
stored-notebook schema guards. All 61 guide blocks / 279 inherited doctests
pass on the current basis. Whole-tree Ruff/format and developer-guide checks
pass; the published producer preserves all tested blobs and four unrelated
working files. These are source observations in Python 3.14, not a clean solver
or installed-artifact matrix. The [source receipt](https://github.com/uibcdf/molsysmt/blob/b0f21e58d110e7447b1cdccc3eea421675c67222/devtools/data/molsysviewer_tools_final_interactions_receiving_20261028.json)
retains both test scopes, source/backend hashes and native failed evidence.

Tests retain directed metal roles and stored dative assignments; whole ring/
compound-center membership; four pi-pi and three cation-pi profiles including
the explicit custom four-cutoff proposal; parallel/edge filters; NaN meaning;
row-box periodic images; and exact one-/two-water paths with six/nine actual
D-H-A roles. All eight two-water orientations are tested under three leg
criteria. Repeated/nonconsecutive structures, evaluated-empty/unassessed
coverage, per-analysis occurrence references, typed/H5MSM storage on independent
copies, pending readers and lifecycle stay native. No process-RAM or public
out-of-core guarantee is introduced.

Native uibcdf/molsysmt#516 independently reproduces reference-state MDTraj
string rejection in the two aromatic detector callers; equivalent numeric
selections succeed. The facade retains that failure and does not translate
selectors or force a state. The first 49-pass/one-failure attempt exposed this
native limit. Native uibcdf/molsysmt#508's empty-path/index correction and uibcdf/molsysmt#514's notebook
schema repair are preserved. Course notes extend an existing Markdown cell,
retaining every schema version, key, ID, code and output. New native uibcdf/molsysmt#506/uibcdf/molsysmt#507
repairs preserve caller lists and separate built-in versus custom rule languages;
reader/help receiving is updated without a consumer scientific workaround.

The original 24ee46486 smoke 40618125703 stays cancelled. Later 2083a105b
smoke 40619213988 passes 3,722 native / 2,219 addon cases with fifteen/four
optional-provider skips; the [supersession receipt](https://github.com/uibcdf/molsysmt/blob/b0f21e58d110e7447b1cdccc3eea421675c67222/devtools/data/molsysviewer_tools_contact_ci_supersession_20261028.json)
keeps source identities separate. e4691b16d parent smoke 40732579310 also
completes successfully before this producer is pushed. New exact-source Ruff 40735430432, dependency contract 40735430354, suite
policy 40735431359 and Conda governance 40735431452 pass. Developer-guide
40735430415 is still checking out the source; scientific smoke 40735430385 is
in progress. No complete new hosted scientific verdict is claimed and no
duplicate old-source recovery is dispatched.
These bounded results do not clear uibcdf/molsysmt#515: the complete weekly run
40693271675 has seven repeated failures on four Linux minors and a cancelled
macOS test job, despite a separate 79/79 certificate. Its root-cause triage
remains with the native owner; the consumer introduces no corrective algorithm.

The [inventory](https://github.com/uibcdf/molsysmt/blob/b0f21e58d110e7447b1cdccc3eea421675c67222/devtools/data/molsysviewer_tools_final_interactions_inventory_20261028.json)
records 131/244 inspected callable paths, canonical interactions 15/15. Counts
include aliases/utilities/stubs and do not establish scientific stability or
universal compatibility. Newly preserved form.file_fasta read_records /
parse_records are explicit file/text tools outside this inventory, not implicit
primary-system wrappers. Next: independent basic/maps and explicit utilities,
then mechanics and qualified editing contracts. Broader graphical tasks and
installed receiving stay under uibcdf/molsysmt#421 / uibcdf/molsysviewer#264.
Core host/GUI, dependency floor, packages and releases remain unchanged; both
1.0 publications stay paused.


## Basic maps and explicit file tools received in source — 2026-10-28

Provider 9f6e2e011033fa9e031ea37af0f49f0de9b6c0ee adds eleven expert methods under
`view.addons.molsysmt`: basic atom-map composition and complete atom permutation,
all seven native H5MSM utilities, and the two source-preserving FASTA readers.
Only `basic.permute_atoms` and `h5msm.write` bind the current primary through its
serialized reader, including pending native edits. Map reports, filenames,
text, appended Structures, domain layers and associations remain explicit.
Open empty views can use those explicit utilities; cached handles reject closed
views. No result is loaded, attached, adopted or rendered implicitly.

Permutation returns an independent native system on a full new-to-old bijection.
Chemical states, mechanics, named sparse observations and structural series
follow native remapping; historical report axes remain unchanged. Atom-map
composition carries declared direct/generated/representative lineage, not
molecular matching, coordinates, charge recalculation or identity authentication.
Legacy pentalanine chain metadata retains native consistency rejection; successful
cases use declared chemistry and rich native domains without facade repair.

H5MSM paths belong to the Python process filesystem. Molecular-domain files are
separate from Viewer scene/session persistence. Absent and present-empty layers,
partial systems, selected named analyses, coverage, units, associations and
producer metadata remain native. Nonempty mechanics retain 0.5 rejection;
append only changes the supported explicit file and never reloads the primary.
Validation before resize is not a crash-transaction guarantee. Migrations retain
the legacy source. FASTA preserves raw occurrences, headers, whitespace, line
endings and decoded-character spans in independent JSON-compatible results;
it does not admit sequences, construct topology/coordinates or require Biopython.
External files/inputs must remain stable; the primary's edit lock does not lock
caller-owned resources. Native file effects/errors are not altered.

All 41 directed and 6,024 joint regression cases pass with zero failures, errors
or skips. All 65 guide blocks / 305 inherited docstring examples pass. The 496
raw notebook-schema guards pass; both updated course notes preserve cell keys,
IDs, code, outputs and declared versions. Source/backend hashes remain unchanged
during regression. Whole-tree Ruff checks and owner developer-guide validation
pass. This is frozen source receiving, not clean installed artifact or universal
scientific qualification. The [owner receipt](https://github.com/uibcdf/molsysmt/blob/9f6e2e011033fa9e031ea37af0f49f0de9b6c0ee/devtools/data/molsysviewer_tools_map_file_receiving_20261028.json) records provenance and
commands; no source dependency floor, core/GUI, package or publication changes.

The inventory exposes 140/244 scoped callable paths (basic 21/26, H5MSM 7/7), plus
two separately counted FASTA adapter readers. Counts include aliases/utilities
and are not independent scientific algorithms. Native uibcdf/molsysmt#515 weekly
failures and uibcdf/molsysmt#516 aromatic selector limits retain separate scope.
Parent b0f21e58d smoke 40735430385 completed successfully with 4,028 native and
2,354 addon passes; sixteen/four optional-provider skips remain explicit.
Developer-guide 40735430415 also succeeds. Those parent results do not qualify
the new producer: 9f6e2e011 smoke 40753622566 and developer-guide 40753622550
are cancelled. Its four auxiliary controls pass. Successor 1f0bef2128b0937c0f322ee00070b6314cf32541
contains native sequence-only conversion changes and leaves every addon source,
addon regression and smoke selection byte unchanged. Its developer-guide
40754038896 passes; smoke 40754038881 subsequently completes successfully
with 4,028 native / 2,395 addon cases and sixteen/four optional-provider skips.
All other triggered successor controls pass. No duplicate old-source
recovery is dispatched. The successor is a distinct scientific-source baseline.

Next: explicit system-collection composition (`basic.add`, `append_structures`,
`concatenate_structures`, `merge`) and the separate `basic.view` bridge decision,
then mechanics and individually qualified preparation/editing contracts. Graphical
tasks and installed qualification remain under uibcdf/molsysmt#421 /
uibcdf/molsysviewer#264; both 1.0 publications remain paused.


Final receiving on isolated 1f0bef212 passes 600 affected addon, FASTA,
sequence-conversion and raw-notebook guards, without failures/errors/skips.
Tracked sources remain clean and the retained ABI3 backend stays unchanged.
The [published CI supersession receipt](https://github.com/uibcdf/molsysmt/blob/ac30d5ba4f392016f9bd15eda660886ef044b93b/devtools/data/molsysviewer_tools_map_file_ci_supersession_20261028.json)
keeps original cancellations, four original auxiliary successes, the distinct
successor campaign, native CLI counts and log digests. The initial 6,024-case
regression retains its own basis; neither run is installed artifact qualification.
Optional Ackredit/unyt/Astropy omissions stay explicit. No duplicate original
campaign or release is dispatched; native #515/#516 retain independent scope.


## System composition received in source — 2026-10-28

Provider `71fbe4f46d3c70e4e973c8025f01752a8c9b1084` receives four expert methods against Viewer
`4e1bf7642fbeaa14b7894deaf0ea1d2c6a406308`. `add` and
`append_structures` bind the current destination, retain explicit sources and
native in-place defaults/None returns, and add `update_view=True`. Independent
outputs never replace the view. `merge` and `concatenate_structures` take the
complete explicit collection, work without a primary and never insert it.
The host requires declared atom/structure prefix growth and verifies counts;
counts alone do not establish identity. Newly introduced structures have
explicit unknown origins. Missing per-structure visual values reject before
science. Deferred maps retain original sources through growth and removal.
Completed science with missing coordinates permits projection-only retry;
potentially partial science requires explicit system replacement.

[Provider receiving receipt](https://github.com/uibcdf/molsysmt/blob/71fbe4f46d3c70e4e973c8025f01752a8c9b1084/devtools/data/molsysviewer_tools_composition_receiving_20261028.json)
separates 52 directed passes from the original 6,166-case regression on ac30d5ba:
4,886 initial passes, 164 failures and 63 errors with incomplete execution under
`/tmp` quota, followed by exactly 1,280 failed/unexecuted cases passing on disk.
This covers 6,166 distinct cases across two attempts, not one green run.
New owner 5bcd2b760 receiving passes 812/813; the stale numeric chain-ID test
is corrected under uibcdf/molsysmt#522 (guard 1/1, module 5/5), preserving the
A–Z/AA string-ID contract and all source-preservation assertions. No scientific
algorithm changes. Guide examples pass 67 blocks / 331 inherited doctests;
course notes preserve raw schemas, IDs, code and outputs. Native whole-tree
Ruff and developer-guide validation pass. Exposure is now 144/244 scoped paths,
basic 25/26; two FASTA readers remain outside that denominator.

Owner smoke 40767706046 passes 4,028 native cases with sixteen optional skips,
but fails one addon signature assertion (2,394 pass, four optional skips):
5bcd2b760 added keyword-only `element` to native `extract`. The wrapper now
mirrors that argument, and all 22 read-tool cases pass, including independent
group/chain output parity with unchanged primary coordinates and scene. The
updated extraction guide example also passes. This receiving retains the failed
parent campaign and does not claim the newly integrated producer's CI is green.

Native uibcdf/molsysmt#520 remains open: appending named analyses with explicit
state associations can publish partially before raising. The consumer retains
the actual exception and quarantines the uncertain state; no scientific
workaround is introduced. Native attribute/box/analysis/output-form restrictions
remain visible. Native #515/#516 retain independent scope.

Host [source receipt](../managed_prefix_growth_receiving_20261028.json) records
38 focused passes, one inconclusive full-core quota attempt, 37 HDF5 recovery
passes, 168 affected passes and the subsequently regenerated inventory's 14
passes. Formatting-policy failures and AST-identical corrections remain
preserved. CI of 0a160feb found the new test incorrectly assuming in-place
remove at native 0.23.0. Test-only 4e1bf764 uses public extraction/domain
replacement without changing its correspondence assertions: eight cases pass
on current native source and eight with the cached original 0.23.0 package
using existing environment dependencies. This is not clean solver qualification.
The superseded CI's failed jobs remain evidence; only its active campaigns are
cancelled. Browser CI 40766765126 and four source controls pass on 0a160feb;
Qt 40766765134 fails separately in its experimental lane. Final-source host
and new provider CI remain pending; no blanket green claim is made.

Next: finish exact-source CI receiving, settle the separate `basic.view` bridge
and continue mechanics/preparation/editing qualification. Graphical tasks and
installed qualification remain under uibcdf/molsysmt#421 / uibcdf/molsysviewer#264.
Both 1.0 publications remain paused; dependency floors, tags and packages do not
change in this receiving.


Hosted handoff: provider 71fbe4f46 starts smoke
[40771740568](https://github.com/uibcdf/molsysmt/actions/runs/40771740568),
developer-guide 40771740601, Ruff 40771740580, dependency 40771740612,
policy 40771741163 and Conda governance 40771741328. At recording these are
queued. Final host 4e1bf764 starts core
[40771080559](https://github.com/uibcdf/molsysviewer/actions/runs/40771080559),
source pair 40771080794 and browser 40771080579; these remain pending/active.
Policy 40771082314 and Conda governance 40771082590 pass. Qt 40771080516
fails in its separate experimental lane. No duplicate dispatch is made.
All 277 Viewer reporting guards pass and generated queue indexes are current.
Native #522 is closed against the published guard/record; #520 remains open.
