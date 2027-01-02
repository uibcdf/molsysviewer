# Developer guide

[Issue tracking](ISSUE_TRACKING.md) records the internal tracker,
GitHub issue mappings and recovery status.

`devguide/` contains the repository's engineering contracts, current planning,
implementation references, and explicitly deferred work. It is not a changelog:
Git and `docs/content/developer/changes_notes.md` already preserve chronology.

## Read first

The current checkpoint gives the verified state, the next experiment and
the work that can proceed independently. For the active rendering work,
start with its offline preflight. [Current checkpoint](checkpoints.md#resume-in-one-page)
· [Resume development](checkpoints.md#resume-development)
For a first contribution, follow the [181L exercise and replay](rendering_first_task.md#first-day).
It begins with the [instructions for a fresh clone](performance/rendering_181l_20261215.md#verify-from-a-fresh-clone)
and ends with the [publication figure and review](performance/181l_publication_20261215.md).
The [shared data inventory](development_data.md) identifies reusable inputs
and evidence on Ixtlilton. The [rendering plan](pre_1_0_rendering_work_plan.md#delivery-order)
tracks progress and dependencies after the [0.26.0 source tag](next_tag_0_26.md).

For the joint 1.0 review, use the
[candidate checklist](checkpoints.md#candidate-acceptance-checklist). The
[release plan](path_to_1_0.md#documentation-review-handoff) defines the goal
for the documentation handoff, and the
[active robustness ledger](pending_proposals/pre_1_0_robustness_audit_and_action_plan_20261106.md#current-dashboard)
tracks individual work items. Read the active report for the chosen work
item. The experimental Qt-host migration is `uibcdf/molsysviewer#109`, and
the deferred version/dogfooding decision is `uibcdf/molsysviewer#113`.
The shared Linux Python 3.14 development recipe is maintained by
`uibcdf/molsyssuite#52`.

For feature placement and product scope, first apply
[`core_and_addon_boundary.md`](core_and_addon_boundary.md). It is normative for
the core visualization/add-on tools boundary; runtime availability is separate.

Use these documents in this order:

1. [`scene_contracts.md`](scene_contracts.md) is normative for scene state,
   regions, whole, color ownership, ordering, persistence, and scene objects.
   [`studio_interaction_contract.md`](studio_interaction_contract.md) specifies
   Studio navigation, lifecycle, native backend ownership and export delivery.
2. [`engineering_rules.md`](engineering_rules.md) defines implementation and
   verification rules.
3. [`session_reproducibility.md`](session_reproducibility.md) applies whenever
   user-created state is introduced.
   [Recorda coverage](recorda_provenance.md) identifies the provider and
   evidence for saved selections, measurements and interpreted exports.
4. [`architecture.md`](architecture.md) and
   [`digestion_and_dependencies.md`](digestion_and_dependencies.md) describe the
   Python/TypeScript boundary and the supporting UIBCDF tooling.
5. [`checkpoints.md`](checkpoints.md) starts with the current handoff and
   links to the ordered next actions. Its dated evidence is context,
   not a new release gate.
6. [`release_and_citation.md`](release_and_citation.md) defines the DOI, Zenodo,
   `CITATION.cff`, and post-release verification lifecycle.

When documents disagree, the contracts and current code win over plans, vision
documents, and historical audits.

## Current status and planning

The [pre-1.0 consolidation plan](pre_1_0_consolidation_plan.md) has 31
verified development tasks. Continue the
[speed review](pre_1_0_speed_and_maintenance_plan.md#how-to-start-and-judge-a-result).
The [first-pick study](performance/startup_20261228.md) separates software
rendering from the pending dedicated-display run. The
[HP35 recovery comparison](performance/startup_20261228.md#ordered-atom-identity)
isolates ordered atom labels. The [kernel and sender study](performance/opening_lifetime_20261228.md)
covers interruption and release. The [HP35 sender study](performance/hp35_sender_20261229.md)
separates Python recovery, binary delivery and fallback. The
[181L tab profile](performance/cold_tabs_20261229.md) locates the waits
on the software renderer. The [interaction profile](performance/interaction_181l_20261229.md)
separates event delivery, picking, drawing and the next frame callback.
The [Studio study](performance/studio_181l_20261229.md) checks the
System and Regions controls across three scenes. The
[loaded canvas study](performance/canvas_181l_20261229.md) follows
native hits and synchronized camera draws with those layers. Check the
[unit provider](units_and_quantities.md#checking-the-unit-provider)
before running any scientific controls.
Live GPU draw, pick and tab timings still
need the dedicated display.
Follow it with maintenance, then the human walkthrough and editorial review.
The final installed pair remains deferred.

The [View and Viewer work plan](view_and_viewer_work_plan.md) follows
the 181L Studio review. It covers [design decisions](view_and_viewer_work_plan.md#design-decisions),
[notebook redisplay](view_and_viewer_work_plan.md#jupyter-and-desktop),
[canvas and Studio/Add-ons popup targets](view_and_viewer_work_plan.md#popup-targets),
[draw completion](view_and_viewer_work_plan.md#activation-and-draw-completion),
client migration and [project saves](view_and_viewer_work_plan.md#saving-a-consistent-project).
The [implementation guide](view_and_viewer_implementation.md#current-handoff)
tracks the next task, dependencies, evidence and
[decisions requiring review](view_and_viewer_implementation.md#decisions-and-ownership).

The [rendering plan](pre_1_0_rendering_work_plan.md) covers reliable capture,
measured performance, publication figures and the optional Blender workflow.
The [0.26.0 work plan](next_tag_0_26.md) records scientific integrity,
installed integration and linked exploration. The [0.25.0 work plan](next_tag_0_25.md)
retains the scientific examples, wheel identities and topology benchmarks
behind the existing Forgejo source tag.
The [current checkpoint](checkpoints.md#resume-in-one-page) records the
source revisions, provider handoff and joint 1.0 issue milestone. The
[candidate checklist](checkpoints.md#candidate-acceptance-checklist) maps
the remaining staging, installed and documentation checks to their issues.

The [1.0 scope expansion work plan](pre_1_0_expansion_work_plan.md) sets the
proposed implementation order and acceptance cases for the expanded release.

### Dated status and receiving records

These records retain the states and inputs observed at their respective dates.
The [#344 follow-up](moving_capture_followup_receiving_20261117.json)
receives a stale adversarial capture precondition and the diagnostic observer's
classic-script corruption. A native negative also measures 23 unchanged
playback receipts that repeatedly regenerate Python summaries. Coalescing
passes 495 JS cases, types, normal builds and the focused native regression,
which observes zero duplicate receipts. The complete ordinary Jupyter guard
passes all eight moving saves and both popup cases. Native box and capture
pass in the shared runner; the lifecycle entry passes separately under its
original deadline. #344 remains active for covering source qualification and
review of the historical intermittent timeouts.

The [current capture-preparation receipt](live_capture_preparation_receiving_20261117.json)
delivers two guarded corrections: capture retains already applied dynamic
membership, and loaders omit Mol*'s unnecessary hidden unit-cell geometry.
Native causal controls, 495 JS cases, full box/lifecycle and actual Jupyter
work-file receiving pass; Movie passes separately. #344 remains open for
one unexplained moving-popup initialization timeout and current actual-host /
covering source qualification. The latest instrumented native-draw mismatch
is diagnosed as the popup observer corrupting its own classic test bundle;
the causal startup control receives the corrected module-script filter.
The later Linux
recovery passes 4,747 Python cases, all 25 notebooks and eight core entries,
including the corrected scientific mirror under
[#402](archive/mirror_picking_fixture_camera_clipping.md), then fails the
moving test's hold precondition after a successful save. Its corrected focused
primary setup passes; complete receiving remains pending. The
[mirror receipt](mirror_camera_clipping_receiving_20261117.json) retains
the native camera-depth/physical-pixel controls and failed covering run. Original
counters and final-candidate boundaries remain unchanged.

The [2026-11-17 camera/IPC receipt](camera_peer_and_ipc_receiving_20261117.json)
receives #400's idle camera-relay correction, #394's focused native keyboard
receiving and #401's complete 25-notebook IPC route. All 495 JS cases and
the complete scientific mirror/plot pass. The separate actual-Jupyter Movie
case passes, but the full work-file case fails its eighth moving capture;
[#344](pending_bugs/jupyter_moving_popup_capture_deadline.md) is active again.
Source CI `43823224361` remains failed despite all three Python hosts passing;
no replacement checkpoint or installed/final qualification is inferred.

The [2026-11-06 robustness audit](pending_proposals/pre_1_0_robustness_audit_and_action_plan_20261106.md)
under #315 owns the detailed work IDs, evidence boundaries and closure criteria.
Follow the [agreed closure route](path_to_1_0.md#closure-route) toward a
technically qualified tool whose documentation is ready for the maintainer's
final review. New design
recommendations remain distinguishable from previously approved task families.
The adopted [pre-1.0 Mol* integration review](pending_proposals/pre_1_0_molstar_integration_review.md)
under #369 is an additional required architectural review before that handoff,
with latest-release/development comparisons and explicit implementation and
dependency decisions.
The [current codec recovery](movie_codec_receiving_20261113.json) implements
explicit/automatic FFmpeg selection and receives native Studio AV1 plus
existing Movie/popup regressions. The [terminal source recovery](source_checkpoint_recovery_20261114.json)
receives 61 codec/export cases per native host and all twelve original
Unicode failures on Windows; #385/#169 are source-resolved. #386 now also
passes native Python receiving on all three hosts and all 25 Linux notebooks.
The [current followup](molstar_qualification_followup_20261114.json) preserves
failed full runs and receives #244's complete two-entry partition, #389's
matched original/repaired native picking and #390's native cell-provider
assertions. These three source defects are closed. The canonical prolonged
gate passes 30/30 cycles. Three-platform checkpoint `43646263694` on
`eae57346` fails after 53 complete core entries because the plot fixture reads
an already consumed reply list. [#391's receiving correction](archive/plot_authority_streamed_reply_receiving.md)
passes the complete plot entry locally, including 15 precision controls.
All nine Movie entries also pass together in scoped receiving `837`.
The single full Linux source recovery [43654425383](https://github.com/uibcdf/molsysviewer/actions/runs/43654425383)
fails on `2947c2fd` in a later independent static-page bootstrap wait, after
53 complete core entries. The [terminal receipt](source_core_terminal_receiving_20261114.json)
retains 4,732 Python passes, 42 explicit skips, all 25 notebooks and the two
original hash-verified ZIPs. The static failure cause and complete core gate
remain open; no original static console/DOM evidence was archived.
The earlier #388 click sequence retains its explicit causal limit.
Uninterrupted core and exact installed-candidate
acceptance remain separate; #369/#372 stay open.
The [prolonged receiving closeout](prolonged_receiving_closeout_20261114.json)
resolves #364's source-attribution correction and #356's measured retirement
defect. #354 remains partial with its original pre-save Python frame failure
correctly identified; MolSysMT #754 owns the receiver diagnostic gap. E2 and
the installed/manual exits remain separate from those source closures.
The [three-block closeout receipt](molstar_closeout_three_blocks_20261115.json)
now receives the complete scientific mirror and plot in hosted core, then
records a final Movie story selector failure after 62/63 entries. The complete
story passes locally after #395's test-only repair; an uninterrupted current
core pass and the new exact installed pair are still required. The old
1.0.0 MolSysMT staging files do not represent its current source.
The [structural-observables receipt](structural_observables_receiving_20261114.json)
now delivers D6.7 in source: 361 expert/panel cases and six actual-Jupyter
contact-cutoff decisions pass. The original ledger advances to 39/46
source-delivered; final applicable acceptance remains 1/46. These counts
do not measure total release readiness.
The [latest source recovery](molstar_closeout_three_blocks_20261115.json)
retains failed full run `43698930436`: 4,760 Python cases, 25 notebooks and
53 core entries pass, including [#397](archive/moving_work_file_popup_readiness.md),
then [#391](archive/plot_authority_streamed_reply_receiving.md) repeats a
static-bootstrap timeout. A real hidden iframe demonstrates animation-frame
polling starvation; timer polling with the unchanged deadline and its actual
hidden/revealed molecular regression pass the complete plot entry in `909`.
Historical visibility is unknown. The native Qt guard and 55-case source
integration with MT `96988b6e` pass. Actual-Jupyter
[#396](archive/jupyter_movie_seek_pending.md) reproduces in `910`: the
correlated action reaches Python about 35.5 seconds after the browser records
its send. A kernel-only reproduction now isolates the ipykernel 7.3.0 comm
stall; original 7.4.0 bytes pass 30 native cycles and the maintained complete
Movie pytest in `916`, including ten edit/seeks. Recipes require >=7.4.0;
[MolSysSuite #200](https://github.com/uibcdf/molsyssuite/issues/200) owns the
unchanged legacy-prefix transition. Exact installed pair and
postponed human exits remain distinct and open.
The [earlier complete source checkpoint](https://github.com/uibcdf/molsysviewer/actions/runs/43748320908)
receives `3aff1d48` / published MT `bc5a9297` on three Python 3.14 hosts,
now successful on all hosts, with all 63 Linux core entries and 25 notebooks.
Previous `43743095366` fails one stale environment-test expectation per host
after the ipykernel floor change. Its corrected assertion and four-recipe
guard pass 549 selected checks. Native JUnit records 4,764 Linux, 4,733 macOS
and 4,737 Windows passes, with explicit skips and no failures/errors. All six
original ZIPs match GitHub hashes. The source run assigns no
candidate version/tag and is not an installed package gate.
The complete gate closes the source-receiving reports
[#244](archive/scientific_mirror_aggregate_budget_recurrence.md),
[#391](archive/plot_authority_streamed_reply_receiving.md),
[#395](archive/movie_story_saved_key_action.md) and
[#397](archive/moving_work_file_popup_readiness.md). Their original failed and
resource-interrupted campaigns remain preserved; these additional receiving
closures do not increment the original 46-outcome counter.
The [#396 actual-Jupyter Movie source closure](archive/jupyter_movie_seek_pending.md)
now additionally receives current exact MT source and original kernel 7.4.0:
ten same-kernel edit/seeks and all eight phases pass in guard 933. Operational
legacy-prefix adoption and installed/human qualification remain separate.
The [initial-canvas audit](archive/initial_jupyter_canvas_timeout_audit.md)
is technically resolved after Diego accepts the >=7.4.0 notebook host profile
and MolSysMT closes #615 in `5afa582f8`. Controlled 919/923 plus normal
current-source 928 receive the shell mechanism and 3,983-atom scene/new draw
in 10.79 seconds. The original event's exact cause remains unproven. D5.4 is
source-delivered once: **40/46 (87.0%)**; final applicable acceptance remains
**1/46**, with final artifacts, shared-prefix #200 and human exits separate.
The independent [#392 bootstrap lock fix](archive/runtime_source_replies_require_scene_lock.md)
retains its own causal scope. C4's later causal context correction and complete
hosted controls/scientific mirror now source-close #305/#325 and advance the
current original counter once to **41/46 (89.1%)**, with final acceptance
**1/46 unchanged**; the [current receipt](residual_four_issues_receiving_20261116.json)
retains the other failed gates and the separately passing owner Jupyter cycle.
[MolSysMT #763/#766](https://github.com/uibcdf/molsysmt/issues/763)
are corrected in `b8c798474`: [independent source receiving](residual_four_issues_receiving_20261116.json)
passes 114 scientific controls and both complete public Viewer loads,
preserving 53,592/98,986 atoms and their identities, coordinates and bonds.
Large-system rendering and installed/candidate qualification remain separate;
this is distinct from first-canvas startup.
The [current four-issue follow-up](residual_four_issues_receiving_20261116.json)
source-closes #305/#321/#325 and receives #344's primary capture correction.
Actual current #354 receiving now passes thirty complete cycles in one kernel,
with independently observed Python authority before every save; its original
cause remains unknown and the issue stays partial. #400 owns independent HTML
startup. Covering `43816742412` fails one shared pytest-workflow contract on
all three hosts. #399's fifth-command inventory and executable rerun override
are corrected locally; all 518 scoped checks pass, with replacement full
checkpoint `43823224361` in progress. Original source delivery stays 41/46 and final
acceptance 1/46; package/publication and postponed human exits remain separate.
The [Movie keyboard receipt](movie_authoring_keyboard_receiving_20261114.json)
source-resolves #393 with causal tab-stop receiving, all three endpoint paths,
the complete native authoring/export entry and all 491 JS cases. Full M2
host/accessibility and installed/human acceptance remain open.
Source checkpoint [43662871581](https://github.com/uibcdf/molsysviewer/actions/runs/43662871581)
passes three Python hosts and 25 notebooks, then fails core entry 35 at the
DataCard applied-frame boundary. [#394's correction](archive/datacard_applied_frame_receiving.md)
passes the complete card entry locally; complete current core remains open.
[MolSysMT #754 receiving](receiver_754_independent_receiving_20261114.json)
now passes 72 controls independently, with real plain-Jupyter and synthetic
controller scopes separate. Original #354/#615 causes remain unresolved.
The complete Linux recovery [43678661843](https://github.com/uibcdf/molsysviewer/actions/runs/43678661843)
on `a8fc5273` passes Python and all 25 notebooks, but its outer runner kills
the scientific mirror at 300 seconds, entry 4/63. [#244 is reopened](archive/scientific_mirror_aggregate_budget_recurrence.md);
later core guards are unreached. After the original resource interruption,
the committed receiver now passes one complete real molecular cycle on
`a8fc5273`; both attempts retire all their owned processes. This does not
explain the historical frame disagreement or replace prolonged acceptance.
Execution has started: approved private evidence custody is received; factory
failure cleanup and non-destructive state validation are delivered with their
scoped guards. Their hosted receiving remains separate. The active ledger owns
the progress denominator, current percentage and remaining work.

The retained product scope includes the provider-owned Molecular tools workspace: System tasks,
Geometry transforms/fitting/bounded periodic tasks, Chemistry inspection and
preparation, and Analysis distance/neighborhood tasks with explicit core scene
actions are implemented in contribution source. The expert force/reference
readers and managed protonation consume native science and public maps. Follow the
[current handoff](checkpoints.md#resume-in-one-page),
[ordered next actions](checkpoints.md#what-is-next) and
[receiving record](molsysmt_reference_receiving_20261106.json). Human review is
postponed; hosted/owner/installed gates and future publication remain separate.
The dated records below retain their original inputs.

**Molecular tools and execution platforms received — 2026-11-05:**
[MolSysMT PR #543](https://github.com/uibcdf/molsysmt/pull/543), `e3d5d21a5`,
receives native `50854766d` with document conflicts resolved. Expert exposure
remains 242/245 dated functional paths (build 31/31); scientific algorithms and
backend bytes remain native. Independent ions/solvation, distinct OBC models
and native #559 engine-owned platform admission are received. Only System /
Remove atoms is graphical; other tasks remain planned. Viewer runtime ecf4635e
and its generic panel corrections are unchanged.

The [current receipt](molsysmt_platform_receiving_20261105.json) records 4,512
complete addon/integration passes, 481 native/tool controls, 85 owner docs
controls and 17 Viewer boundary cases in separate overlapping scopes. CPU and
Reference use independent energy, pair and minimization checks; GPU/device
execution is not qualified. Real Mol*/ESM/Python receiving again checks 1TCD
removal, rendering, CSS, remount and synchronization-only recovery. All 4,270
final source/test inputs and recorded providers remain unchanged through the
gate; owner course code/outputs/IDs/metadata remain preserved.

Native #583 attribution and #584 constraints-query defects remain reported;
#582 recipes and #572/#576 remain separate. The proposed #587 tool fix now
acquires all issue pages: 519 live issues include old #22/#25. Its
[receipt](molsysmt_board_pagination_receiving_20261105.json) preserves three
genuine label discrepancies and the notices in
[MolSysSuite#171](https://github.com/uibcdf/molsyssuite/issues/171) and
[MolI#85](https://github.com/uibcdf/moli/issues/85). Notice is not canonical adoption.
Owner review, queued exact-head CI, remaining tasks, live Jupyter/Qt/popups and
installed qualification remain pending. Both 1.0 publications stay paused.

Earlier native model/ion, board-tool and initial System-panel evidence keep
[their original source scopes](molsysmt_native_model_ion_receiving_20261105.json).




Earlier explicit water construction retains its
[original receipt](molsysmt_water_factory_receiving_20261105.json).

Earlier navigation and native repair receiving retains its
[original receipt](molsysmt_navigation_receiving_20261105.json).

- Earlier independent protonation receiving retains its
  [original receipt](molsysmt_protonation_receiving_20261105.json).

- Earlier independent solvation and native #504 receiving retain their
  [original receipt](molsysmt_solvation_receiving_20261105.json); native #574/#575
  retain their [issue handoff](molsysmt_solvation_issue_handoff_20261105.json).

- Earlier nonbonded-energy receiving and native force request #572 retain their
  [original receipt](molsysmt_nonbonded_receiving_20261105.json).

- Earlier naming/alternate-site receiving remains preserved in its
  [original receipt](molsysmt_naming_alternate_repair_receiving_20261105.json).

- Missing-bond receiving and its strict inventory recovery are complete in source;
  [original evidence](molsysmt_bond_inventory_recovery_20261105.json) is retained.

- **Native reference-map repair received by the addon — 2026-11-04:**
  [MolSysMT PR #543](https://github.com/uibcdf/molsysmt/pull/543), source
  `8fc115e2eb8aff41345696d067e600819c6ad51d`, receives the owner's #554
  commit without changing addon runtime or Rust/backend bytes. All 3,796 addon
  cases pass with zero omissions, including 178 new consumer guards; 720
  directed native/template and 533 route/documentation checks pass separately.
  Source exposure stays 216/244. New-head CI and owner acceptance remain
  pending; #549, remaining tools, GUI and installed receiving stay separate.
  Viewer #295 is resolved by original ZIP/JUnit receiving on all three source
  hosts; the separate general matrix still awaits four macOS cells. Browser/Qt
  and all four Linux cells pass on `793a92db`. No candidate or publication.

- **Public-provider CI and distribution source recovery — 2026-11-04:**
  [Receiving](public_provider_ci_compatibility_20261104.md) identifies the
  immutable 0.23.0 provider's #431 boundary and selects pandas 2.3.3 for its CI;
  corrected-source/pandas-3 receiving remains explicit. The original local
  full failure retains 3,365 passes; all 31 failed/error cases recover in a
  36-case pass with Node 22 and permitted localhost/Chrome. This is aggregate
  evidence, not a new single full green run or hosted matrix. #292 receives
  minimum/current wheel/sdist/license proof and #293 immutable local publisher
  adoption. [#294](pending_proposals/public_artifact_current_scene_contracts.md)
  remains partial for a covering artifact and private initialization receiving.
  The [receipt](public_provider_distribution_receiving_20261104.json) preserves
  inputs, original failures and scope. No release/candidate or runtime change.
  The earlier macOS input-guard failures are resolved in
  [#295](archive/source_pair_pandas_guard_portability.md): source pair
  41899772394 passes Linux, Windows and macOS, with original ZIP hashes and all
  fourteen guard cases verified on each host. Four general-matrix macOS cells
  remain queued; that overall matrix is not declared green. The initial
  [receiving](ci_guard_portability_receiving_20261104.json) retains its inputs.

- **Combined addon receiving published — 2026-11-04:**
  [MolSysMT PR #543](https://github.com/uibcdf/molsysmt/pull/543), source
  `d257b6789`, retains integrated metadata #538/#540 and all 57 element paths,
  adding independent export-name projection. Frozen addon regression passes
  3,618 cases; a later docstring-only native merge passes 1,081 scoped cases
  and sixteen examples with executable AST equivalence retained. The
  [receipt](molsysmt_name_projection_receiving_20261104.json) separates those
  inputs, original failed CI and pending new-head/owner/installed qualification.
  Branch exposure is 216/244, build 15/30. #548/#550/#552 are received;
  #549/#554 remain native limits of that input; the newer #554 receiving is above.
  Continue public-provider CI and distribution
  #292–#294 before further breadth. #264 stays partial; no release or candidate.

- **Detached build preparation received — 2026-11-03:**
  [MolSysMT PR #543](https://github.com/uibcdf/molsysmt/pull/543) adds independent
  covalent inference, AutoDock typing and charge assignment. Native `333d0808c`
  repairs canonical codes and protected-end cap names; obsolete live warnings
  are updated. Complete addon receiving passes 3,368 cases, including 44 new ones.
  The [receipt](molsysmt_build_assignments_receiving_20261103.json) records
  204/244 branch exposure (build 14/30, element 57/57), remaining native limits
  and separate hosted/owner/installed gates. #264 stays partial.

- **Chain/entity readers delivered — 2026-11-03:**
  [MolSysMT PR #543](https://github.com/uibcdf/molsysmt/pull/543) now contains
  seventeen element paths, including nine current-primary readers. Complete
  addon receiving passes 2,687 cases, with 93 new hierarchy guards. The
  [receipt](molsysmt_element_hierarchy_receiving_20261103.json) records branch
  exposure 161/244, native projection effects and the corrected hosted test
  list. Owner integration and final-head CI remain pending; #264 is partial.

- **Explicit element utilities delivered — 2026-11-03:**
  [MolSysMT PR #543](https://github.com/uibcdf/molsysmt/pull/543) adds eight
  lifetime-bound explicit-input utilities, with 2,594 addon cases passing,
  including 132 new guards. The
  [receipt](molsysmt_element_utilities_receiving_20261103.json) records branch
  exposure 152/244 and the unintegrated 163/244 union with #538/#540. Owner
  integration and later native #542 repair receiving stay separate; #264 is partial.

- **Attribute helpers delivered — 2026-11-03:** [MolSysMT PR #540](https://github.com/uibcdf/molsysmt/pull/540)
  provides all seven explicit metadata utilities. Complete addon receiving passes
  2,579 cases, including 126 new cases. The
  [receipt](molsysmt_attribute_tools_receiving_20261103.json) separates native
  repair receiving, source qualification and pending owner integration. Branch
  exposure is 151/244; integration with #538 requires 155/244. #264 stays partial;
  #537/#539 and owner integration remain separate. No new host or release claim.

- **Supported reports source increment — 2026-11-03:** owner branch `4e1a06ee1`
  implements the four metadata reports; 2,527 addon cases pass, including 74 new
  cases. Branch exposure is 148/244, with no host change and main integration
  pending. The [receipt](molsysmt_supported_tools_receiving_20261103.json) retains
  scoped checks and successful source-smoke receiving (four optional Ackredit
  skips in the hosted addon tier). #264 remains partial;
  no installed pair or release is claimed.

- **Addon metadata preparation — 2026-11-03:** #264 retains 144/244 exposed
  paths. The [review](molsysmt_metadata_tools_review_20261103.md) dispositions
  all 100 unexposed paths and prepares eleven explicit-input metadata contracts,
  without implementing new methods. Native bond-dependency and cold alias
  findings are reported as MolSysMT#534/#535; installed receiving proceeds
  separately under #269 after #533's repair. Owner-side API references remain
  in MolSysMT.

- **Chemical-domain source receiving completed — 2026-11-03:** #269 combines the successful original Windows/macOS cells with Linux recovery 41714550124 (3,358 Python passes, five copy guards, 44/44 browser suites and 25/25 notebooks); the [resolved record](archive/chemical_domain_source_receiving.md) and [receipt](chemical_domain_installed_receiving_20261103.json) retain exact sources, original failures and artifact hashes without a new release claim.

- **JavaScript source coverage — 2026-11-03:** #290 corrects esbuild maps and
  c8 filtering and rejects empty, unmapped and non-production reports. All 335
  unit cases and seven real-tooling/negative controls pass; 93 production sources
  now have measured line/function coverage. The
  [receipt](js_source_coverage_receiving_20261103.json) retains counts, hashes and
  scope. Hosted JS steps pass in 41667711689; original LCOV matches local bytes.
  The [resolved report](archive/js_coverage_report_is_empty.md) keeps the
  overall Python workflow's separate pending state. No runtime/package/release change.

- **Source and distribution receiving — 2026-11-02:** #259 receives independent
  molecular/analysis/visual copies in source. The complete current-provider core
  passes 3,344 cases with 21 justified omissions and 14 Qt cases deselected;
  #269 remains blocked on the provider's installed Rust export manifest. #264
  stays partial at 144/244 inventoried expert paths. #285/#288 receive runtime
  floors and the [maintained route review](runtime_dependency_review_20261102.md).
  #289 qualifies coverage-tool-only advisory corrections with zero live npm
  advisories and 335 real Node 22 tests; #290 owns the independently reproduced
  empty LCOV. The [receipt](chemical_domain_receiving_20261102.json) preserves
  exact sources, prior failures and qualification limits. No tag or package.

- **Standalone final source review — 2026-10-29:** the shared live Qt workbench
  now also honors full-system visual selections and negotiates its real binary
  path before numeric JSON. Related contracts, JS units and native/software Qt
  guards pass, including hosted Qt 13/13 and core browser 44/44.
  [Final receiving](standalone_final_review_20261029.md) records
  broad/hosted status and the remaining human/platform/addon scope. Qt stays
  experimental; no release, tag or new package.

- **System composition received in source — 2026-10-28:** provider `71fbe4f46d3c70e4e973c8025f01752a8c9b1084` adds
  `basic.add`, `append_structures`, `merge` and `concatenate_structures`.
  Bound destination edits use explicit managed prefix maps; collection inputs and
  independent results remain explicit. Source exposure is 144/244 paths (basic
  25/26), plus two separately counted FASTA readers. The receiving record retains
  52 directed checks, the quota-interrupted regression and selective recovery,
  new owner-source receiving and the test-only native #522 correction. Native
  #520 partial append remains open. Host `4e1bf764` corrects a test's unsupported
  0.23.0 in-place assumption; all eight growth checks pass with both current
  source and the minimum public native package. Hosted qualification remains in
  progress; Qt remains experimental. See [receiving](pending_proposals/molsysmt_tools_addon_receiving.md#system-composition-received-in-source--2026-10-28).
  No installed-artifact qualification, package or 1.0 publication is claimed.

- **Basic maps and explicit file tools received in source — 2026-10-28:**
  provider 9f6e2e011 adds eleven expert methods. Basic 21/26 and H5MSM 7/7 bring
  scoped exposure to 140/244; two raw FASTA readers are counted separately.
  All 41 directed / 6,024 joint cases and 65 guide blocks / 305 doctests pass;
  source/backend hashes and raw notebook schemas stay unchanged. Original
  9f6e2e011 smoke/devguide runs are cancelled; four auxiliary controls pass.
  Successor 1f0bef212 smoke 40754038881 passes 4,028 native / 2,395 addon
  cases with sixteen/four optional skips; all its triggered controls pass.
  Another 600 affected checks pass on that successor. See [receiving](pending_proposals/molsysmt_tools_addon_receiving.md#basic-maps-and-explicit-file-tools-received-in-source--2026-10-28).
  No core/GUI/dependency/package change or 1.0 publication is introduced.

- **Canonical interaction expert paths complete in source — 2026-10-28:**
  provider b0f21e58d110e7447b1cdccc3eea421675c67222 adds the four remaining families: 15/15 canonical paths,
  131/244 inventoried callable paths. All 133 directed cases, a frozen 5,840-case
  regression, 1,004 current-source checks and 61/279 current examples pass.
  Native uibcdf/molsysmt#515 full-suite failures and uibcdf/molsysmt#516 selector limitations remain visible;
  all six hosted source controls later pass, including 4,028 native / 2,354
  addon smoke cases with sixteen/four optional-provider skips. See
  [receiving](pending_proposals/molsysmt_tools_addon_receiving.md#canonical-interaction-expert-paths-completed-in-source--2026-10-28).

- **Three chemical contact families — 2026-10-27:** provider 24ee46486fec5c19da847a61229f553f5200921e
  adds ionic, hydrophobic and halogen detection. All 76 directed / 4,915 joint
  regression cases, 57 guide blocks / 241 inherited examples and 32 package
  guards pass. Inventory: 127/244 paths, interactions 11/15. Five source controls
  pass; original smoke 40618125703 is cancelled. Later 2083a105b source
  passes its separate smoke. See
  [receiving](pending_proposals/molsysmt_tools_addon_receiving.md#ionic-hydrophobic-and-halogen-detector-families-received--2026-10-27).

- **Expert interaction detectors — 2026-10-27:** provider 8d129124e adds
  three hydrogen-bond detectors and canonical disulfide candidates. All 65
  directed / 4,710 joint regression cases and 54 guide blocks / 214 inherited
  examples pass. Inventory: 124/244 paths, interactions 8/15. Native supplied
  donors are tracked in uibcdf/molsysmt#511. Five source controls pass;
  scientific smoke 40613617586 passes with 3,595 native / 2,142 addon cases
  and thirteen/four optional-provider skips. See
  [receiving](pending_proposals/molsysmt_tools_addon_receiving.md#expert-hydrogen-bond-and-disulfide-detectors-received--2026-10-27).

- **Hydrogen-bond sites and directions — 2026-10-27:** provider b50edcc52 adds
  four explicit nested expert tools, independently of core visualization. All
  44 directed / 4,536 regression cases and 52 guide blocks / 184 inherited
  examples pass. Inventory: 120/244 paths, interactions 4/15. Native limits
  are uibcdf/molsysmt#506, #507, #508 and #509. Five exact-source controls pass;
  scientific smoke 40608186286 is cancelled without a completed addon tier. See
  [receiving](pending_proposals/molsysmt_tools_addon_receiving.md#build-source-ci-completed-and-hydrogen-bond-sites-received--2026-10-27).

- **Eleven native build audits — 2026-10-27:** provider 11e7ab7f0 adds eight
  explicit readers without molecular repair or scene updates. All 62 directed
  cases, one frozen 4,414-case joint regression, 50 guide blocks and 163 inherited
  examples pass. Inventory: 116/244 inspected paths, build 11/30. Native
  multi-structure solvation is uibcdf/molsysmt#504; CIP metadata remains #503.
  Five source controls pass; main smoke 40598293439 is cancelled at installation.
  Fixed-ref recovery 40598751459 passes 3,431 native / 2,033 addon cases, with
  fifteen optional Ackredit skips. See
  [receiving](pending_proposals/molsysmt_tools_addon_receiving.md#eleven-build-audits-received-in-source--2026-10-27).

- **Complete physchem / initial build — 2026-10-27:** provider 511fafb54 exposes
  all 34 reviewed physchem paths and three build diagnostics. The full expert
  final inventory finds 108 exposed / 244 inspected callable paths, including
  aliases/utilities and two native MD stubs; broader modules remain. The 40 + 18 new directed cases
  pass. A 4,283-case regression has one corrected packaging-allowlist failure;
  32 packaging/command/inventory and 115 help follow-ups pass, with 49 guide
  blocks / 155 inherited examples. Corrected CI 40585977458 passes with
  3,365 native / 1,971 addon cases and fifteen optional Ackredit skips; five
  other controls pass. Tooling-only inventory completion is 4e544cb12. See the
  [receiving record](pending_proposals/molsysmt_tools_addon_receiving.md#complete-physchem-and-initial-build-tools--2026-10-27).

- **Explicit chemical readers — 2026-10-27:** provider 636003965 exposes
  AutoDock typing, CIP and explicit partial-charge calculations: 28 of 34
  reviewed physchem paths. All 3,819 regression cases (69 new directed cases)
  and 45 guide blocks / 109 inherited examples pass. Prior source CI closes
  uibcdf/molsysmt#500/#501 and #499 has 80 directed receiving passes. Native
  uibcdf/molsysmt#503 remains a nested-reference ownership limit. New-source
  CI 40580219002 fails on an orphan test-file command; its full-list repair is
  received in the next phase. See the
  [receiving record](pending_proposals/molsysmt_tools_addon_receiving.md#explicit-chemical-readers-received--2026-10-27).

- **Bound molecular descriptors — 2026-10-27:** provider ea9fff339 exposes
  lipophilicity and receives all seven native TPSA/descriptor contribution
  levels. The source facade has 25 of 34 reviewed physchem exports. All 122
  directed cases, the frozen 3,589-case regression and 43 guide blocks / 98
  inherited examples pass. The
  [receiving record](pending_proposals/molsysmt_tools_addon_receiving.md#lipophilicity-and-descriptor-contributions-received--2026-10-27)
  retains output/context maps, H attribution and scientific limits. Native
  hierarchy repairs pass directed receiving. Follow-up 4ad988584 fixes two
  fixtures (210 cases) and raises the CI budget under uibcdf/molsysmt#500/#501.
  Earlier timeout and failed runs stay non-success evidence; corrected-source
  CI 40575948453 passes with its recorded optional skips and pre-repair #499
  xfail; #500/#501 are closed. GUI and installed qualification remain separate.

- **Molecular TPSA addon reader — 2026-10-27:** provider f55d7c2f7 exposes
  the native molecule-level descriptor with explicit states/variant and optional
  provenance report. The facade has 24 wrappers; the latest committed native
  inventory has 34 after lipophilicity was added. All 53 directed cases, 3,294
  frozen regression cases, 158 incoming-refactor checks and 41 guide blocks / 94
  inherited examples pass with their distinct scopes. Both exact source CI runs
  pass (2,645 native / 1,718 addon cases, five optional Ackredit skips each). The
  [receiving record](pending_proposals/molsysmt_tools_addon_receiving.md#molecular-tpsa-receiving--2026-10-27)
  keeps native #494/#495 limits, overlapping owner work and installed/GUI scope
  separate. The previous Viewer E2E 40454434547 passes 44/44 on 386ed937.

- **Reference-scale addon readers — 2026-10-26:** provider `efc9b94f3` adds
  bulkiness and required-category secondary-structure propensity mirrors. The
  source facade exposes 23 of 33 inspected physchem functions, with native
  quantities/arrays and explicit scientific limits preserved. The
  [receiving record](pending_proposals/molsysmt_tools_addon_receiving.md#bulkiness-and-propensity-mirrors-received--2026-10-26)
  separates the 3,144-case frozen regression from 596 incoming-source checks;
  all six exact-source controls pass (2,576 native / 1,666 addon cases,
  three optional Ackredit skips). GUI/installed qualification remain separate.

- **Core/add-on product boundary approved — 2026-10-22:**
  [the normative decision](core_and_addon_boundary.md) defines core as molecular
  visualization/exploration, including qualified calculations directly creating
  visual content. Additional preparation, editing, general analysis and domain
  tools belong to add-on/scientific interfaces. A redesigned MolSysMT tools
  add-on has experimental source `basic` readers, independent outputs,
  retained-axis edits/synchronization, eleven `topology` readers and eighteen
  `structure` calculations and managed native translation/rotation/reflection, rigid fitting, explicit centering, single-structure displacement, principal-axis alignment and both dihedral editors, plus thirteen PBC tools
  and thirty-four physchem source wrappers plus eleven build diagnostics, including TPSA/lipophilicity, contribution levels, chemical typing/stereo/charge and independent template operations, with strict bulkiness/propensity reference lookups, formal-charge/hydrophobic/halogen features, aromatic participant/flag readers, detached chemistry reports, native/table-unit limits and bounded CPU SASA receiving; the
  [receiving record](pending_proposals/molsysmt_tools_addon_receiving.md) names
  exact scope and tests. The backend remains required and legacy addon routes
  remain refused. Python remains the primary headless foundation.
  General automatic edit observation is no longer required; the consumer
  request in uibcdf/molsysmt#413 is withdrawn and closed.
  [Explicit reconciliation/tool coordination](linked_molecular_edits_design.md)
  needs operation-level qualification, deferred-update safety and optional
  recovery contracts. [#262](archive/replacement_load_retains_scene_history.md)
  is fixed independently; the pre-existing box-fixture issue is #263.
  The withdrawn native-Studio expansion plan has been removed at the
  maintainer's request. The new [MolSysMT tools add-on plan](molsysmt_tools_addon_plan.md)
  records accepted requirements: broad expert module/function mirroring,
  implicit current `view.molsys`, thin scientific wrappers and independent
  task-oriented GUI design. Native mutation/return semantics are preserved;
  admitted bound edits synchronize by default and independent results require
  explicit adoption. [Technical receiving](molsysmt_addon_receiving_contract.md)
  is now tracked in uibcdf/molsysviewer#264 and uibcdf/molsysmt#421. The provider
  original source ledger accounts for 267 tracked exports, including
  aliases/support. A 2026-10-23 name-only refresh finds 271; the four new paths
  remain pending adaptation. Broader effect review and qualification remain
  pending. Implementation is owned by the provider repository and undertaken
  by this development effort.
  The [source inventory](studio_molsysmt_operation_inventory.md),
  [operation/recovery proposal](studio_molecular_operations_design.md) and
  [six acceptance scenarios](studio_foundation_workflow_contracts.md) remain
  design inputs. Earlier native-Studio layouts in the
  [prototype review](studio_task_design_review.md) need reassessment; their
  existing evidence does not qualify the new layout. The new tools entry point,
  per-view binding and factory diagnostics have initial source receiving;
  broader edits/namespaces, panels, public package compatibility, freeze and
  publication remain pending. No scientific API is removed.
  Validation: 273 offline link/reporting checks pass, the documentation builds,
  all 174 fixed-source inventory hashes match, and original prototype hashes
  remain unchanged. These checks do not qualify new runtime behavior.

- **Before-documentation cleanup completed — 2026-10-22:** #256 and #260 are
  resolved with local guards, three actual ordinary-cancellation probes and
  current-matrix watermark receiving. The single full local core passes 3,224
  cases; [receiving](pre_documentation_cleanup_20261022.json) keeps operational
  and prior scientific source scopes separate. #261 repairs the final board
  verifier's truncated inventory; complete live reconciliation passes. Both
  handoff anchors are current.
  [#259](archive/native_copy_contract_receiving.md) remains scoped
  provider receiving; #93 waits for immutable policy/caller/badge adoption.
  These gates cover the existing baseline. The former Studio expansion plan
  is withdrawn; new add-on scope needs its own review. No candidate freeze or publication.

- **Routine Python 3.14 migration completed — 2026-10-21:** source `308ce8fb` passes all eight Linux/macOS 3.11–3.14 cells, the three-host 3.14 source pair and both 44/44 core-browser lanes. API resolution and JS unit/coverage (332/332 in each invocation) execute on Linux 3.14. [Receiving](routine_python314_migration_20261021.json) preserves the local 3,163-pass run, both public recipe dry runs, Sphinx and notebook provenance. The prior routine 3.13 transition is complete. #93 remains partial only for the central immutable admission snapshot and its caller/badge adoption. Qt retains two experimental live failures and ten passing offscreen probes; no freeze or publication.

- **PHMT manual smoke completed / #93 reconciled — 2026-10-21:** Diego confirms all six popup steps as well as Render/Clear and caller-sphere preservation. [Human receiving](pharmacophore_manual_receiving_20261021.json) completes sections 1–3 after the passing 90ebad6d CI; #257 remains resolved. [#93 reconciliation](python314_reconciliation_20261021.json) confirms core Python 3.14 admission and keeps the issue partial for the explicit routine 3.13 recipe/job transition and the central immutable policy delivery. Published policy 1.5.9 and the current 1.5.7 caller still freeze `authorized`; no caller/badge or science change is made from moving central main. No candidate freeze or publication.

- **Human shape-only receiving completed — 2026-10-21:** Diego confirms actual PHMT/Jupyter Render shows both pharmacophore sites and Clear removes them while preserving the independent sphere. [#257 is resolved](archive/shape_only_geometry_not_visible.md), with [human receiving](pharmacophore_manual_receiving_20261021.json) complementing the completed 90ebad6d source CI. Confirmation of the manual independent-window section is requested separately; automated popup guards retain their scope. Finish that manual receiving before reconciling #93. No candidate freeze or publication.

- **Canonical modes / exact-source CI completed — 2026-10-21:** source `90ebad6d` passes all required gates in the [new receipt](canonical_modes_source_ci_20261021.json): six Python 3.11–3.13 cells, all three Python 3.14 hosts, 44/44 core browser suites in both browser lanes, JS unit/coverage 332/332 and notebooks 25/25 in both notebook lanes. The Python 3.14 source pair retains fixed MolSysMT 0.23.0 / `46ef28eb`. Qt remains experimental: two live bridge/WebGL failures and ten passing offscreen probes. Next, resume the actual PHMT/Jupyter visual smoke for [#257](archive/shape_only_geometry_not_visible.md), then reconcile #93; the immutable policy/caller/badge update remains separate. Save outputs, reload the notebook page and restart the 3.14 kernel for manual receiving. No candidate freeze, artifact qualification or publication.

- **Shape-only receiving and canonical modes — 2026-10-21:** the PHMT/Jupyter smoke exposed [#257](archive/shape_only_geometry_not_visible.md): native shape-only geometry existed but the initial camera never framed it. The source correction now commits geometry and requests the first reset without waiting on cached zero Mol* bounds; deliberate viewpoints remain preserved. Actual PHMT Python Render/Clear passes; human browser retest remains pending. Under [#258](archive/retire_classic_canvas_controls.md), Classic is retired and Diego approves `viewer_mode=standard|cinema` and `controls_mode=compact|cinema`, with legacy UI normalization and independent panel-layout names retained. [Receiving](shape_only_controls_validation_20261021.json) separates local checks, prior source CI and new hosted/manual qualification. Finish this retest before #93; no candidate freeze or publication.

- [Final-source CI — 2026-10-21](final_source_ci_20261021.json): accepted source d126c5a1 passes six Python 3.11–3.13 cells, all three Python 3.14 hosts, core browser 44/44, JS unit/coverage 330/330, notebooks 25/25, policy and Conda governance. Qt separately retains two bridge/WebGL failures and ten passing offscreen checks. Next, resume the real PHMT/Jupyter smoke, then reconcile #93 with central admission; the new immutable policy reference is still awaited for caller/badge refresh. [#256](archive/ci_jobs_ignore_cancellation.md) tracks a newly reproduced workflow-cancellation defect; superseded runs were cancelled without touching final receiving. Candidate freeze and publication remain unauthorized.

- [Before-documentation review — 2026-10-21](pre_documentation_review_20261021.json): the initial 29-issue audit identifies no new notebook-core defect. Its queued CI snapshot is superseded by the final-source receipt above. Opacity 98/90/80 is human-accepted; broad documentation follows the requested CI → manual PHMT/Jupyter → #93 sequence.

- **Earlier phase — 2026-10-20: TcTIM / 1TCD pre-1.0 dogfooding with Diego and Liliana.** [Welcome #247 is confirmed resolved](archive/initial_welcome_human_retest.md) by human retest, complementing the guarded source fix and actual-Jupyter receiving. Earlier persistence remains unexplained despite kernel restart/cache reload. [The receipt](initial_welcome_validation_20261020.json) preserves evidence scopes; #248 stays resolved. No candidate freeze or publication is authorized. [Studio handoff #250](archive/studio_remains_in_canvas_popup_after_popout.md) now hides/restores the source panel while preserving notebook layout; [receiving scopes](studio_panel_handoff_validation_20261020.json) remain explicit. Studio now starts unlocked (#252) and its independent popup offers fullscreen (#253); [#251](archive/canvas_popup_blinking_text_caret.md) is now human-confirmed: the cursor has disappeared. Diego confirms the larger #255 card and retains whole-card transparency under #254, accepting three levels 0.98/0.90/0.80, with 0.98 initially. [The restoration receipt](studio_opacity_restoration_20261021.json) records this follow-up; [the preceding source receiving](studio_card_validation_20261021.json) retains its original scope.

- [Latest support receiving — CI follow-up closed](support_library_receiving_20261014.json): SMonitor 0.21.0 build 2 is verified in development; 191 consumer checks pass with 14 intentional skips. Exact 85d30478 hosted scientific 6/6, core browser 43/43, JS unit/coverage, policy and Conda governance pass. Qt retains two bridge/WebGL failures; later scheduled successes only checked backlog and skipped testing. Broad public documentation is next; manual PHMT/Jupyter remains postponed, 0.25.0 unfrozen and both 1.0 publications paused.

- [Latest source hardening](addon_discovery_dependency_validation_20261013.json): #233/#242/#246 fixes pass focused guards, the clean locked npm graph has zero advisories with Mol* 5.4.1 preserved, and published SMonitor 0.20.0 / DepDigest 0.15.1 are received in development. The full local Python run retains three clear-related failures; 27 final affected checks and the final popup guard pass after correction. Browser core passes 43/43 before that final Python correction. Exact 4d15a410 required hosted source qualification passes six Python cells, all three Python 3.14 hosts, core 43/43 and notebooks 25/25; Qt fails in its separate experimental lane; manual Jupyter and publication remain paused.

- [Open-issue reconciliation](open_issue_reconciliation_20261013.md): all 33 initially open issues reviewed; after #245/#239/#233/#242/#246 closures, 29 open issues match 29 local records. #233/#242 have since been corrected; final receiving is tracked above. Exact 19d92c25 required hosted core passes six Python cells, all three Python 3.14 hosts and 43/43 browser suites; [the receipt](addon_window_lifecycle_validation_20261013.json) retains intermediate/final source distinctions and the separate experimental Qt failure. The prepared PHMT/Jupyter smoke is postponed at the maintainer's request.

- [Canvas scientific mirror](canvas_popup_contract.md): #234–#238/#241/#243 implement bidirectional scene receiving, portable native picks and single motion/playback clocks; [evidence](canvas_popup_mirror_validation_20261013.json) preserves all 43 core suites across retained runs/followups, 458 offline guards and the separate source CI/publication scope. Exact 9616b22c hosted browser passes 43/43, including the expanded guard; [#244](archive/scientific_popup_guard_budget.md) closes its scoped budget correction. Dated source/Qt receiving stays in its receipt.
- [Shape-only workspace availability](archive/shape_only_canvas_workspace.md): #240 now opens Studio/Add-ons without atoms and keeps Welcome only for an empty, closed canvas. Real Render/Clear/remount and ownership guard both popups; [regression receiving](shape_only_canvas_workspace_validation_20261013.json) stays separate from installed qualification.

- [Canvas popup parity](canvas_popup_contract.md): #232 aligns runtime, controls, preferences, keyboard and popup actions; its [closure](archive/canvas_popup_controls_parity.md) retains real widget/export guards and passing core 43/43; [source CI receiving](canvas_popup_validation_20261013.json) tracks the integrated 63c3d9c7 separately.

- [Core/Qt qualification scope](core_qt_qualification.md): #231 separates required core from native experimental diagnostics, retaining independent official outcomes and recovery watermarks.
- [Gate receiving receipt](core_qt_qualification_20261013.json): prior exact source has scientific 6/6, Python 3.14 hosts 3/3, core 43/43 and notebooks 25/25; the new wiring passes the full local core (3,095 passed, 21 skips), with its own source evidence.

- [Integrated scientific/resource review](integrated_review_20261010.md): #200 records local ownership and #228–#230 correct export/fixture/preview lifecycle; 137 science checks and 43/43 core suites pass; its exact hosted source review is complete, with Qt failure retained.
- [Temporary resource lifecycle](temporary_resource_lifecycle.md): applicable owners, managed cleanup, retained evidence and bounded Qt/forced-termination exceptions.

- [Studio coverage review](studio_coverage_20261010.md) covers focus, visibility, work files, figure persistence and examples. See the [Copy Python inventory](pending_proposals/post_1.0/studio_copy_python.md) for current support.

The [0.25.0 preparation](stabilization_025_preparation_20261009.md) preceded
the Forgejo source tag. Both 1.0 publications remain paused.

- [Public Python API review](public_api_review_20261010.md): the final source round covers #210–#216 and optional handle parity #217; exact candidate and installed qualification remain separate.
- [Public API follow-up](public_api_followup_20261010.md): #218–#222 close query scope, retired reads, mode history, handle annotations and visual-state ownership before freezing a candidate.

- [Studio integration review](studio_review_20261009.md): both authorized rounds (#181–#188 and #190–#197/#199) implement native ownership, export/geometry, persistent editors, search/batches and disclosures; source/browser evidence retains Qt limits and the resolved #189/#198 follow-ups.
- [`canvas_context_menu_pre_1_0_plan.md`](canvas_context_menu_pre_1_0_plan.md): #179's contextual workflows, picking corrections and parallel menus are accepted in the notebook; Cinema and consistent controls reveal are tracked under #180. Publication remains paused and 0.24.1 needs a replacement candidate.
- [`open_issue_reconciliation_20261007.md`](open_issue_reconciliation_20261007.md): complete 34-issue scope review, public-promise corrections, historical publication decisions and remaining 1.0 gates.
- [`public_distribution_contract.md`](public_distribution_contract.md): public Conda/core backend route and experimental native-host boundary.
- [`interactions_compatibility_contract.md`](interactions_compatibility_contract.md): agreed experimental consumption, identity, paging, geometry and invalidation limits for the next installed pair.
- [`stabilization_0241_preparation_20261008.md`](stabilization_0241_preparation_20261008.md) and [receipt](stabilization_0241_preparation_20261008.json): preserved build-1 files and prerequisites; provider reports installed 16/16 success, independent Viewer archive review is incomplete and paused, and this candidate will be superseded by the menu work.
- [`stabilization_0241_provider_source_review_20261008.json`](stabilization_0241_provider_source_review_20261008.json): independent hashes and inspection of all eight provider scientific certificates and full-suite JUnit ZIPs; source 8/8 passes, with skips preserved.

- [`human_usability_review_20261006.md`](human_usability_review_20261006.md): completed five-stage remote-Jupyter review with Diego; observations, corrected usability defects and tutorial follow-up retained.

- [`scientific_usability_review_20261004.md`](scientific_usability_review_20261004.md): real widget findings, separate Interactions calculation/display scopes and successful repaired-provider SDF composition.

- [`scientific_use_review_20261004.md`](scientific_use_review_20261004.md): real
  molecular workflows, reproduced SDF/hierarchy gaps and their owning issues.
- [`integration_review_20261003.md`](integration_review_20261003.md): reviewed
  source integration, validation limits and deferred CI evidence.
- [`version_assessment_20261003.md`](version_assessment_20261003.md): proposed
  minor version and the remaining gates before a new tag.
- [`checkpoints.md`](checkpoints.md): current repository handoff.
- [`reporting_protocol.md`](reporting_protocol.md): **normative.** How a defect or a
  proposal enters `pending_bugs/` and `pending_proposals/`, how those stay in step with
  the Forgejo issue board, and what closing one requires. Read it before adding a document
  to either queue; start from [`templates/report.md`](templates/report.md).
- The [capability audit](capability_audit.md) lists the public API, provenance,
  documentation, registered tests, recorded renders by host and status.
  `Since` dates the anchor module. Individual methods can be newer.
  Regenerate it with `python devtools/capability_audit.py --write` and read
  it before writing any claim about what MolSysViewer does.
- [`path_to_1_0.md`](path_to_1_0.md): release gate toward `1.0.0`.
- [`release_gate_evidence.md`](release_gate_evidence.md): local exact-candidate
  staging/public/hosted evidence checks and bounded pre-1.0 exception reporting.
- [`dependency_contract.md`](dependency_contract.md): canonical requirements,
  secondary packaging/environment routes and installed source-provider checks.
- [`roadmap.md`](roadmap.md): current execution priorities.
- [`interactions_pre_1_0_plan.md`](interactions_pre_1_0_plan.md): approved
  delivered bounded Interactions sequence; archived #114/#140 and workflow
  records #142/#144/#145 retain the public-pair qualification and guards.
  Final 1.0 recertification remains in the release plan.
- [`interactions_performance.md`](interactions_performance.md): measured combined
  coordinate/analysis residency, real detector timing and sparse queries;
  public-pair qualification is complete; native-GPU throughput and arbitrary
  large-system limits remain uncertified.
- [`interactions_qualification.md`](interactions_qualification.md): real scientific
  query/geometry, H5MSM/session and calculated-link browser evidence, with the
  explicit published-provider boundary.
- [`installed_artifact_qualification.md`](installed_artifact_qualification.md):
  fixed Viewer 0.24.0 build 1 / MolSysMT 0.23.0 ABI3 build 0 qualified in all
  sixteen staging and public cells, exact Windows launchers and hosted core browser
  suites; the final 1.0 candidate and later source corrections retain separate gates.
- [`stabilization_024_preparation_20261006.json`](stabilization_024_preparation_20261006.json):
  exact candidate coordinates, artifact digests, native CI verdicts and publication boundary.
- [`pending_bugs/`](pending_bugs/): confirmed unresolved defects.
- [`pending_proposals/`](pending_proposals/): active proposals, with its own
  indexed status table.
- [`pending_proposals/post_1.0/`](pending_proposals/post_1.0/): explicitly
  deferred work, including remote-session support and E2E certification
  (`uibcdf/molsysviewer#100`).

An implemented design does not remain under `pending_proposals/`. Implementation
plans are removed once their durable contracts and public documentation exist;
Git retains the plan.

## Durable engineering references

### Runtime and protocol

- [Mol* compatibility](molstar_compatibility.md) — extension ownership,
  the build inventory, retirement criteria and the upstream review.
- [`data_plane_architecture.md`](data_plane_architecture.md) — how structural
  arrays travel as typed binary buffers, planar per structure. **Complete for
  pre-1.0** (D0–D4 and the Qt payload scheme).
- [`runtime_message_router.md`](runtime_message_router.md) — envelopes, identity,
  authority and the shared action manifest. **Complete for pre-1.0** (R0–R4).
  `checkpoints.md` sends every new session to these two first.
- [`architecture.md`](architecture.md)
- [`units_and_quantities.md`](units_and_quantities.md)
- [`js_runtime_build_and_version_sync.md`](js_runtime_build_and_version_sync.md)
- [`load_modes_and_append_structures_status.md`](load_modes_and_append_structures_status.md)
- [`python_js_boundary_audit_2026_07.md`](audits/python_js_boundary_audit_2026_07.md)
- [`python_ecosystem_policy_adoption.md`](python_ecosystem_policy_adoption.md): independent support/tooling review states and their evidence.
- [`pytest_receptor.md`](pytest_receptor.md)
- [`smonitor.md`](smonitor.md)

### Interaction and scene semantics

- [`interaction_overview.md`](interaction_overview.md)
- [`interaction_targets_and_selection.md`](interaction_targets_and_selection.md)
- [`interaction_gestures_and_menus.md`](interaction_gestures_and_menus.md)
- [`interaction_modifiers_and_future.md`](interaction_modifiers_and_future.md)
- [`interaction_verified_state.md`](interaction_verified_state.md)
- [`selections.md`](selections.md)
- [`annotations.md`](annotations.md)
- [`strips.md`](strips.md)
- [`molstar_color_strings.md`](molstar_color_strings.md)

### Product surfaces

- [`competitive_positioning.md`](competitive_positioning.md) — what the project
  competes on, what it concedes, and which concession is structural. Includes
  the agent-facing reading of the reproducibility thesis, and the two distinct
  design targets it implies — the agent operating the viewer, and the assisted
  human operating it.
- [`canvas_minimal_ux.md`](canvas_minimal_ux.md)
- [`image_export_direction.md`](image_export_direction.md)
- [`addon_panel_widget_contract.md`](addon_panel_widget_contract.md)
- [`molsyssuite_addon_direction.md`](molsyssuite_addon_direction.md)
- [`smoke_test.md`](smoke_test.md)
- [`benchmarks/README.md`](benchmarks/README.md)

### Performance baselines

Measured evidence, not estimates. Each records the command that reproduces it.

- [PharmacophoreMT discovery and first aromatic match](performance/pharmacophore_discovery_20270102.md)
  — both import orders, placement cancellation and comparison recovery.
- [TopoMT discovery and first pocket](performance/topomt_discovery_20270102.md)
  — six fresh notebooks, native selection and first draw with saved fpocket results.
- [Current speed and maintenance decisions](performance/speed_decisions_20270101.md)
  — HP35 opening, first selection, Studio ownership and long Jupyter recovery.
- [181L picking and camera controls in JupyterLab](performance/interaction_181l_20261229.md)
  — input, molecular identity, camera displacement and controller lifetime.
- [181L System and Regions in Studio](performance/studio_181l_20261229.md)
  — tab changes and drag selections in three scenes, including comparison.
- [181L with contacts, surface and comparison](performance/canvas_181l_20261229.md)
  — picks through overlays, camera synchronization, clipping and drag timing.
- [Movie and trajectory navigation](performance/trajectory_20261229.md)
  — previews, linked plots, dynamic region activation, cache and transport.
- [Scientific operations and history](performance/scientific_20261229.md)
- [Wide queries and OpenCASTp cancellation](performance/wide_queries_20261229.md)
  — contact queries, selection, edits, stale results and checkpoint costs.
- [HP35 session recovery and structure delivery](performance/hp35_sender_20261229.md)
  — Movie with the integrated reader and independent measurements of both Python transport routes.
- [Cold 181L tabs in JupyterLab](performance/cold_tabs_20261229.md)
- [Vulkan tabs and window recovery](performance/vulkan_tabs_20261229.md)
- [First selection and cold section timing](performance/selection_section_20261229.md)
  — controller creation, activation, disposal and a Movie counterexample to pausing draw.
- [HP35 interruption and transport lifetime](performance/opening_lifetime_20261228.md)
  — cancellation in IPython, binary delivery, fallback and memory after close.
- [First use and reuse in JupyterLab and Qt](performance/startup_20261228.md)
  — Python preparation, controller and window setup, native draw and molecular hit.
- [Opening and tab defaults](performance/opening_decision_20261226.md)
  — one offline replay of C1, C2 and C4 with correctness and budget checks.
- [Bounded topology reuse](performance/topology_reuse_20261226.md)
  — four 181L tab controls and six independent HP35 serializer runs.
- [Typed topology and HP35 session recovery](performance/typed_topology_20261226.md)
  — both decoders, index correspondence and the comparison with C1.
- [Large HP35 sessions and 30 cold 181L tab switches](performance/opening_baseline_20261226.md)
  — verified draw, native picking, section controls and memory.
- [181L interaction, repeated disposal, opening gallery and live capture](performance/181l_interaction_20261215.md)
- [181L publication comparison and independent recovery](performance/181l_publication_20261215.md)
- [181L rendering and recovery](performance/rendering_181l_20261215.md)
  — ordinary PNG, interaction, WebGL resources and independent session checks.
- [`performance/trajectory_transport_baseline_2026_07.md`](performance/trajectory_transport_baseline_2026_07.md)
  — AnyWidget trajectory transport.
- [`performance/qt_transport_baseline_2026_07.md`](performance/qt_transport_baseline_2026_07.md)
  — Qt standalone transport; why binary needs no new channel.
- [`performance/message_path_regression_check_2026_07.md`](performance/message_path_regression_check_2026_07.md)
  — the post-envelope message-path baseline required by
  [`engineering_rules.md`](engineering_rules.md) §6.
- [`performance/startup_baseline_2026_07.md`](performance/startup_baseline_2026_07.md)
  — what a first canvas actually costs, split into one-time, per-viewer and
  per-load. Replaces the retired Numba JIT figures.

### Standalone

- [`standalone_window_chrome.md`](standalone_window_chrome.md) — current local
  window: shared canvas scene UI, native header, no window/application menu.
  [Studio Load](architecture.md#studio-loading) owns demos and recent sources.
  Future host comparison remains #276.

- [`standalone_direction.md`](standalone_direction.md) — **the decision, and the
  one to read first: one workbench model, multiple hosts.** Standalone is not a
  second product with its own interaction model or scene architecture.
- [`standalone_host_plan.md`](standalone_host_plan.md) — that direction turned
  into the operational pre-1.0 plan.
- [`standalone_supported_environment.md`](standalone_supported_environment.md) —
  the supported development-time environment recipe.
- [`standalone_packaging_strategy.md`](standalone_packaging_strategy.md) — how
  the host is packaged and distributed.
- [`standalone_qt_ci_and_gl_decisions.md`](standalone_qt_ci_and_gl_decisions.md)
  — CI and GL decisions closed on 2026-07-04 against a real GPU. **Not to be
  re-litigated without a new reason.** Spanish.
- *(`standalone_performance_and_depythonization.md` was archived on 2026-08-06:
  it argues from Numba JIT cold-start latency, and MolSysMT no longer uses
  Numba.)*
- [`standalone_v2_evolution_plan.md`](standalone_v2_evolution_plan.md) — post-1.0
  architecture for a v2 host, beyond the monolithic PySide6 prototype.

The [2026-10-29 standalone review](standalone_review_20261029.md) repairs live
Qt authority/preferences, profile ownership, native downloads and movie/image
export. Native Linux/GPU guards and 13/13 explicit-X11 hosted cases pass; #35 still needs maintainer visual
confirmation. #109/#113 retain platform/resource qualification, and #51 keeps
Qt popout work separate. Qt remains experimental. Older investigations live
under [`audits/`](audits/README.md).

## Project direction

These documents describe product intent. Start with the two guiding
documents, then read the scope, style, Movie and rendering plans. The last
two entries collect longer-term ideas.

1. [`guiding_principles.md`](guiding_principles.md) — the ideas-alma: what the
   product is for, and what it refuses to become.
2. [`development_mantra.md`](development_mantra.md) — the practical conclusions
   that stay visible while writing code.
3. [`v1_vision_and_styles.md`](v1_vision_and_styles.md) — the 1.0 scope: half
   visualiser, half instrument, and what that costs.
4. [`scene_look_styles_direction.md`](scene_look_styles_direction.md) — the next
   careful step after the first scene-style slice.
5. [`style_battery_and_future_ideas.md`](style_battery_and_future_ideas.md) —
   which styles ship first, so style growth stays intentional.
6. [`molsysmovie_vision.md`](molsysmovie_vision.md) — Movie authoring and useful
   video/web export are required before 1.0 under
   [#320's execution plan](pending_proposals/pre_1_0_movie_authoring_export_and_agent_timeline.md).
   Natural-language agent planning and VR/360 remain later vision; class names
   in that vision are examples awaiting API review.
7. [`render_quality_vision.md`](render_quality_vision.md) records the 181L
   evidence behind the [pre-1.0 rendering plan](pre_1_0_rendering_work_plan.md).
   Phase 0 covers reliable capture and measurement. Seven feature phases
   cover publication figures, [optional Blender integration](pre_1_0_rendering_work_plan.md#what-the-scientist-sees),
   Movie, interactive preview and a WebGPU prototype.
8. [`future_vision_beyond_1_0.md`](future_vision_beyond_1_0.md) — post-1.0
   frontier ideas, including live streaming from a running simulation. Spanish.
9. [`areas_of_opportunity_analysis.md`](areas_of_opportunity_analysis.md) —
   five opportunity areas with feasibility analysis. Spanish. **Its "Estado
   Final de Implementación" sections record intent at the time of writing and
   have been contradicted by the code since; `scene_contracts.md` wins.**

## Course material

Course planning is isolated under [`course/`](course/):

- [`course/introduction.md`](course/introduction.md)
- [`course/common_core.md`](course/common_core.md)
- [`course/structure.md`](course/structure.md)

Course plans are not API references. Every example must still be checked against
the current public API before execution.

## Historical implementation records

[`archive/`](archive/README.md) contains completed implementation plans retained
only when their rationale remains useful. They are not current instructions.
Closed audits are stored separately in [`audits/`](audits/README.md).

## Maintenance rules

- Do not append historical sessions to `checkpoints.md`.
- Do not copy normative clauses into plans; link to the contract.
- Every proposal declares one of: `proposed`, `approved`, `blocked`,
  `post-1.0`, or `implemented`.
- `implemented` documents are promoted to a durable reference or removed from
  `pending_proposals/`.
- Performance claims without a reproducible benchmark are labeled estimates.
- A document naming current code or APIs must be checked against the repository,
  not against an earlier plan. A contract or a procedure that names something the
  code does not have is making a false claim, not a plan — that belongs in a
  proposal, where naming what you intend to build is the point.

### Say "done" where a scan will hit it

Documents are read by skimming, so **a closed item is only closed if that is
visible at scan depth**. Three rules follow, and this round is the evidence for
all three — a handoff rewritten in the morning still listed as open the three
things finished that afternoon, and an inventory of nineteen items had seven
bodies contradicting their own headers.

1. **The state goes in the title**, or in the first line of the file. Never only
   in the body: a reader who skims a long body concludes the work is pending, and
   the longer the body, the likelier that is.
2. **Text in place is inversely proportional to how closed something is.** A
   closed item keeps one line — the outcome and where the evidence lives. Its
   reasoning goes to `archive/`, or stays in the git history. Preserving a
   finished item's full *What / Why / How* beside the open ones is what makes an
   inventory read as a work queue.
3. **When you finish something, close it in its home document in the same
   change.** Not in a summary, not in a commit message: in the file the next
   reader will open.

### Prose for prose, lists for lists

28 % of the lines in this directory are bullets, and most of the excess comes
from one habit: a lead-in ending in a colon — `Reason:`, `Preferred direction:`
— followed by three or four bullets that carry one idea each. That is a sentence
written as a diagram. It reads slower, not faster, and it triples the length of
what a skim has to cross before reaching the point.

- **A list earns itself when its items are enumerable and independent** — the
  clauses of a contract, colour names, the steps of a procedure, a table of
  measurements. `scene_contracts.md` is rightly full of them.
- **Otherwise write the sentence.** "Minimal, elegant and low-noise, consistent
  in stroke and weight" says exactly what five bullets said, in one line.
- **Drop the orphan lead-in.** If a colon introduces reasoning rather than
  items, the reasoning is the sentence.

Rewriting one section of `canvas_minimal_ux.md` this way took it from 45 lines
to 19 and from 184 words to 127, with every claim intact. The line count falls
faster than the word count, which is the honest description: this is about
layout, not about cutting content. **Nothing may be lost — if a rewrite drops a
claim, it is a different document, not a shorter one.**
