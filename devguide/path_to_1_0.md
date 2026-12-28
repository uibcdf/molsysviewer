# Path to 1.0.0 (Unified Release Plan)

## Documentation review handoff

**Review order updated on 2026-12-28.** Finish [consolidation](pre_1_0_consolidation_plan.md#handoff),
then assess [speed and maintenance risk](pre_1_0_speed_and_maintenance_plan.md)
before the [human walkthrough](pre_1_0_human_review.md). Review documentation
on development sources with the maintainer, starting at MolSysMT
**Tools → Basic → Convert** and continuing with MolSysViewer.
Follow the [current checkpoint](checkpoints.md#resume-in-one-page).
The exact 1.0 pair remains deferred until the maintainer explicitly
resumes candidate work. The final handoff below includes the later
verification of the selected artifacts and documentation scenes.

**Objective adopted with the principal maintainer — 2026-11-12:** reach a
technically complete, qualified and documented MolSysViewer 1.0 candidate,
so that the maintainer can concentrate on reviewing the documentation and
writing the paper before publication. Do not call this milestone reached
while planned implementation, unresolved required acceptance or package
qualification still needs doing.

This section defines the delivery objective and closure order under
`uibcdf/molsysviewer#315`. The
[robustness ledger](pending_proposals/pre_1_0_robustness_audit_and_action_plan_20261106.md#current-dashboard)
retains the detailed work IDs, dispositions and evidence; the
[Movie plan](pending_proposals/pre_1_0_movie_authoring_export_and_agent_timeline.md)
owns #320's accepted functional scope. This is one programme, not a new
backlog or progress denominator. The audit's source-delivery percentage is
not a percentage of release readiness or an estimate of remaining time.

Use the [candidate admission review](pre_1_0_expansion_work_plan.md#candidate-scope-and-qualification)
to settle the proposed feature scope before freezing the public contract.
Resume from the [current checkpoint](checkpoints.md#resume-in-one-page) for
the preliminary reading route and the [candidate acceptance checklist](checkpoints.md#candidate-acceptance-checklist). The
[joint coordination preflight](molsysmt_pre_1_0_handoff_20261110.md#coordination-preflight--2026-11-18)
records current scientific source checks and the order for agreeing producers,
staging original artifacts and qualifying the exact installed pair.

The [Mol* integration review](pending_proposals/pre_1_0_molstar_integration_review.md)
under #369 is also required before this handoff. Review the current integration
against the latest published release and upstream development, assess unused
capabilities and outdated assumptions, and resolve or explicitly dispose of
adopted pre-1.0 findings. This requirement does not by itself upgrade Mol*.

### Closure route

The [candidate scope review](pre_1_0_expansion_work_plan.md#candidate-scope-and-qualification)
is the current inventory of source delivery, support scope and pending
checks. Use the development sources for the human walkthrough while MolSysMT
documents its release. The exact installed checks in steps 1–3 run after the
producer decision in step 5.

| Order | Existing work | Required exit |
| --- | --- | --- |
| Architectural review, alongside implementation | #369; related #115/#363/#344/#44 | Compare exact installed, latest-published and development baselines; deliver a capability/ownership matrix and evidence-based decisions. Close adopted pre-1.0 corrections/improvements before architecture/candidate freeze and the documentary handoff; record the dependency decision separately. |
| 1. Finish Movie | #320, M2/M4/M5, retaining the received model/evaluator/export foundations | Author the agreed pocket/ligand/interactions/labels story through Python and Studio; preview, seek, save/reopen, video and portable web playback agree. Complete the accepted renderer/overlay scope and document its limits. Future natural-language planning remains post-1.0. |
| 2. Close scientific integration | #264; C4, D5.4 and D6.7 in #315; linked provider issues | Receive remaining contact-family/panel work and the current addon/provider pair. Give initialization and popup failures a causal correction or an explicitly accepted, bounded evidenced disposition. Preserve scientific ownership and the Python-first API. |
| 3. Receive integrated and prolonged use | E2, #354/#356/#364 and MolSysMT #723 | Complete the adopted scale and same-kernel protocol with qualified host-only/settled memory measurements, actual kernel provenance and save/recover/continue assertions. Keep original failures and diagnostic host ablations distinct from default-host acceptance. |
| 4. Complete human acceptance on development sources | E4 and the [human review](pre_1_0_human_review.md) | Record the observations and resolve defects or agree a scoped disposition before settling the public examples and contract. |
| 5. Complete documentation and qualify the agreed pair | F1/F2/F3, G1 and G2 preparation, #294 and MolSysMT #524 | Finish and internally review the documentation and examples against the settled scope. Agree the exact producers, run the remaining source, browser, scientific and installed checks, and verify the documentation scenes with the selected runtime. Record versions, commits, builds, files, channels and hashes. |
| 6. Deliver the documentation for final review | This milestone, under #315 | All technical exits below are evidenced; provide a bounded reading route and the prepared publication procedure. Only the maintainer's documentary review, paper and subsequent publication decision remain. |

The [Mol* technical assessment](molstar_integration_review_20261112.md) now
delivers #369's matrix and bounded comparisons; #370/#371's build-source and
project-library corrections have scoped source receiving. The maintainer has explicitly adopted public 5.13.1 qualification before
freeze under [#372](pending_proposals/qualify_molstar_5_13_1_pre_1_0.md).
#115 retains later v6/evolution scope. The timing decision is not installed
or covering CI qualification; adopted migration gates remain open.
The [detached Studio PNG correction #380](archive/detached_studio_png_uses_empty_canvas.md),
[stopped panel loop #379](archive/panel_only_native_loop.md) and
[native image readiness #382](archive/native_image_asset_readiness.md) now have
current scoped source/native receiving. Their completion does not substitute
for the remaining integrated and platform exits under #372.
The [2026-11-14 followup](molstar_qualification_followup_20261114.json)
receives native Python on all three hosts and 25 notebooks, closing #386.
It preserves the failed source runs, receives #244's complete partition and
#389/#390's native picking/cell corrections, and records 30/30 prolonged
cycles. The complete source checkpoint `43646263694` on `eae57346`
receives all three Python source hosts, 25 notebooks and 53 core entries, then
fails the plot fixture reply inspector. [#391's correction](archive/plot_authority_streamed_reply_receiving.md)
passes the complete plot entry locally, including actual Python authority and
15 precision controls. The followup also receives all nine Movie entries
together, including the integrated scientific story and its exports/recovery.
Complete current core and installed-candidate
qualification remain required before claiming the handoff. D6.7's
[structural-observable receiving](structural_observables_receiving_20261114.json)
now passes its 361-case source family and six actual Jupyter cutoff decisions;
its installed/hosted-family and postponed human scopes stay separate.
The single complete Linux source recovery [43654425383](https://github.com/uibcdf/molsysviewer/actions/runs/43654425383)
fails on `2947c2fd` at the independent static-page bootstrap in entry 54.
The [terminal receipt](source_core_terminal_receiving_20261114.json) preserves
4,732 Python passes, 42 explicit skips, all 25 notebooks and 53 complete core
entries. The earlier inspector correction passes, but static failure diagnosis
and complete current core acceptance remain open.
The complete source checkpoint
[43662871581](https://github.com/uibcdf/molsysviewer/actions/runs/43662871581)
on `ad470cdf` receives all three Python hosts and 25 Linux notebooks, but
fails entry 35 at the DataCard applied-frame boundary. [#394](archive/datacard_applied_frame_receiving.md)
now has a complete local card-entry pass and a real concurrent-layout control;
complete current core acceptance remains required. [The committed #754 tools](receiver_754_independent_receiving_20261114.json)
now pass independent consumer receiving. Original #354/#615, installed-candidate
and postponed human exits remain separate.
The complete Linux source recovery
[43678661843](https://github.com/uibcdf/molsysviewer/actions/runs/43678661843)
on `a8fc5273` passes Python and all 25 notebooks but fails the outer scientific
mirror budget at entry 4/63. [#244 is reopened](archive/scientific_mirror_aggregate_budget_recurrence.md);
later core assertions, including #394's guard, are unreached. Prior
other-platform evidence retains its original exact producer.
The committed #754 receiver also passes one full molecular Jupyter cycle on
`a8fc5273`, including both popups, the unchanged Python frame assertion and
save/recovery. Its earlier resource interruption is retained; original failure
causality and prolonged/final acceptance remain separate.
The [#384 initial-canvas audit](archive/initial_jupyter_canvas_timeout_audit.md)
now source-resolves the distinct #392 immutable-source lock defect, with causal
guards and actual-kernel normal/contended receiving. Diego has now accepted D5.4's technical >=7.4.0 Jupyter resolution and MolSysMT
#615 is closed; its exact historical cause remains unproven. Final-pair and
shared-prefix adoption evidence remain separate. MolSysMT #763/#766 are now
corrected in `b8c798474`: [independent receiving](residual_four_issues_receiving_20261116.json)
passes 114 scientific controls and complete public loads of 3WU2/5XNL with
53,592/98,986 atoms. This receives the headless source/data boundary; large
rendering, final source freeze and installed-pair qualification remain separate.

The next Linux run [43686277372](https://github.com/uibcdf/molsysviewer/actions/runs/43686277372)
on `b9f7dfb2` passes the complete mirror, DataCard, trajectory plot and first
62 core entries, plus 4,748 Python cases and all 25 notebooks. Its final Movie
story entry waits for an obsolete accessible button name. [#395](archive/movie_story_saved_key_action.md)
corrects that test selector and receives the complete story locally, including
media/session/offline assertions. The whole run remains failed; one complete
current core pass is required. The [three-block receipt](molstar_closeout_three_blocks_20261115.json)
keeps exact installed/host prerequisites distinct from source recovery.

The separate [#396 actual-Jupyter Movie observation](archive/jupyter_movie_seek_pending.md)
records an intermittent pending seek after authoring and Python editing. Current
native Qt captures pass; the complete uninstrumented notebook Movie guard also
passes later, while the original failed attempts and unknown cause remain.
Keep that investigation separate from adapted core, historical #615 and the
[staging/host decisions](molstar_closeout_decisions_20261115.md). No new
candidate or installed-pair acceptance is credited.

The latest complete source recovery [43692655949](https://github.com/uibcdf/molsysviewer/actions/runs/43692655949)
passes 4,752 Python cases and 25 notebooks, then fails core entry 10 after nine
complete entries. [#397](archive/moving_work_file_popup_readiness.md)
receives positive popup-role readiness before the lifecycle helper uses its
controller. The earlier story correction is unreached here. Keep both failed
runs and the requirement for one complete current core pass.

The single new full Linux source checkpoint
[43698930436](https://github.com/uibcdf/molsysviewer/actions/runs/43698930436)
receives producer `28147339afe0315c1b252095c1442a1674fc5c9e` with the same
scientific `aee7aa65` and pandas 3.1.0. It is terminal failure: 4,760 Python
cases, all 25 notebooks and 53 complete core entries pass. #397's lifecycle
passes; #391's static bootstrap times out. Native hidden-export control `907`
demonstrates animation-frame polling starvation despite a ready controller;
the timer-based correction and real hidden/revealed molecular regression pass
the complete plot guard in `909`, retaining the original 30-second deadline.
A current full source gate remains due. #396's separate actual-Jupyter delay
is now reproduced independently on ipykernel 7.3.0. Original 7.4.0 bytes pass
30 native comm cycles and the complete actual Movie pytest in `916`, including
ten same-kernel edit/seeks. The component notebook baseline is now >=7.4.0;
MolSysSuite #200 owns the still-paused legacy-prefix adoption. The source-host solution is now also received on current scientific source
in 933; full source CI passes. Installed qualification, package/tag and public
publication remain separate.

The earlier complete [three-platform source checkpoint](https://github.com/uibcdf/molsysviewer/actions/runs/43748320908)
receives `3aff1d48` with owner-published MT `bc5a9297` (Git package/native
sources unchanged from `96988b6e`), pandas 3.1.0 and ipykernel >=7.4.0.
Its three Python 3.14 jobs now pass. Previous `43743095366` fails
one stale literal environment expectation per host; the corrected guard
receives the >=7.4.0 floor across all four notebook recipes in 549 passing
scoped checks. Linux receives all 63 core entries and 25 notebooks; all six
original ZIPs match GitHub hashes. This completes the declared source exit
without assigning candidate versions/tags, and qualifies neither an installed
pair nor the postponed human exits.

The [Mol* qualification checklist](pending_proposals/qualify_molstar_5_13_1_pre_1_0.md#current-closeout-checklist--2026-11-15)
records the subsequent Linux follow-up on the changed sources, including the
atlas warm-up correction, the Movie composition and interaction-calculation
suite deadlines, Movie's completed-draw observation and the DataCard keyboard
recovery. The [current Linux checkpoint](https://github.com/uibcdf/molsysviewer/actions/runs/44370662706)
on `95d87988` / `4b0b1f8a` passes Python (4,756 passed, 42 skips), all 63 core
browser suites and all 25 notebooks in one attempt. Both original ZIPs and
the native log are verified. The [handoff](molsysmt_pre_1_0_handoff_20261110.md#coordination-preflight--2026-11-18)
adds the targeted 326-case receipt against newer MolSysMT scientific sources
and prepares the joint candidate decision. The exact installed and remaining
compatibility and host exits keep their own evidence requirements.

Independent work may overlap: provider coordination need not stop Movie or
documentation preparation, and documentation should enter candidate checks
once the relevant functionality is settled. Do not leave its first technical
review until the maintainer's final reading. Batch hosted checks at substantive
checkpoints rather than running CI after every incremental change.

### Definition of done

Before announcing this handoff, the current readiness record under #315 must reference
evidence for all of the following:

- The accepted 1.0 functionality is implemented and its Python, Studio,
  context-menu, popup and persistence paths agree where applicable. Stable,
  experimental and unavailable capabilities are stated accurately.
- Required defects and integration outcomes have verified fixes or explicit
  accepted dispositions. A closed provider issue, successful subset or old
  source campaign does not qualify changed consumer code.
- The pre-1.0 Mol* review under #369 is complete, and its adopted required
  findings are qualified or explicitly disposed of. Current integration,
  available upstream capabilities, version-sensitive assumptions and the
  dependency decision have source-bound evidence.
- Applicable complete source/platform/browser/scientific gates and exact
  installed-pair qualification are received on their declared inputs. Retain
  failures, skips and exclusions; qualify replacements instead of combining
  successful prefixes.
- The accepted integrated/scale/prolonged-use protocol and prior required
  human observations are complete within their declared scope. No unspecified
  manual round remains to be requested after handing over the documentation.
- The documentation is written, built and internally reviewed; its references,
  tutorials and executable examples match the qualified functionality. Core
  and addon documentation follow the
  [ownership rule](core_and_addon_boundary.md#add-on-documentation-and-catalogue-ownership).
- The maintainer receives a concise reading checklist, the source/artifact
  identities and qualification record, declared limitations and the prepared
  [publication/citation procedure](release_and_citation.md). Publication steps
  that can only be observed after release remain identified as such; G2's
  actual public distribution and archival checks are not marked complete early.

Do not silently drop mandatory Movie or accepted addon families to reach this
milestone. B3.6/E3 retain their explicit scope decisions rather than becoming
automatic implementation requirements. Experimental Qt keeps its own stated
qualification; this goal does not require promoting it to a supported core
host. The comprehensive Mol* review is pre-1.0 under #369; public 5.13.1
qualification is now adopted pre-1.0 under #372, while later v6/evolution
work retains #115's post-1.0 scope. Deferred remotes and agent-language
integration retain their post-1.0 scope.

### After the handoff

The maintainer reviews the documentation and writes the paper. Apply review
corrections and run the checks affected by the final diff. If that review
exposes a functional or scientific defect, reopen the affected acceptance
before claiming readiness; do not hide it as an editorial adjustment.

No further feature-development phase is planned between that handoff and
publication. Final metadata, immutable source/artifact identities, required
qualification for any changed producer and post-publication verification
remain normal release operations. Earlier receipts apply only while their
inputs and scope remain valid.

**Authorization is unchanged:** agreeing this goal does not lift the pauses
on candidates, tags, packages, promotions or either 1.0 publication, and does
not resume postponed human observations. Prepare concrete reviewable actions
through the existing authorization route. The agreed final publication remains
coordinated MolSysViewer 1.0.0 and MolSysMT 1.0.0; no intermediate version or
artifact is selected by this planning change.

## Current ledger and dated checkpoints

**Current action ledger — 2026-11-11:** the
[robustness audit and plan under #315](pending_proposals/pre_1_0_robustness_audit_and_action_plan_20261106.md)
records the new integrity/lifecycle findings, plot and scientific-figure work,
pending contribution/native receiving and full-session/installed acceptance.
Use its dashboard and stable IDs for progress. The dated checkpoints below
retain their original scopes; none supersedes that current work order or
authorizes a candidate or either 1.0 publication.

The [physical-model receipt](molsysmt_physical_recipe_receiving_20261110.json)
receives original D5.2 and the owner's earlier session/interaction integration.
Native #690 is source-closed and its corrected backend is received. Native #695
box alignment and #666 unit/cutoff semantics are owner-closed; retain their
actual consumer receiving scope. Construction and figure-provenance/API
contracts are source-delivered. E2's complete prolonged run, current
reliability/API closures, Movie, public documentation and exact installed
qualification remain explicit work.
These sources do not authorize a candidate or publication.

The [2026-11-09 integration/refinement checkpoint](molsysmt_pca_refinement_receiving_20261109.json)
retains its exact source and outcome scope. Current progress and remaining
work live only in the dashboard linked above. Mandatory Movie #320 remains
additional to its fixed denominator; delivered source, final acceptance and
release readiness are separate. Historical receipts are not updated to qualify
later code or artifacts.

**Chemical-domain receiving complete — 2026-11-03:** #269 combines the verified
original Windows/macOS cells with corrected Linux source recovery 41714550124,
including 44/44 core browser suites and 25/25 notebooks. The
[resolved record](archive/chemical_domain_source_receiving.md) preserves source
identities and original failures. #291 callback receiving is separate; its
30 guards pass on all three hosts while old-provider warning-strict examples
keep their original failures. Continue #264 expert addon work by owner-reviewed
PR, then GUI/documentation and later exact-candidate qualification. 0.25.0
remains unfrozen and both 1.0 publications remain paused.

**Python admission adoption complete — 2026-10-30:** #93 receives immutable
MolSysSuite `policy-v1.5.10` and its public-core Python 3.11–3.14 admission.
The caller and canonical badge are adopted together; hosted owner policy
41117599459 passes on 756aa9e1 after local metadata/conformance guards. The
[adoption receipt](python314_policy1510_adoption_20261030.json) and
[archived report](archive/extend_python_support_to_3_14.md) retain the evidence.
This closes the administrative admission remainder; future candidate,
ChemicalStates and experimental Qt qualification remain independent. No new
scientific campaign, tag, package or 1.0 publication follows.

**Core/add-on boundary approved — 2026-10-22:** apply
[the normative product decision](core_and_addon_boundary.md): core visualizes
and explores, including qualified scientific calculations for visual content;
additional preparation/editing/general analysis belongs to add-on/scientific
tools. MolSysMT remains required; its redesigned tools add-on has experimental
source basic readers/independent outputs, retained-axis edits/synchronization and
eleven topology readers plus eighteen structure calculations and native translation/rotation/reflection, rigid fitting, explicit centering, single-structure displacement, principal-axis alignment and both dihedral editors. Legacy root
declarations remain refused. Broader namespaces/edits, panels and installed
qualification remain pending. The
native-Studio expansion plan is withdrawn and removed. The separate
[add-on plan](molsysmt_tools_addon_plan.md)
records accepted expert API/GUI and edit/update policy with the implementation
sequence. [Technical receiving](molsysmt_addon_receiving_contract.md) under
uibcdf/molsysviewer#264 and uibcdf/molsysmt#421 records each admitted operation
and its limits. The original ledger covers 267 tracked-scope exports; a
2026-10-23 name-only refresh finds 271, with four new paths pending adaptation.
Counts include aliases/support and do not establish implemented coverage.
The [reconciliation review](linked_molecular_edits_design.md) considers explicit
reconciliation or coordinated tool operations. The consumer withdrew the general
observer request in uibcdf/molsysmt#413, which is now withdrawn and closed.
The [operation inventory](studio_molsysmt_operation_inventory.md),
[recovery design](studio_molecular_operations_design.md),
[acceptance scenarios](studio_foundation_workflow_contracts.md) and
[prototype](studio_task_design_review.md) remain design inputs requiring new
placement/API review. Current-contract #262 is fixed; #263 tracks a separate
pre-existing fixture failure. Define scoped implementation and qualification
before making availability claims. Python remains primary, 0.25.0 is unfrozen
and both 1.0 publications remain paused.

**Baseline cleanup complete — 2026-10-22:** the [bounded CI cleanup](pre_documentation_cleanup_20261022.json) closes #256/#260 and the final board-verifier defect #261, with the actual PHMT/Jupyter smoke and applicable core source receiving already complete. #259 remains consumer receiving after upstream #121 closed; #93 awaits central immutable policy/caller/badge adoption. Broad documentation and any newly agreed add-on work precede candidate freeze, exact installed qualification and human installed first contact. Both 1.0 publications remain paused.

**Routine Python 3.14 migration completed — 2026-10-21:** source `308ce8fb` passes all eight Linux/macOS 3.11–3.14 cells, the three-host 3.14 source pair and both 44/44 core-browser lanes. API resolution and JS unit/coverage (332/332 in each invocation) execute on Linux 3.14. [Receiving](routine_python314_migration_20261021.json) preserves the local 3,163-pass run, both public recipe dry runs, Sphinx and notebook provenance. The prior routine 3.13 transition is complete. #93 remains partial only for the central immutable admission snapshot and its caller/badge adoption. Qt retains two experimental live failures and ten passing offscreen probes; no freeze or publication.

**PHMT manual smoke completed / #93 reconciled — 2026-10-21:** Diego confirms all six popup steps as well as Render/Clear and caller-sphere preservation. [Human receiving](pharmacophore_manual_receiving_20261021.json) completes sections 1–3 after the passing 90ebad6d CI; #257 remains resolved. [#93 reconciliation](python314_reconciliation_20261021.json) confirms core Python 3.14 admission and keeps the issue partial for the explicit routine 3.13 recipe/job transition and the central immutable policy delivery. Published policy 1.5.9 and the current 1.5.7 caller still freeze `authorized`; no caller/badge or science change is made from moving central main. No candidate freeze or publication.

**Human shape-only receiving completed — 2026-10-21:** Diego confirms actual PHMT/Jupyter Render shows both pharmacophore sites and Clear removes them while preserving the independent sphere. [#257 is resolved](archive/shape_only_geometry_not_visible.md), with [human receiving](pharmacophore_manual_receiving_20261021.json) complementing the completed 90ebad6d source CI. Confirmation of the manual independent-window section is requested separately; automated popup guards retain their scope. Finish that manual receiving before reconciling #93. No candidate freeze or publication.

**Canonical modes / exact-source CI completed — 2026-10-21:** source `90ebad6d` passes all required gates in the [new receipt](canonical_modes_source_ci_20261021.json): six Python 3.11–3.13 cells, all three Python 3.14 hosts, 44/44 core browser suites in both browser lanes, JS unit/coverage 332/332 and notebooks 25/25 in both notebook lanes. The Python 3.14 source pair retains fixed MolSysMT 0.23.0 / `46ef28eb`. Qt remains experimental: two live bridge/WebGL failures and ten passing offscreen probes. Next, resume the actual PHMT/Jupyter visual smoke for [#257](archive/shape_only_geometry_not_visible.md), then reconcile #93; the immutable policy/caller/badge update remains separate. Save outputs, reload the notebook page and restart the 3.14 kernel for manual receiving. No candidate freeze, artifact qualification or publication.

**Shape-only receiving and canonical modes — 2026-10-21:** the PHMT/Jupyter smoke exposed [#257](archive/shape_only_geometry_not_visible.md): native shape-only geometry existed but the initial camera never framed it. The source correction now commits geometry and requests the first reset without waiting on cached zero Mol* bounds; deliberate viewpoints remain preserved. Actual PHMT Python Render/Clear passes; human browser retest remains pending. Under [#258](archive/retire_classic_canvas_controls.md), Classic is retired and Diego approves `viewer_mode=standard|cinema` and `controls_mode=compact|cinema`, with legacy UI normalization and independent panel-layout names retained. [Receiving](shape_only_controls_validation_20261021.json) separates local checks, prior source CI and new hosted/manual qualification. Finish this retest before #93; no candidate freeze or publication.

**Required source CI completed — 2026-10-21:** accepted source d126c5a1 passes all required gates in the [final receipt](final_source_ci_20261021.json), including six Python 3.11–3.13 cells, all three Python 3.14 hosts and 44/44 core browser suites. Qt remains experimental with its recorded failures. Resume the actual PHMT/Jupyter smoke next, then reconcile #93 against central admission; the new immutable policy reference is still needed for caller/badge refresh. [#256](archive/ci_jobs_ignore_cancellation.md) tracks cancellation-resistant jobs separately from the successful source qualification. Broad documentation and later exact artifact qualification remain before release; 0.25.0 is unfrozen and both 1.0 publications remain paused.

**Before-documentation review — 2026-10-21:** opacity 98/90/80 is human-accepted. The [board/CI receipt](pre_documentation_review_20261021.json) identifies remaining source CI receiving, the explicitly postponed PHMT/Jupyter smoke and administrative #93 reconciliation against central Python 3.14 admission. No new notebook-core implementation defect is identified. Public documentation can proceed alongside these closures; exact candidate/artifact qualification and separate publication authorization still come later.

**Human follow-up — 2026-10-21:** cursor #251 and larger card #255 are confirmed. The original transparency mechanism is retained under #254, with the latest requested cycle 0.98/0.90/0.80 and 0.98 initially; [receiving](studio_opacity_restoration_20261021.json) supersedes the preceding background-only design. Continue dogfooding without a candidate freeze or publication.

**Latest dogfooding — 2026-10-21:** [Card/caret source receiving](studio_card_validation_20261021.json) covers #251/#254/#255: the reveal rectangle no longer acquires a caret selection; Studio has a darker three-level background and larger host-relative defaults with room for fullscreen controls. Manual geometry survives local transitions. Human retest remains next; no candidate freeze or publication is authorized.

**Confirmed resolved — 2026-10-20:** [#247 human retest](archive/initial_welcome_human_retest.md) confirms Welcome no longer flashes. The preceding failing retest had included kernel restart and notebook cache reload; its cause remains unknown. Existing guarded source fix and actual-Jupyter receiving stand, without another runtime change. Continue TcTIM dogfooding; #248 remains closed.

**Current priority — 2026-10-20:** Diego and Liliana's exploratory TcTIM / PDB
1TCD dogfooding precedes broad public documentation and candidate freezing.
Check existing open/closed issues for every observation. The first new report,
[#247](archive/welcome_card_flashes_on_initial_molecular_view.md), concerns
Welcome flashing during the first molecular display; #164's completed guard
covers later progressive rebuilding. The source correction and initial browser
receiving now pass for bundled TcTIM and direct `new_view('1TCD')`, both transports,
first draw and empty/failure controls. Existing progressive/shape-only/popup,
JS 330/330 and TypeScript guards pass. #247 is resolved; #248 separately fixes a
provider-status README mismatch. The single full Python run retains 3,138 passes
and two corrected failures, with the final affected modules passing 14/14.
Hosted receiving of the 44-suite core remains pending in the
[receiving receipt](initial_welcome_validation_20261020.json).
Both 1.0 publications remain paused.

**Latest support receiving — 2026-10-14:** approved public SMonitor 0.21.0
build 2 replaces 0.20.0 in development, with canonical archive/file verification
and 191 passing existing consumer checks (14 intentional template skips).
See the [receiving receipt](support_library_receiving_20261014.json).
This changes the development baseline, retaining the public dependency floor
and the original scope of prior full source qualification. **CI follow-up is closed**
on `85d30478`: six scientific cells, core browser 43/43, JS unit/coverage, policy
and Conda governance pass. Qt's two bridge/WebGL failures remain experimental;
ten offscreen checks pass. Later scheduled successes only checked backlog and
skipped the test jobs. Proceed to broad public documentation. No new runtime feature
is introduced. Manual PHMT/Jupyter remains postponed, the 0.25.0 producer
unfrozen and both 1.0 publications paused.

**Latest hardening — 2026-10-13:** #233/#242 and the newly found #246 are
implemented with passing targeted import/diagnostic/compiler/browser guards.
The locked graph has zero registry advisories without a Mol* upgrade. Approved
SMonitor 0.20.0 / DepDigest 0.15.1 public packages are received in development;
see the [new source receipt](addon_discovery_dependency_validation_20261013.json).
The single full local Python run retains three corrected clear-related failures;
27 final affected checks and the final popup guard pass. Browser core passes
43/43 before that final Python correction. Fresh exact hosted source
qualification passes on `4d15a410`: six regression cells, three Python 3.14 hosts,
core browser 43/43 and notebooks 25/25. Qt fails in its separate experimental
lane. Complete broad docs before freezing a candidate, then qualify its exact
installed artifacts before publication.
The prepared manual Jupyter observation remains postponed, 0.25.0 unfrozen,
and both 1.0 publications paused.

**Prior triage (preserved scope) — 2026-10-13:** the
[complete open-board reconciliation](open_issue_reconciliation_20261013.md)
identifies #233 generic addon discovery and #242 compatible transitive
dependency updates before the next freeze. #245 corrects independent addon
window lifecycle after canonical hosted browser/source-pair failures; source
receiving now passes all required hosted gates on 19d92c25 (six Python cells,
three Python 3.14 hosts, 43/43 core browser suites). The experimental Qt failure
retains its separate scope. The real PHMT/Jupyter
manual smoke is prepared and explicitly postponed by Diego. Both 1.0 releases
remain paused; 0.25.0 remains unfrozen.

**Current work — 2026-10-13:** the scientific
[canvas mirror](canvas_popup_contract.md) implements #234–#238/#241/#243,
including resolved cameras, single motion/playback clocks and native object picks.
Its complete controls receiving guard passes, with all 43 core suites verified
across retained integration/followups and 458 offline guards passing. Fresh exact
hosted source CI retains separate [evidence](canvas_popup_mirror_validation_20261013.json).
Earlier #232 controls source 63c3d9c7 now passes its required hosted gates;
its independent Qt failure does not qualify or block the new core mirror source.
Complete the new applicable source gates before broad documentation;
[#244](archive/scientific_popup_guard_budget.md) closes after exact 9616b22c hosted
browser 43/43, including scientific completion within the scoped budget. [#240](archive/shape_only_canvas_workspace.md) now fixes generic workspace
availability without atoms, with the real addon/shape/popup guard passing. Receive
its applicable regression/source gates before broad documentation and producer freeze.
Both 1.0 publications and 0.25.0 candidate freezing remain paused.

**Current gate alignment — 2026-10-13:** #231 separates required core from
[experimental native Qt diagnostics](core_qt_qualification.md). The prior exact
f272e384 source has scientific 6/6, Python 3.14 hosts 3/3, hosted core 43/43 and
notebooks 25/25 complete; its official CI failure remains Qt only. The new
selection/wiring retains its own [receiving evidence](core_qt_qualification_20261013.json).
Broad documentation precedes an authorized 0.25.0 producer freeze. Qualify
the exact built files and perform human installed first contact before
publication. Both 1.0 publications stay paused.

**Before broad documentation — 2026-10-10:** the
[integrated scientific/resource review](integrated_review_20261010.md) closes
#200/#228–#230 with 13 resource, 137 scientific, 241 policy and 43/43 core-browser
checks passing. Six global-run integration bookkeeping failures are repaired;
eight existing Qt context failures remain experimental. Fresh hosted CI retains
its separate source scope. Documentation, human installed first contact and
later frozen-candidate qualification remain; publication is still paused.

**Current priority — 2026-10-10:** the accepted
[Studio/API coverage round](studio_coverage_20261010.md) (#223–#225/#227)
is complete in `33e73587`, with all applicable hosted source gates and a fresh
real-browser Studio flow review passing. Copy Python from Studio stays
post-1.0 (#226). Human final installed first contact and exact artifact gates
remain separate. The prior API source round retains its independent evidence.
The maintainer accepts the
[canvas context-menu redesign](canvas_context_menu_pre_1_0_plan.md) (#179) and
Cinema/control visibility refinements (#180). The agreed next version is
**0.25.0**, but further changes remain: its producer, files and qualification
are not frozen or dispatched. Follow the
[preparation plan](stabilization_025_preparation_20261009.md) after completing
those changes. Documentation/installed first contact and exact artifact gates
remain before 1.0. Both Viewer and MolSysMT 1.0 publication remain paused.
Viewer 0.24.1 build 1 retains its original staging scope; it does not qualify
the replacement. The [Interactions consumer agreement](interactions_compatibility_contract.md)
preserves the experimental scientific boundary.

The authorized Studio review (#181–#188) is implemented under the
[Studio contract](studio_interaction_contract.md), including native backend
ownership and retirement of the MolSysMT addon. Provider cleanup is
`uibcdf/molsysmt#354`; the separately reproduced empty bonded-to query in
hydrogen-free hbonds identification is `uibcdf/molsysmt#355`. Both provider
issues are fixed in source, without new package qualification. See the
[Studio review](studio_review_20261009.md) for scoped source results;
`uibcdf/molsysviewer#189` is closed with its restoration guard and passing
scientific cells. New installed candidate evidence remains before publication.

**Complete board review — 2026-10-07:** [all 34 open issues are reconciled](open_issue_reconciliation_20261007.md).
#95/#97 public installation/host promises are corrected; #78 retains developer-only
quarantine and #152's original guide publication is complete. The maintainer
closes #82/#89 as superseded by verified 0.24.0, without historical backfill.
#93 still needs central Python admission despite delivered public 16/16 evidence.
#42's published detection repair removes its historical loading bottleneck; the
explicit source hint remains a non-gating provider improvement. Remaining 1.0
work includes public docs/installed first contact, Interactions compatibility
freeze and exact artifact/gates containing the source-only #149/#177 fixes.
Experimental Qt defects and post-1.0 growth are not a core release clearance.


This document is the authoritative release plan for the **v1.0.0** release of MolSysViewer. 

**Current stabilization checkpoint (2026-10-07):** Viewer 0.24.0 noarch build 1
from `1a4c97a58b68b69f3a836546c9e4ac6187c3efa2` with MolSysMT 0.23.0 ABI3 build 0
from `46ef28eb60a258aa77d82ff1bc39ee0d1591e3c9` passes all sixteen installed
staging cells, exact Windows launchers and all 39 hosted core browser suites.
Independent verification checks actual environment archives/digests and staging
repodata. Canonical-source Python 3.14 integration passes on all three native hosts,
with 39 core suites and all 25 notebooks passing on Linux. The public
pair gate passes all **16/16** installed public cells in `37587631519`; every
actual environment archive and the exact-source public gate are independently
verified. With Diego's authorization,
Viewer's fixed tag, Release, unchanged Conda build-1 promotion and npm/CDN
are independently verified; strict 1.0 clearance remains pending. The corrected automatic-development
hosted follow-up also passes on all three native hosts, including 39 core suites
and 25 notebooks on Linux. The provider's final-source gate passes all eight
Linux/macOS cells with the exact final Viewer source; independent scientific
certificate and JUnit checks agree with its published receipt. Both owners
confirm the candidates and publication sequence. Devguide is reconciled with
the current evidence. MolSysMT 0.23.0 is now published; its exact tag and four
original public build-0 files are independently verified. Its Zenodo source
preservation is now verified at [10.5281/zenodo.23205366](https://doi.org/10.5281/zenodo.23205366).
Viewer publication is authorized on 2026-10-07. npm publisher recovery (#176)
completes upload in run `37586395370`; public integrity/CDN checks pass. Viewer
source preservation is verified at [10.5281/zenodo.23206053](https://doi.org/10.5281/zenodo.23206053).
Coordinated stabilization publication and public-pair qualification are complete.
The bounded supported-provider records #114/#140/#151 are resolved with this
evidence and the corrected Interactions user guide; 207 fresh installed checks
pass. Workflow follow-ups #142/#144/#145 are also resolved with 47 fresh
installed checks and five executable user-guide blocks. The final-candidate
obligation is retained explicitly below.
#146/#147/#148 also close with 27 installed checks, twelve labels-guide blocks
and a legacy-fingerprint probe. Movie interruption #177 is now corrected in
source `7880e2e3`, with a mutation control and native paused-draw guard.
Core `37680239149` passes 39/39; exact-source pair `37680239068` passes on all
three Python 3.14 hosts, plus 39 core suites and 25 notebooks on Linux.
The source fix does not replace published 0.24.0 artifacts; old failure verdicts
remain in [the Movie receipt](movie_interruption_fix_20261007.json).
Standard CI `37680239319` passes six scientific cells but retains experimental
Qt startup failure (#35). These distinct results do not clear the final 1.0 gate.
Public documentation and final 1.0 first-contact/candidate review remain separate.
#149/#150 are now resolved. Plot finite-value/numeric-axis behavior is qualified
on the unchanged public pair. Review found a remaining nested applied-style
alias in 0.24.0; source `027374ed` fixes it, and `bd824ea1` has installed
development-wheel and exact-source evidence (`37685753081`, three Python 3.14
hosts, 39 core suites and 25 notebooks). This fix and Movie #177 must be carried
into the next qualified artifact; neither correction has replaced public 0.24.0.
See [the styles/plot receipt](styles_plot_closure_20261007.json). Final 1.0
recertification still applies to its exact code, bytes and dependency closure.
#143 multi-card lifecycle is resolved on the unchanged public owners/guards,
with six fresh installed cases and two executable guide examples.
See [the lifecycle closure](trajectory_plot_lifecycle_closure_20261007.json).
#101/#153/#154/#155 are resolved with exact public Windows `37693319370`,
49 installed CLI/worker/box cases and twelve launcher/runner guards.
See [the closure record](remaining_partial_closure_20261007.json). No core pre-1.0
bug report remains partial; experimental standalone #35 and deferred remote
work keep their own scopes. Broader public documentation, installed first-contact
and the exact final-candidate/release decision remain.
The older checkpoints below preserve their original scope; use
[the current handoff](checkpoints.md#resume-in-one-page) and
[its preparation receipt](stabilization_024_preparation_20261006.json).

**Scientific usability follow-up (2026-10-04):** Studio #158/#159 are corrected
and guarded in real Chromium/Mol*: successful query staging and independent
calculation/display scopes, including 20 calculated observations with one
displayed, plus all 17 scientific forms. Provider #312/#313 are now closed and
their local public fixes pass direct SDF and real protein/caffeine batch and
progressive loading, state/history and sessions. These source results remove the
immediate provider blockers; published-provider and exact-artifact/hosted gates
remain. See [the follow-up](scientific_usability_review_20261004.md).

**Candidate identity follow-up (2026-10-04):** #157 is resolved in source, with
five targeted guards and a once-run full regression of **2,808 passed, 23 skipped**
in `molsyssuite@uibcdf_3.14`. Failed identity preparation preserves the prior
view. Provider #312/#313 and successful mixed-SDF qualification remain pending.
See [the current checkpoint](checkpoints.md).

**Current closure checkpoint (2026-10-03):** the accumulated source is reviewed,
committed and pushed to `main` at `0dea171d`. It includes nine explicit
Interactions families, bounded observation pages/actions and H5MSM save;
composite/progressive loading, durable sources, Whole-only base-region visibility
and cell assignment; and the public scene/design corrections. The additional
repeated-structure display defect (#156) is corrected. The final source regression
passes **2,805 tests, 23 skipped** in `molsyssuite@uibcdf_3.14`. Ruff, TypeScript
and runtime rebuild pass; all **715/715** public callables retain digestion and
explicit bypasses. Prior local core-browser evidence is **39/39**, with its
original inputs and installed-artifact boundaries retained.

This internal integration used the existing deferred CI route. It is not an
immutable release candidate or a new hosted/installed-pair certification.
Published MolSysMT 0.22.4 lacks Interactions; compatible published dependencies
(#114/#140), repaired exact Windows artifacts (#101), the 16-cell installed pair,
public documentation and human release workflows remain. CI enforcement (#116),
ecosystem adoption (#110) and earlier release-tool corrections are implemented.
Devguide reconciliation and the bounded scientific review are complete. The
review identified #157 and uibcdf/molsysmt#312/#313 for mixed-source SDF/hierarchy
support. Consumer prevalidation #157 is resolved with safe candidate refusal;
obtain and qualify the two provider fixes before claiming that workflow.
0.24.0 is recommended without a tag. Follow [the current execution order](checkpoints.md#what-is-next)
and [the reviewed integration record](integration_review_20261003.md).

**Support boundary (2026-09-28):** The Python/Jupyter viewer, reproducible
scene state and interactive HTML export form the 1.0 contract. Local standalone
launchers and the Qt host remain experimental, with no 1.0 support promise or
real-window release gate. Remote sessions remain an unsupported preview;
supported remote workflows and their E2E certification are post-1.0.

**Interactions source integrated; published qualification pending (2026-10-03):** `uibcdf/molsysviewer#114`
tracks a bounded Python scene domain and minimal Studio subpanel. The initial
hydrogen-bond/disulfide minimum has grown to nine explicit families before 1.0,
after agreeing result semantics
with `uibcdf/molsysmt#250`. Existing-data display, native calculation and
declared independent H5MSM import share `view.molsys.interactions`, without
addon registration. The implementation sequence and acceptance gate
are in [`interactions_pre_1_0_plan.md`](interactions_pre_1_0_plan.md). The
MolSysMT addon retirement is part of the current Studio round
(uibcdf/molsysviewer#186); the Mol* dependency update remains post-1.0.
Scientific Python queries, import, calculation and session persistence are
implemented, including tagged displays, browser projection and Studio.
Review corrections and six synthetic joint residency/query measurements are
recorded in [`interactions_performance.md`](interactions_performance.md).
Bounded real scientific and calculated-link browser qualification now pass,
including a complete 5,000-frame detector calculation; see
[`interactions_qualification.md`](interactions_qualification.md).
Published-provider, larger GPU and exact-candidate qualification remain pending;
public occurrence paging is requested in `uibcdf/molsysmt#264`.
This checkpoint does not certify the feature or alter the existing
release evidence; the final candidate requires a supported provider release
and new integration evidence.

**Platform decision (2026-09-27):** Future release gates cover macOS arm64,
not Intel `osx-64`. The coordinated Conda matrix is now four native platforms
and 16 installed-pair cells for Python 3.11–3.14. Historical 20/20 runs below
remain valid evidence for the published 0.23.4/0.22.4 pair; they are not the
future support contract (`uibcdf/molsyssuite#59`, `uibcdf/moli#31`).

**Distribution checkpoint (2026-09-25):** Viewer 0.23.4 and MolSysMT 0.22.4
are published pre-1.0 Releases. The exact noarch/ABI3 pair passed 20/20
staging and 20/20 public-channel installations on Python 3.11–3.14 across
five platforms (public run `36129993869`); npm 0.23.4 and its CDN runtime
are public. This closes the current package-availability dependency cycle,
not dogfooding or the other core 1.0 gates. The 34-case core E2E
subsequently passed on hosted Chrome at exact commit `6b519db0` in
[run 36232475620](https://github.com/uibcdf/molsysviewer/actions/runs/36232475620).
Remote
session support and its three E2E scenarios are post-1.0 preview work.
Zenodo version records are now public and independently verified: Viewer
`10.5281/zenodo.22959304` and MolSysMT `10.5281/zenodo.22959294`.
They arrived after the initial 900-second verifier timeout; this was delayed
ingestion, not archival failure (`uibcdf/molsyssuite#49`). See
[`checkpoints.md`](checkpoints.md) for the exact evidence and open defects.

It consolidates the strategic milestones with the competitive quality gaps (previously tracked under the confusing `path_to_8_5.md` document) to ensure that the stable `1.0.0` release reaches a high-quality competitive score (**8.5/10**) in the scientific Python ecosystem.

---


**Final design-review update (2026-09-30):** `uibcdf/molsysviewer#118`–`#125`
protect coordinate reconciliation, scene transfer, handle lifetimes, detached
queries, manager lifecycle, redo and Interactions inspection. Annotation creation
uses only `view.annotations.add`. The public callable inventory at that review was
699/699 digested. The integrated 2026-10-03 inventory is 715/715, with explicit
`skip_digestion=False` and no exemptions. The current core browser lane is 39
scenarios; portable adds the two remote client scenarios. Exact-candidate full-suite evidence is still required; see
[checkpoints.md](checkpoints.md) for the current validation limits.

## 0.18.x — Poner la casa en orden (Completed)

Work done against the `0.18.0` tag.

| # | Task | Owner | Status |
|---|---|---|---|
| 1 | Rewrite README (current features, real API, no "prototype" mentions) | Claude | ✅ 2026-04-28 |
| 2 | Fix `pyproject.toml` metadata: classifiers, keywords, description | Claude | ✅ 2026-04-28 |
| 3 | Update `changes_notes.md` with entries post-2026-04-26 | Claude | ✅ 2026-04-28 |
| 4 | Fill 3 placeholder doc pages (`demo_systems/catalog`, `demo_systems/index`, `scene_management/visibility`) | Claude | ✅ 2026-04-28 |
| 5 | Manual smoke test — 14-step flow in `devguide/smoke_test.md` | Diego | — |
| 6 | Visual smoke of `controls_mode="compact"` + `panel_mode_style="floating"` in a real notebook | Diego | — |
| 7 | Publish conda + npm packages | Diego | Viewer 0.23.4 is on npm and the public `uibcdf` Conda channel; the exact public installed-pair matrix passed 20/20 with MolSysMT 0.22.4 on 2026-09-25. This is a pre-1.0 distribution milestone, not a Phase 7/E2E sign-off. See `docs/content/developer/releasing.md` and `checkpoints.md`. |

---

## 0.19.0 — Estabilización, Dogfooding y Calidad Final (Tagged)

The `0.19.0` tag is now the clean checkpoint after the pre-`1.0.0`
devguide cleanup, pending proposal triage, CI workflow repair, and standalone Qt
backend consolidation work.

This tag should be read as a stable development checkpoint, not the final
`1.0.0` release gate. The remaining work is dogfooding, final validation, and
dependency-channel synchronization once the latest sibling packages are
published.

### 1. Technical Features & Infrastructure
| # | Task | Notes | Status |
|---|---|---|---|
| 8 | **Focus Styles**: Cumulative data-driven styles (`styles.focus()`, `clear_focus()`) | Allows highlighting regions (e.g. `+ Hydrophobicity` or `+ H-Bonds`) | ✅ 2026-04-28 |
| 9 | **Orientation Plane API**: Axes and best-fit planes (`show_orientation_axes()`, `show_best_fit_plane()`) | Exposes Mol* principal axes and best-fit plane representations | ✅ 2026-04-28 |
| 10 | **Box Merging Logic**: Deterministic unit-cell display when merging systems | Audited: identified as a MolSysMT-side change (requires no code change in viewer) | 🔍 Audited |

### 2. Scientific Adoption & Onboarding
| # | Task | Notes | Status |
|---|---|---|---|
| 12 | **First-Contact Onboarding**: Simplify README quickstart | Show the 10-line synergy: MolSysMT reads anything ➔ MolSysViewer displays it | Pending after `0.19.0` |
| 13 | **Surface & UX Polish**: Close minor interaction gaps | Add scroll inside the `GroupStrip` for large systems; improve context menu status feedback | ✅ 2026-06-24 |

### 3. Validation & Hardening
| # | Task | Notes | Status |
|---|---|---|---|
| 14 | **Scientific Dogfooding**: Daily lab usage | Collect real-world friction and identify edge cases or bugs | Pending after `0.19.0` |
| 15 | **Bug Resolution**: Fix findings from dogfooding | Address any stability or usability bugs raised by researchers | Pending after `0.19.0` |

Historical CI note for the 0.19.0 checkpoint (superseded by the public-pair
and current closure checkpoints above):

- `CI_e2e` is green at the `0.19.0` checkpoint.
- The main GitHub CI workflow has been repaired structurally, but its final
  green state is temporarily gated by the publication cadence of sibling
  dependency packages in conda, especially APIs from `smonitor` used by the
  current MolSysViewer code.
- MolSysViewer adopts the pinned `gh-run-receptor` 0.6.1 contract through
  `.github/gh-run-receptor.yaml` (uibcdf/gh-run-receptor#6). Exact-path rules
  select the CI profile for `CI`, `CI_e2e`, and Ruff, and the Conda profile for
  the noarch package workflow. The Conda rule explicitly declares
  `package_kind: noarch` and omits
  `expected_platforms`: this workflow builds one `noarch: python` package and
  must not claim the native-platform matrix used by MolSysMT. The notebook and
  Sphinx/Pages workflows select the documentation profile by exact path
  (uibcdf/gh-run-receptor#8), preserving skipped notebook and combined
  build/deploy evidence. The npm publication and Zenodo verification workflows
  select the release profile (uibcdf/gh-run-receptor#9), preserving observed
  event/ref/SHA identity without claiming external delivery. Conda publication
  remains on the Conda profile. These diagnostic rules do not alter workflow
  execution or release gating.

---

## Post-`0.19.0` — Saneamiento y endurecimiento hacia `1.0.0` (2026-07)

Work done after the `0.19.0` checkpoint, executing the "bug resolution" gate (#15) as a
systematic audit rather than only through dogfooding. Each item was verified by mutation testing.

### Core runtime and contracts — the scene-objects block (9 phases)
Closed the conceptual confusion the Fase D gate warned about. Established normative contracts
(`devguide/scene_contracts.md`): identity is `(domain, tag)` not `tag` (T); every scene domain has
one canonical manager surface (S0); Python is the single source of truth (S1); the GUI acts only
through the public API (S2); restore rebuilds the live model, not a zombie (S5); undo with coalescing
(S6); a damaged anchor is a *state*, never a silent deletion nor a stale number (S7). The four Studio
subpanels (Measures, Annotations, Shapes, Layers) were built on that base. **This resolved the core
runtime's "conceptual confusion", which the roadmap Fase D required for `1.0.0`.**

### Product tightening — real defects removed before dogfooding could hit them
- **Public output follows the configured default unit** (PyUnitWizard `standardize`), instead of
  hardcoding ångströms — factory default is nm; a user-selected standard is respected end to end.
- **Clipping-plane sections persist** end to end and are managed from Studio → Viewport.
- **Widget/view lifecycle leak fixed** — a discarded `MolSysView` no longer leaks through the global
  ipywidgets registry; `MolSysView.close()` and context-manager cleanup added.
- **Scene-object `owner`** records add-on provenance (Fase B credibility).
- **E2E reliability**: the browser E2E suites now fail loudly when the browser cannot start, instead
  of passing in false green.

### Fase E closed for real — standalone Qt audit + Q1–Q5
The roadmap already marked *"host-side error handling no longer silent ✓"*. A full audit
([`devguide/audits/standalone_qt_audit_2026_07.md`](audits/standalone_qt_audit_2026_07.md))
found it was **not** true and closed the five gaps:
Q1 swallowed view-event exceptions, Q2 a bridge that could stall or retry forever, Q3 unvalidated
malformed events, Q4 a delivery guarantee the docs promised but the code did not keep, Q5 silent
persistence failures. **That ✓ is now genuinely true.** The only Fase E item still open is the
real-window Qt/WebGL validation, which requires a real display/GPU and remains
an experimental-host follow-up outside the 1.0 gate.

### Ecosystem
The **ElasNetMT add-on was renamed to ElastNetMT** across both repositories.

**Reading:** scene and product contracts are mature, but the July 2026 transport
baseline exposed one remaining transport requirement. Before `1.0.0`, the
viewer should eliminate avoidable intermediate-form, nested-list, and text-JSON
coordinate amplification for structures already selected into `view.molsys`,
while preserving the current complete-materialization semantics and JSON
fallback. The same round establishes typed routing across Python, widget/Qt
hosts, embedded canvases, and popups so large payloads are not replayed or
mutated twice. Lazy structure sources, eager/windowed modes, compression,
workers, multiview, camera/movie expansion, and other product scope remain
post-1.0.

Scientific dogfooding (#14), end-user distribution, and onboarding README
verification remain release gates as well. Qt was validated on a real GPU, but
the current camera-authority and live-reload paths still need the visible-window
revalidation recorded in Phase 7 for a supported standalone host. Neither it
nor GPU-runner CI is a 1.0 release gate.

---

## Transport, routing and honest limits (2026-07-30/31)

The round the reading above called for, delivered and verified by mutation.

### Runtime envelopes and single authority (R0–R2)
A shared manifest (`molsysviewer/runtime_actions.json`) classifies every
browser-originated action; Python and TypeScript load the same file, so both
classify identically by construction. Python is the only authority: identity,
direction and action↔payload coherence are validated, and `command` messages are
deduplicated so one accepted command yields one public-API mutation and one
history checkpoint. Enveloping lives in the connector (`MolSysViewerWidget.send`),
so Qt stays raw and history keeps domain messages.

The popup no longer bootstraps from a replay journal: `build_popup_scene_snapshot`
rebuilds the current scene from the live registries, pure with respect to history
and transport. Inflating the journal with 10,000 unrelated ops leaves the
snapshot byte-for-byte identical.

### Array-native data plane (D0–D4)
Coordinates travel in a planar layout so Mol\* frames are zero-copy views,
removing a per-frame de-interleaving pass at no cost in Python. An
acknowledgement deadline releases retained arrays and falls back observably
without a timer thread, which would make `widget.send` unsafe off the kernel
thread. A canvas popup receives its own typed molecular generation, relayed by
the host without retaining anything, which lifted the restriction that disabled
the binary path whenever popout was enabled.

### Honest limits instead of silent failures
1.0 deliberately keeps complete materialization, so a load large enough to
exhaust the browser tab now warns with the measured size and a concrete
`structure_indices` subset that fits (`set_structure_scale_budget`). Windowed
residency stays post-1.0 because it changes what `view.molsys` means and its
failure mode is silently wrong science. `SharedArrayBuffer` was reclassified
from post-1.0 to **blocked on external preconditions**: COOP/COEP belong to the
notebook host, and Mol\* reorders coordinate arrays in place.

### Two guards for defect classes that hid under a green suite
- **Digester callers.** The boundary audit asked whether a digester existed and
  found 26 missing. It never asked whether the digester accepts the viewer
  calling it. 58 of 81 query arguments rejected `molsysviewer.viewer.get`, so
  `view.get(...)` was broken for nearly its whole surface, for months, with
  every test green. Fixed and guarded.
- **Documentation execution.** Sphinx does not execute notebooks, so a previous
  API hardening broke ten documented notebooks unnoticed. All are green again;
  execution through `docs/execute_notebooks.py` is now wired in CI and recorded
  as done in gate 22 below. Final candidate notebook evidence is still required.

### Correction to this document
Item 16 (*E2E Playwright CI Automation*) was listed as `Planned`. `CI_e2e.yaml`
already ran `npm run test:e2e` on every pull request to `main`. **Done.**
Deciding release readiness against a stale plan is its own risk.

The 2026-09-24 hosted `CI_e2e` used the 36-suite portable lane, which still
included two remote scenarios. On 2026-09-26 the maintainers deferred remote
support and certification to post-1.0. The current strict 1.0 gate runs the
39-suite core lane, excluding the three remote-only scenarios by explicit
inventory. The 41-suite portable, two-suite remote-portable, one-suite
server-GPU and full 42-suite commands remain available. A green core lane
does not certify any remote scenario (`uibcdf/molsysviewer#100`).

---

## Interactions and composite loading on the final 1.0 candidate

**Normative release obligation:** closing implementation issues #114, #140 and
#151 certifies their bounded delivery in the published 0.24.0 / 0.23.0 pair.
It does not certify an as-yet unselected 1.0 producer. The original #114
acceptance criterion 5 survives here: after choosing the exact 1.0 commit,
recertify Interactions and composite loading with its supported provider and
installed artifacts before tagging or publishing 1.0. Evidence from a different
producer or a source checkout cannot substitute for that installed candidate.

Include real calculations for all nine advertised families, occurrence/segment
identity, evaluated-empty versus unevaluated structures, nonconsecutive atom/frame
queries, periodic observed geometry, state/session/H5MSM fidelity and edit
invalidation. Include batch/progressive loading, mixed forms, durable source maps,
first-system box ownership and atomic acquisition/compatibility failures.
The scientific guards are `tests/test_interactions_api.py`,
`tests/test_interaction_families.py`, `tests/test_interactions_qualification.py`,
`tests/test_composite_load.py`, `tests/test_source_records.py`,
`tests/test_box_assignment.py` and `tests/test_studio_loading.py`. Core browser
qualification must include the existing `interactions-subpanel` and
`composite-load` suites against the matching runtime. Check the user guide and
executable tutorial with the selected pair, and preserve the measured residency
and explicit payload limits without advertising unmeasured GPU or size ceilings.

Use `devtools/release_gate.py` and exact-candidate evidence for the required
source, installed staging/public, runtime and hosted core checks. A selected
pre-1.0 gate or a closed issue is not strict 1.0 clearance. Public documentation
reconciliation and installed first-contact observation remain release work.

## Remaining `1.0.0` gates

### Historical staging slice — superseded by the public 0.22.4/0.23.4 pair

The coordinates in this subsection record the 2026-09-24 staging rehearsal.
The later 0.22.4/0.23.4 pair is public and passed its separate 20-cell public
installation matrix; see the current checkpoint for that evidence.

The separate `python-3.14-support` branches now have exact technical staging
candidates: MolSysMT `0.22.3` ABI3 build 0 on five native platforms and
MolSysViewer `0.23.3` noarch build 0. The same immutable pair passed 20/20
fresh installed-pair cells across `linux-64`, `linux-aarch64`, `osx-64`,
`osx-arm64`, and `win-64`, each with Python 3.11–3.14. Each cell checked
package versions, staging URL/SHA-256 provenance, MolSysMT native code,
BCIF/PDB-text conversion, and Viewer loading/resources. The five targeted
runs and exact source/artifact identities are recorded in
[`checkpoints.md`](checkpoints.md#separate-python-314-staging-slice) and
[`archive/extend_python_support_to_3_14.md`](archive/extend_python_support_to_3_14.md).

This closes a major **pre-1.0 staging installation milestone**, not Phase 10
gates 1–5 or the 1.0 release. The numbers `0.22.3`/`0.23.3` are technical
coordinates, not chosen public versions. The final pair still needs an
exact-commit release decision, broader scientific/Viewer/Qt-where-claimed
validation, hosted CI/portable-E2E/notebook gates against the selected candidate,
and fresh installation from the public channel after coordinated publication.
The older 3.11–3.13 release candidates keep their own gate; do not silently
reinterpret their artifacts as Python 3.14 packages. Windows passing the core
pair installation does not promote standalone/product Windows support.

| # | Gate | Notes |
|---|---|---|
| 20 | **Qt parity (R3) and its own benchmark** | ✅ done. The benchmark measured 4.3 s of Python preparation for 5,000 structures against 36 ms array-native, so Qt now serves raw arrays through the scheme handler it already had. R3 closed a real fork: an unknown action was rejected observably on AnyWidget and accepted in silence on Qt. |
| 22 | **Notebook execution in CI** | **Done** — `.github/workflows/docs-notebooks.yaml`; see [`archive/documentation_execution_in_ci.md`](archive/documentation_execution_in_ci.md). `docs/execute_notebooks.py` is the real check; Sphinx does not execute notebooks, which is how ten broken ones survived unnoticed. |
| 25 | **Legacy popup vocabulary** | ✅ done. The eleven host/popup actions are declared in a `popup_actions` group with the directions each may carry, and both ends validate against it. `molsysviewer-sync-op` is declared bidirectional, which makes explicit the ambiguity that motivated the envelope in the first place. |
| 23 | **Widget seam E2E** | ✅ done. `widget-seam.e2e.ts` drives the real `render()` in Chromium: raw `ready`, enveloped outbound, a valid projection reaching the controller, and a foreign session never reaching it. |
| 24 | **R2 tail** | ✅ done. The journal is gone from the interactive path — kept only in `bootDocsView`, where a static export has no Python to ask — and `build_context_items` is the pure half that lets the panel snapshot carry add-on context items. |
| 26 | **Architecture rework and hardening** | In progress. Phases 0a–6, 8 and 9 are audited; Phase 7 awaits visible-window Qt observations. Phase 10 has closed state-file persistence, hover semantics and public-callable digestion. The 0.22.4/0.23.4 pair passed 20/20 staging and public-channel installations; hosted core E2E, CI 7/7 and notebooks have since passed on `main` against public MolSysMT. These are pre-1.0 milestones, not final 1.0 artifact or human-workflow certification. Dogfooding, first-contact observation and exact 1.0 candidate reruns remain. See [`pre_1_0_architecture_rework_and_hardening_master_plan.md`](pre_1_0_architecture_rework_and_hardening_master_plan.md). |
| 14 | **Scientific dogfooding** | Unchanged: daily lab usage is what finds what audits cannot. |
| 15 | **Bug resolution from dogfooding** | Unchanged. |

The latest aligned PySide6/Qt family can be evaluated through experimental
standalone-host dogfooding (`uibcdf/molsysviewer#113`). This is no longer a
condition for freezing or tagging the core 1.0 candidate.

---

## → Tag 1.0.0
Released when the gates above are closed and dogfooding produces no new
surprises. Note before tagging: `_version.py` is a git-ignored artifact and
`package.json` is generated from it, so both must be regenerated from the
repository or the published version will be wrong.

---

## Post-1.0 — Optimización avanzada y distribución

Tasks that extend the reach and automation of the project but do not block the initial stable release.

| # | Task | Notes | Status |
|---|---|---|---|
| 11 | **Scientific Tutorials**: 3-5 case-driven notebooks | Focus on real problems (Pocket Contact Analysis, Conformational Comparison, Pharmacophore Model). Postponed to post-1.0 to wait until sibling tools (`elastnetmt`, `pharmacophoremt`, `molsysmt`, `topomt`) and their respective addons are fully mature and polished. | Postponed |
| 16 | **E2E Playwright CI Automation** | `CI_e2e.yaml` runs `npm run test:e2e:core` on every pull request to `main`; remote preview remains outside that lane. | ✅ done |
| 21 | **Qt render check on a GPU runner** | Moved out of the 1.0 gates: the render itself is already validated on real GPU, and Decision 1 classifies the CI job as level 2, non-blocking. See [`pending_proposals/post_1.0/qt_render_check_on_a_gpu_runner.md`](pending_proposals/post_1.0/qt_render_check_on_a_gpu_runner.md). Needs a machine with a GPU **and a graphical session**. | Post-1.0 |
| 28 | **Remote-session stabilization** | Define compatibility policy and stabilize the Python API, CLI, wire protocol and production deployment surface only after 1.0 experience. Complete feature parity, adaptive video quality and general managed networking belong here rather than on the 1.0 critical path. | Post-1.0 |
| 27 | **Remote-session support and E2E certification** | Earlier RRS0–RRS3 implementation and spika-to-aleph observations remain valuable prototype evidence, but the feature is not in the 1.0 support contract. Keep its shipped entrypoints as an unsupported preview. Establish reproducible remote-client and managed server-GPU E2E evidence before a later supported release (`uibcdf/molsysviewer#100`). | Post-1.0 |
| 17 | **macOS arm64 & Windows standalone support** | Native runtime and packaging certification remain open. Prefer canonical conda-forge PySide6/Qt where the host works; do not assume new UIBCDF Qt recipes are required. macOS Intel is outside the supported matrix. | Post-1.0 |
| 18 | Add Windows to the standard CI matrix | Windows has passed the Python 3.14 source-pair lane and public installed-pair checks, but is not in the standard six-cell Python CI matrix. Decide on the continuing native Windows CI contract separately from standalone certification. | Planned |
| 19 | Add Python 3.13 to the standard CI matrix | `CI.yaml` covers Ubuntu and macOS arm64 on Python 3.11–3.13. Python 3.14 has a separate source-pair lane and passed the public installed-pair matrix; an exact 1.0 candidate still needs fresh evidence. | ✅ done |
