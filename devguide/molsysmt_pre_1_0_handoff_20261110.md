# MolSysViewer feedback for MolSysMT

Consumer review for MolSysViewer #315 and MolSysMT #250, #254, #256, #524
and #615. This review uses MolSysViewer source
`25f482ae0f2145dd4a203287c82ce158beb78a5e` and MolSysMT's coordination
record at `af32a559cc6bac6d0e33ee249b3692319028add3`. Each receiving result
below retains the exact pair on which it ran.

The [December 22 admission review](pre_1_0_expansion_work_plan.md#candidate-scope-and-qualification)
receives the MolSysMT #696 merge and current MolSysViewer development
evidence. Use that review and [MolSysMT #49](https://git.uibcdf.org/MolI/molsysmt/issues/49)
for the current scope and producer decision. [MolSysMT #694](https://git.uibcdf.org/MolI/molsysmt/issues/694)
tracks actual Jupyter acceptance on the agreed Conda pair.

## Interactions and ChemicalStates

We accept the current source contract for our consumer. Sparse relations and
occurrences let us inspect and draw observations for the visible structure.
Compound participants and explicit roles determine the geometry. Parallel
observations require `occurrence_indices` scoped to one version of an analysis.
Filtered queries and persistence preserve those references. Remapping or
replacement may produce new indices. Nonconsecutive structure requests retain
their order after deduplication. MolSysViewer consumes `involving_selection`,
`within_selection`, `across_selection_boundary` and `between_selections` with
the declared selection and coverage semantics. Evaluated-empty coverage applies
only to the evaluated search scope. An unevaluated frame remains distinct.

Keep compact inspection pages with aligned measures, units, evidence,
producer metadata and periodic image vectors. Page bounds apply to occurrence
and participant copies after query construction. We draw relative to the first
participant using the documented row-vector box convention. Missing image data
means the periodic copy is unknown. One vector moves a compound participant
together. Named analyses, declared atom and structure maps, remapping and
structure-specific invalidation let us retain independent results and refuse
stale edits. On importing an independent H5MSM analysis, the user declares
correspondence. Source IDs and maps carry provenance. Raw array writes require
explicit invalidation. We rely on materialized analyses and bounded inspection
for the current workflows. Detector profiles and the page API remain experimental.
The [scale receiving](performance/robustness_scale_receiving_20261110.md)
covers synthetic reuse and churn and a real 62-atom, 5,000-structure Buch case.
The [scientific session receipt](molsysmt_analysis_receiving_20261106.json)
covers exact stored observations and recovered evaluated coverage. MolSysMT
#666 remains the separate exact-cutoff question for geometric contacts.

We accept independent native ChemicalStates for #254. Topology supplies the
molecular inventory. MolSysViewer reads covalent connectivity from the explicit
reference chemical state for both JSON and array-native projections. A declared
nonzero reference works and an ambiguous reference is rejected. Absent states,
unknown connectivity and known-empty connectivity retain their native meaning.
MolSysViewer reads bonds through `molsys.chemical_states.get_bonds(chemical_state="reference")`.
It requests component indices and names via public `molsysmt.get` on MolSys,
which resolves the ChemicalStates-owned component data. Active selection omits
component membership when there is no chemical state. Operations that require
chemistry pass the domain explicitly. The provider owns atom/structure remapping
and associations, and MolSysViewer applies the declared maps to its scene. The current
viewer renders a static reference-state graph.
We found no new incompatibility in the exercised source paths. The original
hosted campaign and its separate Linux recovery are recorded in
[ChemicalStates receiving](chemical_domain_receiving.md).

## H5MSM version and session assumptions

MolSysViewer delegates molecular file loading to the public MolSysMT form APIs. A
MolSysViewer session ZIP has its own manifest version and embeds `structure.h5msm`.
The current writer calls `msm.h5msm.write` without a `format_version` override.
On reopen, sessions with named-analysis signatures use `msm.h5msm.read`.
Other sessions use `msm.convert` to MolSys. The interaction-only routes use
public `read_layers` and `write_layers`, also without a writer override.
Thus the bundled file version follows the provider's default and the input
file's schema is not carried forward as a setting of the View. The legacy
session writer fallback remains relevant only when the public writer is absent.
[Session implementation](../molsysviewer/session.py) and
[interaction file implementation](../molsysviewer/interactions.py).

MolSysViewer's restore checks depend on the ordered molecular binding, the precise
coordinate and reference-state data used by the scene, and the names and
signatures of its analyses. Those signatures require roles, observations,
coverage, units, producer data, maps and periodic images to survive the round
trip. A partial file contributes only a named analysis to an existing View
with `assume_aligned=True` and optional explicit axis remapping. The target
coordinates and system identity are retained. Writer refusal protects a session
when the default schema cannot represent the supplied domains.

The bounded source probe `279` on MolSysViewer `4f05a6c6ea3f7ca78929e9f2592360f0e6ae38fa`
and the MolSysMT review head `66273e4d3ad722726336055b4bf38dc76761e35e`
checks 62 atoms over reordered structures `[4999, 0, 73]`, 36 periodic Buch
occurrences and an empty disulfide analysis with its own evaluated coverage.
Both full 0.5 and explicit experimental 0.6 inputs open. Each saves a session
whose embedded structure has H5MSM version 0.5 and reopens with exact
coordinates, reference bonds, components and both scientific analyses. Each
format's interactions-only input attaches to the existing system and preserves
its coordinates. This fixture carries no mechanics layer. The probe exits
zero in 7.74 s at 1 CPU, with 10,905 unchanged selected inputs.

For #256, explicit H5MSM 1.0 is received on MolSysMT
`8d05bc33e75327a2c4f55a8c06ed3a132627fb5b` and MolSysViewer runtime
`a6a3a309b31de2031e2517be6d913a9afd0c087b`, with published PyUnitWizard
0.29.2 in the isolated support route. The
[independent receiving record](molsysmt_h5msm10_receiving_20261110.json)
retains the exact source identities, native binary, regression guard and
archive hashes. A 0.5 session generated with the earlier frozen MolSysMT
writer `af1e735232e21f4324234ff9ef11daf9a920a8ff` opens with the new reader;
its equivalent session with only the embedded molecular member publicly
migrated to 1.0 also opens. This is a fixture produced today with earlier
source, not a retained historical user session.

The six-structure, 62-atom real trajectory and two explicitly synthetic named
analyses retain coordinates, box, reference ChemicalStates bonds/components,
scene, camera, occurrence indices, parallel evidence, compound participants,
units, periodic images and declared atom/structure maps. Nonconsecutive
queries `[4, 1, 0, 4, 3]` and View extraction preserve their declared semantics.
Interaction-only files in either schema attach without replacing the system.
Coordinate setters on `[4]` or `[4, 0]` invalidate only those evaluated frames;
the other analysis and untouched coverage remain valid. Explicit
`apply_system_edit(..., interactions_policy="preserve")` then synchronizes
the already invalidated science before save/reopen. Edits may assign new
occurrence indices; detached original analyses remain unchanged.

The earlier 8d05bc33 receiving retained an explicit limit: a 1.0 session with
stored mechanics opened, while the default 0.5 writer refused saving it and
preserved an existing destination. On MolSysMT
`aee7aa65da56e896d1cb2d655bf73736f6453a43`, the public default is 1.0. The
[default-transition receiving](h5msm_default_receiving_20261111.json) now exercises
ordinary session save/reopen with force-field request, charges and cutoff
units retained. It also opens the earlier retained 0.5/1.0 fixtures and saves
them through the new default without changing those inputs. The same guard
keeps the previous default-0.5 refusal route explicit. MolSysViewer delegates
the schema default to the provider; no production writer override or scientific
algorithm changes are needed. This is source receiving, not installed or public
1.0 qualification.

## Versions for installed qualification

The official GitHub Releases and Anaconda file inventory on 2026-11-10 show
MolSysViewer **0.24.0 noarch build 1** and MolSysMT **0.23.0 ABI3 build 0** as the
newest public releases and `main` artifacts. Their sixteen installed cells
qualify the historical pair. MolSysViewer 0.24.0 lacks the `MolSysView.closed`
lifecycle required by the redesigned MolSysMT tools addon. The old MolSysViewer
0.24.1 builds and the four older MolSysMT 1.0.0 build 0 files remain in staging.
The redesigned addon and current independent-domain integration have **no
qualified public pair**. Keep the existing ordinary MolSysViewer dependency floor
`molsysmt>=0.23.0` in its demonstrated scope. [Installed qualification](installed_artifact_qualification.md)
and [MolSysMT #524](https://github.com/uibcdf/molsysmt/issues/524) record the two directions.

The maintainer confirmed that **MolSysMT 1.0.0 and MolSysViewer 1.0.0 will be
released together**. This is the pair for final installed qualification.
The earlier MolSysViewer 0.25.0 proposal has no qualified public artifact;
current coordination defers that intermediate milestone and waits for the final
1.0.0 pair. No producer/ref/build is selected by this receiving. The minimum version supporting the
redesigned addon remains to be verified under #524.

When candidate work resumes, agree clean source SHAs and supported capability
scopes, then record versions, build strings, channels, dependency closure and
hashes of the original artifacts. Qualify the exact 1.0.0 pair outside both
source trees in the sixteen Conda cells, checking actual imports, addon
discovery, lifecycle and the scientific/session routes. Include supported
minimum and newer dependency routes where applicable. Establish any published
addon floor from clean installed evidence. Qt retains its experimental host
qualification. Candidate preparation and publication remain paused.

## MolSysMT #615 first-canvas evidence

The original Analysis attempt timed out after the existing 30-second wait.
The cell appeared executing and the original 45-second stack timer left an
empty trace. The diagnostic pass with a 15-second timer completed its initial
cell in 3.357631 seconds. Eleven later Jupyter scenarios passed on another
recorded pair. MolSysMT's newer `/api/sessions` observations occurred after the
browser retired and therefore describe that later state. Keep the original
failure and the distinct cold-server case #705. [Owner report](https://github.com/uibcdf/molsysmt/issues/615)
and [MolSysViewer receipt](molsysmt_analysis_receiving_20261106.json) retain the evidence.

We propose one bounded Analysis diagnostic on a recorded source pair when a
targeted run is needed. Reuse `system_panel_jupyter.py` and
`analysis_panel_jupyter.mjs` with the original 1TCD cell and canvas deadline.
Arm a small trace before clicking Run. Record the last observed stage on both
sides of the widget handoff.

| Stage | Evidence before teardown |
| --- | --- |
| Notebook execution | Record Run submission, initial-cell start, boundaries around imports, 1TCD loading and the display hook, and completion or exception. Keep the existing flushed 15-second kernel stack. |
| Kernel and widget transport | Sample the isolated server session state at about 15 seconds and at the canvas timeout while the browser is still connected. Record the display and widget comm acknowledgement or first bootstrap event for this view, when observed. |
| MolSysViewer rendering | Record widget mount, connected canvas and controller identity, expected 3,983-atom scene registration, and the first new native Mol* draw after registration. Record the viewport and any bounded render error when the wait fails. |

Use monotonic elapsed times and a local correlation label. Retain bounded
metadata and keep kernel traces in private custody. The earliest missing
transition narrows the next investigation only when its observer was active.
Capture failure evidence before browser retirement with finite diagnostic
requests. Preserve the existing deadline, assertions, cold imports and kernel
lifecycle. MolSysViewer owns the mount/scene/draw observations. MolSysMT owns the
Analysis runner and the kernel/server observations. A causal repair or an
evidenced environment-specific disposition is still required to close #615.

The browser contribution began as [PR #707](https://github.com/uibcdf/molsysmt/pull/707)
at `cdcb8ed7c`. The real Analysis initialization step (`283`) observed the
3,983-atom scene at 5.17 s and a new Mol* draw at 6.68 s after the Run anchor.
The canvas belonged to the initial cell and was connected when sampled. The
initial observer attempt (`282`) missed the mount because it required the
AnyWidget output to already be attached to the cell. The revised observer
records mount start and verifies cell correspondence after attachment. A
separate Chromium control (`284`) distinguishes unarmed, armed timeout with
the browser open, and unavailable browser states.

Owner implementation `7ccb00b93` and receiving record `7b7cbc2f1` incorporate
that browser contribution with the kernel/live-session timeline as the explicit
`--scenario analysis --initial-canvas-only` path. The published
[owner evidence](https://github.com/uibcdf/molsysmt/blob/7b7cbc2f1/devtools/data/initial_canvas_diagnostic_receiving_615_20261111.json)
records 52 Python controls, six Node controls on both Node 22.22.1 and 24.21.0,
and an actual cold Jupyter pass against the verified MolSysViewer `5164f13b`
source. The 3,983-atom scene has an eligible new draw 14.30 seconds after the
observed click, within the unchanged 30-second canvas wait. The cross-process
epoch discrepancy is retained rather than treated as synchronized causal time.
This receives the instrumentation. It does not reproduce or explain the original
timeout, does not receive current Movie source, and does not justify closing
#615. Its evidenced disposition remains active, with observation ready for the
next relevant recurrence; no blind rerun or increased canvas wait is requested.

## MolSysMT #705 server preparation

[PR #706](https://github.com/uibcdf/molsysmt/pull/706) is ready for MolSysMT
review against `main` at `af1e735232e21f4324234ff9ef11daf9a920a8ff`. The 20-second
default and explicit finite budgets up to 300 seconds are retained. Requests
and retry sleeps use the remaining time. A 200 response at or after the
deadline cannot dispatch the browser. The optional prolonged profile rejects
requested playback that alone consumes the 2,400-second browser budget before
creating output. The current combined launcher passes 44 focused cases
(`288`), including the owner session diagnostics and the adverse deadlines.
Real isolated servers reach authenticated readiness in 3.02 s with the
default budget and 3.01 s with the selected 90 seconds. This server check
records browser dispatch and retires the server without executing the browser.

The original 25-case review, the earlier `248` timeout at 20.04 s and the
partial same-kernel campaign `265` retain their original sources in the
[receiving receipt](prolonged_scientific_session_receiving_20261110.json).
The 30-second first-canvas wait under #615 and the scientific deadlines retain
their own contracts. PR review belongs to MolSysMT.

## Current consumer source followup — 2026-11-15

The [three-block receipt](molstar_closeout_three_blocks_20261115.json) now
receives 55/55 cases against an isolated exact Git export of MolSysMT
`96988b6ea42fb02a662fa3dda5eb2f7659f28c56`: all 3,544 package blobs match,
Rust inputs are unchanged from `aee7aa65`, and the previously qualified
`4ffb82e4` native backend is reused explicitly. The five guard modules cover
H5MSM 0.5/1.0/default sessions, named sparse/parallel results, coverage and
invalidation, remapping/append, pages and real molecular geometry. Native
warnings retain 51 supported legacy-0.4 demo reads. There are no failed,
errored or skipped cases. The exact guard paths, import origins and custody
hashes are in that receipt. No provider worktree, build or installation changes.

This selected source composition does not freeze a producer, verify a new ABI
build or qualify an installed pair. Original public MolSysViewer 0.24.0 py_1
lacks `closed`; the first new compatible public host floor is still pending
actual delivery and minimum/newer qualification under MT #524. Original MT
0.23.0 already has native ChemicalStates/get_bonds; a later public namespace
alone does not justify a higher global floor. The [decision packet](molstar_closeout_decisions_20261115.md)
retains proposed staging coordinates, original occupied MT build-0 identities,
owner #256/BindingMT #73 acceptance, the two-way dependency/promotion-order
review and the existing separate publication hold.

Current native Qt work-file receiving passes. Actual-Jupyter Movie's original
pending seek remains tracked in [#396](archive/jupyter_movie_seek_pending.md),
with later complete uninstrumented receiving kept separate from causality.
Neither those passes nor #397's source test correction explains historical
#615. Return any accepted principal-maintainer disposition to its owner.

## Pre-1.0 pair preparation — 2026-11-17

Local receiving `1054` uses MolSysViewer `eeb6808c59afbd1deb3d70dc105e06e79a3f2aa3`
with the release-evidence changes in this checkpoint and an isolated Git
export of MolSysMT `63c221176fe19e19e081e09f12702ee2d14d9e98`. The Rust
tree, toolchain and build metadata match the previous `4b0b1f8a` source
control. The reused Rust binary has SHA-256
`4ffb82e4250a1862fff17dbe7725fb8f0770d613ffef2648370389a66983d345`.
The unstamped export correctly reports `0+unknown`. PyUnitWizard was
`0.29.4+2.g9bb4f5f`, pandas 2.3.3 and Python 3.14.7.

All **326** cases passed, with zero failures, errors or skips. The ten
scientific consumer modules account for 239 cases across Interactions,
H5MSM 0.5/1.0/default sessions, attachment and remapping, composite loading,
source records and box assignment. The provider's writer defaults to 1.0.
The release-evidence and gate modules account for the other 87 cases. This
run used 2 logical CPU and 2 GiB, with 17.98 GiB minimum observed machine
availability and unchanged recorded input hashes. The earlier `1053`
pytest run also passed 239 cases. Its outer verifier detected that two
unselected release-evidence files changed during the run; use the unchanged
`1054` manifest as the accepted local result. The two runs' original
records and final helper are preserved in the approved private custody,
manifest SHA-256 `b29c64315c45cddda9713dbd03ee6d901fadd6ece7fdafe20ad14cce5a0c4aa5`.

The [strict local gate](release_gate_evidence.md#acquisition-and-integrity)
now checks MolSysMT #775's attempt-qualified artifacts. It requires the
installed SHA-256 of both packages in each of the 16 cells for each channel.
We reproduced the promotion checker's rejection of MolSysViewer's
`.tar.bz2` filename at `63c22117`. MolSysMT corrected its checker at
[`7eb24c4f`](https://github.com/uibcdf/molsysmt/commit/7eb24c4ff403911939f96899dd6fee76ff4c8ef5)
and reports 43 local checks, including the Bash path with `.tar.bz2`.
We verified the corrected pattern and unchanged scientific package,
add-on and Rust/build inputs between the two commits, and returned the
local receiving manifest digest to MolSysMT. Candidate selection and the
installed matrix still need their separate evidence.

## Coordination preflight — 2026-11-18

The target remains the jointly qualified **MolSysViewer 1.0.0 and MolSysMT
1.0.0** pair. The owner has closed #775 and published the `.tar.bz2` receiving
correction in `7eb24c4ff403911939f96899dd6fee76ff4c8ef5`. The owner's
[closeout record](https://github.com/uibcdf/molsysmt/blob/7eb24c4ff403911939f96899dd6fee76ff4c8ef5/devguide/pre_1_0_contract_closeout.md)
retains #524's compatible-host acceptance and the reciprocal 1.0.0 floors.
The #524 issue endpoint still returns HTTP 404. The owner record remains the
reference for its scope until GitHub state is reconciled.

A private, unapplied Viewer draft on `b6182584ce0208cd52eb33e45309fdbc6d2061b5`
covers ten files. It puts `molsysmt>=1.0.0` in the Python manifest, Conda recipe,
recipe floor check and all three runtime environments, selects the staged
release route, and prepares the canonical and derived citation surfaces.
The dependency and citation audits, patch applicability, both staged-route
events and 50 scoped tests pass in an isolated Git export. Patch SHA-256 is
`3ec6bbdc6291e4ecb65d96bdb85fcf78096b471b6734c219881e62272780550f`.
The date in this draft is illustrative. The agreed release owners will set the
actual date and rerun the audits against the complete candidate roots.

Local source receiving `1084` passes 239 scientific consumer cases and 87
release-evidence/gate cases on `b6182584`, with no skips, failures or errors.
The fixture and pytest share the observed Python process. It uses the existing
`63c22117` export whose MolSysMT package, Viewer add-on, Rust tree and build
metadata match `7eb24c4f`. All 3,545 exported package and add-on files match
the owner's Git blobs. Actual module origins match 9,822 unchanged input
hashes, and the original native extension digest is `4ffb82e4…`. Interactions,
H5MSM 0.5/1.0 and default-1.0 sessions, remapping, composite loading and box
assignment are received together. The run uses Python 3.14.7, pandas 2.3.3 and
2 CPU / 2 GiB. The private manifest for the draft, registry inputs and local
source results is `be6cd41c6c5233874a2315c176417bd5774addc5a9517b60e80e63999b06c6f1`.
The hosted Linux checkpoint uses the earlier `4b0b1f8a` provider and pandas
3.1.0. The two producer scopes retain separate evidence.

The updated MolSysViewer source `95d87988ec9be281139b7d5f1936af77eefe6ddd`
passes the same 326 checks in local `1100`, using the verified `7eb24c4f`
scientific inputs. All 9,822 input hashes remain unchanged and the in-process
module origins match them. The 1.0.0 metadata draft still applies cleanly to
this source. Hosted Linux [44370662706](https://github.com/uibcdf/molsysviewer/actions/runs/44370662706)
passes 4,756 Python cases with 42 recorded skips, all 63 core browser suites
and all 25 notebooks on the distinct `95d87988` / `4b0b1f8a` source pair.
DataCard, Interactions and Movie complete in the same attempt. The
[terminal receipt](moving_capture_followup_receiving_20261117.json) retains
both verified original ZIPs, JUnit counts and the native log digest.

The 18 November Anaconda inventory finds all four historical MolSysMT
1.0.0 build-0 coordinates under `staging`, and zero files at MolSysViewer
1.0.0. Recheck both complete inventories before agreeing unused build numbers.
The four historical archives retain their original producer and digests.

The `1103` dry run uses Conda 26.9.1/libmamba with strict channel priority,
Python 3.14 and private synthetic `repodata.json` carrying both reciprocal
1.0 floors. All 14 expected solver decisions hold. Either standalone partial
promotion rejects an explicit 1.0.0 request and retains the older pair for
the unversioned request. Both 1.0.0 entries together resolve in the synthetic
public index and in staging over a public fallback. The installed pair and
the real promotion/index results still need exact artifacts. Agree a joint
availability window and confirm index visibility for both versions before
announcing the new install command. The private manifest for `1100` and
`1103` is `9058ca80ad55e678f1a94d0e81af150d7fc5a04d48da9474b3ea00fe7e2aea7e`.

| Sequence | Owner and evidence |
| --- | --- |
| Establish current source readiness | MolSysViewer receives the full 63-entry browser lane, Python and notebooks at the reviewed source pair. Both owners reconcile the applicability of their earlier source, native, scientific and host evidence. |
| Agree candidate inputs | Both owners confirm the clean producer SHAs, triggerable refs, version/build coordinates, reciprocal floors, runtime composition and applicable candidate gates. Review the unapplied metadata before the freeze. |
| Stage and inspect the original archives | MolSysMT stages four native ABI3 files first through the existing bootstrap route. MolSysViewer then builds and tests the single noarch `.tar.bz2` against staged MolSysMT. Preserve each producer's actual input manifest, file, URL, channel and SHA-256. |
| Qualify the installed pair | MolSysMT runs one explicit four-platform × Python 3.11–3.14 staging matrix. Both owners check attempt-scoped installed URLs and SHA-256 values for both packages in every cell. MolSysViewer also receives its candidate core workflow and the three staged Windows launchers. |
| Complete release acceptance | Record the remaining documentation and human workflow acceptance in #315. Publication authorization, public-channel 16-cell verification and archival follow under their existing gates. |

Both teams have agreed the source bases and provisional build coordinates
below. The next decision is to authorize preparation of the coordinated
metadata and version context. The final producer identities, exact-candidate
checks, staging construction and public publication retain their separate
requirements. The [current checkpoint](checkpoints.md#resume-in-one-page)
links the preliminary reading and final handoff steps.

### Proposed candidate inputs and version checks

Both teams agreed to prepare from MolSysMT scientific base
`7eb24c4ff403911939f96899dd6fee76ff4c8ef5` with ABI3 build **1**, and
MolSysViewer code base `95d87988ec9be281139b7d5f1936af77eefe6ddd` with the
evidence in `2d4bd3ac` and noarch build **0**. A fresh all-label Anaconda
inventory found only the four historical MolSysMT 1.0.0 build-0 files and
no MolSysViewer 1.0.0 files. Proposed dispatch branches are
`candidate/1.0.0-build1` in MolSysMT and `candidate/1.0.0-build0` in
MolSysViewer. The branches and the public `1.0.0` tags were absent in both
remotes at this check. Recheck the coordinates before using them.

After preparation is authorized, review both reciprocal `>=1.0.0` runtime
floors, citation metadata and the committed staging route. In the clean
MolSysViewer preparation checkout, generate the bundled runtime with
`RELEASE_VERSION=1.0.0 npm run build:runtime` and confirm the embedded version
before fixing the producer SHA. The existing
[`ci-python-314-source-pair.yaml`](../.github/workflows/ci-python-314-source-pair.yaml)
dispatch uses `source_receiving=false`, `platform=all`, both versions `1.0.0`
and the full MolSysMT producer SHA. The runner creates temporary local tags
at the verified source commits, installs both distributions and removes the
tags. Receive both installed distribution versions as exactly `1.0.0`, with
the runtime version and `pip check`. The staging workflow independently
validates the ordinary Python wheel's metadata and packaged runtime.

MolSysMT owns its 15 quick gates, scientific certificate, eight source cells,
ABI3 checks and strict documentation build. After its bootstrap stage produces
the four original archives, MolSysViewer stages its noarch file with the
recipe test enabled. Record the effective MolSysMT build in the recipe and
staged core CI evidence, given that both the historical build 0 and the
proposed build 1 share version `1.0.0`. The single installed-pair run verifies
the five original archive SHA-256 values across all 16 cells. These are
proposed inputs and checks awaiting authorization to prepare and execute.
