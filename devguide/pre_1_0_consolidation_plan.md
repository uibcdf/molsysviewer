# MolSysViewer pre-1.0 consolidation and scientific workflows

**Active from 2026-12-26.** Source baseline [0dd6fac9](https://git.uibcdf.org/MolI/molsysviewer/commit/0dd6fac93d0c0cb3d8ee743387d9aca49646a1ed).
Owner is MolSysViewer. The maintainer has chosen to advance the following
parts of the longer roadmap before editorial review. The
[previous implementation](view_and_viewer_implementation.md#current-handoff)
retains its own 30/31 count. Its human walkthrough remains open.
The [November audit](https://git.uibcdf.org/MolI/molsysviewer/issues/33)
and [candidate checklist](checkpoints.md#candidate-acceptance-checklist)
still own release evidence. No tag, dependency floor or final producer
pair has been selected here.

**31 of 31 verified in development, December 28.** [G5](#development-checks-g5)
records the complete selections, corrections and targeted repeats.
The [two subsequent steps](pre_1_0_speed_and_maintenance_plan.md)
assess speed and then maintenance risk before human review. The
[G4 notebook checks](#notebook-and-scientific-controls-g4) are scoped
development results. The four follow-ups remain separate.
The [C5 decision](performance/opening_decision_20261226.md)
keeps both experimental topology switches off.

## How to use this plan

Work in the order below, with the dependencies noted in each section.
Each numbered row is one deliverable. Record its commit or guard and
result under [Evidence](#evidence) before marking it verified. An
implementation awaiting evidence stays open. Report completed rows out
of 31, separate from estimates of effort and readiness for release.
The issue links below point to **Forgejo**. A partial delivery against a
post-1.0 issue leaves the wider issue open.

Exercise each change through the public path that the user will take.
Record the first failing assertion. Check both a fresh and a reused
owner, success and rejection, live and offline recovery where applicable.
Use real demo data and the [shared inputs](development_data.md).
Prefer focused Linux/Python 3.14 checks in `MolI_dev@3.14` with
pytest-receptor. Keep broad suites for the agreed end of the plan.
A change to a public API also needs digestion, inventory, examples,
consumer impact and a compatibility decision. A TypeScript change needs
the runtime build, focused tests and a real host check for affected
behaviour. Follow [engineering rules](engineering_rules.md).

## A. Correct recovery and scientific identity

| ID | Work and acceptance | State |
| --- | --- | --- |
| A1 | [#401](https://git.uibcdf.org/MolI/molsysviewer/issues/401) Load a camera-free, one-structure dialanine MSV over pentalanine with a camera and Movie keys at 0 and 8. Compare to a fresh open and a second save. Replace absent state, including queued camera requests, only after preflight. A malformed file must preserve work. Exercise v2 and an old untitled MSV. | verified |
| A2 | [#404](https://git.uibcdf.org/MolI/molsysviewer/issues/404) Read both native projections and the old nested shape. Keep unknown mode absent. Require parity after MSV and MSVP recovery. | verified |
| A3 | [#402](https://git.uibcdf.org/MolI/molsysviewer/issues/402) Share v1 checks across builders, direct import and explicit migration. Reject nonfinite, negative, unordered and malformed fields before mutation. Keep incomplete but editable valid tracks. Prove strict JSON and atomic file replacement on failure. | verified |
| A4 | [#405](https://git.uibcdf.org/MolI/molsysviewer/issues/405) Show molecular chain IDs and internal indices in System, inspector and accessible strip headings. Preserve canonical keys, picks and relay data. Check BNZ 400 in 181L, A–D in 1TCD and repeated author IDs in assemblies. | verified |

The session promise applies to full replacement. A deliberate scene
import into an existing system retains its independent merge contract.
Preserve the observed distinction between an absent camera and a recorded
projection. Do not change native `label_asym_id` to achieve a display fix.

## B. Protect projects and unsaved work

Done at source level. See the [project report](archive/project_legacy_movies.md).
[Project contract](view_and_viewer_work_plan.md#saving-a-consistent-project)
· [#403](https://git.uibcdf.org/MolI/molsysviewer/issues/403)
· [Movie #34](https://git.uibcdf.org/MolI/molsysviewer/issues/34).

| ID | Work and acceptance | State |
| --- | --- | --- |
| B1 | Preserve editable v1 recipes in MSVP without converting their sampling semantics. Detect edits while saving, reject conflicting or malformed content and keep the old file. Test molecular, empty and shape-only tabs, old projects and a first save in a fresh process. Explicitly account for standalone MSV scope. | verified |
| B2 | Derive a per-view and project change summary from saved signatures. Cover membership, title, order, activation, camera, structure, scientific data, analyses, Movie and retained provider data. Reverting restores clean status where values are identical. Keep hover and transient drafts outside the saved state. | verified |
| B3 | Show unsaved indicators and name affected views, omitted content and blocked saves in tab, window and project closure. Offer Save, Discard and Cancel where the host controls closure. Cancel or failed save keeps all owners and pinned windows. Respect independent Python references, notebook redisplay and browser limitations. | verified |
| B4 | Prove async protection in a real notebook. Change a key, frame or optional provider during capture, cancel a save and lose a renderer. Reject stale publication. Reopen the successful mixed project without an optional add-on, then recover its data with the provider available. Exercise both popup modes. | verified |

## C. Measure and accelerate large systems

Advance the bounded parts of [#15](https://git.uibcdf.org/MolI/molsysviewer/issues/15)
and [#16](https://git.uibcdf.org/MolI/molsysviewer/issues/16).
Keep the scientific authority of `view.molsys` and the existing transport
as a reference. Follow the [scale design](pending_proposals/post_1.0/representative_scale_followups.md).

| ID | Work and acceptance | State |
| --- | --- | --- |
| C1 | Repeat the [104,856 and 314,568 atom controls](development_data.md#december-22-installed-hp35-movie-at-314568-atoms) and [30 cold tab switches](view_and_viewer_implementation.md#mixed-notebook-and-tab-budgets) with fixed source, runtime, hardware and window. Attribute load, serialize, transfer, native construction, first verified draw and ready-for-pick times separately. | verified |
| C2 | Prototype a versioned typed topology transfer with categorical dictionaries and validity masks. Compare the existing and new decoders on bonds, altlocs, repeated chains, missing data, units and ordered source indices. Negotiate support and keep a tested fallback. | verified |
| C3 | Make expensive opening show progress and accept cancellation. Supersede an in-flight load with a second system. Reject late work and leave the previous committed view usable on failure. No invented box, time or partial scientific result. | verified |
| C4 | Reuse bounded immutable resources by source and generation across tab activations. Invalidate on edits and release on close. Check hot, cold, eviction and provider replacement. Bound WebGL contexts independently of tab count. | verified |
| C5 | Automate comparable timings, memory and correctness controls. Promote each optimization only after repeatable improvement and the same atom, selection, camera, image and disposal witnesses. Publish measured tradeoffs including misses. | verified |

Run at least three independent launches per size before and after on the
same host. Use identical descriptors and presets. Report every sample,
median, p95 where sample size supports it, peak process memory, browser
heap after collection and native resource counts. Historical single runs
on an RTX 2080 Ti took 16.06 and 30.58 s to draw. The cold switch p95 was
1.85 s. Target a **30% reduction** in median opening time at each size
and **under 1 s** p95 over 30 cold switches while respecting the
[existing budgets](view_and_viewer_implementation.md#collection-baseline-and-budgets).
These are engineering goals. Record misses and the decision to retain or
revert each prototype. Never trade scientific accuracy for timing.

## D. Compare two tabs

Use A4 and B1. Extend [existing comparison](../docs/content/user/viewer/studio.md#comparing-two-independent-systems)
under [#10](https://git.uibcdf.org/MolI/molsysviewer/issues/10).
The wider multi-scene design remains independent.

| ID | Work and acceptance | State |
| --- | --- | --- |
| D1 | Compare the [#400](https://git.uibcdf.org/MolI/molsysviewer/issues/400) experiment at `789ba7bc` with production. Port missing regression coverage for reference replacement, clicks in both panes, independent cameras and resize. Record coverage before requesting retirement of the temporary branch. | verified |
| D2 | Add **Compare with…** to Studio for a second molecular tab. Name source, frame and copy policy. Freeze the selected structure and provenance. Handle empty, removed, duplicate-title and changed tabs. Use the existing comparison controller and keep the reference usable after closing its source. | verified |
| D3 | Offer independent and linked cameras, separate representations and linked picks only through explicit correspondence. Show unmatched atoms and ambiguous mappings. Make alignment a separate provider operation. Verify 181L and its transformed copy, then TcTIM against an extracted, reordered chain. | verified |
| D4 | Save, reopen and export the comparison with its maps and both cameras. Validate native and notebook picks, remapping after an edit, unsupported exports and missing providers. Link to [F3](#f-properties-and-publication-figures) for paired figures. | verified |

## E. Reproducible Studio and interaction analysis

Start E1 and E3 independently after A. Use the [product boundary](core_and_addon_boundary.md),
[#26](https://git.uibcdf.org/MolI/molsysviewer/issues/26),
[#9](https://git.uibcdf.org/MolI/molsysviewer/issues/9) and
[#17](https://git.uibcdf.org/MolI/molsysviewer/issues/17).

| ID | Work and acceptance | State |
| --- | --- | --- |
| E1 | Inventory existing Copy Python actions. Provide equivalent source for selections, styling, measurements and camera settings. Store typed operations and literal values. Reject unrepresentable actions with an explanation. Never execute code supplied by a project. | verified |
| E2 | Extend replay to comparisons, filters, figures and Movie. Carry source maps, relevant software identities and units. Run copied code independently against the declared input and compare the recovered state. Include quoted titles and hostile text as inert data. | verified |
| E3 | Connect sortable contacts and a residue matrix to the same named result. Link rows, cells, plots and canvas picks in both directions. Preserve occurrence IDs across duplicate pairs, thresholds, families, residues, multiple models and temporal scope. | verified |
| E4 | Compare interfaces with explicit maps and export CSV plus JSON containing units, weights, filters, provenance and coverage. Prove the TcTIM 50% and 66.67% examples. Keep present, evaluated-absent, unevaluated and excluded states separate. Repeat after reopening with the calculation provider unavailable. | verified |

## F. Properties and publication figures

F1 and F3 can start independently. Deliver the first integrated figure
after D4 and F2. [Properties #408](https://git.uibcdf.org/MolI/molsysviewer/issues/408)
· [Figures #407](https://git.uibcdf.org/MolI/molsysviewer/issues/407)
· [Design comparison #32](https://git.uibcdf.org/MolI/molsysviewer/issues/32).

| ID | Work and acceptance | State |
| --- | --- | --- |
| F1 | Reuse existing colour and property APIs for an explicitly mapped scalar series by atom, group or residue. Record source, domain, units, mask and range. Validate remapping, missing values, constant fields and collisions. Never infer confidence from a B-factor column. | verified |
| F2 | Add a Studio scale, accessible legend and missing-data key. Test supplied pLDDT, RMSF in two unit conventions, and a provider-owned energy or mobility series. Restore exactly after selection, edits and MSV/MSVP recovery. | verified |
| F3 | Compose a pair and a four-panel figure from named views. Freeze every source, frame and camera before rendering. Add panel letters, consistent scales, dimensions, DPI, margins, transparency and independent or shared legends. Check clipping and contrast on light and dark backgrounds. | verified |
| F4 | Reuse native capture and the existing optional Blender/Cycles route. Specify supported content and disclose omissions before export. Abort on stale or failed panels. Save a portable recipe with per-panel provenance and output settings. Keep Blender optional. | verified |
| F5 | Regenerate a comparative figure and a property plate in a fresh process. Verify pixels under a fixed renderer and semantic witnesses across renderers. Include camera, atom identity, colours, labels, legend bounds, panel order, output dimensions and missing values in the test. | verified |

## G. Engineering and final development checks

G1 through G5 are verified in development. The scope still needs speed,
maintenance and human review.
The final installed pair remains deferred.

| ID | Work and acceptance | State |
| --- | --- | --- |
| G1 | [#406](https://git.uibcdf.org/MolI/molsysviewer/issues/406) Reconcile paginated Forgejo issues and historical IDs. Test empty, partial, private and colliding records. Keep read-only checks independent of mutation. Review discrepancies individually. | verified |
| G2 | Detect an installed MolSysMT that only recognises the former form when entering the affected tools integration. Report an actionable diagnostic. Exercise old, compatible and absent optional add-ons. Confirm numeric floors only with the final producers. | verified |
| G3 | Extract recovery, validation and lifecycle responsibilities as touched. Extend the [capability audit](#provider-lifetime-and-project-validation-g3) to collection ownership, projects and actual rendering coverage. Protect the public surface, teardown and provider subscriptions. Avoid unrelated rewrites. | verified |
| G4 | Repeat targeted notebook, popup, source recovery, Movie, interaction and scientific client tests after relevant changes. Review [#35](https://git.uibcdf.org/MolI/molsysviewer/issues/35), [#36](https://git.uibcdf.org/MolI/molsysviewer/issues/36), [#37](https://git.uibcdf.org/MolI/molsysviewer/issues/37) and [#396](https://git.uibcdf.org/MolI/molsysviewer/issues/396) separately. Distinguish upstream retention from owned resources. Record known gaps. | verified |
| G5 | Run the agreed end-of-plan suites on a clean revision. Reconcile API and add-on examples, source and runtime identities, open issues and PRs. Report failures, omissions and coverage. Agree which capabilities enter the supported profile before editorial sign-off. | verified |

## Evidence

The audit at `0dd6fac9` passed 212 targeted tests. The missing-imageio
path was skipped with imageio installed and the browser case was excluded.
The new failures arose in additional probes. A green existing suite cannot
close the rows above.

### First development increment

[Implementation and regression guards for A1–A4 and B1–B2](https://git.uibcdf.org/MolI/molsysviewer/commit/2a7ce15d76ab8befcf9af7d996802fa039dfd18a).
A project with editable v1 keys requires the updated reader. Existing
projects keep their original format when these keys are absent.

| Rows | Evidence on the development tree |
| --- | --- |
| A1, A2 | [Session guards](../tests/test_session_movie_recovery.py) cover old and current titles, camera-free and recorded states, queued navigation, both projections, rejection and a second save. |
| A3 | [Movie v1 guards](../tests/test_movie_v1_validation.py) cover invalid input, failed writes and builder rollback. The [existing migration](../tests/test_movie_legacy.py) also passed its explicit native Chromium check. |
| A4 | [GroupPanel](../molsysviewer/js/tests/unit/group-panel.test.ts) covers relayed assembly labels and reused strips. The [hierarchy browser case](../molsysviewer/js/tests/e2e/hierarchy-interaction.e2e.ts) received 181L and 1TCD using Mol* 5.13.1 and verified chain and entity selection after MSV recovery. The separate GroupPanel browser scenario passed. |
| B1, B2 | [Mixed recovery](../tests/test_session_movie_recovery.py) and [project edits](../tests/test_viewer_project.py) exercise v1 and v2, changed providers, analyses, duplicate titles and a hidden Movie edit during a pending capture. A second interpreter matched three v1 recipes, the active member and clean summary after comparing six module paths and byte digests. The only API addition is the read-only `viewer.project_changes`. |
| G1 | [Offline controls](../tests/test_devguide_issue.py) cover pagination, repeated or missing pages, collision and read-only behaviour. The live check reconciled 41 documents against 407 issues after correcting 11 state labels. [#409](https://git.uibcdf.org/MolI/molsysviewer/issues/409) separates pending Qt input evidence from the historical closed #31. |

The combined focused Linux/Python 3.14 run passed 897 tests with seven
skips. Six require live Jupyter and one requires an environment without
`imageio`. Type checking, the runtime build and the focused JavaScript
tests passed. Full suites, hosted CI and release qualification remain open.

For a focused repeat, use the development environment and run these
commands from the repository root. Run the last command with Forgejo access.

```bash
(cd molsysviewer/js && npm run build:harness && npm run build:e2e:all)
MOLSYSVIEWER_MOVIE_BROWSER_TEST=1 python -m pytest --receptor=llm \
    tests/test_session_movie_recovery.py tests/test_movie_v1_validation.py \
    tests/test_viewer_project.py tests/test_movie_legacy.py tests/test_devguide_issue.py
node molsysviewer/js/tests/e2e/hierarchy-interaction.e2e.js
node molsysviewer/js/tests/e2e/group-panel-interaction.e2e.js
python devtools/devguide_index.py --check
python devtools/devguide_issue.py sync --check
```

### Project close and recovery (B3 and B4)

[Implementation and regression guards](https://git.uibcdf.org/MolI/molsysviewer/commit/e9f598acdb826457f5aed6105fd321cbba3e5a70)
on December 26. The [decision tests](../tests/test_project_close.py)
first reproduced removal on a bare confirmation. They also caught an
indicator update lost when its owning widget closed. A membership change
now schedules the update on the current view. Saved collections refresh
after notebook cells so that provider-only changes appear. The host
checks the current project again on every close decision.

| Surface | Verified outcome |
| --- | --- |
| [JupyterLab tabs](../tests/_jupyter_collection_tabs.py) | A reviewed save kept all three tabs, including Movie keys from the hidden tab. Escape restored focus. An existing file survived. Project closure detached the views and preserved Python references. |
| [Interrupted capture](../tests/_jupyter_viewer_collection.mjs) | Movie, frame and provider edits, cancellation and loss of the canvas during capture all preserved the previous file. A four-member project reopened without a provider. Resaving retained its exact payload and enabling the provider restored its label. |
| [Popup targets and mixed recovery](../tests/_jupyter_collection_recovery.py) | Cancel and a refused filename kept the pinned canvas and following Studio connected. Removing a tab retired both of its pinned windows. A second kernel opened two five-member 181L projects, checking coordinates, selection, translation, frames and cameras. The 30-cycle notebook test released all 60 browser controllers. |
| [Native Qt](../tests/_qt_project_close.py) | The close button and shortcut reached the guard on Ixtlilton with the RTX 2080 Ti. Cancel, a stale discard and a cancelled file picker left 181L open. The saved project restored all 1,441 atoms, a camera and two keys. The separate result-window teardown test passed. |

Linux and Python 3.14 passed 181 focused checks. The six JupyterLab and
two native Qt checks excluded from the ordinary run passed separately.
Type checking, the runtime build and 62 focused JavaScript checks passed.
The [181L notebook and results](development_data.md#december-26-project-close-review)
include a fresh-kernel preflight and the first failed camera comparison.
Use the [close contract](view_and_viewer_work_plan.md#saving-a-consistent-project)
and [human walkthrough](pre_1_0_human_review.md#tabs-independent-windows-and-project-recovery)
to review the dialogs. Automated checks do not complete task 7.2.

```bash
python -m pytest --receptor=llm tests/test_project_close.py tests/test_viewer_project.py tests/test_session_movie_recovery.py
MOLSYSVIEWER_JUPYTER_TEST=1 python -m pytest --receptor=llm tests/test_viewer_collection.py -m jupyter_runtime
```

On the reserved native display, run
`MOLSYSVIEWER_QT_GPU_TEST=1 python -m pytest --receptor=llm tests/test_qt_presentations.py`.
Use an accelerated Qt session with the [site preflight](development_data.md#december-21-visible-vulkan-on-ixtlilton).
Keep a manual window-manager close in the human review.

### Opening and cold switches (C1)

[Measured code](https://git.uibcdf.org/MolI/molsysviewer/commit/24522853806405e48ec45eb6e0fe899cdbf8c0c9).
[All samples, time boundaries and reproduction](performance/opening_baseline_20261226.md).
Three launches per HP35 size gave median verified draws of 15.32
and 30.19 s and first molecular hits of 15.49 and 30.24 s.
Thirty cold 181L switches stayed inside resource limits with p95
1.87 s. The C4 timing target remains open.

The comparison exposed different automatic fits and section controls
drawn at stale coordinates. The initial geometry is now committed before
replay. The section controls follow the rendered projection and remain
separate in the edge-on control. Both PNGs and camera snapshots matched
across launches at each size. The [receipts](development_data.md#december-26-opening-baseline)
retain earlier runs separately.

83 focused Python checks and 41 JS cases passed. TypeScript,
the runtime build and six selected Chromium suites passed. The
seven timed JupyterLab runs used the physical renderer. No hosted,
human or installed-pair acceptance is inferred. Keep #15 and #16
open for the rest of the programme.

### Typed topology and ordered source correspondence (C2)

[Measured code and guards](https://git.uibcdf.org/MolI/molsysviewer/commit/b7ba1ffd3d0881afe3763ffeda79bc8f2460ae32).
[All samples and reproduction](performance/typed_topology_20261226.md)
and [retained evidence](development_data.md#december-26-typed-topology).
The [protocol](data_plane_architecture.md#experimental-topology-v2-on-a-v1-stream)
negotiates primary AnyWidget support, bounds each buffer and preserves
the original transport. V2 remains opt-in. An unsupported column falls
back to v1. A rejected packet releases the generation and recovers with JSON.

The first ordered-subset check found all nine coordinates different
for the first mapped atom over three structures. MolSysMT sorts native
MolSys subsets with topology. The map now records the converted order
and preserves the requested structure order through MSV recovery.
Reusing the detached candidate fingerprint also removes a redundant
identity calculation. Movie retains its independent binding check.

Both decoders agreed for every column on the two HP35 sizes.
Chromium also checked canonical 1BNF sites, repeated chain labels,
absent and partial memberships, bonds in a selected chemical state,
time and box conversion, and Mol* atom order. Initial browser setup
needed an explicit harness export. The ns to ps check allows float64
roundoff against theoretical decimal values. Cross-format equality
remains exact.

Linux development checks passed for 188 distinct focused Python
cases, 14 JavaScript tests, five distinct Chromium suites, TypeScript
and the runtime build. All six HP35 openings matched C1 images
and cameras. Median draw times were 13.96 and 23.81 s. The cold
tab p95 was 1.58 s. The speed objectives and promotion remain
open for C4 and C5. No hosted run or installed-pair claim.

### Cancellable molecular opening (C3)

[Implementation and tests](https://git.uibcdf.org/MolI/molsysviewer/commit/62d099f528ac166645a8ad88cd01acf985468ce9).
[Studio](studio_interaction_contract.md#opening-a-system-or-session)
shares detached preparation with the new experimental
[`load_session_async`](../docs/content/user/export/session.md#opening-a-large-session-in-jupyter).
Existing callers and add-ons keep their synchronous entry points.
The API inventory caught the new function and now counts 808 of 808
with argument validation. Cancellation discards the pending result.
A native read may return later. Final scene validation and installation
run on the owner. Composition into a populated system and append stay
synchronous.

The [19 opening tests](../tests/test_async_opening.py) cover fresh and
reused views, selectors, absent time and box, progress, rejection,
overlapping requests and ordinary and typed delivery. Closing the widget
directly originally left a pending future after the connector discarded
its callbacks. The connector now owns cancellation from the start of
the read. Completion releases the prepared system without waiting for
cyclic garbage collection.

To repeat the [kernel control](../tests/_jupyter_async_opening.py), use
`MolI_dev@3.14` with the [C1 MolSysMT sources and Rust extension](performance/opening_baseline_20261226.md#reproduce-the-series)
in `$work/source` under an absolute task directory. The kernel uses
IPC and needs no display. From the MolSysViewer checkout run

```bash
export OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 NUMBA_NUM_THREADS=1 RAYON_NUM_THREADS=1
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$PWD:${work:?}/source"
python -B -m tests._jupyter_async_opening /fast_data_2/MolI/molsysviewer/local_data/qualification/pre-1.0
```

The child verifies its interpreter, module paths and digests and both
input hashes. At **104,856 and 314,568 atoms**, cancellation during the
H5MSM read preserved annotated pentalanine. A 22-atom replacement
during identity checking survived the older reader's completion.
Both HP35 files then recovered ten structures, source records and
Movie. This tests kernel behaviour independently of drawing.

**Linux development evidence.** 371 distinct focused pytest cases
passed, including the owner loop and Qt checks. Another 475 guide and
reporting checks passed. MolSysMT reported 11 attribute and box warnings
in the combined selection. Ten JavaScript
checks, TypeScript, the runtime build and four Chromium suites passed.
The Studio run outlasted the first 310 s process limit and completed
with a larger allowance. It cancelled both queued openings and checked
the eight session stages for the primary, popup and detached panel.

The [Qt guard](../tests/_qt_live_capture.py) used the
[visible Xorg setup](standalone_supported_environment.md#ixtlilton-visible-window-review)
with twm, WebGL2 and the RTX 2080 Ti. Bare Xorg could not minimize
the window. WebEngine also coalesced a cold drag into one sample.
The guard now waits for distinct trusted positions before release
and still requires an actual camera change. Studio restored the
recorded camera and frame on a new draw. Python reopened frame zero
on the Qt event loop. Four moving and four background controls passed.
Chromium reported its GBM fallback. No tracked child survived.
These are functional checks. See C4 for reuse and C5 for the speed and memory
decision. Human review, hosted CI and the final pair remain separate.

### Bounded topology reuse (C4)

[Source c93b5dfc](https://git.uibcdf.org/MolI/molsysviewer/commit/c93b5dfc3e96040c1803e037f088c2a213268560)
and [guards](../tests/test_topology_cache.py) cover detached payloads,
state selection, edits, supersession, eviction, movement and close.
Four JupyterLab launches each switched 30 times. Each cached run
needed two projections and 29 hits, with the same molecular packet per
protocol, camera and coordinates. One active canvas plus a provisional
replacement reached 603,656,490 WebGL bytes. No controller remained
after teardown. The [measurements](performance/topology_reuse_20261226.md)
also cover ten-structure HP35 sessions at both sizes. Reuse reduced
preparation time and increased first-use cost. All four p95 values
exceeded one second. Both experimental switches stay off.

### Opening and tab defaults (C5)

The [offline comparison](../devtools/benchmarks/opening_comparison.py)
and [negative controls](../tests/test_opening_comparison.py) guard
comparable inputs, camera, coordinates, selection, molecular hit,
PNG, cleanup and repeatability. The [decision and replay](performance/opening_decision_20261226.md)
cover the twelve C1 and C2 openings, six tab series and the separate
HP35 serializer trials. C2 reduced median draw times by 8.86% and
21.12% with higher maximum process-tree RSS. Both missed 30%.
All tab series met existing budgets and missed one second at p95.
Retain the two opt-in experiments and the existing defaults. This
closes the measurement and decision work. The performance goals remain open.

### Shared WebGL comparison (D1)

On December 26 the [#400](https://git.uibcdf.org/MolI/molsysviewer/issues/400)
native shape probe at `789ba7bc` reproduced on Chrome 159.0.8154.58,
SwiftShader, DPR 1. The auxiliary build verified all 763 native inputs
against installed Mol* 5.13.1. Both panes picked group 0 at 400 × 240
and 640 × 240. Replacing pentalanine frame 8 with dialanine frame 0
changed the right count from 62 to 22 and kept 62 on the left.
Camera x positions were 0, 4 and −4. The surviving left center pixel
was RGBA (234, 31, 31, 255). This reproduces the probe's geometry check.

The [browser test](../molsysviewer/js/tests/e2e/trajectory-comparison.e2e.ts)
passed with the [Python bridge](../molsysviewer/js/tests/e2e/studio-usability-bridge.py).
It already exercised linked rotation both ways, MSV recovery, popup cameras
and styles. The [TIM replay](../molsysviewer/js/tests/e2e/surface-replay.probe.ts)
checks a saved pose and mapped and unmatched reference picks. Review of
that test was by inspection. The maintained browser test now also checks
both directions of isolated rotation, exactly one click in each pane before
and after resize, fresh draws in the primary and a separate canvas after
closing the comparison, and a primary pick in the vacated right half.
One live `set_structure_comparison` call replaces frame 8 without reloading
the primary. The primary canvas, structure, frame and camera position
survive. Native hits on the new model are checked against the explicit map
using only events from each click.

The run used MolSysViewer runtime sources at `b31a29ca` and the [C1
MolSysMT archive and Rust bytes](performance/opening_baseline_20261226.md)
on Linux/Python 3.14.10. Source paths and hashes were checked in the
coordinate producer and three fixture processes. Generated version stamps
were identified separately. Both TypeScript checks and bridge Ruff passed.
No maintained check needs the temporary branch. Keep general layouts in
[#10](https://git.uibcdf.org/MolI/molsysviewer/issues/10).
[D1 landed in ff8259d5](https://git.uibcdf.org/MolI/molsysviewer/commit/ff8259d5fcc1d91c07f4e39ce2d8dee5270fafbe).
[Forgejo retirement](https://git.uibcdf.org/MolI/molsysviewer/issues/400#issuecomment-17156)
confirmed the remote ref was absent after checking the tip and open reviews.

### Comparing a tab in Studio (D2)

On December 26 [Studio → Viewport → Compare with…](../docs/content/user/viewer/studio.md#comparing-two-independent-systems)
passed in a real JupyterLab collection on Linux/Python 3.14.10. The
[panel actions](../molsysviewer/viewer/panel_actions/comparison_tabs.py)
check the initiating mount and membership, then recheck the choice after
copying. Tab numbers are one-based and structure indices are zero-based.
Each frozen copy keeps its title and tab number, source atom identity,
structure index and count, chemical state and payload SHA-256 under
`reference.observation`. The tab ID and transport credentials stay out of
that record. The initial reference uses ball-and-stick, independent
cameras and an empty correspondence. The source keeps its current frame.

The [Jupyter check](../tests/_jupyter_collection_comparison.py) used a
one-structure primary, an empty tab and two identically titled peers.
The first native pick attempt after closing the source found no exposed
atom. The active controller and camera target were correct, but floating
Studio covered all 62 projected centers at 1008 × 480. The initiating
Viewport now folds after a successful copy if it covers the right center.
The [browser control](../tests/_jupyter_viewer_collection.mjs) kept docked
Studio open, rejected a stale choice, preserved the previous comparison
and selected pentalanine structure 8 while the source stayed at 5.
After both sources closed, clicking the right pane with the primary
mouse button reported one atom and zero pairs. Cleanup tracked 17 processes
with zero survivors.

Repeat with `MOLSYSVIEWER_JUPYTER_TEST=1 python -B -m pytest --receptor=llm tests/test_tab_comparison.py::test_compare_tabs_in_jupyterlab`.
The kernel loaded 1,954 verified modules from the two projects and
the MolSysMT add-on, using the D1 scientific inputs. The widget runtime
digest was `da736d25b48b0968e3bd5e4e86590099b83e45e0a048c46fa905d60fb810c569`
with the existing development stamp `0.26.0+300.gd46fdabf`. The
[tab controls](../tests/test_tab_comparison.py), chemical projection,
session, collection, protocol and public inventory checks passed 73
cases outside Jupyter. Seven Jupyter cases were deselected there. The
new profile passed separately. Scope is the active notebook collection.
Standalone Qt currently owns one view per window. D3 owns correspondence
controls. D4 owns project and export coverage.

### Explicit correspondence (D3)

On December 26 the [D2 snapshot](https://git.uibcdf.org/MolI/molsysviewer/commit/6cbbffab2c5c8cd2faa77a49f4f067d5a012713c)
gained [Edit reference](../docs/content/user/viewer/studio.md#comparing-two-independent-systems).
The new growing method [update_structure_comparison](../docs/content/developer/public_api.md#editing-a-structure-comparison)
preserves unspecified settings. Existing clients and saved documents
need no change. The two new inventory routes expose one digested method.
The [protocol](../docs/content/developer/protocol_and_payloads.md#editing-the-comparison-reference)
keeps the reuse hint local to live updates.

| Control | Observed outcome |
| --- | --- |
| [Python](../tests/test_tab_comparison.py) | Linking all 1,441 pairs kept the 181L shift of (10, −20, 5) Å. Only an explicit MolSysMT least-RMSD fit returned the copy to the original coordinates. An ambiguous, out-of-range or stale edit preserved the last accepted map and camera. The bundled TcTIM demo key is `1TCD`. |
| [JupyterLab](../tests/_jupyter_collection_comparison.py) | The [browser](../tests/_jupyter_viewer_collection.mjs) rejected a malformed row and a repeated right atom, then accepted all 1,441 pairs. Switching the primary from cartoon to line preserved the spacefill reference. A camera mode change discarded a draft. Removing links after closure of the source reused the same native representation. All 18 tracked processes exited. |
| [Chromium](../molsysviewer/js/tests/e2e/trajectory-comparison.e2e.ts) | The [fixture](../molsysviewer/js/tests/e2e/studio-usability-bridge.py) extracted TcTIM chain B and placed odd positions before even ones. All 1,912 coordinate triples matched their dimer partners. Mol* reordered 1,904 rows. The final clicks linked right 14 to left 1935, cleared the reference mark on unmatched left 62, and linked left 1932 to right 969. The test decodes the selected marker back to its source atom. Visible targets can vary. |

Linux/Python 3.14.10 used the [D1 scientific inputs](#shared-webgl-comparison-d1),
Chrome 159.0.8154.58 with SwiftShader and installed Mol* 5.13.1. The
runtime SHA-256 was `064b7a7da0e777d335a1fdde08907eb5d1f3cad53780478eb63e5cad0053ae42`.
The editable stamp stayed at `0.26.0+300.gd46fdabf`. Paths and digests
were checked for 1,997 modules in the kernel, 1,998 in the main browser
fixture and 1,951 and 1,948 in the two popup fixtures. The focused
Python selection passed 140 cases with seven Jupyter cases deselected.
The comparison notebook passed separately. Both TypeScript checks and
the full trajectory-comparison browser scenario passed.

Repeat the D2 notebook command and the D1 browser scenario. Use
`node tests/e2e/trajectory-comparison.e2e.js --chain-only` from
`molsysviewer/js` after rebuilding the harness and test bundle to
isolate the TcTIM control. The broader [#10](https://git.uibcdf.org/MolI/molsysviewer/issues/10)
remains open.

### Comparison recovery and export (D4)

On December 27 the [Studio workflow](../docs/content/user/viewer/studio.md#keeping-and-sharing-a-comparison)
passed on the development sources following [D3](https://git.uibcdf.org/MolI/molsysviewer/commit/05b212b3c1fb6e1623a05190a3f149d422f5a638).
MSV and MSVP keep their formats. [HTML](../docs/content/developer/protocol_and_payloads.md#editing-the-comparison-reference)
now replays the complete frozen comparison. Use the matching runtime for
shared exports. Standalone files carry their own runtime. Single-view
PNG and Movie exports reject a comparison before writing. [F3](#f-properties-and-publication-figures)
owns paired publication figures.

| Control | First failure and verified result |
| --- | --- |
| [Primary edits](../tests/test_comparison_recovery.py) | Extracting `[4, 2, 3]` initially selected 0 for atom 4. The extracted coordinates put it at 2. Selections and pairs follow native source order. An explicit edit map now retains surviving pairs through MSV recovery. Unlinked atoms stay unlinked. A changed axis with no correspondence retires the reference. |
| [Project](../tests/test_viewer_project.py) | Reopening and resaving without the optional provider preserved both poses, pairs, coordinates and the provider bytes. Motion of only the right camera counts as a camera change. |
| [Offline Chromium](../devtools/e2e/open_exported_page.mjs) | The static projection initially omitted the comparison. After replay, a pose without clipping fields produced no hit with a 0.01 Å clip radius. The reference now uses committed geometry for missing bounds. With the MSV removed, the file drew both poses, exposed all 22 reversed pairs, accepted a mapped click, withheld editing controls and refused PNG. |
| [JupyterLab](../tests/_jupyter_collection_comparison.py) | After closing the translated source, the live save captured two distinct poses. A later unlink left the saved 1,441 pairs intact. The [recovered controller](../tests/_jupyter_viewer_collection.mjs) matched both poses and sent the selection to the reopened Python member. Python's reply initially changed Right to Left in the label. An unchanged projection now preserves the side of the pick. Cleanup released all 17 tracked processes. |
| [Qt 6.11.2](../tests/_qt_comparison.py) | A fresh native window on Ixtlilton loaded the reversed dialanine MSV. On xcb with the RTX 2080 Ti, a Qt mouse click on right 16 selected left 5. Both cameras and the 22 pairs matched. The project close and late PNG controls passed. The delegated display was released. |
| [Browser scenario](../molsysviewer/js/tests/e2e/trajectory-comparison.e2e.ts) | After Studio folds, wait for the DOM and both native viewports to agree before choosing a hit. The independent MSV pick, popup cameras, resize and all 1,912 TcTIM correspondences passed. |

Linux/Python 3.14.10 used the [D1 scientific inputs](#shared-webgl-comparison-d1)
and installed Mol* 5.13.1. For clipping, compare the installed camera
and Canvas3D with upstream tag `v5.13.1`. The local upstream checkout
was on `master` at `3e4c9b428bbad63f6719e007d5468bd69260eebf`.
Runtime SHA-256 was `0ae671244c9ed93959a3a8db175c4ae67e0943dc357d0372f99d7e4e3519ea64`.
The editable stamp remained `0.26.0+300.gd46fdabf`. Paths and file
digests matched for 1,997 modules in the comparison kernel, 1,976
in the native comparison and 1,998 in the main browser fixture.

Across focused runs, 522 distinct functional pytest cases passed after
resolving the failed and skipped cases. Another 480 passed for the Studio
example, API documentation, links and project reporting.
The legacy [Movie tests](../tests/test_movie.py)
first failed on a missing `_project_edited` in their test double. They
now exercise actual views. Six codec checks used the [verified temporary
encoder](development_data.md#december-25-collection-source-checks).
The absence check used a separate Python search path without imageio.
The live PNG notebook also passed 30 recovery cycles. TypeScript,
the runtime build and 80 focused JavaScript tests passed. Repeat the
D2 notebook and D1 browser scenario, plus the following focused controls.
Run the Qt control on a reserved accelerated display.

```bash
python -B -m pytest --receptor=llm tests/test_comparison_recovery.py \
    tests/test_viewer_project.py tests/test_session_bundle.py \
    tests/test_exported_page_opens_from_disk.py::test_reopened_comparison_draws_both_cameras_and_picks_offline
MOLSYSVIEWER_QT_GPU_TEST=1 python -B -m pytest --receptor=llm \
    tests/test_qt_presentations.py::test_reopen_comparison_with_a_live_native_canvas
```

The [human check](pre_1_0_human_review.md#reviewing-atom-correspondence),
hosted CI and release qualification remain separate.

### Copying Studio operations to Python (E1)

The [inventory](pending_proposals/post_1.0/studio_copy_python.md) lists
the scope of each action. The [Studio guide](../docs/content/user/viewer/studio.md#copying-selections-measurements-and-the-camera)
uses a live Python session and a destination with matching atom order.
Projects retain scene data. The Python owner constructs a typed call
with literal arguments when copying. No new public method, package
minimum or state format is required.

| Check | Observation on December 27 |
| --- | --- |
| [Selection and color](../tests/test_studio_python_copy.py) | Replayed the saved atoms `[4, 0]` independently of the active set `[7, 1, 3]`. Canvas picks kept group identity and dropped local loci. Uniform and varied RGB layers excluded overlying regions. Merging a fragment without a view now preserves the destination picking level. |
| [Measurements](../tests/test_studio_python_copy.py) | Recomputed distances, angles and dihedrals on pentalanine frames `[0, 8, 3]`. Preserved hidden objects, layers and endpoint policies. With the old atom policy recovery, changing the preferred protein atom from C to CA replaced atom 4 by 8. The saved endpoint now survives reopening and copying. |
| [Camera](../tests/test_studio_live_capture.py) | Only the originating canvas could supply the pose. A different canvas's reply and stale telemetry could not replace it. An intervening scene edit failed the request. A comparison requires both cameras and is outside this single-camera action. |
| [Negative controls](../tests/test_studio_python_copy.py) | In an isolated copy, removing six protections produced eight failures, including the endpoint substitution and a picking level reset from chain to group. All 14 new tests passed with the protections in place. An unknown call target failed, injected project fields were ignored and quoted tags remained data. |

Repeat from the repository root with the [D1 scientific inputs](#shared-webgl-comparison-d1).

```bash
python -B -m pytest --receptor=llm tests/test_studio_python_copy.py \
    tests/test_studio_live_capture.py tests/test_panel_action_dispatch.py
cd molsysviewer/js
npm run build:runtime
npm run build:harness
npm run build:e2e:all
node tests/e2e/studio-usability.e2e.js --copy-only
node tests/e2e/e2e-runner.js --lane=core --suites=studio-usability,studio-live-capture
```

The direct `--copy-only` option isolates the clipboard and selected-text
checks. It leaves the two registered core entries unchanged. The first
development wrappers stopped at 210 s while opening shape coordinates
and 300 s during a popup restore. Both retired their profiles. Repeat
each entry separately with the registered 360 s and 600 s limits on
CPUs 8–15. Keep Chrome inside the test service by disabling the session
bus for that service. The [live entry](../molsysviewer/js/tests/e2e/studio-live-capture-scenarios.ts)
passed in a 463 s service. The detached panel received its own result
and the capture came from the originating popup. The [layout entry](../molsysviewer/js/tests/e2e/studio-usability.e2e.ts)
passed in a 241 s service, including clipboard access, selected text,
PNG and HTML downloads and native labels. Paths and SHA-256 digests
matched the frozen inputs for 1,963 imported modules in the live
Python bridge and 1,959 and 1,949 in the two layout bridges.

Linux/Python 3.14.10 used the [D1 scientific inputs](#shared-webgl-comparison-d1),
Chrome 159.0.8154.58 with SwiftShader and installed Mol* 5.13.1.
The configured runtime SHA-256 was
`211276ad97b1b6a37089ebfb49c546db0b4d91e3ffcb4444d30ba01bbfd153fe`.
The editable stamp was `0.26.0+300.gd46fdabf` and installation metadata
reported `0.26.0+284.g0dd6fac9`. Use source and module identities for
this development check. The two TypeScript checks, 177 focused JavaScript
tests, 395 distinct functional pytest cases and 480 documentation and
reporting cases passed. The full suites, hosted CI, human review and
installed release checks remain open.

### Replaying Studio operations against a declared input (E2)

On December 27 the [four Studio workflows](../docs/content/user/viewer/studio.md#replaying-comparisons-interaction-filters-figures-and-movie)
used the [same molecular check](../molsysviewer/viewer/panel_actions/_replay.py).
The original figure test copied from three structures to the full
pentalanine trajectory and checked the camera and figure only. It now
replays the declared subset. The source binding checks ordered atoms,
coordinates, time and box. Compare atom and structure runs and the
projected chemical state separately. File locations and random source
IDs can differ between loads. Software versions and the bundle digest
remain available for inspection. There is no new public API or file format.

| Check | Observed result |
| --- | --- |
| [Fresh Python process](../tests/test_studio_replay.py) | Five independent loads of pentalanine structures `[0, 8, 3]` reproduced a comparison, figure, interaction set and both Movie formats. The frozen dialanine retained pairs `[[4, 0], [0, 3]]`, two different cameras and a quoted title with a newline. A Python string inside the observation remained literal. |
| [Interaction filter](../tests/test_studio_replay.py) | The stored name alone was insufficient. A 0.3 nm analysis failed the 0.4 nm signature check before set creation. Matching observations recovered the hidden set, RGB style, selected atoms and structures `[2, 0]`. |
| [Figure](../tests/test_181l_print.py) | The current fragment retained the archived 181L figure commands after the input check and frame selection. Applying the current Whole and Export fragments to a separate source session reproduced the saved state. The shared print inputs passed their four manifests. |
| [Movie](../tests/test_studio_replay.py) | The destination supplied the baseline scene and local load records. Compared v2 evaluations at 0, 499, 500 and 1,000 ms, including the structure change and interpolated camera. An occupied timeline, conflicting baseline and untracked environment edit preserved previous work. Legacy visibility requires explicit target review. |
| [Negative controls](../tests/test_chemical_state_projection.py) | All 15 rejection cases failed in an isolated copy with protections removed. The intact checks also distinguished changed source maps with identical coordinates and changed chemistry with identical molecular binding. |
| [Real widget](../molsysviewer/js/tests/e2e/studio-replay-scenarios.ts) | Chromium returned selected Python text in all four panels without clipboard access. The [protocol tests](../tests/test_studio_live_capture.py) checked a foreign canvas, stale reference revision and a confirmed primary frame different from passive telemetry. |
| [JupyterLab](../tests/_jupyter_viewer_collection.mjs) | After the translated tab closed, the clipboard retained its frozen source maps, independent camera and 1,441 pairs. The project reopened with both camera poses and a linked pick. A repeat initially timed out waiting for visible `SAVED` text. No kernel verdict was retained for that attempt. The assertion cells now run by cell index and check the execution count, Python errors and stdout on that same model. |

On Linux/Python 3.14.10, the final focused selection passed 219 cases,
the JupyterLab case and 480 documentation and reporting checks. Two
consecutive independent kernels passed in 73 seconds each. Both runs
retired all 18 tracked processes. Both TypeScript checks, the runtime
build and 188 focused JavaScript tests passed. Paths and file digests matched
1,960 modules in the independent replay process, 1,962 in the live
widget bridge and 1,998 in the Jupyter kernel. The editable MolSysViewer
stamp was `0.26.0+300.gd46fdabf`, its installation metadata reported
`0.26.0+284.g0dd6fac9` and the frozen MolSysMT archive reported
`0+unknown`. Use the source inputs below for this development check.
The configured runtime with Mol* 5.13.1 had SHA-256
`22c7c3450ccf1a972c073e6c8a01f59d36b78f15e51a6dd62f489a1145ecfe9d`.
Full suites, hosted CI, human review and installed qualification remain open.

Repeat the focused checks with the [D1 scientific inputs](#shared-webgl-comparison-d1)
and [verified 181L print data](development_data.md#december-18-181l-studio-style).

```bash
python -B -m pytest --receptor=llm tests/test_studio_replay.py \
    tests/test_studio_live_capture.py tests/test_chemical_state_projection.py
MOLSYSVIEWER_RENDERING_DATA=/fast_data_2/MolI/molsysviewer/local_data \
    python -B -m pytest --receptor=llm \
    tests/test_181l_print.py::test_studio_style_session_and_both_python_fragments_recover_the_same_181l_print
(cd molsysviewer/js && npm run build:runtime && npm run build:e2e:all \
    && node tests/e2e/studio-usability.e2e.js --replay-only)
MOLSYSVIEWER_JUPYTER_TEST=1 python -B -m pytest --receptor=llm \
    tests/test_tab_comparison.py::test_compare_tabs_in_jupyterlab
```

### Linking contact observations in Studio (E3)

On December 27 the [first test](../tests/test_interaction_contacts.py)
raised `KeyError: 'table'` on the response for the TcTIM map. The map
had pair totals but no individual rows. [Studio](../docs/content/user/overlays/interactions.md#following-one-contact)
now joins the current filtered structure to MolSysMT's sparse residue
pairs by relation index. Its [table](../molsysviewer/_private/interaction_contacts.py)
retains the provider's occurrence ID and original query offset. Sorting
precedes pagination. A visible row number never identifies a contact.
The named analysis, its revision, the filter revision, system generation
and local frame must still agree before acting. The public Python API and
saved analysis format are unchanged.

| Check | Observed result |
| --- | --- |
| [Saved TcTIM](../tests/test_interaction_contacts.py) | On real molecular axes with synthetic contacts, two families gave 16 observations over 14 pairs in the first structure. Filtering to ionic contacts kept the original ID while its query offset changed to zero. The next structure had a different ID. The unmeasured distance sorted last. |
| [Chromium and Mol*](../molsysviewer/js/tests/e2e/interactions-subpanel-scenarios.ts) | The production context action on a rendered mesh group found the 0.31 nm occurrence on the second table and matrix pages. Sorting both ways kept it selected. Choosing 0.30 nm highlighted its own ID, kept the pair and selected the participating atoms. The chart showed counts of three and one. Moving to the ionic observation changed the actual canvas selection. |
| [Coverage](../tests/test_interactions_scene.py) | The weighted map and table excluded two thirds at a minimum of 66.67% and included exactly 6,667/10,000. The reopened pentalanine timeline covered repeated source indices, distinct occurrence IDs, evaluated zeros, unevaluated structures and excluded samples. |
| [Invalidation](../molsysviewer/js/tests/unit/group-panel.test.ts) | Removing the guards in isolated copies failed eight Python cases and one JavaScript case. The latter sent two additional requests after receiving a different analysis name and a reply from a replaced system. |

The table is live and scoped to one loaded structure. Playback retires
the previous rows. Refresh them on demand. Above 50,000 catalogue
relations, outside the frame materialization budget or above 512 KiB
of table details, the map remains available and Studio explains the
table limit. The browser test starts from a rendered mesh group and
exercises the menu with Playwright. Physical pointing and appearance
remain part of human review.

Linux/Python 3.14.10 used the [C1 MolSysMT source and native module](performance/opening_baseline_20261226.md).
The Python selection passed 230 functional and 481 documentation and
reporting tests. The runtime build, both TypeScript checks, 177 focused
JavaScript tests and the interaction lifecycle in Chromium with SwiftShader
passed. Paths and hashes matched 2,100 modules in functional pytest,
2,026 in the browser fixture process and 1,983 in the independent
interaction guide process. The widget
reported runtime SHA-256
`7d140f899aff1745aa1d774363f26c1c959644663be0d0f6bb7db8fe121c8230`.
The editable and metadata stamps still differ as in E2. This is source
evidence. The full suites, hosted CI and installed pair remain open.

Repeat the central checks with the same source inputs.

```bash
python -B -m pytest --receptor=llm tests/test_interaction_contacts.py tests/test_interactions_scene.py
(cd molsysviewer/js && npm run build:runtime && npm run build:e2e:all \
    && node tests/e2e/interactions-subpanel.e2e.js --contact-persistence)
```

### Comparing stored interfaces (E4)

On December 27 the [first TcTIM comparison](../tests/test_interface_comparison.py)
raised `AttributeError` on `view.interactions.compare_interfaces`.
The [public inventory](../devtools/public_api_contract_baseline.json)
now includes this single experimental addition. [The implementation](../molsysviewer/_private/interface_comparison.py)
uses the two saved filters and a declared one-to-one mapping of loaded
group indices. MolSysMT supplies the sparse presence reduction and the
occurrence pages. MolSysViewer keeps interchain pairs observed on either
side. The difference is reference minus primary. No alignment, matching
by residue number or frame pairing takes place.

| Check | Result |
| --- | --- |
| [Synthetic TcTIM observations](../devtools/benchmarks/tctim_interface_fixture.py) | Three parallel observations in one sampled structure and zero in another gave 1/2. Weights of 2 and 1 gave 2/3. The unevaluated and excluded structures contributed neither 50 nor 100. The report matched after reopening with the calculation catalogue and hydrophobic detector disabled. CSV and JSON retained source frames 4, 9, 18 and 25, occurrence IDs, filters and nm distances. |
| [Measured TcTIM geometry](../docs/content/user/cookbook/tctim_interface_figure.py) | An independent distance check confirmed 103 interchain Cα contacts among 68 groups within 8 Å on 1TCD. Reopening without the distance calculator recovered every pair and measurement. The hydrophobic detector required a declaration of complete connectivity which this input lacked. The geometric calculation makes no chemical assignment. |
| [Python and Studio](../docs/content/user/overlays/interactions.md#comparing-two-interfaces) | A partial map left both unmatched sides explicit. A mapped absence had zero numerator. Zero evaluated weight left the fraction undefined. Tests covered a reordered structure axis, 203 parallel observations across a page boundary, quoted CSV metadata, empty coverage, an obsolete set, output limits and rollback on a failed second write. |
| [Browser](../molsysviewer/js/tests/e2e/interactions-subpanel-scenarios.ts) | Chromium reopened the saved fixture, rejected duplicate indices and displayed 50%, 66.67% and +16.67 percentage points. Both downloads matched the original response byte for byte. Switching reference discarded its map and weights. Replaying the earlier response did not restore its downloads. |
| [Live JupyterLab](../tests/test_tab_comparison.py) | The kernel reopened both MSVs with calculation disabled. Changing the peer filter invalidated its token. A new choice yielded 50% versus 0% and −50 percentage points. The downloaded JSON matched the Python report including the peer's source frames 14, 19, 28 and 35. The peer never needed a widget. Cleanup left no survivors among 18 processes. |

Two test setup errors preceded that live result. In a fresh kernel the
fixture hid MolSysMT's lazy module before disabling its detector. The
runner now checks the actual cell outcome. It then tried to click the
hidden close control on a floating panel. It now opens Studio through
the notebook's visible controls. The [kernel fixture](../tests/_jupyter_collection_interfaces.py)
checks its actual module origins and hashes before and after the comparison.
The existing tab comparison also passed with the shared cell runner,
including 1,441 mapped atoms, two recovered cameras and a reference pick.
Removing safeguards in isolated copies failed seven Python cases and
one JavaScript case, including the excluded frame, a lost occurrence at
the page boundary, duplicate group indices and the changed peer filter.

The [limits](../docs/content/developer/public_api.md) apply before writing
and the browser receives a maximum of 4 MiB across the two files. A
reference can carry a different search scope. Absence describes the
filtered observations on that side. Retain the JSON for the complete
mapping and scope. The broader designs in [#9](https://git.uibcdf.org/MolI/molsysviewer/issues/9)
and [#17](https://git.uibcdf.org/MolI/molsysviewer/issues/17) remain open.

The [C1 MolSysMT source and native module](performance/opening_baseline_20261226.md)
on Linux/Python 3.14.10 passed 274 functional checks and 481 documentation
and reporting checks. The additional harness selection passed 49 tests and
skipped its independent opt-in work-file and Cycles profiles. The runtime
build, both TypeScript checks, 178 JavaScript tests and the interaction
lifecycle under Chromium with SwiftShader passed. Verified origins and
hashes covered 2,194 modules in functional pytest, 2,031 in the browser
fixture process, 2,032 in the independent interaction guide and 1,797
in the successful Jupyter kernel. The widget reported SHA-256
`98dde7a3bf23f0bdf4b3fc802dfe7b245efeaf5811829db76d08d95d7c407b4d`.
Editable and distribution metadata still differ as in E2. This is source
validation. Hosted CI, full suites, human review and the installed pair
remain separate.

Repeat with the same sources and a matching runtime.

```bash
python -B -m pytest --receptor=llm tests/test_interface_comparison.py
(cd molsysviewer/js && npm run build:runtime && npm run build:e2e:all \
    && node tests/e2e/interactions-subpanel.e2e.js --compare-interfaces)
MOLSYSVIEWER_JUPYTER_TEST=1 python -B -m pytest --receptor=llm \
    tests/test_tab_comparison.py::test_compare_interfaces_in_jupyterlab
```

### Mapped scalar properties (F1)

On December 27 the [initial dialanine control](../tests/test_scalar_properties.py)
raised `AttributeError` for `Whole.set_color_by_property`. The ordinary
colour routes retained RGB alone. The new experimental method and
read-only `color_property` on Whole and static regions are the four
additions to the public inventory. [Whole](../docs/content/user/scene_management/whole.md#map-a-scalar-property)
and [region](../docs/content/user/scene_management/regions.md#map-values-within-a-static-region)
examples use supplied data. Providers keep scientific calculation.
Existing add-ons, RGB controls and the renderer use their current
interfaces. Older readers may discard the optional property on resave.
The new route requires PyUnitWizard with `QuantityRecord`. This source
exercise selects no distribution minimum.

| Control | Observation |
| --- | --- |
| [Unit policy](units_and_quantities.md#scalar-colors-and-attribute-ranges) | A three-residue series in nm with bounds in Å retained its zero, missing row, palette and exact RGB after MSV recovery under a different standard unit. Real MolSysMT RMSF for pentalanine structures 0, 8 and 3 gave matching, distinct colours in nm and Å. The first trial clipped all four values with a fixed 0.2 nm ceiling. The guard now uses the measured extent for both units. |
| [Ownership](scene_contracts.md#b6-layer-lifecycle) | A region named `whole` retained independent data through Copy Python and a two-tab MSVP. The public `duplicate()` call initially rejected its default representation. The digester now accepts that call. A partial colour edit retires only the touched record. |
| [Correspondence](../molsysviewer/_scalar_property.py) | Extraction, removal, atom permutation and merge retained original row indices and bounds. A changed axis without a map retired the layer. Ambiguous identities, a split group, collisions and inconsistent scalar records were rejected before scene replacement. |
| [Merge](../molsysviewer/tools/basic/merge.py) | A region-only rebuild could omit the empty Whole layer. Combining it with a mapped Whole raised `KeyError` for `whole`. Treating that absence as empty preserved the two identically tagged region scales, their offset atoms and the Whole series. |
| Guard sensitivity | Removing five protections in an isolated source copy failed seven cases covering repeated indices, units, membership, RGB agreement and stale metadata. |

The [argument inventory](../devtools/public_api_inventory_baseline.json)
first reported 813 public callables against 810 expected and 502
digesters against 498. The difference covers E4's `compare_interfaces`
and its three new digesters, plus F1's two methods and `missing_color`.
All 813 callables have argument validation with zero exemptions and
zero missing digesters.

Linux and Python 3.14.10 passed 409 focused functional checks, including
40 dedicated cases, and 482 documentation and reporting checks. There
were 26 warnings in the functional run and no omissions. Both runs
completed all three pytest phases for every case. Imported paths and
hashes covered 2,138 modules in the functional process and 2,082 in
the documentation process. Ruff and the generated indexes passed.
There was no TypeScript change or new browser evidence. Hosted CI,
full suites and the installed 1.0 pair remain separate.

Repeat the focused tests with the [C1 MolSysMT inputs](performance/opening_baseline_20261226.md)
and PyUnitWizard source `e26492d6eace02d64307b99e214d533be41fffe6`.
The editable PyUnitWizard version string still reported
`0.29.5+5.g4b68ca4`. Use verified source paths and hashes when comparing runs.

```bash
python -B -m pytest --receptor=llm tests/test_scalar_properties.py tests/test_scalar_color_units.py
```

### Scalar scales in Studio (F2)

On December 27, [#408](archive/mapped_scalar_properties.md) received
the [Studio legend](../molsysviewer/js/src/ui/panels/scalar-legend.ts).
The first three Python probes found no scale in either summary.
[Whole and Regions](../molsysviewer/viewer/regions.py) now project the
recorded unit and bounds, source, colour key and missing counts. Keep
the [owner and recovery rules](scene_contracts.md#b6-layer-lifecycle).
No additional public Python method or scientific calculation is needed.

| Control | Observation |
| --- | --- |
| [Live JupyterLab](../tests/_jupyter_scalar_properties.mjs) | On pentalanine, Enter rejected reversed limits and then applied 0–200 to supplied pLDDT. Atom 0 changed from yellow to teal. Measured zero and missing retained separate RGBs. The source containing markup remained text. |
| Units | MolSysMT RMSF on source structures 0, 8, 3 gave three distinct, matching colours for 0–0.6 nm and 0–6 Å. The first trial with 0.4 nm clipped two values. A supplied group energy example resolved bounds of ±1 kcal/mol in kJ/mol and preserved its missing row and measured zero after rescaling. A fully missing fixed scale disclosed the absence of measurements. |
| [Recovery](../tests/test_scalar_properties.py) | After selection and an edit from 62 to 61 atoms the notebook reopened MSV on the same widget. Wait for the replacement native structure, since Python can finish before the canvas loads. Both legends, the records and sampled texture agreed. Headless MSV and MSVP restored both owners, including a region named `whole`. The live IDs changed. |
| [Mol* colour texture](../molsysviewer/js/tests/e2e/scene-contracts.e2e.ts) | The old map returned the updated colour but the texture stayed at RGB (6, 38, 63). A second controller in the same page overwrote the first map and clearing it removed both. A plugin-local provider and explicit colour revision now keep RGB (255, 221, 86) through both operations. |
| Guard sensitivity | In isolated copies, bypassing stale IDs, range validation and layer precedence failed four Python tests. Accepting reversed bounds failed the [JavaScript summary test](../molsysviewer/js/tests/unit/state-handler.test.ts). |

The installed npm input was Mol* 5.13.1. The upstream reference
`master` at `3e4c9b428bbad63f6719e007d5468bd69260eebf` was separate.
Both the installed code and tag `v5.13.1` at `a4e9cc79415213263090ee47bf380d2a33e0118e`
compare theme properties in `ColorTheme.areEqual`.

Linux with Python 3.14.10 passed 287 focused tests, a separate
five-case live notebook test and 481 reporting and documentation checks.
All 769 finished setup, call and teardown with no skips. The functional
run reported two warnings for an unregistered native option and overlapping
regions. With the F1 scientific inputs, path and hash checks covered
2,031 modules in the real kernel and 2,122 in the functional process.
TypeScript and 88 selected JavaScript tests passed. Browser checks in Chrome 159
used WebGL2 with SwiftShader. The runtime SHA-256 was
`28fe3b4a81f251437bea97a702e0e0f9fb343e0848ae6ae18df433898bedca1a`.
These checks cover source behaviour. Human review, hosted CI, full
suites and installed release qualification remain separate.

Repeat the affected paths from the repository root.

```bash
python -B -m pytest --receptor=llm tests/test_scalar_properties.py tests/test_panel_action_dispatch.py
(
    cd molsysviewer/js
    npm run build:runtime
    npx --no-install tsc --noEmit
    npm run build:harness
    npm run build:e2e:all
    for test in scene-contracts source-atom-indices group-panel-interaction region-subpanel hierarchy-interaction
    do
        node "tests/e2e/$test.e2e.js" || exit 1
    done
)
MOLSYSVIEWER_JUPYTER_TEST=1 python -B -m pytest --receptor=llm \
    tests/test_jupyter_live_capture.py::test_live_scalar_scales_and_recovery
```

### Named publication panels (F3)

On December 27, [f28e4488](https://git.uibcdf.org/MolI/molsysviewer/commit/f28e4488928c08a5723e8334477df39e2efea6e2)
added [`PublicationSpec.compose_views`](../molsysviewer/figures.py) after
the first named-source test raised `AttributeError`. Select two or four
distinct titles in an offline project. Each source gets its own temporary
MSV before the first render. The first successful native backend owns the
remaining panels. Keep the original project to edit or reproduce the scene.
The proof raster includes the labels even in the SVG and PDF containers.

| [Controls](../tests/test_publication_panels.py) | Observation |
| --- | --- |
| Scale and frame | The transparent pair used pentalanine structures 0, 8, 3 at local index 2 and dialanine at 0. Projecting all atoms in Å onto the measured alpha mask distinguished frame 3 from 0. Both scenes used the same Å per pixel. No atom touched the frame border. |
| Cameras and layout | A reopened project produced a white vertical pair with two independent keys, including a constant field. Four saved cameras on dark paper yielded four different native pixel hashes. The single pLDDT key counted three missing rows of twelve. The counts refer to the supplied examples. |
| Colour and contrast | Compare the complete palette, bounds, unit, element, name and missing colour. A difference in entry 1 of 513 prevented sharing. The dark proof exposed low contrast with the first palette. The report now lists assigned RGBs below 3 to 1 on the two reference backgrounds before lighting. Only the test input opted into a brighter palette. |
| Interrupted work | Replacing B after freezing both sessions aborted the batch and retired temporary files. Project validation alone allowed playback to start at the same frame. The plate now also checks playback and the cached camera before returning. Removing five guards in an isolated copy failed six cases. Removing the playback check separately failed the seventh. |
| Compatibility | Added the already importable `PublicationSpec` to the public inventory. Existing `compose` calls retain their input types and proof schema. The optional digestion bypass and named composition are additive. All 815 reachable callables are digested with 511 digesters. No add-on or dependency minimum changed. |

The [example](../docs/content/user/cookbook/figure_export_workbench.md#comparing-named-views-at-print-size)
gave 2102 × 1122 px at 300 ppi. All three [saved PNGs](development_data.md#december-27-named-publication-panels)
matched byte for byte before and after the playback guard. The camera
calculation follows the installed Mol* 5.13.1 and upstream
`v5.13.1` at `a4e9cc79`. The local upstream checkout was on `master`
at `3e4c9b42`. The runtime stayed unchanged.

Linux Python 3.14 passed 16 proof and Qt controls and 191 focused
regressions. Three separately selected live GPU, Jupyter and cross-run
controls remained outside this run. F4 and F5 below complete the [figure proposal](archive/publication_panels.md).

### Portable publication figures (F4 and F5)

The [public example](../docs/content/user/cookbook/figure_export_workbench.md#comparing-named-views-at-print-size)
uses the native path by default. `review_views` reports content limits
before any Blender lookup. `compose_views` publishes a new ZIP only
after the final render, source checks and verification of the staged
MSVs. It preserves source maps and clears loader references in those
copies. `replay_views` reconstructs from local, verified members and
selects the original capture backend. The [receipts](development_data.md#december-27-portable-publication-figures)
identify the code revision, runtime and measured backends.

| [Regression tests](../tests/test_publication_replay.py) | Observed result on December 27 |
| --- | --- |
| Recovery | Moved each ZIP to another directory. A fresh Python process reproduced both PNGs byte for byte with native Qt, then both with Qt and Blender 4.5.17 Cycles CPU. All 12 molecular raster hashes matched their own producers. |
| Comparison | Pentalanine at local frame 2 mapped to structure 3 of the original trajectory. Both engines passed the atom projection check at the chosen frame, rejected frame 0 as a match and kept dialanine on the same orthographic scale. The two silhouette intersections over union at alpha 128 were 0.94183 and 0.93569. |
| Property plate | The four orientations included a saved perspective and three orthographic cameras. Titles, atom maps, RGB assignments, scalar bounds, missing counts, key and header pixels agreed across engines. The central group was green in A and pink in B–D. Mask overlap ranged from 0.96143 to 0.96686. These are small peptide fixtures at four samples per pixel. |
| Failure | A renamed original, substituted earlier MSV, concurrent destination and an empty cut through the last Cycles panel all stopped publication. Six tests failed after removing the content, member, digest and camera checks in a separate copy. |
| Viewport | The first empty-cut test stopped before Blender because the interactive minimum made a 175 px viewport 300 px high. The detached geometry host now honours the print dimensions. The same test reached Blender and rejected the empty second panel. [Playwright](../tests/test_headless_export_resources.py) captured a 160 × 120 mesh from a read-only package. |
| API | Two additions and one compatible keyword extension. All 817 callables have digestion and all 512 argument names have owners. No add-on migration, new mandatory provider or dependency floor. |

The headless host reuses the structural capture and glTF conversion
from Mol*. Only detached print requests can opt into orthographic
geometry. The existing perspective, selection and section
[Blender receiving case](../tests/test_frozen_blender_scene.py) passed.
These controls leave human review, hosted CI and qualification of
installed release artifacts separate.

### MolSysMT tools discovery (G2)

The [integration test](../tests/integration/test_molsysmt_view_contract.py)
checks the previous declaration, successful rediscovery, both import
orders and the 181L selection and session. [Discovery tests](../tests/test_addons.py)
distinguish an absent optional package from an installed provider whose
dependency fails to import. A later provider can still load.

The historical development wheel `molsysmt-0.25.0+39.g6b3d4bc76-cp311-abi3-linux_x86_64.whl`
is under `/fast_data_2/MolI/molsysmt/local_data/qualification/chemical-interactions-42-43-20261222-6b3d4bc76/producer/`.
Its SHA-256 is `ce04d4d272330b82c7b239644468e523a752c3d272575ccb6fb38e995ace13b6`.
In a fresh Python process with this wheel unpacked first on the import
path, verify the origins and bytes of MolSysViewer, its registry, MolSysMT,
its form catalogue and tools against the checkout and wheel. Try the
installed `molsysmt-tools` entry point and explicit
`msv.addons.discover(modules=["molsysviewer_molsysmt.tools"])`. Both used
to fail with an import error for the previous class. Both now report the
required form and kernel restart in `msv.addons.discovery_failures()`.
An empty view still opens. This check applies to the tools integration.
It cannot change an older provider's own `msm.view()`.

The focused add-on and integration run passed 159 tests. The real
IPython kernel check passed separately with
`MOLSYSVIEWER_OWNER_KERNEL_TEST=1`. Across these runs and the first
increment, 1,019 distinct pytest cases passed. Eight stayed unexecuted,
including the six JupyterLab cases, the absent-imageio case and the
retired root entry point. The latter differs from the tools entry point
verified above. These are incremental results across revisions.

### Provider lifetime and project validation (G3)

On December 27 the [capability audit](capability_audit.md) grew from
23 to 29 rows. The new rows cover view ownership, MSVP, comparison,
single-view figures, publication replay and Studio Cycles stills.
The host table links 14 distinct pytest selectors to recorded runs
across 12 capabilities. The generator distinguishes registered JavaScript
scenarios, notebook observations, native rendering and dated human review.
The links refer to their original sources and devices. G4 owns the
new live runs.

| Area | First observation and regression check |
| --- | --- |
| [#419](archive/panel_mount_rollback.md) | A failed mount left a panel and a frame subscription. A retained sender kept a closed view alive. Buffering the initial messages also prevents sending a failed mount to the browser. A redirected mount preserves its replacement. Interrupted resumes keep the accepted draft and result. |
| [#420](archive/project_provider_validation.md) | A valid digest on an invalid second provider allowed the first restore callback. Seven malformed inputs now leave the callback log empty. Valid unavailable data survives resaving. The original diagnostic for conflicting Movie recipes remains intact. |
| [Public API](../tests/test_public_api_contract.py) | The reviewed signatures and stability classifications are unchanged. All 817 callables are digested and the 512 argument names retain their digesters. |

Linux and Python 3.14.10 used MolSysMT
`865997f7a502a827929e5162f396be34a285c35a` and the same native module as
[F4 and F5](#portable-publication-figures-f4-and-f5). The focused host and
recovery run passed 256 tests, including owner callbacks in an IPython
kernel and an offscreen Qt loop. Use a short task-owned pytest
`--basetemp` under `/tmp` for the kernel. The initial long path exceeded
the ZeroMQ IPC filename limit. Six live JupyterLab scenarios and the
absent legacy MolSysMT entry point were excluded. The separate API and
audit selection passed 374 checks. Another 479 checks covered the
reporting protocol, links, guide structure and documentation routes.
The three selections yielded 1,109 distinct passing nodes. The imported
files of the host, IPython kernel and Qt process matched the source
inputs, with version metadata and the native module checked separately.

Removing protections in isolated copies caused 16 expected test failures,
including stale sends, retry after a cleanup failure, provider preflight
and promoting registration to an observed browser result. Movie already
rejects boolean version fields in its own v1 validator.

### Notebook and scientific controls (G4)

The Linux source checks used Python 3.14.10, JupyterLab 4.6.6,
AnyWidget 0.11.0, Node 24.22.3 and Chrome 159.0.8154.58 with
SwiftShader. The [run records](development_data.md#december-27-source-notebook-checks)
distinguish the individual selectors from their parent runs, including
the failed attempts. The scientific inputs were MolSysMT and its add-on
at `865997f7a502a827929e5162f396be34a285c35a` with the native module
recorded in [F4 and F5](#portable-publication-figures-f4-and-f5), and
OpenCASTp `078140c192286741a81726db97151a5cad779c09`. The G3 host
at `8d3bba53` passed 220 scientific, interaction, Movie and compatibility
cases, including both import orders for MolSysMT and the two OpenCASTp
panel retirement cases. Three live Movie cases were excluded from that
selection. The subsequent notebook checks exercise the corrected host.

[Cold tab startup](archive/collection_presentation_startup.md) changed
in [314a6dab](https://git.uibcdf.org/MolI/molsysviewer/commit/314a6dab399ce79830dc38f51b73d82482c2673a).
The new package tree is `30ea3b95b825bd8f905a1678439dcdbd2916616f`.
The runtime SHA-256 is
`ca72975a8ddeb2d4a58b11e559797ee15509230ba8c44e92c9717e328fc81638`.
The focused presentation and collection checks passed 29 Python
cases and two TypeScript cases. Type checking and the runtime build
passed. The [guide merge](https://git.uibcdf.org/MolI/molsysviewer/pulls/421)
and [mixed notebook probe](https://git.uibcdf.org/MolI/molsysviewer/commit/85cade891d27bc7d2007f15d93110343f3a95468)
preserve that package tree. All eight registered guides matched their
published sources. The ArgDigest and DepDigest candidate sources passed
146 scoped checks. Public requirements remain unchanged.

| Notebook | Observation |
| --- | --- |
| [Windows and tabs](../tests/test_viewer_collection.py) | The four pin and follow combinations, an unavailable add-on, retry, two cameras, retirement of two pins and keyboard selection in independent collections passed. The forced output no longer raises the AnyWidget initialization error. |
| [Mixed project](../tests/_jupyter_collection_mixed.py) | The first attempt expired waiting 35 seconds for a single marker after several draws and a provider job. The probe now checks opening, movement, delivery and rejoining separately. The per-step browser bound remains 35 seconds and the whole browser run retains 240 seconds. The serial pass took 155.43 seconds including [recovery in a second kernel](../tests/_jupyter_collection_recovery.py). The original received 17 features, the late result after an edit was rejected, and two MSVP files reopened with five views each. |
| [Movie](../tests/test_movie_story.py) | A concurrent run with three CPUs timed out during media export. The complete serial repeat on eight CPUs took 312.5 seconds within the same 360-second browser bound. Nine samples, ZIP, MP4, WebM, session recovery and offline HTML passed. No new analysis calls occurred during playback. |

Keep the following four follow-ups distinct.

* [#35](pending_bugs/jupyter_moving_popup_capture_deadline.md) passed
  the complete work-file test in 290.45 seconds. Six stopped saves,
  four Studio cases and eight moving cases passed together after
  building the previously missing harness. Neither cancellation nor a
  timeout wrote a file later. The intermittent popup case stays open.
* [#36](pending_bugs/recovered_canvas_initial_structure_observation.md)
  passed both immediate and held popup steps and the camera check.
  When the step was held only the popup reached index 1. After delivery,
  each case recorded one accepted change and reopened at index 1.
  The historical pre-save discrepancy remains unexplained.
* [#37](molstar_compatibility.md#component-cache-review-on-2026-12-27)
  has an upstream fix in development. The latest npm release still
  needs the local protection.
* [#396](https://git.uibcdf.org/MolI/molsysviewer/issues/396)
  concerns JupyterLab ownership. The local lifecycle check collected
  the structure, model, axis and buffer and found no retired callbacks.
  This leaves [the toolbar and comm checks](checkpoints.md#parallel-follow-up-and-qualification)
  open for the corresponding JupyterLab fixes.

Run the live tests serially with matching source imports, a working
`imageio-ffmpeg` and Chrome. Prepare the moving-capture harness even
when a runtime already exists.

```bash
(
    cd molsysviewer/js
    npm run build:runtime && npm run build:harness
) || exit 1
MOLSYSVIEWER_JUPYTER_TEST=1 PW_CHROMIUM_BIN=/usr/bin/google-chrome \
    python -B -m pytest --receptor=llm \
    tests/test_viewer_collection.py::test_collection_popup_targets_in_jupyterlab \
    tests/test_viewer_collection.py::test_independent_collection_tabs_in_jupyterlab \
    tests/test_viewer_collection.py::test_collection_mixed_in_jupyterlab \
    tests/test_jupyter_live_capture.py::test_live_popup_step_before_session_save \
    tests/test_jupyter_live_capture.py::test_live_jupyter_controller_release \
    tests/test_movie_story.py::test_live_jupyter_movie_story \
    tests/test_jupyter_live_capture.py::test_live_jupyter_work_files
```

### Scope and maintenance before G5

Comparing `0dd6fac9` with `85cade89`, the
[public contract](../devtools/public_api_contract_baseline.json)
retains all 1,042 existing declarations unchanged and adds 14.
The [callable inventory](../devtools/public_api_inventory_baseline.json)
grew from 807 to 817. These inventories have different scopes. Neither
measures ease of use.

Tracked Python package files outside `molsysviewer/js` and TypeScript
under `molsysviewer/js/src` grew from 124,721 to 130,931 physical lines.
Of the 6,210 net additional lines, 4,157 are in 39 new files. The
corresponding Python, TypeScript and JavaScript module files under
`tests` and `molsysviewer/js/tests` grew from 135,756 to 143,812 lines.
This counts blank lines and comments and excludes generated bundles.
Twenty-four product files exceed 1,000 lines in both revisions.
[View](../molsysviewer/viewer/core.py) and the
[browser controller](../molsysviewer/js/src/managers/viewer-controller.ts)
remain substantial coordination points. Keep changes focused on one
lifecycle or scientific contract at a time. Validate the simple path
of opening, selecting, saving and reopening in the human walkthrough.
Keep the [speed targets](performance/opening_decision_20261226.md)
visible when deciding the supported profile.

### Development checks (G5)

**December 28.** Linux, Python 3.14.10 in `MolI_dev@3.14`,
Node 24.22.3, npm 12.2.3, Mol* 5.13.1 and Chrome 159.0.8154.58.
On clean [6512b6c1](https://git.uibcdf.org/MolI/molsysviewer/commit/6512b6c1dcd9194cd8548935b49a79f9dde78486),
`tsc --noEmit` and all 560 JS unit tests passed. The runtime rebuild
left the tracked bundle unchanged (Git blob
`cc463999d81a0927675fb9f0eb32dc0e601a9351`). A long temporary socket
path first blocked Chrome. With a shorter temporary root the 95,000-atom
probe failed by counting a collapsed hierarchy. The
[benchmark fix for #425](archive/message_benchmark_hierarchy.md)
also checks a real hide in every sample. An extended TypeScript check
including the probe passed.

On clean [82b3da7e](https://git.uibcdf.org/MolI/molsysviewer/commit/82b3da7e6f6defebf2f3e96d553025f1d43535f2)
the product sources and runtime were unchanged. All entries below passed
without skips. Browser coverage here is limited to the named controls.

| Check | Result |
| --- | --- |
| `npm run test:perf`, Chrome with SwiftShader | 0 then 9,500 buttons. Median unknown dispatch 0.3 ms in both states. Actual hide 0.1 ms collapsed and below timer resolution expanded. Dynamic request control 1,000/1,000. |
| `npm run coverage:js` | 560/560. Source coverage verified against LCOV for 149 files, 35,390/53,859 lines (65.70%), 1,373/2,293 functions (59.87%) and 5,802/8,180 branches (70.92%). |
| Core runner with `--suites=group-panel-interaction` | 1/1. Real handles, panel transitions, chain strips, selection and resource checks. The label response is simulated in this suite. |
| Python API, catalogue, discovery and message checks | 89/89 using the selection below. See the broader [source checks](#source-suites-and-corrections). |

From the repository root run the Python selection with pytest-receptor.
Run the npm scripts from `molsysviewer/js`. For the panel check use
`npm run test:e2e:core -- --suites=group-panel-interaction`.

```bash
python -B -m pytest --receptor=llm tests/test_public_api_inventory.py \
    tests/test_public_api_contract.py tests/test_public_api_docs.py \
    tests/test_public_entrypoint_contract.py tests/test_readme_addon_table.py \
    tests/test_addon_entrypoint_import_order.py tests/test_protocol_contracts.py
```

### Source suites and corrections

Both complete Python launches used the non-Qt selection on Linux and
pytest-receptor. The [shared results](development_data.md#december-28-source-checks)
keep failures, omissions, coverage and the scope of each repeat.

| Revision | Development result |
| --- | --- |
| `0334ce2d` | 5,726 passed, 550 skipped, one failure and 56 warnings. The benchmark test read its source without an explicit encoding. [14850a20](https://git.uibcdf.org/MolI/molsysviewer/commit/14850a201283a2f38007b09d5bb0c49fa21ddaa4) fixed the read and write. All 471 encoding checks passed. |
| Shared inputs | 475 of 476 selected cases passed initially. Only the [December TcTIM illustration](development_data.md#december-20-tctim-illustration) needed a version-specific comparison. All 26 TcTIM checks passed after the change, including rejection of drift. |
| [e3694c24](https://git.uibcdf.org/MolI/molsysviewer/commit/e3694c24b754840b9172aa1a8dec3b9faabb3d71) | 6,205 passed, 72 skipped, two failures and 56 warnings in 1,112.834 s. Coverage was 27,101/32,909 lines (82.35%) and 8,954/12,262 branches (73.02%). |
| Same source, two isolated repeats | 2/2 passed with the original deadlines. The service reached its 128-task limit during the full run. The PDF reader failed to fork and the offline HTML subprocess timed out. With 256 tasks available the same selectors finished in 34.66 s. The timeout alone cannot establish a cause. |

Together the last two rows cover **6,207 distinct passing cases**.
Nineteen skips were templates without placeholders. Other omissions
include live Jupyter and Movie hosts, optional engines and assets,
platform-specific checks and installed qualification. Keep the separate
[G4 results](#notebook-and-scientific-controls-g4) and the skip reasons
in `full2.json`. The 89 public checks, 85 documentation and README checks,
123 add-on passes with two skips and 53 panel checks are overlapping
selections from that run. The API resolver found zero unresolved links
in 581 sources. The capability inventory matched the checked-in 29 rows
(16 stable and 13 experimental).

The source dependency was MolSysMT `764046b687c9ae7124a448ce241abd938f4fb54b`.
The native extension came from the verified development wheel at
`3cf36e507`, with unchanged native inputs. The editable MolSysViewer
version stamp still pointed at `d46fdabf`. Use the source and runtime
identities in the receipts. Rebuild and verify package metadata when
the two producers are selected.

### Browser checks across the corrections

The first core run on `0334ce2d` stopped at the popup camera after
three passes. [#426](archive/panel_state_navigation.md) explains why
Studio covered the pointer. On `e3694c24` the next complete selection
passed 56 scenarios before an independent HTML navigation timeout.
All nine remaining Movie scenarios passed on that same revision.
They included independent recovery, scientific overlays, reference
pixels in PNG, MP4 and WebM, and offline playback.

A separate reproduction of [#428](archive/exported_plot_slider.md)
found a real keypress before the range reflected the previous click.
The stricter observation passed 22 successive cycles on the same export.
Four GL warnings in an otherwise passing control led to
[#427](archive/pending_pick_resize.md). The resize probe demonstrated
both an oversized read and a stale same-area hit. No claim is made
about a mistaken atom in that original run.

On [1e47857e](https://git.uibcdf.org/MolI/molsysviewer/commit/1e47857e47e99492111d869a52bf37373da3aa71)
the rebuilt runtime is Git blob `e28186be70ee3f8a9971f7fd21de7e761e3d3eef`.
The expanded type check caught an untyped array in the plot fixture.
It passed after declaring the intent type. All 560 JS tests passed
with the same coverage totals above. The targeted Python selection
passed 617/617. All ten disk-export tests passed, including
offline comparison and picks. The native pick and trajectory plot
controls passed 2/2, including 15 precision cases. A further 3/3
covered control visibility, the real camera and scientific popup
mirror and trajectory comparison. The four GL errors fell to zero.
Four Mutative performance hints remained. Measure their cost in P3/P6.

Across the recorded attempts all **66 distinct core scenarios** passed
with headless Chrome and SwiftShader. The records show the failed
launches and each passing subset. There was no single uninterrupted
green run on the last commit. Keep the hosted CI, visible Qt/GPU
review, remote preview and installed qualification separate.

The December 28 Forgejo inventory contained 49 open issues and no
open PRs before closing the three new G5 reports. The remaining work
includes the [G4 follow-ups](#notebook-and-scientific-controls-g4),
the [host checks](checkpoints.md#parallel-host-investigations), the
[coordinated candidate](checkpoints.md#coordinated-10-candidate)
and documentation scenes. Continue triage for consumer blockers.
Keep [the previous example review](view_and_viewer_implementation.md#december-26-public-examples-and-add-ons)
with its own inputs and [the published capability levels](capability_audit.md)
with their existing qualifications.

### Supported scope for review

**Agreed with the maintainer on December 28.** Carry the
[December 22 scope](pre_1_0_expansion_work_plan.md#candidate-scope-and-qualification)
forward, including Movie, live capture, recovery and structural Cycles
stills and MP4 with the optional Blender CPU renderer. Evaluate these
additional workflows for 1.0 support.

| Workflow | Boundary to check |
| --- | --- |
| Tabs and MSVP | Ownership, switching, moving and retiring views, independent and following windows, save, undo and recovery |
| Independent structures | Explicit correspondence, unmatched sites, overlays, frame identity, selection and offline comparison |
| Contacts | Linked observations, coverage states and comparisons of stored interchain pairs with explicit mapping |
| Scalar scales | Supplied values, units, missing data, source indices and independent legends across edits and recovery |
| Reproducible figures | Named panels, shared or saved cameras, portable inputs and verified replay on each declared engine |

Support depends on the [speed and maintenance reviews](pre_1_0_speed_and_maintenance_plan.md)
and [human walkthrough](pre_1_0_human_review.md). Keep the current
[API classifications](capability_audit.md) until those results are reviewed.
Both experimental topology switches stay off. The remote preview,
experimental Qt host, WebGPU and accelerated Blender paths retain their
existing scope. Editorial review, the definitive installed pair, release
metadata and publication remain separate decisions.

## Handoff

After G5 complete the [speed and maintenance plan](pre_1_0_speed_and_maintenance_plan.md).
Measure the default scientific workflows first, then assess the complexity
of maintaining them, including any new fast paths. Repeat the affected
measurements after simplifications. Then resume [human review](pre_1_0_human_review.md)
including task 7.2, the new close, comparison and figure workflows and
real display observations. Resume joint editorial review at MolSysMT
**Tools → Basic → Convert**, then MolSysViewer. Record the export/runtime
identity for [#353](https://git.uibcdf.org/MolI/molsysviewer/issues/353)
and regenerate dependent scenes before freezing both producer SHAs.
Only the subsequent coordinated decision can start MolSysMT #49 and
the installed release checks.

Keep full lazy molecular materialization, a general WebGPU migration,
a major Mol* upgrade, distributed rendering, a redesigned Qt shell,
real-time collaborative editing and interactive Blender integration on
their own longer-term roadmaps.
